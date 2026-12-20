import type { APIRoute } from "astro";
import { hasFeed, loadFeed } from "@watermark/core/bundle";
import type { SeasonalField } from "@watermark/core/feeds";
import { offeredFacetPaths } from "@watermark/core/readiness";

// Static per-site endpoint: `/network/<id>/feeds/water/seasonal.json` — THIS site's
// `water-seasonal-field` feed (the seasonal net-atmospheric-withdrawal climograph), which the
// deck.gl FieldLayer island fetches at runtime (epic #1237 / #1236). `null` when the site ships no
// field — the island then renders its empty state.
//
// It replaces a network-root `/feeds/water/seasonal.json` that took no slug and so served Lima's
// climograph to whichever site's seasonal page fetched it. Only Lima built that page, so nothing
// leaked yet; `check-site-scope` would have failed the first peer that did. The paths are the
// seasonal page's own (`offeredFacetPaths`), and the slug comes from the route props — an
// endpoint's `GET` runs outside any `runWithSite` scope, where an ambient read resolves Lima.
export function getStaticPaths(): ReturnType<typeof offeredFacetPaths> {
  return offeredFacetPaths("/environment/seasonal");
}

export const GET: APIRoute = ({ props }) => {
  const { slug } = props as { slug: string };
  return new Response(
    JSON.stringify(
      hasFeed("water-seasonal-field", slug) ? loadFeed<SeasonalField>("water-seasonal-field", slug) : null,
    ),
    { headers: { "content-type": "application/json; charset=utf-8" } },
  );
};
