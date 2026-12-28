// search_passages over Cloudflare D1 (FTS5) + Vectorize.
//
// Publishing every document grew the passage index past what a Worker can hold: Lima's 12,373
// passages measured ~175 MB of isolate heap for the text alone, against a 128 MB cap, before the
// per-query BM25 term maps were built. So when the bindings are present the ranking runs in the
// stores instead of the isolate:
//
//   * keyword — D1's SQLite FTS5 `bm25()` over `passages_fts` (porter + unicode61). EVERY match is
//     ranked, as the static path does, so the cursor can reach the last one. Ranking carries only
//     ids: the page text is what outgrew the isolate, and it is read for the returned page alone;
//   * semantic — the query embedded with Workers AI (the same BGE Small v1.5 with mean pooling the index was built
//     with) and matched in Vectorize, top {@link VECTOR_DEPTH};
//   * fused with Reciprocal Rank Fusion, then adjusted for short lookups and question coverage.
//
// Vectorize ids are capped at 64 bytes and passage ids (`<rel>#p<n>`) are not, so each vector is
// keyed by `vec_id` = hex sha1 of the passage id and D1 maps it back. A vector whose row is gone
// (a document withdrawn since the last load) joins to nothing and is dropped. A `document_ids`
// filter is applied inside Vectorize, before topK, through the `doc_key` metadata index: filtering
// afterwards would let other documents use up all the candidates.
//
// The local pilot uses src/watermark/site/passages_index.py and web/d1/passages/schema.sql.
// Without PASSAGES_DB the caller falls back to the static `/feeds/passages.json` path.

import type { PassageRow } from "./passagesLoad";
import { type Hit, isStopword, rrf } from "./retrieval";

/** The slice of a D1 binding this module uses (structural — no workers-types dependency). */
export interface D1Like {
  prepare(sql: string): {
    bind(...values: unknown[]): { all<T>(): Promise<{ results: T[] }> };
  };
}

/** The slice of a Vectorize binding this module uses. */
export interface VectorizeLike {
  query(
    vector: number[],
    options: { topK: number; filter?: { doc_key: { $in: string[] } } },
  ): Promise<{ matches: { id: string; score: number }[] }>;
}

export interface PassagesSearchEnv {
  PASSAGES_DB?: D1Like;
  PASSAGES_BGE_INDEX?: VectorizeLike;
  AI?: { run(model: string, input: { text: string[]; pooling: "mean" }): Promise<{ data: number[][] }> };
}

/** Semantic candidates pulled from Vectorize before fusion (Vectorize caps topK at 100). */
export const VECTOR_DEPTH = 100;
/** `doc_key`s per Vectorize filter: 40 hex chars each, against its 2,048-byte filter limit. */
export const FILTER_BATCH = 40;

// At most four concurrent Vectorize requests per scoped search.
export const MAX_DOCUMENT_IDS = 4 * FILTER_BATCH;
export class PassageInputError extends Error {}
export function checkScopeSize(size: number): void {
  if (size > MAX_DOCUMENT_IDS)
    throw new PassageInputError("Use at most " + MAX_DOCUMENT_IDS + " document_ids per search");
}

const COLUMNS = "id, document_id, collection, title, page, section, method, text";

/** What ranking needs to know about a passage; the rest is read by {@link passageRows}. */
export interface RankedRow {
  id: string;
  document_id: string;
}

// Bound the extra FTS clauses for long questions without dropping any content terms.
const MAX_PHRASES = 16;

/** Reward adjacent words while retaining single-word matches for recall and pagination. */
function clauses(query: string) {
  // Pass raw terms to Porter. Matching only letters and numbers keeps quoted FTS operators inert.
  const words = query.toLowerCase().match(/[\p{L}\p{N}]+/gu) ?? [];
  const terms = new Set<string>();
  const phrases = new Set<string>();
  let previous: string | undefined;
  for (const word of words) {
    if (isStopword(word)) {
      // A removed word still occupies a position in the FTS index.
      previous = undefined;
      continue;
    }
    terms.add(word);
    if (previous && previous !== word && phrases.size < MAX_PHRASES) {
      phrases.add(previous + " " + word);
    }
    previous = word;
  }
  return { terms: [...terms], phrases: [...phrases] };
}

