// Build-time sharding for feeds past Cloudflare's 25 MiB per-file limit (publish-by-default,
// 2026-12-17). Pure helpers: the split, the canonical body, and the int8 vector encoding the
// Worker's decodeEmbedding reads back.
import { describe, expect, it } from "vitest";
import { cosineScore } from "@watermark/functions/api/_lib/retrieval";
import { decodeEmbedding } from "@watermark/functions/api/_lib/shardedJson";
import { canonicalBody, quantizeEmbeddings, shardRows } from "./shardedFeed";

describe("shardRows", () => {
  it("keeps every row, in order, with each shard under the byte cap", () => {
    const rows = Array.from({ length: 50 }, (_, i) => ({ i, text: "x".repeat(90) }));
    const shards = shardRows(rows, 1_000);
    expect(shards.length).toBeGreaterThan(1);
    expect(shards.flat()).toEqual(rows);
    for (const s of shards) expect(Buffer.byteLength(JSON.stringify(s))).toBeLessThanOrEqual(1_000);
  });

  it("yields one empty shard for an empty feed", () => {
    expect(shardRows([])).toEqual([[]]);
  });
});

describe("canonicalBody", () => {
  it("serves a single shard as the plain array (unchanged contract)", () => {
    expect(canonicalBody([[1, 2]], "/feeds/x")).toEqual([1, 2]);
  });

  it("serves an index when there are several", () => {
    expect(canonicalBody([[1], [2, 3]], "/feeds/x")).toEqual({
      shards: ["/feeds/x/0.json", "/feeds/x/1.json"],
      count: 3,
    });
  });
});

describe("quantizeEmbeddings", () => {
  it("round-trips through the Worker decoder with the cosine ranking intact", () => {
    const raw = Array.from({ length: 384 }, (_, i) => Math.sin(i));
    const norm = Math.hypot(...raw);
    const v = raw.map((x) => x / norm);
    const [wire] = quantizeEmbeddings([{ id: "a", embedding: v }]);
    const decoded = decodeEmbedding(wire);
    expect(decoded).not.toBeNull();
    expect(cosineScore(decoded ?? [], v)).toBeGreaterThan(0.999);
    expect(wire.q8.length).toBeLessThan(JSON.stringify(v).length / 10);
  });
});
