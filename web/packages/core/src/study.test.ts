import type { FacilityItem } from "./feeds";
import { SITES } from "./sites";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterAll, beforeAll, describe, expect, it, vi } from "vitest";
import { loadFeed } from "./bundle";
import AIR_FLAG_CASES from "./study.airFlags.fixture.json";
import FISCAL_REGISTER_CASES from "./study.fiscalRegister.fixture.json";
import {
  type DispersionRow,
  chapterAvailability,
  chapterFacility,
  chapterNumber,
  composeStudyChapterModel,
  dispersionFlags,
  dispersionNotRun,
  hasDispersionRun,
  type ChapterStatus,
  type FiscalStanding,
  fiscalVerdict,
  type RegisterRow,
  IMPACT_STUDY_FEED,
  type ImpactStudyFeedRow,
  resolveStudyFacility,
  STUDY_CHAPTERS,
  STUDY_PARTS,
  statDecimals,
  studyChapter,
  studyCoverLocalLine,
  studyCoverSummary,
  studyChapterModel,
  studyGapLeads,
  studyInventory,
  studyFacilities,
  studyHref,
  studyPreview,
  studyStatusSummary,
  studyToc,
} from "./study";

// The study reads the committed per-site bundles (`web/sites/<slug>/`), so these verdicts run
// against real reference data — the three pinned fixtures already exercise data / partial /
// gap (fort-wayne's zero-row hydrology-scenarios and unknown cooling; urbana's screening-only
// facility), and defiance is the backdrop case with no campus: its one facility is a paper mill
// (#2418), which the study does not take as its project. No synthetic fixtures needed.

const statusOf = (id: string, slug: string): ChapterStatus =>
  chapterAvailability(studyChapter(id), slug).status;

describe("study registry — invariants", () => {
  it("chapter ids are unique, non-empty, and never the reserved `f` segment", () => {
    const ids = STUDY_CHAPTERS.map((c) => c.id);
    expect(new Set(ids).size).toBe(ids.length);
    for (const id of ids) {
      expect(id.length).toBeGreaterThan(0);
      // `/study/f/<facility-key>/…` is reserved for facility-scoped studies (multi-project).
      expect(id).not.toBe("f");
      expect(id).toMatch(/^[a-z][a-z-]*$/);
    }
  });

  it("every chapter belongs to a declared part, and every part has chapters", () => {
    const partIds = new Set(STUDY_PARTS.map((p) => p.id));
    for (const c of STUDY_CHAPTERS) expect(partIds.has(c.part)).toBe(true);
    for (const p of STUDY_PARTS) {
      expect(STUDY_CHAPTERS.some((c) => c.part === p.id)).toBe(true);
    }
  });

  it("every chapter carries the gap grammar and site-relative reference paths", () => {
    for (const c of STUDY_CHAPTERS) {
      expect(c.gap.wouldScreen.length).toBeGreaterThan(0);
      expect(c.gap.missingRecord.length).toBeGreaterThan(0);
      for (const r of c.references) expect(r.path.startsWith("/")).toBe(true);
    }
  });

  it("keeps each study and all its chapters under that facility", () => {
    for (const { slug } of SITES.filter((s) => s.selectable)) {
      const facilities = studyFacilities(slug);
      if (loadFeed<FacilityItem[]>("facility", slug).every((f) => f.kind === "treatment_works")) {
        expect(facilities).toEqual([]);
        expect(studyHref(slug, "water-supply")).toBe(`/network/${slug}`);
        continue;
      }
      expect(facilities.length).toBeGreaterThan(0);
      for (const facility of facilities) {
        expect(facility.kind).not.toBe("treatment_works");
        const root = `/network/${slug}/study/f/${facility.key}/`;
        expect(studyHref(slug, undefined, facility.key)).toBe(root);
        for (const chapter of studyToc(slug, facility.key).flatMap((p) => p.chapters)) {
          expect(chapter.href).toBe(
            root + (facility.key === chapterFacility(slug)?.key ? "" : "#") + chapter.def.id,
          );
        }
      }
    }
  });

  it("numbers chapters continuously and builds site-rooted hrefs", () => {
    expect(chapterNumber(STUDY_CHAPTERS[0].id)).toBe(1);
    expect(chapterNumber(STUDY_CHAPTERS[STUDY_CHAPTERS.length - 1].id)).toBe(STUDY_CHAPTERS.length);
    expect(studyHref("lima")).toBe("/network/lima/study/f/project-bosc/");
    expect(studyHref("fort-wayne", "water-supply")).toBe(
      "/network/fort-wayne/study/f/project-zodiac/water-supply",
    );
  });
});

