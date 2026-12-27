/**
 * Network locator-map geometry (#2034, epic #2033) — the projection behind the homepage map.
 *
 * Project sites and local geography at build time. The SVG works without client
 * scripts. A small DOM enhancer adds marker previews and cluster zoom.
 *
 * ## The projection
 *
 * Equirectangular with a cos(φ) correction at a standard parallel. The network spans ~3.6° of
 * latitude by ~5.0° of longitude; over a box that small the distortion of anything fancier is
 * below the width of a marker, so a projection library would be false precision. The scale is
 * **uniform** in x and y (one `scale`, not two) — an anisotropic fit would stretch the state to
 * whatever aspect the layout wanted and quietly lie about distance.
 *
 * Latitude increases north and SVG `y` increases down, so y inverts. That is the single easiest
 * thing here to get backwards, and it has its own test.
 *
 * ## Why the outline is projected rather than drawn
 *
 * The state border, county mesh, rivers and continental divide are lat/lon vertex lists and go
 * through the **same** {@link project} as the markers.
 *
 * The Maumee basin view uses the same projector with a local frame. Both maps
 * take their town coordinates from the registry and their river junctions
 * from the same generalized flowlines.
 *
 * The geometry is still **simplified** — generalized county and watershed
 * boundaries — and every surface that renders it is required to
 * caption it as such. Simplified is not the same as misregistered, and only the second one is a
 * defect.
 *
 * ## What it refuses to do
 *
 * A site with no coordinates comes back in {@link NetworkMapModel.unplaced}, named. It is never
 * dropped and never guessed onto the map. #2037 backfilled every registry entry's `map_lat`, so the
 * list is empty today — but it is a return value, not a historical note: the next site registered
 * without a coordinate lands there by name, because a map that silently showed fewer sites under
 * the caption "the network" would claim a completeness it does not have — the same discipline as
 * `/network`'s "a dash is unmeasured, 0 is a measured none".
 *
 * ## Density (clusters and hit targets)
 *
 * At the homepage's compact scale the network crowds around Dayton, Columbus and the Miami
 * valley. Two build-time answers, both opt-in or self-limiting so `/network` keeps its own look:
 *
 * - `clusterRadius` folds nearby **non-open** sites into one numbered square
 *   ({@link NetworkMapCluster}). An open site is never folded — it is the one a reader can enter,
 *   and it gets priority when placing labels. Members keep their true `x, y`, so the zoomed view
 *   (the client enhancer) draws them where they really are.
 * - Every marker's `hitHalf` is capped at half its nearest neighbour's Chebyshev distance, so two
 *   click targets can never overlap — a tap opens the site under the finger, not its neighbour.
 */
import type { DivideKey } from "@watermark/core/placement";
import ohio from "./ohio.json";
import watersheds from "./basins.json";
import maumee from "./maumee.json";

/**
 * The build-phase vocabulary, restated rather than imported.
 *
 * It is `SiteStatus` in `@watermark/core/sites` — but that module reaches `./bundle`, which reads
 * `node:fs`, and this package's tsconfig sets `"types": []` precisely to keep the chart library
 * DOM-free and node-free. Importing the type would drag the bundle reader into the geometry
 * package's type graph to borrow a four-member union.
 *
 * The duplication is guarded, not trusted: `src/lib/networkMap.test.ts` asserts this union and
 * `SiteStatus` still name the same four phases, so adding a fifth to the registry fails there
 * rather than silently widening what the map will accept.
 */
export type MapPhase = "live" | "building" | "queued" | "tracking";

/**
 * A site this module can place — the slice of the registry the map reads, structural rather than
 * a `NetworkSite` import, in the idiom of `placement.ts`'s `Placeable`. The caller resolves
 * `divide` (via `basinForSlug`) and `open` (registry `selectable`) so this module needs no
 * registry lookups of its own and stays trivially testable.
 */
