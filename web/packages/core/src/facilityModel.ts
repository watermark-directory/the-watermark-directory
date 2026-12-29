import type { FeatureCollection } from "geojson";
import { hasFeed, loadFeed } from "./bundle";
import { facilityKind, isEndedFacilityStatus } from "./facility";
import type { FacilityItem, GensetRatingBasis } from "./feeds";
import { facilityBackup } from "./gridBackdrop";
import { backupRegister, fmtBackupMw } from "./gridLoad";
import type { EvidenceKind } from "./evidence";
import type { FigureStatData } from "./viz";

const ratingNotes: Record<GensetRatingBasis, string> = {
  disclosed: "The record gives the rating for each generator.",
  draft_only: "The draft gives the rating. The issued permit withholds it.",
  draft_pending: "The rating comes from a draft permit awaiting a final decision.",
  derived: "Electrical output is estimated from the engine rating.",
};

export interface FacilitySystem {
  title: string;
  facts: (Omit<FigureStatData, "evidence"> & { evidence: EvidenceKind })[];
  explanation: string;
  citations: string[];
}

const number = new Intl.NumberFormat("en-US", { maximumFractionDigits: 6 });
const money = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  notation: "compact",
  maximumFractionDigits: 3,
});
const open = (label: string): FigureStatData => ({ label, value: "Undisclosed", evidence: "open" });
const cites = (...values: (string | null | undefined)[]) => [
  ...new Set(values.filter((s): s is string => !!s)),
];

/** The drawing's numbered key. Never borrow a site-level estimate for a sibling. */
export function facilitySystems(f: FacilityItem, stats: readonly FigureStatData[]): FacilitySystem[] {
  if (facilityKind(f) !== "data_center" || isEndedFacilityStatus(f.status)) return [];
  const fleet = facilityBackup(f);
  const load = stats.find((s) => s.label === "IT load");
  const cooling = stats.find((s) => s.label === "Cooling");
  const water: FigureStatData[] = [cooling ?? open("Cooling")];
  if (f.makeup_mgd != null)
    water.push({
      label: "Stated intake",
      value: number.format(f.makeup_mgd),
      unit: "MGD",
      evidence: "verified",
    });
  else water.push(open("Stated intake"));
  if (f.blowdown_mgd != null)
    water.push({
      label: f.blowdown_is_ceiling ? "Discharge ceiling" : "Planned discharge",
      value: number.format(f.blowdown_mgd),
      unit: "MGD",
      evidence:
        f.blowdown_is_ceiling || !f.blowdown_citation?.startsWith("[verified]") ? "inference" : "verified",
      sub: f.blowdown_is_ceiling
        ? "Capacity used as an upper bound on cooling discharge."
        : "Actual discharge can differ from the plan.",
    });
  else water.push(open("Cooling discharge"));
  if (f.equipment?.towers != null)
    water.push({
      label: "Towers listed in air permit",
      value: String(f.equipment.towers),
      evidence: "verified",
      sub: "Authorization alone does not establish that towers were built or used.",
    });
  return [
    {
      title: "Server hall",
      facts: [load ?? open("IT load")],
      explanation:
        "IT load is the power needed by computing equipment. Cooling and other building systems draw additional power.",
      citations: cites(f.it_load_citation, f.air_permit_citation),
    },
    {
      title: "Backup power",
      facts: [
        fleet
          ? {
              label: "Generator capacity",
              value: fmtBackupMw(fleet),
              evidence: backupRegister(fleet) === "verified" ? "verified" : "inference",
              sub: `${fleet.nEngines} generators × ${number.format(fleet.perEngineMw)} MW each. ${fleet.totalBasis === "derived" ? "Calculated total." : "Total as recorded."} ${ratingNotes[fleet.ratingBasis]}`,
            }
          : open("Generator capacity"),
      ],
      explanation:
        "Backup generators can supply power during outages. Adding their capacity to the IT load would overstate demand.",
      citations: cites(f.equipment?.scope, fleet?.cite, f.air_permit_citation),
    },
    {
      title: "Cooling & water",
      facts: water,
      explanation:
        "Cooling moves heat away from servers. The cooling method alone cannot establish how much water is consumed." +
        (f.makeup_mgd != null || f.blowdown_mgd != null ? " MGD means million gallons per day." : ""),
      citations: cites(f.cooling_model_citation, f.makeup_citation, f.blowdown_citation),
    },
    {
      title: "Buildings & investment",
      facts: [
        ...(f.building_footprint_acres == null
          ? []
          : [
              {
                label: "Estimated building footprint",
                value: number.format(f.building_footprint_acres),
                unit: "acres",
                evidence: "inference" as const,
                sub: "Ground area covered by buildings on the plan.",
              },
            ]),
        f.gross_floor_area_sqft == null
          ? open("Gross floor area")
          : {
              label: "Reported floor area",
              value: number.format(f.gross_floor_area_sqft),
              unit: "sq ft",
              evidence: "reference",
            },
        f.disclosed_investment_usd == null
          ? open("Investment")
          : {
              label: "Reported investment",
              value: money.format(f.disclosed_investment_usd),
              evidence: "reference",
            },
      ],
      explanation:
        "Floor area counts building space, including support rooms. Investment figures can cover several phases and may differ from spending to date.",
      citations: cites(
        f.building_plan?.citation,
        f.equipment_plan?.citation,
        f.building_footprint_citation,
        f.facility_type,
        f.disclosure_citation,
      ),
    },
  ];
}

