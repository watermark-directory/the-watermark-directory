// Read a build-time JSON array asset that may be split into shards (publish-by-default,
// 2026-12-17). Cloudflare Pages refuses any single file over 25 MiB, and once every document
// became public Lima's passage index alone was 31.6 MB of text and ~100 MB of float vectors. So
// a large feed is emitted as a small index — `{ "shards": ["/feeds/passages/0.json", …] }` — plus
// shard files, and a small one stays a plain array. This reads either shape.
//
// Vectors may also arrive int8-quantized (`q8`, base64): an L2-normalised all-MiniLM-L6-v2
// vector has every component in [-1, 1], so `round(v * 127)` loses nothing a cosine ranking can
// see, and it is ~16x smaller than the JSON float form. `decodeEmbedding` returns a Float32Array
// either way — 12k Lima passages cost ~19 MB of isolate memory rather than ~37 MB of doubles.

import { fetchWithTimeout } from "./http";

/** The index shape a sharded feed emits at its canonical URL. */
export interface ShardIndex {
  shards: string[];
  count?: number;
}

function isShardIndex(value: unknown): value is ShardIndex {
  return (
    typeof value === "object" &&
    value !== null &&
    !Array.isArray(value) &&
    Array.isArray((value as ShardIndex).shards) &&
    (value as ShardIndex).shards.every((s) => typeof s === "string")
  );
}

/**
 * Fetch a JSON array asset, following a shard index if the asset is one. Returns null on a 404
 * of the canonical URL (the feed is absent). Throws on any other failure, including a missing
 * shard — a partial index would silently drop documents from search, which is worse than an error.
 */
export async function fetchJsonArray<T>(url: string, label: string): Promise<T[] | null> {
  const res = await fetchWithTimeout(url);
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(`${label} fetch failed: ${res.status}`);
  const body: unknown = await res.json();
  if (Array.isArray(body)) return body as T[];
  if (!isShardIndex(body)) throw new Error(`${label} is neither an array nor a shard index`);
  const parts = await Promise.all(
    body.shards.map(async (shard) => {
      const shardUrl = new URL(shard, url).toString();
      const r = await fetchWithTimeout(shardUrl);
      if (!r.ok) throw new Error(`${label} shard ${shard} fetch failed: ${r.status}`);
      const rows: unknown = await r.json();
      if (!Array.isArray(rows)) throw new Error(`${label} shard ${shard} is not an array`);
      return rows as T[];
    }),
  );
  return parts.flat();
}

/** An embedding row as shipped: float form, or int8-quantized base64 (`q8`). */
export interface WireEmbedding {
  id: string;
  embedding?: number[];
  q8?: string;
}

/** Decode one shipped vector to a Float32Array; null when the row carries neither form. */
export function decodeEmbedding(row: WireEmbedding): Float32Array | null {
  if (Array.isArray(row.embedding)) return Float32Array.from(row.embedding);
  if (typeof row.q8 !== "string") return null;
  const bin = atob(row.q8);
  const out = new Float32Array(bin.length);
  for (let i = 0; i < bin.length; i++) {
    const byte = bin.charCodeAt(i);
    out[i] = (byte > 127 ? byte - 256 : byte) / 127;
  }
  return out;
}
