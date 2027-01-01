/**
 * The impact study — each site's primary artifact (epic: the missing impact study).
 *
 * Communities facing a data-center (or similar industrial-water-user) project never receive
 * the environmental + economic impact study that should precede abatements and rezonings. The
 * platform already computes the ingredients; this module assembles them into that study's
 * **data spine**: a fixed, site-generic chapter registry whose every chapter renders either
 * the screen the record supports or the gap **as a finding** — "a real impact study would
 * report X; the record needed to compute it has not been produced."
 *
 * Three disciplines govern this module:
 *
 *  - **The study never locks.** An absent feed is *content* (the absence register), so status
 *    derivation composes the same primitives readiness reads (`hasFeed` row counts,
 *    `coolingMethodUndisclosed`, `facilityLoadAvailable`) into a per-chapter *verdict*
 *    (`data | partial | gap | na`) — never into a `SectionLocked`. A facility-less site still
 *    has a study: its baseline chapters are real reported content and its project-dependent
 *    chapters read `na` (watch state), not `gap` — "no project ⇒ nothing to say" is exactly
 *    the framing this artifact exists to refute.
 *  - **Verdicts measure the record, not the lifecycle.** Row counts + content probes decide
 *    status; a facility's `investigation → live` clock changes framing copy only.
 *  - **A second campus never borrows the primary's figures** (#1837). Every function threads an
 *    optional `facilityKey`. The site-level feeds the chapters read describe the PRIMARY campus,
 *    so a sibling's chapters take their own path (`siblingChapter`): its facility row, facts
 *    about the place, and a stated gap for the rest. Its study is one page, at
 *    `/study/f/<facility-key>/`, with a chapter per anchor. The `f/` prefix means a chapter id
 *    and a facility key can never collide (and no chapter may ever take the id `f`).
 *
 * **The Python seam.** `StudyChapterModel` is plain JSON keyed by `(chapter, facility_key)` —
 * deliberately the shape of a future `impact-study` bundle feed. `studyChapterModel` prefers
 * that feed wholesale when a bundle ships it; today's TS composers (each a thin read over the
 * existing builders) are the fallback that the feed will replace row-for-row. Everything the
 * study's surfaces render (cover strip, chapter header, annex rollup) reads ONLY
 * `chapterAvailability` / `studyChapterModel`, never raw feeds — that is the seam.
 *
 * NOT client-safe (imports the node bundle loader) — pages render these plain objects.
 */
import { hasFeed, loadFeed, loadManifest, manifestOrNull } from "./bundle";
import {
  citeDataset,
  citedSourcesIn,
  citedSourcesInNote,
  citeGroups,
  type CitedGroup,
  type CitedSource,
} from "./cite";
import {
  campusToSize,
  facilityKind,
  isSecondaryFacility,
  facilityKindLabel,
  isEndedFacilityStatus,
  otherKindPrimary,
  wastewaterDescription,
  primaryFacility,
  siblingCampuses,
} from "./facility";
import { siteOpenQuestions, type OpenQuestionItem } from "./feeds";
import type {
  CampusFloodzoneFeed,
  CoolingModel,
  EconomicBaseline,
  FacilityItem,
  FiledTaxFigure,
  LocalIncentiveItem,
  ProvenancedValue,
  RecordItem,
  ScenarioResult,
} from "./feeds";
import { fmtMult, fmtRanged, round, statDecimals } from "./format";
import { buildDemandPressure, buildGridBackdrop } from "./gridBackdrop";
import { coolingMethodUndisclosed, facilityLoadAvailable } from "./readiness";
import { readerText } from "./readerText";
import { siteBase } from "./routes";
import { buildThermal } from "./thermal";
import type { FigureStatData } from "./viz";

// --- the study's shape -------------------------------------------------------------------

/** The study's four parts, in reading order. */
export type StudyPartId = "project" | "environment" | "economy" | "annex";

export interface StudyPart {
  id: StudyPartId;
  /** Front-matter numbering for the wayfinding line ("Part II · The environment"). */
  num: string;
  title: string;
  dek: string;
}

export const STUDY_PARTS: readonly StudyPart[] = [
  {
    id: "project",
    num: "I",
    title: "The project",
    dek: "What this study is, how it reads evidence, and the project on the record.",
  },
  {
    id: "environment",
    num: "II",
    title: "The environment",
    dek: "Water, heat, groundwater, runoff, and air — each screened where the record allows.",
  },
  {
    id: "economy",
    num: "III",
    title: "The economy",
    dek: "The labor baseline, the grid and its ratepayers, the fiscal trade, and the balance.",
  },
  {
    id: "annex",
    num: "IV",
    title: "What's missing",
    dek: "Every gap this study names, as one inventory — each with the record that would close it.",
  },
];

/**
 * A chapter's verdict — the study's status vocabulary (display labels live with the chip):
 *  - `data`    — every required ingredient is on the record; the screen renders.
 *  - `partial` — ingredients present but a probe brackets or withholds part of the read
 *                (undisclosed cooling, a screening-only load, a baseline-only context).
 *  - `gap`     — the record needed for the chapter's central question has not been produced:
 *                the chapter renders AS the finding, never as a lock.
 *  - `na`      — the chapter is project-dependent and no project is disclosed here yet
 *                (watch state — distinct from `gap` so the verdict strip doesn't scold a
 *                site with nothing to study).
 */
export type ChapterStatus = "data" | "partial" | "gap" | "na";

/** The cooling-archetype display labels (epic #1060) — the enum is keyed on mechanism, and
 *  "open loop / closed loop" are the industry's ambiguous names, shown only as parenthetical
 *  aliases. ONE copy, shared by the hydrology annex page and the study's water chapter. */
export const COOLING_MODEL_LABELS: Record<CoolingModel, string> = {
  off: "no cooling-water load",
  evaporative_tower: "evaporative cooling tower (“open loop”)",
  once_through: "once-through surface water (“open once-through”)",
  dry_air: "dry air cooling",
  closed_loop_dry: "closed-loop dry / air-cooled (“closed loop”)",
  hybrid_adiabatic: "hybrid dry + seasonal adiabatic assist",
  unknown: "undisclosed cooling method",
};

/** Display copy for each verdict — the status chip and the cover's verdict strip read this
 *  (one vocabulary, so the strip and the chapter header can never disagree). The chip colors
 *  live with the component; these are the words. */
export const STUDY_STATUS_META: Record<ChapterStatus, { label: string; gloss: string }> = {
  data: { label: "On the record", gloss: "every required ingredient is committed and cited" },
  partial: {
    label: "Partial",
    gloss: "on the record in part — a probe brackets or withholds the rest",
  },
  gap: { label: "Gap", gloss: "the record needed to compute this chapter has not been produced" },
  na: { label: "Watch", gloss: "computed the day a project is on the record here" },
};

/** A gap rendered as a FINDING (the absence register) — the fixed three-line grammar the
 *  gap panel renders: the requirement, the absence, the ask. Always `[open]`; never counted,
 *  summed, or ranked into a score (a "gap index" would be a fabricated metric over absences). */
export interface StudyGapFinding {
  /** Line 1 — "A real impact study would report ___." About the study, never an accusation. */
  wouldScreen: string;
  /** Line 2 — the specific record that has not been produced. */
  missingRecord: string;
  /** Line 3 — who could produce it (a public body, the operator, a filing). */
  producer?: string;
  /** Curated `LeadItem.id`s this gap corresponds to (PR5) — the SAME ask as the leads board,
   *  never a fuzzy keyword match (misattributing a gap is an evidentiary-discipline violation). */
  leadIds?: string[];
}

/** A cross-link into the existing environment/economy/reports tree — "the data behind this
 *  chapter". Site-relative path (prefix with the site root at render). */
export interface StudyReference {
  label: string;
  path: string;
  /** Only offer the link when the site's bundle carries this feed (no doors onto locks). */
  requiresFeed?: string;
}

export interface StudyChapterDef {
  /** URL slug under `/study/f/<key>/` — a closed namespace (`f` is reserved, see the header). */
  id: string;
  part: StudyPartId;
  title: string;
  dek: string;
  /** Feeds whose presence (>0 manifest rows) makes the chapter renderable as data. */
  requiredFeeds: readonly string[];
  /** When true, the required feeds are alternatives — any ONE lifts the chapter out of gap
   *  (groundwater's two screens), instead of all being co-required. */
  anyRequired?: boolean;
  /** Feeds that enrich, or stand in as baseline context when the required set is absent
   *  (present optional + absent required ⇒ `partial`, the baseline register). */
  optionalFeeds?: readonly string[];
  /** The chapter-level gap framing when the record is absent. */
  gap: StudyGapFinding;
  /** Reference-annex links (rendered in the chapter footer, feed-guarded). */
  references: readonly StudyReference[];
  /**
   * The record groups this chapter's screen reads (#1885) — the "the record behind this chapter"
   * band. Declared as the contractor-agnostic group ids (`RECORD_GROUP_LABELS`), which are
   * site-generic: `citeGroups` resolves each against the site's OWN records feed and drops the
   * ones it has no rows in, so a chapter offers a peer the groups that peer actually holds and
   * never a door onto an empty index. Never a per-site rel — those are derived (below) or
   * authored in the site's own MDX note.
   */
  recordGroups?: readonly string[];
  /**
   * Published reference datasets the chapter's screen rests on (#1885) — slugs in `REFERENCE`,
   * guarded per site by `scopedReference`. This is where a connector-grounded `[verified]` figure
   * gets its destination: the labor baseline is BLS QCEW, the grid backdrop is EIA-861/930, and
   * before this each of those rendered a `[verified]` tag with nothing behind it.
   */
  datasets?: readonly string[];
  /** Content probe run when the required feeds ARE present — returns the partial-status
   *  reasons (empty ⇒ `data`). Reads the same primitives readiness reads. */
  probe?: (slug: string, facility: FacilityItem | null) => string[];
  /** Project-dependent chapters return `na` (watch state) for a facility-less site. */
  notApplicable?: (slug: string, facility: FacilityItem | null) => boolean;
  /** Full status override for the chapters whose verdict is not feed-shaped: `method`
   *  (front matter, never gaps), `fiscal` (what the site's own instruments and the State's
   *  registers say), `balance`
   *  (an aggregate over the screened chapters), `missing` (the annex, always renders). */
  derive?: (slug: string, facility: FacilityItem | null) => { status: ChapterStatus; reasons: string[] };
}

/** The plain-JSON model every study surface reads — **deliberately the shape of the future
 *  `impact-study` feed row** (see the module header). Keep it serializable. */
export interface StudyChapterModel {
  id: string;
  facilityKey: string | null;
  status: ChapterStatus;
  /** Human-readable status qualifiers ("cooling method undisclosed — bracketed range"). */
  statusReasons: string[];
  /** The chapter's headline findings strip (each figure wears its evidence tag). */
  stats: FigureStatData[];
  /** Gap findings to render as panels (chapter-level and probe-produced). */
  gaps: StudyGapFinding[];
  /** MUST-render caveats (the `gridBackdrop.ts` discipline: callers render, never drop). */
  caveats: string[];
}

/** A chapter model as the READER sees it: every prose field projected through `readerText`,
 *  so a caveat or a stat note written for the people working the record ("Grid foundation
 *  layer (#94)") never reaches the page in workspace wording. Verdict, figures, evidence tags
 *  and the gap → lead joins pass through untouched — this changes words, never findings. The
 *  chapter page applies it once, so no chapter component has to remember to. */
export function readerChapterModel(model: StudyChapterModel): StudyChapterModel {
  return {
    ...model,
    statusReasons: model.statusReasons.map((r) => readerText(r)),
    stats: model.stats.map((s) => ({ ...s, sub: s.sub ? readerText(s.sub) : undefined })),
    gaps: model.gaps.map((g) => ({
      ...g,
      wouldScreen: readerText(g.wouldScreen),
      missingRecord: readerText(g.missingRecord),
      producer: g.producer ? readerText(g.producer) : undefined,
    })),
    caveats: model.caveats.map((c) => readerText(c)),
  };
}

/** The bundle feed the Python export ships (#1804) — the frontend prefers its rows
 *  wholesale, and the TS composers below survive as the fallback for a bundle predating it
 *  (plus the parity harness's reference derivation — see `study.parity.test.ts`). */
export const IMPACT_STUDY_FEED = "impact-study";

/** One row of the `impact-study` feed (`(chapter, facility_key)`-keyed). `lead_ids` are the
 *  chapter-level curated gap → lead joins, whose ONE owner is now the Python projector
 *  (`watermark.site.impact_study.STUDY_GAP_LEADS`) — the export refuses a join that stops
 *  reconciling against the site's own leads feed. */
export interface ImpactStudyFeedRow {
  chapter: string;
  facility_key: string | null;
  lead_ids?: string[];
  model: StudyChapterModel;
  /** The local assessments this chapter hosts — omitted when the site carries none. */
  modules?: StudyModuleModel[];
  /** The chapter's place baseline (2.25.0) — omitted where no baseline is defined for it. */
  baseline?: StudyBaselineModel | null;
}

/**
 * A chapter's PLACE BASELINE (#2419) — what the record says about the place itself, from feeds
 * that exist whether or not a project is disclosed. It answers the question a project screen
 * cannot: the chapter `model` asks what a load would do, this asks what is there now.
 *
 * Composed once, in Python (`watermark.site.study_baseline`), like a local assessment; there is
 * no TS composer and this module is a thin reader. It rides beside `model` and never inside
 * it, so a baseline cannot change a verdict: a `na` chapter stays `na` with a baseline under
 * it. It has no `na` of its own. A chapter with no baseline defined ships no block, and a
 * reader of an absent baseline renders NOTHING — that absence means "not built yet".
 */
export interface StudyBaselineModel {
  title: string;
  dek: string;
  status: Exclude<ChapterStatus, "na">;
  statusReasons: string[];
  stats: FigureStatData[];
  /** The rows behind the headline figures, pre-formatted. `caption` says how many of how many. */
  table?: {
    caption: string;
    columns: { label: string; numeric?: boolean }[];
    rows: string[][];
  } | null;
  gaps: StudyGapFinding[];
  caveats: string[];
  /** The records the figures are read from; empty only on a `gap`. */
  sources: string[];
}

/** The in-page anchor of a chapter's place baseline. */
export const STUDY_BASELINE_ANCHOR = "place-baseline";

/**
 * A chapter's place baseline at a site, as the READER sees it (prose through `readerText`).
 * `null` for a chapter with none defined and for a bundle predating the field. Deliberately
 * takes no facility key: the baseline is the same whichever project the row is keyed to, so it
 * is read off the chapter's first row.
 */
