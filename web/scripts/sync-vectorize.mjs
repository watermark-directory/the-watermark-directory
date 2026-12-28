// Make a Vectorize index hold exactly the vectors `watermark passages-index` wrote.
//
//   node scripts/sync-vectorize.mjs <index> <passage-vectors.ndjson>
//
// `wrangler vectorize upsert` alone never removes anything, so the vectors of a withdrawn document
// would stay. The Worker drops them at query time (they join to no D1 row), but only after they
// have used up some of a query's 100 candidates. This lists what the index holds, upserts the new
// file, then deletes the difference.
//
// It also makes sure the `doc_key` metadata index exists BEFORE the upsert: Vectorize indexes
// metadata only for vectors written after the metadata index was created.
//
// Credentials come from the environment, as for any wrangler command.

import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const PROPERTY = "doc_key";
/** Vectorize lists at most 1,000 ids a page. */
const LIST_PAGE = 1000;
const DELETE_BATCH = 500;

/** The vector ids in an NDJSON load file. */
export function idsIn(ndjson) {
  return ndjson
    .split("\n")
    .filter((line) => line.trim())
    .map((line) => JSON.parse(line).id);
}

/**
 * @param {string} index
 * @param {string} file
 * @param {(args: string[]) => string} wrangler runs `wrangler vectorize <args>`, returns its stdout
 * @returns {{ loaded: number, deleted: number }}
 */
export function syncVectorize(index, file, wrangler) {
  const current = new Set(idsIn(readFileSync(file, "utf8")));
  // An empty file means the build went wrong; syncing to it would empty the live index.
  if (current.size === 0) throw new Error(`${file} holds no vectors; refusing to clear ${index}`);

  const properties = JSON.parse(wrangler(["list-metadata-index", index, "--json"]) || "[]");
  if (!properties.some((p) => p.propertyName === PROPERTY)) {
    wrangler(["create-metadata-index", index, `--propertyName=${PROPERTY}`, "--type=string"]);
  }

  const stale = [];
  let cursor = null;
  do {
    const args = ["list-vectors", index, `--count=${LIST_PAGE}`, "--json"];
    if (cursor) args.push(`--cursor=${cursor}`);
    const page = JSON.parse(wrangler(args));
    for (const { id } of page.vectors) if (!current.has(id)) stale.push(id);
    cursor = page.isTruncated ? page.nextCursor : null;
  } while (cursor);

  wrangler(["upsert", index, `--file=${file}`]);
  for (let i = 0; i < stale.length; i += DELETE_BATCH) {
    wrangler(["delete-vectors", index, "--ids", ...stale.slice(i, i + DELETE_BATCH)]);
  }
  return { loaded: current.size, deleted: stale.length };
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const [index, file] = process.argv.slice(2);
  if (!index || !file) {
    console.error("usage: node scripts/sync-vectorize.mjs <index> <passage-vectors.ndjson>");
    process.exit(2);
  }
  const { loaded, deleted } = syncVectorize(index, file, (args) =>
    execFileSync("wrangler", ["vectorize", ...args], {
      encoding: "utf8",
      maxBuffer: 64 * 1024 * 1024,
      stdio: ["ignore", "pipe", "inherit"],
    }),
  );
  console.log(`sync-vectorize: ${index} holds ${loaded} vectors; deleted ${deleted} withdrawn`);
}
