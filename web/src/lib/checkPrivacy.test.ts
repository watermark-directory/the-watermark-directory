import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { expect, it } from "vitest";

function check(extra: string, policy = "Cloudflare analytics, Google Fonts and Honeycomb") {
  const root = mkdtempSync(join(tmpdir(), "privacy-check-"));
  try {
    for (const page of ["privacy", "about/sustainability"]) {
      mkdirSync(join(root, page), { recursive: true });
      writeFileSync(join(root, page, "index.html"), policy);
    }
    writeFileSync(join(root, "index.html"), extra);
    return spawnSync(process.execPath, ["scripts/check-privacy.mjs"], {
      encoding: "utf8",
      env: { ...process.env, CHECK_PRIVACY_DIST: root },
    });
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
}

it("accepts the disclosed edge beacon, Google Fonts and ordinary external links", () => {
  const result = check(`<script defer src='https://static.cloudflareinsights.com/beacon.min.js'></script>
    <link rel="stylesheet" href="https://fonts.googleapis.com/css2">
    <a href="https://example.org">Source</a>`);
  expect(result.status, result.stderr).toBe(0);
});

it.each([
  '<script src="https://example.org/stats.js"></script>',
  '<link href="//example.org/site.css" rel="stylesheet">',
  '<style>@font-face {src: url("https://example.org/font.woff2")}</style>',
])("rejects an undisclosed resource anywhere in the build: %s", (tag) => {
  expect(check(tag).stderr).toContain("undisclosed resource from https://example.org");
});

it("rejects a missing monitoring disclosure or the old promise", () => {
  expect(check("", "Cloudflare and Google Fonts").stderr).toContain("missing Honeycomb");
  expect(check("", "Cloudflare, Google Fonts, Honeycomb. No analytics.").stderr).toContain(
    "stale privacy promise",
  );
});