export function studyBaseline(slug: string, chapterId: string): StudyBaselineModel | null {
  if (!hasFeed(IMPACT_STUDY_FEED, slug)) return null;
  const rows = loadFeed<ImpactStudyFeedRow[]>(IMPACT_STUDY_FEED, slug);
  const b = rows.find((r) => r.chapter === chapterId)?.baseline;
  if (!b) return null;
  return {
    ...b,
    dek: readerText(b.dek),
    statusReasons: b.statusReasons.map((r) => readerText(r)),
    stats: b.stats.map((s) => ({ ...s, sub: s.sub ? readerText(s.sub) : undefined })),
    gaps: b.gaps.map((g) => ({
      ...g,
      wouldScreen: readerText(g.wouldScreen),
      missingRecord: readerText(g.missingRecord),
      producer: g.producer ? readerText(g.producer) : undefined,
    })),
    caveats: b.caveats.map((c) => readerText(c)),
  };
}

/**
 * A LOCAL ASSESSMENT — a class of screen only some sites can carry (Lima's reservoir
 * drawdown), attached to a host chapter. Composed once, in Python
 * (`watermark.site.study_modules`); there is deliberately no TS composer and no registry
 * here, so `title` / `dek` ride the row and this module is a thin reader of it.
 *
 * It has no `na`. A site the question does not arise at ships no module, and the study says
 * nothing — so a reader of an absent module must render NOTHING, never a placeholder.
 */
export interface StudyModuleModel {
  id: string;
  title: string;
  dek: string;
  /** The committed record that puts this assessment's subject at the site. */
  trigger: { basis: string; sources: string[] };
  status: Exclude<ChapterStatus, "na">;
  statusReasons: string[];
  stats: FigureStatData[];
  gaps: StudyGapFinding[];
  caveats: string[];
}

/** The in-page anchor of a module on its host chapter's page. */
export function studyModuleAnchor(moduleId: string): string {
  return `local-${moduleId}`;
}

/** The local assessments hosted by a chapter at a site, as the READER sees them (prose
 *  through `readerText`, like `readerChapterModel`). `[]` for a site that carries none, for a
 *  bundle predating the field, and for a chapter in the `na` watch state. */
export function studyModules(slug: string, chapterId: string, facilityKey?: string): StudyModuleModel[] {
  if (!hasFeed(IMPACT_STUDY_FEED, slug)) return [];
  const key = facilityKey ?? resolveStudyFacility(slug)?.key ?? null;
  const rows = loadFeed<ImpactStudyFeedRow[]>(IMPACT_STUDY_FEED, slug);
  const row = rows.find((r) => r.chapter === chapterId && r.facility_key === key);
  return (row?.modules ?? []).map((m) => ({
    ...m,
    statusReasons: m.statusReasons.map((r) => readerText(r)),
    stats: m.stats.map((s) => ({ ...s, sub: s.sub ? readerText(s.sub) : undefined })),
    gaps: m.gaps.map((g) => ({
      ...g,
      wouldScreen: readerText(g.wouldScreen),
      missingRecord: readerText(g.missingRecord),
      producer: g.producer ? readerText(g.producer) : undefined,
    })),
    caveats: m.caveats.map((c) => readerText(c)),
  }));
}

// --- the network view of local assessments -------------------------------------------------

/** One site carrying a local-assessment class. */
export interface LocalAssessmentSite {
  slug: string;
  status: StudyModuleModel["status"];
  /** The host chapter page anchored at the module — only meaningful where that page is built. */
  href: string;
}

/** A local-assessment class as the network carries it: where it is on the record, and how many
 *  exported studies it was looked for in. */
export interface LocalAssessmentClass {
  id: string;
  title: string;
  /** The host chapter id (`water-supply`). */
  chapter: string;
  sites: LocalAssessmentSite[];
}

export interface LocalAssessmentIndex {
  classes: LocalAssessmentClass[];
  /** How many of the given sites ship an `impact-study` feed — the honest denominator. A site
   *  with no exported study was not looked at, which is different from carrying none. */
  studied: number;
}

/**
 * Which sites carry which local assessment — read from each site's SHIPPED `impact-study` rows
 * and nothing else (no registry of classes lives in TS; the Python composer owns it).
 *
 * A class appears only if some site ships it, so the view cannot advertise an assessment the
 * record has never triggered. Absence at a site is not a finding here either: it means no
 * committed artifact puts that subject at the site, never that the subject was ruled out.
 * Order is first appearance over `STUDY_CHAPTERS` then `slugs`, so it is stable across builds.
 */
export function localAssessmentIndex(slugs: readonly string[]): LocalAssessmentIndex {
  const byId = new Map<string, LocalAssessmentClass>();
  const perSite: { slug: string; rows: ImpactStudyFeedRow[] }[] = [];
  for (const slug of slugs) {
    const manifest = manifestOrNull(slug);
    if (!manifest?.feeds.some((f) => f.name === IMPACT_STUDY_FEED)) continue;
    perSite.push({ slug, rows: loadFeed<ImpactStudyFeedRow[]>(IMPACT_STUDY_FEED, slug) });
  }
  for (const def of STUDY_CHAPTERS) {
    for (const { slug, rows } of perSite) {
      for (const row of rows) {
        if (row.chapter !== def.id) continue;
        for (const m of row.modules ?? []) {
          const cls = byId.get(m.id) ?? { id: m.id, title: m.title, chapter: def.id, sites: [] };
          byId.set(m.id, cls);
          // One entry per site: a second facility's row must not list the site twice.
          if (cls.sites.some((x) => x.slug === slug)) continue;
          cls.sites.push({
            slug,
            status: m.status,
            href: `${studyHref(slug, def.id)}#${studyModuleAnchor(m.id)}`,
          });
        }
      }
    }
  }
  return { classes: [...byId.values()], studied: perSite.length };
}

// --- small shared reads ------------------------------------------------------------------

/** A feed's manifest row count for a site (0 when absent) — object feeds count 1, so a
 *  single `> 0` test covers both kinds. Never `hasFeed` alone: a present-but-empty
 *  collection (fort-wayne's zero-row `hydrology-scenarios`) is NOT on the record. */
function feedRows(slug: string, name: string): number {
  return loadManifest(slug).feeds.find((f) => f.name === name)?.count ?? 0;
}

/**
 * The facility a study reads — defaulted to the primary campus (the same idiom every
 * existing page uses), resolvable by `key` the day a site hosts more than one project.
 *
 * An ended primary (withdrawn / rejected / decommissioned, #2418) resolves to `null`: the study
 * computes what a project would draw, and that one is not coming. Its project-dependent chapters
 * read `na` with {@link studyNaReason}. A primary facility that is not a campus (a paper mill)
 * resolves to `null` the same way. Asking for a facility by `key` is an explicit request and
 * returns the row unless it is supporting infrastructure.
 */
export function resolveStudyFacility(slug: string, facilityKey?: string): FacilityItem | null {
  const rows = studyFacilityRows(slug);
  if (facilityKey) return rows.find((f) => f.key === facilityKey && !isSecondaryFacility(f)) ?? null;
  return campusToSize(rows);
}

/** The site's further campuses that get a study of their own (#1837). `[]` at most sites. */
export function studySiblings(slug: string): FacilityItem[] {
  return siblingCampuses(studyFacilityRows(slug));
}

/**
 * The sibling campus a key names, or `null` for the site's own study (no key, or the primary's).
 * A key naming anything else has no study: an ended station, a mill, a typo. Composing one from
 * the site's feeds would print the primary's figures under it, so that is refused.
 */
function siblingFor(slug: string, facilityKey?: string): FacilityItem | null {
  if (!facilityKey || !hasFeed("facility", slug)) return null;
  const rows = studyFacilityRows(slug);
  if (chapterFacility(slug)?.key === facilityKey) return null;
  const sibling = siblingCampuses(rows).find((f) => f.key === facilityKey);
  if (!sibling) throw new Error(`study: "${facilityKey}" has no study of its own at ${slug}`);
  return sibling;
}

function studyFacilityRows(slug: string): FacilityItem[] {
  return hasFeed("facility", slug) ? loadFeed<FacilityItem[]>("facility", slug) : [];
}

/**
 * Why a project-dependent chapter is not applicable. A site with no disclosed project and a
 * site whose project ended are different facts, and the first sentence would be false of the
 * second: a rejected project is very much on the record. So is a paper mill, which is the third
 * case. Mirrors `impact_study._na_reason`.
 */
export function studyNaReason(rows: readonly FacilityItem[]): string {
  const ended = endedPrimary(rows);
  if (ended) {
    const cited = ended.status_citation ? `: ${ended.status_citation}` : "";
    return `The project was ${ended.status}${cited}. There is no load to compute this chapter for; what was proposed stays on the facility record.`;
  }
  const other = otherKindPrimary(rows);
  if (other) {
    const label = facilityKindLabel(facilityKind(other));
    return `${other.name} is ${label}. This chapter uses a data-center model that does not apply to this facility. See the facility record for documented activity.`;
  }
  return NA_REASON;
}

/** The primary facility row when its project has ended, else `null`. */
function endedPrimary(rows: readonly FacilityItem[]): FacilityItem | null {
  const primary = primaryFacility(rows);
  return primary && isEndedFacilityStatus(primary.status) ? primary : null;
}

/** Whether the resolved facility's cooling method is on the record. Reads BOTH the scenario
 *  rows (#1057's probe) and the facility row itself, so a site with a facility but no
 *  scenarios yet (fort-wayne) still names the disclosure as its water chapter's ask. */
/**
 * A chapter's gap framing, narrowed to what is ACTUALLY missing for this site (#1983).
 *
 * `StudyChapterDef.gap` is written for the common case, which for `water-supply` is a facility
 * that discloses neither its cooling method nor a water quantity. A facility that DOES disclose
 * the method (West Union / Buck Canyon: hybrid/adiabatic, ~97% air, from Amazon's own brochure)
 * would otherwise be told the method is missing — asserting an absence the record contradicts.
 * The gap is narrowed to the quantity, which is the half genuinely `[open]`.
 *
 * `off` is deliberately NOT a disclosed method here: it means there is no cooling-water load to
 * quantify at all (a federal enclave — WPAFB), so narrowing the gap to "no quantity" would assert
 * a missing figure that the archetype says cannot exist.
 *
 * Mirrors `watermark.site.impact_study._chapter_gap` — change the two together or not at all.
 */
function chapterGap(def: StudyChapterDef, slug: string, facility: FacilityItem | null): StudyGapFinding {
  if (def.id === "air") return airGap(def, slug, facility);
  if (
    def.id === "water-supply" &&
    facility &&
    facility.cooling_model != null &&
    facility.cooling_model !== "off" &&
    !coolingUndisclosed(slug, facility)
  ) {
    return {
      ...def.gap,
      missingRecord:
        "a metered, contracted or permit-grounded water quantity — the cooling method is disclosed here, but no quantity is.",
    };
  }
  return def.gap;
}

function coolingUndisclosed(slug: string, facility: FacilityItem | null): boolean {
  return coolingMethodUndisclosed(slug) || facility?.cooling_model === "unknown";
}

/**
 * Which of three air records this site holds (#1998) — the peer of `_air_gap` in
 * `watermark/site/impact_study.py`, and it must stay identical to it (parity suite).
 *
 * 1. Nothing filed for the backup fleet: `def.gap` as written.
 * 2. An application is pending and no instrument naming the fleet is on record.
 * 3. A permit naming the fleet, draft or final, is on record. Nothing is missing from the record;
 *    the dispersion screen itself has not been run, so neither field may send a reader after a
 *    document.
 *
 * State 3 is read off the facility row, never the permit records, so no custodian's spelling of
 * itself can hide an issued permit. `draft_pending` is the one rating grade with no issued permit.
 */
function airGap(def: StudyChapterDef, slug: string, facility: FacilityItem | null): StudyGapFinding {
  if (facility?.air_permit_citation && facility.genset_count != null) {
    const instrument =
      facility.genset_rating_basis === "draft_pending"
        ? "a DRAFT air permit naming the generator fleet is already on the record, with no final issued."
        : "the final air permit naming the generator fleet is already on the record.";
    return {
      ...def.gap,
      missingRecord: `a dispersion screen, which has not been run for this site — ${instrument}`,
      producer:
        "whoever runs a dispersion model on the emission units that permit names — an analysis step, not a records request",
    };
  }
  if (airApplicationPending(slug)) {
    return {
      ...def.gap,
      missingRecord:
        "a DRAFT permit or public notice — an air-permit application is on the record here, but the document that names the generator fleet has not issued.",
      // The producer moves with the gap. Naming "the air permit application" as what would close
      // this reads as a document nobody has requested, on a site where it is already filed — it
      // sends a reader to the wrong instrument.
      producer:
        "the state air agency's draft permit or public notice for the pending application, and its emission-unit inventory",
    };
  }
  return def.gap;
}

/**
 * An air filing on record with no final permit yet — the peer of `_air_application_pending`.
 * Read off each record's own `program`, `action` and `permit_no`, not its `agency`; a permit
 * number that has reached a final is not pending.
 */
function airApplicationPending(slug: string): boolean {
  if (feedRows(slug, "records") === 0) return false;
  const pending = new Set<string>();
  const final = new Set<string>();
  for (const r of loadFeed<RecordItem[]>("records", slug)) {
    if (r.group !== "permits-epa" && r.group !== "permits-idem") continue;
    const fields = (r.fields ?? {}) as Record<string, unknown>;
    if (!/\bair\b/i.test(String(fields.program ?? ""))) continue;
    const permit = String(fields.permit_no || r.rel);
    const action = String(fields.action ?? "").toLowerCase();
    if (action.startsWith("final") || action.startsWith("issued")) final.add(permit);
    else if (action.startsWith("application") || action.startsWith("draft")) pending.add(permit);
  }
  return [...pending].some((permit) => !final.has(permit));
}

/**
 * A shipped scenario whose intake the RECORD states — the peer of `_contracted_demand` in
 * `watermark/site/impact_study.py`, and it must stay identical to it (parity suite).
 *
 * An undisclosed cooling method usually means the water figures are a bracketed range across
 * candidate archetypes, and the probe says so. Sidney inverts that: the method is undisclosed but
 * the gallons are in an executed service agreement, so its intake ships `source: "document"`.
 * Telling a reader those figures are a bracket would be false — the bracket is the cross-check
 * sitting beside them, not the headline (#1995).
 */
function contractedDemand(slug: string): boolean {
  if (feedRows(slug, "hydrology-scenarios") === 0) return false;
  return loadFeed<ScenarioResult[]>("hydrology-scenarios", slug).some(
    (r) => r.scenario?.cooling_demand?.source === "document" && (r.scenario?.cooling_demand?.value ?? 0) > 0,
  );
}

