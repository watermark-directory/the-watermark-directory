import type { APIRoute } from "astro";
import { hasFeed } from "@watermark/core/bundle";
import { offeredFacetPaths } from "@watermark/core/readiness";
import { loadGeo } from "@watermark/viz/geo";

// Static per-site endpoint: `/network/<id>/feeds/geo/imagery.geojson` — the imagery time-slider's
// data, the site's own `geo/imagery` feed served verbatim (issue #72). Unlike the corridor map's
// merged endpoint, this keeps the feed's `meta` (the dated Esri Wayback ladder the ImagerySlider
// island reads) and the per-AOI footprint. Built for exactly the sites whose imagery page is
// (`offeredFacetPaths`), with the slug from the route props: the network-root endpoint it
// replaces took no slug and served Lima's ladder to Fort Wayne's slider.
export function getStaticPaths(): ReturnType<typeof offeredFacetPaths> {
  return offeredFacetPaths("/environment/imagery");
}

export const GET: APIRoute = ({ props }) => {
  const { slug } = props as { slug: string };
  const fc = hasFeed("geo/imagery", slug)
    ? loadGeo("geo/imagery", slug)
    : { type: "FeatureCollection", features: [] };
  return new Response(JSON.stringify(fc), {
    headers: { "content-type": "application/geo+json; charset=utf-8" },
  });
};
