import { describe, expect, it } from "vitest";
import { treatmentDirectory } from "@watermark/core/treatmentWorks";
import { comparePlants, matchesReport, pairPlantYears } from "./plantComparison";

describe("WWTP directory", () => {
  const [latest, prior] = treatmentDirectory();
  it("links every plant once and totals only the matching calendar year", () => {
    expect(new Set(latest.rows.map((r) => r.href)).size).toBe(50);
    expect(latest).toMatchObject({ year: 2026, reporting: 50, flagged: 35, results: 221, months: 517 });
    expect(prior).toMatchObject({ year: 2025, reporting: 50, flagged: 30, results: 180, months: 598 });
    expect(prior.rows.find((r) => r.id === "OH0027952")).toMatchObject({
      flags: 14,
      months: 12,
      flow: 4.037,
      gaps: [],
      outfall: "001",
    });
    expect(prior.rows.find((r) => r.id === "OH0026069")?.months).toBe(12);
  });
  it("pairs all 50 permits in chronological order and ignores overlapping reports", () => {
    const pairs = pairPlantYears([...prior.rows].reverse(), latest.rows);
    expect(pairs).toHaveLength(50);
    expect(pairs.every(({ earlier, latest }) => earlier.id === latest.id)).toBe(true);
    expect(pairs.find(({ latest }) => latest.id === "OH0027952")).toMatchObject({
      earlier: { flags: 14, months: 12, flow: 4.037 },
      latest: { flags: 20, months: 11, flow: 5.153 },
      flags: 6,
      flow: 1.116,
    });
  });
  it("keeps zero, missing values and changes of outfall distinct", () => {
    const row = { id: "A", flags: 0, flow: 0, outfall: "001" };
    const before = { ...row, flags: 5, flow: 0.3 };
    expect(pairPlantYears([before], [row])[0]).toMatchObject({ flags: -5, flow: -0.3 });
    expect(pairPlantYears([row], [row])[0]).toMatchObject({ flags: 0, flow: 0 });
    expect(pairPlantYears([row], [{ ...row, outfall: "002" }])[0].flow).toBeNull();
    expect(pairPlantYears([{ ...row, flags: null, flow: null }], [row])[0]).toMatchObject({
      flags: null,
      flow: null,
    });
  });
  it("distinguishes partial coverage, a reported zero and an absent window", () => {
    const zero = { place: "B", flags: 0, status: true, months: 10, flow: 0 };
    const missing = { place: "A", flags: null, status: false, months: null, flow: null };
    expect(matchesReport(zero, "zero")).toBe(true);
    expect(matchesReport(zero, "status")).toBe(true);
    expect(matchesReport(zero, "gaps")).toBe(true);
    expect(matchesReport(missing, "missing")).toBe(true);
    for (const key of ["zero", "flagged", "gaps"]) expect(matchesReport(missing, key)).toBe(false);
    for (const key of ["months", "flags", "flow"]) expect(comparePlants(zero, missing, key)).toBeLessThan(0);
    const high = { ...zero, flags: 14, months: 12, flow: 100 };
    expect(comparePlants(high, zero, "flags")).toBeLessThan(0);
    expect(comparePlants(high, zero, "months")).toBeGreaterThan(0);
  });
});
