import type { APIRoute } from "astro";
import { buildAskIndex } from "@watermark/core/askIndex";
import { runWithSite } from "@watermark/core/bundle";
import { siteBase } from "@watermark/core/routes";
import { mcpPeerSlugs } from "~/lib/mcpPeers";

// Static per-site endpoint: `/network/<id>/ask-index.json`. The peer of the root
// `/ask-index.json`, which is built with no site and so is Lima's. `search_corpus` loads this one
// when a call names a site — before it existed, `{site:"sidney"}` filtered Lima's units by
// `site === "sidney"` and returned nothing. `buildAskIndex` reads the active site, so the build is
// wrapped in `runWithSite` with the slug from the route props.
export function getStaticPaths(): Array<{ params: { site: string }; props: { slug: string } }> {
  return mcpPeerSlugs().map((slug) => ({
    params: { site: siteBase(slug).replace("/network/", "") },
    props: { slug },
  }));
}

export const GET: APIRoute = ({ props }) => {
  const { slug } = props as { slug: string };
  return new Response(JSON.stringify(runWithSite(slug, () => buildAskIndex())), {
    headers: { "content-type": "application/json; charset=utf-8" },
  });
};
