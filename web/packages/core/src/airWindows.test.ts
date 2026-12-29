import { expect, it } from "vitest";
import {
  alignedWindows,
  windowChange,
  coverage,
  expandSeries,
  homeStats,
  hourInput,
  metricValue,
  startGroups,
} from "./airWindows";
import type { WindowIndex } from "./feeds";

const idx: WindowIndex = {
  encoding: "rle-peak-hour-v2",
  year: 2023,
  hours: 8760,
  width: 18,
  starts: 8743,
  complete: 8724,
  receptors: 1,
  scale: 1,
  calm: [0],
  missing: [745],
  series_sha256: "",
  post_sha256: "",
  deck_sha256: "",
  output_sha256: "",
  quality_sha256: "",
};

it("assigns starts across month boundaries and retains the last possible start", () => {
  const observed = coverage(idx);
  expect(observed[0]).toBe(17);
  expect(observed[1]).toBe(18);
  expect(startGroups(idx, observed, 1).total).toBe(744);
  expect(startGroups(idx, observed, 2).partial).toEqual([744, 745]);
  expect(hourInput(idx.year, idx.starts - 1)).toBe("2023-12-31T06:00");
  expect(() => coverage({ ...idx, missing: [0] })).toThrow();
  expect(() => coverage({ ...idx, complete: 0 })).toThrow();
});

it("includes equality, bounds partial windows, and ranks complete peaks only", () => {
  const stats = homeStats(
    Uint32Array.of(6, 3, 2, 6, 30, 0),
    { full: [0, 1, 2, 3], partial: [4, 5], total: 6 },
    6,
  );
  expect(stats).toEqual({ hits: 2, confirmed: 3, possible: 4, median: 3, p95: 6, maximum: 6, firstMax: 0 });
  expect(metricValue("frequency", stats, 4, 1, null)).toBe(50);
  expect(metricValue("start", stats, 4, 1, null)).toBeNaN();
  expect(metricValue("start", stats, 4, 1, 0)).toBe(0);
  expect(homeStats(Uint32Array.of(0), { full: [], partial: [0], total: 1 }, 1).maximum).toBeNaN();
});

it("expands unaligned runs and rejects truncated or cross-building data", () => {
  const data = Uint8Array.of(1, 2, 3, 0, 1, 17, 1, 5, 9, 0, 0, 0, 0, 0, 0, 0, 0, 0);
  const meta = { ...idx, starts: 3, receptors: 2 };
  expect([...expandSeries(data.buffer, meta).delays]).toEqual([0, 1, 0, 17, 16, 15]);
  expect([...expandSeries(data.buffer, meta).values]).toEqual([1, 5, 5, 9, 9, 9]);
  expect(() => expandSeries(data.slice(1).buffer, meta)).toThrow();
  data[0] = 2;
  expect(() => expandSeries(data.buffer, meta)).toThrow();
});

it("compares identical sets of starts and rejects a shifted missing hour", () => {
  expect(alignedWindows(idx, { ...idx })).toBe(true);
  expect(alignedWindows(idx, { ...idx, missing: [746] })).toBe(false);
  expect(alignedWindows(idx, { ...idx, year: 2024 })).toBe(false);
});
it("subtracts matched frequencies in points and independent peak statistics in concentration units", () => {
  const groups = { full: [0, 1, 2, 3], partial: [4], total: 5 };
  const grid = homeStats(Uint32Array.of(0, 30, 100, 20, 500), groups, 30);
  const layout = homeStats(Uint32Array.of(80, 30, 0, 40, 5), groups, 30);
  expect(windowChange("frequency", layout, grid, 4, 10, 0, 0, true)).toBe(25);
  expect(windowChange("maximum", layout, grid, 4, 10, 0, 0, true)).toBe(-2);
  expect(windowChange("median", layout, grid, 4, 10, 0, 0, true)).toBe(1);
  expect(windowChange("p95", layout, grid, 4, 10, 0, 0, true)).toBe(-2);
  expect(windowChange("start", layout, grid, 4, 10, 40, 20, true)).toBe(2);
  expect(windowChange("start", layout, grid, 4, 10, 5, 500, false)).toBeNaN();
});
