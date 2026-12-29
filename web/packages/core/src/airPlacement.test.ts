import { describe, expect, it } from "vitest";
import {
  separate,
  axisEffects,
  axisPairs,
  axisKeys,
  axisPaths,
  experimentIndices,
  rowCases,
  required,
  atStart,
  comparePlacement,
  templates,
  summarize,
  rowEffects,
  stepPair,
  paths,
  steps,
  type RunKey,
} from "./airPlacement";
import { readRuns } from "./airWindows";
import type { DispersionField, WindowIndex } from "./feeds";

describe("placement effects", () => {
  it("reconstructs the modeled change in either order and keeps east separate", () => {
    const d = separate({ grid: 10, north: 14, spread: 7, "north-spread": 13, final: 11 });
    expect(d).toEqual({
      north: 4,
      spread: -3,
      interaction: 2,
      northAfterSpread: 6,
      spreadAfterNorth: -1,
      northAverage: 5,
      spreadAverage: -2,
      combined: 3,
      east: -2,
      total: 1,
    });
    expect(d.north + d.spreadAfterNorth + d.east).toBe(d.total);
    expect(d.spread + d.northAfterSpread + d.east).toBe(d.total);
    expect(d.northAverage + d.spreadAverage + d.east).toBe(d.total);
  });
  const index = { starts: 4, width: 3, receptors: 2, encoding: "rle-peak-hour-v2" } as WindowIndex;
  const packed = new Uint8Array(30);
  packed.set([2, 1, 1, 2, 2, 1, 0, 0, 255, 2, 100, 30, 40, 0, 80]);
  const runs = readRuns(packed.buffer, index);
  it("weights by selected starts even inside runs and preserves the hour of a peak", () => {
    expect(summarize(runs, index, [1, 2, 3], 40, true)).toEqual([
      { hits: 2, maximum: 100, median: 40, p95: 100, firstMax: 1, peakHour: 1 },
      { hits: 2, maximum: 80, median: 80, p95: 80, firstMax: 2, peakHour: 4 },
    ]);
    expect(atStart(runs, 1, 1)).toEqual({ value: 0, peakHour: -1 });
    expect(atStart(runs, 1, 3)).toEqual({ value: 80, peakHour: 4 });
  });
  it("defines the tradeoff by the endpoints across metrics", () => {
    const profiles = new Map(templates.map((k) => [k, summarize(runs, index, [0, 1, 3], 40, false)]));
    const final = profiles.get("final")?.[0];
    if (final) Object.assign(final, { hits: 3, maximum: 90 });
    const grid = profiles.get("grid")?.[0];
    if (grid) grid.hits = 2;
    const compare = (metric: "start" | "frequency" | "maximum") =>
      comparePlacement(new Map(templates.map((k) => [k, runs])), profiles, metric, 2);
    expect(compare("frequency")[0].delta.total).toBe(1);
    expect(compare("maximum")[0].delta.total).toBe(-10);
    expect(compare("start").map((row) => [row.raw.grid, row.trade])).toEqual([
      [30, true],
      [80, false],
    ]);
  });
});

it("separates row formation, spacing, rotation and the hub at each center", () => {
  const v = {
    ew: 0,
    ns: 0,
    "north-ew": 0,
    "north-ns": 0,
    grid: 40,
    compact: 38,
    apart: 47,
    turned: 46,
    spread: 48,
    north: 22,
    "north-compact": 25,
    "north-apart": 37,
    "north-turned": 39,
    "north-spread": 38,
    final: 109,
  };
  const read = (k: RunKey) => v[k];
  const mean = rowEffects(read, "average");
  expect(mean).toEqual({ formation: 0.5, spacing: 10.5, orientation: 0.5, hub: 0.5, allRows: 12 });
  expect(mean.allRows).toBe(separate(v).spreadAverage);
  for (const c of ["original", "northern"] as const) {
    const result = rowEffects(read, c);
    const path = paths[c];
    expect(result.allRows).toBe(read(path[4]) - read(path[0]));
    expect(result.formation + result.spacing + result.orientation + result.hub).toBe(result.allRows);
    for (const step of steps) {
      const [a, b] = stepPair(step, c);
      expect(read(b) - read(a)).toBe(result[step]);
    }
  }
});

it("keeps the original study available but refuses mismatched or stale row controls", () => {
  const series = () => ({
    run: { state: "current" },
    index: {
      year: 2023,
      hours: 24,
      width: 18,
      starts: 7,
      complete: 7,
      receptors: 1,
      scale: 100000,
      calm: [],
      missing: [],
    },
  });
  const cases = ["north", "spread", "north-spread", ...rowCases].map((k) => ({ case: k, ...series() }));
  const field = {
    residential: { points: [[1, 0, 0]] },
    windows: [0, 3].map((halls) => ({ halls, ...series() })),
    placement: { halls: 3, row_geometry: {}, cases },
  } as unknown as DispersionField;
  expect(experimentIndices(field, "spacing")?.size).toBe(11);
  cases[4].index.year++;
  expect(experimentIndices(field, "spacing")).toBeNull();
  cases[4].index.year--;
  cases[4].run.state = "stale";
  expect(experimentIndices(field, "spacing")).toBeNull();
  expect(experimentIndices(field)?.size).toBe(5);
});