export interface MappableSite {
  slug: string;
  /** Display name of the place, e.g. "Lima". */
  place: string;
  /** Short label fitted beside the marker. */
  badge: string;
  /** Receiving-water / sub-basin subline, e.g. "Ottawa River · Lima, OH". */
  basin: string;
  /** Major-basin slug (`maumee`, `scioto`, …) — a filter axis for #2038. */
  basinMajor: string;
  /** Which side of the continental divide the site's basin drains to. */
  divide: DivideKey;
  /** Build phase — drives the marker fill. */
  status: MapPhase;
  /** Where the marker links: the registry href, the same one the switcher and scorecard use. */
  href: string;
  /** Can a reader actually enter this site today? Drives the map's one forest signal. */
  open: boolean;
  /**
   * The site's coordinate, or `null` when the registry has none.
   *
   * ⚠️ This is `map_lat`/`map_lon` from `data/sites.yaml` — a **default DeckGL viewport centre**,
   * i.e. the town. It is NOT a facility location, and for most of these sites the record makes no
   * siting claim at all. Every surface rendering a marker is required to label it as the place.
   */
  point: { lat: number; lon: number } | null;
}

/** A placed site: its input row, plus where it lands in the SVG. */
export interface NetworkMapMarker extends MappableSite {
  point: { lat: number; lon: number };
  x: number;
  y: number;
  /** The label may be withheld in a dense group. Its link and accessible name remain. */
  badgePlacement: "above" | "below" | "left" | "right" | "none";
  badgeBox?: Box;
  /**
   * Half-width of this marker's square click target, in viewBox units: 13, or half the Chebyshev
   * distance to the nearest other marker or cluster centre when that is less, so no two targets
   * overlap at rest or zoomed. (Chebyshev, not Euclidean, because the targets are squares.)
   */
  hitHalf: number;
  /** The cluster this marker is folded into at rest, if any. */
  clusterId?: string;
}

/**
 * Nearby non-open sites drawn as one numbered square at rest (see the module note on density).
 * The square is a link to `/network` without JS; the enhancer zooms into `bbox` instead.
 */
export interface NetworkMapCluster {
  id: string;
  /** Centroid of the members, in viewBox units. */
  x: number;
  y: number;
  /** Member slugs, in the stable `y, x` order the clustering walked them. */
  members: readonly string[];
  count: number;
  /** The most advanced build phase among the members — the cluster's fill. */
  phase: MapPhase;
  /** Extent of the members' true positions: `[x0, y0, x1, y1]`. */
  bbox: readonly [number, number, number, number];
  /** Half-width of the drawn square, grown a little with the count. */
  half: number;
  /** Click-target half-width, capped against the other at-rest marks like a marker's. */
  hitHalf: number;
}

/** A projected polyline, carried as both points and a ready `d` attribute. */
export interface MapPath {
  points: readonly { x: number; y: number }[];
  d: string;
}

export interface NetworkMapModel {
  width: number;
  height: number;
  viewBox: string;
  /** Every site with a coordinate, in input order. */
  markers: readonly NetworkMapMarker[];
  /** Every site without one, in input order — rendered as an off-map list, never dropped. */
  unplaced: readonly MappableSite[];
  /** The Ohio border, closed. */
  outline: MapPath;
  /** Internal Ohio county lines, as one compound SVG path. */
  countyLines: string;
  /** The southern border follows the Ohio River. */
  ohioRiver: MapPath;
  /** The Michigan/Indiana border west of Ohio — open, because Indiana continues off-frame. */
  frame: MapPath;
  /**
   * The Lake Erie / Ohio River continental divide, open at both ends.
   *
   * The line only. It carried two on-map drainage labels through three iterations and they were
   * cut: every anchor that cleared the line and the markers at one moment was overrun the moment
   * #2037 backfilled twelve more sites, and "Lake Erie drainage" ended up struck through Akron's
   * badge. A label that must be re-tuned whenever a site is registered is a maintenance trap on a
   * component whose whole point is that new sites place themselves. The drainage is explained in
   * the key instead, in a sentence, which is both collision-proof and clearer than two floating
   * labels — see `NetworkMap.astro`.
   */
  divide: MapPath;
  /** Lake Erie, closed along the frame's top edge — its far shore is off-frame. */
  lake: MapPath;
  /** USGS watershed groups in the same projection as the site markers. */
  basins: readonly (MapPath & { slug: string })[];
  /** The major rivers, simplified, each named. Context only: no site is placed against them. */
  rivers: readonly (MapPath & { name: string; basin: string })[];
  /** Clusters, when `clusterRadius` was asked for; empty otherwise. */
  clusters: readonly NetworkMapCluster[];
  /**
   * Faint state labels, so the frame reads as geography rather than a floating shape. Indiana
   * only — see the note at its construction below.
   */
  stateLabels: readonly { code: string; label: string; x: number; y: number }[];
  bounds: MapBounds;
  /** SVG units per degree of latitude — lets a caller size a marker in real terms if it wants. */
  scale: number;
}

