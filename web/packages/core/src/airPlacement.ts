import type { AxisCase, RowCase, PlacementCase, WindowIndex, DispersionField } from "./feeds";
import { alignedWindows, type WindowRuns, type WindowMetric } from "./airWindows";

export const templates = ["grid", "north", "spread", "north-spread", "final"] as const;
export type Template = (typeof templates)[number];
export type RunKey = Template | RowCase | AxisCase;
export type Study = "placement" | "spacing" | "axes";
export const rowCases = [
  "compact",
  "apart",
  "turned",
  "north-compact",
  "north-apart",
  "north-turned",
] as const;
export const paths = {
  original: ["grid", "compact", "apart", "turned", "spread"],
  northern: ["north", "north-compact", "north-apart", "north-turned", "north-spread"],
} as const;
export type Center = keyof typeof paths | "average";
export const axisPaths = {
  original: ["compact", "ew", "ns", "apart"],
  northern: ["north-compact", "north-ew", "north-ns", "north-apart"],
} as const;
export const axisKeys = [...axisPaths.original, ...axisPaths.northern] as const;
export const axisCards = ["ewAverage", "nsAverage", "bothAxes"] as const;
export const axisDirect = ["ewOnly", "nsOnly", "axisInteraction", "bothAxes"] as const;
export const axisEffectsList = [
  ...axisCards,
  "ewOnly",
  "nsOnly",
  "axisInteraction",
  "ewLast",
  "nsLast",
  "dominance",
] as const;
export type AxisEffect = (typeof axisEffectsList)[number];
export function isAxisEffect(k: string): k is AxisEffect {
  return axisEffectsList.some((effect) => effect === k);
}
export function hasAxes(p: DispersionField["placement"]) {
  return (
    !!p?.row_geometry && axisKeys.every((k) => p.cases.some((c) => c.case === k && c.run.state === "current"))
  );
}

// Four corners of the same 2 × 2 comparison, independently at each northing.
// Use the statistic at each home before averaging. Keep half/quarter hits exact.
export function axisEffects(value: (k: RunKey) => number, center: Center) {
  const corner = (i: number) =>
    center === "average"
      ? (value(axisPaths.original[i]) + value(axisPaths.northern[i])) / 2
      : value(axisPaths[center][i]);
  const close = corner(0),
    ew = corner(1),
    ns = corner(2),
    both = corner(3);
  const ewOnly = ew - close,
    nsOnly = ns - close,
    ewLast = both - ns,
    nsLast = both - ew;
  const ewAverage = (ewOnly + ewLast) / 2,
    nsAverage = (nsOnly + nsLast) / 2;
  return {
    ewOnly,
    nsOnly,
    ewLast,
    nsLast,
    axisInteraction: ewLast - ewOnly,
    ewAverage,
    nsAverage,
    dominance: Math.abs(ewAverage) - Math.abs(nsAverage),
    bothAxes: both - close,
  };
}

