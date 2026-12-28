/**
 * Client-safe geo styling helpers shared by the corridor-map island and the
 * server-rendered legend. No `node:` imports here (the islands bundle this), so
 * the build-time feed loaders live separately in `geo.ts`.
 *
 * Styling is data-driven: per-feature `color` (hex) and `role` come straight off
 * the typed GeoJSON feeds (`bosc.site.feeds.GeoProperties`). The only presentation
 * chrome below is layer ordering / display names / default visibility — UI, not
 * corpus data.
 */
import type { Feature, Geometry } from "geojson";

export interface GeoProps {
  layer: string;
  label?: string;
  color?: string;
  role?: "area" | "line" | "point";
  radius?: number;
  scored?: boolean;
  water_flag?: "critical" | "elevated";
  [k: string]: unknown;
}
export type GeoFeature = Feature<Geometry, GeoProps>;
export type RGBA = [number, number, number, number];

/** Runtime guard for a deck.gl pick result — narrows the loosely-typed `info.object`
 *  to a `GeoFeature` instead of an unchecked cast (#585). */
export function isGeoFeature(o: unknown): o is GeoFeature {
  return (
    typeof o === "object" &&
    o !== null &&
    "geometry" in o &&
    "properties" in o &&
    (o as { properties?: unknown }).properties != null
  );
}

/** Draw order (areas first, points last) and friendly per-layer names. The
 *  watershed boundary draws first so it sits underneath as context. */
export const LAYER_ORDER = [
  "watershed",
  // The federal-enclave boundary (#1664) draws early, just above the watershed: it is the
  // administrative extent everything else on a base sits inside, not a subject on top of them.
  "enclave",
  "floodplain",
  "floodway",
  "corridor",
  "campus",
  "jsmc",
  "roadwork",
  "wwtp",
  "dewatering",
  "dewatering-impacted",
  "rsei",
] as const;

export const LAYER_LABELS: Record<string, string> = {
  watershed: "Watershed boundary (USGS WBD)",
  enclave: "Federal enclave (DoD MIRTA)",
  floodplain: "FEMA floodplain",
  floodway: "FEMA floodway",
  corridor: "Corridor study area",
  campus: "Campus footprint",
  jsmc: "JSMC (US-owned)",
  roadwork: "Roadwork centerline",
  wwtp: "WWTP NPDES points",
  dewatering: "Dewatering wellfield",
  "dewatering-impacted": "Wells drawn down (inference)",
  rsei: "RSEI facilities",
};

/** Layers off by default (the heavy county-wide overlay), matching the legacy map. */
export const DEFAULT_OFF = new Set(["rsei"]);

export function layerLabel(layer: string): string {
  return LAYER_LABELS[layer] ?? layer;
}

