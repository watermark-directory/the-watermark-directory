/**
 * What a site's home says the record found (#2522): one block per facility, and one for the place.
 *
 * The home used to answer "what is happening here?" with a status chip and a tally of files, both
 * about the primary facility only. This module composes the answer from feeds the bundle already
 * ships. There is deliberately no roll-up feed: every figure here is **lifted, not recomputed**,
 * from the chapter model (or the enclave page's feed) that publishes it, so the home cannot state
 * a number, or a tag, its own chapter does not. A second copy of those figures in a new feed is
 * the thing that could drift.
 *
 * Four rules:
 *
 *  - **A facility's figures are its own.** A study row is read for a facility only when the row is
 *    keyed to it. Until the study covers every facility (#1837) that is the primary one, and
 *    another campus says "not computed" rather than borrowing the primary's water or power. The
 *    day a bundle ships rows for a second key, its figures appear with no change here.
 *  - **What a block leads with depends on the kind.** Only a kind in `STUDY_PROJECT_KINDS` can
 *    reach a campus figure, through {@link campusToSize}. An ended project, and a kind with no
 *    figures defined, is reported and not sized.
 *  - **Nothing is added up across facilities.**
 *  - **A missing figure is a row that says so.** The slots are declared per kind, and an unfilled
 *    slot renders as `[open]`; it is never dropped.
 *
 * NOT client-safe (reads the bundle) — pages render these plain objects at build.
 */
import { hasFeed, loadFeed } from "./bundle";
import { type CitedSource, citedSourcesIn, citeDocument, citeRecord } from "./cite";
import { DC_TYPES } from "./endUse";
import { campusToSize, facilityKind, facilityKindLabel, isEndedFacilityStatus } from "./facility";
import {
  type EnclaveFeed,
  type FacilityItem,
  type FacilityStatus,
  evidenceKind,
  type OpenQuestionItem,
  siteOpenQuestions,
  type TimelineEntry,
} from "./feeds";
import { siteBase } from "./routes";
import { facetAvailable, facetOfferedAt } from "./readiness";
import { readerText } from "./readerText";
import {
  hasStudyRows,
  projectStats,
  readerChapterModel,
  STUDY_BASELINE_ANCHOR,
  studyBaseline,
  studyChapter,
  studyChapterModel,
  studyHref,
} from "./study";
import type { FigureStatData } from "./viz";

/** One headline figure, or the statement that it is missing. */
export interface HomeFigure {
  stat: FigureStatData;
  /** True when the slot is unfilled: `stat` then carries the words and an `open` tag. */
  missing: boolean;
  /** Where the figure is published (pre-deploy-base), or `null` when no page is built for it. */
  href: string | null;
  /** The title of that page. */
  from: string | null;
}

/** A sourced statement about a facility: the record's own citation, and the links it resolves to. */
export interface HomeSource {
  label: string;
  text: string;
  links: CitedSource[];
}

export interface FacilityFindings {
  key: string;
  name: string;
  /** "Data center", "Federal installation", "Paper mill". */
  kind: string;
  status: FacilityStatus;
  /** Ended projects only: the furthest stage reached. */
  reached: FacilityStatus | null;
  /** `null` ⇒ not on the record. */
  operator: string | null;
  /** `null` ⇒ not on the record; `undefined` ⇒ the question does not apply to this kind. */
  endUse: string | null | undefined;
  figures: HomeFigure[];
  /** Why the block carries no figures, or carries unscreened ones. */
  note: string | null;
  sources: HomeSource[];
}

/**
 * A figure slot: the label shown while it is empty, the chapter that publishes the figure, and
 * which of that chapter's stats fills it. Matched on the chapter's own label, so a reworded stat
 * would empty the slot in silence; `homeFindings.test.ts` accounts for every label these chapters
 * ship so that it fails instead.
 */
export interface FigureSlot {
  chapter: string;
  label: string;
  match: RegExp;
}