describe("study verdicts — lima (reference: the data-dominant strip)", () => {
  it.each([
    ["method", "data"],
    ["project", "data"], // permit-grounded load ⇒ facility domain live
    ["water-supply", "data"], // disclosed evaporative tower — no bracket
    ["discharge", "data"],
    ["heat", "data"], // the merged thermal feed
    ["groundwater", "data"], // drawdown + dewatering both on the record
    ["stormwater", "data"], // the routed reach network (reference-only today)
    ["air", "data"], // the committed dispersion run is published (stale ⇒ back to partial)
    ["labor", "data"],
    ["power", "data"], // instrument-grounded load ⇒ demand pressure renders
    ["fiscal", "partial"], // the incentive register is on the record; the accounting is not
    ["balance", "data"], // it synthesizes the screened chapters, and all of them stand
    ["missing", "data"],
  ] as const)("%s → %s", (id, expected) => {
    expect(statusOf(id, "lima")).toBe(expected);
  });

  it("water composer carries the worst-case draw, the cited floor, and the bound caveat", () => {
    const m = studyChapterModel("water-supply", "lima");
    expect(m.facilityKey).toBe("project-bosc");
    const labels = m.stats.map((s) => s.label);
    expect(labels).toContain("Worst-case consumptive draw");
    expect(labels).toContain("Drought low flow (7Q10)");
    // The draw is modeled ⇒ [inference]; the floor is cited ⇒ [verified]. Never swapped.
    expect(m.stats.find((s) => s.label.startsWith("Worst-case"))?.evidence).toBe("inference");
    expect(m.stats.find((s) => s.label.startsWith("Drought"))?.evidence).toBe("verified");
    expect(m.caveats.join(" ")).toMatch(/worst-case/i);
    expect(m.gaps).toEqual([]); // cooling disclosed — no bracket ask
  });

  it("fiscal is partial on the reference build: the instruments, not the accounting", () => {
    // `gap` -> `partial` when Lima's incentive register landed (an `incentive-package` row for
    // the executed CRA agreement and the roadwork agreement). The chapter-level gap panel is
    // composed only at `gap`, so the ask now reads from the status reason.
    const m = studyChapterModel("fiscal", "lima");
    expect(m.status).toBe("partial");
    expect(m.statusReasons.join(" ")).toMatch(/the accounting is not/);
    expect(m.stats).toEqual([]);
  });

  it("fiscal still renders as the finding where no instrument exists (van-wert)", () => {
    const m = studyChapterModel("fiscal", "van-wert");
    expect(m.status).toBe("gap");
    expect(m.gaps[0]?.missingRecord).toMatch(/abatement/);
  });
});

describe("study verdicts — fort-wayne (live campus, thin water record)", () => {
  it("water-supply is a GAP: the feed is present but carries zero rows", () => {
    // Never `hasFeed` alone — fort-wayne ships `hydrology-scenarios` with count 0.
    expect(statusOf("water-supply", "fort-wayne")).toBe("gap");
  });

  it("the water gap names the cooling disclosure among the asks (facility cooling unknown)", () => {
    const m = studyChapterModel("water-supply", "fort-wayne");
    expect(m.status).toBe("gap");
    expect(m.gaps.map((g) => g.missingRecord).join(" ")).toMatch(/cooling/i);
  });

  it.each([
    ["project", "data"], // Title V permit grounds the load
    ["discharge", "partial"], // baseline burden (rsei) only — no project discharge screen
    ["heat", "gap"],
    // No screen: the only census this network holds is ODNR's, and Allen County, INDIANA is not
    // in it. This read "data" while the site borrowed Allen County, OHIO's wells by county name.
    ["groundwater", "gap"],
    // §II·7 un-gated by #1806: fort-wayne committed its own navigated reach network (the
    // Three Rivers confluence), so the chapter reads its geometry instead of the designed
    // gap. The routed-hydrograph stays absent (geometry-grade table, no cited catchments).
    ["stormwater", "data"],
    ["air", "gap"],
    ["labor", "data"],
    ["power", "data"],
    ["balance", "partial"],
  ] as const)("%s → %s", (id, expected) => {
    expect(statusOf(id, "fort-wayne")).toBe(expected);
  });
});

