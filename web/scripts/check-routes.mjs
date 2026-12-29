// Route-shape budgets for the built site (#1887 phase 3, extended by #1889 phase 5).
//
// `check-links.mjs` proves every emitted href resolves. This asserts the things those phases
// bought and that nothing later should quietly give back: routes stay shallow, the corpus's
// machine exhaust stays out of the URL space, listing pages stay bounded, every page tells a
// reader where it sits, and every document that has a page still has exactly one.
//
// Reads only `dist/` — no bundle resolution, and deliberately no second implementation of
// `documentId`. The handle→page mapping is already proved end-to-end by `check-links.mjs`
// (every `/doc/<id>/` href emitted by a listing must resolve) and by the golden vectors in
// `packages/core/src/__fixtures__/document-id-vectors.json`, which are asserted from both Node
// and pytest. What's left for this script is counting and shape, which need neither.
//
// Run after `astro build`:  node scripts/check-routes.mjs  (pnpm run check:routes)

import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { gzipSync } from "node:zlib";
import { join, relative } from "node:path";

// Overridable so the negative cases can be exercised against a synthetic tree — a budget guard
// nobody has watched fail is only a guess that it works.
const DIST = process.env.CHECK_ROUTES_DIST || "dist";

/** Acceptance criterion (#1887): no route deeper than this below a site root, `/network/<slug>/`. */
const MAX_DEPTH_BELOW_SITE_ROOT = 6;

/**
 * Budget for a document-layer page's OWN content, measured above the shared site chrome.
 *
 * Not a total-page budget. The issue asked for "no index.html over ~250 KB", which no page in
 * this build met: every `/network/**` page carried ~206 KB of chrome before its first row, ~189 KB
 * of it the topbar site switcher — two implementations of the panel, each rendering all registered
 * sites twice so a CSS pivot could show one grouping. #1893 deleted three of those four copies.
 * Measuring above the floor still isolates what this phase governs, and keeps the guard honest
 * about page content when the chrome moves again; guard 7 below is what holds the chrome itself.
 *
 * Current worst is ~168 KB (the sanitary production's listing pages, 150 rows of long
 * as-received folder trails), so this leaves modest headroom and will catch a regression like
 * un-paginating a listing or re-inlining the catalog.
 */
const DOC_CONTENT_BUDGET = 200 * 1024;

/**
 * Where a site's documents landing and its `catalog.json` are built, under `/network/<site>/`.
 * One spelling for the two guards that need it (page weight, permalink coverage): #2359 moved
 * this address and the copy that was not updated went on passing by matching nothing.
 */
const DOCS_LANDING = "record/documents";

/**
 * Filenames that must never appear as a URL segment. These are files a records custodian swept
 * up with the responsive records — Windows thumbnail caches and the sidecars Office writes when
 * a document is saved as a web page. They stay in the corpus, stay listed in their production's
 * manifest, and stay fetchable at `/api/doc/<rel>`; they are simply not pages. Mirrors
 * `packages/core/src/docRouting.ts` — that module decides, this proves the build obeyed it.
 */
const OS_ARTIFACT_SEGMENT = /^(thumbs\.db|\.ds_store|desktop\.ini)$/i;
const SIDECAR_DIR_SEGMENT = /_files$/;
const INLINE_IMAGE_SEGMENT = /^image[0-9a-f]{4,}\.(?:png|jpe?g|gif|bmp)$/i;

/**
 * Routes that legitimately ship without a breadcrumb trail (#1889).
 *
 * Two, and both for the same reason — there is nothing above them. `/` IS the root of the URL
 * space, so its trail would be a link to itself; `/pre-launch` is the standalone pre-go-live
 * landing, deliberately outside `Base.astro` and the whole data nav (see its own header comment).
 * Anything else with no trail is a page a reader can land on from search or a citation with no
 * way to tell where they are, which is the condition this phase exists to remove.
 */
const TRAILLESS_ROUTES = new Set(["", "pre-launch"]);