/**
 * Does ANY scenario actually model a campus draw? The peer of
 * `watermark.site.impact_study._modelled_campus_draw` (#1265).
 *
 * A scenario set is not required to contain a buildout. Where the cooling method AND the water
 * quantity are both undisclosed, the Python `buildout_scenario` refuses to invent a demand, so
 * the site commits the baseline alone (`watermark scenario --baseline-only`).
 *
 * That distinction has to reach the prose, because a baseline-only set otherwise reads as a
 * *finding*: the worst-case draw across it is 0.0, which is not a worst case — it is the absence
 * of a modelled one — and the undisclosed-method caveat would describe a bracketed range across
 * archetypes that no row in the set contains.
 */
function modelledCampusDraw(slug: string): boolean {
  if (feedRows(slug, "hydrology-scenarios") === 0) return false;
  return loadFeed<ScenarioResult[]>("hydrology-scenarios", slug).some((r) => {
    const model = r.cooling_model ?? r.scenario?.cooling_model;
    if (model != null && model !== "off") return true;
    return (r.scenario?.cooling_demand?.value ?? 0) > 0;
  });
}

const NA_REASON = "No disclosed project — this chapter is computed the day one is on the record.";

/**
 * The sentence a Watch chapter carries when a facility IS on the record (#2418), else
 * `undefined`.
 *
 * A Watch has three causes: no project is disclosed; one was and it was withdrawn, rejected or
 * decommissioned; or the facility on the record is not a data center (a paper mill). The last
 * two each carry their own sentence (`studyNaReason`), and the panel prints it as written; "no
 * project is disclosed" over either would deny a record the site holds. Accepts the raw model
 * or the reader's (`readerChapterModel`), whose prose pass may reword the standard reason.
 */
export function statedWatchReason(model: StudyChapterModel): string | undefined {
  if (model.status !== "na") return undefined;
  const standard = new Set([NA_REASON, readerText(NA_REASON)]);
  return model.statusReasons.find((r) => !standard.has(r));
}

/** The facility-less predicate for project-dependent chapters. */
const needsProject = (_slug: string, facility: FacilityItem | null): boolean => facility === null;

/**
 * Rows in the site's OWN records feed carrying any of `groups` — the corpus-keyed primitive the
 * `assembly` / `governance` chapters screen on (#1969).
 *
 * A **raw** feed read on purpose. `citeGroups` is readiness-gated and would be the tempting reuse,
 * but a status derivation that runs through a gate the Python projector cannot see would break
 * parity (`study.parity.test.ts`) the first time a site's record facet locked with rows on disk.
 * Gating belongs to the evidence band; the verdict reads the record.
 */
const recordGroupRows = (slug: string, groups: readonly string[]): number =>
  feedRows(slug, "records") === 0
    ? 0
    : loadFeed<RecordItem[]>("records", slug).filter((r) => groups.includes(r.group)).length;

/** The conveyance vocabulary `assembly` screens on. */
const ASSEMBLY_GROUPS = ["land-assembly", "deeds"] as const;
/** The decision-path vocabulary `governance` screens on. */
const GOVERNANCE_GROUPS = ["local-legislation", "litigation"] as const;
/** Mirrors `impact_study._FISCAL_GROUPS` (#1993). */
const FISCAL_GROUPS = ["incentive-package"] as const;

/**
 * What a register says the record HOLDS of each instrument (`incentive_instruments[].held`) —
 * mirrors `impact_study.FISCAL_HELD_*`. Membership in `incentive-package` says a register exists;
 * it does not say the executed agreement is in the corpus, so the fiscal sentence is chosen from
 * this closed vocabulary and never from the row's mere existence.
 */
const FISCAL_HELD_EXECUTED: readonly string[] = ["executed"];
const FISCAL_HELD_AUTHORIZED: readonly string[] = [
  "signed-ordinance",
  "signed-resolution",
  "authorizing-act-only",
];
/** The instrument's TEXT is held, as a draft or a form; nothing held shows it adopted. */
const FISCAL_HELD_UNADOPTED: readonly string[] = ["bill-as-introduced", "unexecuted-form", "proposed-text"];
export type FiscalStanding = "executed" | "authorized" | "unadopted" | "absent";

/**
 * The best standing any registered instrument holds (`impact_study._fiscal_standing`); `null`
 * when the site has no `incentive-package` row. A register with no `incentive_instruments` list
 * is the older whole-document shape (Sidney, Urbana) and reads `executed`; a `held` value outside
 * the vocabulary reads `absent`, the floor, never the flattering direction. `absent` is its own
 * standing because a register can exist and hold nothing (every instrument `not-held` or known
 * only by recital): it must not be described as holding a proposed text.
 */
const fiscalStanding = (slug: string): FiscalStanding | null => {
  if (feedRows(slug, "records") === 0) return null;
  const rows = loadFeed<RecordItem[]>("records", slug).filter((r) =>
    FISCAL_GROUPS.includes(r.group as "incentive-package"),
  );
  if (rows.length === 0) return null;
  let best: FiscalStanding = "absent";
  for (const r of rows) {
    const instruments = r.fields?.incentive_instruments;
    let helds: unknown[];
    if (Array.isArray(instruments)) {
      helds = instruments.map((i) => (i as { held?: unknown } | null)?.held);
    } else {
      // The older whole-document register states its standing once, as `instruments_held`.
      // Silent, it reads `executed` (Sidney); Urbana states `authorizing-act-only`.
      const whole = r.fields?.instruments_held;
      if (whole === null || whole === undefined) return "executed";
      helds = [whole];
    }
    for (const held of helds) {
      if (typeof held !== "string") continue;
      if (FISCAL_HELD_EXECUTED.includes(held)) return "executed";
      if (FISCAL_HELD_AUTHORIZED.includes(held)) best = "authorized";
      else if (FISCAL_HELD_UNADOPTED.includes(held) && best === "absent") best = "unadopted";
    }
  }
  return best;
};

const FISCAL_NO_ACCOUNTING = "no auditor's abatement report and no exemption ledger says what the trade cost";

const FISCAL_EXECUTED_HEAD = "the incentive instruments are on the record";
const FISCAL_AUTHORIZED_HEAD =
  "the acts that authorize the incentives are on the record, but no executed agreement is";

// --- the State's registers (`local-incentives`, contract 2.20.0) — mirrors `impact_study.py` ---

/** The slice of a `local-incentives` row the verdict reads (what the shared fixture states). */
export type RegisterRow = Pick<LocalIncentiveItem, "status" | "reports"> &
  Partial<
    Pick<
      LocalIncentiveItem,
      | "register"
      | "matched_on"
      | "search_area"
      | "search_text"
      | "search_scope"
      | "search_county"
      | "county_newest_date"
      | "instrument_adopted"
      | "register_data_date"
      | "rate_pct"
      | "term_years"
      | "exemption_first_tax_year"
    >
  >;
type AnnualReport = LocalIncentiveItem["reports"][number];
type FiledFigure = FiledTaxFigure & { amount_usd: number };

/** Register → [what the State calls the list, the instrument it lists, its article]. */
const REGISTER_WORDS = {
  cra: ["community reinvestment area register", "CRA agreement", "a"],
  ez: ["enterprise zone register", "enterprise zone agreement", "an"],
  tif: ["TIF register", "TIF", "a"],
} as const;

/** A filed amount: whole dollars bare, cents kept. */
const usd = (amount: number): string => {
  const digits = Number.isInteger(amount) ? 0 : 2;
  return `$${amount.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits })}`;
};

/** The report's non-blank figures of one measure. A null is a blank, never a zero. */
const filed = (
  report: AnnualReport,
  measure: FiledTaxFigure["measure"],
  prop?: FiledTaxFigure["property"],
): FiledFigure[] =>
  report.figures.filter(
    (f): f is FiledFigure =>
      f.measure === measure && f.amount_usd !== null && (prop === undefined || f.property === prop),
  );

const allZero = (report: AnnualReport): boolean => {
  const forgone = filed(report, "forgone");
  return forgone.length > 0 && forgone.every((f) => f.amount_usd === 0);
};

/**
 * The year a report's forgone figure is about (`_figure_year`): a "previous year" figure is about
 * the year before its report. `null` where the report names no year.
 */
const figureYear = (report: AnnualReport): number | null => {
  if (report.report_year === null) return null;
  const lag = filed(report, "forgone").some((f) => f.column === "previous year") ? 1 : 0;
  return report.report_year - lag;
};

/**
 * Whether one annual report states what an exemption forgave (`_report_qualifies`). It must name
 * its year and carry a forgone figure. A figure above zero is enough. A zero counts only for a
 * year AFTER the exemption's first tax year, because a zero filed before the exemption began reads
 * as "no cost" and says nothing. The first tax year itself does not count: the State does not
 * define which tax year its figure covers, and Ohio real property tax is generally paid a year in
 * arrears, so a zero filed for that year can still describe the year before it.
 */
const reportQualifies = (report: AnnualReport, firstTaxYear: number | null): boolean => {
  const year = figureYear(report);
  const forgone = filed(report, "forgone");
  if (year === null || forgone.length === 0) return false;
  if (forgone.some((f) => f.amount_usd > 0)) return true;
  return allZero(report) && firstTaxYear !== null && firstTaxYear < year;
};

/** The filed figures in the source's words; its column is named wherever it is not `cy`. */
const figuresText = (report: AnnualReport): string => {
  const parts: string[] = [];
  for (const measure of ["paid", "forgone"] as const) {
    if (filed(report, measure).length === 0) {
      parts.push(`tax ${measure} left blank`);
      continue;
    }
    for (const prop of ["real", "personal"] as const) {
      const seen = new Set<number>();
      for (const f of filed(report, measure, prop)) {
        if (seen.has(f.amount_usd)) continue; // the year and running columns agree: said once
        seen.add(f.amount_usd);
        const column = f.column === "cy" ? "" : ` (its "${f.column}" column)`;
        parts.push(`${usd(f.amount_usd)} ${prop} property tax ${measure}${column}`);
      }
    }
  }
  return `${parts.slice(0, -1).join(", ")} and ${parts[parts.length - 1]}`;
};

/**
 * What a miss rests on, by kind of key (`_searched`). The name terms themselves are the reviewer's
 * search fragments, so the sentence names the column they were looked for in. A search with one
 * kind of key says `only`: a name search cannot see an agreement filed under another name.
 */
const searched = (row: RegisterRow): string => {
  const name = row.register === "tif" ? "project name" : "company name";
  const county = row.search_scope === "county" ? row.search_county : null;
  if (!row.search_area) {
    return county
      ? `searched by ${name} only, and only within ${county} County`
      : `searched statewide by ${name} only`;
  }
  const byArea = `searched statewide by area number ${row.search_area}`;
  if (!row.search_text?.length) return `${byArea} only`;
  return `${byArea} and${county ? `, within ${county} County only,` : ""} by ${name}`;
};

/** Said only when the county's newest row predates the instrument, which weakens the miss
 *  (`_county_quiet`). */
const countyQuiet = (row: RegisterRow, instrument: string): string => {
  const { county_newest_date: newest, instrument_adopted: adopted } = row;
  if (!newest || !adopted || newest >= adopted) return "";
  return `; the newest row there for ${row.search_county} County is dated ${newest}, before the ${instrument}'s adoption on ${adopted}`;
};

/**
 * What the State's register adds about one instrument (`_register_sentence`). Every sentence is
 * dated, and says no more than the review did: a match is stated with the key it rests on, a miss
 * with what was searched, and a miss is a fact about the register on that date whose reason is
 * open.
 */
const registerSentence = (row: RegisterRow): string | null => {
  if (!row.register || (row.status !== "matched" && row.status !== "not_found")) return null;
  const [register, instrument, article] = REGISTER_WORDS[row.register];
  const asof = row.register_data_date;
  if (row.status === "not_found") {
    return `no row for the ${instrument} is on the State's ${register} [reference] as of ${asof}, ${searched(row)}${countyQuiet(row, instrument)}; why it is absent is [open]`;
  }

  // The key alone: what follows the semicolon is the reviewer's note on the source.
  const key = (row.matched_on ?? "").split(";")[0];
  let terms = row.rate_pct == null ? "" : `, at an incentive rate of ${row.rate_pct}%`;
  if (row.term_years != null) terms += `${terms ? "" : ","} for ${row.term_years} years`;
  const listed = `the State's ${register} [reference], as of ${asof}, lists ${article} ${instrument} matched to this site's on ${key}${terms}`;
  if (row.register === "tif") return `${listed}; that register publishes no dollar figure for any TIF`;

  const first = row.exemption_first_tax_year ?? null;
  const dated = row.reports.filter(
    (r) => r.report_year !== null && (filed(r, "paid").length > 0 || filed(r, "forgone").length > 0),
  );
  if (dated.length === 0) return `${listed}; no annual report on it names a year and states a tax figure`;
  const qualifying = dated.filter((r) => reportQualifies(r, first));
  const report = (qualifying.length > 0 ? qualifying : dated).reduce((a, b) =>
    (b.report_year ?? 0) > (a.report_year ?? 0) ? b : a,
  );
  const sentence = `${listed}; the ${report.report_year} report on it shows ${figuresText(report)}, as the local government filed them, not as an auditor reported them`;
  if (!allZero(report)) return sentence;
  if (qualifying.length > 0) return `${sentence}, and the exemption began with tax year ${first}`;
  const began =
    first === null
      ? "is not established on this record"
      : first === figureYear(report)
        ? `is ${first}, the same year as that figure, and the State does not define which tax year its figure covers`
        : `is ${first}, too late for that report to cover it`;
  return `${sentence}; the exemption's first tax year ${began}, so the $0 does not show that the exemption forgoes nothing`;
};

/**
 * The fiscal verdict: the site's own record first, then the State's registers beside it
 * (`impact_study.fiscal_verdict`). Pure over the standing and the feed rows, so both languages are
 * held to `study.fiscalRegister.fixture.json`.
 *
 * `data` needs a reviewed match whose annual report qualifies AND an instrument, or the act that
 * authorized one, in the site's own record. A State row never stands in for that record: where the
 * site holds only a draft, or nothing, a listing leaves the chapter a `gap` and a qualifying
 * report lifts it to `partial`.
 */