describe("study verdicts — urbana (confirmed project, screening-only record)", () => {
  it("project is PARTIAL: the load is a screening bracket, not an instrument", () => {
    const { status, reasons } = chapterAvailability(studyChapter("project"), "urbana");
    expect(status).toBe("partial");
    expect(reasons.join(" ")).toMatch(/screening bracket/);
  });

  it("power is PARTIAL and carries the load-instrument ask as a gap panel", () => {
    const m = studyChapterModel("power", "urbana");
    expect(m.status).toBe("partial");
    expect(m.gaps.map((g) => g.missingRecord).join(" ")).toMatch(/air permit|interconnection/);
    // The backdrop still stands — it describes the place.
    expect(m.stats.find((s) => s.label === "Serving utility")).toBeTruthy();
  });

  it("fiscal carries the disclosed investment as a [reference]-register caveat, not a stat", () => {
    const m = studyChapterModel("fiscal", "urbana");
    // `gap` -> `partial` at #1993, which publishes Urbana's incentive register as
    // `incentive-package`. The chapter is still gap-FIRST, but it can no longer assert "no fiscal instrument is on the record" beside a
    // records feed showing exactly that instrument. What it now says is missing is the
    // ACCOUNTING: no auditor's abatement report, no exemption ledger. Still no stat: the
    // disclosed investment stays a [reference]-register caveat.
    //
    // And it does not say "the incentive instruments are on the record" either: the register
    // states `instruments_held: authorizing-act-only`. Both ordinances are on the minutes; the
    // one agreement is the draft attached to its ordinance, and no CRA agreement exists.
    expect(m.status).toBe("partial");
    expect(m.statusReasons.join(" ")).toMatch(/the acts that authorize the incentives are on the record/);
    expect(m.statusReasons.join(" ")).toMatch(/neither is the accounting/);
    expect(m.stats).toEqual([]);
    expect(m.caveats.join(" ")).toMatch(/\$1\.0B/);
    expect(m.caveats.join(" ")).not.toMatch(/ARE on the record/);
  });

  it("water-supply is a gap (zero scenario rows), never a lock", () => {
    expect(statusOf("water-supply", "urbana")).toBe("gap");
  });
});

describe("fiscal — the sentence follows what the register holds, never the row's existence", () => {
  // An `incentive-package` row says a register exists. Whether the EXECUTED agreement is in the
  // corpus is a per-instrument fact the register states (`incentive_instruments[].held`), and
  // "the incentive instruments are on the record" printed over a resolution in a board's minutes
  // would assert a presence the record does not hold. One row per state, on committed bundles.
  const EXECUTED = /the incentive instruments are on the record, but the accounting is not/;
  const AUTHORIZED = /the acts that authorize the incentives are on the record, but no executed agreement is/;
  const NOTHING = /no fiscal accounting and no incentive instrument is on the record/;

  it.each([
    ["lima", "partial", EXECUTED], // executed CRA and roadwork agreements
    ["troy-piqua", "partial", EXECUTED], // executed TIF, school and development agreements
    ["sidney", "partial", EXECUTED], // the older whole-document register, silent on standing
    ["urbana", "partial", AUTHORIZED], // the older register, stating `instruments_held`
    ["wilmington", "partial", AUTHORIZED], // signed ordinances; the agreements are proposed texts
    ["springfield", "partial", AUTHORIZED], // signed ordinance; the agreement form is unexecuted
    ["sandusky", "partial", AUTHORIZED], // resolutions on the trustees' minutes
    ["bowling-green", "partial", AUTHORIZED], // the county's authorizing resolution
    ["fort-wayne", "partial", AUTHORIZED], // adoption on the council's minutes
    ["van-wert", "gap", NOTHING],
    ["west-union", "gap", NOTHING],
    ["findlay", "gap", NOTHING],
    ["portsmouth", "gap", NOTHING],
    ["wpafb", "gap", NOTHING],
  ] as const)("%s → %s", (slug, status, reason) => {
    const m = studyChapterModel("fiscal", slug);
    expect(m.status).toBe(status);
    expect(m.statusReasons[0]).toMatch(reason);
  });

  // The State's registers follow, in the same words as `impact_study.py` (one shared fixture).
  it.each(FISCAL_REGISTER_CASES.cases.map((c) => [c.name, c] as const))("register: %s", (_name, c) => {
    const got = fiscalVerdict(c.standing as FiscalStanding | null, c.rows as RegisterRow[]);
    expect(got).toEqual({ status: c.status, reasons: c.reasons });
  });

  it("no site reads `data`: the one filed report shows $0 and no first tax year is on record", () => {
    const m = studyChapterModel("fiscal", "springfield");
    expect(m.status).toBe("partial");
    expect(m.statusReasons[1]).toMatch(/\$90,671 real property tax paid and \$0 real property tax forgone/);
    expect(m.statusReasons[1]).toMatch(/does not show that the exemption forgoes nothing$/);
  });

  it("the caveat never claims an instrument recites the operator's figure", () => {
    // Whether an executed instrument carries the announced number is a per-instrument fact the
    // standing gate cannot see; Troy-Piqua's register says none of its seven instruments does.
    for (const slug of ["lima", "troy-piqua", "sidney"]) {
      expect(studyChapterModel("fiscal", slug).caveats.join(" "), slug).not.toMatch(/as a recital/);
    }
  });

  it("the caveat never claims the agreement the verdict said is missing", () => {
    for (const slug of ["wilmington", "springfield", "sandusky", "bowling-green", "fort-wayne", "urbana"]) {
      expect(studyChapterModel("fiscal", slug).caveats.join(" "), slug).not.toMatch(/ARE on the record/);
    }
  });
});

