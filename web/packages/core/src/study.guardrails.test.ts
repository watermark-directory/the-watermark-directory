import { describe, expect, it } from "vitest";
import { hasFeed, loadFeed, manifestOrNull } from "./bundle";
import { SITES } from "./sites";
import {
  IMPACT_STUDY_FEED,
  type ImpactStudyFeedRow,
  statedWatchReason,
  localAssessmentIndex,
  type ChapterStatus,
  readerChapterModel,
  resolveStudyFacility,
  STUDY_CHAPTERS,
  studyBaseline,
  studyChapterModel,
  studyModules,
  studySiblings,
  studyStatusSummary,
  studyToc,
} from "./study";

/**
 * Study guardrails over EVERY committed bundle (the `stories.guardrails` pattern) — the
 * study must derive a coherent model for any site whose bundle is committed, not just the
 * three fixtures the unit tests pin. A bundle regen that breaks a feed shape,
 * a def whose gap copy drifts off the panel grammar, or a model that stops being plain
 * JSON (the future `impact-study` feed contract) fails HERE, before it ships.
 */
const bundled = SITES.map((s) => s.slug).filter((slug) => manifestOrNull(slug) !== null);
const STATUSES: readonly ChapterStatus[] = ["data", "partial", "gap", "na"];

describe(`study guardrails — every committed bundle (${bundled.length} sites)`, () => {
  it("finds a real cohort to guard (the committed fixtures exist)", () => {
    expect(bundled.length).toBeGreaterThanOrEqual(3);
    for (const slug of ["lima", "fort-wayne", "urbana"]) expect(bundled).toContain(slug);
  });

  it.each(bundled)("%s — every chapter derives a coherent, serializable model", (slug) => {
    const facility = resolveStudyFacility(slug);
    for (const def of STUDY_CHAPTERS) {
      const m = studyChapterModel(def.id, slug);
      expect(m.id).toBe(def.id);
      expect(STATUSES).toContain(m.status);

      // `na` is the watch state — it exists ONLY for a site with no disclosed project,
      // and it never carries stats or gap panels (nothing is screened, nothing scolds).
      if (m.status === "na") {
        expect(facility).toBeNull();
        expect(m.stats).toEqual([]);
        expect(m.gaps).toEqual([]);
      }

      // A gap-status chapter always renders at least its chapter-level finding.
      if (m.status === "gap") expect(m.gaps.length).toBeGreaterThan(0);

      // The gap grammar: every panel completes "Computing it requires ___" — a def whose
      // copy drifts back to a full sentence ("no X exists…") re-breaks the panel (PR3).
      for (const g of m.gaps) {
        expect(g.wouldScreen.length).toBeGreaterThan(0);
        expect(g.missingRecord.length).toBeGreaterThan(0);
        expect(g.missingRecord, `${slug}/${def.id}: gap copy must be a noun phrase`).not.toMatch(/^no /i);
      }

      // Every stat wears a real evidence tag (the FigureStat contract).
      for (const s of m.stats) {
        expect(["verified", "inference", "open"]).toContain(s.evidence);
        expect(s.label.length).toBeGreaterThan(0);
        expect(s.value.length).toBeGreaterThan(0);
      }

      // Plain JSON — the model IS the future `impact-study` feed row shape; a def that
      // sneaks a function or undefined-holed object in breaks the seam.
      expect(JSON.parse(JSON.stringify(m))).toEqual(m);
    }
  });

  // A second campus (#1837): the site-level screens describe the primary, so none may reach it.
  it("a second campus's study answers for itself and carries nothing sized for the primary", () => {
    const pairs = bundled.flatMap((slug) => studySiblings(slug).map((f) => [slug, f.key] as const));
    // Stuart and Killen, West Union's retired stations, are on the record and get no study.
    expect(pairs.sort()).toEqual([
      ["canton", "midwest-digital-gateway"],
      ["coshocton", "aligned-cmh-02"],
      ["hamilton-middletown", "project-mila"],
      ["johnstown", "cologix-johnstown"],
      ["piketon", "ports-pike"],
      ["wilmington", "ardent-tac-corridor"],
    ]);
    for (const [slug, key] of pairs) {
      const labels = STUDY_CHAPTERS.flatMap((def) => {
        const m = studyChapterModel(def.id, slug, key);
        const where = `${slug}/${key}/${def.id}`;
        expect(m.facilityKey, where).toBe(key);
        expect(m.status, where).not.toBe("na");
        if (m.status === "gap") expect(m.gaps.length, where).toBeGreaterThan(0);
        for (const g of m.gaps) {
          expect(g.missingRecord, `${where}: gap copy must be a noun phrase`).not.toMatch(/^no /i);
          // The curated leads were reviewed against the main project.
          expect(g.leadIds ?? [], where).toEqual([]);
        }
        expect(studyModules(slug, def.id, key), where).toEqual([]);
        return m.stats.map((s) => s.label);
      });
      const expected = ["Cooling", "County employment", "County-benchmark utility"];
      if (["wilmington", "piketon"].includes(slug)) expected.push("Legislative instruments");
      if (slug !== "wilmington") expected.push("IT load");
      expect(labels.sort(), slug).toEqual(expected.sort());
      if (slug === "piketon") {
        expect(studyChapterModel("project", slug, key).stats[0]).toMatchObject({
          value: "8000",
          evidence: "verified",
          basis: "grounded",
        });
      }
      expect(studyStatusSummary(slug, key).total).toBe(STUDY_CHAPTERS.length);
      for (const ch of studyToc(slug, key).flatMap((p) => p.chapters)) {
        expect(ch.href).toBe(`/network/${slug}/study/f/${key}/#${ch.def.id}`);
      }
    }
  });

  it("refuses to compose a study for a facility that has none", () => {
    expect(() => studyChapterModel("water-supply", "west-union", "killen-station")).toThrow(/no study/);
    // The primary's own key is the site's study, not a second one.
    const key = resolveStudyFacility("wilmington")?.key;
    expect(studyChapterModel("power", "wilmington", key)).toEqual(studyChapterModel("power", "wilmington"));
  });

  // Local assessments (`watermark.site.study_modules`) — the same grammar as a chapter, plus
  // the one thing a chapter does not have: the cited record that puts the question HERE.
  it.each(bundled)("%s — every local assessment is triggered, coherent, and serializable", (slug) => {
    for (const def of STUDY_CHAPTERS) {
      const host = studyChapterModel(def.id, slug);
      const modules = studyModules(slug, def.id);
      // A watch-state host screens nothing, so it hosts nothing.
      if (host.status === "na") expect(modules).toEqual([]);
      for (const m of modules) {
        const where = `${slug}/${def.id}/${m.id}`;
        // No `na`: a module that does not apply is absent, never a placeholder.
        expect(["data", "partial", "gap"], where).toContain(m.status);
        expect(m.title.length, where).toBeGreaterThan(0);
        expect(m.trigger.basis.length, where).toBeGreaterThan(0);
        expect(m.trigger.sources.length, `${where}: an uncited trigger`).toBeGreaterThan(0);
        if (m.status === "gap") {
          expect(m.gaps.length, where).toBeGreaterThan(0);
          expect(m.stats, where).toEqual([]);
        }
        if (m.status === "partial") expect(m.statusReasons.length, where).toBeGreaterThan(0);
        for (const g of m.gaps) {
          expect(g.wouldScreen.length).toBeGreaterThan(0);
          expect(g.missingRecord, `${where}: gap copy must be a noun phrase`).not.toMatch(/^no /i);
        }
        for (const s of m.stats) {
          expect(["verified", "inference", "open"]).toContain(s.evidence);
          expect(s.value.length).toBeGreaterThan(0);
        }
        expect(JSON.parse(JSON.stringify(m))).toEqual(m);
      }
    }
  });

  it("a Watch names a facility only where one is on the record and is not sized", () => {
    const expected = new Map([
      ["defiance", "a paper mill"],
      ["jeffersonville", "a battery manufacturer"],
      ["lordstown", "a steam electric generating station"],
    ]);
    for (const slug of bundled) {
      if (manifestOrNull(slug)?.facility?.primary_kind === "treatment_works") {
        expected.set(slug, "a municipal wastewater treatment plant");
      }
    }
    const named: string[] = [];
    for (const slug of bundled) {
      for (const def of STUDY_CHAPTERS) {
        const m = studyChapterModel(def.id, slug);
        const reason = statedWatchReason(m);
        expect(statedWatchReason(readerChapterModel(m)) !== undefined, `${slug}/${def.id}`).toBe(
          reason !== undefined,
        );
        if (reason === undefined) continue;
        named.push(slug);
        expect(reason, `${slug}/${def.id}`).toContain(`is ${expected.get(slug)}.`);
      }
    }
    expect(new Set(named)).toEqual(new Set(bundled.filter((slug) => expected.has(slug))));
    const ended = "The project was rejected: Council vote, 2026-01-12. There is no load to compute.";
    const watch = {
      id: "air",
      facilityKey: null,
      status: "na" as const,
      statusReasons: [ended],
      stats: [],
      gaps: [],
      caveats: [],
    };
    expect(statedWatchReason(watch)).toBe(ended);
    expect(statedWatchReason({ ...watch, status: "gap" })).toBeUndefined();
  });

  // Place baselines (`watermark.site.study_baseline`, #2419) — what a chapter says about the
  // place itself. Composed in Python only, so this sweep is the frontend's whole check on them.
  it.each(bundled)("%s — every place baseline is cited, coherent, and beside the verdict", (slug) => {
    const rows = hasFeed(IMPACT_STUDY_FEED, slug)
      ? loadFeed<ImpactStudyFeedRow[]>(IMPACT_STUDY_FEED, slug)
      : [];
    for (const def of STUDY_CHAPTERS) {
      const where = `${slug}/${def.id}`;
      const b = studyBaseline(slug, def.id);
      const shipped = rows.find((r) => r.chapter === def.id)?.baseline ?? null;
      // The reader invents nothing and drops nothing: a block exactly where the row ships one.
      expect(b === null, where).toBe(shipped === null);
      if (!b) continue;

      // No `na`: a chapter with no baseline defined ships no block.
      expect(["data", "partial", "gap"], where).toContain(b.status);
      expect(b.title.length, where).toBeGreaterThan(0);
      expect(b.dek.length, where).toBeGreaterThan(0);
      if (b.status === "gap") {
        // A thin record is the absence of figures, stated in the gap grammar.
        expect(b.stats, where).toEqual([]);
        expect(b.table ?? null, where).toBeNull();
        expect(b.gaps.length, where).toBeGreaterThan(0);
      } else {
        expect(b.stats.length, where).toBeGreaterThan(0);
        expect(b.sources.length, `${where}: an uncited baseline`).toBeGreaterThan(0);
      }
      if (b.status === "partial") expect(b.statusReasons.length, where).toBeGreaterThan(0);
      for (const g of b.gaps) {
        expect(g.wouldScreen.length, where).toBeGreaterThan(0);
        expect(g.missingRecord, `${where}: gap copy must be a noun phrase`).not.toMatch(/^no /i);
      }
      for (const s of b.stats) {
        expect(["verified", "inference", "open"], where).toContain(s.evidence);
        expect(s.label.length, where).toBeGreaterThan(0);
        expect(s.value.length, where).toBeGreaterThan(0);
      }
      if (b.table) {
        expect(b.table.rows.length, where).toBeGreaterThan(0);
        for (const row of b.table.rows) expect(row.length, where).toBe(b.table.columns.length);
      }
      expect(JSON.parse(JSON.stringify(b))).toEqual(b);

      // Beside the verdict, never in it: a Watch row still carries nothing of its own, so a
      // baseline cannot be what makes a chapter count as answered.
      const m = studyChapterModel(def.id, slug);
      if (m.status === "na") {
        expect(m.stats, where).toEqual([]);
        expect(m.gaps, where).toEqual([]);
      }
    }
  });

  it("a place with no disclosed project still answers for its air shed", () => {
    // The point of #2419, read off the real cohort: where the project screen is a Watch, the
    // chapter is no longer silent about the place.
    const watching = bundled.filter(
      (slug) => resolveStudyFacility(slug) === null && studyChapterModel("air", slug).status === "na",
    );
    expect(watching.length).toBeGreaterThan(0);
    const answered = watching.filter((slug) => {
      const b = studyBaseline(slug, "air");
      return b !== null && b.status !== "gap";
    });
    // Every one of them carries a block, figures or a stated gap, and most carry figures.
    for (const slug of watching) expect(studyBaseline(slug, "air"), slug).not.toBeNull();
    expect(answered.length).toBeGreaterThan(watching.length / 2);
    // And a site WITH a project shows the same baseline under its screen.
    expect(studyBaseline("lima", "air")?.status).toBe("partial");
  });

  it("the water-supply baseline reads a county's register only where it is that county's", () => {
    // Every site carries the block: figures where the county's register is committed, a
    // stated gap where it is not.
    for (const slug of bundled) expect(studyBaseline(slug, "water-supply"), slug).not.toBeNull();
    for (const slug of ["lima", "urbana", "bowling-green"]) {
      const b = studyBaseline(slug, "water-supply");
      expect(b?.status, slug).toBe("partial");
      expect(b?.table?.rows.length, slug).toBeGreaterThan(0);
    }
    // Fort Wayne is in Allen County, INDIANA. Ohio's Allen County register is Lima's, and the
    // two county names resolve to one file. Fort Wayne must read a gap, never Lima's water.
    const fortWayne = studyBaseline("fort-wayne", "water-supply");
    expect(fortWayne?.status).toBe("gap");
    expect(fortWayne?.stats).toEqual([]);
    expect(JSON.stringify(fortWayne)).not.toContain("LIMA");
  });

  it("the fiscal baseline counts a county's filed tax deals and prints no dollar figure", () => {
    for (const slug of bundled) {
      const b = studyBaseline(slug, "fiscal");
      expect(b, slug).not.toBeNull();
      expect(JSON.stringify(b), slug).not.toContain("$");
      if (b?.status === "gap") continue;
      // Three registers, three counts, in one order.
      expect(
        b?.stats.map((s) => s.unit),
        slug,
      ).toEqual(Array(3).fill("on the register"));
      expect(b?.table?.rows.length, slug).toBe(3);
    }
    // Allen County, Indiana is not Allen County, Ohio.
    expect(studyBaseline("lima", "fiscal")?.status).toBe("partial");
    expect(studyBaseline("fort-wayne", "fiscal")?.status).toBe("gap");
    // A county the pull covers and found nothing for reads zero, not a gap.
    expect(studyBaseline("west-union", "fiscal")?.stats.map((s) => s.value)).toEqual(["0", "0", "0"]);
  });

  it("the heat baseline reads published low flow at a site's own gages, or says which it lacks", () => {
    for (const slug of bundled) {
      const b = studyBaseline(slug, "heat");
      expect(b, slug).not.toBeNull();
      // Figures and a table of gages, or a stated gap. Never one without the other.
      expect(b?.status === "gap", slug).toBe(b?.table == null);
    }
    const lima = studyBaseline("lima", "heat");
    expect(lima?.status).toBe("partial");
    expect(lima?.table?.rows[0]?.[0]).toContain("04187100");
    // Indiana gages are outside the Ohio report; a placeholder is not a gage.
    expect(studyBaseline("fort-wayne", "heat")?.gaps[0]?.missingRecord).toContain("Ohio only");
    expect(studyBaseline("athens", "heat")?.gaps[0]?.missingRecord).toContain("a stream gage");
  });

  it("every place answers for its rain, and a missing storm table is said beside the figure", () => {
    for (const slug of bundled) {
      const b = studyBaseline(slug, "stormwater");
      // Rainfall is keyed by coordinate, so no site is left with a bare gap.
      expect(b?.status, slug).toBe("partial");
      expect(b?.stats.length, slug).toBeGreaterThan(0);
      // The storm table and the stated gap are two sides of one fact.
      expect(b?.table == null, slug).toBe((b?.gaps.length ?? 0) > 0);
    }
    expect(studyBaseline("fort-wayne", "stormwater")?.table).not.toBeNull();
  });

  it("the groundwater baseline reads a county's well logs only where they are that county's", () => {
    for (const slug of bundled) expect(studyBaseline(slug, "groundwater"), slug).not.toBeNull();
    for (const slug of ["lima", "sidney"]) {
      const b = studyBaseline(slug, "groundwater");
      expect(b?.status, slug).toBe("partial");
      // Counts restate the logs; a median across them is tagged as the inference it is.
      expect(b?.stats[0]?.evidence, slug).toBe("verified");
      for (const s of b?.stats.slice(1) ?? []) expect(s.evidence, `${slug}/${s.label}`).toBe("inference");
    }
    // Allen County, Indiana is not Allen County, Ohio.
    const fortWayne = studyBaseline("fort-wayne", "groundwater");
    expect(fortWayne?.status).toBe("gap");
    expect(fortWayne?.stats).toEqual([]);
  });

  it("local assessments appear only where their record does", () => {
    const hosting = new Map<string, string[]>();
    for (const slug of bundled) {
      for (const ch of studyToc(slug).flatMap((p) => p.chapters)) {
        for (const m of ch.modules) {
          hosting.set(`${ch.def.id}/${m.id}`, [...(hosting.get(`${ch.def.id}/${m.id}`) ?? []), slug]);
        }
      }
    }
    // One-site classes: the subject exists in exactly one place in the fleet.
    expect(hosting.get("water-supply/reservoir-drawdown")).toEqual(["lima"]);
    expect(hosting.get("water-supply/enclave-water-supply")).toEqual(["wpafb"]);
    expect(hosting.get("stormwater/waters-fill")).toEqual(["fort-wayne"]);
    expect(hosting.get("groundwater/groundwater-dependent-ecosystem")).toEqual(["urbana"]);
    expect([...hosting.keys()].sort()).toEqual([
      "groundwater/groundwater-dependent-ecosystem",
      "stormwater/waters-fill",
      "water-supply/enclave-water-supply",
      "water-supply/reservoir-drawdown",
    ]);
    const [row] = studyToc("lima")
      .flatMap((p) => p.chapters)
      .filter((ch) => ch.def.id === "water-supply");
    expect(row?.modules[0]?.href).toMatch(/\/study\/f\/[^/]+\/water-supply#local-reservoir-drawdown$/);
  });

  it("the network index of local assessments is the shipped rows, re-keyed by class", () => {
    const index = localAssessmentIndex(bundled);
    expect(index.studied).toBe(bundled.filter((s) => hasFeed(IMPACT_STUDY_FEED, s)).length);
    expect(index.classes.map((c) => [c.id, c.chapter, c.sites.map((s) => s.slug)])).toEqual([
      ["reservoir-drawdown", "water-supply", ["lima"]],
      ["enclave-water-supply", "water-supply", ["wpafb"]],
      ["groundwater-dependent-ecosystem", "groundwater", ["urbana"]],
      ["waters-fill", "stormwater", ["fort-wayne"]],
    ]);
    for (const c of index.classes) {
      for (const s of c.sites) {
        // The same module, status and anchor the site's own study page shows.
        const own = studyModules(s.slug, c.chapter).find((m) => m.id === c.id);
        expect(own?.status).toBe(s.status);
        expect(own?.title).toBe(c.title);
        expect(s.href).toMatch(new RegExp(`/study/f/[^/]+/${c.chapter}#local-${c.id}$`));
      }
    }
    // A site with no exported study is skipped, never counted as carrying none.
    expect(localAssessmentIndex(["no-such-site"])).toEqual({ classes: [], studied: 0 });
  });

  it.each(bundled)("%s — the verdict rollup accounts for every chapter", (slug) => {
    const s = studyStatusSummary(slug);
    expect(s.total).toBe(STUDY_CHAPTERS.length);
    expect(s.data + s.partial + s.gap + s.na).toBe(s.total);
    // A facility-less site watches instead of scolding; a facility site never watches.
    if (resolveStudyFacility(slug) === null) expect(s.na).toBeGreaterThan(0);
    else expect(s.na).toBe(0);
  });
});