/** Parse "#rrggbb" (or "#rgb") to [r,g,b]; falls back to slate grey. */
export function hexToRgb(hex: string | undefined): [number, number, number] {
  if (!hex) return [120, 120, 130];
  let h = hex.replace("#", "").trim();
  if (h.length === 3)
    h = h
      .split("")
      .map((c) => c + c)
      .join("");
  const n = parseInt(h, 16);
  if (Number.isNaN(n) || h.length !== 6) return [120, 120, 130];
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

export function rgba(hex: string | undefined, alpha: number): RGBA {
  const [r, g, b] = hexToRgb(hex);
  return [r, g, b, alpha];
}

/** Distinct layers present in a feature set, in canonical draw order. */
export function layersPresent(features: GeoFeature[]): string[] {
  const present = new Set(features.map((f) => f.properties.layer));
  const ordered = LAYER_ORDER.filter((l) => present.has(l)) as string[];
  for (const l of present) if (!ordered.includes(l)) ordered.push(l);
  return ordered;
}

/** The DeckGL viewport a corridor map opens at. */
export interface MapViewState {
  longitude: number;
  latitude: number;
  zoom: number;
  pitch: number;
  bearing: number;
}

/**
 * The corridor map's widest-detail opening zoom. It is the context view (watershed, corridor,
 * floodplain), so it opens no closer than this even where a site's registry `map_zoom` is tighter
 * — Lima's registry zoom is 14, and its corridor map has always opened at 12.5.
 */
export const CORRIDOR_MAX_ZOOM = 12.5;

/**
 * The view a site map opens at when it has no ground of its own — no registry viewport, no
 * feature, no imagery footprint: the continental US, so an unplaceable site opens on no other
 * site's ground. (The old defaults were Lima's, hard-coded, for everyone.) Shared by every site
 * map so there is one answer to "where is nowhere in particular".
 */
export const UNPLACED_VIEW_STATE: MapViewState = {
  longitude: -98.6,
  latitude: 39.8,
  zoom: 3.5,
  pitch: 0,
  bearing: 0,
};

/** The imagery slider's opening zoom: a close-up of the campus, tighter than the corridor's. */
export const IMAGERY_ZOOM = 13.2;

/**
 * Where a site's dated-imagery views centre: the imagery AOI's own bbox when the feed carries one,
 * else the site's registry viewport (`map_lat`/`map_lon`, the town). Never another site's
 * coordinates — `null` when the site has neither, and the caller draws nothing site-located
 * (the page omits its static tile strip; the island opens on {@link UNPLACED_VIEW_STATE}).
 *
 * The page's no-JS tile strip and the island both read this, so the two views of one site can
 * never centre on two different places.
 */
export function imageryCenter(
  bbox: readonly number[] | undefined,
  view: { lat: number; lon: number } | null,
): [number, number] | null {
  if (bbox?.length === 4) return [(bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2];
  return view ? [view.lon, view.lat] : null;
}

/**
 * The imagery slider's opening viewport, from {@link imageryCenter}: {@link IMAGERY_ZOOM} over an
 * AOI, or `min(map_zoom, IMAGERY_ZOOM)` over a registry point (a town-wide registry zoom stays
 * town-wide). `null` when there is nowhere of this site's to open on.
 */
export function imageryViewState(
  bbox: readonly number[] | undefined,
  view: { lat: number; lon: number; zoom: number } | null,
): MapViewState | null {
  const center = imageryCenter(bbox, view);
  if (!center) return null;
  const zoom = bbox?.length === 4 || !view ? IMAGERY_ZOOM : Math.min(view.zoom, IMAGERY_ZOOM);
  return { longitude: center[0], latitude: center[1], zoom, pitch: 0, bearing: 0 };
}

/** `[minLon, minLat, maxLon, maxLat]` over every coordinate of the features, or null if none. */
export function featureBounds(features: GeoFeature[]): [number, number, number, number] | null {
  let b: [number, number, number, number] | null = null;
  const visit = (c: unknown): void => {
    if (!Array.isArray(c)) return;
    if (typeof c[0] === "number" && typeof c[1] === "number") {
      const [x, y] = c as [number, number];
      b = b ? [Math.min(b[0], x), Math.min(b[1], y), Math.max(b[2], x), Math.max(b[3], y)] : [x, y, x, y];
      return;
    }
    for (const child of c) visit(child);
  };
  const walk = (g: Geometry | null): void => {
    if (!g) return;
    if (g.type === "GeometryCollection") for (const sub of g.geometries) walk(sub);
    else visit(g.coordinates);
  };
  for (const f of features) walk(f.geometry);
  return b;
}

/**
 * Where a site's corridor map opens: centred on the site's own registry viewport (`map_lat`/
 * `map_lon`, the town), zoomed to `min(map_zoom, CORRIDOR_MAX_ZOOM)`; with no registry viewport,
 * centred on the site's own features. Never another site's coordinates — `null` when the site
 * has neither, and the caller decides (the island falls back to fitting whatever it loads).
 */
export function corridorViewState(
  view: { lat: number; lon: number; zoom: number } | null,
  features: GeoFeature[],
): MapViewState | null {
  if (view) {
    return {
      longitude: view.lon,
      latitude: view.lat,
      zoom: Math.min(view.zoom, CORRIDOR_MAX_ZOOM),
      pitch: 0,
      bearing: 0,
    };
  }
  const b = featureBounds(features);
  if (!b) return null;
  const span = Math.max(b[2] - b[0], b[3] - b[1], 1e-6);
  // ~360° spans zoom 0; fit the larger side into roughly a third of that tile scale per level.
  const zoom = Math.min(CORRIDOR_MAX_ZOOM, Math.max(3, Math.log2(360 / span) - 0.5));
  return { longitude: (b[0] + b[2]) / 2, latitude: (b[1] + b[3]) / 2, zoom, pitch: 0, bearing: 0 };
}
