import { readdirSync, statSync } from "node:fs";
import { extname, join } from "node:path";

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
 * Offline CI omits embedding vectors. The Pages workflow checks the full export
 * independently before upload, using these same limits (#2576).
 */
const FILE_BUDGET = 6_400;
const SIZE_BUDGET = 545 * 1024 * 1024;
/** Cloudflare's own per-file hard limit — not a budget, an upload failure. */
const PAGES_MAX_FILE_BYTES = 25 * 1024 * 1024;
/** Cloudflare's own per-deployment file cap, quoted so the headroom below is checkable. */
const PAGES_MAX_FILES = 20_000;

const count = (n) => n.toLocaleString("en-US");
const size = (bytes) => `${(bytes / 1024 / 1024).toFixed(2)} MiB (${count(bytes)} bytes)`;

// Count the upload tree itself, including .well-known and all other hidden paths.
// File metadata suffices even for large vector indexes and sparse test files.
export function checkDeployBudget(dist) {
  const files = [];
  const failures = [];
  const byType = new Map();
  let bytes = 0;
  for (const path of readdirSync(dist, { recursive: true })) {
    const stat = statSync(join(dist, path));
    if (stat.isDirectory()) continue;
    files.push({ path, bytes: stat.size });
    bytes += stat.size;
    const type = extname(path) || "(no extension)";
    byType.set(type, (byType.get(type) ?? 0) + stat.size);
    if (/\.(bin|deflate|plt|plt\.xz)$/i.test(path))
      failures.push(`Simulation payload in static deployment: ${path}`);
    if (stat.size > PAGES_MAX_FILE_BYTES)
      failures.push(
        `Upload REJECTED: ${path} is ${size(stat.size)}, over the Pages per-file limit of ${size(PAGES_MAX_FILE_BYTES)}`,
      );
  }
  if (!files.length) failures.push(`No files in ${dist}/`);
  if (files.length > FILE_BUDGET)
    failures.push(
      `${count(files.length)} files in ${dist}/, over the ${count(FILE_BUDGET)}-file budget (Cloudflare Pages cap: ${count(PAGES_MAX_FILES)})`,
    );
  if (bytes > SIZE_BUDGET)
    failures.push(
      `${dist}/ is ${size(bytes)}, over the ${SIZE_BUDGET / 1024 / 1024} MiB artifact budget (${count(SIZE_BUDGET)} bytes)`,
    );

  files.sort((a, b) => b.bytes - a.bytes || a.path.localeCompare(b.path));
  const measurement = `${count(files.length)} files · ${size(bytes)} · budget ${count(FILE_BUDGET)} files / ${size(SIZE_BUDGET)} · per file ${size(PAGES_MAX_FILE_BYTES)}`;
  return {
    measurement,
    failures,
    types: [...byType]
      .sort((a, b) => b[1] - a[1])
      .slice(0, 5)
      .map(([type, total]) => `${size(total)}  ${type}`),
    largest: files.slice(0, 10).map((file) => `${size(file.bytes)}  ${file.path}`),
  };
}
