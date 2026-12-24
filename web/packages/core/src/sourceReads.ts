/**
 * Everything the site has done with one source document — the data behind the unified
 * document + record page (`/doc/<handle>/`).
 *
 * The pipeline is ingest → extract → analyze, and a document's page should show how far down it
 * that file has travelled: whether we hold it, what was read out of it and from which pages, and
 * what the rest of the site then built on those reads. Each of those was already in the bundle,
 * in a different feed, keyed on the same `data/documents` rel:
 *
 *  - **records** name their source in `source_doc_rel` and locate the read in `citation.page(s)`;
 *  - **timeline** entries carry the same `source_doc_rel` join;
 *  - **exhibits** name the file they slice in `source`.
 *
 * So this module reads nothing new and needs no `CONTRACT_VERSION` bump. It only inverts three
 * joins that already existed, once per site.
 *
 * Gated like every per-site read: a feed whose facet is locked for this site contributes nothing,
 * so the page can never draw a link into a route the site doesn't build.
 *
 * NOT client-safe (`siteSourceReads` reads the bundle). The page-span helpers and `sourceStages`
 * are pure.
 */
import { activeSite, hasFeed, loadFeed } from "./bundle";
import type { Citation, DocumentEntry, ExhibitItem, RecordItem, TimelineEntry } from "./feeds";
import { facetAvailable } from "./readiness";

/** What the site has read from, and built on, one source document. */
export interface SourceReads {
  /** Records read from the document, in feed order. */
  records: RecordItem[];
  /** Dated events whose primary extraction was read from the document. */
  timeline: TimelineEntry[];
  /** Curated exhibits sliced from the document. */
  exhibits: ExhibitItem[];
}

const EMPTY: SourceReads = { records: [], timeline: [], exhibits: [] };

/** Per-site cache — three feeds read once per build, not once per document page. */
const cached = new Map<string, Map<string, SourceReads>>();

/** Doc rel → what was read from it. Pure: the caller supplies the feeds. */
export function sourceReadsIndex(feeds: {
  records?: readonly RecordItem[];
  timeline?: readonly TimelineEntry[];
  exhibits?: readonly ExhibitItem[];
}): Map<string, SourceReads> {
  const index = new Map<string, SourceReads>();
  const bucket = (rel: string): SourceReads => {
    let hit = index.get(rel);
    if (!hit) {
      hit = { records: [], timeline: [], exhibits: [] };
      index.set(rel, hit);
    }
    return hit;
  };
  for (const record of feeds.records ?? []) {
    if (record.source_doc_rel) bucket(record.source_doc_rel).records.push(record);
  }
  for (const entry of feeds.timeline ?? []) {
    if (entry.source_doc_rel) bucket(entry.source_doc_rel).timeline.push(entry);
  }
  for (const exhibit of feeds.exhibits ?? []) {
    if (exhibit.source) bucket(exhibit.source).exhibits.push(exhibit);
  }
  return index;
}

/** The reads index for a site, built once. A locked facet's feed is left out, not faked. */
export function siteSourceReads(slug: string = activeSite()): Map<string, SourceReads> {
  const hit = cached.get(slug);
  if (hit) return hit;
  const feed = <T>(facet: "records" | "timeline" | "exhibits"): T[] =>
    facetAvailable(slug, facet) && hasFeed(facet, slug) ? loadFeed<T[]>(facet, slug) : [];
  const index = sourceReadsIndex({
    records: feed<RecordItem>("records"),
    timeline: feed<TimelineEntry>("timeline"),
    exhibits: feed<ExhibitItem>("exhibits"),
  });
  cached.set(slug, index);
  return index;
}

/** What was read from one document on a site — empty arrays when nothing was. */
export function sourceReadsFor(rel: string, slug: string = activeSite()): SourceReads {
  return siteSourceReads(slug).get(rel) ?? EMPTY;
}

// --- page spans ----------------------------------------------------------------------------
//
// A record's citation locates its read: `page` is the first 1-based page, `pages` the whole span
// when the read covered more than one. Both are present only where the extraction genuinely
// recorded them — 168 of Lima's 190 records carry a page, and the 22 that don't must read as
// "not recorded", never as page 1.

/** The 1-based pages a citation was read from, ascending and de-duplicated. `[]` = not recorded. */
export function citedPages(citation: Pick<Citation, "page" | "pages"> | null | undefined): number[] {
  if (!citation) return [];
  const raw = citation.pages?.length ? citation.pages : citation.page ? [citation.page] : [];
  return [...new Set(raw.filter((n) => Number.isInteger(n) && n > 0))].sort((a, b) => a - b);
}

