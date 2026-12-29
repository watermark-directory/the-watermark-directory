import type { DispersionField, DispersionPeriodField, ConcentrationScreen } from "./feeds";

export type Point = [number, number];

export interface LayoutCase {
  name: string;
  detail: string;
  points: Point[];
  period?: DispersionPeriodField;
  screen?: ConcentrationScreen;
  status: "current" | "missing" | "stale";
  hub?: string;
}

export const airSpecies = (pol: string) => (pol === "NOx" ? "NO₂" : pol);

export const scheduleNames = {
  continuous: "Continuous",
  testing: "Monthly tests",
  outage: "Tests + 18 h outage",
  event: "Outage only",
};
export type Schedule = keyof typeof scheduleNames;

export function scheduleType(id: string): Schedule {
  if (id.startsWith("event-")) return "event";
  if (id.startsWith("outage-")) return "outage";
  return id === "testing" || id === "outage" ? id : "continuous";
}

export function dateLabel(day: string) {
  return new Date(`${day}T12:00:00Z`).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  });
}
export function fromDirection(deg: number) {
  return ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"][
    Math.round(deg / 22.5) % 16
  ];
}

export function weatherCases(field: DispersionField, mode: Schedule, ave: string) {
  return (field.schedules ?? [])
    .flatMap((row) => {
      const weather = row.weather;
      if (!weather || scheduleType(row.schedule) !== mode) return [];
      const data = scheduleField(field, row.schedule);
      return data ? [{ weather, id: row.schedule, cases: compareLayouts(data, ave) }] : [];
    })
    .sort((a, b) => a.weather.day.localeCompare(b.weather.day));
}

// Reuse the receptor geometry only. Both sides of every difference come from
// the same schedule, even when a run is stale or only partially published.
export function scheduleField(field: DispersionField, id: string): DispersionField | undefined {
  if (id === "continuous") return field;
  const data = field.schedules?.find((s) => s.schedule === id);
  if (!data) return undefined;
  return {
    ...field,
    available: data.run?.state === "current",
    residential_run: data.residential_run,
    layouts: data.layouts,
    periods: data.periods,
    screens: data.screens,
    engine_version: data.run?.engine.version ?? "",
    note: data.basis,
    caveats: [data.basis],
  };
}

export function compareLayouts(field: DispersionField, ave: string): LayoutCase[] {
  const pick = (periods: DispersionPeriodField[], run: DispersionField["residential_run"]) => {
    const p = periods.find(
      (p) => p.averaging_period === ave && p.values.length === field.grid.nx * field.grid.ny,
    );
    if (!p) return undefined;
    return run?.state === "current" && p.residential_values?.length === field.residential?.points.length
      ? p
      : { ...p, residential_values: undefined };
  };
  const peak = (screens?: ConcentrationScreen[]) => screens?.find((s) => s.averaging_period === ave);
  const baseline: LayoutCase = {
    name: "Uniform grid",
    detail: "Original screen",
    points: field.sources_m ?? [],
    period: field.available ? pick(field.periods, field.residential_run) : undefined,
    screen: field.available ? peak(field.screens) : undefined,
    status: field.available ? "current" : "missing",
  };
  return [
    baseline,
    ...(field.layouts ?? []).map((layout): LayoutCase => {
      const status = layout.run?.state ?? "missing";
      return {
        status,
        name: layout.halls.length === 1 ? "One hall" : `${layout.halls.length} halls`,
        detail: layout.halls.join(" + "),
        points: layout.sources_m,
        hub: layout.hub_id,
        period: status === "current" ? pick(layout.periods, layout.residential_run) : undefined,
        screen: status === "current" ? peak(layout.screens) : undefined,
      };
    }),
  ];
}

// All runs use the same receptor frame. Preserve the exact plotted node when
// switching layout or period rather than interpolating across the parcel mask.
export function geographic(field: DispersionField, [x, y]: Point): Point {
  const { source_lon, source_lat } = field.geo_ref;
  return [source_lon + x / (111320 * Math.cos((source_lat * Math.PI) / 180)), source_lat + y / 111320];
}