function anyOf(words: string[]): string {
  return words.map((t) => `"${t}"`).join(" OR ");
}

export function ftsQuery(query: string): string | null {
  const { terms, phrases } = clauses(query);
  return anyOf([...terms, ...phrases]) || null;
}

// Two terms either straddle the split or occur together in one half. Use a
// separate MATCH so repeated clauses do not distort BM25 or the phrase boost.
function twoOf(words: string[]): string {
  const middle = Math.floor(words.length / 2);
  const left = words.slice(0, middle);
  const right = words.slice(middle);
  const groups = [`(${anyOf(left)}) AND (${anyOf(right)})`];
  for (const half of [left, right]) {
    if (half.length >= 2) groups.push(twoOf(half));
  }
  return groups.join(" OR ");
}

function toHit(id: string, score: number): Hit {
  return { unit: { id, feed: "passages", title: "", url: "", text: "" }, score };
}

/** The full rows for `ids`. One JSON parameter, not one per id: D1 binds at most 100. */
export async function passageRows(db: D1Like, ids: string[]): Promise<Map<string, PassageRow>> {
  if (ids.length === 0) return new Map();
  const { results } = await db
    .prepare(`SELECT ${COLUMNS} FROM passages WHERE id IN (SELECT value FROM json_each(?))`)
    .bind(JSON.stringify(ids))
    .all<PassageRow>();
  return new Map(results.map((r) => [r.id, r]));
}

interface Ranked {
  hits: Hit[];
  rows: RankedRow[];
}

async function keywordHits(db: D1Like, query: string, docFilter: Set<string> | null): Promise<Ranked> {
  const { terms, phrases } = clauses(query);
  const match = anyOf([...terms, ...phrases]);
  if (!match) return { hits: [], rows: [] };
  const filter = docFilter ? " AND p.document_id IN (SELECT value FROM json_each(?))" : "";
  // Keep short lookups permissive. Bound the extra FTS expression for pasted text.
  const coverage = terms.length >= 3 && terms.length <= 16 ? twoOf(terms) : null;
  const guard = coverage ? " AND p.rowid IN (SELECT rowid FROM passages_fts WHERE passages_fts MATCH ?)" : "";
  // rowid breaks ties, so equal scores keep one order from page to page.
  const sql =
    "SELECT p.id, p.document_id, -bm25(passages_fts) AS score " +
    "FROM passages_fts JOIN passages p ON p.rowid = passages_fts.rowid " +
    `WHERE passages_fts MATCH ?${guard}${filter} ORDER BY score DESC, p.rowid`;
  const { results } = await db
    .prepare(sql)
    .bind(match, ...(coverage ? [coverage] : []), ...(docFilter ? [JSON.stringify([...docFilter])] : []))
    .all<RankedRow & { score: number }>();
  return { hits: results.map((r) => toHit(r.id, r.score)), rows: results };
}

/** Hex sha1 of a document id: the peer of `doc_key` in passages_index.py. */
export async function docKey(documentId: string): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-1", new TextEncoder().encode(documentId));
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

/** The best VECTOR_DEPTH matches, scoped to `docFilter` inside Vectorize when there is one. */
async function vectorMatches(
  index: VectorizeLike,
  qv: number[],
  docFilter: Set<string> | null,
): Promise<{ id: string; score: number }[]> {
  if (!docFilter) return (await index.query(qv, { topK: VECTOR_DEPTH })).matches;
  const keys = await Promise.all([...docFilter].map(docKey));
  const batches: string[][] = [];
  for (let i = 0; i < keys.length; i += FILTER_BATCH) batches.push(keys.slice(i, i + FILTER_BATCH));
  const found = await Promise.all(
    batches.map((b) => index.query(qv, { topK: VECTOR_DEPTH, filter: { doc_key: { $in: b } } })),
  );
  return found
    .flatMap((r) => r.matches)
    .sort((a, b) => b.score - a.score)
    .slice(0, VECTOR_DEPTH);
}

// Bound the wait for optional ranking. The provider may finish after the deadline.
const VECTOR_WAIT_MS = 2500;