/** A run of consecutive pages, inclusive. A single page is a run where `from === to`. */
export interface PageRun {
  from: number;
  to: number;
}

/** Collapse ascending pages into consecutive runs: `[1,2,3,7]` → `1–3`, `7`. */
export function pageRuns(pages: readonly number[]): PageRun[] {
  const runs: PageRun[] = [];
  for (const page of pages) {
    const last = runs[runs.length - 1];
    if (last && page === last.to + 1) last.to = page;
    else runs.push({ from: page, to: page });
  }
  return runs;
}

/**
 * The printed locator — `p. 4`, `pp. 318–328`, `pp. 1–3, 7`. `null` when the read recorded no
 * page, so the caller says so in words rather than printing an empty locator.
 */
export function pageSpanLabel(pages: readonly number[]): string | null {
  if (pages.length === 0) return null;
  const runs = pageRuns(pages).map((r) => (r.from === r.to ? `${r.from}` : `${r.from}–${r.to}`));
  return `${pages.length === 1 ? "p." : "pp."} ${runs.join(", ")}`;
}

/** One jump target on the "pages read" strip. */
export interface PageMark {
  /** The page the viewer opens at. */
  page: number;
  /** What the mark prints — the page, or a run's `from–to` when the strip is collapsed. */
  label: string;
}

/**
 * The marks for a "pages read" strip. Every page gets its own mark while they fit; past `cap`
 * the strip collapses to one mark per consecutive run, each opening at the run's first page.
 * A 60-page permit read end to end is one fact, and sixty chips would bury it.
 */
export function pageMarks(pages: readonly number[], cap = 14): PageMark[] {
  if (pages.length <= cap) return pages.map((page) => ({ page, label: `${page}` }));
  return pageRuns(pages).map((r) => ({
    page: r.from,
    label: r.from === r.to ? `${r.from}` : `${r.from}–${r.to}`,
  }));
}

// --- the pipeline rail ---------------------------------------------------------------------

/** The three pipeline stages a document can have reached — the stages the platform itself runs. */
export type SourceStageId = "ingest" | "extract" | "analyze";

export interface SourceStage {
  id: SourceStageId;
  /** The stage's name, as the pipeline names it. */
  label: string;
  /** Whether this document has been through the stage. */
  reached: boolean;
  /** The one-line fact that shows it — or, when not reached, what is absent. */
  fact: string;
  /** In-page anchor the stage's cell links to, when there is something to see. */
  anchor?: string;
}

const plural = (n: number, one: string, many = `${one}s`): string =>
  `${n.toLocaleString("en-US")} ${n === 1 ? one : many}`;

/**
 * Where a document stands in the pipeline. Pure, and built only from facts the bundle holds:
 *
 *  - **ingest** — the file is catalogued under an as-received path. Every document with a page is,
 *    by construction; what varies is whether its bytes are held (`available`).
 *  - **extract** — a record names it in `source_doc_rel`.
 *  - **analyze** — something downstream cites it: a dated timeline event or a curated exhibit.
 *
 * The stages are independent facts, not a progress bar: a document can be cited by an exhibit
 * without ever having been extracted. Nothing here infers a stage from a later one.
 *
 * Deliberately absent: review status, the extracting model, an extraction date. The extraction
 * envelope records none of them, so the rail cannot show them without making them up.
 */
export function sourceStages(
  entry: Pick<DocumentEntry, "available" | "redaction">,
  collectionTitle: string,
  reads: SourceReads,
  anchors: { reads: string; uses: string; custody: string },
): SourceStage[] {
  const uses = reads.timeline.length + reads.exhibits.length;
  const useParts = [
    reads.timeline.length > 0 ? plural(reads.timeline.length, "timeline event") : null,
    reads.exhibits.length > 0 ? plural(reads.exhibits.length, "exhibit") : null,
  ].filter((part): part is string => part !== null);
  return [
    {
      id: "ingest",
      label: "Ingested",
      reached: true,
      fact: entry.available
        ? entry.redaction?.role === "copy"
          ? `Redacted copy, made by Watermark · ${collectionTitle}`
          : `Held as received · ${collectionTitle}`
        : `Catalogued · bytes not held · ${collectionTitle}`,
      anchor: anchors.custody,
    },
    {
      id: "extract",
      label: "Extracted",
      reached: reads.records.length > 0,
      fact:
        reads.records.length > 0 ? `${plural(reads.records.length, "record")} read from it` : "Not yet read",
      anchor: anchors.reads,
    },
    {
      id: "analyze",
      label: "Cited",
      reached: uses > 0,
      fact: uses > 0 ? useParts.join(" · ") : "Nothing cites it yet",
      anchor: uses > 0 ? anchors.uses : undefined,
    },
  ];
}
