import { describe, expect, it } from "vitest";
import { facilityDescription, groupFacilities, SYMBOLS } from "./mapFacilities";

describe("facility map groups", () => {
  it("keeps type and stage paired and retains every record behind a badge", () => {
    const groups = groupFacilities([
      { name: "Campus", kind: "data_center", status: "confirmed" },
      { name: "North", kind: "steam_electric_station", status: "decommissioned" },
      { name: "South", kind: "steam_electric_station", status: "decommissioned" },
      { name: "Legacy", status: "withdrawn" },
    ]);
    expect(groups.map((g) => [g.kind, g.stage, g.rows.map((r) => r.name)])).toEqual([
      ["data_center", "confirmed", ["Campus"]],
      ["steam_electric_station", "ended", ["North", "South"]],
      ["data_center", "ended", ["Legacy"]],
    ]);
    expect(groups[1].rows.map(facilityDescription)).toEqual([
      "North · Power station · Decommissioned",
      "South · Power station · Decommissioned",
    ]);
    expect(facilityDescription(groups[2].rows[0])).toBe("Legacy · Data center · Withdrawn");
    expect(groupFacilities([])).toEqual([]);
  });

  it("distinguishes all kinds by shape and preserves exact lifecycle labels", () => {
    const symbols = Object.values(SYMBOLS);
    expect(new Set(symbols.map((s) => s.path)).size).toBe(symbols.length);
    const groups = groupFacilities([
      { name: "Treatment plant", kind: "treatment_works", status: "confirmed" },
      { name: "Factory", kind: "battery_manufacturer", status: "live" },
      { name: "WWTP", kind: "treatment_works", status: "operating" },
      { name: "Mill", kind: "paper_mill", status: "construction" },
      { name: "Base", kind: "federal_installation", status: "operating" },
      { name: "Proposal", kind: "data_center", status: "investigation" },
      { name: "Former proposal", kind: "data_center", status: "rejected" },
    ]);
    expect(groups.map((g) => g.stage)).toEqual([
      "confirmed",
      "operating",
      "operating",
      "construction",
      "operating",
      "investigation",
      "ended",
    ]);
    expect(groups[1].rows[0].status).toBe("live");
  });
});