it("uses each run's statistic at matching starts and retains the original tradeoff subset", () => {
  const idx = { starts: 2, width: 2, receptors: 1, encoding: "rle-peak-hour-v2" } as WindowIndex;
  const encoded = (a: number, b: number) =>
    readRuns(Uint8Array.of(1, 1, 0, 0, a, b, 0, 0, 0, 0, 0, 0).buffer, idx);
  const data = new Map<RunKey, ReturnType<typeof readRuns>>();
  for (const k of [...rowCases, ...templates]) data.set(k, encoded(20, 90));
  data.set("final", encoded(60, 60));
  data.set("apart", encoded(80, 30));
  data.set("north-apart", encoded(100, 40));
  const profiles = new Map([...data].map(([k, r]) => [k, summarize(r, idx, [0, 1], 50, true)]));
  expect(required(profiles, "apart")[0].maximum).toBe(80);
  const row = (metric: "frequency" | "maximum" | "start" | "median", t = 0) =>
    comparePlacement(data, profiles, metric, t, "average")[0];
  expect(row("frequency").trade).toBe(true);
  expect(row("frequency").delta.spacing).toBe(0);
  expect(row("maximum").delta.spacing).toBe(0);
  expect(row("median").delta.spacing).toBe(15);
  expect(row("start").delta.spacing).toBe(70);
  expect(row("start", 1).delta.spacing).toBe(-55);
});

describe("directional hall spacing", () => {
  it("recovers spacing at either center and on average, including a negative interaction", () => {
    const vals: Record<string, number> = {
      compact: 100,
      ew: 110,
      ns: 106,
      apart: 108,
      "north-compact": 50,
      "north-ew": 48,
      "north-ns": 59,
      "north-apart": 60,
    };
    const read = (k: RunKey) => vals[k] ?? 0;
    expect(axisEffects(read, "original")).toEqual({
      ewOnly: 10,
      nsOnly: 6,
      ewLast: 2,
      nsLast: -2,
      axisInteraction: -8,
      dominance: 4,
      ewAverage: 6,
      nsAverage: 2,
      bothAxes: 8,
    });
    expect(axisEffects(read, "average").ewAverage).toBe(2.75);
    expect(axisEffects(read, "average").dominance).toBe(-3.5);
    for (const center of ["original", "northern", "average"] as const) {
      const d = axisEffects(read, center);
      expect(d.ewOnly + d.nsOnly + d.axisInteraction).toBe(d.bothAxes);
      expect(d.ewOnly + d.nsLast).toBe(d.bothAxes);
      expect(d.nsOnly + d.ewLast).toBe(d.bothAxes);
      expect(d.ewAverage + d.nsAverage).toBe(rowEffects(read, center).spacing);
      if (center !== "average") {
        for (const k of [
          "ewOnly",
          "nsOnly",
          "ewLast",
          "nsLast",
          "ewAverage",
          "nsAverage",
          "bothAxes",
        ] as const) {
          const pairs = axisPairs(k, center);
          expect(pairs.reduce((s, [a, b]) => s + read(b) - read(a), 0) / pairs.length).toBe(d[k]);
        }
      }
    }
  });
  it("loads only the matched corners and the two cohort endpoints", () => {
    const series = () => ({
      run: { state: "current" },
      index: {
        year: 2023,
        hours: 24,
        width: 18,
        starts: 7,
        complete: 7,
        receptors: 1,
        scale: 100000,
        calm: [],
        missing: [],
      },
    });
    const cases = axisKeys.map((k) => ({ case: k, ...series() }));
    const field = {
      residential: { points: [[1, 0, 0]] },
      windows: [0, 3].map((halls) => ({ halls, ...series() })),
      placement: { halls: 3, row_geometry: {}, cases },
    } as unknown as DispersionField;
    expect(experimentIndices(field, "axes")?.size).toBe(10);
    cases[1].index.year++;
    expect(experimentIndices(field, "axes")).toBeNull();
    cases.pop();
    cases[1].index.year--;
    expect(experimentIndices(field, "axes")).toBeNull();
  });
  it("uses per-run peaks and the same grid-to-final cohort", () => {
    const idx = { starts: 2, width: 2, receptors: 1, encoding: "rle-peak-hour-v2" } as WindowIndex;
    const encoded = (a: number, b: number) =>
      readRuns(Uint8Array.of(1, 1, 0, 0, a, b, 0, 0, 0, 0, 0, 0).buffer, idx);
    const runs = new Map<RunKey, ReturnType<typeof readRuns>>([
      ["grid", encoded(90, 10)],
      ["final", encoded(60, 60)],
    ]);
    for (const path of Object.values(axisPaths)) {
      [encoded(20, 90), encoded(80, 40), encoded(60, 40), encoded(70, 30)].forEach((r, i) => {
        runs.set(path[i], r);
      });
    }
    const profiles = new Map([...runs].map(([k, r]) => [k, summarize(r, idx, [0, 1], 50, true)]));
    const check = (metric: "maximum" | "start" | "frequency") =>
      comparePlacement(runs, profiles, metric, 0, "average", true)[0];
    expect(check("maximum").trade).toBe(true);
    expect(check("maximum").delta.bothAxes).toBe(-20);
    expect(check("start").delta.bothAxes).toBe(50);
    expect(check("frequency").delta.bothAxes).toBe(0);
  });
});
