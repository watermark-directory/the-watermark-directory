import { describe, expect, it } from "vitest";
import { hasFeed, manifestOrNull } from "./bundle";
import { SITES } from "./sites";
import {
  IMPACT_STUDY_FEED,
  localAssessmentIndex,
  type ChapterStatus,
  resolveStudyFacility,
  STUDY_CHAPTERS,
  studyChapterModel,
  studyModules,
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
    expect(row?.modules[0]?.href).toMatch(/\/study\/water-supply#local-reservoir-drawdown$/);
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
        expect(s.href).toMatch(new RegExp(`/study/${c.chapter}#local-${c.id}$`));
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
