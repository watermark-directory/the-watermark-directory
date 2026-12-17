/**
 * Emit a large bundle feed as shards under Cloudflare Pages' 25 MiB per-file limit (2026-12-17).
 *
 * Publishing every document grew Lima's passage index to 31.6 MB of text and ~100 MB of float
 * vectors, and Pages refuses the whole deploy over one oversized file. So a feed whose JSON exceeds
 * {@link SHARD_MAX_BYTES} is served as a small index at its canonical URL —
 * `{ "shards": ["/feeds/<name>/0.json", …], "count": N }` — plus the shard files; a small feed
 * stays a plain array, byte-identical to before. The Worker reads both shapes
 * (`@watermark/functions/api/_lib/shardedJson`).
 *
 * Vectors are additionally int8-quantized (`q8`, base64) by {@link quantizeEmbeddings}: an
 * L2-normalised vector's components all lie in [-1, 1], so `round(v * 127)` keeps the cosine
 * ranking and is ~16x smaller than the JSON float form.
 */
import { activeSite, hasFeed, loadFeed } from "@watermark/core/bundle";

/** Well under the 25 MiB hard limit, so a shard never lands near it as rows grow. */
export const SHARD_MAX_BYTES = 8 * 1024 * 1024;

/** Split rows into consecutive groups whose serialised JSON array stays under `maxBytes`. */
export function shardRows<T>(rows: readonly T[], maxBytes: number = SHARD_MAX_BYTES): T[][] {
  const shards: T[][] = [];
  let current: T[] = [];
  let size = 2; // "[]"
  for (const row of rows) {
    const bytes = Buffer.byteLength(JSON.stringify(row), "utf8") + 1; // + separating comma
    if (current.length > 0 && size + bytes > maxBytes) {
      shards.push(current);
      current = [];
      size = 2;
    }
    current.push(row);
    size += bytes;
  }
  if (current.length > 0 || shards.length === 0) shards.push(current);
  return shards;
}

/** What the canonical URL serves: the rows themselves, or a shard index. */
export function canonicalBody<T>(
  shards: readonly T[][],
  base: string,
): T[] | { shards: string[]; count: number } {
  if (shards.length <= 1) return shards[0] ?? [];
  return {
    shards: shards.map((_, i) => `${base}/${i}.json`),
    count: shards.reduce((n, s) => n + s.length, 0),
  };
}

/** int8-quantize L2-normalised float vectors into `{ id, q8 }` wire rows. */
export function quantizeEmbeddings(
  rows: readonly { id: string; embedding: ArrayLike<number> }[],
): { id: string; q8: string }[] {
  return rows.map(({ id, embedding }) => {
    const bytes = new Int8Array(embedding.length);
    for (let i = 0; i < embedding.length; i++) {
      bytes[i] = Math.max(-127, Math.min(127, Math.round(embedding[i] * 127)));
    }
    return { id, q8: Buffer.from(bytes.buffer).toString("base64") };
  });
}

const memo = new Map<string, unknown[][]>();

/**
 * The shards of a bundle feed for the active site, memoised per build: every shard route and the
 * canonical route read the same split, so the feed is loaded and measured once.
 */
export function feedShards<T>(name: string, transform: (rows: T[]) => unknown[] = (r) => r): unknown[][] {
  const key = `${activeSite()}:${name}`;
  let shards = memo.get(key);
  if (!shards) {
    const rows = hasFeed(name) ? loadFeed<T[]>(name) : [];
    shards = shardRows(transform(rows));
    memo.set(key, shards);
  }
  return shards;
}

export function jsonResponse(body: unknown): Response {
  return new Response(JSON.stringify(body), {
    headers: { "content-type": "application/json; charset=utf-8" },
  });
}
