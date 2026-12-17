import type { APIRoute, GetStaticPaths } from "astro";
import { feedShards, jsonResponse } from "~/lib/shardedFeed";

// Shard files behind `/feeds/passages.json` when the index exceeds one file (~/lib/shardedFeed).
// No route is emitted for a feed that fits in one file — the canonical URL serves it whole.
export const getStaticPaths: GetStaticPaths = () => {
  const shards = feedShards("passages");
  return shards.length <= 1 ? [] : shards.map((_, i) => ({ params: { shard: String(i) }, props: { i } }));
};

export const GET: APIRoute = ({ props }) => jsonResponse(feedShards("passages")[(props as { i: number }).i]);