/**
 * The deploy budget (#1894). Cloudflare Pages caps a deployment at **20,000 files** and **25 MiB
 * per file**; there is no documented cap on the total, but upload time is real and the artifact is
 * what every deploy pushes.
 *
 * Measured at **3,962 files / 315 MB** when this landed, of which Lima is 3,394 files (86%) and
 * 280 MB (89%) — so "a site" costs anywhere between 3 files and 3,400 depending on its corpus, and
 * the only unit worth quoting headroom in is a Lima-sized one.
 *
 * Against the Pages cap that is **four more Lima-sized sites**. Against this budget it is about
 * two-thirds of one — deliberately. The budget is ~1.5× the current build and ~30% of the cap:
 * loose enough that ordinary work never touches it, tight enough that onboarding a site with a real
 * corpus raises it in a reviewed diff. That is the whole point of a budget under the limit; the
 * alternative is discovering the cap on a deploy, after review, on main.
 *
 * **Raised 420 → 440 MB on 2026-11-02**, at 4,815 HTML pages / 426 MB, when ashville, canton and
 * shalersville were registered (a124bb06). What got bigger is not a corpus: it is the topbar
 * switcher, which renders one ~1.05 KB row per registered site into **every** page. So each
 * registered site, even a tracking stub with three pages of its own, costs ~5 MB of artifact. At
 * 42 sites that is ~44 KB of every page. The next lever is the switcher, not this number.
 *
 * **Raised 440 → 460 MB on 2026-12-18**, at 5,104 files / 447 MB, when Wapakoneta was promoted to
 * `selectable` (#2184). What got bigger is that site's inner pages, measured at 12 MB of `dist/`:
 * 7 MB of it its 75 per-document pages (`network/wapakoneta/doc/`), the rest its site, study and
 * timeline pages. That is a corpus, not chrome, so it is the cost the budget exists to surface.
 *
 * **Raised 460 → 480 MB on 2026-12-20**, at 5,324 files / 463 MB, when Wilmington was promoted to
 * `selectable` (#1277). The same build before the flip measured 5,202 files / 453 MB, so the
 * promotion costs +122 files / +10 MB. Of that, 8.2 MB is `network/wilmington/` itself (2.6 MB of
 * it the 30 per-document pages under `doc/`); the rest is the search shards and site-scoped
 * indexes that gain a site. Again a corpus, not chrome.
 *
 * **Raised 480 → 500 MB on 2026-12-21**, at 5,518 files / 481 MB, when Springfield was promoted to
 * `selectable` (#1270). The same build before the flip measured 5,425 files / 472 MB, matching CI's
 * measurement of that `main` exactly, so the promotion costs +93 files / +9 MB. Of that, 7.4 MB is
 * `network/springfield/` itself (2.0 MB of it the 24 per-document pages under `doc/`); the rest is
 * the search shards and site-scoped indexes that gain a site. A corpus, not chrome.
 *
 * **WPAFB promoted on top of Springfield (#1272), budget kept at 500 MB.** Measured in isolation
 * (Springfield not yet flipped) WPAFB took the build from 5,425 files / 472 MB to 5,555 / 483 MB:
 * +130 files / +11 MB, 10.0 MB of it `network/wpafb/` (5.6 MB the 69 per-document pages).
 * With both promoted (2026-12-21, on top of Springfield's 5,518 files / 481 MB) the build measures
 * 5,648 files / 492 MB: WPAFB again costs +130 files / +11 MB, so the two promotions add up and
 * share the one raise. 8 MB of headroom remains; the next promotion should expect to raise it.
 *
 * **Raised 500 → 510 MB on 2026-12-21**, when Portsmouth was promoted to `selectable` (#2256). The
 * same build before the flip measured 5,648 files / 491.95 MB (WPAFB's figure above, unchanged);
 * with the flip it is 5,739 files / 500.24 MB, 0.24 MB over the old line. The promotion costs +91
 * files / +8.3 MB, 6.7 MB of it `network/portsmouth/` itself (1.3 MB its 15 per-document pages
 * under `doc/`); the rest is search shards and site-scoped indexes that gain a site. The new line
 * leaves ~9.8 MB, about one more promotion's cost at these sites' ~8-11 MB, so the next one after
 * that should again expect to raise it. A corpus, not chrome.
 *
 * **Files raised 6,000 → 6,200 on 2026-12-28**, at 6,008 files, when 29 Ohio EPA documents on
 * Portsmouth's campus were extracted (#2369). Each is a document page under
 * `network/portsmouth/doc/` and a forwarding stub under `record/records/`: 58 files, so 5,950
 * without them. The size line is unchanged. A corpus, not chrome.
 *
 * **Raised to 6,400 files / 535 MB for Lima (#2567)**. The offline build measures
 * 6,236 files / 521 MB after adding 171 Ohio EPA documents and 7,807 passage rows.
 * The 171 new network/lima/doc pages alone total 15.19 MiB in the local build.
 *
 * After the catalog updates, the hydrated build was 6,302 files / 716.95 MiB.
 * Externalizing 36 series and replays leaves 6,266 files / 538.01 MiB,
 * including the 13.81 MiB dispersion feed. Remove the temporary allowance
 * (720 → 545 MiB) and reject simulation binaries even when they fit.
 *
 * Raising these numbers is a legitimate edit — that is what a budget is for. Raising them without
 * saying what got bigger is not, which is why the guard prints the measurement either way.
 *
 * **This is the CI build, which is not byte-identical to production.** The offline gate reads the
 * generated offline bundles under `web/sites/` (`WATERMARK_BUNDLE_DIR=sites`: every registered
 * site, no embedding vectors) while a deploy exports the
 * slugs in `astro.config.ts`, so per-site CONTENT can differ. The route SET is the same either way
 * (it comes from the `sites.ts` registry, not the bundle list), which is what the file count is
 * mostly made of — so the count is a faithful guard and the byte total is a close approximation.
 */
const FILE_BUDGET = 6_400;
const SIZE_BUDGET = 545 * 1024 * 1024;
/** Cloudflare's own per-file hard limit — not a budget, an upload failure. */
const PAGES_MAX_FILE_BYTES = 25 * 1024 * 1024;
/** Cloudflare's own per-deployment file cap, quoted so the headroom below is checkable. */
const PAGES_MAX_FILES = 20_000;

/**
 * Routes that ship with **no inbound internal link, on purpose** (#1894, guard 9).
 *
 * Everything else the build emits must be linked from some other built page. That is a deliberately
 * blunt rule, and the register is what keeps it honest: an entry has to say why the page exists
 * without a way in, and the guard fails if a declared pattern stops matching anything — so a
 * decision can't outlive the route it was made about.
 *
 * This is NOT the same register as `nav.ts`'s contextual leaves. Those ARE linked, from body copy
 * rather than from the chrome, and guard 6b proves it. These are linked from nothing at all.
 *
 * A future entrant worth naming now: a **`hidden` story** (#1256) publishes routes and advertises
 * nothing — "reachable by direct URL, just not advertised" — so its chapters would land here. None
 * is registered today, and writing a speculative pattern would be asserting a decision nobody has
 * made. If one is registered, this guard will fail, and the right fix is a line here saying so.
 */
const UNLINKED_BY_DESIGN = [
  {
    pattern: /^account(\/|$)/,
    why:
      "The auth flow. Sign-in, the OAuth callback, sign-out, unsubscribe and the admin console are " +
      "arrived at by redirect, from an email, or by an operator who already knows the address — " +
      "there is nothing to link them FROM, and a public link to a sign-out is not a feature.",
  },
  {
    pattern: /^pre-launch$/,
    why:
      "The pre-go-live landing. Unlinked is the point: `functions/_middleware.ts` rewrites `/` to it " +
      "when `preLaunch` is on in deploy/features.yaml and redirects every other route to `/`, so it " +
      "is the only page a reader sees. It must ship even while the flag is off, or flipping the " +
      "switch would serve a 404 as the front door.",
  },
];

if (!existsSync(DIST)) {
  console.error(`check-routes: no ${DIST}/ — run \`astro build\` first.`);
  process.exit(2);
}

