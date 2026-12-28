import { describe, expect, it } from "vitest";
import { VERDICT_LABEL, airScreenRows, publishedRun, runLine, screenVerdict } from "./airScreen";
import type { ConcentrationScreen, DispersionField, DispersionResult, DispersionRun } from "./feeds";

const screen = (over: Partial<ConcentrationScreen>): ConcentrationScreen => ({
  pollutant: "NOx",
  averaging_period: "1",
  max_conc_ug_m3: 120,
  statistic: "8th-highest daily maximum 1-hour",
  rank: 8,
  naaqs_ug_m3: 188,
  naaqs_species: "NO2",
  pct_of_naaqs: 63.8,
  exceeds_naaqs: false,
  peak_at_domain_edge: false,
  in_property_max_ug_m3: 400,
  ...over,
});

const run: DispersionRun = {
  state: "current",
  reasons: [],
  artifact: "scenarios/air-dispersion/lima/nox",
  run_date: "2026-12-23",
  engine: { version: "*** AERMOD - VERSION 26135 ***", binary_sha256: "ab" },
  deck: { name: "aermod.inp", sha256: "cd" },
  met: {
    year: 2023,
    surface_wban: "04850",
    upperair_wmo: "72426",
    aermet_version: "26135",
    surface_characteristics: {
      method: "a stated method",
      standing: "[inference]",
      citation: "c",
      detail: "",
    },
  },
  terrain: "FLAT",
  model_options: ["NonDFAULT", "CONC", "FLAT", "RURAL"],
  warnings: 2,
  warning_tally: [],
  parts: [],
  synthetic: false,
};

const result = (over: Partial<DispersionResult>): DispersionResult => ({
  site: "lima",
  pollutant: "NOx",
  available: true,
  engine_version: run.engine.version,
  run,
  stack_is_assumption: true,
  modeled_sources: 115,
  averaging_periods: ["1", "ANNUAL"],
  standards: [],
  screens: [screen({})],
  any_naaqs_exceeded: false,
  caveats: [],
  note: "",
  ...over,
});

const field = (pollutant: string, peak: number | null): DispersionField =>
  ({
    pollutant,
    periods: [
      { averaging_period: "1", values: [], max_conc_ug_m3: peak, naaqs_ug_m3: 40000, exceeds_naaqs: null },
    ],
  }) as unknown as DispersionField;

describe("screenVerdict", () => {
  it("is tri-state: no peak and no standard are not verdicts", () => {
    expect(screenVerdict(null, null)).toBe("not-modeled");
    expect(screenVerdict(null, false)).toBe("not-modeled");
    expect(screenVerdict(50, null)).toBe("not-compared");
    expect(screenVerdict(250, true)).toBe("over");
    expect(screenVerdict(50, false)).toBe("below-before-background");
  });

  it("never labels a below-standard peak as a pass", () => {
    const below = VERDICT_LABEL["below-before-background"];
    expect(below).toContain("before background");
    for (const clearance of ["pass", "complies", "meets", "under NAAQS"])
      expect(below).not.toContain(clearance);
  });
});

describe("airScreenRows", () => {
  it("reports the screen's ambient peak, not the field's grid peak", () => {
    const rows = airScreenRows([result({})], [field("NOx", 90)]);
    expect(rows).toHaveLength(1);
    expect(rows[0]).toMatchObject({
      pollutant: "NOx",
      period: "1-hour",
      peak: 120,
      naaqs: 188,
      verdict: "below-before-background",
      statistic: "8th-highest daily maximum 1-hour",
      inPropertyPeak: 400,
    });
  });

  it("keeps an unscreened pollutant's standards with blank peaks, even beside a field peak", () => {
    const rows = airScreenRows([result({})], [field("NOx", 90), field("CO", 12)]);
    const co = rows.filter((r) => r.pollutant === "CO");
    expect(co).toEqual([
      {
        pollutant: "CO",
        period: "1-hour",
        statistic: null,
        peak: null,
        naaqs: 40000,
        verdict: "not-modeled",
        inPropertyPeak: null,
        atDomainEdge: false,
      },
    ]);
  });

  it("publishes nothing from a row that is not a run (no committed run, or a stale one)", () => {
    const stale = result({
      available: false,
      screens: [],
      run: { ...run, state: "stale", reasons: ["deck moved"] },
    });
    expect(airScreenRows([stale], [])).toEqual([]);
    expect(publishedRun([stale])).toBeNull();
  });

  // One pollutant's deck changes (a corrected NOx rate) and the other's does not. The stale
  // pollutant must stay on the table: dropped, the table would show only "CO below the standard
  // before background" for a site whose NOx run was the one over its standard.
  it("keeps a stale pollutant's rows, marked stale with the peak withheld, on a site with no field", () => {
    const standards = [
      {
        averaging_period: "1",
        statistic: "8th-highest daily maximum 1-hr",
        naaqs_ug_m3: 188,
        naaqs_species: "NO2",
      },
      { averaging_period: "ANNUAL", statistic: "annual mean", naaqs_ug_m3: 100, naaqs_species: "NO2" },
    ];
    const nox = result({
      available: false,
      screens: [],
      standards,
      run: { ...run, state: "stale", reasons: ["deck moved"] },
    });
    const co = result({ pollutant: "CO" });
    const rows = airScreenRows([nox, co], []);
    expect(rows.filter((r) => r.pollutant === "NOx")).toEqual([
      {
        pollutant: "NOx",
        period: "1-hour",
        statistic: standards[0].statistic,
        peak: null,
        naaqs: 188,
        verdict: "stale",
        inPropertyPeak: null,
        atDomainEdge: false,
      },
      {
        pollutant: "NOx",
        period: "Annual",
        statistic: "annual mean",
        peak: null,
        naaqs: 100,
        verdict: "stale",
        inPropertyPeak: null,
        atDomainEdge: false,
      },
    ]);
    expect(rows.some((r) => r.pollutant === "CO" && r.peak != null)).toBe(true);
    expect(VERDICT_LABEL.stale).toContain("withheld");
    // A row with no run at all reads "not modeled" from the same standards, never "stale".
    const never = airScreenRows([result({ available: false, screens: [], standards, run: null })], []);
    expect(never.map((r) => r.verdict)).toEqual(["not-modeled", "not-modeled"]);
    expect(
      airScreenRows([result({ available: false, screens: [], run: null })], [field("NOx", null)])[0],
    ).toMatchObject({ peak: null, verdict: "not-modeled" });
  });
});

describe("runLine", () => {
  it("names the engine, the meteorology and the standing of the surface characteristics", () => {
    const line = runLine(publishedRun([result({})]) as DispersionRun);
    expect(line).toContain("VERSION 26135");
    expect(line).toContain("AERMET 26135");
    expect(line).toContain("WBAN 04850");
    expect(line).toContain("a stated method [inference]");
  });
});
