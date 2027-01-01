// Workspace-shorthand guard for the built site (#2521).
//
// Residents are the main audience, and three kinds of label mean nothing to one: a bare tracker
// number (`#903`, `issue 903`), a lead id (`WATER-50K-VS-600K`), and a raw `.yaml` path. Each
// reaches a page the same way: a feed string printed as it came. This reads the visible text of
// every page in `dist/` and fails on a tracker number or a lead id in it, and on a path on the
// record hub, the leads board and the gap inventory.
//
// It reads the artifact for the reason `check-site-scope` does: the string that leaks is in a feed
// or a README, so no search of the templates finds it.
//
// The definition of a tracker number is `trackerRef` in `@watermark/core`, the same one the pages
// are rendered through, so the guard and the fix cannot disagree. Lead ids come from the leads
// boards in the build itself.
//
// Run after `astro build`:  node scripts/check-reader-text.mjs  (pnpm run check:reader-text)

import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join, relative, sep } from "node:path";
import { trackerRef } from "../packages/core/src/readerText.ts";

const DIST = process.env.CHECK_READER_TEXT_DIST || "dist";

/**
 * Pages that print a source's own words, where `#4` or `Motion #113` is the source's number and
 * must stay as written. An entry is a claim that the page transcribes; do not add one to get a
 * page of our own prose past the check.
 */
const TRANSCRIBED = [
  /^network\/[^/]+\/doc\//, // a document and the records read out of it
  /^network\/[^/]+\/record\/(?:records|documents|legal)(?:\/|$)/,
  /^network\/[^/]+\/timeline\//, // events as the minutes word them
];

/** The pages where a file path may not be the label (#2521). */
const NO_RAW_PATHS = /^network\/[^/]+\/(?:record|leads|study\/f\/[^/]+\/missing)\/index\.html$/;
const RAW_PATH = /(?:[\w-]+\/)+[\w.-]+\.ya?ml\b/;

function* pages(dir) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const path = join(dir, entry.name);
    if (entry.isDirectory()) yield* pages(path);
    else if (entry.name.endsWith(".html")) yield path;
  }
}

const NAMED = { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'", nbsp: " " };
const decode = (s) =>
  s
    .replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(Number.parseInt(h, 16)))
    .replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(Number(d)))
    .replace(/&(amp|lt|gt|quot|apos|nbsp);/g, (_, n) => NAMED[n]);

/** The rest of a tag. A quoted value may hold a `>` (`data-source="sos/<site>/"`). */
const REST = `(?:"[^"]*"|'[^']*'|[^"'>])*>`;
const BLOCK_TAG = new RegExp(
  String.raw`</?(?:p|div|li|ul|ol|td|th|tr|h\d|section|article|dt|dd|summary|figcaption|br)\b${REST}`,
  "g",
);
const TAG = new RegExp(`<${REST}`, "g");

/** Every run of text a reader sees, one per block element, so two table cells never read as one. */
function visibleBlocks(html) {
  return (
    html
      .replace(/<head\b[\s\S]*?<\/head>|<!--[\s\S]*?-->/g, "")
      // A code span that is only a tracker number is a label, not code.
      .replace(/<code\b[^>]*>(#\d{2,4}(?:\s*\/\s*#\d{2,4})*)<\/code>/g, "$1")
      .replace(/<(script|style|template|code|pre|svg)\b[\s\S]*?<\/\1>/g, " ")
      .replace(BLOCK_TAG, "\n")
      .replace(TAG, "")
      .split("\n")
      .map((line) => decode(line).trim())
      .filter(Boolean)
  );
}

if (!existsSync(DIST)) {
  console.error(`check-reader-text: no ${DIST}/ — run \`astro build\` first.`);
  process.exit(2);
}

const all = [...pages(DIST)].map((file) => ({ file, route: relative(DIST, file).split(sep).join("/") }));

const leadIds = new Set();
for (const { file, route } of all) {
  if (!/^network\/[^/]+\/leads\/index\.html$/.test(route)) continue;
  for (const m of readFileSync(file, "utf8").matchAll(/<article id="([^"]+)" class="lead\b/g)) {
    // An id with no hyphen (`COOLING`) is a word when met in prose.
    if (m[1].includes("-")) leadIds.add(m[1]);
  }
}

const found = [];
let checked = 0;
for (const { file, route } of all) {
  if (TRANSCRIBED.some((re) => re.test(route))) continue;
  checked++;
  for (const block of visibleBlocks(readFileSync(file, "utf8"))) {
    const report = (kind, hit) => {
      // `issue 1461` is reported as `#1461`, so look for the digits.
      const at = Math.max(0, block.indexOf(hit.replace("#", "")) - 50);
      found.push({ route, kind, hit, context: block.slice(at, at + 120) });
    };
    const ref = trackerRef(block);
    if (ref) report("tracker number", ref);
    for (const m of block.matchAll(/(?<![\w./-])[A-Z0-9]+(?:-[A-Z0-9]+)+(?![\w/-])/g)) {
      if (leadIds.has(m[0])) report("lead id", m[0]);
    }
    if (NO_RAW_PATHS.test(route)) {
      const path = RAW_PATH.exec(block);
      if (path) report("file path", path[0]);
    }
  }
}

if (found.length === 0) {
  console.log(
    `check-reader-text: OK — no workspace shorthand on ${checked} pages (${leadIds.size} lead ids known).`,
  );
  process.exit(0);
}
console.error(`check-reader-text: ${found.length} label(s) a reader cannot follow:`);
for (const f of found.slice(0, 40)) console.error(`  ✗ ${f.route}\n      ${f.kind} ${f.hit}: …${f.context}…`);
if (found.length > 40) console.error(`  (+${found.length - 40} more)`);
console.error("\nPrint the string through <ReaderText> (src/components/ReaderText.astro), or fix the prose.");
process.exit(1);
