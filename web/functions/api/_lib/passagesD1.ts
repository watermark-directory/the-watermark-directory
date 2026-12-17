// search_passages over Cloudflare D1 (FTS5) + Vectorize (publish-by-default, 2026-12-17).
//
// Publishing every document grew the passage index past what a Worker can hold: Lima's 12,373
// passages measured ~175 MB of isolate heap for the text alone, against a 128 MB cap, before the
// per-query BM25 term maps were built. So when the bindings are present the ranking runs in the
// stores instead of the isolate:
//
//   * keyword — D1's SQLite FTS5 `bm25()` over `passages_fts` (porter + unicode61), returning the
//     top {@link FTS_DEPTH} rows;
//   * semantic — the query embedded with Workers AI (the same all-MiniLM-L6-v2 the index was built
//     with) and matched in Vectorize, top {@link VECTOR_DEPTH};
//   * fused with the same Reciprocal Rank Fusion the static path uses, so the two paths rank alike.
//
// Vectorize ids are capped at 64 bytes and passage ids (`<rel>#p<n>`) are not, so each vector is
// keyed by `vec_id` = hex sha1 of the passage id and D1 maps it back. A vector whose row is gone
// (a document withdrawn since the last load) joins to nothing and is dropped.
//
// The schema and the loader live in `watermark passages-index` (src/watermark/site/passages_index.py).
// Without PASSAGES_DB the caller falls back to the static `/feeds/passages.json` path.

import { type AiEmbeddingBinding, EMBED_MODEL } from "./hybridRetrieve";
import type { PassageRow } from "./passagesLoad";
import { type AskUnit, type Hit, rrf } from "./retrieval";

/** The slice of a D1 binding this module uses (structural — no workers-types dependency). */
export interface D1Like {
  prepare(sql: string): {
    bind(...values: unknown[]): { all<T>(): Promise<{ results: T[] }> };
  };
}

/** The slice of a Vectorize binding this module uses. */
export interface VectorizeLike {
  query(vector: number[], options: { topK: number }): Promise<{ matches: { id: string; score: number }[] }>;
}

export interface PassagesSearchEnv {
  PASSAGES_DB?: D1Like;
  PASSAGES_INDEX?: VectorizeLike;
  AI?: AiEmbeddingBinding;
}

/** Keyword candidates pulled from FTS5 before fusion. */
export const FTS_DEPTH = 200;
/** Semantic candidates pulled from Vectorize before fusion (Vectorize caps topK at 100). */
export const VECTOR_DEPTH = 100;
/** SQLite's default bound-parameter ceiling is 100 on D1; stay under it per IN (...) batch. */
const IN_BATCH = 90;

const COLUMNS = "id, document_id, collection, title, page, section, method, text";

/**
 * An FTS5 MATCH expression from the query's words: each token double-quoted (so FTS5 syntax in
 * the query — `AND`, `NEAR`, `*`, `:` — is literal) and OR-joined, which is BM25's own semantics.
 * Null when the query has no searchable token.
 */
export function ftsQuery(query: string): string | null {
  // Raw words, not retrieval.ts's `tokenize`: that one already stems, and FTS5's porter tokenizer
  // stems the query again, which can turn a stem into a different one.
  const terms = [...new Set(query.toLowerCase().match(/[\p{L}\p{N}]+/gu) ?? [])];
  if (terms.length === 0) return null;
  return terms.map((t) => `"${t.replaceAll('"', '""')}"`).join(" OR ");
}

function toUnit(p: PassageRow): AskUnit {
  return { id: p.id, feed: "passages", title: p.title, url: "", text: p.text };
}

