import type { WindowIndex } from "./feeds";

/** The map and static study downloads must use the same Pages Function. */
export function simulationPath(hash: string) {
  if (!/^[a-f0-9]{64}$/.test(hash)) throw new Error("Invalid simulation hash");
  return `/api/simulations/${hash}`;
}

export type WindowMetric = "frequency" | "p95" | "median" | "maximum" | "start";
export const metricLabels: Record<WindowMetric, string> = {
  frequency: "Frequency",
  p95: "95th percentile",
  median: "Median",
  maximum: "Maximum",
  start: "Specific start",
};

// Standard time has exactly 24 hours every day. UTC is used strictly for
// calendar arithmetic, never to reinterpret the model clock in the viewer's zone.
export const hourDate = (year: number, offset: number) => new Date(Date.UTC(year, 0, 1, offset));
export const hourInput = (year: number, offset: number) => hourDate(year, offset).toISOString().slice(0, 16);
export const hourLabel = (year: number, offset: number) =>
  hourDate(year, offset).toLocaleString("en-US", {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
    timeZone: "UTC",
  });

export function coverage(index: WindowIndex) {
  const { hours, starts, width, complete, calm, missing } = index;
  if (starts !== hours - width + 1 || width <= 0 || starts < 1) throw new Error("Invalid rolling period");
  const valid = new Uint8Array(hours).fill(1);
  for (const h of [...calm, ...missing]) {
    if (!Number.isInteger(h) || !valid[h]) throw new Error("Invalid hour flag");
    valid[h] = 0;
  }
  const observed = new Uint8Array(starts);
  let count = 0;
  for (let i = 0; i < starts; i++) {
    for (let j = i; j < i + width; j++) observed[i] += valid[j];
    if (observed[i] === width) count++;
  }
  if (count !== complete) throw new Error("Inconsistent weather coverage");
  return observed;
}

// Six byte planes: length, first peak delay, and four little-endian value bytes.
export function readRuns(bytes: ArrayBuffer, idx: WindowIndex) {
  if (idx.encoding !== "rle-peak-hour-v2" || bytes.byteLength % 6) throw new Error("Unknown window format");
  const data = new Uint8Array(bytes),
    n = data.length / 6;
  const values = new Uint32Array(n);
  const first = new Uint32Array(idx.receptors + 1);
  const starts = new Uint16Array(n);
  const size = idx.starts * idx.receptors;
  let offset = 0;
  for (let k = 0; k < n; k++) {
    const count = data[k],
      delay = data[n + k];
    const value =
      (data[2 * n + k] | (data[3 * n + k] << 8) | (data[4 * n + k] << 16) | (data[5 * n + k] << 24)) >>> 0;
    if (
      !count ||
      (offset % idx.starts) + count > idx.starts ||
      offset + count > size ||
      (value === 0 ? delay !== 255 : delay >= idx.width || count > delay + 1)
    )
      throw new Error("Mismatched dwelling series");
    starts[k] = offset % idx.starts;
    if (!starts[k]) first[offset / idx.starts] = k;
    values[k] = value;
    offset += count;
  }
  if (offset !== size) throw new Error("Incomplete dwelling series");
  first[idx.receptors] = n;
  return { values, first, starts, counts: data.slice(0, n), delays: data.slice(n, 2 * n) };
}

export type WindowRuns = ReturnType<typeof readRuns>;

export function expandSeries(bytes: ArrayBuffer, idx: WindowIndex) {
  const runs = readRuns(bytes, idx);
  const values = new Uint32Array(idx.starts * idx.receptors);
  const delays = new Uint8Array(values.length);
  let offset = 0;
  for (let k = 0; k < runs.values.length; k++) {
    const count = runs.counts[k],
      value = runs.values[k],
      delay = runs.delays[k];
    values.fill(value, offset, offset + count);
    for (let j = 0; j < count; j++) delays[offset + j] = value ? delay - j : 255;
    offset += count;
  }
  return { values, delays };
}

export function startGroups(idx: WindowIndex, observed: Uint8Array, month: number) {
  const full: number[] = [],
    partial: number[] = [];
  for (let i = 0; i < idx.starts; i++) {
    if (month && hourDate(idx.year, i).getUTCMonth() + 1 !== month) continue;
    (observed[i] === idx.width ? full : partial).push(i);
  }
  return { full, partial, total: full.length + partial.length };
}

export interface HomeStats {
  hits: number;
  confirmed: number;
  possible: number;
  median: number;
  p95: number;
  maximum: number;
  firstMax: number;
}

// Inclusive cut at the chosen concentration. Missing hours can add hits
// but cannot cancel an already observed peak. Quantiles use complete windows.
export function homeStats(
  series: Uint32Array,
  groups: ReturnType<typeof startGroups>,
  cut: number,
  sorted = new Uint32Array(groups.full.length),
): HomeStats {
  const { full, partial } = groups;
  let hits = 0,
    firstMax = -1,
    max = -1;
  for (let i = 0; i < full.length; i++) {
    const v = series[full[i]];
    sorted[i] = v;
    if (v >= cut) hits++;
    if (v > max) {
      max = v;
      firstMax = full[i];
    }
  }
  sorted.sort();
  const quantile = (p: number) => sorted[Math.ceil(full.length * p) - 1] ?? Number.NaN;
  let confirmed = hits;
  for (const i of partial) if (series[i] >= cut) confirmed++;
  return {
    hits,
    confirmed,
    possible: hits + partial.length,
    median: quantile(0.5),
    p95: quantile(0.95),
    maximum: quantile(1),
    firstMax,
  };
}

export function metricValue(
  metric: WindowMetric,
  row: HomeStats,
  full: number,
  scale: number,
  selected: number | null,
) {
  if (metric === "start") return selected == null ? Number.NaN : selected / scale;
  if (metric === "frequency") return full ? (row.hits / full) * 100 : Number.NaN;
  return row[metric] / scale;
}

// Both series share the feed's single dwelling inventory. Require the same
// model clock, encoded units and hourly mask before reusing start groups.
export function alignedWindows(a: WindowIndex, b: WindowIndex) {
  return (
    a.year === b.year &&
    a.hours === b.hours &&
    a.width === b.width &&
    a.starts === b.starts &&
    a.receptors === b.receptors &&
    a.scale === b.scale &&
    a.complete === b.complete &&
    a.calm.join() === b.calm.join() &&
    a.missing.join() === b.missing.join()
  );
}

export function windowChange(
  metric: WindowMetric,
  layout: HomeStats,
  grid: HomeStats,
  full: number,
  scale: number,
  layoutPeak: number,
  gridPeak: number,
  complete: boolean,
) {
  if (metric === "start") return complete ? (layoutPeak - gridPeak) / scale : Number.NaN;
  if (metric === "frequency") return full ? (100 * (layout.hits - grid.hits)) / full : Number.NaN;
  return (layout[metric] - grid[metric]) / scale;
}