describe("study verdicts — defiance (a paper mill and no campus: the study still exists)", () => {
  it.each([
    ["method", "data"],
    // A mill is on the record under its own permit, so "no disclosed project" (a gap) would be
    // false. The chapter is a Watch that names the mill (#2418).
    ["project", "na"],
    ["water-supply", "na"], // project-dependent ⇒ watch state, not a scolding gap
    ["discharge", "partial"], // the receiving water's existing burden is real content
    ["heat", "na"],
    ["groundwater", "na"],
    ["stormwater", "na"],
    ["air", "na"],
    ["labor", "data"], // the backdrop floor is the proof the study isn't a gap generator
    ["power", "partial"], // the chain stands on its own; no campus share is fabricated
    ["fiscal", "na"],
    ["balance", "na"],
    ["missing", "data"],
  ] as const)("%s → %s", (id, expected) => {
    expect(statusOf(id, "defiance")).toBe(expected);
  });

  it("power renders the place's chain with no fabricated campus share", () => {
    const m = studyChapterModel("power", "defiance");
    expect(m.stats.find((s) => s.label === "Serving utility")).toBeTruthy();
    expect(m.stats.find((s) => s.label.startsWith("Campus share"))).toBeUndefined();
    expect(m.gaps).toEqual([]); // no facility ⇒ no instrument ask either
  });

  it("names the mill in every Watch, and sizes nothing from it", () => {
    expect(resolveStudyFacility("defiance")).toBeNull();
    const { status, reasons } = chapterAvailability(studyChapter("project"), "defiance");
    expect(status).toBe("na");
    expect(reasons).toEqual([
      "First Quality Tissue Midwest is a paper mill. This chapter uses a data-center model that does not apply to this facility. See the facility record for documented activity.",
    ]);
    for (const id of ["water-supply", "heat", "air", "fiscal"]) {
      expect(chapterAvailability(studyChapter(id), "defiance").reasons).toEqual(reasons);
      expect(studyChapterModel(id, "defiance").stats).toEqual([]);
    }
  });
});