export function axisPairs(effect: AxisEffect, center: Exclude<Center, "average">): [RunKey, RunKey][] {
  const [close, ew, ns, both] = axisPaths[center];
  switch (effect) {
    case "dominance":
      return [
        [close, ew],
        [close, ns],
        [ns, both],
        [ew, both],
      ];
    case "ewOnly":
      return [[close, ew]];
    case "nsOnly":
      return [[close, ns]];
    case "ewLast":
      return [[ns, both]];
    case "nsLast":
      return [[ew, both]];
    case "ewAverage":
      return [
        [close, ew],
        [ns, both],
      ];
    case "nsAverage":
      return [
        [close, ns],
        [ew, both],
      ];
    case "axisInteraction":
      return [
        [close, ew],
        [ns, both],
      ];
    case "bothAxes":
      return [[close, both]];
  }
}
export const stageNames = ["Grid", "Close rows", "Halls apart", "Rows turned", "Hub moved"] as const;
export const steps = ["formation", "spacing", "orientation", "hub", "allRows"] as const;
export type Step = (typeof steps)[number];
export function isStep(key: string): key is Step {
  return steps.some((k) => k === key);
}
export function rowEffects(value: (k: RunKey) => number, center: Center) {
  // Take differences of like statistics first, then average across centers.
  // Combining concentrations before taking peaks would answer a different question.
  const stage = (i: number) =>
    center === "average"
      ? (value(paths.original[i]) + value(paths.northern[i])) / 2
      : value(paths[center][i]);
  return {
    formation: stage(1) - stage(0),
    spacing: stage(2) - stage(1),
    orientation: stage(3) - stage(2),
    hub: stage(4) - stage(3),
    allRows: stage(4) - stage(0),
  };
}
export function stepPair(step: Step, center: Exclude<Center, "average">): [RunKey, RunKey] {
  const i = steps.indexOf(step);
  const path = paths[center];
  return step === "allRows" ? [path[0], path[4]] : [path[i], path[i + 1]];
}
export function required<T>(data: ReadonlyMap<RunKey, T>, key: RunKey): T {
  const x = data.get(key);
  if (x === undefined) throw new Error(`Missing matched run ${key}`);
  return x;
}
export const templateName: Record<RunKey, string> = {
  ew: "East–west only",
  ns: "North–south only",
  "north-ew": "North · east–west only",
  "north-ns": "North · north–south only",
  compact: "Close rows",
  apart: "Halls apart",
  turned: "Rows turned",
  "north-compact": "North · close rows",
  "north-apart": "North · halls apart",
  "north-turned": "North · rows turned",
  grid: "Original grid",
  north: "North only",
  spread: "Spread only",
  "north-spread": "North + spread",
  final: "Inferred layout",
};
export function experimentIndices(
  field: DispersionField,
  study: Study = "placement",
): Map<RunKey, WindowIndex> | null {
  const p = field.placement;
  if (!p || !field.residential) return null;
  const current = (halls: number) =>
    field.windows?.find((w) => w.halls === halls && w.run.state === "current")?.index;
  const variant = (id: PlacementCase) =>
    p.cases.find((c) => c.case === id && c.run.state === "current")?.index;
  const grid = current(0),
    final = current(p.halls);
  if (!grid || !final || grid.receptors !== field.residential.points.length) return null;
  if (study !== "placement" && !p.row_geometry) return null;
  const indices = new Map<RunKey, WindowIndex>([
    ["grid", grid],
    ["final", final],
  ]);
  const variants: PlacementCase[] =
    study === "axes"
      ? [...axisKeys]
      : ["north", "spread", "north-spread", ...(study === "spacing" ? rowCases : [])];
  for (const k of variants) {
    const index = variant(k);
    if (!index) return null;
    indices.set(k, index);
  }
  return [...indices.values()].every((idx) => alignedWindows(grid, idx)) ? indices : null;
}

// Deltas use integer hit counts or scaled peak statistics. Divide only for
// display so the decomposition and the zero class don't depend on rounding.
export type Measures = Record<Template, number>;
export function separate(v: Measures) {
  const both = v["north-spread"];
  const north = v.north - v.grid;
  const spread = v.spread - v.grid;
  const interaction = both - v.north - v.spread + v.grid;
  return {
    north,
    spread,
    interaction,
    northAfterSpread: both - v.spread,
    spreadAfterNorth: both - v.north,
    northAverage: north + interaction / 2,
    spreadAverage: spread + interaction / 2,
    combined: both - v.grid,
    east: v.final - both,
    total: v.final - v.grid,
  };
}
export type Effect = keyof ReturnType<typeof separate> | Step | AxisEffect;
export const effects: Record<Effect, string> = {
  dominance: "Larger directional effect",
  ewAverage: "East–west",
  nsAverage: "North–south",
  bothAxes: "Hall spacing",
  ewOnly: "East–west only",
  nsOnly: "North–south only",
  axisInteraction: "Interaction",
  ewLast: "East–west after north–south",
  nsLast: "North–south after east–west",
  formation: "Form rows",
  spacing: "Hall spacing",
  orientation: "Row angle",
  hub: "Hub move",
  allRows: "All spreading",
  northAverage: "North shift",
  spreadAverage: "Spreading",
  east: "East shift",
  total: "Overall",
  north: "North only",
  spread: "Spread only",
  interaction: "Interaction",
  combined: "North + spread",
  northAfterSpread: "North after spreading",
  spreadAfterNorth: "Spread after shifting north",
};
export const effectPairs: Partial<Record<Effect, [Template, Template]>> = {
  north: ["grid", "north"],
  spread: ["grid", "spread"],
  northAfterSpread: ["spread", "north-spread"],
  spreadAfterNorth: ["north", "north-spread"],
  combined: ["grid", "north-spread"],
  east: ["north-spread", "final"],
  total: ["grid", "final"],
};

