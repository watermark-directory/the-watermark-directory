// Cross-site data-scope guard for the built site (#2005).
//
// Every `/network/<site>/…` page must render ITS OWN site's data. When two different sites emit a
// byte-identical content region for the same route, exactly one thing has happened: the data was
// resolved once and reused — and since the ambient site defaults to Lima outside a render scope,
// what every site published was Lima's record under its own URL. That is an attribution error, not
// a rendering nit, which is why this is a hard gate rather than a warning.
//
// The bug this exists for (#2005): `timeline.astro` declared `export const getStaticPaths = () =>
// availableFacetPaths("timeline")`. With an arrow-form export and no other `Astro` reference in the
// frontmatter, Astro's compiler hoists the whole block to MODULE scope, where it evaluates ONCE for
// the entire build — outside `src/middleware.ts`'s `runWithSite`. Sidney, Troy-Piqua and Lima all
// served Lima's 164 events, byte for byte, and had done since Troy-Piqua was promoted in #1872.
//
// ⚠️ This check reads `dist/`, and that is the point. Three separate SOURCE heuristics were tried
// first — "slug-less bundle call", "no `Astro.` reference before the read", "frontmatter hoisted" —
// and each one both missed real leaks and flagged pages that render correctly, because whether a
// frontmatter is hoisted is a compiler decision that is not reliably legible in the source. The
// emitted HTML is the only thing that knows. Do not replace this with a lint rule.
//
// Run after `astro build`:  node scripts/check-site-scope.mjs  (pnpm run check:site-scope)

import { createHash } from "node:crypto";
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { join, relative } from "node:path";

const DIST = process.env.CHECK_SITE_SCOPE_DIST || "dist";
const NETWORK = join(DIST, "network");

/**
 * Routes that are IDENTICAL across sites on purpose — a page carrying no site data at all.
 *
 * Kept as a named exception rather than a softer rule, because "these two sites render the same
 * thing" is the entire signal this script has: any predicate loose enough to infer intent would
 * also swallow the leak. An entry here is a claim that the page reads no per-site feed — check
 * that before adding one.
 *
 * `submit` is the site-tier submission form. It renders `<SubmitForm>`, shared verbatim with the
 * network-tier `/submit`, and reads no bundle; only the surrounding chrome is site-specific.
 */
const SITE_INVARIANT_ROUTES = new Set(["submit"]);

/**
 * The rendered content region, excluding the shared chrome.
 *
 * Chrome (the topbar, the site switcher, breadcrumbs, the dateline) legitimately differs per site,
 * so hashing a whole page would make every comparison unequal and the guard vacuous — the leaking
 * timeline pages differed in exactly that way while their event lists were identical. `<article
 * class="prose">` is the content wrapper every per-site page opens with, and the breadcrumb trail
 * is the only chrome inside `<main>`; it always PRECEDES that article, which is what lets the
 * region start there and run to the end of `<main>`.
 *
 * ⚠️ It runs to `</main>`, not to the last `</article>`, since #1993. The narrower region stopped
 * at the prose wrapper and therefore compared a HEADING AND A COUNT — the data itself lives in the
 * sibling `<div class="rb-list">` (the record group index, the timeline) that sat outside it. Two
 * sites with entirely different records and the same COUNT hashed identically: `sidney` and
 * `urbana` each publish one `incentive-package` register, and the guard read that as one site's
 * record under the other's URL. Widening can only ever REDUCE false positives without weakening
 * the guard, because a genuine leak — data resolved once and reused — renders the widened region
 * identically too, count and body alike. It was the count that caught #2005; it did not have to be.
 */
function contentRegion(html) {
  const start = html.indexOf('<article class="prose"');
  if (start < 0) return null;
  const end = html.indexOf("</main>", start);
  return end > start ? html.slice(start, end) : null;
}

function* pages(dir) {
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) yield* pages(p);
    else if (name === "index.html") yield p;
  }
}

if (!existsSync(NETWORK)) {
  console.error(`check-site-scope: ${NETWORK} not found — run \`astro build\` first.`);
  process.exit(1);
}

