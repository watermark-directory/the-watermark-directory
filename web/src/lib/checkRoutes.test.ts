// The deploy budget and the orphan guard, watched failing (#1894, epic #1884 phase 10).
//
// `check-routes.mjs` says it out loud in its own header: "a budget guard nobody has watched fail is
// only a guess that it works." Guards 8 and 9 are worse than that if they're wrong — they're the
// only thing standing between the build and a Cloudflare file cap that isn't discovered until a
// deploy, and the only standing proof of this issue's acceptance criterion ("no orphaned non-auth
// route"). A guard that passes on a real build tells you nothing about whether it CAN fail.
//
// So each branch is exercised against a synthetic `dist/` through `CHECK_ROUTES_DIST`, which the
// script exposes for exactly this. A synthetic tree trips the other guards too (no
// `search-coverage.json`, no trail markup) — expected, and why every assertion is on the specific
// message rather than on the exit code.
//
// The size cases use SPARSE files: `ftruncate` to 24 MiB writes no blocks, so a 456 MB tree costs
// nothing and the run stays in milliseconds.
import { execFileSync } from "node:child_process";
import { closeSync, ftruncateSync, mkdirSync, mkdtempSync, openSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { afterAll, describe, expect, it } from "vitest";

const roots: string[] = [];
afterAll(() => {
  for (const r of roots) rmSync(r, { recursive: true, force: true });
});

/** Write a synthetic dist and return everything `check-routes.mjs` printed. */
function runGuard(
  pages: Record<string, string>,
  sparse: { name: string; bytes: number }[] = [],
  switcher?: string,
  assets: Record<string, unknown> = {},
): string {
  const root = mkdtempSync(join(tmpdir(), "check-routes-"));
  roots.push(root);
  for (const [name, value] of Object.entries(assets)) writeFileSync(join(root, name), JSON.stringify(value));
  if (switcher) writeFileSync(join(root, "site-switcher.json"), switcher);
  for (const [route, html] of Object.entries(pages)) {
    const file = join(root, route === "" ? "index.html" : `${route}/index.html`);
    mkdirSync(dirname(file), { recursive: true });
    writeFileSync(file, html);
  }
  for (const { name, bytes } of sparse) {
    const fd = openSync(join(root, name), "w");
    ftruncateSync(fd, bytes);
    closeSync(fd);
  }
  try {
    return execFileSync("node", ["scripts/check-routes.mjs"], {
      encoding: "utf-8",
      env: { ...process.env, CHECK_ROUTES_DIST: root },
      stdio: ["ignore", "pipe", "pipe"],
    });
  } catch (e) {
    const err = e as { stdout?: string; stderr?: string };
    return `${err.stdout ?? ""}${err.stderr ?? ""}`;
  }
}

/**
 * The control: every route either linked from another page (`/` ↔ `/a`) or matching a declared
 * exemption and matching it for the right reason — `/account/login` and `/pre-launch` are present
 * and deliberately linked from nothing, which is the state UNLINKED_BY_DESIGN exists to describe.
 */
const REACHABLE = {
  "": '<a href="/a/">A</a>',
  a: '<a href="/">home</a>',
  "account/login": "<p>arrived at by redirect</p>",
  "pre-launch": "<p>no chrome</p>",
};

describe("check-routes guard 9 — every built route is reachable", () => {
  it("fails on a route nothing links, and names only that one", () => {
    const out = runGuard({ ...REACHABLE, orphan: '<a href="/">home</a>' });
    expect(out).toContain("linked from no other page");
    // Scoped to guard 9's own paragraph: the synthetic tree also fails the trail guard, whose list
    // names every route, so a bare `toContain` would pass on an over-reporting guard.
    const block = out.slice(out.indexOf("linked from no other page")).split("✗")[0];
    expect(block).toContain("/orphan");
    expect(block).not.toContain("/a\n");
    expect(block).not.toContain("/account/login");
  });

  it("does not count a page's link to ITSELF as an inbound link", () => {
    // Every page carries its own canonical link, its own trail leaf and the switcher's current-site
    // row. Counting those would make every route its own referrer and the guard vacuous — which is
    // the failure mode that reports green forever.
    const out = runGuard({ ...REACHABLE, orphan: '<a href="/orphan/">me</a>' });
    expect(out).toContain("/orphan");
  });

  it("passes when everything is linked or declared", () => {
    const out = runGuard(REACHABLE);
    expect(out).toContain("every route reachable");
    expect(out).not.toContain("linked from no other page");
  });

  it("fails when a declared exemption matches no orphan — a decision outliving its route", () => {
    // `/account/login` is linked here, and there is no `/pre-launch` at all, so both UNLINKED_BY_DESIGN
    // entries are stale. Left standing they would silently excuse the next route that matched them.
    const out = runGuard({
      "": '<a href="/a/">A</a><a href="/account/login/">in</a>',
      a: "<p/>",
      "account/login": "<p/>",
    });
    expect(out).toContain("match no orphan in this build");
  });

  it("resolves a percent-encoded href against the literal directory it was emitted at", () => {
    // The as-received public-record filenames carry `#`, `&`, `%`. Astro emits the DIRECTORY
    // percent-encoded and the href either way; a guard that compared only one spelling would call a
    // linked document an orphan on the sites that have the most of them.
    const out = runGuard({
      ...REACHABLE,
      "": '<a href="/a/">A</a><a href="/doc/A%20%26%20B/">doc</a>',
      "doc/A %26 B": '<a href="/">home</a>',
    });
    expect(out).toContain("every route reachable");
  });

  it("decodes the HTML entities an href is emitted with before resolving it", () => {
    // `Contracts & Agreements` ships as `&#38;`, whose `#` reads as a fragment delimiter and would
    // truncate the target to `.../Contracts ` — the link uncounted, the container reported an orphan.
    // Lima's document tree is full of these, so an undecoded guard would fail on the site with the
    // most records, which is the one it exists to protect.
    const out = runGuard({
      ...REACHABLE,
      "": '<a href="/a/">A</a><a href="/docs/Contracts &#38; Agreements/">c</a>',
      "docs/Contracts & Agreements": '<a href="/">home</a>',
    });
    expect(out).toContain("every route reachable");
  });

  it("never lets a decoded alias shadow a route that literally has that name", () => {
    // Both spellings on disk. `A & B` is linked and `A %26 B` is not, so the orphan is the encoded
    // one — which only holds if the decoded alias didn't overwrite the literal route's own entry.
    const out = runGuard({
      ...REACHABLE,
      "": '<a href="/a/">A</a><a href="/doc/A & B/">doc</a>',
      "doc/A & B": '<a href="/">home</a>',
      "doc/A %26 B": '<a href="/">home</a>',
    });
    const block = out.slice(out.indexOf("linked from no other page")).split("✗")[0];
    expect(block).toContain("/doc/A %26 B");
    expect(block).not.toContain("/doc/A & B\n");
  });
});

describe("check-routes guard 8 — the deploy budget", () => {
  it("fails over the file-count budget before Cloudflare does", () => {
    const pages: Record<string, string> = { ...REACHABLE };
    for (let i = 0; i < 6_401; i++) pages[`p${i}`] = '<a href="/">home</a>';
    const out = runGuard(pages);
    expect(out).toContain("over the 6,400-file budget");
    expect(out).toContain("20,000");
  });

  it("rejects even small simulation payloads", () => {
    expect(runGuard(REACHABLE, [{ name: "small.bin", bytes: 10 }])).toContain(
      "Simulation payload in static deployment",
    );
  });

  it("fails over the total-artifact budget", () => {
    // 23 × 24 MiB = 552 MiB, and not one file over the per-file limit — so this can only be the
    // total tripping, not the per-file check standing in for it.
    const sparse = Array.from({ length: 23 }, (_, i) => ({ name: `big${i}.txt`, bytes: 24 * 1024 * 1024 }));
    const out = runGuard(REACHABLE, sparse);
    expect(out).toContain("over the 545 MiB artifact budget");
    expect(out).not.toContain("per-file limit");
  });

  it("fails on a single file over the Pages 25 MiB per-file limit — a rejected deploy, not a slow one", () => {
    const out = runGuard(REACHABLE, [{ name: "huge.bin", bytes: 26 * 1024 * 1024 }]);
    expect(out).toContain("per-file limit");
    expect(out).toContain("REJECTED");
  });

  it("passes a build inside both budgets, and prints what it measured", () => {
    const out = runGuard(REACHABLE);
    expect(out).toContain("check-routes: deploy 4 files");
    expect(out).not.toContain("budget (Cloudflare");
    expect(out).not.toContain("artifact budget");
  });
});

describe("check-routes guard 7 — shared site switcher", () => {
  const chip =
    '<header class="topbar"><details class="site-switcher" data-switcher-src="/site-switcher.json"><summary>Sites</summary><a href="/network">All sites</a></details></header>';
  const row = (slug: string) =>
    `<a class="switcher-row" data-site="${slug}" href="/network/${slug}">Site</a>`;
  const pages = {
    network: `${chip}<a class="nx-row" id="first" href="/network/first">First</a>`,
    "network/first": chip,
  };
  const asset = (rows: string) =>
    JSON.stringify({ html: `<div class="switcher-menu"><input id="switcher-filter">${rows}</div>` });
  const good = asset(row("first"));

  it("accepts a single shared registry with no inline rows", () => {
    expect(runGuard(pages, [], good)).not.toContain("site switcher:");
  });

  it("rejects inline registry copies even with a valid shared asset", () => {
    expect(runGuard({ ...pages, network: pages.network + row("first") + row("first") }, [], good)).toContain(
      "inline switcher markup",
    );
  });

  it("requires a fallback on site pages and a loadable asset", () => {
    expect(runGuard({ ...pages, "network/first": chip.replace('href="/network"', "") }, [], good)).toContain(
      "needs one switcher",
    );
    expect(runGuard(pages)).toContain("cannot read site-switcher.json");
  });

  it("rejects missing, repeated and misdirected rows", () => {
    expect(runGuard(pages, [], asset(""))).toContain("missing switcher row");
    expect(runGuard(pages, [], asset(row("first") + row("first")))).toContain("duplicate switcher row");
    expect(runGuard(pages, [], good.replace("/network/first", "/network/other"))).toContain(
      "unexpected switcher destination",
    );
  });
});

describe("one navigation tree for desktop and mobile (#2575)", () => {
  const menu = (primary: string) =>
    `<header class="topbar"><nav class="sections" id="bosc-sections"><div class="sheet-group primary">${primary}</div><div class="sheet-group"></div><div class="sheet-group"></div></nav></header>`;
  const tab = '<a class="section-tab" href="/a">A</a>';
  const duplicate = '<a class="sheet-link" href="/a">A</a>';
  const error = "missing or duplicated section navigation";

  it("keeps site links in the matching site menu and footer", () => {
    const link = '<a href="/network/first/record/">Record</a>';
    const footer = `<nav aria-label="Footer site navigation">${link}</nav>`;
    const index = '<a class="nx-row" id="first" href="/network/first">First</a>';
    const pages = { network: index, "network/first": menu(link) + footer };
    const leak = "out-of-context navigation";
    expect(runGuard({ ...pages, about: menu(tab) + link })).not.toContain(leak);
    expect(runGuard({ ...pages, about: menu(link) })).toContain(leak);
    expect(runGuard({ ...pages, "network/other": menu(tab) + footer })).toContain(leak);
  });

  it("keeps disabled preview markers without repeating the watch link on phones", () => {
    const preview = `${tab}<span aria-disabled="true">Story</span>`;
    const story = '<a class="sheet-link" href="/a">Story</a>';
    expect(runGuard({ a: menu(tab), b: menu(preview) })).not.toContain(error);
    expect(runGuard({ a: menu(`${preview}${story}`) })).toContain(error);
  });

  it("rejects a separate sheet or a repeated flat list inside the shared tier", () => {
    expect(runGuard({ a: `${menu(tab)}<nav class="nav-sheet">${duplicate}</nav>` })).toContain(error);
    expect(runGuard({ a: menu(`${tab}${duplicate}`) })).toContain(error);
  });
});

describe("legacy record citations (#2583)", () => {
  const group = "network/example/record/records/permits";
  const doc = "network/example/doc/abc12345";
  const leaf = `/${group}/permit-yaml/`;
  const target = `/${doc}/#permit-yaml`;
  const pages = {
    [group]: `<a class="rb-row" href="${target}" id="permit-yaml">Permit</a>`,
    [doc]: '<article id="permit-yaml"></article>',
  };
  const check = (map: Record<string, string>, extra = {}, indexed = target) =>
    runGuard({ ...pages, ...extra }, [], undefined, {
      "record-redirects.json": map,
      "search-coverage.json": {
        families: [],
        shards: ["search-index.json"],
        floor: 0,
        shardGzipBudget: 1024,
      },
      "search-index.json": [{ kind: "Record", url: indexed }],
    });
  const valid = { [leaf]: target };

  it("checks the map against direct group links, including the exact anchor", () => {
    const output = check(valid);
    expect(output).toContain("1 legacy record citations");
    expect(output).not.toMatch(/Expected record redirect|Missing record|Unexpected record redirect/);
    expect(check(valid, {}, leaf)).toContain("Missing record search destination");
    expect(check({})).toContain("Expected record redirect");
    expect(check({ [leaf]: "/network/other/doc/abc12345/#permit-yaml" })).toContain(
      "Expected record redirect",
    );
    expect(check({ ...valid, "/unknown/": target })).toContain("Unexpected record redirect");
    expect(check(valid, { [doc]: '<article id="wrong"></article>' })).toContain(
      "Missing record page or anchor",
    );
    expect(check(valid, { [leaf.slice(1, -1)]: "duplicate" })).toContain("Record citation collision");
  });
});
