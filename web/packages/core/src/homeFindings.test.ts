import { describe, expect, it } from "vitest";
import { hasFeed, loadFeed, manifestOrNull } from "./bundle";
import { FACILITY_ENDED } from "./facility";
import type { FacilityItem, TimelineEntry } from "./feeds";
import {
  DATA_CENTER_SLOTS,
  facilityFigures,
  facilityFindings,
  type FigureSlot,
  PLACE_BASELINE_SLOTS,
  PLACE_CHAPTER_SLOTS,
  PLACE_LIST_LIMIT,
  placeFindings,
} from "./homeFindings";
import { hasInternalWording } from "./readerText";
import { SITES } from "./sites";
import { readerChapterModel, studyBaseline, studyChapterModel } from "./study";

const open = SITES.filter((s) => s.selectable && manifestOrNull(s.slug) !== null).map((s) => s.slug);
const facilities = (slug: string): FacilityItem[] =>
  hasFeed("facility", slug) ? loadFeed<FacilityItem[]>("facility", slug) : [];
const TODAY = "2099-12-31";

describe(`home findings — every open site (${open.length})`, () => {
  it("finds a real cohort", () => {
    expect(open.length).toBeGreaterThanOrEqual(10);
    for (const slug of ["lima", "wilmington", "wpafb", "wapakoneta"]) expect(open).toContain(slug);
  });

  it.each(open)("%s: one block per facility, primary first, and the place always answers", (slug) => {
    const blocks = facilityFindings(slug);
    expect(blocks.map((b) => b.key).sort()).toEqual(
      facilities(slug)
        .map((f) => f.key)
        .sort(),
    );
    const primary = facilities(slug).find((f) => f.is_primary);
    if (primary) expect(blocks[0].key).toBe(primary.key);
    const here = placeFindings(slug, TODAY);
    expect(here.figures.some((f) => !f.missing)).toBe(true);
    expect(here.questions.length).toBeGreaterThan(0);
  });

  it.each(open)("%s: every facility says where it comes from, in reader wording", (slug) => {
    for (const { name, sources } of facilityFindings(slug)) {
      expect(sources.length, name).toBeGreaterThan(0);
      for (const { text } of sources) {
        expect(text).not.toContain("**");
        expect(hasInternalWording(text), text).toBeNull();
      }
    }
  });

  it.each(open)("%s: every filled figure is its chapter's own, tag included", (slug) => {
    for (const block of facilityFindings(slug)) {
      if (block.kind !== "Data center") continue;
      const row = facilities(slug).find((f) => f.key === block.key);
      if (!row?.is_primary) continue;
      block.figures.forEach((figure, i) => {
        const { stats } = readerChapterModel(
          studyChapterModel(DATA_CENTER_SLOTS[i].chapter, slug, block.key),
        );
        if (figure.missing && figure.stat.value === "not on the record") {
          expect(stats.some((s) => DATA_CENTER_SLOTS[i].match.test(s.label))).toBe(false);
        } else expect(stats).toContainEqual(figure.stat);
      });
    }
    const here = placeFindings(slug, TODAY).figures.filter((f) => !f.missing);
    const published = [
      ...PLACE_BASELINE_SLOTS.flatMap((s) => studyBaseline(slug, s.chapter)?.stats ?? []),
      ...PLACE_CHAPTER_SLOTS.flatMap((s) => readerChapterModel(studyChapterModel(s.chapter, slug)).stats),
    ];
    for (const figure of here) expect(published).toContainEqual(figure.stat);
  });

  it("a reworded chapter stat fails here instead of reading as missing", () => {
    // Slots match on labels. Every label these chapters ship is either led with or listed.
    const notLed = [
      // Project records stay in the study. None fills an IT or cooling slot.
      "Campus design capacity",
      "Planned land disturbance",
      "Authorized wetland fill",
      "Reserved water capacity",
      "Permitted emergency generators",
      "Drought low flow (7Q10)",
      "Facilities registered to withdraw water",
      /^Public water systems, \d{4}$/,
      "Lowest 1-day flow, once in 10 years",
      "Average flow",
      "Depth to water when the well was finished",
      "Depth of the well",
      "Facilities reporting air releases",
    ];
    const accounted = (label: string, slots: readonly FigureSlot[]): boolean =>
      slots.some((s) => s.match.test(label)) ||
      notLed.some((n) => (typeof n === "string" ? n === label : n.test(label)));
    const chapterSlots = [...DATA_CENTER_SLOTS, ...PLACE_CHAPTER_SLOTS];
    const seen = new Set<string>();
    for (const slug of open) {
      for (const chapter of new Set(chapterSlots.map((s) => s.chapter))) {
        for (const { label } of studyChapterModel(chapter, slug).stats) {
          expect(accounted(label, chapterSlots), `${slug}/${chapter}: "${label}"`).toBe(true);
          seen.add(label);
        }
      }
      for (const { chapter } of PLACE_BASELINE_SLOTS) {
        for (const { label } of studyBaseline(slug, chapter)?.stats ?? []) {
          expect(accounted(label, PLACE_BASELINE_SLOTS), `${slug}/${chapter}: "${label}"`).toBe(true);
          seen.add(label);
        }
      }
    }
    for (const slot of [...chapterSlots, ...PLACE_BASELINE_SLOTS]) {
      expect(
        [...seen].some((l) => slot.match.test(l)),
        `no site fills "${slot.label}"`,
      ).toBe(true);
    }
  });
});