export interface Profile {
  hits: number;
  maximum: number;
  median: number;
  p95: number;
  firstMax: number;
  peakHour: number;
}

// Work on runs directly so even the full study need not expand the home/start matrix.
export function summarize(
  runs: WindowRuns,
  idx: WindowIndex,
  full: number[],
  cut: number,
  quantiles: boolean,
): Profile[] {
  const count = new Uint32Array(idx.starts + 1);
  for (const t of full) count[t + 1] = 1;
  for (let t = 1; t < count.length; t++) count[t] += count[t - 1];
  const sample = new Uint32Array(full.length);
  const rows: Profile[] = [];
  for (let i = 0; i < idx.receptors; i++) {
    let maximum = -1,
      firstMax = -1,
      peakHour = -1,
      hits = 0;
    for (let k = runs.first[i]; k < runs.first[i + 1]; k++) {
      const start = runs.starts[k],
        a = count[start],
        b = count[start + runs.counts[k]];
      if (a === b) continue;
      const v = runs.values[k];
      if (v >= cut) hits += b - a;
      if (v > maximum) {
        maximum = v;
        firstMax = full[a];
        peakHour = v ? start + runs.delays[k] : -1;
      }
      if (quantiles) sample.fill(v, a, b);
    }
    if (quantiles) sample.sort();
    const rank = (q: number) =>
      quantiles && full.length ? sample[Math.ceil(full.length * q) - 1] : Number.NaN;
    rows.push({
      hits,
      maximum: maximum < 0 ? Number.NaN : maximum,
      firstMax,
      peakHour,
      median: rank(0.5),
      p95: rank(0.95),
    });
  }
  return rows;
}

export function atStart(r: WindowRuns, i: number, t: number) {
  let lo = r.first[i],
    hi = r.first[i + 1];
  while (lo + 1 < hi) {
    const mid = (lo + hi) >>> 1;
    if (r.starts[mid] <= t) lo = mid;
    else hi = mid;
  }
  return { value: r.values[lo], peakHour: r.values[lo] ? r.starts[lo] + r.delays[lo] : -1 };
}
export function mapTemplates<T>(fn: (k: Template) => T): Record<Template, T> {
  return {
    grid: fn("grid"),
    north: fn("north"),
    spread: fn("spread"),
    "north-spread": fn("north-spread"),
    final: fn("final"),
  };
}

export interface ComparisonRow {
  i: number;
  trade: boolean;
  raw: Record<string, number>;
  delta: Record<string, number>;
}

export function comparePlacement(
  runs: ReadonlyMap<RunKey, WindowRuns>,
  profiles: ReadonlyMap<RunKey, Profile[]>,
  metric: WindowMetric,
  t: number,
  center?: Center,
  axes = false,
): ComparisonRow[] {
  const final = required(profiles, "final");
  return required(profiles, "grid").map((g, i) => {
    const f = final[i];
    const value = (k: RunKey) =>
      metric === "start"
        ? atStart(required(runs, k), i, t).value
        : required(profiles, k)[i][metric === "frequency" ? "hits" : metric];
    const trade = f.hits > g.hits && f.maximum < g.maximum;
    if (axes) {
      const raw = Object.fromEntries(axisKeys.map((k) => [k, value(k)]));
      return { i, trade, raw, delta: axisEffects((k) => raw[k], center ?? "average") };
    }
    const raw = mapTemplates(value);
    if (!center) return { i, trade, raw, delta: separate(raw) };
    const all = { ...raw, ...Object.fromEntries(rowCases.map((k) => [k, value(k)])) } as Record<
      string,
      number
    >;
    return { i, trade, raw: all, delta: rowEffects((k) => all[k], center) };
  });
}