export const fiscalVerdict = (
  standing: FiscalStanding | null,
  registerRows: readonly RegisterRow[],
): { status: ChapterStatus; reasons: string[] } => {
  const matched = registerRows.filter((r) => r.status === "matched");
  const qualifies = matched.some((row) =>
    row.reports.some((report) => reportQualifies(report, row.exemption_first_tax_year ?? null)),
  );
  const register = registerRows.map(registerSentence).filter((s): s is string => s !== null);
  const verdict = (status: ChapterStatus, head: string) => ({ status, reasons: [head, ...register] });
  switch (standing) {
    case "executed":
      return qualifies
        ? verdict("data", FISCAL_EXECUTED_HEAD)
        : verdict("partial", `${FISCAL_EXECUTED_HEAD}, but the accounting is not — ${FISCAL_NO_ACCOUNTING}`);
    case "authorized":
      return qualifies
        ? verdict("data", FISCAL_AUTHORIZED_HEAD)
        : verdict(
            "partial",
            `${FISCAL_AUTHORIZED_HEAD}, and neither is the accounting — ${FISCAL_NO_ACCOUNTING}`,
          );
    case "unadopted":
      // A draft is not a trade: the register stays citable, the chapter is still the finding.
      return verdict(
        qualifies ? "partial" : "gap",
        `an incentive instrument is on the record only as a proposed or unexecuted text${
          matched.length > 0
            ? ", and no auditor's abatement report is on the record"
            : " — nothing held shows it adopted, and no fiscal accounting is on the record"
        }`,
      );
    default:
      // No register, or one that names instruments and holds none of them (`absent`): either way
      // the record has no instrument text to point at. Beside a matched State row "no fiscal
      // accounting and no incentive instrument" would deny what the row shows.
      return verdict(
        qualifies ? "partial" : "gap",
        matched.length > 0
          ? "no incentive instrument's own text is on the record, and no auditor's abatement report is"
          : "no fiscal accounting and no incentive instrument is on the record",
      );
  }
};

/** The site's `local-incentives` rows; none where the bundle ships no feed. */
const registerRows = (slug: string): LocalIncentiveItem[] =>
  feedRows(slug, "local-incentives") === 0 ? [] : loadFeed<LocalIncentiveItem[]>("local-incentives", slug);

const siteFiscalVerdict = (slug: string): { status: ChapterStatus; reasons: string[] } =>
  fiscalVerdict(fiscalStanding(slug), registerRows(slug));

// --- the chapter registry ----------------------------------------------------------------

/** The chapters whose screens the balance chapter aggregates (feed-shaped verdicts only —
 *  never `fiscal`, whose designed gap would otherwise cap the balance forever, and never
 *  `balance` itself). */
const SCREEN_CHAPTER_IDS = [
  "water-supply",
  "discharge",
  "heat",
  "groundwater",
  "stormwater",
  "air",
  "labor",
  "power",
] as const;

/** Why the project chapter is not `data`: whether an instrument grounds this facility's load. */
function projectFlags(facility: FacilityItem | null, grounded: boolean): string[] {
  if (grounded) return [];
  // A facility whose load is entirely `[open]` has no bracket to describe (#1983): saying
  // "a screening bracket" would assert a figure the record does not carry.
  if (facility && facility.it_load_mw == null) {
    return [
      "the facility is disclosed but its IT load is not instrument-grounded — no instrument on the record states it",
    ];
  }
  return ["the IT load on the record is a screening bracket, not an instrument-grounded figure"];
}

/** An aggregate verdict over the screened chapters (never fiscal's designed gap, never the
 *  balance itself): all data ⇒ data; anything on the record ⇒ partial; nothing ⇒ gap. */
function balanceVerdict(screened: readonly ChapterStatus[]): { status: ChapterStatus; reasons: string[] } {
  const statuses = screened.filter((s) => s !== "na");
  const data = statuses.filter((s) => s === "data").length;
  const partial = statuses.filter((s) => s === "partial").length;
  if (statuses.length > 0 && data === statuses.length) return { status: "data", reasons: [] };
  if (data + partial > 0) {
    return {
      status: "partial",
      reasons: [
        `synthesizes the screened chapters — ${data} on the record, ${partial} partial, ${statuses.length - data - partial} gap`,
      ],
    };
  }
  return { status: "gap", reasons: ["none of the screened chapters has a record to balance yet"] };
}

export const STUDY_CHAPTERS: readonly StudyChapterDef[] = [
  // --- Part I · The project (front matter) ---
  {
    id: "method",
    part: "project",
    title: "Scope & method",
    dek: "What a real impact study is, who normally commissions one, and how this one reads evidence.",
    requiredFeeds: [],
    gap: {
      wouldScreen: "—",
      missingRecord: "—",
    },
    references: [{ label: "Methodology", path: "/methodology" }],
    // Front matter about the study itself — it screens nothing, so it cites nothing.
    derive: () => ({ status: "data", reasons: [] }),
  },
  {
    id: "project",
    part: "project",
    title: "The project on the record",
    dek: "Operator, lifecycle, load, cooling, and footprint — every undisclosed field a named blank.",
    requiredFeeds: ["facility"],
    gap: {
      wouldScreen: "the project this study screens — its operator, scale, load, and cooling design.",
      missingRecord:
        "a disclosed project — none is on the record at this site yet; the day one is, this chapter names it.",
      producer: "the operator's own filings — a permit application, a rezoning, an interconnection request",
    },
    references: [
      { label: "The record", path: "/record/" },
      { label: "Timeline", path: "/timeline", requiresFeed: "timeline" },
      { label: "End use & workloads", path: "/reports/end-use-and-workloads" },
    ],
    // The project's own instruments: what it applied for, who applied, and what it bought.
    // `local-legislation` (#1438) is the fourth kind and was missing until Bowling Green's record
    // arrived almost entirely in that form — a rezoning roll call IS "what it applied for", and at
    // a township-scale site it is often the only instrument that names the applicant at all.
    recordGroups: [
      "permits-epa",
      "permits-idem",
      "permits-sos",
      "deeds",
      "land-assembly",
      "local-legislation",
      "plans",
    ],
    datasets: ["gleif"],
    probe: (slug) => projectFlags(resolveStudyFacility(slug), facilityLoadAvailable(slug)),
  },
  {
    id: "assembly",
    part: "project",
    title: "Land assembly & the deal",
    dek: "How the land was put together, by whom, and what the paper trail says about when.",
    // Corpus-keyed, not facility-keyed (#1969): assembly is screened against the site's OWN
    // extracted record, and it takes no `notApplicable` — speculative assembly PRECEDES the
    // announcement, which is the whole shape of the Lima story. A chapter that went `na` for a
    // facility-less site could never report the assembly that happened before one was disclosed.
    requiredFeeds: ["records"],
    gap: {
      wouldScreen:
        "how the project's land was assembled — the conveyance chain, the buyers of record, and the dates.",
      missingRecord:
        "the recorded deeds and the option or purchase instruments for the campus parcels — none produced into this record.",
      producer: "the county recorder and auditor — recorded instruments are public records",
    },
    references: [
      { label: "Places & parcels", path: "/record/places", requiresFeed: "geo/campus" },
      { label: "Timeline", path: "/timeline", requiresFeed: "timeline" },
    ],
    recordGroups: [...ASSEMBLY_GROUPS],
    probe: (slug) =>
      recordGroupRows(slug, ASSEMBLY_GROUPS) > 0
        ? []
        : [
            "the record carries no conveyance instrument — the land history has not been produced for this site",
          ],
  },
  // --- Part II · The environment ---
  {
    id: "water-supply",
    part: "environment",
    title: "Water supply & consumptive use",
    dek: "How much water the project consumes, against the receiving water's own cited low flows.",
    requiredFeeds: ["hydrology-scenarios"],
    optionalFeeds: ["water-seasonal-field"],
    gap: {
      wouldScreen:
        "how much water this project consumes at buildout — monthly, against the receiving water's cited design low flows.",
      missingRecord:
        "a disclosed cooling method and a metered or contracted water quantity; neither is on the record here.",
      producer:
        "the water utility's contract, a wastewater permit application, or the operator's cooling-plant spec",
    },
    references: [
      { label: "Hydrology", path: "/environment/hydrology" },
      { label: "Seasonal withdrawal", path: "/environment/seasonal", requiresFeed: "water-seasonal-field" },
    ],
    // The design low flows this chapter screens against are read off the receiving water's own
    // permit fact sheets — the NPDES file IS the citation for the floor.
    recordGroups: ["permits-npdes"],
    probe: (slug, facility) =>
      coolingUndisclosed(slug, facility)
        ? contractedDemand(slug)
          ? [
              "cooling method undisclosed — but the water quantity is CONTRACTED, so the figures are a stated account rather than a bracketed range; what stays open is how the heat is rejected, not how much water it takes",
            ]
          : !modelledCampusDraw(slug)
            ? // Neither disclosed method nor disclosed quantity, so nothing was modelled at
              // all — say that, rather than describing a bracket the set does not contain.
              [
                "no campus water draw is on the record — neither a disclosed cooling method nor a metered or contracted quantity — so no buildout is modelled here; what stands is the receiving water's own existing burden",
              ]
            : [
                "cooling method undisclosed — the water figures are a bracketed range across candidate archetypes, not an estimate",
              ]
        : [],
    notApplicable: needsProject,
  },
  {
    id: "discharge",
    part: "environment",
    title: "The discharge & the receiving water",
    dek: "Dilution at the design low flows, and the burden the receiving water already carries.",
    requiredFeeds: ["hydrology-scenarios"],
    optionalFeeds: ["rsei"],
    gap: {
      wouldScreen:
        "the discharge screened against the receiving stream's assimilative capacity at its cited design low flows.",
      missingRecord: "a discharge characterization for this project — none has been filed.",
      producer: "an NPDES permit application and its fact sheet",
    },
    references: [
      { label: "Hydrology", path: "/environment/hydrology" },
      { label: "RSEI / toxics", path: "/environment/rsei", requiresFeed: "rsei" },
    ],
    // The corridor's other dischargers (ECHO's basin inventory + their own permits and orders),
    // and the county release record the chapter reads the arrival against. `permits-pretreatment`
    // is here and not on `water-supply` (#2172): an industrial user's sewer discharge is a load
    // that ARRIVES at the receiving water, metered and limited upstream of the POTW's own outfall,
    // so it belongs to what the stream already carries rather than to what the campus consumes.
    recordGroups: ["permits-npdes", "permits-pretreatment", "enforcement"],
    datasets: ["echo", "rsei"],
  },
  {
    id: "heat",
    part: "environment",
    title: "Heat",
    dek: "The discharge's heat against the reach's temperature criterion at design low flow.",
    requiredFeeds: ["thermal"],
    gap: {
      wouldScreen:
        "how much heat the discharge adds to a reach screened against Ohio's numeric temperature criterion at its design low flows.",
      missingRecord: "a thermal characterization for this project — none exists on the record.",
      producer: "the NPDES application's thermal load sheet, or the permit's §316(a) demonstration",
    },
    references: [{ label: "Thermal / §316(a)", path: "/environment/thermal", requiresFeed: "thermal" }],
    // The corridor's reported effluent temperatures come off the permits themselves, and the set
    // of dischargers screened on the reach is the ECHO basin inventory's.
    recordGroups: ["permits-npdes"],
    datasets: ["echo"],
    notApplicable: needsProject,
  },
  {
    id: "groundwater",
    part: "environment",
    title: "Groundwater & dewatering",
    dek: "The wells within reach of the site's pumping, and where the pumped water went.",
    requiredFeeds: ["drawdown", "dewatering"],
    anyRequired: true,
    gap: {
      wouldScreen:
        "the wells within the drawdown radius, and whether construction dewatering was permitted and where the water went.",
      missingRecord: "a well survey and any dewatering record — neither has been produced.",
      producer: "state well logs, a dewatering permit, and the contractor's discharge records",
    },
    references: [{ label: "Groundwater", path: "/environment/groundwater" }],
    // Both screens stand on the DNR well logs — the county census and the campus dewatering
    // wellfield are two datasets of one published README.
    datasets: ["ohio-waterwells"],
    notApplicable: needsProject,
  },
  {
    id: "stormwater",
    part: "environment",
    title: "Stormwater & the built surface",
    dek: "The runoff a campus-scale impervious surface adds to the design storm.",
    requiredFeeds: ["reach-network"],
    // `campus-floodzone` is BASELINE context (#2373): the FEMA SFHA overlay of the campus parcels.
    // Alone it reads "baseline context only" — the rule `discharge` applies to `rsei` — never
    // `data`, because it screens no runoff.
    optionalFeeds: ["routed-hydrograph", "campus-floodzone"],
    gap: {
      wouldScreen:
        "the runoff a campus-scale impervious surface adds to the design storm, routed down the reach.",
      missingRecord: "the site grading and drainage plan — requested, not produced.",
      producer: "the site plan's grading/drainage sheets and the construction stormwater permit (NOI)",
    },
    references: [
      { label: "Water flow", path: "/environment/flow", requiresFeed: "reach-network" },
      { label: "Watershed map", path: "/environment/map" },
    ],
    // The impervious acreage and the outfall come from the construction stormwater coverage and
    // the site plan set.
    recordGroups: ["permits-npdes", "plans"],
    notApplicable: needsProject,
  },
  {
    id: "air",
    part: "environment",
    title: "Air",
    dek: "The dispersion footprint of the campus's permitted generator fleet.",
    requiredFeeds: ["air-dispersion"],
    optionalFeeds: ["air-dispersion-field", "air-scenarios"],
    gap: {
      wouldScreen: "the dispersion footprint of the campus's permitted backup-generator fleet.",
      missingRecord:
        "an air-permit application for this project's backup generators — none is on the record.",
      producer: "the state air permit application (PTI/Title V) and its emissions tables",
    },
    references: [
      { label: "Air dispersion", path: "/environment/air", requiresFeed: "air-dispersion" },
      { label: "Imagery", path: "/environment/imagery" },
    ],
    // The emission caps, the engine count, and every runtime band come off the air permit file.
    recordGroups: ["permits-epa", "permits-idem"],
    notApplicable: needsProject,
    probe: (slug) => dispersionNotRun(slug),
  },
  // --- Part III · The economy ---
  {
    id: "labor",
    part: "economy",
    title: "Labor & the local baseline",
    dek: "What this economy is before the project — the denominator every jobs claim divides by.",
    requiredFeeds: ["economics-baseline"],
    gap: {
      wouldScreen: "the local labor baseline every jobs claim should be read against.",
      missingRecord: "the county employment baseline — not yet assembled for this site.",
      producer: "BLS QCEW and Census ACS — public series; this gap closes on the next export",
    },
    references: [{ label: "Localized labor baseline", path: "/economy/economics-baseline" }],
    // The baseline is entirely public federal series; the dataset page IS its provenance. A site
    // with WARN closure/layoff notices on its own record shows those beside it.
    recordGroups: ["labor"],
    datasets: ["economics"],
  },
  {
    id: "power",
    part: "economy",
    title: "Power & ratepayers",
    dek: "Whose grid this load lands on, and what it does to the households on the same wires.",
    requiredFeeds: ["grid"],
    optionalFeeds: ["economics-demand-pressure", "energy-burden", "consumer-energy"],
    gap: {
      wouldScreen:
        "the campus's load against the serving utility's, balancing authority's, and state's annual load.",
      missingRecord: "the site's grid backdrop — not yet assembled.",
      producer: "EIA-861/930 — public series; this gap closes on the next export",
    },
    references: [
      { label: "The grid backdrop", path: "/economy/grid", requiresFeed: "grid" },
      { label: "The load & the grid", path: "/reports/the-load-and-the-grid" },
    ],
    // The serving utility, the balancing authority, and all three denominators are EIA-861/930.
    datasets: ["eia"],
    probe: (slug, facility) => {
      if (facility === null)
        return ["no disclosed campus load to size against the grid — the backdrop stands on its own"];
      if (facilityLoadAvailable(slug)) return [];
      if (facility.it_load_mw == null)
        return ["IT demand is undisclosed, so the campus share of utility load remains open"];
      return [
        "the campus load is a screening bracket — the demand-pressure read is withheld until an instrument grounds it",
      ];
    },
  },
  {
    id: "fiscal",
    part: "economy",
    title: "The fiscal trade",
    dek: "What tax revenue is being traded away, for how long, and what the paper trail says.",
    requiredFeeds: [],
    optionalFeeds: ["local-incentives"],
    gap: {
      wouldScreen: "what tax revenue is being traded away and for how long, before the trade is approved.",
      // Reworded at #1993, in the same change that made it false — see `impact_study.py`.
      missingRecord:
        "the county auditor's abatement report and the year-by-year exemption ledger — public records, none produced into this record. Where the agreement itself is on the record it states the TERMS of the trade, never its cost to the taxing bodies.",
      producer: "the county auditor, the school board, and the enterprise-zone/CRA agreement itself",
    },
    references: [],
    // The public money that IS on the record — the loans and awards, plus (#1438) the legislative
    // ACT that granted the trade where one has been read: Wood County's Resolution 23-01249
    // authorizing a 75%/15-year CRA exemption is exactly this chapter's subject. Note what that
    // does and does not close — the resolution AUTHORIZES an agreement it does not contain, so the
    // executed agreement, the school compensation agreements and the auditor's abatement report
    // stay this chapter's named gap and are never scaffolded from the authorization.
    recordGroups: ["finance", "local-legislation"],
    notApplicable: needsProject,
    // Not blind to the record (#1993). `incentive-package` is the one group whose definition is sufficient
    // on its own; `agreements` deliberately does not gate here, because it also holds an NDA and an
    // intergovernmental treatment agreement. The sentence follows what the register says the
    // record HOLDS (an executed agreement, the act that authorized one, or only a draft), and what
    // the State's own registers say about each instrument (`local-incentives`) follows it.
    derive: (slug) => siteFiscalVerdict(slug),
  },
  {
    id: "governance",
    part: "economy",
    title: "Governance & the local record",
    dek: "The ordinances, resolutions, votes, and minutes that approved — or refused — the project.",
    // Corpus-keyed and deliberately NOT project-dependent (#1969). Mansfield is the corpus's
    // first documented data-center REFUSAL: it carries a governance record and no facility at
    // all, and a `needsProject` gate would read that refusal as "nothing to say here" — the
    // exact framing this study exists to refute.
    requiredFeeds: ["records"],
    optionalFeeds: ["meetings"],
    gap: {
      wouldScreen:
        "the public decisions that approved or refused the project — the ordinances, resolutions, roll-call votes, and the minutes that carry them.",
      missingRecord:
        "the legislative instruments and meeting minutes of the deciding bodies — none produced into this record.",
      producer:
        "the municipal clerk, the township trustees, and the county commissioners — R.C. 149.43 records",
    },
    references: [
      { label: "Timeline", path: "/timeline", requiresFeed: "timeline" },
      { label: "Open leads", path: "/leads", requiresFeed: "leads" },
    ],
    recordGroups: [...GOVERNANCE_GROUPS],
    probe: (slug) =>
      recordGroupRows(slug, GOVERNANCE_GROUPS) > 0 || feedRows(slug, "meetings") > 0
        ? []
        : [
            "the record carries no legislative instrument and no minutes — the decision path has not been produced for this site",
          ],
  },
  {
    id: "balance",
    part: "economy",
    title: "The public balance",
    dek: "What the community gives against what it is documented to get — a verdict over the chapters.",
    requiredFeeds: [],
    gap: {
      wouldScreen: "the whole trade on one sheet — headroom given against benefits documented.",
      missingRecord:
        "no record of its own — it synthesizes the other chapters, and none of them has a record to draw on yet.",
    },
    references: [
      { label: "Public balance sheet", path: "/reports/public-balance-sheet" },
      { label: "The economic ledger", path: "/reports/the-economic-ledger" },
    ],
    notApplicable: needsProject,
    derive: (slug) =>
      balanceVerdict(SCREEN_CHAPTER_IDS.map((id) => chapterAvailability(studyChapter(id), slug).status)),
  },
  // --- Part IV · What's missing (annex) ---
  {
    id: "missing",
    part: "annex",
    title: "The gap inventory",
    dek: "Every gap this study names, with the record that would close it and where to send it.",
    requiredFeeds: [],
    gap: { wouldScreen: "—", missingRecord: "—" },
    references: [
      { label: "Open leads", path: "/leads", requiresFeed: "leads" },
      { label: "Open questions", path: "/wiki/open-questions" },
    ],
    derive: () => ({ status: "data", reasons: [] }),
  },
];

