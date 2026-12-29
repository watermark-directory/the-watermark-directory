import { describe, expect, it } from "vitest";
import {
  displayPeriod,
  differenceGrid,
  dwellingChanges,
  compareLayouts,
  scheduleField,
  highestByHome,
  weatherCases,
  fromDirection,
  geographic,
  gridChanges,
  nearestNode,
  nodeOffset,
} from "./airLayouts";
import type { DispersionField, DispersionRun, HallField } from "./feeds";

const periods = [
  {
    averaging_period: "1",
    values: [1, 2, 3, 4, null, 6, 7, 8, 9],
    max_conc_ug_m3: 9,
    naaqs_ug_m3: 188,
    exceeds_naaqs: false,
  },
];
const layout = (state: DispersionRun["state"]): HallField => ({
  halls: ["First"],
  sources_m: [
    [1, 1],
    [2, 2],
  ],
  hub_id: "hub",
  source_ids: ["main", "hub"],
  assumptions: [],
  fleet_emission_g_s: 4,
  provenance: "assumption",
  periods,
  screens: [],
  run: { state } as DispersionRun,
});
const field: DispersionField = {
  site: "example",
  pollutant: "NOx",
  unit: "ug/m3",
  provenance: "assumption",
  available: true,
  stack_is_assumption: true,
  engine_version: "",
  caveats: [],
  note: "",
  grid: { nx: 3, ny: 3, x0_m: -100, y0_m: -100, dx_m: 100, dy_m: 100 },
  geo_ref: {
    crs: "WGS84",
    source_lat: 0,
    source_lon: 0,
    sw_lat: -0.001,
    sw_lon: -0.001,
    ne_lat: 0.001,
    ne_lon: 0.001,
  },
  periods,
  layouts: [layout("current"), layout("stale")],
};

describe("AERMOD layout comparison", () => {
  it("keeps a shared receptor south-first, including the parcel mask", () => {
    expect(nodeOffset(field, 0)).toEqual([-100, -100]);
    expect(nodeOffset(field, 8)).toEqual([100, 100]);
    for (let i = 0; i < 9; i++) expect(nearestNode(field, geographic(field, nodeOffset(field, i)))).toBe(i);
    expect(nearestNode(field, [0.01, 0])).toBeNull();
    expect(compareLayouts(field, "1")[1].period?.values[4]).toBeNull();
  });
  it("withholds stale, incomplete and missing results independently", () => {
    const cases = compareLayouts({ ...field, available: false }, "1");
    expect(cases.map((c) => c.period)).toEqual([undefined, periods[0], undefined]);
    expect(cases[1].hub).toBe("hub");
    expect(compareLayouts(field, "8").every((c) => !c.period)).toBe(true);
    expect(compareLayouts({ ...field, grid: { ...field.grid, nx: 4 } }, "1").every((c) => !c.period)).toBe(
      true,
    );
  });
});

it("compares only shared receptor values and identifies the largest absolute rise", () => {
  const reference = { ...periods[0], values: [null, 3, 2, 100, 0, 1] };
  const candidate = { ...reference, values: [200, 2, 5, 105, 1, null] };
  expect(gridChanges(reference, candidate)).toEqual({ count: 4, higher: 3, index: 3 });
  expect(gridChanges(reference, reference)).toEqual({ count: 5, higher: 0, index: null });
  expect(gridChanges(reference, { ...candidate, averaging_period: "8" })).toBeNull();
});

it("subtracts at coincident points, leaving unavailable grid and boundary values blank", () => {
  const base = { ...periods[0], boundary_values: [2, null, 4] };
  const next = { ...base, values: [0, 5, 3, null, 9, 6, 7, 8, 9], boundary_values: [3, 1, null] };
  expect(differenceGrid(base, next)).toEqual({
    values: [-1, 3, 0, null, null, 0, 0, 0, 0],
    boundary_values: [1, null, null],
  });
  expect(differenceGrid(base, { ...next, averaging_period: "8" })).toBeNull();
  expect(differenceGrid(undefined, next)).toBeNull();
});
it("compares discrete building values even on a masked cell and never substitutes grid data", () => {
  const layer: DispersionField = {
    ...field,
    residential: {
      site: field.site,
      source: "",
      query: "",
      credit: "",
      retrieved: "",
      extent: [-1, -1, 1, 1],
      points: [
        [10, 0, 0, "Masked", 2020],
        [11, -0.001, -0.001, "SW", 2020],
        [12, 0.001, 0.001, "NE", 2020],
        [13, 0.00001, 0, "Neighbor", 2020],
      ],
    },
  };
  const base = { ...periods[0], residential_values: [300, 90, 200, 320] };
  const next = { ...periods[0], residential_values: [310, 89, 202, 300] };
  expect(dwellingChanges(layer, base, next).map((r) => [r.id, r.index, r.delta])).toEqual([
    [10, 0, 10],
    [12, 2, 2],
    [11, 1, -1],
    [13, 3, -20],
  ]);
  expect(dwellingChanges(layer, periods[0], next)).toEqual([]);
  expect(dwellingChanges(layer, base, { ...next, residential_values: [1] })).toEqual([]);
  expect(dwellingChanges(layer, base, { ...next, averaging_period: "8" })).toEqual([]);
  expect(dwellingChanges({ ...layer, site: "other" }, base, next)).toEqual([]);
  const current = { state: "current" } as DispersionRun;
  const testField = {
    ...layer,
    residential_run: current,
    periods: [base],
    layouts: [
      { ...layout("current"), periods: [next], residential_run: { state: "stale" } as DispersionRun },
    ],
  };
  const cases = compareLayouts(testField, "1");
  expect(cases[0].period?.residential_values).toEqual(base.residential_values);
  expect(cases[1].period?.residential_values).toBeUndefined();
  expect(cases[1].period?.values).toEqual(next.values);
});