export interface MapBounds {
  minLat: number;
  maxLat: number;
  minLon: number;
  maxLon: number;
}

/**
 * The map frame. Wider than the sites alone: it has to contain the whole Ohio border (down to the
 * southern tip at 38.40°N, east to the Pennsylvania line at −80.52°) plus enough Indiana west of
 * the state line to seat Fort Wayne (−85.14°) without it touching the edge.
 */
export const MAP_BOUNDS: MapBounds = {
  minLat: 38.34,
  maxLat: 42.04,
  minLon: -85.45,
  maxLon: -80.36,
};

/** Standard parallel for the cos(φ) x-correction — mid-frame, ≈ 40.2°N. */
export const STANDARD_PARALLEL = 40.2;

/** Padding inside the viewBox, in SVG units, so edge markers have room for their labels. */
const PAD = 16;

interface Box {
  x0: number;
  x1: number;
  y0: number;
  y1: number;
}

const hits = (a: Box, b: Box): boolean => a.x0 < b.x1 && a.x1 > b.x0 && a.y0 < b.y1 && a.y1 > b.y0;

/** Greedy placement, with readable sites first. Use the same boxes for layout and rendering.
 * Reserve the ink halo as well as the letters and keep every label inside the frame. */
function placeBadges(
  markers: NetworkMapMarker[],
  clusters: readonly NetworkMapCluster[],
  width: number,
  height: number,
): void {
  const occupied: Box[] = [...markers, ...clusters].map((m) => {
    const r = "half" in m ? m.half + 1 : m.open ? 8 : 5;
    return { x0: m.x - r, x1: m.x + r, y0: m.y - r, y1: m.y + r };
  });
  const compact = width < 550;
  const order = [...markers].sort((a, b) => Number(b.open) - Number(a.open) || a.y - b.y || a.x - b.x);
  for (const m of order) {
    if (m.clusterId || (compact && !m.open)) continue;
    const font = compact ? 11 : m.open ? 15 : 13;
    const w = Math.ceil(m.badge.length * font * 0.55) + 5;
    const h = font + 3;
    const gap = m.open ? 9 : 6;
    const candidates = {
      above: [m.x - w / 2, m.y - gap - h],
      below: [m.x - w / 2, m.y + gap],
      right: [m.x + gap, m.y - h / 2],
      left: [m.x - gap - w, m.y - h / 2],
    };
    for (const side of Object.keys(candidates) as (keyof typeof candidates)[]) {
      const [x0, y0] = candidates[side];
      const box = { x0, y0, x1: x0 + w, y1: y0 + h };
      if (x0 < 6 || y0 < 6 || box.x1 > width - 6 || box.y1 > height - 6) continue;
      if (occupied.some((other) => hits(box, other))) continue;
      m.badgePlacement = side;
      m.badgeBox = box;
      occupied.push(box);
      break;
    }
  }
}

const K = Math.cos((STANDARD_PARALLEL * Math.PI) / 180);

// The state, county mesh and shared water edges use the same Census geometry.
// Source, derivation and license are included in ohio.json.
const OHIO = [...ohio.north, ...ohio.shore, ...ohio.east, ...ohio.river, ...ohio.west];

/**
 * The Michigan/Indiana border, running west from Ohio's northwest corner to the frame edge.
 *
 * Deliberately open-ended rather than a closed Indiana: Fort Wayne is the network's one
 * non-Ohio site, and drawing the whole state to seat a single marker would give three-quarters
 * of the frame to geography the network has nothing in. An edge that runs off-frame says
 * "the map continues here", which is true.
 */
const INDIANA_EDGE: readonly (readonly [number, number])[] = [
  [41.7, -84.8],
  [41.76, -84.8],
  [41.76, -85.45],
];