async function vectorHits(
  env: PassagesSearchEnv,
  query: string,
  docFilter: Set<string> | null,
): Promise<Ranked> {
  if (!env.AI || !env.PASSAGES_BGE_INDEX) return { hits: [], rows: [] };
  let timer: ReturnType<typeof setTimeout> | undefined;
  try {
    const deadline = new Promise<never>((_, reject) => {
      timer = setTimeout(() => reject(new Error("Semantic deadline")), VECTOR_WAIT_MS);
    });
    return await Promise.race([semanticHits(env, query, docFilter), deadline]);
  } catch {
    // Provider errors can contain user input.
    console.warn("Passage semantic retrieval unavailable, using keyword results");
    return { hits: [], rows: [] };
  } finally {
    clearTimeout(timer);
  }
}

async function semanticHits(
  env: PassagesSearchEnv,
  query: string,
  docFilter: Set<string> | null,
): Promise<Ranked> {
  if (!env.AI || !env.PASSAGES_BGE_INDEX || !env.PASSAGES_DB) return { hits: [], rows: [] };
  const qv = (await env.AI.run("@cf/baai/bge-small-en-v1.5", { text: [query], pooling: "mean" })).data[0];
  if (qv?.length !== 384 || !qv.every(Number.isFinite) || !qv.some((v) => v !== 0))
    return { hits: [], rows: [] };
  const matches = await vectorMatches(env.PASSAGES_BGE_INDEX, qv, docFilter);
  if (matches.length === 0) return { hits: [], rows: [] };
  const { results } = await env.PASSAGES_DB.prepare(
    "SELECT id, document_id, vec_id FROM passages WHERE vec_id IN (SELECT value FROM json_each(?))",
  )
    .bind(JSON.stringify(matches.map((m) => m.id)))
    .all<RankedRow & { vec_id: string }>();
  const byVec = new Map(results.map((r) => [r.vec_id, r]));
  const hits: Hit[] = [];
  const rows: RankedRow[] = [];
  for (const m of matches) {
    const row = byVec.get(m.id);
    if (!row || (docFilter && !docFilter.has(row.document_id))) continue;
    hits.push(toHit(row.id, m.score));
    rows.push(row);
  }
  return { hits, rows };
}

/**
 * Keep the strongest lexical match first for compact lookups. For longer queries leave
 * the first three fused hits intact, then make room for both lists' leaders in the
 * first five. Only move existing, scoped hits. The rest keep their relative order.
 */
export function fusePassageHits(query: string, keyword: Hit[], semantic: Hit[]): Hit[] {
  if (!semantic.length) return keyword;
  const pool = rrf(keyword, semantic, keyword.length + semantic.length);
  if (!keyword.length) return pool;

  function promote(leader: Hit, position: number): void {
    const i = pool.findIndex((h) => h.unit.id === leader.unit.id);
    if (i <= position) return;
    const [hit] = pool.splice(i, 1);
    // Give the promoted result the score at its new position. Ties retain list order.
    pool.splice(position, 0, { ...hit, score: pool[position].score });
  }

  const words = query.match(/[\p{L}\p{N}]+/gu) ?? [];
  if (words.length <= 3) {
    promote(keyword[0], 0);
  } else {
    promote(semantic[0], 3);
    promote(keyword[0], 4);
  }
  return pool;
}

/**
 * Rank passages for `query` in D1 + Vectorize: every keyword match fused with the semantic
 * candidates, so an offset cursor walks to the end of the result set. The hits carry ids only;
 * read the page being returned with {@link passageRows}.
 */
export async function rankPassagesD1(
  env: PassagesSearchEnv & { PASSAGES_DB: D1Like },
  query: string,
  docFilter: Set<string> | null,
): Promise<{ pool: Hit[]; byId: Map<string, RankedRow>; hybrid: boolean }> {
  checkScopeSize(docFilter?.size ?? 0);
  const [kw, vec] = await Promise.all([
    keywordHits(env.PASSAGES_DB, query, docFilter),
    vectorHits(env, query, docFilter),
  ]);
  const byId = new Map<string, RankedRow>();
  for (const r of [...kw.rows, ...vec.rows]) byId.set(r.id, r);
  const pool = fusePassageHits(query, kw.hits, vec.hits);
  return { pool, byId, hybrid: vec.hits.length > 0 };
}
