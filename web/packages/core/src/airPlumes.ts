import type { AxisCase } from "./feeds";
import type { Point } from "./airLayouts";
import type { PeakEvent } from "./peakDrivers";
import { axisPaths } from "./airPlacement";

export type Parts = [number, number, number, number];
export type Frame = { case: AxisCase; hour: number; scale: number; pixels: string; homes: Parts[] };
export type Replay = {
  indices: number[];
  xy: Point[];
  groups: string[];
  grid: [number, number, number, number, number];
  frames: Frame[];
  hours: Record<AxisCase, number[][]>;
};
export function contributions([a, b, c, hub]: Parts) {
  const main = a + b + c;
  return { total: main + hub, other: main - Math.max(a, b, c) };
}
export function countRows([a, b, c]: Parts, cut: number) {
  return Number(a >= cut) + Number(b >= cut) + Number(c >= cut);
}
// POSTFILE starts at the southwest corner, canvas starts at the northwest.
export function raster(frame: Frame, nx: number, ny: number, solo: number, cut: number, zoom = 1) {
  const raw = atob(frame.pixels);
  const size = nx * ny;
  if (raw.length !== size * 4) throw new Error("Invalid plume grid");
  // Interpolate concentrations before counting rows so colors stay categorical.
  const width = nx * zoom,
    height = ny * zoom;
  const pixels = new Uint8ClampedArray(width * height * 4);
  for (let i = 0; i < width * height; i++) {
    const x = Math.max(0, Math.min(nx - 1, ((i % width) + 0.5) / zoom - 0.5));
    const y = Math.max(0, Math.min(ny - 1, (Math.floor(i / width) + 0.5) / zoom - 0.5));
    const left = Math.floor(x),
      low = Math.floor(y);
    const right = Math.min(left + 1, nx - 1),
      high = Math.min(low + 1, ny - 1);
    const dx = x - left,
      dy = y - low;
    const at = (j: number) => {
      const a = j * size + low * nx,
        b = j * size + high * nx;
      return (
        ((raw.charCodeAt(a + left) * (1 - dx) + raw.charCodeAt(a + right) * dx) * (1 - dy) +
          (raw.charCodeAt(b + left) * (1 - dx) + raw.charCodeAt(b + right) * dx) * dy) *
        frame.scale
      );
    };
    const group: Parts = [at(0), at(1), at(2), at(3)];
    const count = countRows(group, cut);
    const v = solo < 0 ? count : group[solo] / cut;
    if (!v) continue;
    const offset = ((height - 1 - Math.floor(i / width)) * width + (i % width)) * 4;
    pixels.set(
      solo < 0
        ? [...overlapColors[count - 1], 180 + 20 * count]
        : [...colors[solo], Math.min(225, 110 * Math.sqrt(v))],
      offset,
    );
  }
  return pixels;
}
export const overlapColors = [
  [57, 155, 182],
  [244, 168, 46],
  [164, 34, 81],
];
export const colors = [
  [29, 112, 157],
  [174, 80, 14],
  [115, 66, 172],
  [60, 73, 71],
];

// Each complete start already identifies a winning hour. Keep the annual
// denominator and tie weights when a wind or timing filter hides other starts.
export function rowGaps(data: Replay, events: PeakEvent[], homes: number) {
  const peak = [0, 0, 0, 0],
    same = [0, 0, 0, 0];
  const frames = new Map(data.frames.map((f) => [`${f.case}/${f.hour}`, f]));
  const parts = (k: AxisCase, h: number, j: number) => {
    const values = frames.get(`${k}/${h}`)?.homes[j];
    if (!values) throw new Error("Missing paired plume replay");
    return values;
  };
  const episodes = new Map<
    string,
    { event: PeakEvent; starts: Set<number>; homes: Set<number>; net: number }
  >();
  const days = new Map<number, number>();
  const starts = new Map<number, number>();
  for (const e of events) {
    const j = data.indices.indexOf(e.i);
    const [, x, y] = axisPaths[e.center];
    const higher = e.amount > 0 ? x : y;
    if (!data.hours[higher][j]?.includes(e.hour)) throw new Error("Peak outside replay sample");
    const a = parts(x, e.hour, j),
      b = parts(y, e.hour, j);
    const ax = e.amount > 0 ? a : parts(x, data.hours[x][j][0], j);
    const by = e.amount < 0 ? b : parts(y, data.hours[y][j][0], j);
    const weight = 1 / (2 * homes * e.ties);
    let net = 0;
    for (let k = 0; k < 4; k++) {
      same[k] += (a[k] - b[k]) * weight;
      const delta = (ax[k] - by[k]) * weight;
      peak[k] += delta;
      net += delta;
    }
    const key = `${e.center}/${e.hour}`;
    const ep = episodes.get(key) ?? { event: e, starts: new Set<number>(), homes: new Set<number>(), net: 0 };
    ep.starts.add(e.start);
    ep.homes.add(e.i);
    ep.net += net;
    episodes.set(key, ep);
    days.set(e.day, (days.get(e.day) ?? 0) + net);
    starts.set(e.start, (starts.get(e.start) ?? 0) + net);
  }
  const sorted = (bins: Map<number, number>) =>
    [...bins].sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]) || a[0] - b[0]);
  return {
    peak,
    same,
    days: sorted(days),
    starts: sorted(starts),
    episodes: [...episodes.values()].sort((a, b) => Math.abs(b.net) - Math.abs(a.net)),
  };
}