/** The Ohio segment of the divide shares the generalized USGS basin edges. */
const DIVIDE = watersheds.divide;

/**
 * Lake Erie, as a closed polygon: the Ohio shore (the same vertices as {@link OHIO}'s, so the two
 * meet exactly), the Pennsylvania line north to the frame's top edge, back west along it, and down
 * the Michigan shore into Maumee Bay. The far (Ontario) shore is off-frame, so the polygon closes
 * on the frame — "the lake continues", which is true.
 */
const LAKE_ERIE = [
  ...ohio.shore, // Maumee Bay → Conneaut, the shared shore
  [42.04, -80.36], // the frame's top edge, east
  [42.04, -83.18], // the frame's top edge, west, near the Detroit River mouth
  [41.9, -83.3], // Monroe, MI
  [41.73, -83.45], // back into Maumee Bay
];

/** Shared USGS centerlines for the basin and locator, plus other Ohio waterways. */
const muskingumTributaries = new Set(["Tuscarawas", "Walhonding", "Mohican", "Killbuck"]);
export const RIVERS = [
  ...maumee.rivers.map((river) => ({ ...river, drains: "erie", basin: "maumee" })),
  ...ohio.rivers.map((river) => ({
    ...river,
    basin: muskingumTributaries.has(river.name) ? "muskingum" : river.name.toLowerCase().replaceAll(" ", "-"),
  })),
];

/** Every tributary ends at a vertex of its receiving river. Follow only the
 * downstream portion of that river, keeping one continuous course to Lake Erie. */
function downstream(start: (typeof maumee.rivers)[number]) {
  const names = [start.name];
  const vertices = [...start.vertices];
  let current = start;
  while (current.into) {
    const parent = maumee.rivers.find((r) => r.name === current.into);
    if (!parent || names.includes(parent.name))
      throw new Error(`Invalid downstream link for ${current.name}`);
    const [lat, lon] = vertices[vertices.length - 1];
    const join = parent.vertices.findIndex(([y, x]) => y === lat && x === lon);
    if (join < 0) throw new Error(`Disconnected confluence for ${current.name}`);
    vertices.push(...parent.vertices.slice(join + 1));
    names.push(parent.name);
    current = parent;
  }
  return { names, vertices };
}

export function buildMaumeeMap(sites: readonly MappableSite[]) {
  const width = 800;
  const bounds = { minLon: -85.56, maxLon: -83.12, minLat: 40.34, maxLat: 42.095 };
  const { project, height, scale } = projector(bounds, width);
  const line = (vertices: number[][]) => toPath(vertices, project, false).d;
  const members = sites.filter((site) => site.basinMajor === "maumee");
  return {
    viewBox: `0 0 ${width} ${round(height)}`,
    scale,
    height,
    markers: members.flatMap((site) =>
      site.point ? [{ ...site, ...project(site.point.lat, site.point.lon) }] : [],
    ),
    unplaced: members.filter((site) => !site.point),
    subbasins: maumee.subbasins.map(({ name, huc8, vertices }) => ({
      name,
      huc8,
      d: toPath(vertices, project, true).d,
    })),
    streams: maumee.streams.map(line).join(" "),
    rivers: maumee.rivers.map((river) => {
      const route = downstream(river);
      return {
        name: river.name,
        into: river.into,
        ...toPath(river.vertices, project, false),
        course: line(route.vertices),
        names: [...route.names, "Lake Erie"],
      };
    }),
    lake: toPath(
      LAKE_ERIE,
      (lat, lon) => {
        const p = project(lat, lon);
        return lat === MAP_BOUNDS.maxLat ? { x: p.x, y: 0 } : p;
      },
      true,
    ).d,
    // State boundaries in the same geographic frame as the larger locator.
    borders:
      line([...ohio.west, ...ohio.north, ohio.shore[0]]) +
      toPath([...INDIANA_EDGE, [41.76, bounds.minLon - 0.1]], project, false).d,
  };
}

/** Build-phase depth, most advanced first — a cluster takes its most advanced member's fill. */
const PHASE_RANK: Record<MapPhase, number> = { live: 0, building: 1, queued: 2, tracking: 3 };