type Point = [number, number];
interface Shape {
  planUse?: string;
  siteArea?: boolean;
  possibleUnit?: string | null;
  inferred?: boolean;
  equipment?: boolean;
  label: string;
  detail?: string;
  rings: Point[][];
}

/** Preserve relative scale, holes and disjoint polygons. Plan coordinates already
 * run down the sheet. Parcel lon/lat uses a local equirectangular projection. */
export function fitDrawing(shapes: Shape[], geographic = false) {
  const points = shapes.flatMap((s) => s.rings.flat());
  if (!points.length) return [];
  let left = Infinity,
    right = -Infinity,
    top = Infinity,
    bottom = -Infinity;
  for (const [x, y] of points) {
    left = Math.min(left, x);
    right = Math.max(right, x);
    top = Math.min(top, y);
    bottom = Math.max(bottom, y);
  }
  const sx = geographic ? Math.cos(((top + bottom) * Math.PI) / 360) : 1;
  const scale = Math.min(610 / ((right - left) * sx), 294 / (bottom - top));
  if (!Number.isFinite(scale)) return [];
  const project = ([x, y]: Point): Point => [
    Math.round((340 + (x - (left + right) / 2) * sx * scale) * 10) / 10,
    Math.round((172 + (y - (top + bottom) / 2) * (geographic ? -scale : scale)) * 10) / 10,
  ];
  return shapes.map(({ label, rings, detail, equipment, inferred, siteArea, possibleUnit, planUse }) => {
    const paths = rings.map((r) => r.map(project));
    const [xs, ys] = [0, 1].map((axis) => paths.flat().map((p) => p[axis]));
    return {
      label,
      detail,
      equipment,
      inferred,
      siteArea,
      possibleUnit,
      planUse,
      vertices: paths[0],
      path: paths.map((r) => `M${r.join("L")}Z`).join(" "),
      x: (Math.min(...xs) + Math.max(...xs)) / 2,
      y: (Math.min(...ys) + Math.max(...ys)) / 2,
    };
  });
}

function sheetShapes(plan: FacilityItem["building_plan"]): Shape[] {
  // Area ratios need no guessed map scale. Use the unrounded trace, never
  // screen coordinates or gross floor space, and include the hubs.
  const outlines = Object.entries(plan?.outlines ?? {}).map(([label, ring]) => {
    const area =
      Math.abs(
        ring.reduce((sum, [x, y], i) => {
          const [a, b] = ring[(i + 1) % ring.length];
          return sum + x * b - y * a;
        }, 0),
      ) / 2;
    return { label, ring, area };
  });
  const total = outlines.reduce((sum, item) => sum + item.area, 0);
  return [
    ...outlines.map(({ label, ring, area }) => ({
      label,
      rings: [ring],
      detail:
        outlines.length === 1
          ? "Only building traced on this sheet"
          : total > 0
            ? `About ${((100 * area) / total).toFixed(1)}% of the traced building area`
            : undefined,
    })),
    ...(plan?.equipment ?? []).map((group) => ({ ...group, equipment: true })),
    ...(plan?.context_plan?.areas ?? []).map(({ possible_unit, ...area }) => ({
      ...area,
      siteArea: true,
      possibleUnit: possible_unit,
    })),
    ...(plan?.candidates ?? []).map((group) => ({ ...group, planUse: group.plan_use, inferred: true })),
  ];
}

export function planShapes(plan: FacilityItem["building_plan"]) {
  return fitDrawing(sheetShapes(plan));
}

// One scale and rotation for the entire trace, anchored to a cited landmark.
// Sheet y points clockwise from x. Never stretch the image to parcel bounds.
export function registeredShapes(plan: FacilityItem["building_plan"]): Shape[] {
  const registration = plan?.registration;
  if (!registration) return [];
  const { origin, latitude, longitude, bearing, metres_per_pixel } = registration;
  const angle = (bearing * Math.PI) / 180;
  const c = Math.cos(angle),
    s = Math.sin(angle);
  const degrees = metres_per_pixel / 111120;
  const lonScale = degrees / Math.cos((latitude * Math.PI) / 180);
  function locate([x, y]: Point): Point {
    const dx = x - origin[0],
      dy = y - origin[1];
    return [longitude + (s * dx + c * dy) * lonScale, latitude + (c * dx - s * dy) * degrees];
  }
  return sheetShapes(plan).map((shape) => ({ ...shape, rings: shape.rings.map((r) => r.map(locate)) }));
}

