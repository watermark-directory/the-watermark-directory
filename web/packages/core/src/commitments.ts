/**
 * The commitments ledger, as a page reads it (#2421, contract 2.26.0).
 *
 * The ledger is composed and checked in Python (`watermark.commitments`, published by
 * `watermark.site.commitments`). This module is a thin reader: it groups rows, turns the
 * register's own words into readable ones, and says which of unit, place and period a
 * comparison does not match. It computes no figure, joins no record and decides no standing.
 * A row's standing is the feed's, and every row is shown with it.
 *
 * DOM-free and vitest-native.
 */
import { hasFeed, loadFeed } from "./bundle";
import type { EvidenceKind } from "./evidence";
import type { CommitmentItem, CommitmentRecord, CommitmentStanding } from "./feeds";

/** A site's ledger rows, in the ledger's order; empty where the site has no ledger. */
export function siteCommitments(slug: string): CommitmentItem[] {
  return hasFeed("commitments", slug) ? loadFeed<CommitmentItem[]>("commitments", slug) : [];
}

/** The three standings in reading order, with the sentence a reader is owed for each. */
export const STANDINGS: readonly { standing: CommitmentStanding; label: string; gloss: string }[] = [
  {
    standing: "matched",
    label: "matched",
    gloss: "A later record states the same measure, for the same place and the same period.",
  },
  {
    standing: "inference",
    label: "inference",
    gloss: "A later record bears on the promise, but its unit, place or period is not the same.",
  },
  {
    standing: "open",
    label: "open",
    gloss: "No later record is held. The row names who holds the number.",
  },
];

/** The evidence tag a comparison's standing wears. A match is a reading of two cited records. */
export function standingKind(standing: CommitmentStanding): EvidenceKind {
  return standing === "matched" ? "verified" : standing;
}

/** How many rows stand each way, in reading order, zeros kept: "0 matched" is the finding. */
export function standingTally(
  rows: readonly CommitmentItem[],
): { standing: CommitmentStanding; label: string; count: number }[] {
  return STANDINGS.map(({ standing, label }) => ({
    standing,
    label,
    count: rows.filter((r) => r.standing === standing).length,
  }));
}

/** The dimensions a joined comparison does NOT match on, in the reader's words. Empty for an
 *  `open` row (nothing was joined) and for a `matched` one. */
export function mismatches(row: CommitmentItem): string[] {
  if (row.standing === "open") return [];
  return [
    row.unit_matches === false ? "unit" : null,
    row.geography_matches === false ? "place" : null,
    row.period_matches === false ? "period" : null,
  ].filter((d): d is string => d !== null);
}

/** `taxpayer_agreement` → "Taxpayer agreement". The register's own word, only re-spaced. */
export function instrumentLabel(row: Pick<CommitmentItem, "instrument" | "instrument_kind">): string {
  const words = (row.instrument_kind ?? row.instrument).replace(/[_-]+/g, " ").trim().toLowerCase();
  return words.charAt(0).toUpperCase() + words.slice(1);
}

/** What the record holds of an instrument, as a phrase. An unknown word is shown as written,
 *  and a missing one says so: the page never implies a signed copy it cannot point to. */
export function heldPhrase(held: string | null | undefined): string {
  if (!held) return "what is held of it is not recorded";
  const known: Record<string, string> = {
    executed: "held as an executed copy",
    "unexecuted-form": "held as an unexecuted form",
    "signed-ordinance": "held as the signed ordinance",
    "bill-as-introduced": "held as a bill as introduced",
    "authorizing-act-only": "held only as the act that authorized it",
    "proposed-text": "held as proposed text",
    "not-held": "not held",
  };
  return known[held] ?? `held as: ${held.replace(/[_-]+/g, " ")}`;
}

/** A promise's amount in two parts: the figure the instrument states (null where it states
 *  none) and the unit's words. Dollar amounts take a `$`; nothing is rounded. The page sets
 *  the figure in mono and the words in the text face. */
export function amountParts(row: Pick<CommitmentItem, "quantity" | "unit">): {
  figure: string | null;
  words: string;
} {
  if (row.quantity === null || row.quantity === undefined) return { figure: null, words: row.unit };
  const n = row.quantity.toLocaleString("en-US");
  return /^USD\b/.test(row.unit)
    ? { figure: `$${n}`, words: row.unit.replace(/^USD\s*/, "") }
    : { figure: n, words: row.unit };
}

/** The same amount as one string: the figure with its unit, or the unit alone. */
export function amountText(row: Pick<CommitmentItem, "quantity" | "unit">): string {
  const { figure, words } = amountParts(row);
  return [figure, words].filter(Boolean).join(" ");
}

/** What a later record reads: its number with a unit, else its non-numeric reading, else
 *  nothing. Never a zero for a blank. */
export function recordReading(record: CommitmentRecord): string | null {
  if (record.quantity !== null && record.quantity !== undefined) {
    const n = record.quantity.toLocaleString("en-US");
    return record.unit ? `${n} ${record.unit}` : n;
  }
  return record.value ?? null;
}

/** When a promise falls due, in a few words, from the dates the instrument prints. A promise
 *  with no printed date says so; the full wording is the row's `period.text`. */
export function whenText(row: Pick<CommitmentItem, "period">): string {
  const { due, start, end, recurs } = row.period;
  if (recurs === "annual") return start ? `each year from ${start.slice(0, 4)}` : "each year";
  if (due) return `by ${due}`;
  if (start && end) return `${start} to ${end}`;
  if (end) return `through ${end}`;
  return "no date stated";
}

/** The file name of a cited source document: the last path segment, as received. */
export function sourceName(path: string): string {
  return path.split("/").pop() ?? path;
}

/** A citation as text: the as-received file name, and the page where one is given. */
export function citeText(source: string, page: string | null | undefined): string {
  return page ? `${sourceName(source)}, ${page}` : sourceName(source);
}

/** A phrase closed with a full stop, unless it already ends in one. */
export function sentence(text: string): string {
  const t = text.trim();
  return /[.!?]$/.test(t) ? t : `${t}.`;
}

export interface InstrumentGroup {
  instrument: string;
  label: string;
  held: string;
  heldNote: string | null;
  rows: CommitmentItem[];
}

/** Rows grouped by the instrument they were read from, in first-seen order. */
export function byInstrument(rows: readonly CommitmentItem[]): InstrumentGroup[] {
  const groups = new Map<string, InstrumentGroup>();
  for (const row of rows) {
    let group = groups.get(row.instrument);
    if (!group) {
      group = {
        instrument: row.instrument,
        label: instrumentLabel(row),
        held: heldPhrase(row.instrument_held),
        heldNote: row.instrument_held_note ?? null,
        rows: [],
      };
      groups.set(row.instrument, group);
    }
    group.rows.push(row);
  }
  return [...groups.values()];
}

/** A stable anchor for a row's block on the page. */
export function rowAnchor(row: Pick<CommitmentItem, "id">): string {
  return `c-${row.id.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`;
}
