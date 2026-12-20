/**
 * Build-time geo feed access (imports the node:fs bundle loader, so this is NOT
 * client-safe — islands use `geoStyle.ts` instead). Reads the typed GeoJSON feeds
 * and merges them for the corridor map endpoint.
 *
 * ⚠️ Every reader takes the site slug explicitly. The corridor map's merged feed used to be
 * assembled with no slug and served from one network-root endpoint, so every peer's island
 * fetched Lima's ~130 features (RSEI, wellfield, JSMC) while its own page's SSR lead counted the
 * peer's own handful. A slug-less default resolves Lima outside a `runWithSite` scope, which is
 * exactly where an endpoint's `GET` and a hoisted frontmatter run — so the slug is required.
 */
import type { FeatureCollection } from "geojson";
import { loadFeed, loadManifest } from "@watermark/core/bundle";
import type { ImageryFeed } from "@watermark/core/feeds";
import type { GeoFeature } from "./geoStyle";

// The imagery feed is the time-slider's data (an AOI footprint + the Wayback
// ladder in its meta), not a corridor-map layer — keep it out of the merge.
const MERGE_EXCLUDE = new Set(["geo/imagery"]);

/** Manifest names of a site's geo layer feeds (e.g. "geo/campus"). */
export function geoFeedNames(slug: string): string[] {
  return loadManifest(slug)
    .feeds.filter((f) => f.kind === "geojson")
    .map((f) => f.name);
}

/** One of a site's geo layer feeds as a GeoJSON FeatureCollection (meta preserved). */
export function loadGeo(name: string, slug: string): FeatureCollection {
  return loadFeed<FeatureCollection>(name, slug);
}

/** The `geo/imagery` feed, typed (the Wayback ladder + AOI footprints) — so the
 *  slider page reads it without an `as unknown as` cast (#585). */
export function loadImagery(slug: string): ImageryFeed {
  return loadFeed<ImageryFeed>("geo/imagery", slug);
}

/** A site's corridor + watershed map source: every one of ITS geo layer feeds merged into one
 *  FeatureCollection (minus the imagery feed, which drives the slider). */
export function mergedGeo(slug: string): FeatureCollection {
  const features: GeoFeature[] = [];
  for (const name of geoFeedNames(slug)) {
    if (MERGE_EXCLUDE.has(name)) continue;
    const fc = loadGeo(name, slug);
    features.push(...(fc.features as GeoFeature[]));
  }
  return { type: "FeatureCollection", features };
}
