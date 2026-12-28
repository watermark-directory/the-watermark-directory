// search_passages MCP tool handler (#1589, epic #1579 Phase 3).
// Page-level excerpt retrieval over the published source PDFs: returns the exact supporting
// page(s) with a citation, not a whole extracted record — the deeper peer of search_corpus
// (which finds WHICH item is relevant; this finds WHICH PAGE says it). Hybrid BM25 + vector
// (all-MiniLM-L6-v2) ranking via the shared retrieval kernel, degrading to BM25-only when the
// Workers AI binding or the committed passage-embeddings feed is unavailable. The `passages`
// feed only carries published documents (the existing publication allowlist, #280), so this
// never surfaces non-published source text.
//
// Response-size governance (#1581): rendered excerpts are fitted to an explicit budget
// (max_results / max_tokens / max_tokens_per_result, or an `intent` preset) and returned in the
// uniform `{ results, token_estimate, truncated, next_cursor }` envelope; an over-cap excerpt is
// trimmed to the room left after its citation, and the cursor pages through the ranked pool.

import { type VersionInfo, loadDocVersionsSafe } from "../docVersionsLoad";
import { type McpCitation, buildCitation } from "../mcpCitation";
import { dedupeByCluster, parseDeduplicate, parseVersionPolicy } from "../mcpDedup";
import { type HybridRetrievalEnv, hybridSearch } from "../hybridRetrieve";
import {
  type Governed,
  decodeCursorOffset,
  encodeCursor,
  estimateTokens,
  govern,
  governedContent,
  resolveKnobs,
  truncateToTokens,
} from "../mcpGovern";
import { type PassageRow, loadPassages } from "../passagesLoad";
import {
  checkScopeSize,
  PassageInputError,
  type PassagesSearchEnv,
  passageRows,
  type RankedRow,
  rankPassagesD1,
} from "../passagesD1";
import type { Hit } from "../retrieval";
import type { AskUnit } from "../retrieval";
import { cachedPreparer, tokenize } from "../retrieval";

// Passages collapse ONLY byte-identical duplicate documents (their pages are truly redundant). A
// draft/final page variant is NOT collapsed — its pages legitimately differ and are both evidence.
const PASSAGE_COLLAPSIBLE: ReadonlySet<string> = new Set(["duplicate"]);

interface SearchPassagesParams {
  query?: unknown;
  document_ids?: unknown;
  // Duplicate-cluster dedup knobs (#1590) — resolved via mcpDedup.
  deduplicate?: unknown;
  version_policy?: unknown;
  // Governance knobs (#1581) — resolved via mcpGovern.
  intent?: unknown;
  max_results?: unknown;
  max_tokens?: unknown;
  max_tokens_per_result?: unknown;
  cursor?: unknown;
}

/** A page-cited passage hit — the excerpt plus its provenance and rank score. */
interface PassageHit {
  id: string;
  document_id: string;
  collection: string;
  title: string;
  page: number;
  section: string | null;
  text: string;
  /** Which read produced `text` (#1966) — `"pdf_text"` (the source's own text layer), `"ocr"` (the
   * rendered page, where that text layer was unusable), or `"pdf_text_damaged"` (broken and
   * unrepairable). Carried onto the hit so the verbatim claim under `citation` below is qualified
   * at the point a consumer reads the quote. */
  method: "pdf_text" | "ocr" | "pdf_text_damaged";
  score: number;
  /** Structured provenance (#1584). This is the one tool whose `citation.quote` is populated:
   * on a `pdf_text` hit the excerpt IS the source document's own text layer, so it is genuinely
   * verbatim — with the standing caveat that on a scan that text layer is garbled OCR (a locator,
   * not a transcription). On an `ocr` hit it is this platform's own read of the rendered page, and
   * on a `pdf_text_damaged` one it is a partial read that must not be quoted at all — which is why
   * `method` rides alongside. The quote is a bounded lead excerpt; `text` below stays the full
   * page. */
  citation: McpCitation;
}

function roundScore(score: number): number {
  return Math.round(score * 1000) / 1000;
}