/** What a data-center block leads with: size, cooling, water, and what it asks of the grid. */
export const DATA_CENTER_SLOTS: readonly FigureSlot[] = [
  { chapter: "project", label: "IT load", match: /^IT load$/ },
  { chapter: "project", label: "Cooling", match: /^Cooling$/ },
  { chapter: "water-supply", label: "Water draw", match: /^Worst-case consumptive draw$/ },
  {
    chapter: "power",
    label: "Share of utility load",
    match: /^Campus share of (county-benchmark )?utility load$/,
  },
];

/** The place block's figures that come from a chapter's place baseline (#2419). */
export const PLACE_BASELINE_SLOTS: readonly FigureSlot[] = [
  { chapter: "water-supply", label: "Reported water withdrawal", match: /^Reported withdrawal, \d{4}$/ },
  { chapter: "heat", label: "Low flow in the river", match: /^Lowest 7-day flow, once in 10 years$/ },
  { chapter: "groundwater", label: "Water wells on file", match: /^Water wells on file$/ },
  { chapter: "air", label: "Reported air releases", match: /^Reported air releases$/ },
];

/** The place block's figures that come from a chapter's own stats: both describe the place. */
export const PLACE_CHAPTER_SLOTS: readonly FigureSlot[] = [
  { chapter: "power", label: "Serving utility", match: /^(Serving|County-benchmark) utility$/ },
  { chapter: "labor", label: "County employment", match: /^County employment$/ },
];

const NOT_ON_RECORD = "not on the record";
const NOT_COMPUTED = "not computed";

function missingFigure(label: string, value: string, href: string | null, from: string | null): HomeFigure {
  return { stat: { label, value, evidence: "open" }, missing: true, href, from };
}

function fill(
  slot: FigureSlot,
  stats: readonly FigureStatData[],
  href: string | null,
  empty = NOT_ON_RECORD,
): HomeFigure {
  const from = href ? studyChapter(slot.chapter).title : null;
  const stat = stats.find((s) => slot.match.test(s.label));
  // A chapter can publish an absence as a stat ("Cooling: not disclosed", `open`).
  return stat
    ? { stat, missing: stat.evidence === "open", href, from }
    : missingFigure(slot.label, empty, href, from);
}

/**
 * A facility's study chapter, or `null` while no page is built for it. Only the primary's study
 * has pages; `/study/f/<facility-key>/…` is reserved and unbuilt (#1837). This is the one line to
 * change when those routes land.
 */
export function facilityStudyHref(slug: string, facility: FacilityItem, chapterId: string): string | null {
  return facility.is_primary ? studyHref(slug, chapterId) : null;
}

function dataCenterFigures(
  slug: string,
  facility: FacilityItem,
  rows: readonly FacilityItem[],
): Pick<FacilityFindings, "figures" | "note"> {
  const sized = campusToSize(rows)?.key === facility.key;
  if (sized || hasStudyRows(slug, facility.key)) {
    return {
      figures: DATA_CENTER_SLOTS.map((slot) =>
        fill(
          slot,
          readerChapterModel(studyChapterModel(slot.chapter, slug, facility.key)).stats,
          facilityStudyHref(slug, facility, slot.chapter),
        ),
      ),
      note: null,
    };
  }
  // No study row is keyed to this facility: say what its own row states, and compute nothing.
  const own = projectStats(facility, facility.air_permit_citation != null);
  return {
    figures: DATA_CENTER_SLOTS.map((slot) =>
      slot.chapter === "project" ? fill(slot, own, null) : fill(slot, [], null, NOT_COMPUTED),
    ),
    note: "The impact study here covers the site's main project so far. It has not worked out water or power for this one.",
  };
}

const ENCLAVE_ROUTE = "/environment/enclave";