export function facilityDrawings(slug: string, f: FacilityItem) {
  const buildings = planShapes(f.building_plan);
  const parcels: Shape[] = [];
  // geo/campus belongs only to the site's primary. An explicit second-campus
  // parcel path still doesn't make that site-level geometry its own.
  if (f.is_primary && f.parcels_relpath && hasFeed("geo/campus", slug)) {
    const geo = loadFeed<FeatureCollection>("geo/campus", slug);
    for (const { geometry: g, properties: p } of geo.features) {
      const polygons =
        g.type === "Polygon" ? [g.coordinates] : g.type === "MultiPolygon" ? g.coordinates : [];
      const rings = polygons
        .flat()
        .map((r) => r.map(([x, y]): Point => [x, y]))
        .filter((r) => r.length >= 3);
      if (rings.length)
        parcels.push({
          label: [p?.parcel_id, p?.label].filter(Boolean).join(" · ") || "Campus parcel",
          detail:
            typeof p?.acreage === "number"
              ? `${p.acreage} acres on the parcel record`
              : p?.grantee || undefined,
          rings,
        });
    }
  }
  const overlay = parcels.length ? registeredShapes(f.building_plan) : [];
  const imagery = overlay.length ? f.building_plan?.imagery : null;
  const frame: Shape[] = imagery ? [{ label: "Image frame", rings: [imagery.corners] }] : [];
  const map = fitDrawing([...parcels, ...overlay, ...frame], true);
  // The three projected pixel edges retain grid convergence in the satellite layer.
  const corners = frame.length ? map.pop()?.vertices : null;
  let rasterTransform: string | undefined;
  if (corners) {
    const [[x, y], [u, v], [a, b]] = corners;
    rasterTransform = `matrix(${u - x} ${v - y} ${a - x} ${b - y} ${x} ${y})`;
  }
  return {
    buildings,
    parcels: map.slice(0, parcels.length),
    overlay: map.slice(parcels.length),
    rasterTransform,
  };
}

// A section through one rectangular hall needs a single drawing frame. Never
// combine a separate yard exhibit with a building from another design phase.
export function facilitySection(plan: FacilityItem["building_plan"]) {
  if (!plan?.equipment.length || Object.keys(plan.outlines).length !== 1) return null;
  const [[label, floor]] = Object.entries(plan.outlines);
  if (
    floor.length !== 4 ||
    new Set(floor.map(([x]) => x)).size !== 2 ||
    new Set(floor.map(([, y]) => y)).size !== 2 ||
    floor.some(([x, y], i) => {
      const [a, b] = floor[(i + 1) % 4];
      return (a === x) === (b === y);
    })
  )
    return null;

  const { project, scale } = sheetCamera({ ...plan, candidates: [], context_plan: null }, 496);
  const [left, right] = bounds(floor, 0),
    [back, front] = bounds(floor, 1);
  const at = (u: number, v: number, z = 0) =>
    project([left + u * (right - left), back + v * (front - back)], z);
  const groups = plan.equipment.map((group) => {
    const rings = group.rings.map((r) => r.map((p) => project(p)));
    const vertices = rings.flat();
    const [, hi] = bounds(vertices, 0);
    const side = hi < 360 ? -1 : 1;
    const above = group.rings.flat().every(([, y]) => y <= back);
    const anchor = vertices.reduce((a, b) => (side * b[0] > side * a[0] ? b : a));
    return { ...group, rings, anchor, side, above };
  });
  return {
    label,
    floor: floor.map((p) => project(p)),
    groups,
    at,
    height: Math.min(31, (front - back) * scale * 0.32),
  };
}

const bounds = (vertices: Point[], axis: number) => {
  const v = vertices.map((p) => p[axis]);
  return [Math.min(...v), Math.max(...v)] as const;
};

function sheetCamera(plan: NonNullable<FacilityItem["building_plan"]>, width: number) {
  // Orthographic camera. Apply the same rotation, pitch and uniform scale
  // to every sheet vertex. Heights are illustrative, in drawing units.
  const angle = Math.PI / 8;
  const c = Math.cos(angle),
    s = Math.sin(angle);
  const rotate = ([x, y]: Point): Point => [c * x - s * y, (s * x + c * y) * 0.55];
  const points = sheetShapes(plan)
    .flatMap((s) => s.rings.flat())
    .map(rotate);
  const [x0, x1] = bounds(points, 0),
    [y0, y1] = bounds(points, 1);
  const scale = Math.min(width / (x1 - x0), 316 / (y1 - y0));
  const project = (pt: Point, z = 0): Point => {
    const [x, y] = rotate(pt);
    return [
      +(360 + (x - (x0 + x1) / 2) * scale).toFixed(2),
      +(202 + (y - (y0 + y1) / 2) * scale - z).toFixed(2),
    ];
  };

  return { project, scale };
}