/** The passage's provenance as the uniform citation object — a real page cite against a
 * published source document, which is exactly what this tool exists to produce. */
function passageCitation(row: PassageRow): McpCitation {
  return buildCitation({
    document_id: row.document_id,
    source: `data/documents/${row.document_id}`,
    source_kind: "document",
    page: row.page,
    section: row.section,
    quote: row.text,
  });
}

/** Project a passage row into a retrieval unit for the BM25/vector kernel (id/title/text only). */
const preparePassages = cachedPreparer((p: PassageRow): AskUnit => {
  return { id: p.id, feed: "passages", title: p.title, url: "", text: p.text };
});

// Units are immutable and shared by the static preparer. A feed change
// releases these entries along with the old units. No query or user keys.
const bodyTerms = new WeakMap<AskUnit, ReadonlySet<string>>();
function passageTerms({ unit }: Hit): ReadonlySet<string> {
  let terms = bodyTerms.get(unit);
  if (!terms) {
    terms = new Set(tokenize(unit.text));
    bodyTerms.set(unit, terms);
  }
  return terms;
}

/** Only omission means unrestricted. An empty set fails closed before either backend runs. */
function parseDocumentIds(value: unknown): Set<string> | null {
  if (value === undefined) return null;
  const ids = new Set<string>();
  if (!Array.isArray(value)) return ids;
  // Count submitted entries before deduplicating, as in the public tool schema.
  checkScopeSize(value.length);
  for (const id of value) {
    if (typeof id !== "string" || !id.trim()) return new Set<string>();
    ids.add(id);
  }
  return ids;
}

/**
 * Per-result shrink: trim the excerpt to the room left under `capTokens` after the hit's citation
 * metadata (document_id/page/…, and the `citation` object itself), which is never dropped — the
 * evidentiary contract requires the page cite even when the excerpt collapses to a marker.
 */
function shrinkPassageHit(item: PassageHit, capTokens: number): PassageHit {
  const budget = Math.max(0, capTokens - estimateTokens({ ...item, text: "" }));
  return { ...item, text: truncateToTokens(item.text, budget) };
}

const EMPTY: Governed<PassageHit> = {
  results: [],
  token_estimate: 0,
  truncated: false,
  next_cursor: null,
};

interface RankedPool {
  hybrid?: boolean;
  pool: Hit[];
  byId: Map<string, RankedRow>;
  rowsFor: (ids: string[]) => Promise<Map<string, PassageRow>>;
}

/**
 * The ranked pool, the document each hit belongs to, and a reader for the full rows of one page. With the D1 binding the ranking runs in D1 FTS5 +
 * Vectorize (../passagesD1 — the full corpus no longer fits a Worker isolate); without it, the
 * static `/feeds/passages.json` path ranks in memory, as for dev, preview and tests.
 */
async function rankPassages(
  query: string,
  docFilter: Set<string> | null,
  env: HybridRetrievalEnv & PassagesSearchEnv,
  requestUrl: string,
): Promise<RankedPool | null> {
  const db = env.PASSAGES_DB;
  if (db) {
    const ranked = await rankPassagesD1({ ...env, PASSAGES_DB: db }, query, docFilter);
    return { ...ranked, rowsFor: (ids) => passageRows(db, ids) };
  }
  const rows = await loadPassages(requestUrl);
  const prepared = preparePassages(rows, docFilter ? (r) => docFilter.has(r.document_id) : undefined);
  if (!prepared.n) return null;
  // Rank the whole (filtered) pool at full depth so the hybrid RRF order is stable across cursor
  // pages (same rationale as search_corpus), then render only the sliced window (+1 look-ahead).
  const byId = new Map<string, PassageRow>();
  for (const row of rows) {
    if (!docFilter || docFilter.has(row.document_id)) byId.set(row.id, row);
  }
  const embeddingsUrl = new URL("/feeds/passage-embeddings.json", requestUrl).toString();
  const pool = await hybridSearch(prepared, query, prepared.n, env, requestUrl, embeddingsUrl);
  return { pool, byId, rowsFor: async () => byId };
}

