import { describe, expect, it } from "vitest";
import {
  campusSection,
  equipmentRows,
  registeredShapes,
  facilityDrawings,
  facilitySection,
  facilitySystems,
  fitDrawing,
} from "./facilityModel";
import type { FacilityItem } from "./feeds";
import { resolveStudyFacility, studyChapterModel } from "./study";

function systems(slug: string) {
  return facilitySystems(resolveStudyFacility(slug)!, studyChapterModel("project", slug).stats);
}

describe("facility cutaway", () => {
  it("preserves the cited approximate total and the draft qualification", () => {
    const [hall, backup, water] = systems("lima");
    expect(hall.facts[0]).toEqual(studyChapterModel("project", "lima").stats[0]);
    expect(backup.facts[0]).toMatchObject({ value: "~313 MW", evidence: "verified" });
    expect(backup.facts[0].sub).toContain("draft");
    expect(water.facts[2]).toMatchObject({ label: "Discharge ceiling", value: "2.5", evidence: "inference" });
    expect(water.citations.join(" ")).toContain("firm capacity");
  });

  it("marks a calculated fleet as inferred", () => {
    const backup = systems("fort-wayne")[1].facts[0];
    expect(backup).toMatchObject({ value: "504.6 MW", evidence: "inference" });
    expect(backup.sub).toContain("engine rating");
  });

  it("shows seasonal assistance alongside the contracted intake and projected discharge", () => {
    const water = systems("sidney")[2];
    expect(water.facts.map((f) => f.value)).toEqual(["hybrid adiabatic", "0.0126", "0.00318"]);
    expect(water.facts[2].label).toBe("Planned discharge");
  });

  const sibling: FacilityItem = {
    name: "Second campus",
    key: "second",
    status: "investigation",
    is_primary: false,
    cooling_model: "unknown",
    cooling_model_source: "assumption",
    cooling_model_citation: "Undisclosed",
  };

  it("leaves every slot open on an empty second campus", () => {
    const facts = facilitySystems(sibling, []).flatMap((s) => s.facts);
    expect(facts).toHaveLength(7);
    expect(facts.every((f) => f.evidence === "open")).toBe(true);
  });

  it("skips ended projects and other kinds", () => {
    expect(facilitySystems({ ...sibling, status: "withdrawn" }, [])).toEqual([]);
    expect(facilitySystems({ ...sibling, kind: "paper_mill" }, [])).toEqual([]);
  });
});

describe("facility drawings", () => {
  it("keeps the traced plan distinct from parcel maps and floor area", () => {
    const fort = resolveStudyFacility("fort-wayne")!;
    const drawing = facilityDrawings("fort-wayne", fort);
    expect(drawing.buildings).toHaveLength(10);
    expect(drawing.buildings[0].label).toBe("DC-01");
    expect(drawing.buildings[0].path.split("L")).toHaveLength(16);
    expect(drawing.parcels).toHaveLength(11);
    expect(drawing.buildings[0].detail).toContain("traced building area");
    expect(systems("fort-wayne")[3].facts[0]).toMatchObject({ value: "46", evidence: "inference" });
    const urbana = resolveStudyFacility("urbana")!;
    expect(urbana.gross_floor_area_sqft).toBeGreaterThan(0);
    expect(facilityDrawings("urbana", urbana).buildings).toHaveLength(3);
    expect(urbana.building_footprint_acres).toBeNull();
    expect(facilityDrawings("urbana", { ...urbana, building_plan: null }).buildings).toEqual([]);
  });

  it("keeps equipment in sheet coordinates and out of building shares", () => {
    const lima = resolveStudyFacility("lima")!;
    const { buildings } = facilityDrawings("lima", lima);
    expect(buildings.map((s) => s.label)).toEqual([
      "Building 01",
      "Rectangular pads",
      "MCP pads",
      "MWT pair",
      "Proposed hub",
      "Trailer site",
      "East pad",
      "South pad",
    ]);
    expect(buildings[1].y).toBeLessThan(buildings[0].y);
    expect(buildings[2].y).toBeGreaterThan(buildings[0].y);
    expect(buildings[2].path.split("Z")).toHaveLength(13);
    expect(buildings[0].detail).not.toContain("%");
    expect(resolveStudyFacility("fort-wayne")!.equipment_plan?.equipment).toHaveLength(3);
  });

  it("does not lend the site map to a second campus", () => {
    const other = resolveStudyFacility("wilmington", "ardent-tac-corridor")!;
    expect(facilityDrawings("wilmington", { ...other, parcels_relpath: "other.geojson" })).toEqual({
      buildings: [],
      parcels: [],
      overlay: [],
    });
  });

  it("preserves polygon holes and points north up", () => {
    const [part] = fitDrawing(
      [
        {
          label: "lot",
          rings: [
            [
              [0, 0],
              [2, 0],
              [2, 2],
              [0, 2],
            ],
            [
              [0.2, 0.2],
              [1, 1],
              [1, 0.2],
            ],
          ],
        },
      ],
      true,
    );
    expect(part.path).toMatch(/Z\s*M/);
    expect(part.path).toMatch(/^M[\d.]+,319L/);
    expect(fitDrawing([])).toEqual([]);
  });
});

