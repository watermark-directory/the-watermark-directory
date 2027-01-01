import { describe, expect, it } from "vitest";
import { hasFeed, loadFeed, manifestOrNull } from "./bundle";
import type { FacilityItem, RecordItem } from "./feeds";
import { SITES } from "./sites";
import { permitRecord, treatmentRecords } from "./treatmentWorks";

function plant(slug: string) {
  const row = loadFeed<FacilityItem[]>("facility", slug).find((f) => f.kind === "treatment_works")!;
  return treatmentRecords(slug, row)[0];
}

describe("treatment plant compliance and reporting", () => {
  it("keeps the 2026 snapshot separate from earlier monitoring for every treatment plant", () => {
    let count = 0;
    for (const { slug } of SITES) {
      if (!manifestOrNull(slug) || !hasFeed("facility", slug)) continue;
      for (const facility of loadFeed<FacilityItem[]>("facility", slug)) {
        if (facility.kind !== "treatment_works") continue;
        for (const { id, reports, authorizations } of treatmentRecords(slug, facility)) {
          expect(
            authorizations.some((a) => a.record.fields.application_no === id && (a.effective || a.expires)),
            id,
          ).toBe(true);
          const [latest, previous] = reports;
          expect(latest.window, id).toBe("2026-01-01 to 2026-12-31");
          expect(previous.end < latest.end, id).toBe(true);
          expect(latest.record.fields.npdes_id).toBe(id);
          expect(latest.monthly.every((m) => m.period_end?.startsWith("2026-"))).toBe(true);
          expect(latest.summary.n_flow_months + latest.gaps.length).toBe(12);
          expect(latest.flags).toHaveLength(latest.summary.reported_exceedances);
          count++;
        }
      }
    }
    expect(count).toBeGreaterThanOrEqual(50);
  });
  it("excludes the other Akron discharger and keeps a reported zero", () => {
    const { reports, authorizations } = plant("akron");
    expect(authorizations[0].number).toBe("3PF00000*SD");
    expect(reports).toHaveLength(2);
    expect(reports[1].summary.reported_exceedances).toBe(0);
    expect(reports[1].monthly).toHaveLength(12);
    expect(reports[1].peak).toBe(76.89);
  });
  it("keeps an absent report, a blank flow value and a reporting flag distinct", () => {
    expect(permitRecord("OH0027740", []).reports).toEqual([]);
    expect(plant("coshocton").reports[1].monthly.some((m) => m.value_mgd === null)).toBe(true);
    expect(plant("zanesville").reports[1].status).toContain("Failure to Report");
  });
  it.each([
    "chillicothe",
    "columbus",
    "hamilton-middletown",
    "mansfield",
    "oregon",
    "ottawa",
    "piketon",
    "shalersville",
    "toledo",
    "youngstown",
  ])("matches the 2025 report to the authorized plant in %s", (slug) => {
    const { reports, id, authorizations } = plant(slug);
    expect(authorizations[0].record.fields.application_no).toBe(id);
    expect(reports).toHaveLength(2);
    const [, report] = reports;
    expect(report.record.fields.npdes_id).toBe(id);
    expect(report.window).toBe("2025-01-01 to 2025-12-31");
    expect(report.summary.n_flow_months).toBe(slug === "mansfield" ? 11 : 12);
    expect(report.flags).toHaveLength(report.summary.reported_exceedances);
  });
  it("matches formal actions across permit revisions without counting a fact sheet as a permit", () => {
    const { authorizations, reports, filings } = plant("wapakoneta");
    expect(authorizations).toHaveLength(1);
    expect(plant("wapakoneta").overlapping).toBe(true);
    expect(reports.map((r) => [r.window, r.flags.length])).toEqual([
      ["2026-01-01 to 2026-12-31", 20],
      ["2024-12-01 to 2026-10-28", 36],
      ["2025-01-01 to 2025-12-31", 14],
    ]);
    expect(filings.filter((f) => f.type === "Enforcement order")).toHaveLength(2);
    expect(filings.filter((f) => f.type === "Inspection")).toHaveLength(1);
    expect(filings.filter((f) => f.type === "Compliance report")).toHaveLength(8);
    const records = loadFeed<RecordItem[]>("records", "wapakoneta");
    const action = filings[0].record;
    const conflict = { ...action, fields: { ...action.fields, npdes_id: "another permit" } };
    expect(permitRecord("OH0027952", [...records, conflict]).filings).toEqual(filings);
  });
  it("only shows the plant record on a mixed site", () => {
    const [works, campus] = loadFeed<FacilityItem[]>("facility", "canton");
    expect(treatmentRecords("canton", campus)).toEqual([]);
    expect(treatmentRecords("canton", works)[0].reports.map((r) => r.record.fields.npdes_id)).toEqual([
      "OH0024350",
      "OH0024350",
    ]);
  });
});
