import type { FeatureCollection, Position } from "geojson";
import { MAP_BOUNDS, projector, STANDARD_PARALLEL } from "@watermark/charts/networkMap";
import { hasFeed, loadFeed } from "@watermark/core/bundle";
import type { FacilityBoundary, FacilityItem } from "@watermark/core/feeds";

export const LAND = {
  holding: "Recorded holding",
  tax_map: "Tax-map parcel",
  rezoning: "Petitioned rezoning tracts",
  federal: "Federal land",
} satisfies Record<FacilityBoundary["basis"], string>;

type XY = { x: number; y: number };

function valid(position: Position) {
  return (
    Array.isArray(position) &&
    Number.isFinite(position[0]) &&
    Math.abs(position[0]) <= 180 &&
    Number.isFinite(position[1]) &&
    Math.abs(position[1]) <= 90
  );
}

// Match the full reviewed selection or omit the outline. A partly matched holding
// could silently shrink after a parcel split. Retain holes and multipart parcels.
export function boundaryPolygons(boundary: FacilityBoundary, geo: FeatureCollection) {
  const wanted = new Set(boundary.identifiers);
  const found = new Set<string>();
  const polygons: Position[][][] = [];
  for (const { geometry, properties } of geo.features) {
    const id =
      boundary.basis === "federal" ? properties?.feature_name : (properties?.parcel_id ?? properties?.label);
    if (!wanted.has(id)) continue;
    const parts =
      geometry?.type === "MultiPolygon"
        ? geometry.coordinates
        : geometry?.type === "Polygon"
          ? [geometry.coordinates]
          : [];
    if (!parts.length) return [];
    for (const rings of parts) {
      if (
        !rings.length ||
        !rings.every(
          (r) =>
            r.length >= 4 &&
            r.every(valid) &&
            r[0][0] === r[r.length - 1][0] &&
            r[0][1] === r[r.length - 1][1],
        )
      )
        return [];
      polygons.push(rings);
    }
    found.add(id);
  }
  return found.size === wanted.size ? polygons : [];
}

/** Fit the evidence alone. The town and building-plan registration points never enter this frame. */
export function fitLocation(
  row: Pick<FacilityItem, "project_points" | "map_boundary">,
  geo: FeatureCollection | null,
  width: number,
) {
  const { project, scale } = projector(MAP_BOUNDS, width);
  const boundary = row.map_boundary;
  const polygons = (boundary?.citation.trim() && geo ? boundaryPolygons(boundary, geo) : []).map((poly) =>
    poly.map((ring) => ring.map(([lon, lat]) => project(lat, lon))),
  );
  const points = (row.project_points ?? [])
    .filter((p) => p.citation.trim() && valid([p.longitude, p.latitude]))
    .map((p) => ({ ...p, ...project(p.latitude, p.longitude) }));
  const vertices = [...polygons.flat(2), ...points];
  if (!vertices.length) return null;
  const xs = vertices.map((p) => p.x),
    ys = vertices.map((p) => p.y);
  const x = (Math.min(...xs) + Math.max(...xs)) / 2,
    y = (Math.min(...ys) + Math.max(...ys)) / 2;
  const lat = STANDARD_PARALLEL + (project(STANDARD_PARALLEL, 0).y - y) / scale;
  // Undo the overview's standard parallel for the local scale. A single
  // instrument point gets a 1 km minimum context window, never a fake extent.
  const unit = 111120 / scale;
  const dx = (unit * Math.cos((lat * Math.PI) / 180)) / Math.cos((STANDARD_PARALLEL * Math.PI) / 180);
  const px = Math.min(
    400 / Math.max(1000, (Math.max(...xs) - Math.min(...xs)) * dx),
    230 / Math.max(1, (Math.max(...ys) - Math.min(...ys)) * unit),
  );
  const sx = px * dx,
    sy = px * unit;
  const local = (p: XY) => ({ x: 240 + (p.x - x) * sx, y: 142 + (p.y - y) * sy });
  const paths = polygons.map((poly) =>
    poly
      .map(
        (ring) =>
          `${ring
            .map((v, i) => {
              const p = local(v);
              return `${i ? "L" : "M"}${p.x.toFixed(2)} ${p.y.toFixed(2)}`;
            })
            .join("")}Z`,
      )
      .join(""),
  );
  const metres = [5000, 2000, 1000, 500, 200, 100, 50, 20, 10].find((n) => n * px <= 100) ?? 1;
  return {
    paths,
    // Put the two callouts on opposite sides, away from the other point.
    points: points.map((p, i) => ({
      ...p,
      ...local(p),
      left: points.length === 2 && points[0].x !== points[1].x ? p.x < points[1 - i].x : i % 2 === 0,
    })),
    boundary: paths.length ? boundary : null,
    overview: `translate(${x} ${y}) scale(${1 / sx} ${1 / sy}) translate(-240 -142)`,
    metres,
    bar: metres * px,
  };
}

export function facilityGeography(slug: string, row: FacilityItem, width: number) {
  const feed =
    row.map_boundary?.basis === "federal"
      ? "geo/enclave"
      : row.kind === "treatment_works" && hasFeed("geo/treatment", slug)
        ? "geo/treatment"
        : "geo/campus";
  const geo = row.map_boundary && hasFeed(feed, slug) ? loadFeed<FeatureCollection>(feed, slug) : null;
  return fitLocation(row, geo, width);
}