/**
 * The curated lead ids tracking a chapter's asks on a site ([] when none are joined) — the
 * annex wiring. Each join says "this chapter's asks are ALREADY TRACKED as these leads":
 * the study's gap panels deep-link the board's own anchors, and the annex inventory lists
 * them under the chapter, so the study and the leads board present ONE set of asks.
 *
 * The curation itself moved home to the Python projector at the feed cutover (#1804 —
 * `watermark.site.impact_study.STUDY_GAP_LEADS`, strictly curated, never a fuzzy keyword
 * match, and validated against the site's own leads feed at export). This is now a thin
 * reader of the shipped row's `lead_ids`; a bundle predating the feed simply has no joins,
 * and its gap panels degrade to the submit CTA alone.
 */
export function studyGapLeads(slug: string, chapterId: string, facilityKey?: string): readonly string[] {
  if (!hasFeed(IMPACT_STUDY_FEED, slug)) return [];
  const key = facilityKey ?? resolveStudyFacility(slug, facilityKey)?.key ?? null;
  const rows = loadFeed<ImpactStudyFeedRow[]>(IMPACT_STUDY_FEED, slug);
  return rows.find((r) => r.chapter === chapterId && r.facility_key === key)?.lead_ids ?? [];
}

/** Look up a chapter def by id (throws on an unknown id — a registry typo, not a data state). */
export function studyChapter(id: string): StudyChapterDef {
  const def = STUDY_CHAPTERS.find((c) => c.id === id);
  if (!def) throw new Error(`Unknown study chapter "${id}"`);
  return def;
}

/** A chapter's 1-based number in the continuous study order (the wayfinding line). */
export function chapterNumber(id: string): number {
  const i = STUDY_CHAPTERS.findIndex((c) => c.id === id);
  if (i < 0) throw new Error(`Unknown study chapter "${id}"`);
  return i + 1;
}

/** The `air-dispersion` fields that say whether a row is a run (`DispersionResult`). */
export interface DispersionRow {
  pollutant?: string;
  available?: boolean;
  screens?: unknown[];
  run?: { state?: string } | null;
}

/** At least one row is an actual dispersion run: `available`, with a screen in it. */
export function hasDispersionRun(rows: readonly DispersionRow[]): boolean {
  return rows.some((r) => r.available === true && (r.screens?.length ?? 0) > 0);
}

/**
 * The air chapter's probe (`impact_study.py` `_dispersion_not_run`). The `air-dispersion` feed
 * exists the moment a site has a facility and a wired permit: its rows carry the model deck's
 * scope and the NAAQS basis whether or not the engine ran. A row is a RUN only when it is
 * `available` and holds at least one screen. The chapter is `data` only when EVERY pollutant
 * the site screens has such a row: one current pollutant must not stand for a site whose other
 * run went stale, since the stale one may be the one over its standard. Otherwise it is
 * `partial` and says which pollutant's run is stale or absent. The inventory is named only
 * where the `air-scenarios` feed carries it.
 */
export function dispersionNotRun(slug: string): string[] {
  const rows = hasFeed("air-dispersion", slug) ? loadFeed<DispersionRow[]>("air-dispersion", slug) : [];
  return dispersionFlags(rows, feedRows(slug, "air-scenarios") > 0);
}

const isRun = (r: DispersionRow): boolean => r.available === true && (r.screens?.length ?? 0) > 0;

/** "the NOx run is" / "the NOx and CO runs are": the subject of a flag sentence. */
const pluralRuns = (pollutants: string[]): string =>
  pollutants.length === 1 ? `the ${pollutants[0]} run is` : `the ${pollutants.join(" and ")} runs are`;

/**
 * Why the air chapter is not `data`; empty when it is (`impact_study.py` `dispersion_flags`).
 * Pure over the feed rows so both languages are held to `study.airFlags.fixture.json`.
 */
export function dispersionFlags(rows: readonly DispersionRow[], hasInventory: boolean): string[] {
  const ran = rows.filter(isRun);
  if (rows.length > 0 && ran.length === rows.length) return [];
  const rest = rows.filter((r) => !isRun(r));
  const stale = rest.filter((r) => r.run?.state === "stale").map((r) => String(r.pollutant));
  const absent = rest.filter((r) => r.run?.state !== "stale").map((r) => String(r.pollutant));
  if (ran.length === 0 && stale.length === 0) {
    const onRecord = hasInventory
      ? "the permit-basis emissions inventory and the dispersion model deck are"
      : "the dispersion model deck is";
    return [
      `${onRecord} on the record, but the dispersion engine has not been run — no concentration is published`,
    ];
  }
  const flags: string[] = [];
  if (stale.length > 0)
    flags.push(
      `${pluralRuns(stale)} stale: the inputs changed after modeling, so the concentrations are withheld until a re-run`,
    );
  if (absent.length > 0) flags.push(`${pluralRuns(absent)} not committed, so no concentration is published`);
  if (ran.length > 0)
    flags.push(
      `the published screen covers only ${ran.map((r) => String(r.pollutant)).join(" and ")}, which says nothing about the rest`,
    );
  return flags;
}

// --- status derivation ---------------------------------------------------------------------

/**
 * A chapter's verdict for a site — feed presence + **row counts** + content probes, never
 * `hasFeed` alone. Reads the same primitives readiness reads, but composes them into a
 * *status*, not a lock (`hasEnough` is deliberately never consulted — the study never locks).
 */
export function chapterAvailability(
  def: StudyChapterDef,
  slug: string,
  facilityKey?: string,
): { status: ChapterStatus; reasons: string[] } {
  const sibling = siblingFor(slug, facilityKey);
  if (sibling) {
    const { status, reasons } = siblingChapter(def, slug, sibling);
    return { status, reasons };
  }
  const facility = resolveStudyFacility(slug, facilityKey);
  if (def.notApplicable?.(slug, facility)) {
    return { status: "na", reasons: [studyNaReason(studyFacilityRows(slug))] };
  }
  // The project chapter takes no `notApplicable` (with no project, it IS the gap). With an ended
  // one it would read `data` over an empty composition, and with a paper mill it would read
  // "no project" over a permitted one. Mirrors `impact_study._availability`.
  const rows = studyFacilityRows(slug);
  if (def.id === "project" && !facilityKey && (endedPrimary(rows) || otherKindPrimary(rows))) {
    return { status: "na", reasons: [studyNaReason(studyFacilityRows(slug))] };
  }
  if (def.derive) return def.derive(slug, facility);

  const present = def.requiredFeeds.filter((f) => feedRows(slug, f) > 0);
  const optionalPresent = (def.optionalFeeds ?? []).filter((f) => feedRows(slug, f) > 0);
  if (present.length === 0 && optionalPresent.length === 0) {
    return { status: "gap", reasons: [chapterGap(def, slug, facility).missingRecord] };
  }
  if (present.length < def.requiredFeeds.length) {
    // `anyRequired` feeds are alternatives (either groundwater screen suffices).
    if (def.anyRequired && present.length > 0) return probeOrData(def, slug, facility);
    const missing = def.requiredFeeds.filter((f) => !present.includes(f));
    return {
      status: "partial",
      reasons:
        present.length === 0
          ? ["baseline context only — the project-side record has not been produced"]
          : missing.map((f) => `no ${f} on the record for this site`),
    };
  }
  return probeOrData(def, slug, facility);
}

function probeOrData(
  def: StudyChapterDef,
  slug: string,
  facility: FacilityItem | null,
): { status: ChapterStatus; reasons: string[] } {
  const flags = def.probe?.(slug, facility) ?? [];
  return flags.length > 0 ? { status: "partial", reasons: flags } : { status: "data", reasons: [] };
}

// --- the chapter model (the feed seam) ------------------------------------------------------

/**
 * The chapter model every study surface renders. Prefers a shipped `impact-study` feed row
 * (the Python seam, now live — #1804); falls back to `composeStudyChapterModel` for a
 * bundle predating the feed. Plain JSON out.
 */
export function studyChapterModel(id: string, slug: string, facilityKey?: string): StudyChapterModel {
  studyChapter(id); // the registry-typo guard throws on an unknown id even on the feed path
  const facility = resolveStudyFacility(slug, facilityKey);
  const key = facilityKey ?? facility?.key ?? null;

  if (hasFeed(IMPACT_STUDY_FEED, slug)) {
    const rows = loadFeed<ImpactStudyFeedRow[]>(IMPACT_STUDY_FEED, slug);
    // Exact (chapter, facility_key) pair — a null key matches only site-level rows
    // (facility_key null), never some other facility's study, and vice versa.
    const row = rows.find((r) => r.chapter === id && r.facility_key === key);
    if (row) return row.model;
  }
  return composeStudyChapterModel(id, slug, facilityKey);
}

/** Whether the bundle ships study rows keyed to this facility — the test for "this facility has
 *  been studied", so a caller never reads another facility's figures through the composer. */