/** Every index.html under dist/, as a dist-relative route path (no trailing /index.html). */
function routes() {
  const out = [];
  const walk = (dir) => {
    for (const entry of readdirSync(dir)) {
      const p = join(dir, entry);
      if (statSync(p).isDirectory()) walk(p);
      else if (entry === "index.html") out.push(p);
    }
  };
  walk(DIST);
  return out.map((p) => ({ file: p, route: relative(DIST, p).replace(/\/?index\.html$/, "") }));
}

const failures = [];
const all = routes();

/**
 * Forwarding stubs — a record's old leaf (`/record/records/<group>/<id>/`), now an anchor on its
 * source document's page. Declared by the page itself: a `<meta http-equiv="refresh"
 * data-forward="record">` in its head (`pages/network/[site]/record/records/[group]/[id].astro`).
 *
 * Collected once, up here, because two guards need the set. Guard 9 has to know these routes are
 * unlinked ON PURPOSE — and unlike `UNLINKED_BY_DESIGN` that cannot be said with a pattern, since
 * a record with no source document keeps a real, linked page at the very same route shape. Guard
 * 10 then proves each stub earns the exemption: it forwards somewhere that exists.
 *
 * Maps the stub's route → the root-relative URL it forwards to (with its `#anchor`).
 */
const FORWARD_META = /<meta\b[^>]*\bdata-forward="record"[^>]*>/i;
const forwardStubs = new Map();
for (const { file, route } of all) {
  if (!/^network\/[^/]+\/record\/records\/[^/]+\/[^/]+$/.test(route)) continue;
  const meta = FORWARD_META.exec(readFileSync(file, "utf-8"));
  if (!meta) continue;
  const url = /\bcontent="\s*0\s*;\s*url=([^"]*)"/i.exec(meta[0]);
  forwardStubs.set(route, url ? url[1] : null);
}

// ---------------------------------------------------------------- 1. depth
{
  const deep = [];
  for (const { route } of all) {
    const m = /^network\/[^/]+\/(.+)$/.exec(route);
    if (!m) continue; // network-global page, not under a site root
    const depth = m[1].split("/").length;
    if (depth > MAX_DEPTH_BELOW_SITE_ROOT) deep.push({ depth, route });
  }
  if (deep.length > 0) {
    deep.sort((a, b) => b.depth - a.depth);
    failures.push(
      `${deep.length} route(s) deeper than ${MAX_DEPTH_BELOW_SITE_ROOT} below a site root:\n` +
        deep
          .slice(0, 5)
          .map((d) => `      ${d.depth}  /${d.route}`)
          .join("\n"),
    );
  }
}

// -------------------------------------------- 2. no OS artifact in the URL space
{
  const offenders = [];
  for (const { route } of all) {
    for (const segment of route.split("/")) {
      if (
        OS_ARTIFACT_SEGMENT.test(segment) ||
        SIDECAR_DIR_SEGMENT.test(segment) ||
        INLINE_IMAGE_SEGMENT.test(segment)
      ) {
        offenders.push(`/${route}`);
        break;
      }
    }
  }
  if (offenders.length > 0) {
    failures.push(
      `${offenders.length} route(s) built from a non-evidentiary filename:\n` +
        offenders
          .slice(0, 5)
          .map((r) => `      ${r}`)
          .join("\n"),
    );
  }
}

// ------------------------------------------- 3. document-layer page-weight budget
{
  const sitePages = all.filter(({ route }) => route.startsWith("network/"));
  // The shared chrome floor, measured rather than hardcoded, so the budget tightens on its own
  // when #1893 shrinks the chrome.
  //
  // A LOW PERCENTILE, not the minimum: every `/network/**` page carries the same chrome, so the
  // smallest one estimates it well — until a single unusually small page exists, at which point
  // `min` collapses the floor and every document page looks megabytes over budget. That is a
  // false CI failure waiting for whoever adds the next lightweight route, and it showed up the
  // first time this guard was exercised against a synthetic tree.
  //
  // Forwarding stubs are left out of the sample altogether: they are bare ~1 KB signposts with no
  // chrome at all, and there are hundreds of them, so they are not an outlier the percentile can
  // shrug off — enough of them would BECOME the tenth percentile and collapse the floor.
  const sizes = sitePages
    .filter(({ route }) => !forwardStubs.has(route))
    .map(({ file }) => statSync(file).size)
    .sort((a, b) => a - b);
  const floor = sizes[Math.floor(sizes.length * 0.1)] ?? 0;
  const docPages = sitePages.filter(
    ({ route }) => route.includes(`/${DOCS_LANDING}`) || /\/doc\/[^/]+$/.test(route),
  );
  const over = docPages
    .map(({ file, route }) => ({ route, content: statSync(file).size - floor }))
    .filter((p) => p.content > DOC_CONTENT_BUDGET)
    .sort((a, b) => b.content - a.content);
  if (over.length > 0) {
    failures.push(
      `${over.length} document page(s) over the ${(DOC_CONTENT_BUDGET / 1024).toFixed(0)} KB ` +
        `content budget (measured above a ${(floor / 1024).toFixed(0)} KB site-chrome floor):\n` +
        over
          .slice(0, 5)
          .map((p) => `      ${(p.content / 1024).toFixed(0)} KB  /${p.route}`)
          .join("\n"),
    );
  }
  console.log(
    `check-routes: chrome floor ${(floor / 1024).toFixed(0)} KB · ` +
      `${docPages.length.toLocaleString("en-US")} document-layer pages · ` +
      `largest content ${(Math.max(0, ...docPages.map(({ file }) => statSync(file).size - floor)) / 1024).toFixed(0)} KB`,
  );
}

