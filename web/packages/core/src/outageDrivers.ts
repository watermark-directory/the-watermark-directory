import type { HomeStats } from "./airWindows";
export type Wind = [number, number] | null;
export const directions = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"];
export const bands = ["<2", "2–<4", "4–<6", "≥6"];
export const blocks = Array.from(
  { length: 8 },
  (_, i) => `${String(3 * i).padStart(2, "0")}–${String(3 * i + 2).padStart(2, "0")}`,
);
export const sector = (from: number) => Math.floor((from + 22.5) / 45) % 8;
export const speedBand = (ms: number) => (ms < 2 ? 0 : ms < 4 ? 1 : ms < 6 ? 2 : 3);
export type Source = { values: Uint32Array; delays: Uint8Array };
export type Pair = { stats: HomeStats; baseline?: HomeStats };
export type Filter = { dir: number; speed: number; block: number };
export const allWinds: Filter = { dir: -1, speed: -1, block: -1 };

export function peakHour(source: Source, base: number, start: number) {
  const delay = source.delays[base + start];
  return start < 0 || delay === 255 ? -1 : start + delay;
}

// Store only threshold crossings. Positive = layout only, negative = grid only.
// The signed start is one-based to retain the midnight start on January 1.
export function crossings(
  layout: Source,
  grid: Source,
  starts: number,
  complete: number[],
  cut: number,
  pairs: Pair[],
) {
  return pairs.map(({ stats, baseline }, i) => {
    const base = i * starts;
    const events: number[] = [];
    for (const t of complete) {
      const a = layout.values[base + t] >= cut,
        b = grid.values[base + t] >= cut;
      if (a !== b) events.push(a ? t + 1 : -(t + 1));
    }
    return {
      index: i,
      events: Int32Array.from(events),
      trade: !!baseline && stats.hits > baseline.hits && stats.maximum < baseline.maximum,
    };
  });
}

type Bin = { added: number; removed: number };
const bins = (n: number) => Array.from({ length: n }, (): Bin => ({ added: 0, removed: 0 }));
export function explain(
  cases: ReturnType<typeof crossings>,
  layout: Source,
  grid: Source,
  starts: number,
  wind: Wind[],
  filter: Filter,
  selected: number | null,
) {
  const dir = bins(8),
    speed = bins(4),
    block = bins(8);
  const byStart = bins(starts);
  // Keep a contributing dwelling for each sign. A site-wide extreme may have
  // nothing to do with the chosen winds or the qualifying group.
  const example = { added: new Int32Array(starts).fill(-1), removed: new Int32Array(starts).fill(-1) };
  const spread = { added: new Float64Array(starts), removed: new Float64Array(starts) };
  const hours = new Set<number>();
  const points = cases.map(({ index, events }) => {
    let added = 0,
      removed = 0;
    const included = selected === null || index === selected;
    for (const event of events) {
      const gain = event > 0,
        t = Math.abs(event) - 1;
      const h = peakHour(gain ? layout : grid, index * starts, t);
      const w = wind[h];
      if (!w) throw new Error("No peak wind for complete threshold crossing");
      const d = sector(w[0]),
        s = speedBand(w[1]),
        b = Math.floor((t % 24) / 3);
      const D = filter.dir < 0 || filter.dir === d,
        S = filter.speed < 0 || filter.speed === s,
        B = filter.block < 0 || filter.block === b;
      const key = gain ? "added" : "removed";
      // Each chart leaves its own dimension unfiltered so alternatives remain comparable.
      if (included) {
        if (S && B) dir[d][key]++;
        if (D && B) speed[s][key]++;
        if (D && S) block[b][key]++;
      }
      if (!D || !S || !B) continue;
      if (gain) added++;
      else removed++;
      if (included) {
        byStart[t][key]++;
        const j = index * starts + t;
        const delta = Math.abs(layout.values[j] - grid.values[j]);
        if (delta > spread[key][t]) {
          spread[key][t] = delta;
          example[key][t] = index;
        }
        hours.add(h);
      }
    }
    return { index, added, removed, net: added - removed };
  });
  const events = byStart
    .map(({ added, removed }, start) => ({
      start,
      added,
      removed,
      net: added - removed,
      home: example[added >= removed ? "added" : "removed"][start],
    }))
    .filter((e) => e.added + e.removed > 0);
  const total = events.reduce(
    (sum, e) => ({ added: sum.added + e.added, removed: sum.removed + e.removed }),
    { added: 0, removed: 0 },
  );
  return { points, events, total, dir, speed, block, hours: hours.size };
}

// Keep the original cohort fixed while testing higher cutoffs.
export const levels = [1, 2, 5, 10];
export function thresholdCounts(
  indices: number[],
  layout: Source,
  grid: Source,
  starts: number,
  complete: number[],
  cut: number,
) {
  return levels.map((factor) => {
    let before = 0,
      after = 0;
    const level = cut * factor;
    for (const i of indices) {
      const base = i * starts;
      for (const t of complete) {
        if (grid.values[base + t] >= level) before++;
        if (layout.values[base + t] >= level) after++;
      }
    }
    return { factor, before, after };
  });
}
