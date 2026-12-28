import type { APIRoute } from "astro";
import { runWithSite } from "@watermark/core/bundle";
import { siteBase } from "@watermark/core/routes";
import { buildAskEmbeddingsIndex } from "~/lib/askEmbeddingsIndex";
import { mcpPeerSlugs } from "~/lib/mcpPeers";

// Static per-site endpoint: `/network/<id>/ask-embeddings.json` — the vectors for the
// sibling `ask-index.json`, so a site-scoped `search_corpus` keeps its hybrid ranking. Empty for
// a site exported without embeddings; the Function then degrades to BM25, as it does for Lima.
export function getStaticPaths(): Array<{ params: { site: string }; props: { slug: string } }> {
  return mcpPeerSlugs().map((slug) => ({
    params: { site: siteBase(slug).replace("/network/", "") },
    props: { slug },
  }));
}

export const GET: APIRoute = ({ props }) => {
  const { slug } = props as { slug: string };
  return new Response(JSON.stringify(runWithSite(slug, () => buildAskEmbeddingsIndex())), {
    headers: { "content-type": "application/json; charset=utf-8" },
  });
};