// Preserve concavities in the data halls and hubs. Only the far edges rise
// to full illustrative height, so the viewer can see the traced floors.
export function campusSection(plan: NonNullable<FacilityItem["building_plan"]>, hasRows = false) {
  const { project } = sheetCamera(plan, 620);
  return sheetShapes(plan).map((shape) => {
    const rings = shape.rings.map((r) => r.map((p) => project(p)));
    const [left, right] = bounds(rings.flat(), 0);
    const [top, bottom] = bounds(rings.flat(), 1);
    const h = shape.equipment ? 6 : Math.min(hasRows ? 13 : 26, Math.max(10, (bottom - top) * 0.52));
    const walls = shape.siteArea
      ? []
      : rings.flatMap((ring) => {
          const area = ring.reduce((sum, [x, y], i) => {
            const [a, b] = ring[(i + 1) % ring.length];
            return sum + x * b - y * a;
          }, 0);
          return ring.map(([x, y], i) => {
            const [a, b] = ring[(i + 1) % ring.length];
            const rear = (a - x) * area > 0;
            const z = rear ? h : h * 0.18;
            return { rear, path: `M${x},${y}L${a},${b}v-${z}L${x},${y - z}Z` };
          });
        });
    return { ...shape, rings, walls, x: (left + right) / 2, y: (top + bottom) / 2, top, bottom };
  });
}

export interface EquipmentRow {
  label: string;
  hall: string;
  inferredHall: boolean;
  kind: "generators" | "towers";
  detail: string;
  centres: Point[];
  scale: number;
}

// The permit identifies groups, not positions. Use the span of the long
// pads for count symbols, never assign a unit ID to a specific rectangle.
export function equipmentRows(f: FacilityItem, detail = false): EquipmentRow[] {
  const plan = f.building_plan;
  const layout = f.equipment?.hall_layout;
  if (!plan || !layout || !f.equipment) return [];
  const generators = f.equipment.generator_groups[layout.generator_groups[0]];
  const towers = Object.values(layout.tower_groups)[0];
  const ref = plan.outlines[layout.reference_hall];
  const long = plan.equipment.find((g) => g.label === layout.generator_row)?.rings;
  const mcp = plan.equipment.find((g) => g.label === layout.tower_row)?.rings;
  if (!ref || !long?.length || mcp?.length !== towers || !generators) return [];
  const { project, scale } = detail
    ? sheetCamera({ ...plan, candidates: [], context_plan: null }, 496)
    : sheetCamera(plan, 620);
  const [x0, x1] = bounds(ref, 0),
    [y0, y1] = bounds(ref, 1);
  const [start, end] = bounds(long.flat(), 0);
  const [north, south] = bounds(long.flat(), 1);
  const pitch = (end - start) / generators;
  const engines: Point[] = Array.from({ length: generators }, (_, i) => [
    start + (i + 0.5) * pitch,
    (north + south) / 2,
  ]);
  const fans: Point[] = mcp.map((r) => {
    const [l, rgt] = bounds(r, 0),
      [t, b] = bounds(r, 1);
    return [(l + rgt) / 2, (t + b) / 2];
  });
  const rows: EquipmentRow[] = [];
  for (const [hall, evidence] of Object.entries(layout.hall_evidence)) {
    const inferredHall = hall !== layout.reference_hall;
    if (detail && inferredHall) continue;
    const ring = inferredHall ? plan.candidates?.find((g) => g.label === hall)?.rings[0] : ref;
    if (!ring) continue;
    const [l, r] = bounds(ring, 0),
      [t, b] = bounds(ring, 1);
    // Limit translated layouts to matching hall dimensions.
    if (r - l !== x1 - x0 || b - t !== y1 - y0) continue;
    const shift = ([x, y]: Point) => project([x + l - x0, y + t - y0]);
    for (const kind of ["generators", "towers"] as const) {
      const engine = kind === "generators";
      const centres = (engine ? engines : fans).map(shift);
      const label = `${hall} · ${centres.length} ${engine ? "generators" : "cooling towers"}`;
      rows.push({
        label,
        hall,
        kind,
        inferredHall,
        centres,
        scale: (scale * pitch) / 10,
        detail: `Inferred ${engine ? "generator" : "cooling"} row. ${evidence}`,
      });
    }
  }
  return rows;
}