/** A federal installation leads with its own registers, never with campus math it has none of. */
function enclaveFigures(slug: string): Pick<FacilityFindings, "figures" | "note"> {
  if (!hasFeed("enclave", slug)) return { figures: [], note: null };
  const e = loadFeed<EnclaveFeed>("enclave", slug);
  const offered = facetOfferedAt(slug, ENCLAVE_ROUTE);
  const href = offered ? `${siteBase(slug)}${ENCLAVE_ROUTE}` : null;
  const from = offered ? "The federal enclave" : null;
  const figure = (
    label: string,
    value: number | null | undefined,
    unit: string,
    sub?: string,
    source?: string,
  ): HomeFigure =>
    value == null
      ? missingFigure(label, NOT_ON_RECORD, href, from)
      : {
          stat: {
            label,
            value: value.toLocaleString("en-US"),
            unit,
            evidence: "verified",
            basis: "grounded",
            sub,
            source,
          },
          missing: false,
          href,
          from,
        };
  const land = e.land;
  // The record states the installation's extent; the register's polygon is a partial footprint
  // where the two disagree, so it is named beside the figure and never stands in for it silently.
  const landFigure =
    land?.record_acres != null
      ? figure(
          "Land",
          land.record_acres,
          "acres",
          `the federal land register maps ${land.register_acres.toLocaleString("en-US")}`,
          "grounding record",
        )
      : figure("Land mapped", land?.register_acres, "acres", undefined, land?.register_name);
  return {
    figures: [
      landFigure,
      figure(
        "People on its own water systems",
        e.water.population_served,
        "people",
        `${e.water.systems.length} public water ${e.water.systems.length === 1 ? "system" : "systems"}`,
        "EPA SDWIS",
      ),
      figure("Water withdrawn", e.water.withdrawal_mgd, "MGD"),
      figure("Electric load", e.power.load_mw, "MW"),
    ],
    note: null,
  };
}

/** The figures one facility leads with, by kind and stage, or the sentence that says why none. */
export function facilityFigures(
  slug: string,
  facility: FacilityItem,
  rows: readonly FacilityItem[],
): Pick<FacilityFindings, "figures" | "note"> {
  if (facility.status === "decommissioned" && facilityKind(facility) === "steam_electric_station") {
    return {
      figures: [],
      note: "The station was decommissioned. Its historical water use is excluded from campus demand.",
    };
  }
  if (isEndedFacilityStatus(facility.status)) {
    return {
      figures: [],
      note: `This project was ${facility.status}. What was proposed stays on the record, and nothing is computed for it.`,
    };
  }
  const kind = facilityKind(facility);
  if (kind === "data_center") return dataCenterFigures(slug, facility, rows);
  if (kind === "federal_installation") return enclaveFigures(slug);
  return {
    figures: [],
    note: `This is ${facilityKindLabel(kind)}, not a data center. We report what its own permits state and compute no load or water demand for it.`,
  };
}

function sourceOf(label: string, text: string | null | undefined, slug: string): HomeSource[] {
  // The notes carry markdown emphasis, and the page prints them as plain text.
  return text
    ? [{ label, text: readerText(text).replaceAll("**", ""), links: citedSourcesIn(text, slug) }]
    : [];
}

/**
 * The citations behind what a block states: the stage it ended at, the operator, the end use.
 * `disclosure_citation` is a long working note about figures the block does not show, so it is
 * printed only for a facility with nothing else to say how it came to be on the record.
 */
function facilitySources(slug: string, f: FacilityItem): HomeSource[] {
  const cited = [
    ...sourceOf("Stage", f.status_citation, slug),
    ...sourceOf("Operator", f.operator_citation, slug),
    ...sourceOf("End use", f.end_use_citation, slug),
  ];
  return cited.length > 0 ? cited : sourceOf("On the record from", f.disclosure_citation, slug);
}

