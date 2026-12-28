import type { APIRoute } from "astro";
import { hasFeed, loadFeed } from "@watermark/core/bundle";
import { MCP_SITE_FEEDS } from "@watermark/core/mcpSites";
import { siteBase } from "@watermark/core/routes";
import { mcpPeerSlugs } from "~/lib/mcpPeers";

// Static per-site feed endpoint: `/network/<id>/feeds/<feed>.json`. The peer of the root
// `/feeds/<feed>.json` routes, which are Lima's. The MCP bundle readers fetch these when a call
// names a site, so `get_timeline {site:"sidney"}` reads Sidney's chronology instead of Lima's.
//
// The slug comes from the route props and is passed to `hasFeed`/`loadFeed` explicitly — a
// getStaticPaths-time read with no `runWithSite` scope would otherwise resolve Lima's bundle.
export function getStaticPaths(): Array<{
  params: { site: string; feed: string };
  props: { slug: string; feed: string };
}> {
  return mcpPeerSlugs().flatMap((slug) =>
    MCP_SITE_FEEDS.map((feed) => ({
      params: { site: siteBase(slug).replace("/network/", ""), feed },
      props: { slug, feed },
    })),
  );
}

export const GET: APIRoute = ({ props }) => {
  const { slug, feed } = props as { slug: string; feed: string };
  return new Response(JSON.stringify(hasFeed(feed, slug) ? loadFeed(feed, slug) : []), {
    headers: { "content-type": "application/json; charset=utf-8" },
  });
};
