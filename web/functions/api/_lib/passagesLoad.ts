// Fetch the build-time passages index (`/feeds/passages.json`, #1589) as a static asset from
// the same origin and cache the parsed rows in module scope. Parallel to askIndexLoad.ts: the
// asset is immutable per deploy, so caching across requests in one Workers isolate is safe.
// The endpoint always exists (it emits `[]` when the feed is absent), so an empty result just
// means the active site has no published-PDF passages — search_passages then returns nothing.

import { decodePassageVectors } from "@watermark/core/passageVectors";
import type { EmbeddingEntry } from "./retrieval";
import { fetchWithTimeout } from "./http";

/** One page-level passage from the `passages` bundle feed (#1589) — the row contract. */
export interface PassageRow {
  /** Stable id, `${document_id}#p${page}` — what search_passages cites by. */
  id: string;
  /** DocumentItem.rel — path relative to data/documents; the join key to get_document. */
  document_id: string;
  /** First path segment of document_id (e.g. "oepa") — the collection axis. */
  collection: string;
  /** The source document's catalog name, for display. */
  title: string;
  /** 1-indexed printed page number. */
  page: number;
  /** Sub-page heading when known; null for plain page chunks. */
  section: string | null;
  /** The page's extracted text (verbatim; garbled OCR for scans). */
  text: string;
  /**
   * Which read produced `text` (#1966): the embedded text layer, OCR of the rendered page where
   * that text layer was unusable (a broken `ToUnicode` CMap decoding to raw glyph indices), or —
   * where OCR couldn't read it either — the readable remainder of a damaged text layer, which is a
   * locator only and must not be quoted.
   * Optional — a bundle exported before contract 1.54.0 omits it; treat absent as `"pdf_text"`.
   */
  method?: "pdf_text" | "ocr" | "pdf_text_damaged";
}

// Keyed by resolved URL so a different indexUrl (e.g. a per-site override) doesn't return
// another feed's cached rows. Mirrors askEmbeddingsLoad.
const cache = new Map<string, PassageRow[]>();

// Only cache completed reads. A transient failure must not poison later requests.
let vectors: { url: string; entries: EmbeddingEntry[] | null } | undefined;

export async function loadPassageVectors(requestUrl: string): Promise<EmbeddingEntry[] | null> {
  const url = new URL("/feeds/passage-embeddings.f32", requestUrl).toString();
  if (vectors?.url === url) return vectors.entries;
  const response = await fetchWithTimeout(url);
  if (response.status === 404) return null;
  if (!response.ok) throw new Error(`Passage vector fetch failed: ${response.status}`);
  const entries = decodePassageVectors(await response.arrayBuffer());
  vectors = { url, entries: entries.length ? entries : null };
  return vectors.entries;
}

/** Test seam: drop the isolate cache. */
export function _resetPassagesCache(): void {
  cache.clear();
  vectors = undefined;
}

/**
 * Load the passages index. `indexUrl` overrides the default same-origin asset URL. Returns an
 * empty array when the asset is absent (404) — a site with no published PDFs — so the caller
 * degrades to "no passages" rather than a failure. Throws on other fetch/parse failures.
 */
export async function loadPassages(requestUrl: string, indexUrl?: string): Promise<PassageRow[]> {
  const url = indexUrl ?? new URL("/feeds/passages.json", requestUrl).toString();
  const hit = cache.get(url);
  if (hit) return hit;
  const res = await fetchWithTimeout(url);
  if (!res.ok && res.status !== 404) throw new Error(`passages fetch failed: ${res.status}`);
  const rows: PassageRow[] = res.status === 404 ? [] : ((await res.json()) as PassageRow[]);
  if (!Array.isArray(rows)) throw new Error("passages is not an array");
  // Cold requests can finish out of order. Share the winning array identity for
  // prepared-index reuse without sharing a request-bound fetch across requests.
  const loaded = cache.get(url);
  if (loaded) return loaded;
  cache.set(url, rows);
  return rows;
}