// -------------------------------------------- 4. every page carries a breadcrumb trail
//
// The acceptance criterion of #1889, proved against the build rather than the source: three of
// ninety-nine templates used to render a trail, and the rest left a deep-landing reader — from
// search, from `/ask`, from a study citation — with the browser back button as their only way up.
// `trailCoverage.test.ts` proves each template's route is DECLARED; this proves the HTML shipped.
//
// The BreadcrumbList JSON-LD half is asserted only when the build has a deploy origin. The
// structured-data blocks all key off `Astro.site`, which is set from `SITE_URL` in the Pages
// workflow and is undefined locally and in CI — so requiring it unconditionally would fail every
// offline build. `sawCanonical` reads that off the emitted canonical link rather than the
// environment, so the guard turns itself on in exactly the builds that can satisfy it.
{
  // Whether the build has an origin is decided from the WHOLE pass, not from a sample. Sampling
  // one page looks safe — `SEO.astro` emits the canonical for every page it renders — but
  // `/pre-launch` deliberately bypasses `Base.astro` entirely and so emits none, and `routes()`
  // walks `readdirSync` unsorted. A sample that happened to land on it would silently disarm the
  // whole BreadcrumbList assertion in a production build, which is the one place it has to hold.
  // So candidates are collected unconditionally in the single pass and reported only if an origin
  // turned up anywhere — one read per file either way, and no dependence on directory order.
  let sawCanonical = false;
  const missingTrail = [];
  const ldCandidates = [];
  let trailed = 0;
  for (const { file, route } of all) {
    const html = readFileSync(file, "utf-8");
    if (!sawCanonical && html.includes('<link rel="canonical"')) sawCanonical = true;
    // A forwarding stub carries no chrome, so no trail — and needs none: the condition this guard
    // exists to remove is a page that cannot tell a reader where they are, and a stub's entire
    // content is where the record went. Guard 10 proves it says so truthfully.
    if (TRAILLESS_ROUTES.has(route) || forwardStubs.has(route)) continue;
    if (!html.includes('<nav class="trail"')) missingTrail.push(`/${route}`);
    else {
      trailed++;
      if (!html.includes('"BreadcrumbList"')) ldCandidates.push(`/${route}`);
    }
  }
  const missingLd = sawCanonical ? ldCandidates : [];
  const report = (list, what) => {
    if (list.length === 0) return;
    failures.push(
      `${list.length} route(s) ${what}:\n` +
        list
          .slice(0, 5)
          .map((r) => `      ${r}`)
          .join("\n"),
    );
  };
  report(missingTrail, "with no breadcrumb trail");
  report(missingLd, "with a visible trail but no BreadcrumbList JSON-LD");
  console.log(
    `check-routes: ${trailed.toLocaleString("en-US")} routes carry a breadcrumb trail · ` +
      `BreadcrumbList ${sawCanonical ? "asserted" : "skipped (no SITE_URL in this build)"}`,
  );
}

// ------------------------------- 5. one page per routable document, and no orphans
//
// The strongest invariant the build can assert about the handle scheme without recomputing it:
// a site's catalog says how many of its files are routable, and exactly that many permalink
// pages must exist. Too few means a cited document lost its page; too many means the routing
// filter let machine exhaust back into the URL space.
//
// This guard finds its sites by the documents landing, so it is only as good as the address it
// looks for. #2359 moved that landing from `/site/documents` to `/record/documents`; the pattern
// here kept the old one, matched no route, looped zero times and reported nothing — a pass
// indistinguishable from a clean build. Two things now keep that from recurring: the address is
// `DOCS_LANDING`, shared with the page-weight guard above so the two cannot disagree about where
// the document layer lives; and the guard is checked from BOTH ends — a site with permalink
// pages and no catalog it was counted against is a failure, and so is a build that carries
// permalink pages while this guard counted none.
function checkPermalinkCoverage() {
  const landing = new RegExp(`^network/([^/]+)/${DOCS_LANDING}$`);
  const builtPages = (site) => {
    const docDir = join(DIST, "network", site, "doc");
    return existsSync(docDir)
      ? readdirSync(docDir).filter((d) => existsSync(join(docDir, d, "index.html"))).length
      : 0;
  };
  const checked = new Set();
  let matched = 0;
  let pages = 0;
  let unrouted = 0;
  for (const { route } of all) {
    const m = landing.exec(route);
    if (!m) continue;
    const site = m[1];
    checked.add(site);
    const catalogPath = join(DIST, "network", site, DOCS_LANDING, "catalog.json");
    if (!existsSync(catalogPath)) {
      failures.push(`${site}: documents landing built but no catalog.json beside it`);
      continue;
    }
    const { rows } = JSON.parse(readFileSync(catalogPath, "utf-8"));
    // `x` carries the non-routable reason; "" means this file gets a page.
    const expected = rows.filter((r) => r.x === "").length;
    const built = builtPages(site);
    if (built !== expected) {
      failures.push(
        `${site}: ${expected.toLocaleString("en-US")} routable documents but ` +
          `${built.toLocaleString("en-US")} permalink page(s) — ` +
          (built < expected ? "a cited document lost its page" : "a non-routable file gained one"),
      );
    } else {
      matched++;
      pages += built;
      unrouted += rows.length - expected;
    }
  }

  // The other end: every site that built permalink pages must have been counted above. This is
  // the half that would have caught the stale address — it starts from the pages, which exist
  // whatever the landing is called.
  const networkDir = join(DIST, "network");
  const uncounted = existsSync(networkDir)
    ? readdirSync(networkDir).filter((site) => !checked.has(site) && builtPages(site) > 0)
    : [];
  if (uncounted.length > 0) {
    failures.push(
      `${uncounted.length} site(s) built document permalink pages but no documents landing at ` +
        `/network/<site>/${DOCS_LANDING}/ to count them against — if the landing moved, move ` +
        `DOCS_LANDING with it: ${uncounted.slice(0, 5).join(", ")}`,
    );
  }
  console.log(
    `check-routes: ${pages.toLocaleString("en-US")} document permalink pages match their catalogs ` +
      `on ${matched} of ${checked.size} site(s) · ${unrouted.toLocaleString("en-US")} catalogued but not routed`,
  );
}
checkPermalinkCoverage();