// route (path below the site root) -> content hash -> [site, …], plus one sample region per hash
// so the empty-state exemption can inspect what actually collided.
const titles = new Map();
const titleErrors = [];
const byRoute = new Map();
const regionByHash = new Map();
for (const site of readdirSync(NETWORK)) {
  const siteDir = join(NETWORK, site);
  if (!statSync(siteDir).isDirectory()) continue;
  for (const file of pages(siteDir)) {
    const html = readFileSync(file, "utf-8");
    const title = html.match(/<title>([^<]*)<\/title>/)?.[1]?.trim();
    if (!title) titleErrors.push(`Missing network title in ${file}`);
    else if (titles.has(title)) {
      titleErrors.push(`duplicate network title "${title}" in ${file} and ${titles.get(title)}`);
    } else titles.set(title, file);
    const region = contentRegion(html);
    if (region === null) continue; // no prose article (redirects, shells) — nothing to compare
    const route = relative(siteDir, file).replace(/(^|\/)index\.html$/, "") || "(root)";
    const hash = createHash("md5").update(region).digest("hex");
    if (!regionByHash.has(hash)) regionByHash.set(hash, region);
    if (!byRoute.has(route)) byRoute.set(route, new Map());
    const bySite = byRoute.get(route);
    if (!bySite.has(hash)) bySite.set(hash, []);
    bySite.get(hash).push(site);
  }
}

/**
 * An EMPTY state — the page rendered its "nothing on the record here yet" stub.
 *
 * Two sites that both have nothing to show legitimately render the same words, so this collision
 * carries no data and is not a leak. Without the exemption the guard cries wolf the first time a
 * second site lacks a feed whose page still builds — `economy/economics-baseline` builds for EVERY
 * selectable site and stubs when the feed is absent, so that is one promotion away, and a guard
 * that fails spuriously gets switched off.
 *
 * `stub-note` is the shared empty-state class (`site.css`), used by economics-baseline, thermal,
 * grid and the walk contents. Deliberately NOT silent: an allowed collision is still printed, so a
 * real leak that happens to carry a stub somewhere on the page leaves a trail rather than
 * vanishing. The exemption says "this region contains an empty state", which is weaker than "this
 * region is only an empty state" — printing is what keeps that gap honest.
 */
const isEmptyState = (region) => region.includes('class="stub-note"');

/**
 * The site whose record the network-root `/feeds/**` routes serve: Lima, under its URL id.
 *
 * Root feeds are Lima's by construction — an endpoint's `GET` runs outside any `runWithSite` scope,
 * so an unscoped read resolves Lima's bundle — which makes them correct for Lima's own pages and a
 * leak from anyone else's. Named here because the script cannot import the TS registry; the guard
 * below refuses to run if the directory is missing, so a renamed id cannot quietly exempt nobody.
 */
const REFERENCE_SITE_ID = "lima";

/**
 * Root feeds a peer site's page may fetch because they carry NO site's data — the network-global
 * ones. Empty today: every root feed a per-site page referenced in the build was Lima's record. An
 * entry is a claim that the endpoint reads no per-site bundle; check its `GET` before adding one.
 */
const NETWORK_GLOBAL_FEEDS = new Set();

/** Every JSON / GeoJSON file below `dir`, as a path relative to it, recursing into `geo/` etc. */
function* feedFiles(dir, base = dir) {
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) yield* feedFiles(p, base);
    else if (/\.(?:geo)?json$/.test(name)) yield relative(base, p);
  }
}

/**
 * A feed carrying nothing: `null`, `[]`, `{}`, or a FeatureCollection with no features (its `meta`
 * may still hold a shared ladder, e.g. the Wayback releases, which is no site's record). Two sites
 * with nothing to show legitimately emit the same bytes — the feed-level `stub-note`.
 */
function isEmptyFeed(body) {
  let v;
  try {
    v = JSON.parse(body);
  } catch {
    return false;
  }
  if (v === null) return true;
  if (Array.isArray(v)) return v.length === 0;
  if (typeof v === "object")
    return Array.isArray(v.features) ? v.features.length === 0 : Object.keys(v).length === 0;
  return false;
}