export function hasStudyRows(slug: string, facilityKey: string): boolean {
  return (
    hasFeed(IMPACT_STUDY_FEED, slug) &&
    loadFeed<ImpactStudyFeedRow[]>(IMPACT_STUDY_FEED, slug).some((r) => r.facility_key === facilityKey)
  );
}

/**
 * The TS-composed chapter model — the pre-feed derivation, kept as (a) the fallback for a
 * bundle that ships no `impact-study` feed and (b) the reference derivation the parity gate
 * compares every shipped row against (`study.parity.test.ts`): the Python projector mirrors
 * this path line-for-line, and a divergence is a defect there, not a display choice.
 */
export function composeStudyChapterModel(id: string, slug: string, facilityKey?: string): StudyChapterModel {
  const def = studyChapter(id);
  const facility = resolveStudyFacility(slug, facilityKey);
  const key = facilityKey ?? facility?.key ?? null;
  const sibling = siblingFor(slug, facilityKey);
  if (sibling) return composeSiblingChapter(def, slug, sibling);
  const { status, reasons } = chapterAvailability(def, slug, facilityKey);
  const composed =
    status === "na" ? EMPTY_COMPOSITION : (COMPOSERS[id]?.(slug, facility) ?? EMPTY_COMPOSITION);
  // The chapter-level gap framing renders whenever the chapter IS the finding; probe-level
  // gaps (a bracketed cooling method inside a partial chapter) come from the composer. The
  // curated per-site lead joins ride every gap the chapter renders (one board, one ask) —
  // the same attachment rule the Python projector applies, so a partially-shipped feed
  // (a row missing for one chapter) still composes consistently with its siblings.
  const leadIds = studyGapLeads(slug, id, facilityKey);
  const gaps = (status === "gap" ? [chapterGap(def, slug, facility), ...composed.gaps] : composed.gaps).map(
    (g) => (leadIds.length > 0 && (g.leadIds?.length ?? 0) === 0 ? { ...g, leadIds: [...leadIds] } : g),
  );
  return {
    id,
    facilityKey: key,
    status,
    statusReasons: reasons,
    stats: composed.stats,
    gaps,
    caveats: composed.caveats,
  };
}

type Composition = Pick<StudyChapterModel, "stats" | "gaps" | "caveats">;
const EMPTY_COMPOSITION: Composition = { stats: [], gaps: [], caveats: [] };

/** The cooling-disclosure ask, shared by the water chapter's partial (bracketed) state. */
const COOLING_GAP: StudyGapFinding = {
  wouldScreen: "a single consumptive-draw figure against the receiving water's low-flow floor.",
  missingRecord:
    "any record of how the facility rejects heat — a water contract, a wastewater permit, or a cooling-plant spec; until one surfaces, the water figures stay a bracketed range across candidate archetypes.",
  producer: "the water utility, the wastewater permit file, or the operator's own engineering disclosure",
};

/**
 * The same ask where NOTHING was modelled (#1265). `COOLING_GAP` closes on "the water figures
 * stay a bracketed range across candidate archetypes" — true for a site whose buildout ran across
 * archetypes, false for one whose scenario set is baseline-only, where there are no water figures
 * at all. Naming a range the feed does not contain is the same class of claim as the "worst-case
 * 0.0" this chapter already suppresses, so the no-draw case gets its own copy.
 */
const NO_DRAW_GAP: StudyGapFinding = {
  wouldScreen: "a single consumptive-draw figure against the receiving water's low-flow floor.",
  missingRecord:
    "any record of how the facility rejects heat — a water contract, a wastewater permit, or a cooling-plant spec; until one surfaces there is no quantity to screen, and no buildout is modelled here at all.",
  producer: "the water utility, the wastewater permit file, or the operator's own engineering disclosure",
};

/** The load-instrument ask, shared by the power chapter's screening-bracket state. */
const LOAD_INSTRUMENT_GAP: StudyGapFinding = {
  wouldScreen:
    "the campus's share of the serving utility's, balancing authority's, and state's annual load, from a grounded load figure.",
  missingRecord: "an air permit or interconnection filing that establishes the IT load.",
  producer: "the state air-permit file or the RTO interconnection queue",
};

/**
 * One decimal, unless that would render a real figure as 0 — the peer of `_stat_decimals` in
 * `watermark/site/impact_study.py`, and it must stay identical to it (the parity suite pins the
 * two derivations equal).
 *
 * Every headline stat rounds to one decimal, which suits the magnitudes this study was built on.
 * Sidney's contracted cooling draw is 0.0146 cfs (3.44M gal/yr, `[verified]` in an executed
 * service agreement) and renders as **"0 cfs"** — a reader takes that as *no draw*, which is a
 * different claim from *a very small one* and the wrong one (#1995). A value that would vanish
 * keeps two significant figures instead. Nothing at the old scale moves.
 */
// Moved to ./format alongside `fmtMult`, which now shares the same vanish-guard (#1265).
// Re-exported here so existing importers (and study.test.ts) keep their import path.
export { statDecimals };

function pvStat(
  label: string,
  pv: ProvenancedValue | null | undefined,
  evidence: FigureStatData["evidence"],
  extra?: Partial<FigureStatData>,
): FigureStatData | null {
  if (pv == null || pv.value == null) return null;
  return {
    label,
    value: fmtRanged({ value: pv.value, low: pv.low, high: pv.high }, statDecimals(pv.value)),
    unit: pv.unit ?? undefined,
    evidence,
    source: pv.source ?? undefined,
    ...extra,
  };
}

/**
 * The committed FEMA finding as a caveat, worded as a PARCEL overlay (#2373) — the Python peer is
 * `watermark.site.impact_study._floodzone_caveat`. The campus footprints on the record are whole
 * recorded parcels (West Union's assemblage is 1,016 acres), not building pads, so an
 * intersection says the parcels touch the Special Flood Hazard Area, never that a structure does.
 */
function floodzoneCaveat(fz: CampusFloodzoneFeed): string {
  const inside = fz.in_parcels_zones ?? [];
  const nearby = fz.nearby_zones ?? [];
  const zones = (labels: string[]): string => `Zone${labels.length > 1 ? "s" : ""} ${labels.join(", ")}`;
  const finding =
    inside.length > 0
      ? `the recorded campus parcels intersect the FEMA Special Flood Hazard Area (${zones(inside)})`
      : nearby.length > 0
        ? `the recorded campus parcels intersect no FEMA Special Flood Hazard Area, but ${zones(nearby)} ${nearby.length > 1 ? "lie" : "lies"} within ${fz.nearby_buffer_m} m of them`
        : `the recorded campus parcels intersect no FEMA Special Flood Hazard Area, and none lies within ${fz.nearby_buffer_m} m of them`;
  return (
    `Floodplain [reference]: ${finding}. This is a parcel overlay, not a building footprint — the ` +
    "parcels are the whole recorded assemblage, and no site plan on the record places a structure on " +
    `them. Source: ${fz.firm}; finding committed at ${fz.source_path}.`
  );
}

/** Whether a filed instrument grounds this facility's LOAD. A documented cooling method grounds
 *  the facility and says nothing about its megawatts, so the manifest domain cannot answer this. */
export function loadGrounded(facility: FacilityItem): boolean {
  return facility.it_load_grounding === "permit" || facility.it_load_grounding === "disclosure";
}

/**
 * The `project` chapter's two headline figures, read off one facility row. Split from the composer
 * so the site home can report a facility the study has no row for in the chapter's own words and
 * tags. `grounded` is the caller's: the site's facility domain speaks for the primary facility
 * only, so a second campus passes `loadGrounded` on its own row.
 */
export function projectStats(facility: FacilityItem, grounded: boolean): FigureStatData[] {
  const stats: FigureStatData[] = [];
  const record = facility.infrastructure;
  if (record) {
    stats.push({
      label: record.metric,
      value: String(record.quantity),
      unit: record.unit,
      evidence: "verified",
      sub: record.scope,
      source: record.citation,
    });
  }
  if (facility.design_capacity) {
    stats.push({
      label: "Campus design capacity",
      value: String(facility.design_capacity.mw),
      unit: "MW",
      evidence: "verified",
      sub: "Whole campus including overhead. IT demand and actual draw remain separate.",
      source: facility.design_capacity.citation,
    });
  }
  if (
    facility.it_load_mw != null &&
    facility.it_load_low_mw === facility.it_load_mw &&
    facility.it_load_high_mw === facility.it_load_mw &&
    facility.it_load_grounding === "disclosure"
  ) {
    stats.push({
      label: "IT load",
      value: String(facility.it_load_mw),
      unit: "MW",
      evidence: "verified",
      basis: "grounded",
      sub: "Approximate design capacity. Actual demand remains open.",
      source: facility.it_load_citation ?? undefined,
    });
  } else if (facility.it_load_low_mw != null || facility.it_load_mw != null) {
    const low = facility.it_load_low_mw;
    const high = facility.it_load_high_mw;
    stats.push({
      label: "IT load",
      value:
        low != null && high != null
          ? `${round(low)}–${round(high)}`
          : String(round(facility.it_load_mw ?? low ?? 0)),
      unit: "MW",
      evidence: "inference",
      basis: "modeled",
      sub: grounded
        ? "bracket grounded by an instrument on the record"
        : facility.design_capacity
          ? "IT range inferred from gross capacity and assumed overhead"
          : "screening bracket — no instrument grounds it yet",
      source: facility.air_permit_citation
        ? "air permit (committed)"
        : grounded
          ? "filed disclosure"
          : "screening estimate",
    });
  }
  stats.push({
    label: "Cooling",
    value: facility.cooling_model === "unknown" ? "not disclosed" : facility.cooling_model.replace(/_/g, " "),
    evidence:
      facility.cooling_model === "unknown"
        ? "open"
        : facility.cooling_model_source === "document" || facility.cooling_model_source === "connector"
          ? "verified"
          : "inference",
    sub:
      facility.cooling_model === "dry_air" && facility.equipment?.towers
        ? "Planned phase only. Future cooling remains open."
        : facility.cooling_model_source === "reference"
          ? "an operator claim — a claim is not an instrument"
          : undefined,
  });
  return stats;
}

function composeProject(facility: FacilityItem, grounded: boolean): Composition {
  const caveats: string[] = [];
  if (facility.status === "investigation") {
    caveats.push(
      "Reported, not confirmed: every project-dependent figure in this study is conditional on the project proceeding.",
    );
  }
  return { stats: projectStats(facility, grounded), gaps: [], caveats };
}

/**
 * The per-chapter composers — each a thin read over the existing builders/feeds, producing
 * only headline stats + probe-level gaps + must-render caveats. Bespoke chapter sections
 * (landing in later PRs) render the full screens; the future `impact-study` feed replaces
 * these row-for-row. Chapters without a composer render their status + gap panels alone.
 */