/** Default and ceiling for a click target's half-width, in viewBox units. */
export const HIT_HALF_MAX = 13;

/** Round DOWN to 2 dp — a target rounded up by 0.005 could touch its neighbour. */
const floor2 = (n: number): number => Math.floor(n * 100) / 100;

const cheb = (a: { x: number; y: number }, b: { x: number; y: number }): number =>
  Math.max(Math.abs(a.x - b.x), Math.abs(a.y - b.y));

/**
 * Greedy agglomeration over the non-open markers, in stable `y, x` order. Each unassigned marker
 * seeds a group of every unassigned non-open marker within `radius` (Euclidean) of it; a group of
 * one stays a plain marker. Deterministic, and independent of registry order.
 */
function clusterMarkers(markers: NetworkMapMarker[], radius: number): NetworkMapCluster[] {
  const pool = markers.filter((m) => !m.open).sort((a, b) => a.y - b.y || a.x - b.x);
  const taken = new Set<string>();
  const clusters: NetworkMapCluster[] = [];
  for (const seed of pool) {
    if (taken.has(seed.slug)) continue;
    const group = pool.filter((m) => !taken.has(m.slug) && Math.hypot(m.x - seed.x, m.y - seed.y) <= radius);
    if (group.length < 2) continue;
    const id = `c${clusters.length + 1}`;
    for (const m of group) {
      taken.add(m.slug);
      m.clusterId = id;
    }
    const xs = group.map((m) => m.x);
    const ys = group.map((m) => m.y);
    clusters.push({
      id,
      x: round(xs.reduce((a, b) => a + b, 0) / group.length),
      y: round(ys.reduce((a, b) => a + b, 0) / group.length),
      members: group.map((m) => m.slug),
      count: group.length,
      phase: group.map((m) => m.status).sort((a, b) => PHASE_RANK[a] - PHASE_RANK[b])[0],
      bbox: [round(Math.min(...xs)), round(Math.min(...ys)), round(Math.max(...xs)), round(Math.max(...ys))],
      half: Math.min(10, 5.5 + group.length * 0.6),
      hitHalf: HIT_HALF_MAX,
    });
  }
  return clusters;
}

/**
 * Cap every click target at half the Chebyshev distance to its nearest neighbour, so no two
 * squares overlap. A marker is measured against every other marker (its zoomed neighbours) and
 * every cluster centre (its at-rest ones); a cluster against the at-rest marks only.
 */
function sizeHits(markers: NetworkMapMarker[], clusters: NetworkMapCluster[]): void {
  for (const m of markers) {
    let nearest = Number.POSITIVE_INFINITY;
    for (const o of markers) if (o !== m) nearest = Math.min(nearest, cheb(m, o));
    for (const c of clusters) if (c.id !== m.clusterId) nearest = Math.min(nearest, cheb(m, c));
    m.hitHalf = floor2(Math.min(HIT_HALF_MAX, nearest / 2));
  }
  const atRest = [...markers.filter((m) => !m.clusterId), ...clusters];
  for (const c of clusters) {
    let nearest = Number.POSITIVE_INFINITY;
    for (const o of atRest) if (o !== c) nearest = Math.min(nearest, cheb(c, o));
    c.hitHalf = floor2(Math.min(HIT_HALF_MAX, nearest / 2));
  }
}

/**
 * The projector for a frame: `(lat, lon) → {x, y}` in SVG units, plus the height that frame
 * implies at the given width. Exported so a caller can place its own annotation in map space
 * rather than guessing pixels.
 */
export function projector(
  bounds: MapBounds,
  width: number,
  pad = PAD,
): { project: (lat: number, lon: number) => { x: number; y: number }; height: number; scale: number } {
  const xSpan = (bounds.maxLon - bounds.minLon) * K;
  const ySpan = bounds.maxLat - bounds.minLat;
  // One scale for both axes. Two would fit the frame exactly and distort every distance on it.
  const scale = (width - 2 * pad) / xSpan;
  const height = ySpan * scale + 2 * pad;
  const project = (lat: number, lon: number): { x: number; y: number } => ({
    x: pad + (lon - bounds.minLon) * K * scale,
    // y inverts: latitude climbs north, SVG y climbs south.
    y: pad + (bounds.maxLat - lat) * scale,
  });
  return { project, height, scale };
}

