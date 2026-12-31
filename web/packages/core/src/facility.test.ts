import { describe, expect, it } from "vitest";
import {
  campusToSize,
  FACILITY_ENDED,
  FACILITY_PROGRESS,
  facilityKind,
  facilityKindLabel,
  isEndedFacilityStatus,
  otherKindPrimary,
  primaryFacility,
  STUDY_PROJECT_KINDS,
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

  it("keeps an active battery manufacturer out of campus sizing", () => {
    const battery = row({ kind: "battery_manufacturer", status: "live" });
    expect(campusToSize([battery])).toBeNull();
    expect(otherKindPrimary([battery])).toBe(battery);
    expect(studyNaReason([battery])).toContain("a battery manufacturer");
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

describe("a facility that is not a campus (#2418)", () => {
  // A paper mill as the feed carries it: the model forbids every campus column, so they are null.
  const mill = row({
    key: "mill",
    name: "First Quality Tissue Midwest",
    kind: "paper_mill",
    it_load_mw: null,
    it_load_low_mw: null,
    it_load_high_mw: null,
    cooling_model: "off",
    cooling_model_source: "assumption",
  });

  it("is never handed to a page that sizes a campus, and stays on the record", () => {
    expect(campusToSize([mill])).toBeNull();
    expect(primaryFacility([mill])).toBe(mill);
    expect(otherKindPrimary([mill])).toBe(mill);
  });

  it("is refused by kind, not by its columns being empty", () => {
    // Even a row that somehow carried a load would not be sized: the refusal reads `kind`.
    const loaded = row({ kind: "paper_mill" });
    expect(loaded.it_load_mw).toBe(250);
    expect(campusToSize([loaded])).toBeNull();
  });

  it("does not fall through to a data center listed after it", () => {
    const campus = row({ key: "b", is_primary: false });
    expect(campusToSize([mill, campus])).toBeNull();
  });

  it("leaves the kinds the study takes exactly as they were", () => {
    expect(STUDY_PROJECT_KINDS).toEqual(["data_center", "federal_installation"]);
    const base = row({ kind: "federal_installation", it_load_mw: null });
    expect(campusToSize([base])).toBe(base);
    expect(otherKindPrimary([base])).toBeNull();
    // A row written before `kind` existed is a data center.
    expect(facilityKind(BASE)).toBe("data_center");
    expect(campusToSize([BASE])).toBe(BASE);
    expect(otherKindPrimary([BASE])).toBeNull();
  });

  it("is not reported as a kind question once its project has ended", () => {
    // An ended mill is an ended project first; that sentence carries the citation.
    const ended = row({ kind: "paper_mill", status: "withdrawn", status_reached: "construction" });
    expect(otherKindPrimary([ended])).toBeNull();
    expect(campusToSize([ended])).toBeNull();
  });

  it("names the kind in the sentence a reader sees", () => {
    expect(facilityKindLabel("paper_mill")).toBe("a paper mill");
    expect(studyNaReason([mill])).toBe(
      "First Quality Tissue Midwest is a paper mill. This chapter uses a data-center model that does not apply to this facility. See the facility record for documented activity.",
    );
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
