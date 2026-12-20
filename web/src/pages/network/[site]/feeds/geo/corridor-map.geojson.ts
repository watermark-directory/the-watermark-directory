import type { APIRoute } from "astro";
import { selectableSitePaths } from "@watermark/core/sites";
import { mergedGeo } from "@watermark/viz/geo";

// Static per-site endpoint: `/network/<id>/feeds/geo/corridor-map.geojson` — the corridor map's
// data, every one of THIS site's geo layer feeds merged into one FeatureCollection. The
// CorridorMap island fetches it (client:only); each feature keeps its typed
// `layer`/`color`/`role`/`label` properties, so the island styles entirely from the data.
//
// It replaces a network-root `/feeds/geo/corridor-map.geojson` that took no slug and so served
// Lima's ~130 features to every site's map. The paths are the map page's own
// (`selectableSitePaths`), and the slug comes from the route props — an endpoint's `GET` runs
// outside any `runWithSite` scope, where an ambient read resolves Lima.
export function getStaticPaths(): ReturnType<typeof selectableSitePaths> {
  return selectableSitePaths();
}

export const GET: APIRoute = ({ props }) =>
  new Response(JSON.stringify(mergedGeo((props as { slug: string }).slug)), {
    headers: { "content-type": "application/geo+json; charset=utf-8" },
  });