const COMPOSERS: Record<string, (slug: string, facility: FacilityItem | null) => Composition> = {
  project(slug, facility) {
    return facility ? composeProject(facility, facilityLoadAvailable(slug)) : EMPTY_COMPOSITION;
  },

  "water-supply"(slug, facility) {
    if (feedRows(slug, "hydrology-scenarios") === 0) return EMPTY_COMPOSITION;
    const rows = loadFeed<ScenarioResult[]>("hydrology-scenarios", slug);
    const stats: FigureStatData[] = [];
    const worst = rows.reduce<ScenarioResult | null>(
      (a, b) => (a === null || (b.consumptive_loss.value ?? 0) > (a.consumptive_loss.value ?? 0) ? b : a),
      null,
    );
    if (worst) {
      // Only a set that MODELS a campus draw has a worst case. On a baseline-only set the
      // figure is 0.0, and publishing "worst-case consumptive draw: 0.0" would state as a
      // screened result what is really an unscreened question (#1265). The receiving water's
      // low flow below is cited and stands on its own either way.
      if (modelledCampusDraw(slug)) {
        const s = pvStat("Worst-case consumptive draw", worst.consumptive_loss, "inference", {
          basis: "modeled",
          sub: `scenario: ${worst.scenario.name}`,
        });
        if (s) stats.push(s);
      }
      const floor = pvStat("Drought low flow (7Q10)", worst.receiving_7q10, "verified", {
        basis: "grounded",
        sub: worst.receiving_water_name ?? undefined,
      });
      if (floor) stats.push(floor);
    }
    // Both the gap copy and the caveat describe a DRAW. On a baseline-only set there isn't one,
    // so the standard gap's "the water figures stay a bracketed range across candidate
    // archetypes" names a range no row contains, and the caveat's "The draw is set against …"
    // asserts a screening comparison that was never run (#1265). Swap in the no-draw gap and
    // drop the caveat rather than publishing either claim.
    const modelled = modelledCampusDraw(slug);
    const gaps = coolingUndisclosed(slug, facility) ? [modelled ? COOLING_GAP : NO_DRAW_GAP] : [];
    return {
      stats,
      gaps,
      caveats: modelled
        ? [
            "The draw is set against the receiving water's cited design low flow as a worst-case, basin-scale bound — a screening comparison, not a withdrawal claim.",
          ]
        : [],
    };
  },

  discharge(slug) {
    if (feedRows(slug, "hydrology-scenarios") === 0) {
      return {
        stats: [],
        gaps: [],
        caveats: [
          "Only the receiving water's existing burden is on the record here — the project-side discharge screen renders the day a characterization is filed.",
        ],
      };
    }
    const rows = loadFeed<ScenarioResult[]>("hydrology-scenarios", slug);
    const checks = rows.flatMap((r) => r.assimilative);
    if (checks.length === 0) return EMPTY_COMPOSITION;
    const worst = checks.reduce((a, b) => (b.dilution_ratio < a.dilution_ratio ? b : a));
    return {
      stats: [
        {
          label: "Tightest chronic dilution",
          value: fmtMult(worst.dilution_ratio),
          evidence: "verified",
          basis: "grounded",
          sub: `${worst.discharger} → ${worst.receiving_water}`,
          warn: worst.flag === "violation",
        },
      ],
      gaps: [],
      caveats: [],
    };
  },

  stormwater(slug) {
    // Reference-register context, so a caveat and never a stat (the FigureStat contract admits no
    // `reference` tag). Absent ⇒ the chapter is exactly what it was before the finding existed.
    if (feedRows(slug, "campus-floodzone") === 0) return EMPTY_COMPOSITION;
    const caveats = [floodzoneCaveat(loadFeed<CampusFloodzoneFeed>("campus-floodzone", slug))];
    if (feedRows(slug, "reach-network") === 0) {
      caveats.push(
        "Only the floodplain overlay of the campus parcels is on the record here — the runoff screen renders the day the site's grading and drainage plan is produced.",
      );
    }
    return { stats: [], gaps: [], caveats };
  },

  heat(slug) {
    const model = buildThermal(slug);
    if (!model) return EMPTY_COMPOSITION;
    const stats: FigureStatData[] = [];
    if (model.headroomC != null) {
      stats.push({
        label: "Thermal headroom at design low flow",
        value: String(round(model.headroomC, 1)),
        unit: "°C",
        evidence: "inference",
        basis: "modeled",
        sub: model.river,
        warn: model.headroomC <= 0,
      });
    }
    if (model.capacityMw != null) {
      stats.push({
        label: "Reach thermal capacity",
        // Sub-1 MW takes two significant figures (#2376) — the `_stat_decimals` peer in
        // impact_study.py; one decimal rendered Van Wert's 0.03 MW as "0".
        value: String(round(model.capacityMw, statDecimals(model.capacityMw))),
        unit: "MW",
        evidence: "inference",
        basis: "modeled",
      });
    }
    return {
      stats,
      gaps: [],
      caveats: model.ambientGrounded
        ? []
        : [
            "The design ambient is the zone's seasonal criterion standing in, not a measured in-stream temperature — the capacity moves with that choice.",
          ],
    };
  },

  labor(slug) {
    if (feedRows(slug, "economics-baseline") === 0) return EMPTY_COMPOSITION;
    const eb = loadFeed<EconomicBaseline>("economics-baseline", slug);
    const stats: FigureStatData[] = [];
    const emp = pvStat("County employment", eb.latest.total_employment ?? null, "verified", {
      basis: "grounded",
      sub: `${eb.area_name} · ${eb.latest.year}`,
      source: "BLS QCEW",
    });
    if (emp) stats.push(emp);
    return {
      stats,
      gaps: [],
      caveats: [
        "Any jobs claim reads against this baseline as claim vs. denominator — the study never computes a jobs multiplier.",
      ],
    };
  },

  power(slug, facility) {
    const backdrop = buildGridBackdrop(slug);
    if (!backdrop) return EMPTY_COMPOSITION;
    // A county-benchmark utility is a denominator, not the campus's supplier
    // (`SiteProfile.serving_utility_is_county_benchmark`): both stats say so (`impact_study.py`).
    const stats: FigureStatData[] = [
      {
        label: backdrop.countyBenchmark ? "County-benchmark utility" : "Serving utility",
        value: backdrop.utilityName,
        evidence: "verified",
        basis: "grounded",
        sub: backdrop.baName,
      },
    ];
    const utilityShare = backdrop.denominators.find((d) => d.key === "utility")?.sharePct;
    if (backdrop.campus && utilityShare != null) {
      stats.push({
        label: backdrop.countyBenchmark
          ? "Campus share of county-benchmark utility load"
          : "Campus share of utility load",
        value: `${utilityShare.toFixed(2)}%`,
        evidence: "inference",
        basis: "modeled",
        sub: `~${round(backdrop.campus.loadMw)} MW modeled campus draw`,
      });
    }
    const gaps: StudyGapFinding[] = [];
    if (facility !== null && !facilityLoadAvailable(slug)) gaps.push(LOAD_INSTRUMENT_GAP);
    const caveats: string[] = [];
    if (facilityLoadAvailable(slug)) {
      const pressure = buildDemandPressure(slug);
      if (pressure?.caveats) caveats.push(...pressure.caveats);
    }
    if (backdrop.note) caveats.push(backdrop.note);
    return { stats, gaps, caveats };
  },

  // #1993 made this chapter's DERIVE record-aware and left the caveat below asserting the same
  // absence one line further down, at every site whose register #1993 publishes. Gated on the
  // same groups (#2000) — half a fix is how a contradiction survives a correction.
  fiscal(slug, facility) {
    const caveats: string[] = [];
    if (facility?.disclosed_investment_usd != null) {
      const investment = facility.disclosed_investment_usd;
      const amount = investment < 1e8 ? usd(Math.round(investment)) : `$${(investment / 1e9).toFixed(1)}B`;
      const disclosed = `Disclosed investment: ${amount}`;
      // Same gate as the derive: the caveat one line below the verdict must not claim the
      // agreement the verdict just said is missing.
      const standing = fiscalStanding(slug);
      caveats.push(
        siteFiscalVerdict(slug).status === "data"
          ? // The accounting clauses below would deny the filed figure the verdict just stated.
            `${disclosed} — the operator's own figure, separate from the tax paid and tax forgone filed with the State.`
          : standing === "executed"
            ? // No claim that the instruments RECITE this figure: a per-instrument fact this gate
              // cannot see (Troy-Piqua's register says none of its seven instruments carries it).
              `${disclosed} — the operator's own figure. The incentive instruments ARE on the record; what is not is the accounting that would price what the trade cost the taxing bodies.`
            : standing === "authorized"
              ? `${disclosed} — the operator's own figure. The acts that authorize the incentives are on the record; the executed agreement that would fix the trade's terms is not, and neither is the accounting that would price it.`
              : `${disclosed} — the operator's own announcement, not an instrument; the abatement agreement that would price the trade is not on the record.`,
      );
    }
    return { stats: [], gaps: [], caveats };
  },

  // The two corpus-keyed composers (#1969). Each counts ONLY rows in the groups its chapter
  // declares, so a `[verified]` stat exists exactly where `citeGroups` can resolve a destination
  // for it — the citation invariant (`study.evidence.test.ts`) holds by construction rather than
  // by a listed exemption.
  assembly(slug) {
    const rows = recordGroupRows(slug, ASSEMBLY_GROUPS);
    if (rows === 0) return EMPTY_COMPOSITION;
    return {
      stats: [
        {
          label: "Conveyance instruments",
          value: String(rows),
          evidence: "verified",
          basis: "grounded",
          sub: "recorded deeds and assembly instruments on this site's record",
        },
      ],
      gaps: [],
      caveats: [
        "A conveyance chain on the record is what was produced, not what exists — an assembly can run through options, nominees, and unrecorded agreements that no recorder's index will show.",
      ],
    };
  },

  // `meetings` is a STATUS signal for this chapter, never a stat. A minutes count has no
  // destination in the evidence annex's three bands, so asserting one as `[verified]` would be a
  // provenance claim the page can't honour — the precise thing `study.evidence.test.ts` forbids.
  // The site's own meetings surface already carries that count, cited.
  governance(slug) {
    // A `status: draft` record is text circulated before any body moved it — outside this stat's
    // own definition, so it is not counted here (it still publishes, and still lifts the status).
    const instruments =
      feedRows(slug, "records") === 0
        ? 0
        : loadFeed<RecordItem[]>("records", slug).filter(
            (r) => (GOVERNANCE_GROUPS as readonly string[]).includes(r.group) && r.fields?.status !== "draft",
          ).length;
    if (instruments === 0) return EMPTY_COMPOSITION;
    return {
      stats: [
        {
          label: "Legislative instruments",
          value: String(instruments),
          evidence: "verified",
          basis: "grounded",
          sub: "resolutions, ordinances, zoning applications as docketed, and filed court instruments on this site's record",
        },
      ],
      gaps: [],
      caveats: [
        "An instrument on the record says what was moved, not what was decided — some are pending or proposed, and the deliberation that produced any of them lives in minutes and audio that are separate records.",
      ],
    };
  },
};

// --- a second campus (#1837) — mirrors `impact_study._sibling_*` -------------------------------

/**
 * What a chapter would need to screen a second campus. The site-level feeds the chapters read for
 * the primary describe the primary, so a sibling never reads them. The wording says what the
 * record TIES to the project, never that a document does not exist: the site's record may hold
 * one nobody has attributed.
 */
const SIBLING_MISSING: Readonly<Record<string, string>> = {
  "water-supply":
    "a disclosed cooling method and a metered or contracted water quantity; the record ties neither to this project.",
  discharge: "a discharge characterization for this project; the record ties none to it.",
  heat: "a disclosed heat load and discharge for this project; this study has not screened one.",
  groundwater: "a well survey and any dewatering record for this project; the record ties neither to it.",
  stormwater: "the site grading and drainage plan for this project; the record ties none to it.",
  air: "an air-permit application for this project's backup generators; the record ties none to it.",
};
const SIBLING_WATER_METHOD_KNOWN =
  "a metered, contracted or permit-grounded water quantity; the cooling method is disclosed for this project, but the record ties no quantity to it.";
const SIBLING_WATER_STATED =
  "the record states a cooling-water intake for this project, but this study has not screened it against the receiving water";
const SIBLING_WATER_METHOD_OPEN =
  "a record of how this project rejects heat; the record states how much water it takes in, not the cooling method.";
const SIBLING_FISCAL_NONE =
  "the incentive instruments and the exemption ledger for this project; the record ties neither to it.";
const SIBLING_FISCAL_UNSORTED =
  "the incentive instruments and the exemption ledger for this project; the incentive records held for this place are not sorted by project.";
const SIBLING_UNSORTED =
  "counted for the whole place — this study does not sort these instruments by project";
const SIBLING_POWER_NO_LOAD =
  "no load is on the record for this project, so there is nothing to size against the grid — the backdrop describes the place";
const SIBLING_POWER_NOT_SIZED =
  "this project's share of the grid's load has not been computed — the backdrop describes the place";

type SiblingChapter = { status: ChapterStatus; reasons: string[]; composed: Composition };

/** A chapter's gap for a second campus, read off its own row alone. */
function siblingGap(def: StudyChapterDef, slug: string, facility: FacilityItem): StudyGapFinding {
  if (def.id === "air" && facility.air_permit_citation && facility.genset_count) {
    return airGap(def, slug, facility);
  }
  if (def.id === "fiscal") {
    const held = recordGroupRows(slug, FISCAL_GROUPS) + feedRows(slug, "local-incentives");
    return { ...def.gap, missingRecord: held > 0 ? SIBLING_FISCAL_UNSORTED : SIBLING_FISCAL_NONE };
  }
  if (def.id === "water-supply" && facility.cooling_model !== "unknown") {
    return { ...def.gap, missingRecord: SIBLING_WATER_METHOD_KNOWN };
  }
  return { ...def.gap, missingRecord: SIBLING_MISSING[def.id] ?? def.gap.missingRecord };
}

/** The intake an instrument states for this campus, cited and unscreened. `verified` is safe here:
 *  the profile model refuses a `makeup_mgd` whose citation is not. */
function siblingWater(def: StudyChapterDef, facility: FacilityItem): Composition {
  const value = facility.makeup_mgd as number;
  return {
    stats: [
      {
        label: "Stated cooling-water intake",
        value: fmtRanged({ value }, statDecimals(value)),
        unit: "MGD",
        evidence: "verified",
        basis: "grounded",
        source: facility.makeup_citation ?? undefined,
      },
    ],
    gaps:
      facility.cooling_model === "unknown" ? [{ ...def.gap, missingRecord: SIBLING_WATER_METHOD_OPEN }] : [],
    caveats: [],
  };
}

/** The grid backdrop without the primary's load share. The utility is labelled a county
 *  benchmark: it serves the place, and nothing on the record says it supplies this campus. */
function siblingPower(slug: string, facility: FacilityItem): Composition {
  const backdrop = buildGridBackdrop(slug);
  if (!backdrop) return EMPTY_COMPOSITION;
  return {
    stats: [
      {
        label: "County-benchmark utility",
        value: backdrop.utilityName,
        evidence: "verified",
        basis: "grounded",
        sub: backdrop.baName,
      },
    ],
    gaps:
      facility.it_load_mw != null
        ? []
        : [
            {
              ...LOAD_INSTRUMENT_GAP,
              missingRecord:
                "a load figure for this project, and the air permit or interconnection filing that grounds it.",
            },
          ],
    caveats: [],
  };
}

/**
 * One chapter of a second campus's study. Every read here is either the campus's own row or a
 * fact about the place. Hand a site-level screen to this function and it publishes one campus's
 * water under another's name.
 */
function siblingChapter(def: StudyChapterDef, slug: string, facility: FacilityItem): SiblingChapter {
  switch (def.id) {
    case "method":
    case "missing":
      return { status: "data", reasons: [], composed: EMPTY_COMPOSITION };
    case "project": {
      const grounded = loadGrounded(facility);
      const reasons = projectFlags(facility, grounded);
      return {
        status: reasons.length > 0 ? "partial" : "data",
        reasons,
        composed: composeProject(facility, grounded),
      };
    }
    case "water-supply":
      if (facility.makeup_mgd == null) break;
      return { status: "partial", reasons: [SIBLING_WATER_STATED], composed: siblingWater(def, facility) };
    case "labor":
      return { ...chapterAvailability(def, slug), composed: COMPOSERS.labor(slug, facility) };
    case "assembly":
    case "governance": {
      const site = chapterAvailability(def, slug);
      return site.status === "data"
        ? { status: "partial", reasons: [SIBLING_UNSORTED], composed: COMPOSERS[def.id](slug, facility) }
        : { ...site, composed: EMPTY_COMPOSITION };
    }
    case "power":
      if (feedRows(slug, "grid") === 0) break;
      return {
        status: "partial",
        reasons: [facility.it_load_mw == null ? SIBLING_POWER_NO_LOAD : SIBLING_POWER_NOT_SIZED],
        composed: siblingPower(slug, facility),
      };
    case "balance":
      return {
        ...balanceVerdict(
          SCREEN_CHAPTER_IDS.map((id) => siblingChapter(studyChapter(id), slug, facility).status),
        ),
        composed: EMPTY_COMPOSITION,
      };
  }
  return {
    status: "gap",
    reasons: [siblingGap(def, slug, facility).missingRecord],
    composed: EMPTY_COMPOSITION,
  };
}

function composeSiblingChapter(
  def: StudyChapterDef,
  slug: string,
  facility: FacilityItem,
): StudyChapterModel {
  const { status, reasons, composed } = siblingChapter(def, slug, facility);
  return {
    id: def.id,
    facilityKey: facility.key,
    status,
    statusReasons: reasons,
    stats: composed.stats,
    gaps: status === "gap" ? [siblingGap(def, slug, facility), ...composed.gaps] : composed.gaps,
    caveats: composed.caveats,
  };
}

// --- the record behind a chapter (#1885) -----------------------------------------------------

/**
 * The evidence a chapter can actually hand a reader — "the record behind this chapter".
 *
 * Three bands, in the order the annex renders them. Every entry is a destination this site
 * really builds; `cite.ts` drops anything it can't resolve, so an empty band means the record
 * genuinely isn't here, not that the link broke.
 */