it("pairs hourly layouts only with their own schedule and suppresses stale baselines", () => {
  const scheduled: DispersionField = {
    ...field,
    schedules: [
      {
        schedule: "testing",
        year: 2023,
        basis: "example",
        run: { state: "current", engine: { version: "test" } } as DispersionRun,
        screens: [],
        residential_run: null,
        layouts: [layout("current")],
        periods: [{ ...periods[0], values: periods[0].values.map((x) => (x === null ? null : x / 2)) }],
      },
    ],
  };
  expect(scheduleField(scheduled, "continuous")).toBe(scheduled);
  expect(scheduleField(scheduled, "outage")).toBeUndefined();
  const tests = scheduleField(scheduled, "testing");
  if (!tests) throw new Error("Expected hourly field");
  const [grid, hall] = compareLayouts(tests, "1");
  expect(differenceGrid(grid.period, hall.period)?.values[0]).toBe(0.5);
  const item = scheduled.schedules?.[0];
  if (!item?.run) throw new Error("Expected hourly baseline");
  item.run.state = "stale";
  const stale = scheduleField(scheduled, "testing");
  if (!stale) throw new Error("Expected hourly field");
  expect(compareLayouts(stale, "1")[0].period).toBeUndefined();
});

it("ranks each home by its own highest outage window, skips stale results and breaks ties by date", () => {
  const run = { state: "current", engine: { version: "test" } } as DispersionRun;
  const row = (day: string, values: number[], state: DispersionRun["state"] = "current") => ({
    schedule: `event-${day}`,
    year: 2023,
    basis: "example",
    run,
    residential_run: { ...run, state },
    weather: {
      day,
      season: "Winter",
      mean_speed_ms: 4,
      mean_from_deg: 355,
      direction_consistency: 0.96,
      hourly: [],
    },
    periods: [{ ...periods[0], averaging_period: "EVENT", residential_values: values }],
    screens: [],
    layouts: [],
  });
  const layer: DispersionField = {
    ...field,
    residential: {
      site: field.site,
      source: "",
      query: "",
      credit: "",
      retrieved: "",
      extent: [-1, -1, 1, 1],
      points: [
        [101, 0, 0, "House", 2020],
        [102, 0, 0.001, "House", 2020],
        [103, 0, 0.002, "House", 2020],
      ],
    },
    schedules: [
      row("2023-02-04", [1, 6, 4]),
      row("2023-01-07", [5, 2, 4]),
      row("2023-01-14", [9, 9, 9], "stale"),
    ],
  };
  const windows = weatherCases(layer, "event", "EVENT");
  expect(highestByHome(layer, windows, 0).map((h) => [h.id, h.after, h.day])).toEqual([
    [102, 6, "2023-02-04"],
    [101, 5, "2023-01-07"],
    [103, 4, "2023-01-07"],
  ]);
  expect(highestByHome(layer, windows, 1)).toEqual([]);
  expect(fromDirection(355)).toBe("N");
});

it("shows exact on-site grid results without changing ambient counts or filling unknown cells", () => {
  const grid = { ...periods[0], onsite: [[4, 12] as [number, number]] };
  const layout = { ...periods[0], onsite: [[4, 15] as [number, number]] };
  expect(differenceGrid(displayPeriod(grid), displayPeriod(layout))?.values[4]).toBe(3);
  expect(gridChanges(grid, layout)?.count).toBe(8);
  expect(grid.values[4]).toBeNull();
  expect(displayPeriod(periods[0])?.values[4]).toBeNull();
});