export function nearestNode(field: DispersionField, [lon, lat]: Point): number | null {
  const { sw_lon, sw_lat, ne_lon, ne_lat } = field.geo_ref;
  const { nx, ny } = field.grid;
  if (lon < sw_lon || lon > ne_lon || lat < sw_lat || lat > ne_lat) return null;
  return (
    Math.round(((lat - sw_lat) / (ne_lat - sw_lat)) * (ny - 1)) * nx +
    Math.round(((lon - sw_lon) / (ne_lon - sw_lon)) * (nx - 1))
  );
}

export function nodeOffset(field: DispersionField, index: number): Point {
  const { nx, dx_m, dy_m, x0_m, y0_m } = field.grid;
  return [x0_m + (index % nx) * dx_m, y0_m + Math.floor(index / nx) * dy_m];
}

// Compare only shared, unmasked grid receptors. Boundary-only points contribute
// to the ambient maxima, but are absent from both gridded surfaces.
export function gridChanges(reference: DispersionPeriodField, candidate: DispersionPeriodField) {
  let count = 0,
    higher = 0,
    largest = 0,
    index: number | null = null;
  if (
    reference.averaging_period !== candidate.averaging_period ||
    reference.values.length !== candidate.values.length
  )
    return null;
  reference.values.forEach((value, i) => {
    const next = candidate.values[i];
    if (value == null || next == null) return;
    count++;
    const delta = next - value;
    if (delta > 0) higher++;
    if (delta > largest) {
      largest = delta;
      index = i;
    }
  });
  return count ? { count, higher, index } : null;
}

export function differenceGrid(reference?: DispersionPeriodField, candidate?: DispersionPeriodField) {
  if (
    !reference ||
    !candidate ||
    reference.averaging_period !== candidate.averaging_period ||
    reference.values.length !== candidate.values.length
  )
    return null;
  const subtract = (base: (number | null)[], next: (number | null)[]) =>
    base.map((a, i) => {
      const b = next[i];
      return a == null || b == null ? null : b - a;
    });
  return {
    values: subtract(reference.values, candidate.values),
    boundary_values: subtract(reference.boundary_values ?? [], candidate.boundary_values ?? []),
  };
}

export function dwellingChanges(
  field: DispersionField,
  reference?: DispersionPeriodField,
  candidate?: DispersionPeriodField,
) {
  const data = field.residential;
  const original = reference?.residential_values;
  const proposed = candidate?.residential_values;
  if (
    !data ||
    data.site !== field.site ||
    reference?.averaging_period !== candidate?.averaging_period ||
    original?.length !== data.points.length ||
    proposed?.length !== data.points.length
  )
    return [];
  // The feed joins both plotfiles by projected coordinate to this inventory order.
  // A dwelling may have a valid result even when the nearest grid node is masked.
  return data.points
    .flatMap(([id, lon, lat, kind, year], index) => {
      const point: Point = [lon, lat];
      const before = original[index],
        after = proposed[index];
      if (!Number.isFinite(before) || !Number.isFinite(after)) return [];
      return [{ id, point, year, kind, index, delta: after - before, before, after }];
    })
    .sort((a, b) => b.delta - a.delta || a.id - b.id);
}

export type DwellingChange = ReturnType<typeof dwellingChanges>[number];

// Maximize at each individual building first. A single extreme receptor must
// never determine which window gets reported at another building.
export function highestByHome(
  field: DispersionField,
  windows: ReturnType<typeof weatherCases>,
  layout: number,
) {
  const winners = new Map<number, DwellingChange & { day: string }>();
  for (const { weather, cases } of windows) {
    const period = cases[layout]?.period;
    if (period?.averaging_period !== "EVENT") continue;
    for (const h of dwellingChanges(field, period, period)) {
      const prev = winners.get(h.id);
      if (!prev || h.after > prev.after) winners.set(h.id, { ...h, day: weather.day });
    }
  }
  return [...winners.values()].sort((a, b) => b.after - a.after || a.id - b.id);
}

// The ambient screen and its comparison counts must keep their on-site mask.
export function displayPeriod(period?: DispersionPeriodField) {
  if (!period?.onsite?.length) return period;
  const values = period.values.slice();
  for (const [index, value] of period.onsite) if (values[index] === null) values[index] = value;
  return { ...period, values };
}
