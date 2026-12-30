// `check-site-scope.mjs`'s JSON-feed guards, watched failing.
//
// The corridor-map (#2319) and flow-map leaks shipped past this guard because it compared only page
// HTML — which was right — while the island on that page fetched Lima's feed. A guard extended for
// that has to be seen catching it, so each branch runs against a synthetic `dist/` through
// `CHECK_SITE_SCOPE_DIST`, in the `checkRoutes.test.ts` idiom. Assertions are on the specific
// message, never just the exit code.
import { execFileSync } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { afterAll, describe, expect, it } from "vitest";

const REF = "lima"; // Lima's URL id — the root feeds are its record
const roots: string[] = [];
afterAll(() => {
  for (const r of roots) rmSync(r, { recursive: true, force: true });
});

/** A per-site page whose content region is unique to its site, optionally carrying `extra` markup. */
const page = (site: string, extra = ""): string =>
  `<title>${site}</title><main><article class="prose"><h1>${site}</h1>${extra}</article></main>`;

/** Write a synthetic dist (path → body) and return everything the guard printed. */
function runGuard(files: Record<string, string>): string {
  const root = mkdtempSync(join(tmpdir(), "check-site-scope-"));
  roots.push(root);
  const all = { "mcp-sites.json": JSON.stringify({ sites: ["lima"] }), ...files };
  for (const [path, body] of Object.entries(all)) {
    const file = join(root, path);
    mkdirSync(dirname(file), { recursive: true });
    writeFileSync(file, body);
  }
  try {
    return execFileSync("node", ["scripts/check-site-scope.mjs"], {
      encoding: "utf-8",
      env: { ...process.env, CHECK_SITE_SCOPE_DIST: root },
      stdio: ["ignore", "pipe", "pipe"],
    });
  } catch (e) {
    const err = e as { stdout?: string; stderr?: string };
    return `${err.stdout ?? ""}${err.stderr ?? ""}`;
  }
}

/** The control: two sites, each fetching its own feed, each feed its own. */
const CLEAN: Record<string, string> = {
  [`network/${REF}/environment/flow/index.html`]: page(REF, `<x src="/network/${REF}/feeds/flow.json">`),
  [`network/${REF}/feeds/flow.json`]: '[{"id":"ottawa"}]',
  "network/sidney/environment/flow/index.html": page("sidney", '<x src="/network/sidney/feeds/flow.json">'),
  "network/sidney/feeds/flow.json": '[{"id":"great-miami"}]',
};

describe("check-site-scope — per-site JSON feeds", () => {
  it("rejects duplicate titles even when page bodies differ", () => {
    const out = runGuard({ ...CLEAN, "network/lima/other/index.html": page(REF, "different") });
    expect(out).toContain("duplicate network title");
  });

  it("passes the control", () => {
    expect(runGuard(CLEAN)).toContain("check-site-scope: clean");
  });

  // The flow-map leak, as it shipped: the peer page's island was handed the root URL.
  it("fails a peer page that fetches a root feed, and names it", () => {
    const out = runGuard({
      ...CLEAN,
      "network/sidney/environment/flow/index.html": page("sidney", '<x src="&quot;/feeds/flow.json&quot;">'),
    });
    expect(out).toContain(
      "/network/sidney/environment/flow references /feeds/flow.json — the network-root copy, which is Lima's",
    );
  });

  it("lets Lima's own pages fetch the root feeds — they are its record", () => {
    const out = runGuard({
      ...CLEAN,
      [`network/${REF}/walk/who/index.html`]: page(`${REF}-air`, '<x src="/feeds/graph.json">'),
    });
    expect(out).toContain("check-site-scope: clean");
  });

  it("fails a page that fetches ANOTHER site's per-site feed", () => {
    const out = runGuard({
      ...CLEAN,
      "network/sidney/environment/flow/index.html": page(
        "sidney",
        `<x src="/network/${REF}/feeds/flow.json">`,
      ),
    });
    expect(out).toContain(
      `/network/sidney/environment/flow references /network/${REF}/feeds/flow.json — another site's feed`,
    );
  });

  // The corridor-map shape: since #2319 there is no root copy, so only the pairwise rule sees it.
  it("fails two sites emitting the same non-empty feed, inside a subdirectory", () => {
    const fc = '{"type":"FeatureCollection","features":[{"properties":{"layer":"rsei"}}]}';
    const out = runGuard({
      ...CLEAN,
      [`network/${REF}/feeds/geo/corridor-map.geojson`]: fc,
      "network/sidney/feeds/geo/corridor-map.geojson": fc,
    });
    expect(out).toContain(
      `/network/<site>/feeds/geo/corridor-map.geojson — byte-identical, non-empty, across ${REF}, sidney`,
    );
  });

  it("fails a peer feed byte-identical to the root copy", () => {
    const out = runGuard({ ...CLEAN, "feeds/flow.json": '[{"id":"great-miami"}]' });
    expect(out).toContain(
      "/network/sidney/feeds/flow.json — byte-identical to the root (Lima's) /feeds/flow.json",
    );
  });

  it("allows two sites that both have nothing — empty arrays and featureless collections", () => {
    const empty = '{"type":"FeatureCollection","features":[],"meta":{"wayback":{"releases":[1,2]}}}';
    const out = runGuard({
      ...CLEAN,
      [`network/${REF}/feeds/geo/imagery.geojson`]: empty,
      "network/sidney/feeds/geo/imagery.geojson": empty,
      [`network/${REF}/feeds/timeline.json`]: "[]",
      "network/sidney/feeds/timeline.json": "[]",
    });
    expect(out).toContain("check-site-scope: clean");
  });

  it("refuses to run when Lima's URL id is gone, rather than exempting nobody", () => {
    const out = runGuard({ "network/sidney/environment/flow/index.html": page("sidney") });
    expect(out).toContain("Lima's URL id changed; update REFERENCE_SITE_ID");
  });
});
