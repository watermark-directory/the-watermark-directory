// #2510. Check declared resources in the build and repeat on the public pages after
// deployment. Cloudflare injects its analytics script after Astro writes the HTML.
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { setTimeout as delay } from "node:timers/promises";

const live = process.argv[2];
const origin = new URL(live || process.env.SITE_URL || "https://the.watermark.directory");
const pages = ["privacy/", "about/sustainability/"];
const allowed = new Set([
  origin.origin,
  "https://fonts.googleapis.com",
  "https://fonts.gstatic.com",
  "https://static.cloudflareinsights.com",
  "https://challenges.cloudflare.com", // Turnstile on interactive forms
]);

function resource(value, file) {
  if (!value || !/^([a-z]+:)?\/\//i.test(value)) return;
  const url = new URL(value, origin);
  if (!allowed.has(url.origin)) throw new Error(`${file}: undisclosed resource from ${url.origin}`);
}

function checkCss(css, file) {
  for (const [, value] of css.matchAll(/(?:url\(\s*|@import\s+)["']?([^"')\s]+)/gi)) resource(value, file);
}

function checkHtml(html, file) {
  for (const [tag, kind] of html.matchAll(/<(script|link)\b[^>]*>/gi)) {
    const attr = (name) => tag.match(new RegExp(`\\s${name}\\s*=\\s*["']?([^"'\\s>]+)`, "i"))?.[1];
    if (kind.toLowerCase() === "script") resource(attr("src"), file);
    else if (/^(stylesheet|preconnect|preload|modulepreload)$/i.test(attr("rel")))
      resource(attr("href"), file);
  }
  for (const [, css] of html.matchAll(/<style\b[^>]*>([\s\S]*?)<\/style>/gi)) checkCss(css, file);
}

function disclosures(html, file) {
  const text = html
    .replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi, "")
    .replace(/<[^>]+>/g, " ")
    .replace(/\s+/g, " ");
  for (const name of ["Cloudflare", "Google Fonts", "Honeycomb"]) {
    if (!text.includes(name)) throw new Error(`${file}: missing ${name} disclosure`);
  }
  if (/no analytics|no third-party tags|trackerless/i.test(text))
    throw new Error(`${file}: stale privacy promise`);
}

if (live) {
  for (const page of pages) {
    const url = new URL(page, origin);
    for (let attempt = 0; ; attempt++) {
      try {
        const res = await fetch(url, { signal: AbortSignal.timeout(15000) });
        if (!res.ok) throw new Error(`${url}: HTTP ${res.status}`);
        const html = await res.text();
        checkHtml(html, url);
        disclosures(html, url);
        break;
      } catch (error) {
        if (attempt >= 3) throw error;
        await delay(5000);
      }
    }
  }
} else {
  const dist = process.env.CHECK_PRIVACY_DIST || "dist";
  for (const file of readdirSync(dist, { recursive: true })) {
    if (file.endsWith(".html")) checkHtml(readFileSync(join(dist, file), "utf8"), file);
    if (file.endsWith(".css")) checkCss(readFileSync(join(dist, file), "utf8"), file);
  }
  for (const page of pages) disclosures(readFileSync(join(dist, page, "index.html"), "utf8"), page);
}
console.log("Privacy disclosures and declared resources checked.");