/**
 * The per-site JSON assets — `/network/<id>/ask-index.json` and every `/network/<id>/feeds/**` file
 * (the MCP feeds, `geo/corridor-map.geojson`, `geo/imagery.geojson`, `flow.json`, …).
 *
 * They carry no `<article>`, so the region comparison above never sees them, and they are where this
 * bug class keeps surfacing: the MCP readers once fetched only the root assets, so
 * `get_timeline {site:"sidney"}` answered with Lima's events; the corridor map and imagery slider
 * (#2319) and the flow map fetched root feeds, so a peer's map drew Lima's features under its own
 * heading. The page HTML was right every time, which is exactly why the HTML comparison missed them.
 *
 * Four checks, all on what was emitted:
 *
 * 1. Every ask-index unit is stamped with its own site (a Lima unit under Sidney's URL is
 *    self-identifying).
 * 2. No two sites emit a byte-identical, non-empty feed at the same path — the region rule, applied
 *    to feeds. Pairwise, not just against the root: a leak need not come from Lima, and since #2319
 *    the geo feeds have no root copy left to compare against.
 * 3. No peer's feed is byte-identical to the root copy, which is Lima's.
 * 4. No per-site PAGE references another scope's feed — another site's `/network/<x>/feeds/…`, or a
 *    root `/feeds/…` from any site but Lima. This is the one that catches the fetch itself: before
 *    #2319 there was no per-site corridor-map file to compare at all, only a peer page whose island
 *    was handed the root URL.
 */
const jsonLeaks = [];
if (!existsSync(join(NETWORK, REFERENCE_SITE_ID))) {
  console.error(
    `check-site-scope: no ${join(NETWORK, REFERENCE_SITE_ID)} — Lima's URL id changed; update ` +
      "REFERENCE_SITE_ID, or the root-feed exemption below exempts nobody and fails everyone.",
  );
  process.exit(1);
}
const feedHashes = new Map(); // feed path -> hash -> [site, …]
for (const site of readdirSync(NETWORK)) {
  const siteDir = join(NETWORK, site);
  if (!statSync(siteDir).isDirectory()) continue;
  const indexFile = join(siteDir, "ask-index.json");
  if (existsSync(indexFile)) {
    const foreign = JSON.parse(readFileSync(indexFile, "utf-8")).filter((u) => u.site !== site);
    if (foreign.length > 0) {
      const from = [...new Set(foreign.map((u) => u.site))].join(", ");
      jsonLeaks.push(`/network/${site}/ask-index.json — ${foreign.length} unit(s) stamped ${from}`);
    }
  }
  const feedsDir = join(siteDir, "feeds");
  if (!existsSync(feedsDir)) continue;
  for (const rel of feedFiles(feedsDir)) {
    const body = readFileSync(join(feedsDir, rel), "utf-8");
    if (isEmptyFeed(body)) continue;
    const hash = createHash("md5").update(body).digest("hex");
    if (!feedHashes.has(rel)) feedHashes.set(rel, new Map());
    const bySite = feedHashes.get(rel);
    if (!bySite.has(hash)) bySite.set(hash, []);
    bySite.get(hash).push(site);
    const root = join(DIST, "feeds", rel);
    if (
      site !== REFERENCE_SITE_ID &&
      existsSync(root) &&
      statSync(root).isFile() &&
      body === readFileSync(root, "utf-8")
    ) {
      jsonLeaks.push(`/network/${site}/feeds/${rel} — byte-identical to the root (Lima's) /feeds/${rel}`);
    }
  }
}
for (const [rel, bySite] of feedHashes) {
  for (const sites of bySite.values()) {
    if (sites.length < 2) continue;
    jsonLeaks.push(
      `/network/<site>/feeds/${rel} — byte-identical, non-empty, across ${sites.sort().join(", ")}`,
    );
  }
}

// 4. What each per-site page FETCHES. The island props and `fetch` URLs are in the emitted HTML
// (Astro serialises a `client:only` island's props into the page), so the URL is checkable here.
const FEED_REF = /(?:\/network\/([a-z0-9-]+))?\/feeds\/([A-Za-z0-9_./-]+\.(?:geo)?json)/g;
for (const site of readdirSync(NETWORK)) {
  const siteDir = join(NETWORK, site);
  if (!statSync(siteDir).isDirectory()) continue;
  for (const file of pages(siteDir)) {
    const html = readFileSync(file, "utf-8");
    const route = relative(siteDir, file).replace(/(^|\/)index\.html$/, "") || "(root)";
    const seen = new Set();
    for (const [, owner, feed] of html.matchAll(FEED_REF)) {
      const ref = owner ? `/network/${owner}/feeds/${feed}` : `/feeds/${feed}`;
      if (seen.has(ref) || owner === site) continue;
      seen.add(ref);
      if (owner) {
        jsonLeaks.push(`/network/${site}/${route} references ${ref} — another site's feed`);
      } else if (site !== REFERENCE_SITE_ID && !NETWORK_GLOBAL_FEEDS.has(feed)) {
        jsonLeaks.push(
          `/network/${site}/${route} references ${ref} — the network-root copy, which is Lima's`,
        );
      }
    }
  }
}

