import type { APIRoute } from "astro";
import type { EmbeddingEntry } from "@watermark/functions/api/_lib/retrieval";
import { canonicalBody, feedShards, jsonResponse, quantizeEmbeddings } from "~/lib/shardedFeed";

// Static endpoint: emits `/feeds/passage-embeddings.json` at build time (#1589) — the
// all-MiniLM-L6-v2 vector companion to the passages index, fetched by search_passages for the
// hybrid BM25 + vector rank. Vectors ship int8-quantized (`q8`) and, past the per-file limit,
// sharded under `/feeds/passage-embeddings/<n>.json` (~/lib/shardedFeed). Empty for offline /
// `--no-embeddings` builds, in which case the tool degrades to BM25-only.
export const GET: APIRoute = () =>
  jsonResponse(
    canonicalBody(
      feedShards<EmbeddingEntry>("passage-embeddings", quantizeEmbeddings),
      "/feeds/passage-embeddings",
    ),
  );