const round = (n: number): number => Math.round(n * 100) / 100;

function toPath(
  vertices: readonly (readonly number[])[],
  project: (lat: number, lon: number) => { x: number; y: number },
  close: boolean,
): MapPath {
  const points = vertices.map(([lat, lon]) => project(lat, lon));
  const d =
    points.map((p, i) => `${i === 0 ? "M" : "L"}${round(p.x)},${round(p.y)}`).join(" ") + (close ? " Z" : "");
  return { points, d };
}

/**
 * Build the locator map: project every placeable site, the border, the frame edge, and the
 * divide into one SVG coordinate system.
 *
 * `width` sets the viewBox width; the height follows from the frame's aspect so the projection
 * stays uniform. Sites arrive in whatever order the caller supplies and leave in that order —
 * ranking is a presentation decision, not a geometric one.
 */
export function buildNetworkMap(
  sites: readonly MappableSite[],
  opts: { width?: number; bounds?: MapBounds; pad?: number; clusterRadius?: number } = {},
): NetworkMapModel {
  const width = opts.width ?? 640;
  const bounds = opts.bounds ?? MAP_BOUNDS;
  const { project, height, scale } = projector(bounds, width, opts.pad);

  const markers: NetworkMapMarker[] = [];
  const unplaced: MappableSite[] = [];
  for (const s of sites) {
    // No coordinate, no marker — and no guess. The site goes to `unplaced` by name.
    if (!s.point) {
      unplaced.push(s);
      continue;
    }
    const { x, y } = project(s.point.lat, s.point.lon);
    markers.push({ ...s, point: s.point, x, y, badgePlacement: "none", hitHalf: HIT_HALF_MAX });
  }

  const clusters = opts.clusterRadius ? clusterMarkers(markers, opts.clusterRadius) : [];
  placeBadges(markers, clusters, width, height);
  sizeHits(markers, clusters);

  const divide = toPath(DIVIDE, project, false);
  // Carry the lake through the projection padding so the edge never reads as a shore.
  const lake = toPath(
    LAKE_ERIE,
    (lat, lon) => {
      const p = project(lat, lon);
      return bounds.maxLat === MAP_BOUNDS.maxLat && lat === bounds.maxLat
        ? { x: lon === MAP_BOUNDS.maxLon ? width : p.x, y: 0 }
        : p;
    },
    true,
  );

  /**
   * Indiana only.
   *
   * Ohio's own label was tried and cut: every interior spot quiet enough to hold it is a spot a
   * site will eventually occupy, and near the border it collides with the outline. The shape is
   * unmistakable and the surrounding page names the network anyway. Indiana earns its place for
   * the opposite reason — it is the only thing telling a reader what the one marker outside the
   * state outline is sitting in.
   */
  const stateLabels = [{ code: "IN", label: "INDIANA", ...project(41.45, -85.3) }];

  return {
    width,
    height: round(height),
    viewBox: `0 0 ${width} ${round(height)}`,
    markers,
    unplaced,
    outline: toPath(OHIO, project, true),
    countyLines: ohio.counties.map((line) => toPath(line, project, false).d).join(" "),
    ohioRiver: toPath(ohio.river, project, false),
    frame: toPath(INDIANA_EDGE, project, false),
    divide,
    lake,
    basins: watersheds.basins.map(({ slug, vertices }) => ({ slug, ...toPath(vertices, project, true) })),
    rivers: RIVERS.map((r) => ({ name: r.name, basin: r.basin, ...toPath(r.vertices, project, false) })),
    clusters,
    stateLabels,
    bounds,
    scale,
  };
}

/**
 * Center and scale as fractions of the unzoomed map. Fit the whole mapped
 * basin even when a second filter dims some towns. Include town centroids
 * outside their receiving watershed. Some units extend beyond the map frame.
 */