// ------------------------------------------------ 6. search coverage (#1890)
//
// "Search coverage is a stated, tested fraction of content routes, not an accident." Before #1890
// the index held 531 rows against 4,078 routes — 13% — and nothing measured it, so nothing said so.
//
// The statement lives in `packages/core/src/searchCoverage.ts` and ships as `/search-coverage.json`;
// this reads it out of the build rather than keeping a second copy, for the same reason this file
// doesn't reimplement `documentId`. Content routes are the built routes minus the families declared
// `not-content` or `represented`; a family declared `gap` stays in the denominator on purpose, so a
// known miss lowers the number instead of being defined away.
function checkSearchCoverage() {
  const declPath = join(DIST, "search-coverage.json");
  if (!existsSync(declPath)) {
    failures.push("no search-coverage.json in the build — the coverage declaration didn't emit");
    return;
  }
  const { families, floor, shardGzipBudget, shards } = JSON.parse(readFileSync(declPath, "utf-8"));

  // Every shard the declaration says this build owes: the network-global one at the root, plus one
  // per site that publishes rows of its own — the selectable sites and, since #1907, any peer
  // publishing a held walk. Compared as a SET, not a count — one site's shard silently ceasing to
  // emit leaves the others in place, so "at least two exist" would pass while that site's record
  // went unsearchable, which is exactly the state #1890 fixed.
  const missing = shards.filter((s) => !existsSync(join(DIST, s.replace(/^\//, ""))));
  if (missing.length > 0) {
    failures.push(
      `${missing.length} declared search shard(s) missing from the build — that site's record is ` +
        `unsearchable:\n${missing.map((s) => `      ${s}`).join("\n")}`,
    );
    return;
  }
  const shardPaths = shards.map((s) => join(DIST, s.replace(/^\//, "")));

  const indexed = new Set();
  let rows = 0;
  for (const p of shardPaths) {
    const raw = readFileSync(p);
    const shard = JSON.parse(raw.toString("utf-8"));
    if (shard.length === 0) {
      failures.push(`${relative(DIST, p)} is empty — every built site must ship a non-empty index`);
    }
    rows += shard.length;
    // A row's URL may carry an anchor (a section's TOC entry, an exhibit); the route is the part
    // before it. Normalized with a trailing slash to match `routes()`.
    for (const d of shard) {
      const path = d.url.split("#")[0].split("?")[0];
      indexed.add(path.endsWith("/") ? path : `${path}/`);
    }
    const gz = gzipSync(raw).length;
    if (gz > shardGzipBudget) {
      failures.push(
        `${relative(DIST, p)} is ${(gz / 1024).toFixed(0)} KB gzipped, over the ` +
          `${(shardGzipBudget / 1024).toFixed(0)} KB shard budget — a reader who typed two ` +
          "characters pays for this",
      );
    }
  }

  // A `gap` family stays in the denominator — that is what makes it a gap rather than an excuse.
  const excluded = families.filter((f) => f.verdict !== "gap").map((f) => new RegExp(f.pattern));
  const content = all.map(({ route }) => (route === "" ? "/" : `/${route}/`));
  const denominator = content.filter((r) => !excluded.some((re) => re.test(r)));
  // An empty denominator means the exclusions swallowed the build (a `.*` pattern would do it), and
  // 0/0 is NaN — which compares false against the floor and would report green while asserting
  // nothing at all. The guard has to fail loudly on the one input that makes it vacuous.
  if (denominator.length === 0) {
    failures.push(
      "search coverage has no content routes to measure — the declared families exclude every " +
        `built route (${all.length.toLocaleString("en-US")} of them). Check the patterns in ` +
        "packages/core/src/searchCoverage.ts.",
    );
    return;
  }
  const covered = denominator.filter((r) => indexed.has(r));
  const fraction = covered.length / denominator.length;

  if (fraction < floor) {
    const missed = denominator.filter((r) => !indexed.has(r));
    failures.push(
      `search covers ${(fraction * 100).toFixed(1)}% of ${denominator.length.toLocaleString("en-US")} ` +
        `content routes, under the declared ${(floor * 100).toFixed(0)}% floor. ` +
        `${missed.length.toLocaleString("en-US")} uncovered — index them, or declare the family in ` +
        "packages/core/src/searchCoverage.ts with a reason:\n" +
        missed
          .slice(0, 8)
          .map((r) => `      ${r}`)
          .join("\n"),
    );
  } else {
    const gaps = families.filter((f) => f.verdict === "gap").length;
    console.log(
      `check-routes: search covers ${(fraction * 100).toFixed(1)}% of ` +
        `${denominator.length.toLocaleString("en-US")} content routes · ` +
        `${rows.toLocaleString("en-US")} rows across ${shardPaths.length} shards · ` +
        `${gaps} declared gap${gaps === 1 ? "" : "s"}`,
    );
  }
}
checkSearchCoverage();

// ------------------------------------------- 6b. contextual leaves are actually linked (#1908)
//
// `nav.ts` lets a page opt out of the chrome by declaring itself a contextual leaf — real content
// reached from another page's body copy, with the carrier and the reason written down. That is a
// legitimate answer to "every built page must be reachable", and #1893 spent a whole issue proving
// that not everything belongs in a menu.
//
// It is also the easiest claim in the codebase to make falsely. "Reached from the records index"
// stays true only until somebody rewrites that paragraph, and nothing about the declaration would
// change — so the register would go on asserting reachability for a page that had become an orphan,
// which is worse than the silence it replaced, because now it reads as checked.
//
// So it is checked, against the built HTML rather than the source: at least one OTHER page must
// emit an href to the leaf. Deliberately not "the page named in `via`" — `via` is prose describing
// a carrier that may be a component rendered on many routes, and pinning it to one route would fail
// for the right reason on the wrong day. What must not happen is nobody linking it at all.
function checkContextualLeaves() {
  const declPath = join(DIST, "search-coverage.json");
  if (!existsSync(declPath)) return; // already reported by checkSearchCoverage
  const { contextual } = JSON.parse(readFileSync(declPath, "utf-8"));
  if (!Array.isArray(contextual) || contextual.length === 0) {
    failures.push(
      "search-coverage.json declares no contextual leaves — `contextualLeaves()` emitted nothing, " +
        "so this guard is asserting reachability for an empty set",
    );
    return;
  }
  // `href="…<leaf>"` with an optional trailing slash and an optional query/fragment: the submit
  // leaf is deep-linked as `…/submit?ref_kind=place&amp;…` from every record page that offers a
  // correction. Prefixed loosely so a non-empty deploy base still matches.
  const linkers = contextual.map((leaf) => ({
    ...leaf,
    re: new RegExp(`href="[^"]*${leaf.href.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}/?(?:["?#])`),
  }));
  const found = new Map(contextual.map((leaf) => [leaf.href, 0]));
  for (const { file, route } of all) {
    const html = readFileSync(file, "utf-8");
    for (const leaf of linkers) {
      // Its own page linking itself proves nothing — `/about/sustainability`'s footer used to be
      // the only thing pointing at `/about/data`, which is how that page went unreachable.
      if (`/${route}` === leaf.href || `/${route}/` === `${leaf.href}/`) continue;
      if (leaf.re.test(html)) found.set(leaf.href, found.get(leaf.href) + 1);
    }
  }
  const orphaned = contextual.filter((leaf) => found.get(leaf.href) === 0);
  if (orphaned.length > 0) {
    failures.push(
      `${orphaned.length} contextual leaf/leaves are linked from no other built page — they are ` +
        "orphans, not contextual. Restore the link, or drop the declaration in " +
        `packages/core/src/nav.ts:\n${orphaned.map((l) => `      ${l.href} — via ${l.via}`).join("\n")}`,
    );
    return;
  }
  console.log(
    `check-routes: ${contextual.length} contextual leaf/leaves carried by ` +
      `${contextual.map((l) => found.get(l.href)).join(" / ")} page(s)`,
  );
}
checkContextualLeaves();

// The desktop tier and mobile sheet share one navigation tree (#2575). Reject the
// old parallel sheet and a second flat copy nested inside the desktop tier. Locked
// desktop markers intentionally retain a phone-only link to their watch page.
function sharedNavigation(html) {
  const menus = html.match(/<nav class="sections"[^>]*>[\s\S]*?<\/nav>/g) ?? [];
  if (menus.length !== 1 || html.includes('class="nav-sheet"')) return false;
  const groups = menus[0].split(/<div class="sheet-group(?= |")/).slice(1);
  const primary = groups.filter((group) => group.startsWith(' primary"'));
  if (groups.length !== 3 || primary.length !== 1) return false;
  const links = primary[0].match(/<a class="sheet-link[ "]/g) ?? [];
  const locks = primary[0].match(/aria-disabled="true"/g) ?? [];
  return links.length === locks.length;
}

// -------------------------------------- 7. one shared switcher, no inline registry (#1893, #2573)
{
  const base = (process.env.BASE_PATH || "").replace(/\/+$/, "");
  const asset = "site-switcher.json";
  const routes = new Set(all.map(({ route }) => route));
  const problems = [];
  const ROW = /<a\b[^>]*\bclass="switcher-row(?: [^"]*)?"[^>]*>/g;
  const attr = (tag, key) => tag.match(new RegExp(`\\s${key}="([^"]*)"`))?.[1];
  // The no-JS network listing independently renders every registry entry. Check the
  // actual destinations as well as slugs so a swapped or broken link cannot pass.
  const expected = new Map();
  if (routes.has("network")) {
    const index = readFileSync(join(DIST, "network/index.html"), "utf8");
    for (const [tag] of index.matchAll(/<a\b[^>]*\bclass="nx-row(?: [^"]*)?"[^>]*>/g)) {
      const slug = attr(tag, "id");
      if (!slug || expected.has(slug) || !routes.has(`network/${slug}`))
        problems.push(`bad network index entry: ${slug}`);
      expected.set(slug, attr(tag, "href"));
    }
  }
  if (!expected.size) problems.push("missing network index rows");
  try {
    const { html } = JSON.parse(readFileSync(join(DIST, asset), "utf8"));
    if (html.match(/class="switcher-menu"/g)?.length !== 1 || !html.includes('id="switcher-filter"'))
      problems.push("expected one shared panel with a filter");
    const seen = new Set();
    for (const [tag] of html.matchAll(ROW)) {
      const slug = attr(tag, "data-site");
      const href = attr(tag, "href");
      if (seen.has(slug)) problems.push(`duplicate switcher row: ${slug}`);
      if (!expected.has(slug) || href !== expected.get(slug) || href !== `${base}/network/${slug}`)
        problems.push(`unexpected switcher destination: ${slug} → ${href}`);
      seen.add(slug);
    }
    for (const slug of expected.keys()) {
      if (!seen.has(slug)) problems.push(`missing switcher row: ${slug}`);
    }
  } catch (error) {
    problems.push(`cannot read ${asset}: ${error}`);
  }

  const redundantNav = [];
  let chromed = 0;
  for (const { file, route } of all) {
    const html = readFileSync(file, "utf8");
    if (html.match(ROW) || html.includes('class="switcher-menu"'))
      problems.push(`/${route} contains inline switcher markup`);
    if (!html.includes('class="topbar')) continue;
    chromed++;
    if (!sharedNavigation(html)) redundantNav.push(route);
    const panels = html.match(/<details class="site-switcher"[^>]*>[\s\S]*?<\/details>/g) ?? [];
    const panel = panels[0] ?? "";
    if (
      panels.length !== 1 ||
      attr(panel, "data-switcher-src") !== `${base}/${asset}` ||
      !panel.includes(`href="${base}/network"`)
    )
      problems.push(`/${route} needs one switcher with a network link and shared asset`);
    if (/switcher-menu-v2|switcher-row-v2|site-selector-v2|data-ssv2/.test(html))
      problems.push(`/${route} carries the retired switcher flag`);
  }
  if (redundantNav.length)
    failures.push(
      `${redundantNav.length} page(s) with missing or duplicated section navigation: ${redundantNav.slice(0, 5).join(", ")}`,
    );
  if (!chromed) problems.push("no built page carries the topbar");
  if (problems.length) failures.push(`site switcher: ${problems.slice(0, 8).join("; ")}`);
  console.log(`check-routes: shared switcher · ${chromed} chromed pages · ${expected.size} network sites`);
}

// ------------------------------------------------- 8. the deploy budget (#1894)
//
// "A CI check asserts file count and artifact size against a committed budget." The cap this is
// really about is Cloudflare's 20,000 files per deployment, which the build has no way of noticing
// until a deploy fails — and a deploy fails after review, after merge, on main.
//
// Counted over EVERY file in `dist/`, not just the routes: the `_astro` bundle, the search shards,
// the per-site catalogs and the `public/` passthrough all upload, and the cap does not care which
// of them is a page. `du` and `find` on the same tree are the reproduction.
{
  const files = [];
  const walk = (dir) => {
    for (const entry of readdirSync(dir)) {
      const p = join(dir, entry);
      const s = statSync(p);
      if (s.isDirectory()) walk(p);
      else files.push({ path: p, size: s.size });
    }
  };
  walk(DIST);
  for (const file of files) {
    if (/\.(bin|deflate|plt|plt\.xz)$/i.test(file.path))
      failures.push(`Simulation payload in static deployment: ${file.path}`);
  }
  const bytes = files.reduce((n, f) => n + f.size, 0);
  const mb = (n) => `${(n / 1024 / 1024).toFixed(0)} MB`;

  if (files.length > FILE_BUDGET) {
    failures.push(
      `${files.length.toLocaleString("en-US")} files in ${DIST}/, over the ` +
        `${FILE_BUDGET.toLocaleString("en-US")}-file budget (Cloudflare Pages caps a deployment at ` +
        `${PAGES_MAX_FILES.toLocaleString("en-US")}). Either the build grew a route family it ` +
        "shouldn't have, or the network gained a site and the budget in check-routes.mjs needs " +
        "raising — with a note saying which.",
    );
  }
  if (bytes > SIZE_BUDGET) {
    failures.push(
      `${DIST}/ is ${mb(bytes)}, over the ${mb(SIZE_BUDGET)} artifact budget. Every deploy uploads ` +
        "this. Find what got bigger before raising the number.",
    );
  }
  // Not a budget — Cloudflare refuses the upload outright above this.
  const oversize = files.filter((f) => f.size > PAGES_MAX_FILE_BYTES);
  if (oversize.length > 0) {
    failures.push(
      `${oversize.length} file(s) over the Pages ${mb(PAGES_MAX_FILE_BYTES)} per-file limit — the ` +
        `deploy will be REJECTED, not merely slow:\n` +
        oversize
          .slice(0, 5)
          .map((f) => `      ${mb(f.size)}  ${relative(DIST, f.path)}`)
          .join("\n"),
    );
  }
  const headroom = Math.floor((PAGES_MAX_FILES - files.length) / Math.max(1, files.length));
  console.log(
    `check-routes: deploy ${files.length.toLocaleString("en-US")} files · ${mb(bytes)} · ` +
      `budget ${FILE_BUDGET.toLocaleString("en-US")} / ${mb(SIZE_BUDGET)} · ` +
      `${headroom} more build(s) this size fit under the Pages ${PAGES_MAX_FILES.toLocaleString("en-US")}-file cap`,
  );
}

// ------------------------------- 9. every built route is reachable from another page (#1894)
//
// The acceptance criterion: "no orphaned non-auth route in the production build". Eight non-auth
// routes had zero inbound links when #1894 was written and fifty-five by the time it was worked —
// the difference is not rot, it is two sites being promoted, because most of them were routes a
// gate had already closed. `site/index.astro` stopped drawing a locked facet's door (#1886) and
// `search.ts` stopped indexing its row (#1908), and both were right; what neither could do is stop
// the page from being built. A lock nobody can reach asks nobody for anything.
//
// So this is the third consumer of every gate in `readiness.ts`, asserted from the outside: if the
// door is gone and the row is gone, the route has to be gone too. It is also the only guard that
// can catch the reverse — a real page that quietly loses its last link.
//
// `check-links.mjs` proves every href RESOLVES; this proves every route is POINTED AT. They are
// opposite directions over the same edge set and neither implies the other.
{
  // Both spellings of every route: Astro emits a route whose param carries a URL-special character
  // (the as-received public-record filenames with `#`, `&`, `%`) percent-encoded in the directory
  // name, while most hrefs are written literally. Indexing both ends the encoding question here
  // rather than at every lookup.
  const key = (r) => (r.endsWith("/") ? r.slice(0, -1) : r);
  const inbound = new Map();
  const alias = new Map();
  for (const { route } of all) {
    const k = key(route);
    inbound.set(k, 0);
    alias.set(k, k);
  }
  // Decoded spellings in a SECOND pass, and never over a real route: if some site ever emits both
  // `A %26 B` and `A & B`, the literal directory has to keep its own name, and only the spelling
  // nothing occupies becomes an alias.
  for (const k of [...inbound.keys()]) {
    try {
      const decoded = decodeURIComponent(k);
      if (decoded !== k && !alias.has(decoded)) alias.set(decoded, k);
    } catch {
      // A malformed escape sequence is not decodable; the as-written key still stands.
    }
  }

  // The same entity decode `check-links.mjs` does, and load-bearing for the same reason: the PRR
  // production tree has directories like `Contracts & Agreements`, whose href is emitted `&#38;`.
  // Undecoded, that `#` reads as a fragment delimiter and truncates the target to `Contracts &` —
  // so the link would go uncounted and the container it points at would be reported an orphan.
  // Numeric/named first, `&amp;` LAST, so `&amp;#38;` isn't decoded twice.
  const decodeEntities = (s) =>
    s
      .replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(Number(d)))
      .replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(Number.parseInt(h, 16)))
      .replace(/&quot;/g, '"')
      .replace(/&lt;/g, "<")
      .replace(/&gt;/g, ">")
      .replace(/&amp;/g, "&");

  const EXTERNAL = /^(https?:|mailto:|tel:|data:|javascript:|#)/i;
  for (const { file, route } of all) {
    const html = readFileSync(file, "utf-8");
    const self = key(route);
    for (const m of html.matchAll(/href="([^"]*)"/g)) {
      const raw = decodeEntities(m[1].trim());
      if (!raw || EXTERNAL.test(raw) || raw.startsWith("//") || !raw.startsWith("/")) continue;
      const target = key(raw.split(/[?#]/)[0].replace(/^\//, ""));
      let k = alias.get(target);
      if (k === undefined) {
        try {
          k = alias.get(decodeURIComponent(target));
        } catch {
          k = undefined;
        }
      }
      // A page linking ITSELF proves nothing — the canonical link, the trail's own leaf and the
      // switcher's current-site row all point home on every page, which would make every route
      // its own referrer and this guard vacuous.
      if (k === undefined || k === self) continue;
      inbound.set(k, inbound.get(k) + 1);
    }
  }

  const orphans = [...inbound]
    .filter(([, n]) => n === 0)
    .map(([r]) => r)
    .sort();
  // A forwarding stub is an orphan by construction — every internal link to a record goes through
  // `recordHref` and lands on the record itself. That is declared by the stub's own markup rather
  // than by a pattern here (see `forwardStubs`), and guard 10 is what makes it safe to excuse.
  const undeclared = orphans.filter(
    (r) => !forwardStubs.has(r) && !UNLINKED_BY_DESIGN.some((d) => d.pattern.test(r)),
  );
  // The converse is a defect, and only this guard can see it: a page that LINKS to a stub is
  // sending a reader through a client-side forward to reach a record it could have named directly.
  const linkedStubs = [...forwardStubs.keys()].filter((r) => (inbound.get(key(r)) ?? 0) > 0).sort();
  if (linkedStubs.length > 0) {
    failures.push(
      `${linkedStubs.length} forwarding stub(s) are linked from another page — link the record ` +
        "through `recordHref` (`@watermark/core/recordRoute`) instead of its old leaf:\n" +
        linkedStubs
          .slice(0, 10)
          .map((r) => `      /${r}`)
          .join("\n"),
    );
  }
  if (undeclared.length > 0) {
    failures.push(
      `${undeclared.length} built route(s) are linked from no other page. Link them, stop building ` +
        "them, or declare them in check-routes.mjs's UNLINKED_BY_DESIGN with the reason:\n" +
        undeclared
          .slice(0, 10)
          .map((r) => `      /${r}`)
          .join("\n"),
    );
  }
  // A declaration that no longer matches an orphan is a decision about a route that has since been
  // linked or deleted. Left standing it would silently excuse the NEXT route that matches it.
  const stale = UNLINKED_BY_DESIGN.filter((d) => !orphans.some((r) => d.pattern.test(r)));
  if (stale.length > 0) {
    failures.push(
      `${stale.length} UNLINKED_BY_DESIGN entr(ies) match no orphan in this build — the route is ` +
        `linked or gone, so the exemption should be too:\n` +
        stale.map((d) => `      ${d.pattern}`).join("\n"),
    );
  }
  if (undeclared.length === 0 && stale.length === 0) {
    const byRule = orphans.filter((r) => !forwardStubs.has(r)).length;
    console.log(
      `check-routes: every route reachable · ${byRule} declared unlinked ` +
        `(${UNLINKED_BY_DESIGN.length} rule${UNLINKED_BY_DESIGN.length === 1 ? "" : "s"}) · ` +
        `${orphans.length - byRule} forwarding stubs unlinked by construction`,
    );
  }
}

// ------------------------------- 10. every forwarding stub lands on a real anchor
//
// A record's old leaf forwards to the record's anchor on its source document's page. The forward
// is a `<meta refresh>` — not a 301 — because Cloudflare Pages caps `_redirects` at 2,000 static
// rules and, unlike a document handle, a record → document mapping cannot be recomputed at the
// edge. So the stub is the only thing keeping a citation printed before the unified page alive,
// and `check-links.mjs` cannot vouch for it: that script resolves the PATH of an href and stops at
// the `#`. A stub that forwarded to a real page with no such anchor would pass every other guard
// and silently drop the reader at the top of an 800-page bundle.
//
// So this checks the whole address: the page exists, the anchor is an element id on it, and the
// stub's visible link (what a reader without the refresh clicks) names the same URL.
{
  const BASE = (process.env.BASE_PATH || "").replace(/\/+$/, "");
  const bad = [];
  for (const [route, url] of forwardStubs) {
    if (!url) {
      bad.push(`/${route} — declares a forward but its <meta refresh> carries no url`);
      continue;
    }
    const [path, anchor = ""] = url.split("#");
    let sitePath = path;
    if (BASE && (sitePath === BASE || sitePath.startsWith(`${BASE}/`)))
      sitePath = sitePath.slice(BASE.length);
    const target = join(DIST, sitePath.replace(/^\//, ""), "index.html");
    if (!/^\/network\/[^/]+\/doc\/[^/]+\/$/.test(sitePath) || !existsSync(target)) {
      bad.push(`/${route} → ${url} — not a built document page`);
      continue;
    }
    if (anchor === "" || !readFileSync(target, "utf-8").includes(` id="${anchor}"`)) {
      bad.push(`/${route} → ${url} — the document page has no element with that id`);
      continue;
    }
    const own = readFileSync(join(DIST, route, "index.html"), "utf-8");
    const link = /<a\b[^>]*\bdata-forward-to\b[^>]*>/i.exec(own);
    const href = link ? /\bhref="([^"]*)"/i.exec(link[0]) : null;
    if (!href) {
      bad.push(`/${route} — no visible link to its forward target (a reader with refresh off is stranded)`);
    } else if (href[1] !== url) {
      bad.push(`/${route} — its visible link (${href[1]}) and its <meta refresh> (${url}) disagree`);
    }
  }
  if (bad.length > 0) {
    failures.push(
      `${bad.length} forwarding stub(s) do not land on their record:\n` +
        bad
          .slice(0, 10)
          .map((b) => `      ${b}`)
          .join("\n"),
    );
  } else {
    console.log(
      `check-routes: ${forwardStubs.size.toLocaleString("en-US")} forwarding stubs, ` +
        "each landing on its record's anchor",
    );
  }
}

if (failures.length === 0) {
  console.log(`check-routes: OK — ${all.length.toLocaleString("en-US")} routes within budget.`);
  process.exit(0);
}

console.error(`check-routes: ${failures.length} failure(s):`);
for (const f of failures) console.error(`  ✗ ${f}`);
process.exit(1);
