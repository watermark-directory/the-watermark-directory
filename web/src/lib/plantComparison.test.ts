import { describe, expect, it } from "vitest";
import { treatmentDirectory } from "@watermark/core/treatmentWorks";
import { comparePlants, matchesReport } from "./plantComparison";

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