export interface StudyChapterEvidence {
  /** Record-group indexes with rows on this site (the declared `recordGroups`). */
  groups: CitedGroup[];
  /** Leaf records/documents the chapter's own feeds name in their citations — derived, not
   *  curated, so a peer's chapter cites the peer's sources with no per-site list to maintain. */
  sources: CitedSource[];
  /** Published reference datasets the site owns (the declared `datasets`). */
  datasets: CitedSource[];
}

/** Whether a chapter offers a reader any resolving evidence link at all. */
export function hasChapterEvidence(evidence: StudyChapterEvidence): boolean {
  return evidence.groups.length + evidence.sources.length + evidence.datasets.length > 0;
}

/**
 * Resolve a chapter's evidence for a site (#1885).
 *
 * **Why this is not on `StudyChapterModel`.** The model is byte-locked to the Python projector
 * by the parity gate (`study.parity.test.ts` — the shipped `impact-study` row must equal the TS
 * derivation exactly), so adding a field here would silently invalidate every committed bundle
 * until all 26 are re-exported. Evidence is also a different axis from a verdict: it is a join
 * over feeds the chapter sections already read raw, at render, in the same `runWithSite` scope.
 * Folding it into the feed is a clean follow-up — mirror it in `watermark.site.impact_study`,
 * bump the contract, re-export — and this function is deliberately shaped as that future row.
 *
 * The `na` chapters (project-dependent, no project disclosed) resolve to nothing: there is no
 * screen, so there is no record behind it, and offering the site's record groups anyway would
 * dress an empty chapter in someone else's evidence.
 */
export function studyChapterEvidence(
  chapterId: string,
  slug: string,
  opts: {
    facilityKey?: string;
    /** The site's MDX note for this chapter, raw. Its authored `<Cite>`s join the annex so
     *  the block lists everything the page links, not just the machine-derived half. */
    noteBody?: string;
  } = {},
): StudyChapterEvidence {
  const { facilityKey, noteBody } = opts;
  const def = studyChapter(chapterId);
  const empty: StudyChapterEvidence = { groups: [], sources: [], datasets: [] };
  if (chapterAvailability(def, slug, facilityKey).status === "na") return empty;

  // Two source axes, deduped into one list. AUTHORED first (a human named it in the prose, so
  // it is the most specific thing the chapter cites), then DERIVED: the citations of exactly
  // the feeds this chapter declares it reads — never the whole bundle, so an air permit can't
  // surface under the labor baseline. A feed absent from the bundle contributes nothing.
  const sources = new Map<string, CitedSource>();
  // Declared datasets first; an authored `<Cite dataset>` joins this band rather than the leaf
  // list, so the annex's three bands stay one kind each however the citation was written.
  const datasets = new Map<string, CitedSource>();
  const add = (source: CitedSource): void => {
    const bucket = source.kind === "reference" ? datasets : sources;
    bucket.set(`${source.kind}:${source.key}`, source);
  };
  for (const declared of def.datasets ?? []) {
    const dataset = citeDataset(declared, slug);
    if (dataset) add(dataset);
  }
  for (const source of noteBody ? citedSourcesInNote(noteBody, slug) : []) add(source);
  for (const feed of [...def.requiredFeeds, ...(def.optionalFeeds ?? [])]) {
    if (!hasFeed(feed, slug)) continue;
    for (const source of citedSourcesIn(loadFeed<unknown>(feed, slug), slug)) add(source);
  }
  return {
    groups: citeGroups(def.recordGroups ?? [], slug),
    sources: [...sources.values()],
    datasets: [...datasets.values()],
  };
}

// --- TOC / hrefs / rollups -------------------------------------------------------------------

/** Publication is separate from campus sizing. A plant never owns the place's chapters. */
export function chapterFacility(slug: string): FacilityItem | null {
  const primary = primaryFacility(studyFacilityRows(slug));
  return primary && !isSecondaryFacility(primary) ? primary : null;
}

export function studyFacilities(slug: string): FacilityItem[] {
  const first = chapterFacility(slug);
  return first ? [first, ...studySiblings(slug)] : studySiblings(slug);
}

/** Every published study has a facility key. Compact studies use chapter anchors.
 * Unpublished, facility-less previews can only refer back to the place. */
export function studyHref(slug: string, chapterId?: string, facilityKey?: string): string {
  const primary = chapterFacility(slug);
  const key = facilityKey ?? primary?.key;
  if (!key || !resolveStudyFacility(slug, key)) return siteBase(slug);
  const root = `${siteBase(slug)}/study/f/${key}/`;
  if (!chapterId) return root;
  return key === primary?.key ? root + chapterId : `${root}#${chapterId}`;
}

export interface StudyTocChapter {
  def: StudyChapterDef;
  num: number;
  status: ChapterStatus;
  reasons: string[];
  href: string;
  /** The local assessments this chapter hosts at this site (usually none). */
  modules: StudyTocModule[];
}

export interface StudyTocModule {
  id: string;
  title: string;
  status: StudyModuleModel["status"];
  reasons: string[];
  href: string;
}

export interface StudyTocPart {
  part: StudyPart;
  chapters: StudyTocChapter[];
}

/** The whole study's table of contents for a site — parts, chapters, verdicts, hrefs. The
 *  cover's verdict strip and the annex rollup read this (never raw feeds).
 *
 *  Verdicts come from `studyChapterModel` — the SAME read a chapter page makes (the shipped
 *  `impact-study` row, the composer only as fallback) — so the cover and the chapter it links
 *  to are one fact read once, not two derivations a parity test holds together. */
export function studyToc(slug: string, facilityKey?: string): StudyTocPart[] {
  const siblingKey = siblingFor(slug, facilityKey)?.key;
  return STUDY_PARTS.map((part) => ({
    part,
    chapters: STUDY_CHAPTERS.filter((c) => c.part === part.id).map((def) => {
      const { status, statusReasons } = studyChapterModel(def.id, slug, facilityKey);
      return {
        def,
        num: chapterNumber(def.id),
        status,
        reasons: statusReasons,
        href: studyHref(slug, def.id, siblingKey),
        modules: studyModules(slug, def.id, facilityKey).map((m) => ({
          id: m.id,
          title: m.title,
          status: m.status,
          reasons: m.statusReasons,
          href: `${studyHref(slug, def.id)}#${studyModuleAnchor(m.id)}`,
        })),
      };
    }),
  }));
}

/** One sentence of the cover's fallback summary: a verdict, its lead-in, and the chapters under it. */
export interface StudyCoverLine {
  status: ChapterStatus;
  /** Bold lead-in ("On the record"). */
  lead: string;
  /** What the verdict means for the reader, written for a list of chapters to follow. */
  text: string;
  chapters: StudyTocChapter[];
}

const COVER_LINE_COPY: Record<ChapterStatus, (n: number) => { lead: string; text: string }> = {
  data: (n) => ({
    lead: "On the record",
    text: `${n} ${n === 1 ? "chapter stands" : "chapters stand"} on the public record as it is:`,
  }),
  partial: (n) => ({
    lead: "In part",
    text: `${n} ${n === 1 ? "chapter is" : "chapters are"} answered only in part, and each says which part:`,
  }),
  gap: (n) => ({
    lead: "Open",
    text: `${n} ${n === 1 ? "chapter is" : "chapters are"} held open by a record that has not been produced, and each names that record:`,
  }),
  na: (n) => ({
    lead: "Watching",
    text: `${n} ${n === 1 ? "chapter waits" : "chapters wait"} on a disclosed project and will be computed the day one is on the record:`,
  }),
};

/**
 * The cover's FALLBACK summary, for a site whose abstract (`_cover.mdx`) nobody has written.
 *
 * It is assembled, not authored: one line per verdict the study actually uses, each listing
 * its chapters in reading order. It restates the verdicts `studyToc` already carries and adds
 * no claim of its own, so it can never say more than the chapters do. An authored abstract
 * always wins; the cover renders this only in its absence.
 */
export function studyCoverSummary(toc: readonly StudyTocPart[]): StudyCoverLine[] {
  const all = toc.flatMap((p) => p.chapters);
  return (["data", "partial", "gap", "na"] as const)
    .map((status) => ({ status, chapters: all.filter((ch) => ch.status === status) }))
    .filter((g) => g.chapters.length > 0)
    .map((g) => ({ ...g, ...COVER_LINE_COPY[g.status](g.chapters.length) }));
}

/** The cover's line on local assessments: what it says, and the modules it lists. */
export interface StudyCoverLocalLine {
  lead: string;
  text: string;
  modules: StudyTocModule[];
}

/**
 * The cover's one line on the site's local assessments, or `null` where it carries none.
 *
 * Like `studyCoverSummary` it is assembled from `studyToc` and restates what the chapters
 * already show. Unlike it, it renders beside an authored abstract too: an abstract is written
 * once and does not know which local assessments the record has since triggered. A site with
 * none gets no line at all, never a "none apply here".
 */
export function studyCoverLocalLine(toc: readonly StudyTocPart[]): StudyCoverLocalLine | null {
  const modules = toc.flatMap((p) => p.chapters.flatMap((ch) => ch.modules));
  if (modules.length === 0) return null;
  const n = modules.length;
  return {
    lead: "Local to this site",
    text: `${n} ${n === 1 ? "assessment applies" : "assessments apply"} here because a cited record puts ${n === 1 ? "its" : "their"} subject at this site:`,
    modules,
  };
}

/** What a not-yet-promoted site's landing page can show of its study: the shipped verdicts. */
export interface StudyPreview {
  toc: StudyTocPart[];
  summary: { data: number; partial: number; gap: number; na: number; total: number };
  /** Whether a project is on the record here — the preview's framing turns on it, as the cover's does. */
  hasFacility: boolean;
  /**
   * The facility on the record when it is not one the study takes (a paper mill, #2418), else
   * `null`. `hasFacility` is false for it, and "no project on record" would be false too, so
   * the landing page names it.
   */
  otherFacility: { name: string; label: string; wastewater: string } | null;
}

/**
 * The study's verdicts for a site whose chapter pages are NOT built — or `null` when there is
 * nothing shipped to show.
 *
 * A non-selectable site publishes only its landing page, but its bundle (where one is exported)
 * already carries the `impact-study` rows. This reads those rows and nothing else. Two limits,
 * both deliberate:
 *
 * - **No bundle, or no `impact-study` feed ⇒ `null`**, through the same `manifestOrNull` seam the
 *   cross-site directory uses. A build that did not export this site says nothing about its
 *   study rather than guessing.
 * - **Shipped rows only — never the TS composer.** `studyToc` falls back to composing a verdict
 *   from raw feeds; on a selectable site the parity gate holds that fallback to the shipped row.
 *   No such gate covers a preview, so a chapter with no shipped row voids the whole preview
 *   instead of being filled in.
 *
 * The reasons are projected to reader wording here, since no chapter page will do it later.
 */
export function studyPreview(slug: string): StudyPreview | null {
  const manifest = manifestOrNull(slug);
  if (!manifest?.feeds.some((f) => f.name === IMPACT_STUDY_FEED)) return null;
  const rows = loadFeed<ImpactStudyFeedRow[]>(IMPACT_STUDY_FEED, slug);
  // When infrastructure is first in the feed, use the campus's own keyed rows.
  const facilities = studyFacilityRows(slug);
  const primary = primaryFacility(facilities);
  const supporting = primary && isSecondaryFacility(primary);
  const facility = supporting ? siblingCampuses(facilities)[0] : resolveStudyFacility(slug);
  if (supporting && !facility) return null;
  const key = facility?.key ?? null;
  const summary = { data: 0, partial: 0, gap: 0, na: 0, total: STUDY_CHAPTERS.length };
  const toc: StudyTocPart[] = [];
  for (const part of STUDY_PARTS) {
    const chapters: StudyTocChapter[] = [];
    for (const def of STUDY_CHAPTERS.filter((c) => c.part === part.id)) {
      const row = rows.find((r) => r.chapter === def.id && r.facility_key === key);
      if (!row) return null;
      summary[row.model.status] += 1;
      chapters.push({
        def,
        num: chapterNumber(def.id),
        status: row.model.status,
        reasons: row.model.statusReasons.map((r) => readerText(r)),
        href: studyHref(slug, def.id, facility?.key),
        // A preview lists chapter verdicts only: the chapter pages a module would anchor
        // into are not built for a site that is not selectable.
        modules: [],
      });
    }
    toc.push({ part, chapters });
  }
  const other = supporting ? null : otherKindPrimary(facilities);
  return {
    toc,
    summary,
    hasFacility: !!facility,
    otherFacility: other
      ? {
          name: other.name,
          label: facilityKindLabel(facilityKind(other)),
          wastewater: wastewaterDescription(other),
        }
      : null,
  };
}

/** The verdict rollup for home cards: "N on the record · n partial · n chapters with gaps". */
export function studyStatusSummary(
  slug: string,
  facilityKey?: string,
): { data: number; partial: number; gap: number; na: number; total: number } {
  const out = { data: 0, partial: 0, gap: 0, na: 0, total: STUDY_CHAPTERS.length };
  for (const def of STUDY_CHAPTERS) {
    out[studyChapterModel(def.id, slug, facilityKey).status] += 1;
  }
  return out;
}

/** Count each tracked question once, whether linked from chapters or listed separately.
 * The reference feed also carries other sites' hypothesis threads. */
export function studyInventory(slug: string) {
  const rows = studyToc(slug)
    .flatMap((p) => p.chapters)
    .filter((ch) => ch.def.id !== "missing" && ch.status !== "na")
    .map((ch) => {
      const m = studyChapterModel(ch.def.id, slug);
      return {
        num: ch.num,
        title: ch.def.title,
        href: ch.href,
        status: ch.status,
        reasons: ch.reasons,
        // A local assessment's asks are inventoried under the chapter that hosts it.
        gaps: [...m.gaps, ...studyModules(slug, ch.def.id).flatMap((mod) => mod.gaps)],
        leadIds: studyGapLeads(slug, ch.def.id),
      };
    })
    .filter((r) => r.gaps.length > 0 || r.leadIds.length > 0);
  const claimed = new Set(rows.flatMap((r) => [...r.leadIds, ...r.gaps.flatMap((g) => g.leadIds ?? [])]));
  const openQuestions = hasFeed("open-questions", slug)
    ? siteOpenQuestions(loadFeed<OpenQuestionItem[]>("open-questions", slug), slug).filter(
        (q) => !claimed.has(q.id),
      )
    : [];
  const count = claimed.size + openQuestions.length;
  const gaps = rows.reduce((sum, row) => sum + row.gaps.length, 0);
  const summary = `${gaps} chapter ${gaps === 1 ? "gap" : "gaps"} · ${count} open ${count === 1 ? "question" : "questions"}`;
  return { rows, openQuestions, summary };
}