describe("stormwater — the campus floodplain finding (#2373)", () => {
  // Three committed cases: West Union's parcels intersect a Special Flood Hazard Area, Urbana's
  // touch none within 50 m, and WPAFB has a facility but no committed finding at all. The
  // composer runs through `chapterAvailability` (the TS derivation the parity gate referees).
  it("an SFHA parcel intersection rides as a cited caveat on a baseline-only partial", () => {
    const { status, reasons } = chapterAvailability(studyChapter("stormwater"), "west-union");
    expect(status).toBe("partial");
    expect(reasons).toEqual(["baseline context only — the project-side record has not been produced"]);
    const m = studyChapterModel("stormwater", "west-union");
    expect(m.stats).toEqual([]); // reference-register context: a caveat, never a stat
    expect(m.caveats[0]).toMatch(
      /recorded campus parcels intersect the FEMA Special Flood Hazard Area \(Zone /,
    );
    expect(m.caveats[0]).toMatch(/parcel overlay, not a building footprint/);
    expect(m.caveats[0]).toContain("data/reference/hydrology/west-union/campus-floodzone.yaml");
  });

  it("a clean parcel screen is stated as one, never as an intersection", () => {
    expect(statusOf("stormwater", "urbana")).toBe("partial");
    const caveat = studyChapterModel("stormwater", "urbana").caveats[0];
    expect(caveat).toMatch(/intersect no FEMA Special Flood Hazard Area, and none lies within 50 m/);
    expect(caveat).toContain("data/reference/hydrology/urbana/campus-floodzone.yaml");
  });

  it("a site with no committed finding is unchanged — the designed gap, no caveat", () => {
    const m = studyChapterModel("stormwater", "wpafb");
    expect(m.status).toBe("gap");
    expect(m.caveats).toEqual([]);
  });

  it("the finding never demotes a screened chapter (lima keeps its data verdict)", () => {
    expect(statusOf("stormwater", "lima")).toBe("data");
    expect(studyChapterModel("stormwater", "lima").caveats[0]).toContain(
      "data/reference/hydrology/campus-floodzone.yaml",
    );
  });
});

describe("the curated gap→lead joins never drift off the board", () => {
  // The curation's ONE owner is the Python projector (#1804), which refuses a dangling
  // join at export — this pins the SHIPPED rows to the committed board from the consumer
  // side, so a hand-edited bundle can't smuggle one past either.
  it("every shipped lead id names a real chapter and a real lead in lima's committed feed", () => {
    const rows = loadFeed<ImpactStudyFeedRow[]>(IMPACT_STUDY_FEED, "lima");
    const known = new Set(loadFeed<{ id: string }[]>("leads", "lima").map((l) => l.id));
    const joined = rows.filter((r) => (r.lead_ids?.length ?? 0) > 0);
    expect(joined.length).toBeGreaterThan(0); // lima curates 8 chapters — never silently empty
    for (const row of joined) {
      expect(() => studyChapter(row.chapter)).not.toThrow();
      for (const id of row.lead_ids ?? []) {
        expect(known.has(id), `lima/${row.chapter}: lead "${id}" is not on the board`).toBe(true);
      }
    }
    // `studyGapLeads` is the thin reader of those rows (the annex's residual-asks register).
    expect(studyGapLeads("lima", "fiscal")).toEqual(["PRR-04", "GH-35"]);
    expect(studyGapLeads("findlay", "fiscal")).toEqual([]);
  });

  it("a chapter's rendered gaps carry the curated joins (van-wert fiscal → the CRA agreement)", () => {
    // Lima's fiscal chapter left `gap` when its incentive register landed, and a `partial`
    // chapter composes no chapter-level gap panel; Van Wert's instrument does not exist yet.
    const m = studyChapterModel("fiscal", "van-wert");
    expect(m.gaps[0]?.leadIds).toEqual(["DEVELOPMENT-AGREEMENT"]);
    // Uncurated sites keep clean panels — never a borrowed or fuzzy-matched join.
    const u = studyChapterModel("fiscal", "findlay");
    expect(u.gaps[0]?.leadIds ?? []).toEqual([]);
  });
});

describe("studyToc / studyStatusSummary — the cover strip's model", () => {
  it("groups every chapter under its part with a verdict and an href", () => {
    const toc = studyToc("lima");
    expect(toc.map((p) => p.part.id)).toEqual(["project", "environment", "economy", "annex"]);
    const flat = toc.flatMap((p) => p.chapters);
    expect(flat.length).toBe(STUDY_CHAPTERS.length);
    for (const ch of flat) {
      expect(ch.href).toContain("/study/");
      expect(["data", "partial", "gap", "na"]).toContain(ch.status);
    }
  });

  it("counts distinct linked leads and the remaining local questions once", () => {
    const { rows, openQuestions, summary } = studyInventory("lima");
    const ids = new Set(
      rows.flatMap((row) => [...row.leadIds, ...row.gaps.flatMap((gap) => gap.leadIds ?? [])]),
    );
    expect(ids.size).toBeGreaterThan(0);
    for (const q of openQuestions) {
      expect(ids.has(q.id)).toBe(false);
      if (q.origin === "hypothesis") expect(q.id.endsWith(":lima")).toBe(true);
      ids.add(q.id);
    }
    expect(summary).toContain(`${ids.size} open question`);
  });

  it("summarizes verdict counts for the home cards", () => {
    const lima = studyStatusSummary("lima");
    expect(lima.total).toBe(STUDY_CHAPTERS.length);
    expect(lima.data + lima.partial + lima.gap + lima.na).toBe(lima.total);
    expect(lima.data).toBeGreaterThan(lima.gap); // the reference build reads data-dominant
    const defiance = studyStatusSummary("defiance");
    expect(defiance.na).toBeGreaterThan(0); // watch states, not scolding gaps
  });
});

describe("studyCoverSummary — the cover's fallback standfirst", () => {
  it("restates the verdicts: one line per verdict in use, every chapter named once", () => {
    const toc = studyToc("urbana");
    const lines = studyCoverSummary(toc);
    const flat = toc.flatMap((p) => p.chapters);
    // every chapter appears under exactly its own verdict — nothing added, nothing dropped
    expect(lines.flatMap((l) => l.chapters.map((c) => c.def.id)).sort()).toEqual(
      flat.map((c) => c.def.id).sort(),
    );
    for (const line of lines) {
      expect(line.chapters.length).toBeGreaterThan(0);
      for (const ch of line.chapters) expect(ch.status).toBe(line.status);
      expect(line.text).toContain(String(line.chapters.length));
    }
    expect(new Set(lines.map((l) => l.status)).size).toBe(lines.length);
  });

  it("omits a verdict no chapter carries", () => {
    const lines = studyCoverSummary(studyToc("defiance"));
    const used = new Set(studyToc("defiance").flatMap((p) => p.chapters.map((c) => c.status)));
    expect(lines.map((l) => l.status).sort()).toEqual([...used].sort());
  });
});

describe("studyCoverLocalLine — the cover's line on local assessments", () => {
  it("lists exactly the modules the contents list, and nothing for a site with none", () => {
    const toc = studyToc("lima");
    const line = studyCoverLocalLine(toc);
    expect(line?.modules).toEqual(toc.flatMap((p) => p.chapters.flatMap((c) => c.modules)));
    expect(line?.modules.map((m) => m.id)).toEqual(["reservoir-drawdown"]);
    expect(line?.text).toContain("1 assessment applies");
    // silence, never "none apply here"
    expect(studyCoverLocalLine(studyToc("findlay"))).toBeNull();
  });
});

describe("studyPreview — a not-yet-promoted site's study, from the shipped rows only", () => {
  it("reads defiance's shipped verdicts: the same counts the cover would show", () => {
    const preview = studyPreview("defiance");
    expect(preview).not.toBeNull();
    expect(preview?.summary).toEqual(studyStatusSummary("defiance"));
    expect(preview?.toc.flatMap((p) => p.chapters)).toHaveLength(STUDY_CHAPTERS.length);
    expect(preview?.hasFacility).toBe(false);
    // Not a campus, and not nothing: the landing page names what is on the record.
    expect(preview?.otherFacility).toEqual({
      name: "First Quality Tissue Midwest",
      label: "a paper mill",
      wastewater: "The facility holds discharge permit OH0151754.",
    });
    expect(studyPreview("wpafb")?.otherFacility ?? null).toBeNull();
  });

  it("shows Jeffersonville's battery facility and both wastewater permits on the tracking page", () => {
    const facility = studyPreview("jeffersonville")?.otherFacility;
    expect(facility?.name).toBe("L-H Battery Company");
    expect(facility?.label).toBe("a battery manufacturer");
    expect(facility?.wastewater).toContain("indirect discharge permit 4DP00034*AP");
    expect(facility?.wastewater).toContain("treatment plant holds discharge permit 4PH00007");
  });

  it("agrees with the shipped feed chapter by chapter, for every non-selectable bundle", () => {
    for (const slug of ["defiance", "canton", "west-union", "piketon", "johnstown"]) {
      const rows = loadFeed<ImpactStudyFeedRow[]>(IMPACT_STUDY_FEED, slug);
      const chapters = studyPreview(slug)?.toc.flatMap((p) => p.chapters) ?? [];
      expect(chapters.length, slug).toBe(STUDY_CHAPTERS.length);
      for (const ch of chapters) {
        const shipped = rows.filter((r) => r.chapter === ch.def.id).map((r) => r.model.status);
        expect(shipped, `${slug}/${ch.def.id}`).toContain(ch.status);
      }
    }
  });

  it("previews the campus beside a treatment plant using only its own chapters", () => {
    const [campus] = studyFacilities("canton");
    expect(campus.kind).toBe("data_center");
    const preview = studyPreview("canton");
    expect(preview?.otherFacility).toBeNull();
    expect(preview?.summary).toEqual(studyStatusSummary("canton", campus.key));
  });

  it("carries reasons in reader wording — no tracker reference reaches the landing page", () => {
    for (const slug of ["defiance", "west-union", "piketon", "youngstown"]) {
      for (const ch of studyPreview(slug)?.toc.flatMap((p) => p.chapters) ?? []) {
        for (const reason of ch.reasons) expect(reason, `${slug}/${ch.def.id}`).not.toMatch(/#\d{2,4}\b/);
      }
    }
  });

  it("never publishes a plant study, even by explicit key", () => {
    for (const slug of ["wapakoneta", "newark", "zanesville", "bucyrus", "logan"]) {
      const [plant] = loadFeed<FacilityItem[]>("facility", slug);
      expect(plant.kind).toBe("treatment_works");
      expect(studyPreview(slug)).toBeNull();
      expect(studyFacilities(slug)).toEqual([]);
      expect(studyHref(slug, "water-supply", plant.key)).toBe(`/network/${slug}`);
      expect(() => studyChapterModel("water-supply", slug, plant.key)).toThrow(/no study/);
    }
    expect(studyPreview("no-such-site")).toBeNull();
  });
});

describe("the impact-study feed seam — a shipped feed is preferred wholesale", () => {
  // A synthetic bundle whose ONLY content is an `impact-study` feed row: when a future Python
  // export ships per-chapter models, the frontend must render them instead of composing.
  let dir: string;

  beforeAll(() => {
    dir = mkdtempSync(join(tmpdir(), "study-seam-"));
    const slugDir = join(dir, "seamtest");
    mkdirSync(join(slugDir, "feeds"), { recursive: true });
    // A decoy row for ANOTHER facility rides first: the lookup must match the exact
    // (chapter, facility_key) pair — a null key never wildcards onto some campus's study.
    const decoy: ImpactStudyFeedRow = {
      chapter: "power",
      facility_key: "some-other-campus",
      model: {
        id: "power",
        facilityKey: "some-other-campus",
        status: "gap",
        statusReasons: ["the WRONG facility's row"],
        stats: [],
        gaps: [],
        caveats: [],
      },
    };
    const row: ImpactStudyFeedRow = {
      chapter: "power",
      facility_key: null,
      model: {
        id: "power",
        facilityKey: null,
        status: "data",
        statusReasons: ["from the shipped feed"],
        stats: [],
        gaps: [],
        caveats: [],
      },
    };
    writeFileSync(join(slugDir, "feeds", "impact-study.json"), JSON.stringify([decoy, row]));
    writeFileSync(
      join(slugDir, "manifest.json"),
      JSON.stringify({
        site: "seamtest",
        bundle_version: "0",
        contract_version: "2.0.0",
        generated_at: "2026-01-01T00:00:00Z",
        feed_count: 1,
        row_total: 2,
        feeds: [
          {
            name: "impact-study",
            path: "feeds/impact-study.json",
            media_type: "application/json",
            schema: "schemas/impact-study.schema.json",
            kind: "collection",
            count: 2,
          },
        ],
      }),
    );
    vi.stubEnv("WATERMARK_BUNDLE_DIR", dir);
  });

  afterAll(() => {
    vi.unstubAllEnvs();
    rmSync(dir, { recursive: true, force: true });
  });

  it("prefers the feed row over the TS composer", () => {
    const m = studyChapterModel("power", "seamtest");
    expect(m.statusReasons).toEqual(["from the shipped feed"]);
    expect(m.status).toBe("data");
  });

  it("voids the preview when a chapter has no shipped row — it never composes one", () => {
    // This bundle ships ONE chapter. `studyToc` would compose the other fourteen; a preview,
    // which no parity gate covers, shows nothing instead.
    expect(studyPreview("seamtest")).toBeNull();
  });
});

describe("a second campus reads its own row's grades (#1837)", () => {
  let dir: string;
  const base = {
    status: "confirmed",
    kind: "data_center",
    cooling_model: "unknown",
    cooling_model_source: "assumption",
    cooling_model_citation: "not disclosed",
  };
  const rows = [
    { ...base, key: "main", name: "Main", is_primary: true },
    {
      ...base,
      key: "estimated",
      name: "Estimated",
      is_primary: false,
      it_load_mw: 80,
      it_load_grounding: "screening",
      cooling_model: "closed_loop_dry",
      cooling_model_source: "document",
    },
    {
      ...base,
      key: "contracted",
      name: "Contracted",
      is_primary: false,
      it_load_mw: 80,
      it_load_grounding: "disclosure",
      makeup_mgd: 0.0126,
      makeup_citation: "City service agreement, Sec. 1.1",
    },
  ];

  beforeAll(() => {
    dir = mkdtempSync(join(tmpdir(), "study-siblings-"));
    mkdirSync(join(dir, "sibtest", "feeds"), { recursive: true });
    writeFileSync(join(dir, "sibtest", "feeds", "facility.json"), JSON.stringify(rows));
    writeFileSync(
      join(dir, "sibtest", "manifest.json"),
      JSON.stringify({
        site: "sibtest",
        bundle_version: "0",
        contract_version: "2.30.0",
        generated_at: "2026-01-01T00:00:00Z",
        feed_count: 1,
        row_total: rows.length,
        feeds: [
          {
            name: "facility",
            path: "feeds/facility.json",
            media_type: "application/json",
            schema: "schemas/facility.schema.json",
            kind: "collection",
            count: rows.length,
          },
        ],
      }),
    );
    vi.stubEnv("WATERMARK_BUNDLE_DIR", dir);
  });

  afterAll(() => {
    vi.unstubAllEnvs();
    rmSync(dir, { recursive: true, force: true });
  });

  it("never calls an estimated load filed because the cooling method is documented", () => {
    const m = composeStudyChapterModel("project", "sibtest", "estimated");
    expect(m.status).toBe("partial");
    expect(m.stats[0].source).toBe("screening estimate");
    expect(m.stats[1].evidence).toBe("verified");
    expect(composeStudyChapterModel("project", "sibtest", "contracted").stats[0].source).toBe(
      "filed disclosure",
    );
  });

  it("states the intake on the campus's own record instead of asking for it", () => {
    const m = composeStudyChapterModel("water-supply", "sibtest", "contracted");
    expect(m.status).toBe("partial");
    expect(m.stats).toMatchObject([
      { value: "0.013", unit: "MGD", evidence: "verified", source: "City service agreement, Sec. 1.1" },
    ]);
    expect(m.gaps.map((g) => g.missingRecord)).toEqual([
      "a record of how this project rejects heat; the record states how much water it takes in, not the cooling method.",
    ]);
    expect(composeStudyChapterModel("water-supply", "sibtest", "estimated").status).toBe("gap");
  });
});

describe("statDecimals — one decimal at or above 1, two significant figures below (#1995/#1267)", () => {
  // Must stay identical to `_stat_decimals` in watermark/site/impact_study.py; the parity
  // suite pins the two derivations equal over every committed bundle.
  it("keeps one decimal at or above 1", () => {
    expect(statDecimals(24.0)).toBe(1);
    expect(statDecimals(1.0)).toBe(1);
    expect(statDecimals(6.19)).toBe(1); // Van Wert's design discharge
  });

  it("keeps two significant figures below 1, where a design low flow lives (#1267)", () => {
    // The rule used to be "one decimal unless the value rounds to zero", which caught Sidney's
    // 0.0146 but not a value that merely SHIFTED. Van Wert's Town Creek 7Q10 is 0.16 cfs and
    // published as "0.2" — off by 25% on the denominator its whole effluent-dominance finding
    // rests on. Findlay's 0.21 had the same shift.
    expect(statDecimals(0.16)).toBe(2); // Van Wert — the case that forced the widening
    expect(statDecimals(0.21)).toBe(2); // Findlay
    expect(statDecimals(0.2)).toBe(2);
    // Two SIGNIFICANT FIGURES, not two decimals: the count tracks the leading zeros, so a value
    // an order of magnitude smaller gets an order of magnitude more places ("0.050").
    expect(statDecimals(0.05)).toBe(3);
  });

  it("does not disturb a real zero, or a non-number", () => {
    expect(statDecimals(0)).toBe(1);
    expect(statDecimals(null)).toBe(1);
    expect(statDecimals(undefined)).toBe(1);
    expect(statDecimals(Number.NaN)).toBe(1);
  });

  it("keeps two significant figures for a value that would vanish", () => {
    // Sidney's contracted cooling draw: 0.0146 cfs read "0 cfs" at one decimal, which a reader
    // takes as no draw at all rather than as a very small one.
    expect(statDecimals(0.0146)).toBe(3);
    expect(statDecimals(-0.0146)).toBe(3);
    expect(statDecimals(0.00061)).toBe(5);
  });
});

describe("the air chapter is `data` only on a dispersion run", () => {
  const NOT_RUN = "the dispersion engine has not been run — no concentration is published";

  it("a row is a run only when it is available and holds a screen", () => {
    expect(hasDispersionRun([])).toBe(false);
    expect(hasDispersionRun([{ available: false, screens: [] }])).toBe(false);
    expect(hasDispersionRun([{ available: true, screens: [] }])).toBe(false);
    expect(hasDispersionRun([{ available: false, screens: [{}] }])).toBe(false);
    expect(
      hasDispersionRun([
        { available: false, screens: [] },
        { available: true, screens: [{}] },
      ]),
    ).toBe(true);
  });

  // Both sites carry a committed run. The chapter follows the feed, whichever state it is in:
  // a run that goes stale (a permit correction made on a machine with no engine) empties the
  // screens, and the chapter must then say why it is partial.
  it.each(["lima", "portsmouth"])("%s is `data` exactly while its committed run is published", (slug) => {
    const ran = hasDispersionRun(loadFeed<DispersionRow[]>("air-dispersion", slug));
    const m = studyChapterModel("air", slug);
    expect(m.status).toBe(ran ? "data" : "partial");
    // A published run leaves nothing to explain; an unpublished one names what IS on the record.
    expect(dispersionNotRun(slug)).toEqual(
      ran
        ? []
        : [
            `the permit-basis emissions inventory and the dispersion model deck are on the record, but ${NOT_RUN}`,
          ],
    );
    expect(m.statusReasons).toEqual(dispersionNotRun(slug));
  });

  // The rule is written twice (here and in `impact_study.py` `dispersion_flags`); this fixture
  // is the referee, read by both suites. Its one-stale-one-current case is the one no committed
  // bundle holds: a current CO run must not leave the chapter `data` while NOx is withheld.
  it.each(AIR_FLAG_CASES.cases)("air flags: $name", ({ rows, has_inventory, flags }) => {
    expect(dispersionFlags(rows as DispersionRow[], has_inventory)).toEqual(flags);
  });

  it("one stale pollutant makes the chapter partial and names it", () => {
    const mixed = AIR_FLAG_CASES.cases.find((c) => c.name === "NOx stale, CO current");
    const flags = dispersionFlags(mixed?.rows as DispersionRow[], true);
    expect(flags).not.toEqual([]);
    expect(flags[0]).toContain("the NOx run is stale");
    expect(hasDispersionRun(mixed?.rows as DispersionRow[])).toBe(true); // which is why "any row" was wrong
  });

  it("a site with no dispersion feed names the deck alone if asked, and stays a gap", () => {
    expect(dispersionNotRun("sandusky")).toEqual([
      `the dispersion model deck is on the record, but ${NOT_RUN}`,
    ]);
    expect(studyChapterModel("air", "sandusky").status).toBe("gap"); // the probe is never reached
  });
});

describe("the air gap says which record is held (#1998)", () => {
  const FINAL = "the final air permit naming the generator fleet is already on the record.";
  const DRAFT = "a DRAFT air permit naming the generator fleet is already on the record";
  const NOTHING = "an air-permit application for this project's backup generators — none is on the record.";

  // Portsmouth left this list when its permit was wired: its chapter is `partial` (above), not a gap.
  it.each([
    ["sandusky", FINAL],
    ["fort-wayne", FINAL], // IDEM Title V, not Ohio EPA
    ["springfield", FINAL],
    ["sidney", DRAFT],
    ["bowling-green", NOTHING], // the issued permit on record is another emitter's
    ["findlay", NOTHING],
  ])("%s", (slug, expected) => {
    const m = studyChapterModel("air", slug);
    expect(m.status).toBe("gap");
    expect(m.gaps[0]?.missingRecord).toContain(expected);
  });
});