describe("sheet-driven sections", () => {
  it("projects the entire grading sheet in one frame and keeps permit counts independent", () => {
    const plan = resolveStudyFacility("lima")!.building_plan!;
    const section = facilitySection(plan)!;
    expect(section.floor).toEqual([section.at(0, 0), section.at(1, 0), section.at(1, 1), section.at(0, 1)]);
    expect(section.groups.map((g) => g.rings.length)).toEqual([34, 12, 2]);
    expect(section.groups[2].rings[0]).toHaveLength(20);
    const shifted = structuredClone(plan);
    shifted.equipment[1].rings[0][0][0] += 15;
    const changed = facilitySection(shifted)!;
    expect(changed.groups[1].rings[0][0]).not.toEqual(section.groups[1].rings[0][0]);
    expect(changed.floor).toEqual(section.floor);
  });

  it("uses only co-located traces and skips multi-building or missing plans", () => {
    expect(facilitySection(resolveStudyFacility("urbana")!.building_plan)?.groups).toHaveLength(2);
    expect(facilitySection(resolveStudyFacility("fort-wayne")!.building_plan)).toBeNull();
    expect(facilitySection(null)).toBeNull();
  });
});

describe("separate campus drawings", () => {
  it("preserves every edge and keeps preliminary equipment off the expansion map", () => {
    const fort = resolveStudyFacility("fort-wayne")!;
    const expansion = campusSection(fort.building_plan!);
    expect(expansion).toHaveLength(10);
    expect(expansion[0].walls).toHaveLength(16);
    expect(expansion.some((s) => s.equipment)).toBe(false);
    const early = campusSection(fort.equipment_plan!);
    expect(early.filter((s) => s.equipment)).toHaveLength(3);
    expect(registeredShapes(fort.equipment_plan)).toEqual([]);
    const map = facilityDrawings("fort-wayne", fort);
    expect(map.overlay).toHaveLength(10);
    expect(map.overlay[4].y).toBeLessThan(map.overlay[3].y);
    expect(map.overlay[6].x).toBeGreaterThan(map.overlay[3].x);
  });
  it("locates the traced Lima building east and north of Cole and Beery", () => {
    const lima = resolveStudyFacility("lima")!;
    const layout = registeredShapes(lima.building_plan);
    expect(layout).toHaveLength(8);
    const plan = lima.building_plan!;
    const map = facilityDrawings("lima", lima);
    expect(map.overlay.filter((s) => s.inferred)).toHaveLength(2);
    for (const shapes of [map.overlay, campusSection(plan)]) {
      expect(shapes.filter((s) => s.inferred).map((s) => s.planUse)).toEqual([
        "East parking",
        "South parking",
      ]);
      const [hub, trailer] = shapes.filter((s) => s.siteArea);
      expect(hub.x).toBeLessThan(trailer.x);
      expect(hub.possibleUnit).toBe("P115");
      expect(trailer.possibleUnit).toBeNull();
    }
    expect(
      campusSection(plan)
        .filter((s) => s.siteArea)
        .every((s) => !s.walls.length),
    ).toBe(true);
    expect(map.rasterTransform).toMatch(/^matrix/);
    expect(Object.keys(plan.imagery!.scenes)).toHaveLength(7);
    expect(campusSection(plan).filter((s) => s.inferred)).toHaveLength(2);
    expect(facilitySection(plan)?.floor).toEqual(facilitySection({ ...plan, candidates: [] })?.floor);
    expect(map.overlay[6].x).toBeGreaterThan(map.overlay[0].x);
    expect(map.overlay[7].y).toBeGreaterThan(map.overlay[6].y);
    for (const [lon, lat] of layout.flatMap((s) => s.rings.flat())) {
      expect(lon).toBeGreaterThan(-84.128202);
      expect(lon).toBeLessThan(-84.118743);
      expect(lat).toBeGreaterThan(40.794819);
      expect(lat).toBeLessThan(40.802066);
    }
    expect(registeredShapes(resolveStudyFacility("urbana")!.building_plan)).toEqual([]);
  });
});

describe("inferred equipment rows", () => {
  it("projects equal fleets onto the three matching halls without assigning the hub", () => {
    const f = resolveStudyFacility("lima")!;
    const rows = equipmentRows(f);
    expect(rows.map((r) => [r.hall, r.centres.length])).toEqual([
      ["Building 01", 38],
      ["Building 01", 12],
      ["East pad", 38],
      ["East pad", 12],
      ["South pad", 38],
      ["South pad", 12],
    ]);
    expect(rows.filter((r) => r.inferredHall)).toHaveLength(4);
    expect(rows.flatMap((r) => r.centres)).toHaveLength(f.equipment!.generators - 1 + f.equipment!.towers!);
    for (const row of rows) {
      const hall = campusSection(f.building_plan!).find((s) => s.label === row.hall)!;
      const y = row.centres.reduce((sum, p) => sum + p[1], 0) / row.centres.length;
      if (row.kind === "generators") expect(y).toBeLessThan(hall.y);
      else expect(y).toBeGreaterThan(hall.y);
    }
    expect(equipmentRows(f, true).map((r) => r.centres.length)).toEqual([38, 12]);
    expect(equipmentRows({ ...f, building_plan: null })).toEqual([]);
    expect(equipmentRows(resolveStudyFacility("fort-wayne")!)).toEqual([]);
    expect(equipmentRows({ ...f, building_plan: { ...f.building_plan!, candidates: [] } })).toHaveLength(2);
  });
});