export async function handleSearchPassages(
  params: unknown,
  requestUrl: string,
  env: HybridRetrievalEnv & PassagesSearchEnv = {},
): Promise<Array<{ type: "text"; text: string }>> {
  const p = (params ?? {}) as SearchPassagesParams;
  const query = typeof p.query === "string" ? p.query.trim() : "";
  if (!query) return governedContent(EMPTY);

  const knobs = resolveKnobs({
    intent: p.intent,
    max_results: p.max_results,
    max_tokens: p.max_tokens,
    max_tokens_per_result: p.max_tokens_per_result,
  });
  const dbCursor = typeof p.cursor === "string" && p.cursor.startsWith("d1.");
  const restart = () =>
    new PassageInputError("Passage ranking changed or cursor invalid. Restart without a cursor.");
  if (dbCursor && !env.PASSAGES_DB) throw restart();
  const offset = decodeCursorOffset(dbCursor ? String(p.cursor).split(".")[2] : p.cursor);

  const docFilter = parseDocumentIds(p.document_ids);
  if (docFilter?.size === 0) return governedContent(EMPTY);
  const ranked = await rankPassages(query, docFilter, env, requestUrl);
  if (!ranked) return governedContent(EMPTY);
  const { pool, byId, rowsFor } = ranked;

  // Drop passages from a byte-identical duplicate document (its pages already appear under the
  // canonical) — but keep draft/final page variants (#1590). Full-pool pass before the cursor slice.
  const deduplicate = parseDeduplicate(p.deduplicate);
  const versionPolicy = parseVersionPolicy(p.version_policy);
  // Skip the version-map fetch when dedup is a no-op (`none`/`all`); otherwise fail open (see
  // search_corpus): a missing/unreachable map degrades dedup to a no-op, never a hard failure.
  const versions: Map<string, VersionInfo> =
    deduplicate === "none" || versionPolicy === "all" ? new Map() : await loadDocVersionsSafe(requestUrl);
  const deduped = dedupeByCluster(pool, {
    deduplicate,
    versionPolicy,
    query,
    versions,
    access: {
      relOf: (h) => byId.get(h.unit.id)?.document_id,
      // Empty in the D1 pool, which carries ids only. Nothing is lost: the text decides whether an
      // older version adds evidence, and the only variant collapsed here is byte-identical.
      textOf: (h) => h.unit.text,
      tokensOf: passageTerms,
    },
    collapsibleVersions: PASSAGE_COLLAPSIBLE,
  });

  // Offsets are valid only for the same ordered result set, including after provider recovery.
  let prefix = "";
  if (env.PASSAGES_DB) {
    const key = JSON.stringify([
      query,
      docFilter ? [...docFilter].sort() : null,
      deduplicate,
      versionPolicy,
      ranked.hybrid,
      deduped.map((h) => h.unit.id),
    ]);
    const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(key));
    prefix =
      "d1." +
      btoa(String.fromCharCode(...new Uint8Array(digest)))
        .replaceAll("+", "-")
        .replaceAll("/", "_")
        .replaceAll("=", "") +
      ".";
    if (
      p.cursor != null &&
      (!offset || offset >= deduped.length || p.cursor !== prefix + encodeCursor(offset))
    )
      throw restart();
  }
  const window: PassageHit[] = [];
  const page = deduped.slice(offset, offset + knobs.maxResults + 1);
  const rows = await rowsFor(page.map((h) => h.unit.id));
  for (const h of page) {
    const row = rows.get(h.unit.id);
    if (!row) continue; // gone only if the store was reloaded between the two reads
    window.push({
      id: row.id,
      document_id: row.document_id,
      collection: row.collection,
      title: row.title,
      page: row.page,
      section: row.section,
      text: row.text,
      method: row.method ?? "pdf_text", // pre-1.54 bundles omit it — see PassageRow.method
      score: roundScore(h.score),
      citation: passageCitation(row),
    });
  }
  const governed = govern(window, { knobs, baseOffset: offset, shrink: shrinkPassageHit });
  if (governed.next_cursor) governed.next_cursor = prefix + governed.next_cursor;
  return governedContent(governed);
}
