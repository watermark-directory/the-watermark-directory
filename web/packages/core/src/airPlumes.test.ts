import { it, expect } from "vitest";
import { countRows, contributions, raster, overlapColors, type Frame } from "./airPlumes";
import { rowGaps, type Replay } from "./airPlumes";
import type { PeakEvent } from "./peakDrivers";
it("counts simultaneous main rows, excluding the hub even when dominant", () => {
  expect(countRows([30, 20, 19, 50], 20)).toBe(2);
  expect(contributions([30, 20, 19, 50])).toEqual({ total: 119, other: 39 });
});
it("decodes scaled planes, flips south to bottom and masks sub-threshold cells", () => {
  const f: Frame = {
    case: "ew",
    hour: 1,
    scale: 2,
    pixels: btoa(String.fromCharCode(1, 5, 0, 5, 0, 5, 9, 0)),
    homes: [],
  };
  expect([...raster(f, 1, 2, -1, 10)]).toEqual([...overlapColors[2], 240, 0, 0, 0, 0]);
  expect(raster(f, 1, 2, 3, 10)[7]).toBeGreaterThan(0);
  expect(() => raster(f, 2, 2, -1, 10)).toThrow();
});
it("interpolates individual contributions before counting coincident rows", () => {
  const f: Frame = {
    case: "ew",
    hour: 0,
    scale: 1,
    pixels: btoa(String.fromCharCode(10, 0, 0, 10, 0, 0, 0, 0)),
    homes: [],
  };
  const pix = raster(f, 2, 1, -1, 3, 4);
  expect([...pix.slice(12, 15)]).toEqual(overlapColors[1]);
  expect([...pix.slice(0, 3)]).toEqual(overlapColors[0]);
});
it("separates the coincident row changes from each layout's own peak and preserves tied weights", () => {
  const f = (k: Frame["case"], h: number, a: number, b: number): Frame => ({
    case: k,
    hour: h,
    scale: 1,
    pixels: "",
    homes: [[a, b, 0, 1]],
  });
  const data: Replay = {
    indices: [10],
    xy: [[-100, 0]],
    grid: [0, 0, 1, 1, 1],
    groups: [],
    hours: { ew: [[25]], ns: [[35]], "north-ew": [[35]], "north-ns": [[25]] },
    frames: [
      f("ew", 25, 10, 8),
      f("ns", 25, 1, 1),
      f("ns", 35, 3, 7),
      f("north-ew", 25, 1, 1),
      f("north-ns", 25, 10, 8),
      f("north-ew", 35, 3, 7),
    ],
  };
  const e: PeakEvent = {
    i: 10,
    start: 23,
    day: 0,
    block: 7,
    speed: 3,
    dir: 2,
    center: "original",
    hour: 25,
    ties: 2,
    amount: 2,
  };
  const both = rowGaps(data, [e, { ...e, start: 24, day: 1 }], 1);
  expect(both.peak).toEqual([3.5, 0.5, 0, 0]);
  expect(both.same).toEqual([4.5, 3.5, 0, 0]);
  expect(both.episodes[0].starts.size).toBe(2);
  expect(both.days).toEqual([
    [0, 2],
    [1, 2],
  ]);
  expect(rowGaps(data, [e], 2).peak).toEqual([0.875, 0.125, 0, 0]);
  expect(rowGaps(data, [{ ...e, center: "northern", amount: -2 }], 1).peak).toEqual([-1.75, -0.25, 0, 0]);
  expect(() => rowGaps(data, [{ ...e, hour: 26 }], 1)).toThrow();
});