/** One block per facility on the site's record, the primary first. `[]` for a place with none. */
export function facilityFindings(slug: string): FacilityFindings[] {
  const rows = hasFeed("facility", slug) ? loadFeed<FacilityItem[]>("facility", slug) : [];
  const ordered = [...rows].sort((a, b) => Number(b.is_primary) - Number(a.is_primary));
  return ordered.map((f) => {
    const kind = facilityKind(f);
    const kindWords = facilityKindLabel(kind).replace(/^an? /, "");
    return {
      key: f.key,
      name: f.name,
      kind: kindWords.charAt(0).toUpperCase() + kindWords.slice(1),
      status: f.status,
      reached: f.status_reached ?? null,
      operator: f.operator ?? null,
      // Forbidden on any other kind at the model level, so its absence there is not a gap.
      endUse: kind === "data_center" ? (DC_TYPES.find((t) => t.key === f.end_use)?.label ?? null) : undefined,
      ...facilityFigures(slug, f, rows),
      sources: facilitySources(slug, f),
    };
  });
}

export interface HomeEvent {
  date: string;
  title: string;
  category: string;
  evidence: "verified" | "inference";
  /** The record or document the date was read from, when this site has a page for it. */
  source: CitedSource | null;
}

export interface PlaceFindings {
  figures: HomeFigure[];
  questions: OpenQuestionItem[];
  /** How many open questions `questions` was cut from. */
  questionTotal: number;
  events: HomeEvent[];
  /** The timeline page, or `null` where the site builds none. */
  timelineHref: string | null;
  leadsHref: string;
}

/** How many questions and events the block shows before handing off to their own pages. */
export const PLACE_LIST_LIMIT = 3;

/**
 * What belongs to the place and to no single facility: the baseline, the open questions, and the
 * latest dated events. `today` (`YYYY-MM-DD`) keeps a scheduled date, such as the close of a
 * comment window, from being listed as something that has happened.
 */
export function placeFindings(slug: string, today: string): PlaceFindings {
  const baseline = PLACE_BASELINE_SLOTS.flatMap((slot) => {
    // No baseline block means none is defined yet, which is not a finding (`studyBaseline`).
    const b = studyBaseline(slug, slot.chapter);
    return b ? [fill(slot, b.stats, `${studyHref(slug, slot.chapter)}#${STUDY_BASELINE_ANCHOR}`)] : [];
  });
  const chapters = PLACE_CHAPTER_SLOTS.map((slot) =>
    fill(
      slot,
      readerChapterModel(studyChapterModel(slot.chapter, slug)).stats,
      studyHref(slug, slot.chapter),
    ),
  );
  // Leads only: a hypothesis thread is a synthesized prompt, and the block links to the leads board.
  const questions = (
    hasFeed("open-questions", slug)
      ? siteOpenQuestions(loadFeed<OpenQuestionItem[]>("open-questions", slug), slug)
      : []
  ).filter((q) => q.origin === "lead");
  const entries = hasFeed("timeline", slug) ? loadFeed<TimelineEntry[]>("timeline", slug) : [];
  const events = entries
    .filter((e) => /^\d{4}/.test(e.date) && e.date <= today)
    .sort((a, b) => b.date.localeCompare(a.date))
    .slice(0, PLACE_LIST_LIMIT)
    .map((e) => ({
      date: e.date,
      title: e.title,
      category: e.category.replace(/_/g, " "),
      evidence: evidenceKind(e.citation),
      source: citeRecord(e.source, slug) ?? (e.source_doc_rel ? citeDocument(e.source_doc_rel, slug) : null),
    }));
  return {
    figures: [...baseline, ...chapters],
    // Feed order, which is the order of the site's committed leads file. Nothing is ranked here.
    questions: questions.slice(0, PLACE_LIST_LIMIT),
    questionTotal: questions.length,
    events,
    timelineHref: facetAvailable(slug, "timeline") ? `${siteBase(slug)}/timeline` : null,
    leadsHref: `${siteBase(slug)}/leads`,
  };
}