export function basinView(model: NetworkMapModel, basin: string) {
  const markers = model.markers.filter((m) => m.basinMajor === basin);
  const outline = model.basins.find((b) => b.slug === basin);
  const points = [
    ...markers,
    ...(outline?.points ?? []),
    ...model.rivers.filter((r) => r.basin === basin).flatMap((r) => r.points),
  ];
  if (!points.length) return undefined;
  const xs = points.map((p) => p.x / model.width);
  const ys = points.map((p) => p.y / model.height);
  const left = Math.min(...xs);
  const right = Math.max(...xs);
  const top = Math.min(...ys);
  const bottom = Math.max(...ys);
  const x = (left + right) / 2;
  const y = (top + bottom) / 2;
  // A boundary needs less breathing room than a marker with a town name.
  const radius = Math.max(
    0,
    ...markers.map((m) => Math.max(Math.abs(m.x / model.width - x), Math.abs(m.y / model.height - y))),
  );
  const zoom = Math.max(1, Math.min(4, 0.86 / Math.max(right - left, bottom - top), 0.37 / radius));
  return { x, y, zoom: Math.floor(zoom * 100) / 100 };
}

/**
 * Smooth a chosen reach into a single curve for lettering. Distances along the
 * projected channel keep the same reach on both maps regardless of resolution.
 * Reversing the interval lets the text read upright on westward stretches.
 */
export function riverGuide(points: MapPath["points"], start: number, end: number, below = false): string {
  const distance = [0];
  for (let i = 1; i < points.length; i++) {
    distance.push(distance[i - 1] + Math.hypot(points[i].x - points[i - 1].x, points[i].y - points[i - 1].y));
  }
  const length = distance[distance.length - 1];
  if (!length) return "";
  const sample = (fraction: number) => {
    const target = length * fraction;
    const i = distance.findIndex((d, j) => j > 0 && d >= target && d > distance[j - 1]);
    const a = points[i - 1];
    const b = points[i];
    const f = (target - distance[i - 1]) / (distance[i] - distance[i - 1]);
    return { x: a.x + (b.x - a.x) * f, y: a.y + (b.y - a.y) * f };
  };
  const a = sample(start);
  const b = sample(end);
  const dx = b.x - a.x;
  const dy = b.y - a.y;
  const span = Math.hypot(dx, dy);
  if (!span) return "";
  // In the local frame the chord is horizontal, and positive height points to
  // the chosen bank. Fit the bend by least squares, limiting letter rotation.
  const nx = (below ? -dy : dy) / span;
  const ny = (below ? dx : -dx) / span;
  const reach = points.flatMap((p, i) => {
    const f = distance[i] / length;
    if (f < Math.min(start, end) || f > Math.max(start, end)) return [];
    const x = p.x - a.x;
    const y = p.y - a.y;
    const t = (x * dx + y * dy) / (span * span);
    return t > 0 && t < 1 ? [{ height: x * nx + y * ny, weight: 4 * t * (1 - t) }] : [];
  });
  const sum = reach.reduce((s, p) => s + p.height * p.weight, 0);
  const squares = reach.reduce((s, p) => s + p.weight ** 2, 0);
  const bend = Math.max(-span / 8, Math.min(span / 8, squares ? sum / squares : 0));
  // Clear the outermost meander. The SVG adds the final gap in font units
  // so the space between lettering and water stays readable as the map zooms.
  const shift = Math.max(0, ...reach.map((p) => p.height - bend * p.weight));
  const point = (t: number, h: number) => `${round(a.x + t * dx + h * nx)},${round(a.y + t * dy + h * ny)}`;
  return `M${point(0, shift)} Q${point(0.5, shift + 2 * bend)} ${point(1, shift)}`;
}

/**
 * Latitude at the first crossing of a meridian, walking the divide west to east.
 * Some meridians cross more than once where the watershed doubles back.
 *
 * Returns `null` outside the divide's longitude span, where the question has no answer.
 */
export function divideLatAt(lon: number): number | null {
  for (let i = 0; i < DIVIDE.length - 1; i++) {
    const [latA, lonA] = DIVIDE[i];
    const [latB, lonB] = DIVIDE[i + 1];
    const [lo, hi] = lonA <= lonB ? [lonA, lonB] : [lonB, lonA];
    if (lon < lo || lon > hi) continue;
    if (lonB === lonA) return latA;
    return latA + ((lon - lonA) / (lonB - lonA)) * (latB - latA);
  }
  return null;
}