async function rowsIn(
  db: D1Like,
  column: "id" | "vec_id",
  keys: string[],
): Promise<(PassageRow & { vec_id?: string })[]> {
  const out: (PassageRow & { vec_id?: string })[] = [];
  for (let i = 0; i < keys.length; i += IN_BATCH) {
    const batch = keys.slice(i, i + IN_BATCH);
    const marks = batch.map(() => "?").join(", ");
    const { results } = await db
      .prepare(`SELECT ${COLUMNS}, vec_id FROM passages WHERE ${column} IN (${marks})`)
      .bind(...batch)
      .all<PassageRow & { vec_id: string }>();
    out.push(...results);
  }
  return out;
}

async function keywordHits(
  db: D1Like,
  query: string,
  docFilter: Set<string> | null,
): Promise<{ hits: Hit[]; rows: PassageRow[] }> {
  const match = ftsQuery(query);
  if (!match) return { hits: [], rows: [] };
  const docs = docFilter ? [...docFilter] : [];
  // A document_ids filter narrows inside SQL so the depth is spent on the requested documents.
  const filter = docs.length > 0 ? ` AND p.document_id IN (${docs.map(() => "?").join(", ")})` : "";
  const sql =
    `SELECT ${COLUMNS.split(", ")
      .map((c) => `p.${c}`)
      .join(", ")}, -bm25(passages_fts) AS score ` +
    "FROM passages_fts JOIN passages p ON p.rowid = passages_fts.rowid " +
    `WHERE passages_fts MATCH ?${filter} ORDER BY score DESC LIMIT ${FTS_DEPTH}`;
  const { results } = await db
    .prepare(sql)
    .bind(match, ...docs)
    .all<PassageRow & { score: number }>();
  return { hits: results.map((r) => ({ unit: toUnit(r), score: r.score })), rows: results };
}

async function vectorHits(
  env: PassagesSearchEnv,
  query: string,
  docFilter: Set<string> | null,
): Promise<{ hits: Hit[]; rows: PassageRow[] }> {
  if (!env.AI || !env.PASSAGES_INDEX || !env.PASSAGES_DB) return { hits: [], rows: [] };
  try {
    const qv = (await env.AI.run(EMBED_MODEL, { text: [query] })).data[0];
    if (!qv?.length) return { hits: [], rows: [] };
    const { matches } = await env.PASSAGES_INDEX.query(qv, { topK: VECTOR_DEPTH });
    if (matches.length === 0) return { hits: [], rows: [] };
    const rows = await rowsIn(
      env.PASSAGES_DB,
      "vec_id",
      matches.map((m) => m.id),
    );
    const byVec = new Map(rows.map((r) => [r.vec_id, r]));
    const hits: Hit[] = [];
    const kept: PassageRow[] = [];
    for (const m of matches) {
      const row = byVec.get(m.id);
      if (!row || (docFilter && !docFilter.has(row.document_id))) continue;
      hits.push({ unit: toUnit(row), score: m.score });
      kept.push(row);
    }
    return { hits, rows: kept };
  } catch (e) {
    // The vector path is strictly additive, as in hybridRetrieve: degrade to keyword-only.
    console.warn("passage vector search failed, using FTS only:", String(e));
    return { hits: [], rows: [] };
  }
}

/**
 * Rank passages for `query` in D1 + Vectorize. Returns the fused pool (bounded by the two
 * candidate depths, so cursor paging is stable within it) and the rows it references.
 */
export async function rankPassagesD1(
  env: PassagesSearchEnv & { PASSAGES_DB: D1Like },
  query: string,
  docFilter: Set<string> | null,
): Promise<{ pool: Hit[]; byId: Map<string, PassageRow> }> {
  const [kw, vec] = await Promise.all([
    keywordHits(env.PASSAGES_DB, query, docFilter),
    vectorHits(env, query, docFilter),
  ]);
  const byId = new Map<string, PassageRow>();
  for (const r of [...kw.rows, ...vec.rows]) byId.set(r.id, r);
  const depth = byId.size;
  const pool = vec.hits.length > 0 ? rrf(kw.hits, vec.hits, depth) : kw.hits;
  return { pool, byId };
}
