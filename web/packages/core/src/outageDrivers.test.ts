import { expect, it } from "vitest";
import { allWinds, sector, speedBand, crossings, explain, thresholdCounts, type Wind } from "./outageDrivers";
import { homeStats } from "./airWindows";
const layout = { values: Uint32Array.of(6, 6, 1, 30), delays: Uint8Array.of(1, 0, 1, 0) };
const grid = { values: Uint32Array.of(1, 1, 10, 1), delays: Uint8Array.of(0, 1, 0, 1) };
const groups = { full: [0, 1, 2], partial: [3], total: 4 };
const pairs = [{ stats: homeStats(layout.values, groups, 5), baseline: homeStats(grid.values, groups, 5) }];
const wind: Wind[] = [
  [90, 1],
  [350, 2],
  [180, 6],
  [270, 4],
];
const records = crossings(layout, grid, 4, groups.full, 5, pairs);

it("wraps north and uses half-open wind bins", () => {
  expect([337.5, 360, 0, 22.5, 90].map(sector)).toEqual([0, 0, 0, 1, 2]);
  expect([1.9, 2, 4, 6].map(speedBand)).toEqual([0, 1, 2, 3]);
});
it("attributes gains to layout peaks and losses to grid peaks, deduplicating the shared hour", () => {
  expect(records[0].trade).toBe(true);
  const result = explain(records, layout, grid, 4, wind, allWinds, null);
  expect(result.total).toEqual({ added: 2, removed: 1 });
  expect(result.hours).toBe(2);
  expect(result.dir[0].added).toBe(2);
  expect(result.dir[4].removed).toBe(1);
  expect(result.points[0].net).toBe(pairs[0].stats.hits - pairs[0].baseline.hits);
  expect(result.events.map((e) => e.start)).toEqual([0, 1, 2]);
});
it("cross-filters without changing the underlying cohort or counting incomplete starts", () => {
  const result = explain(records, layout, grid, 4, wind, { dir: 0, speed: 1, block: 0 }, 0);
  expect(result.total).toEqual({ added: 2, removed: 0 });
  expect(result.hours).toBe(1);
  expect(thresholdCounts([0], layout, grid, 4, groups.full, 5).map((t) => t.after - t.before)).toEqual([
    1, -1, 0, 0,
  ]);
});

it("picks a contributing home, excluding a larger change in another wind sector", () => {
  const a = { values: Uint32Array.of(7, 99, 1), delays: Uint8Array.of(1, 2, 0) };
  const b = { values: Uint32Array.of(1, 1, 9), delays: Uint8Array.of(0, 0, 1) };
  const cases = crossings(a, b, 1, [0], 5, [...pairs, ...pairs, ...pairs]);
  expect(explain(cases, a, b, 1, wind, { ...allWinds, dir: 0 }, null).events[0].home).toBe(0);
  expect(explain(cases, a, b, 1, wind, allWinds, null).events[0].home).toBe(1);
  expect(explain(cases, a, b, 1, wind, allWinds, 2).events[0].home).toBe(2);
});
