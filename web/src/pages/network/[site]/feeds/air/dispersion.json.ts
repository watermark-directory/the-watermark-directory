import type { APIRoute } from "astro";
import { hasFeed, loadFeed } from "@watermark/core/bundle";
import type { DispersionField } from "@watermark/core/feeds";
import { offeredFacetPaths } from "@watermark/core/readiness";

// Static per-site endpoint: `/network/<id>/feeds/air/dispersion.json` — THIS site's
// `air-dispersion-field` feed (the gridded AERMOD concentration surfaces, one per pollutant), which
// the deck.gl FieldLayer island fetches at runtime (epic #1237 / #1232). Empty array when the site
// ships no field — the island then renders its empty state.
//
// It replaces a network-root `/feeds/air/dispersion.json` that took no slug and so served Lima's
// field to whichever site's air page fetched it. Only Lima built that page, so nothing leaked yet;
// `check-site-scope` would have failed the first peer that did. The paths are the air page's own
// (`offeredFacetPaths`), and the slug comes from the route props — an endpoint's `GET` runs
// outside any `runWithSite` scope, where an ambient read resolves Lima.
export function getStaticPaths(): ReturnType<typeof offeredFacetPaths> {
  return offeredFacetPaths("/environment/air");
}

export const GET: APIRoute = ({ props }) => {
  const { slug } = props as { slug: string };
  return new Response(
    JSON.stringify(
      hasFeed("air-dispersion-field", slug) ? loadFeed<DispersionField[]>("air-dispersion-field", slug) : [],
    ),
    { headers: { "content-type": "application/json; charset=utf-8" } },
  );
};