if (jsonLeaks.length > 0) {
  console.error(
    `check-site-scope: ${jsonLeaks.length} per-site JSON asset(s) or fetch(es) carry another site's record:\n`,
  );
  for (const l of jsonLeaks.sort()) console.error(`  ${l}`);
  console.error(
    "\nPass the route's slug explicitly to every bundle read (`loadFeed(name, slug)`, " +
      "`runWithSite(slug, …)`) — an unscoped read resolves Lima's bundle. A page's island must fetch " +
      'its own `siteHref(slug, "/feeds/…")`, served by a `/network/[site]/feeds/…` endpoint that reads ' +
      "the slug from its props.",
  );
  process.exit(1);
}

/**
 * `/mcp-sites.json` is the list a blank-site `search_corpus` fans out over, so it must name exactly
 * the shards the build wrote: a listed site with no index fails every network-wide search, and an
 * emitted shard the list omits is a site a blank search silently never reaches.
 */
const manifestPath = join(DIST, "mcp-sites.json");
if (!existsSync(manifestPath)) {
  console.error(
    "check-site-scope: no /mcp-sites.json in the build — a blank-site search_corpus has nothing to span",
  );
  process.exit(1);
}
const listed = new Set(JSON.parse(readFileSync(manifestPath, "utf-8")).sites);
const emitted = new Set(["lima"]);
for (const site of readdirSync(NETWORK)) {
  if (existsSync(join(NETWORK, site, "ask-index.json"))) emitted.add(site);
}
const manifestDrift = [
  ...[...listed]
    .filter((s) => !emitted.has(s))
    .map((s) => `${s}: listed in /mcp-sites.json, but no ask-index.json`),
  ...[...emitted]
    .filter((s) => !listed.has(s))
    .map((s) => `${s}: ships an ask-index.json, but /mcp-sites.json omits it`),
];
if (manifestDrift.length > 0) {
  console.error("check-site-scope: /mcp-sites.json disagrees with the emitted search shards:\n");
  for (const l of manifestDrift.sort()) console.error(`  ${l}`);
  process.exit(1);
}

const leaks = [];
const allowedEmpty = [];
for (const [route, bySite] of byRoute) {
  if (SITE_INVARIANT_ROUTES.has(route)) continue;
  for (const [hash, sites] of bySite) {
    // A route built for only one site cannot leak; identical content across two or more can only
    // mean it was resolved once.
    if (sites.length < 2) continue;
    (isEmptyState(regionByHash.get(hash)) ? allowedEmpty : leaks).push({
      route,
      sites: sites.sort(),
    });
  }
}

for (const { route, sites } of allowedEmpty.sort((a, b) => a.route.localeCompare(b.route))) {
  console.log(
    `check-site-scope: /network/<site>/${route} — identical EMPTY state across ` +
      `${sites.join(", ")} (allowed: carries a stub-note, so no site's data is on the page).`,
  );
}

if (leaks.length > 0) {
  console.error(
    `check-site-scope: ${leaks.length} route(s) render an IDENTICAL content region for two or more ` +
      `sites — each is publishing one site's record under another site's URL (#2005):\n`,
  );
  for (const { route, sites } of leaks.sort((a, b) => a.route.localeCompare(b.route))) {
    console.error(`  /network/<site>/${route}\n      shared by: ${sites.join(", ")}`);
  }
  console.error(
    "\nAlmost always a page whose frontmatter was hoisted to module scope and evaluated once for " +
      "the whole build. Read `Astro.props` and pass the slug explicitly to every bundle read, and " +
      "declare `getStaticPaths` as a function declaration rather than an arrow expression.",
  );
  process.exit(1);
}

if (titleErrors.length) {
  console.error(titleErrors.join("\n"));
  process.exit(1);
}

const routes = byRoute.size;
const compared = [...byRoute.values()].reduce(
  (n, bySite) => n + [...bySite.values()].reduce((m, s) => m + s.length, 0),
  0,
);
console.log(
  `check-site-scope: clean — ${compared} per-site page(s) across ${routes} route(s); ` +
    "no two sites share a content region carrying data" +
    (allowedEmpty.length > 0 ? ` (${allowedEmpty.length} empty-state collision(s) allowed).` : "."),
);
