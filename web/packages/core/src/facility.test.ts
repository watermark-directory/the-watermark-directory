import { describe, expect, it } from "vitest";
import {
  campusToSize,
  FACILITY_ENDED,
  FACILITY_PROGRESS,
  isEndedFacilityStatus,
  primaryFacility,
} from "./facility";
import type { FacilityItem, FacilityStatus } from "./feeds";
import { studyNaReason } from "./study";

const BASE: FacilityItem = {
  key: "campus",
  name: "Campus",
  is_primary: true,
  status: "construction",
  it_load_mw: 250,
  it_load_low_mw: 250,
  it_load_high_mw: 300,
  cooling_model: "evaporative_tower",
  cooling_model_source: "document",
  cooling_model_citation: "Air PTI [verified]",
};
const row = (over: Partial<FacilityItem>): FacilityItem => Object.assign({}, BASE, over);

describe("the facility lifecycle past `live` (#2418)", () => {
  it("splits every stage into progress or ended, never both", () => {
    const all: FacilityStatus[] = [...FACILITY_PROGRESS, ...FACILITY_ENDED];
    expect(new Set(all).size).toBe(all.length);
    expect(all).toHaveLength(8);
    for (const s of FACILITY_PROGRESS) expect(isEndedFacilityStatus(s)).toBe(false);
    for (const s of FACILITY_ENDED) expect(isEndedFacilityStatus(s)).toBe(true);
    expect(isEndedFacilityStatus(null)).toBe(false);
    expect(isEndedFacilityStatus(undefined)).toBe(false);
  });

  it("treats operating as progress, so an operating campus is still sized", () => {
    const operating = row({ status: "operating" });
    expect(campusToSize([operating])).toBe(operating);
  });
});

describe("campusToSize — the one place a page takes a facility to size", () => {
  it("returns the primary facility while its project is alive", () => {
    const second = row({ key: "b", is_primary: false });
    const first = row({ key: "a" });
    expect(campusToSize([second, first])).toBe(first);
    expect(campusToSize([])).toBeNull();
  });

  it.each(FACILITY_ENDED)("refuses a %s project and keeps it on the record", (status) => {
    const ended = row({ status, status_reached: "confirmed", status_citation: "Res. 26-101" });
    expect(campusToSize([ended])).toBeNull();
    // Still the site's primary facility, with the load that was proposed.
    expect(primaryFacility([ended])).toBe(ended);
    expect(primaryFacility([ended])?.it_load_mw).toBe(250);
  });

  it("does not fall through to a second facility when the primary has ended", () => {
    // Which campus a site's models follow once its first project ends is a per-site call
    // (#1837), never a silent promotion of whatever is listed next.
    const ended = row({ status: "rejected", status_reached: "confirmed" });
    const other = row({ key: "b", is_primary: false });
    expect(campusToSize([ended, other])).toBeNull();
  });
});

describe("studyNaReason — no project and an ended project are different sentences", () => {
  it("says no project is disclosed when none is", () => {
    expect(studyNaReason([])).toBe(
      "No disclosed project — this chapter is computed the day one is on the record.",
    );
    expect(studyNaReason([row({})])).toMatch(/^No disclosed project/);
  });

  it("names the ending and its citation when the project ended", () => {
    // The literal `impact_study._na_reason` writes; tests/test_impact_study_feed.py pins the
    // same string, since no committed bundle carries an ended project for the parity suite.
    expect(
      studyNaReason([
        row({ status: "rejected", status_reached: "confirmed", status_citation: "Res. 26-101" }),
      ]),
    ).toBe(
      "The project was rejected: Res. 26-101. There is no load to compute this chapter for; what was proposed stays on the facility record.",
    );
  });
});
