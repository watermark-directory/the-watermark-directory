import type { APIRoute, GetStaticPaths } from "astro";
import type { EmbeddingEntry } from "@watermark/functions/api/_lib/retrieval";
import { feedShards, jsonResponse, quantizeEmbeddings } from "~/lib/shardedFeed";

// Shard files behind `/feeds/passage-embeddings.json` when the vectors exceed one file.
const shards = () => feedShards<EmbeddingEntry>("passage-embeddings", quantizeEmbeddings);

export const getStaticPaths: GetStaticPaths = () => {
  const all = shards();
  return all.length <= 1 ? [] : all.map((_, i) => ({ params: { shard: String(i) }, props: { i } }));
};

export const GET: APIRoute = ({ props }) => jsonResponse(shards()[(props as { i: number }).i]);
