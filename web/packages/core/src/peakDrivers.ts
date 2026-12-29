import { axisPaths, required, type Center, type ComparisonRow, type RunKey } from "./airPlacement";
import type { WindowRuns } from "./airWindows";
import { sector, speedBand, type Wind } from "./outageDrivers";

export type Cohort = "all" | "ew" | "ns" | "tail";
export const cohorts: Record<Cohort, string> = {
  all: "All",
  ew: "Larger east–west effect",
  ns: "Larger north–south effect",
  tail: "Largest north–south advantages",
};
export const gap = (r: ComparisonRow) => r.delta.ewAverage - r.delta.nsAverage;
export function peakGroups(rows: ComparisonRow[]) {
  const ew = rows.filter((r) => r.delta.dominance > 0);
  const ns = rows.filter((r) => r.delta.dominance < 0);
  const tail = rows
    .filter((r) => gap(r) > 0)
    .sort((a, b) => gap(b) - gap(a) || a.i - b.i)
    .slice(0, 25);
  const total = rows.reduce((s, r) => s + gap(r), 0);
  const without =
    rows.length > tail.length
      ? (total - tail.reduce((s, r) => s + gap(r), 0)) / (rows.length - tail.length)
      : null;
  return { groups: { all: rows, ew, ns, tail }, without, ties: rows.length - ew.length - ns.length };
}

export interface PeakEvent {
  i: number;
  center: Exclude<Center, "average">;
  start: number;
  hour: number;
  dir: number;
  speed: number;
  block: number;
  day: number;
  amount: number;
  ties: number;
}

// EW contribution minus NS contribution cancels the close and both corners
// exactly. A positive X − Y means that NS-only leaves a lower maximum.
// Attribute that contrast to the *higher* isolated peak, not to the wind at
// outage onset. Divide across every complete start sharing that peak so
// a single episode cannot be counted 18 times.
export function peakEvents(
  rows: ComparisonRow[],
  packed: ReadonlyMap<RunKey, WindowRuns>,
  full: number[],
  wind: Wind[],
  center: Center,
) {
  const valid = new Uint8Array(wind.length);
  for (const t of full) {
    if (t >= wind.length) throw new Error("Missing wind for complete start");
    valid[t] = 1;
  }
  const events: PeakEvent[] = [];
  const centers = center === "average" ? (["original", "northern"] as const) : ([center] as const);
  for (const c of centers) {
    const [, x, y] = axisPaths[c];
    for (const row of rows) {
      const i = row.i;
      const difference = row.raw[x] - row.raw[y];
      if (!difference) continue;
      const higher = difference > 0 ? x : y;
      const runs = required(packed, higher);
      const first = events.length;
      for (let k = runs.first[i]; k < runs.first[i + 1]; k++) {
        if (runs.values[k] !== row.raw[higher]) continue;
        const hour = runs.starts[k] + runs.delays[k];
        for (let start = runs.starts[k]; start < runs.starts[k] + runs.counts[k]; start++) {
          if (!valid[start]) continue;
          const w = wind[hour];
          if (!w || hour < start) throw new Error("Missing wind at a complete peak");
          events.push({
            i,
            center: c,
            start,
            hour,
            dir: sector(w[0]),
            speed: speedBand(w[1]),
            block: Math.floor((start % 24) / 3),
            day: Math.floor(start / 24),
            amount: 0,
            ties: 0,
          });
        }
      }
      const ties = events.length - first;
      if (!ties) throw new Error("No complete window for isolated peak");
      for (let j = first; j < events.length; j++) {
        events[j].amount = difference / centers.length / ties;
        events[j].ties = ties;
      }
    }
  }
  return events;
}

export const dimensions = ["dir", "speed", "block", "day", "hour", "start"] as const;
export type Dimension = (typeof dimensions)[number];
export type PeakFilters = Record<Dimension, number>;
export const clearFilters: PeakFilters = { dir: -1, speed: -1, block: -1, day: -1, hour: -1, start: -1 };
export type Bin = { ew: number; ns: number; net: number; key: number };
const bin = (key: number): Bin => ({ key, ew: 0, ns: 0, net: 0 });
function add(b: Bin, v: number) {
  if (v > 0) b.ns += v;
  else b.ew -= v;
  b.net = b.ns - b.ew;
}
export function explainPeaks(
  events: PeakEvent[],
  rows: ComparisonRow[],
  filters: PeakFilters,
  selected: number | null,
) {
  const points = new Map(rows.map((r) => [r.i, bin(r.i)]));
  const bins = {
    dir: new Map<number, Bin>(),
    speed: new Map<number, Bin>(),
    block: new Map<number, Bin>(),
    day: new Map<number, Bin>(),
    hour: new Map<number, Bin>(),
    start: new Map<number, Bin>(),
  };
  const total = bin(-1);
  const hours = new Set<number>(),
    starts = new Set<number>();
  const matches: PeakEvent[] = [];
  const n = selected === null ? rows.length : 1;
  for (const e of events) {
    const point = points.get(e.i);
    if (!point) continue;
    const included = selected === null || e.i === selected;
    let miss: Dimension | undefined;
    let multiple = false;
    for (const k of dimensions)
      if (filters[k] !== -1 && filters[k] !== e[k]) {
        if (miss) {
          multiple = true;
          break;
        }
        miss = k;
      }
    if (multiple) continue;
    if (!miss) add(point, e.amount);
    if (!included) continue;
    // Leave the current dimension open for comparing alternative bins.
    for (const k of dimensions) {
      if (miss && miss !== k) continue;
      const key = e[k];
      let b = bins[k].get(key);
      if (!b) {
        b = bin(key);
        bins[k].set(key, b);
      }
      add(b, e.amount / n);
    }
    if (miss) continue;
    add(total, e.amount / n);
    hours.add(e.hour);
    starts.add(e.start);
    matches.push(e);
  }
  const rank = (d: Dimension) =>
    [...bins[d].values()].sort((a, b) => Math.abs(b.net) - Math.abs(a.net) || a.key - b.key);
  const ranked = [...points.values()].sort((a, b) => Math.abs(b.net) - Math.abs(a.net) || a.key - b.key);
  return { bins, rank, ranked, points, total, matches, hours: hours.size, starts: starts.size };
}
