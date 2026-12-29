import type { APIRoute } from "astro";
import { hasFeed, loadFeed } from "@watermark/core/bundle";
import { encodePassageVectors } from "@watermark/core/passageVectors";
import type { EmbeddingEntry } from "@watermark/functions/api/_lib/retrieval";

export const GET: APIRoute = () => {
  const rows = hasFeed("passage-embeddings") ? loadFeed<EmbeddingEntry[]>("passage-embeddings") : [];
  return new Response(encodePassageVectors(rows), {
    headers: { "content-type": "application/octet-stream" },
  });
};