describe("home findings — the shapes a place can take", () => {
  it("shows both of Wilmington's facilities, and lends the second none of the first's figures", () => {
    const [first, second] = facilityFindings("wilmington");
    expect(first.name).toBe("Cosler Farm campus");
    expect(first.figures.find((f) => f.stat.label.startsWith("Campus share"))?.missing).toBe(false);
    expect(second.name).toBe("Ardent/TAC corridor");
    expect(second.operator).toBeNull();
    // "Confirmed" alone would hide that its rezoning lost at the polls.
    expect(second.about).toMatch(/rejected its rezoning on 2026-11-03 \[inference\].*filed again/);
    expect(first.about).toBeNull();
    expect(second.figures).toHaveLength(DATA_CENTER_SLOTS.length);
    for (const figure of second.figures) {
      expect(figure.missing, figure.stat.label).toBe(true);
      expect(figure.stat.evidence).toBe("open");
      // Its study is one page, with a chapter per anchor (#1837).
      expect(figure.href).toMatch(/^\/network\/wilmington\/study\/f\/ardent-tac-corridor\/#/);
    }
    expect(second.figures.map((f) => f.stat.value)).toEqual([
      "not on the record",
      "not disclosed",
      "not computed",
      "not computed",
    ]);
    expect(second.note).toContain("main project");
  });

  it("leads a federal installation with its own registers and no campus figure", () => {
    const [base] = facilityFindings("wpafb");
    expect(base.kind).toBe("Federal installation");
    expect(base.endUse).toBeUndefined();
    expect(base.figures.map((f) => f.stat.label)).toEqual([
      "Land",
      "People on its own water systems",
      "Water withdrawn",
      "Electric load",
    ]);
    // Neither the withdrawal nor the load is on the record, and neither may be inferred.
    expect(base.figures.map((f) => f.missing)).toEqual([false, false, true, true]);
  });

  it("reports a paper mill and sizes nothing", () => {
    const [mill] = facilityFindings("defiance");
    expect(mill.kind).toBe("Paper mill");
    expect(mill.figures).toEqual([]);
    expect(mill.note).toContain("a paper mill");
    expect(mill.note).toContain("OH0151754");
    expect(mill.operator).toBe("First Quality Tissue Midwest, LLC");
  });

  it("identifies the industrial user and receiving plant separately", () => {
    const [battery] = facilityFindings("jeffersonville");
    expect(battery.kind).toBe("Battery manufacturer");
    expect(battery.figures).toEqual([]);
    expect(battery.endUse).toBeUndefined();
    expect(battery.note).toContain("indirect discharge permit 4DP00034*AP");
    expect(battery.note).toContain("Rattlesnake Sewer District No. 1");
    expect(battery.note).toContain("treatment plant holds discharge permit 4PH00007");
    expect(battery.sources.some((s) => s.label === "Wastewater treatment")).toBe(true);
  });

  it("keeps both retired Adams County stations separate from Buck Canyon", () => {
    const [campus, ...stations] = facilityFindings("west-union");
    expect(campus.key).toBe("buck-canyon");
    expect(stations.map((s) => s.key)).toEqual(["stuart-station", "killen-station"]);
    for (const station of stations) {
      expect(station.kind).toBe("Steam electric generating station");
      expect(station.reached).toBe("operating");
      // The generic ended-project note says "decommissioned" too, so match the station's own words.
      expect(station.note).toContain("historical water use is excluded from campus demand");
      expect(station.figures).toEqual([]);
      expect(station.sources.map((s) => s.label)).toEqual(["Stage", "Operator", "Discharge permit"]);
    }
    expect(stations[0].note).toContain("OH0004316");
    expect(stations[1].note).toContain("OH0060046");
    expect(stations.map((s) => s.operator)).toEqual(["Dayton Power & Light", "AES Ohio Generation, LLC"]);
  });

  it.each(FACILITY_ENDED)("reports a %s project and computes nothing for it", (status) => {
    const ended: FacilityItem = Object.assign({}, facilities("lima")[0], { status });
    const { figures, note } = facilityFigures("lima", ended, [ended]);
    expect(figures).toEqual([]);
    expect(note).toContain(status);
  });

  it("keeps the place baseline separate from the municipal treatment plant", () => {
    expect(facilityFindings("lordstown")[0].kind).toBe("Steam electric generating station");
    expect(facilityFindings("wapakoneta")[0].kind).toBe("Municipal wastewater treatment plant");
    const here = placeFindings("wapakoneta", TODAY);
    expect(here.events).toHaveLength(PLACE_LIST_LIMIT);
    // A baseline that is itself a gap is a figure that says so.
    expect(here.figures.find((f) => f.stat.label === "Low flow in the river")?.missing).toBe(true);
  });

  it("lists the latest events first and leaves out dates still to come", () => {
    const dates = loadFeed<TimelineEntry[]>("timeline", "sidney")
      .map((e) => e.date)
      .sort();
    const cutoff = dates[dates.length - 2];
    const { events } = placeFindings("sidney", cutoff);
    expect(events[0].date).toBe(cutoff);
    expect(events.map((e) => e.date)).toEqual([...events.map((e) => e.date)].sort().reverse());
  });
});
