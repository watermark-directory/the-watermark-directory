// The Vectorize reload (scripts/sync-vectorize.mjs) against a stubbed wrangler: withdrawn vectors
// are deleted, the metadata index precedes the upsert, and an empty build never clears the store.

import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { syncVectorize } from "../../scripts/sync-vectorize.mjs";

function loadFile(ids: string[]): string {
  const file = join(mkdtempSync(join(tmpdir(), "vectorize-")), "v.ndjson");
  writeFileSync(file, ids.map((id) => `${JSON.stringify({ id, values: [0.1] })}\n`).join(""));
  return file;
}

function stub(held: string[], indexed: string[], pageSize = 2) {
  const calls: string[][] = [];
  const run = (args: string[]): string => {
    calls.push(args);
    if (args[0] === "list-metadata-index")
      return JSON.stringify(indexed.map((propertyName) => ({ propertyName })));
    if (args[0] === "list-vectors") {
      const from = Number(args.find((a) => a.startsWith("--cursor="))?.slice(9) ?? 0);
      const isTruncated = from + pageSize < held.length;
      return JSON.stringify({
        vectors: held.slice(from, from + pageSize).map((id) => ({ id })),
        isTruncated,
        nextCursor: isTruncated ? String(from + pageSize) : null,
      });
    }
    return "";
  };
  return { calls, run };
}

describe("syncVectorize", () => {
  it("deletes what the new load no longer holds, across list pages", () => {
    const { calls, run } = stub(["a", "gone-1", "b", "c", "gone-2"], ["doc_key"]);
    expect(syncVectorize("idx", loadFile(["a", "b", "c", "d"]), run)).toEqual({ loaded: 4, deleted: 2 });
    expect(calls.at(-1)).toEqual(["delete-vectors", "idx", "--ids", "gone-1", "gone-2"]);
    expect(calls.map((c) => c[0])).not.toContain("create-metadata-index");
  });

  it("creates the metadata index before the first upsert", () => {
    const { calls, run } = stub([], []);
    syncVectorize("idx", loadFile(["a"]), run);
    const order = calls.map((c) => c[0]);
    expect(order.indexOf("create-metadata-index")).toBeGreaterThan(-1);
    expect(order.indexOf("create-metadata-index")).toBeLessThan(order.indexOf("upsert"));
    expect(order).not.toContain("delete-vectors");
  });

  it("refuses an empty load file", () => {
    const { calls, run } = stub(["a"], ["doc_key"]);
    expect(() => syncVectorize("idx", loadFile([]), run)).toThrow(/no vectors/);
    expect(calls).toEqual([]);
  });
});
