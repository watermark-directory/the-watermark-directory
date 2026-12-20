import type { APIRoute } from "astro";
import { hasFeed, loadFeed } from "@watermark/core/bundle";
import type { ReachNetwork, RoutedHydrographNetwork, ScenarioResult } from "@watermark/core/feeds";
import { offeredFacetPaths } from "@watermark/core/readiness";
import { buildFlowReaches } from "@watermark/viz/flowModel";

// Static per-site endpoint: `/network/<id>/feeds/flow.json` — the joined `FlowReach[]` the deck.gl
// FlowLayer island advects over (epic #1237 / #1235): THIS site's `reach-network` centerlines keyed
// to its `routed-hydrograph` magnitude and `hydrology-scenarios` deficit. Empty array when the site
// ships no reach network — the island then renders its empty state.
//
// It replaces a network-root `/feeds/flow.json` that took no slug, so Fort Wayne's and Sidney's
// flow maps animated Lima's Ottawa River under a heading naming their own reach network. The paths
// are the flow page's own (`offeredFacetPaths`), and the slug comes from the route props — an
// endpoint's `GET` runs outside any `runWithSite` scope, where an ambient read resolves Lima.
// `check-site-scope` now fails a per-site page that fetches a root feed, so this cannot regress.
export function getStaticPaths(): ReturnType<typeof offeredFacetPaths> {
  return offeredFacetPaths("/environment/flow");
}

export const GET: APIRoute = ({ props }) => {
  const { slug } = props as { slug: string };
  const network = hasFeed("reach-network", slug) ? loadFeed<ReachNetwork>("reach-network", slug) : null;
  const routed = hasFeed("routed-hydrograph", slug)
    ? loadFeed<RoutedHydrographNetwork>("routed-hydrograph", slug)
    : null;
  const scenarios = hasFeed("hydrology-scenarios", slug)
    ? loadFeed<ScenarioResult[]>("hydrology-scenarios", slug)
    : [];
  return new Response(JSON.stringify(buildFlowReaches(network, routed, scenarios)), {
    headers: { "content-type": "application/json; charset=utf-8" },
  });
};
