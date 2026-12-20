// search_corpus MCP tool handler (#913).
// Hybrid retrieval over the ask-index — BM25 keyword ranking fused with vector (semantic)
// similarity via Reciprocal Rank Fusion (#1586), degrading to BM25-only when the Workers AI
// binding or the committed ask-embeddings feed is unavailable — with optional site and
// collection filters. Every result carries full provenance; clients must cite source + page,
// and must not paraphrase beyond what the source text says ([verified]/[inference] discipline).
//
// Progressive disclosure (#1580): discovery defaults to compact evidence cards — no full
// `text` blob — so a single permit match no longer injects a whole normalized record
// (~18–24k tokens). `full` reproduces the legacy shape; `snippets` adds a query-focused
// windowed excerpt; `ids_only` is the leanest candidate list. Each hit carries an
// `estimated_tokens` cost so the caller can budget a follow-up `full` fetch.
//
// Response-size governance (#1581): the rendered hits are fitted to an explicit budget
// (max_results / max_tokens / max_tokens_per_result, or an `intent` preset) and returned in
// the uniform `{ results, token_estimate, truncated, next_cursor }` envelope. Over-cap hits
// have their snippet/text trimmed; the cursor pages through the ranked candidate pool.
//
// Evidence tiering (#1591): every compact/snippets/full hit carries a `tier`
// (`direct` / `corroborating` / `background`) and a `tier_reason`, so a caller doesn't treat
// every semantic match as equally useful. The tier is an evidence-grounded judgment from the
// hit's evidence class (feed + source_kind) and its relevance band (score ÷ the pool's top
// score) — see `../mcpTier`. `ids_only` stays a bare id + score list (no tier).
//
// Structured citations (#1584): every compact/snippets/full hit carries a `citation` object
// (document_id, source, page/pages, source_url, evidence, label — see `../mcpCitation`), so a
// caller can cite the hit straight off the discovery card instead of fetching the record to find
// out where it came from. That is what makes compact mode a complete answer rather than a stub.

import { AskIndexNotFound, loadAskIndex } from "../askIndexLoad";
import { loadAskEmbeddings } from "../askEmbeddingsLoad";
import { mcpSiteRoot } from "@watermark/core/mcpSites";
import { LIMA_SLUG } from "@watermark/core/routes";
import { loadMcpSites, siteAssetUrl, unknownSite } from "../mcpSite";
import { type McpCitation, buildCitation } from "../mcpCitation";
import { type VersionInfo, loadDocVersionsSafe } from "../docVersionsLoad";
import { dedupeByCluster, parseDeduplicate, parseVersionPolicy } from "../mcpDedup";
import {
  type Governed,
  INTENTS,
  decodeCursorOffset,
  estimateTokens,
  govern,
  governedContent,
  parseIntent,
  resolveKnobs,
  truncateToTokens,
} from "../mcpGovern";
import { type EmbeddingsSource, type HybridRetrievalEnv, hybridSearch } from "../hybridRetrieve";
import type { AskUnit, CorpusFilters, EmbeddingEntry, Hit } from "../retrieval";
import { applyCorpusFilters, prepare, tokenize } from "../retrieval";
import { type Tier, tierHit } from "../mcpTier";

// Rough GPT-style byte→token heuristic — good enough for budgeting, not billing.
const AVG_CHARS_PER_TOKEN = 4;
// snippets mode: query-focused excerpt size; compact mode: a short generic head preview.
const DEFAULT_SNIPPET_TOKENS = 250;
const COMPACT_SNIPPET_TOKENS = 40;
const MIN_SNIPPET_TOKENS = 20;
const MAX_SNIPPET_TOKENS = 1000;

type ResponseMode = "ids_only" | "compact" | "snippets" | "full";
const RESPONSE_MODES: readonly ResponseMode[] = ["ids_only", "compact", "snippets", "full"];
const DEFAULT_MODE: ResponseMode = "compact";

interface SearchCorpusParams {
  query?: unknown;
  // Legacy top-level facet shorthands (#1582): mirror `filters.site` / `filters.feed`.
  site?: unknown;
  collection?: unknown;
  // Structured facet filters over indexed fields (#1582) — resolved via `parseFilters`.
  filters?: unknown;
  limit?: unknown;
  response_mode?: unknown;
  snippet_tokens?: unknown;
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

/** ids_only: the leanest candidate list — an id to fetch and its rank score. */
interface IdsOnlyHit {
  id: string;
  /** Ids are unique only within a site (each site's glossary mints the same `concepts:*` ids), so
   * the site is part of the address a follow-up fetch needs. */
  site: string | null;
  score: number;
}

/** compact / snippets: an evidence card. No full `text` — `estimated_tokens` is the
 * cost of pulling this hit in `full` mode. */
interface CompactHit {
  id: string;
  title: string;
  site: string | null;
  /** The bundle feed (records, timeline, entities, …) — the `collection` axis. */
  collection: string;
  source_kind: string | null;
  date: string | null;
  score: number;
  snippet: string;
  estimated_tokens: number;
  verified: boolean;
  /** Evidence role for the query (#1591) — direct / corroborating / background. */
  tier: Tier;
  tier_reason: string;
  /** Structured provenance (#1584) — cite the hit straight from the card, no fetch required. */
  citation: McpCitation;
}

/** full: the legacy shape — the whole flattened unit text (opt-in, #1580). */
interface FullHit {
  id: string;
  site: string | null;
  feed: string;
  title: string;
  text: string;
  url: string;
  source: string | null;
  page: number | null;
  source_kind: string | null;
  confidence: string | null;
  verified: boolean;
  score: number;
  /** Evidence role for the query (#1591) — direct / corroborating / background. */
  tier: Tier;
  tier_reason: string;
  /** Structured provenance (#1584). The flat source/page/source_kind/confidence/verified fields
   * above are kept for back-compat and say the same thing; `citation` is the portable object. */
  citation: McpCitation;
}

type SearchHit = IdsOnlyHit | CompactHit | FullHit;

/** Explicit response_mode wins; else the intent preset seeds it; else compact. */
function parseMode(v: unknown): ResponseMode | null {
  return typeof v === "string" && (RESPONSE_MODES as readonly string[]).includes(v)
    ? (v as ResponseMode)
    : null;
}

/** Explicit snippet_tokens (clamped) wins; else null so the intent preset can seed it. */
function parseSnippetTokens(v: unknown): number | null {
  if (typeof v !== "number" || !Number.isFinite(v)) return null;
  return Math.min(Math.max(MIN_SNIPPET_TOKENS, Math.floor(v)), MAX_SNIPPET_TOKENS);
}

const asStr = (v: unknown): string | undefined => (typeof v === "string" && v ? v : undefined);
const asBool = (v: unknown): boolean | undefined => (typeof v === "boolean" ? v : undefined);

/**
 * Resolve the structured facet filters (#1582, extended by #1691), folding the legacy top-level
 * `site`/`collection` shorthands into the same set — an explicit `filters.*` wins, else the legacy
 * top-level param, else unconstrained. `feed` is the canonical bundle-feed key; `collection` is
 * accepted as an alias (both in `filters` and top-level) but always names a BUNDLE FEED, never a
 * document-collection slug — reconciling the historical naming collision with get_documents.
 *
 * `campus` is the second such alias: it and `project` name the one facet, because a caller thinks
 * in whichever word the site uses ("the Cosler Farm campus", "Project Klondike").
 */
function parseFilters(p: SearchCorpusParams): CorpusFilters {
  const f = (p.filters ?? {}) as Record<string, unknown>;
  return {
    site: asStr(f.site) ?? asStr(p.site),
    feed: asStr(f.feed) ?? asStr(f.collection) ?? asStr(p.collection),
    source_kind: asStr(f.source_kind),
    verified: asBool(f.verified),
    date_from: asStr(f.date_from),
    date_to: asStr(f.date_to),
    confidence: asStr(f.confidence),
    county: asStr(f.county),
    agency: asStr(f.agency),
    permit_number: asStr(f.permit_number),
    document_type: asStr(f.document_type),
    entity: asStr(f.entity),
    project: asStr(f.project) ?? asStr(f.campus),
  };
}

function roundScore(score: number): number {
  return Math.round(score * 1000) / 1000;
}

/** Estimate the token cost of pulling this unit's full text (what `full` mode returns). */
function estimateFullTokens(u: AskUnit): number {
  return Math.ceil(((u.title?.length ?? 0) + u.text.length + 1) / AVG_CHARS_PER_TOKEN);
}

/**
 * A `maxTokens`-sized excerpt of `text`. With `terms`, the window is centered on the
 * earliest matched term (query-focused); with `terms = []`, it's a leading head preview.
 * Returns the whole text when it already fits. Ellipses mark truncated ends.
 */
function snippetOf(text: string, terms: string[], maxTokens: number): string {
  const maxChars = maxTokens * AVG_CHARS_PER_TOKEN;
  if (text.length <= maxChars) return text;

  const lower = text.toLowerCase();
  let pos = -1;
  for (const t of terms) {
    const i = lower.indexOf(t);
    if (i >= 0 && (pos < 0 || i < pos)) pos = i;
  }
  // No matched term (title-only hit, or head preview) → excerpt from the start.
  if (pos < 0) return `${text.slice(0, maxChars).trimEnd()}…`;

  let start = Math.max(0, pos - Math.floor(maxChars / 2));
  const end = Math.min(text.length, start + maxChars);
  start = Math.max(0, end - maxChars); // pull the window back if we ran past the tail
  return `${start > 0 ? "…" : ""}${text.slice(start, end).trim()}${end < text.length ? "…" : ""}`;
}

/**
 * The hit's provenance as the uniform citation object (#1584).
 *
 * `document_id` is the unit's joined source document (`doc_rel`) — the addressable thing to pass
 * back to `get_document` / `search_passages` — while `source` stays the citable artifact the
 * ask-index lifted off the item's `Citation` (usually the reviewed extraction, not the PDF).
 * No `quote`: a search_corpus snippet is a window over the record's flattened FIELDS, not source
 * prose, and the citation contract reserves `quote` for verbatim text (see mcpCitation).
 */
function hitCitation(u: AskUnit, requestUrl: string): McpCitation {
  return buildCitation(
    {
      document_id: u.doc_rel,
      source: u.source,
      source_kind: u.source_kind,
      page: u.page,
      pages: u.pages,
      source_url: u.url,
      confidence: u.confidence,
      verified: u.verified,
    },
    requestUrl,
  );
}

function compactCard(
  h: Hit,
  terms: string[],
  snippetTokens: number,
  topScore: number,
  requestUrl: string,
): CompactHit {
  const u = h.unit;
  const verdict = tierHit(u.feed, u.source_kind, h.score, topScore);
  return {
    id: u.id,
    title: u.title,
    site: u.site ?? null,
    collection: u.feed,
    source_kind: u.source_kind ?? null,
    date: u.date ?? null,
    score: roundScore(h.score),
    snippet: snippetOf(u.text, terms, snippetTokens),
    estimated_tokens: estimateFullTokens(u),
    verified: u.verified ?? false,
    tier: verdict.tier,
    tier_reason: verdict.reason,
    citation: hitCitation(u, requestUrl),
  };
}

function fullHit(h: Hit, topScore: number, requestUrl: string): FullHit {
  const u = h.unit;
  const verdict = tierHit(u.feed, u.source_kind, h.score, topScore);
  return {
    id: u.id,
    site: u.site ?? null,
    feed: u.feed,
    title: u.title,
    text: u.text,
    url: u.url,
    source: u.source ?? null,
    page: u.page ?? null,
    source_kind: u.source_kind ?? null,
    confidence: u.confidence ?? null,
    verified: u.verified ?? false,
    score: roundScore(h.score),
    tier: verdict.tier,
    tier_reason: verdict.reason,
    citation: hitCitation(u, requestUrl),
  };
}

/** `topScore` is the pool's top score (deduped[0]) so the relevance band that feeds a hit's
 * tier is stable across cursor pages. `ids_only` stays a bare id + score list — no tier, and no
 * citation: it is the candidate-list mode, and a caller that wants to cite asks for compact. */
function renderHits(
  hits: Hit[],
  query: string,
  mode: ResponseMode,
  snippetTokens: number,
  topScore: number,
  requestUrl: string,
): SearchHit[] {
  switch (mode) {
    case "ids_only":
      return hits.map((h) => ({ id: h.unit.id, site: h.unit.site ?? null, score: roundScore(h.score) }));
    case "full":
      return hits.map((h) => fullHit(h, topScore, requestUrl));
    case "snippets":
      return hits.map((h) => compactCard(h, tokenize(query), snippetTokens, topScore, requestUrl));
    default: // compact — short generic head preview, no query windowing
      return hits.map((h) => compactCard(h, [], COMPACT_SNIPPET_TOKENS, topScore, requestUrl));
  }
}

/**
 * Per-result shrink: trim whichever heavy field a hit carries down to the room left under
 * `capTokens` after the hit's provenance metadata. The field budget is the *remaining* room
 * (floored at 0, so metadata that already exhausts the cap collapses the field to a marker
 * rather than adding tokens back on top). Provenance (id/source/page/…) is never dropped, so
 * a hit whose metadata alone exceeds `capTokens` stays marginally over — the evidentiary
 * contract requires the citation, and the response is still hard-bounded by `max_tokens`.
 */
function shrinkSearchHit(item: SearchHit, capTokens: number): SearchHit {
  if ("text" in item) {
    const budget = Math.max(0, capTokens - estimateTokens({ ...item, text: "" }));
    return { ...item, text: truncateToTokens(item.text, budget) };
  }
  if ("snippet" in item) {
    const budget = Math.max(0, capTokens - estimateTokens({ ...item, snippet: "" }));
    return { ...item, snippet: truncateToTokens(item.snippet, budget) };
  }
  return item; // ids_only — nothing to shrink
}

/** The units one search ranks, where their vectors come from, and — for a network-wide search —
 * the published units behind the internal keys the ranking ran on. */
interface Corpus {
  units: AskUnit[];
  embeddings: EmbeddingsSource | undefined;
  originals: Map<string, AskUnit> | null;
}

/** One site's index, read from where that site's assets live. Lima's is the root asset. */
async function loadSiteIndex(requestUrl: string, site: string): Promise<AskUnit[]> {
  try {
    return await loadAskIndex(requestUrl, siteAssetUrl("ask-index.json", requestUrl, site));
  } catch (e) {
    if (e instanceof AskIndexNotFound) throw unknownSite(site);
    throw e;
  }
}

/** The internal ranking key for a unit in a network-wide search — never rendered. */
function networkKey(site: string, id: string): string {
  return `${site}::${id}`;
}

/**
 * Every published site's units, ranked as one pool — what a search with no `site` spans.
 *
 * Fans out over the per-site shards the build already emits (the same assets a site-scoped call
 * reads, so the isolate caches serve both), rather than shipping a second merged copy of every
 * index and vector file. Two things make the shards unsafe to concatenate as they are:
 *
 *  - **Ids are unique only within a site.** Each site's glossary emits the same `concepts:*`
 *    units, and the retrieval kernel (`vectorSearch`, `rrf`) joins on `unit.id`, so two sites'
 *    `concepts:npdes` would share one vector and one fused rank. Ranking therefore runs on a
 *    site-qualified key, and the published unit (its own id) is restored before rendering.
 *  - **Embeddings are matched by id.** Each shard's vectors are re-keyed the same way, so a unit
 *    only ever scores against its own site's vector.
 *
 * BM25 statistics (idf, average length) are computed over the merged pool, so a term common on
 * one site and rare on another is weighted for the network the caller asked about.
 */
async function loadNetworkCorpus(requestUrl: string, env: HybridRetrievalEnv): Promise<Corpus> {
  const sites = await loadMcpSites(requestUrl);
  const shards = await Promise.all(sites.map((site) => loadSiteIndex(requestUrl, site)));
  const units: AskUnit[] = [];
  const originals = new Map<string, AskUnit>();
  sites.forEach((site, i) => {
    for (const u of shards[i]) {
      const unit = u.site ? u : { ...u, site };
      const key = networkKey(site, u.id);
      originals.set(key, unit);
      units.push({ ...unit, id: key });
    }
  });
  const embeddings = async (): Promise<EmbeddingEntry[] | null> => {
    const parts = await Promise.all(
      sites.map((site) =>
        loadAskEmbeddings(
          requestUrl,
          site === LIMA_SLUG && env.ASK_EMBEDDINGS_URL
            ? env.ASK_EMBEDDINGS_URL
            : siteAssetUrl("ask-embeddings.json", requestUrl, site),
        ),
      ),
    );
    const merged = parts.flatMap((part, i) =>
      (part ?? []).map((e) => ({ ...e, id: networkKey(sites[i], e.id) })),
    );
    return merged.length > 0 ? merged : null;
  };
  return { units, embeddings, originals };
}

/**
 * The corpus a call searches. A named site reads its own index (the root one for Lima); no site
 * reads every published site's. An unpublished site is INVALID_PARAMS, never another site's rows.
 */
async function loadCorpus(requestUrl: string, site: string | null, env: HybridRetrievalEnv): Promise<Corpus> {
  if (site === null) return loadNetworkCorpus(requestUrl, env);
  const units = await loadSiteIndex(requestUrl, site);
  const embeddings = mcpSiteRoot(site) ? siteAssetUrl("ask-embeddings.json", requestUrl, site) : undefined;
  return { units, embeddings, originals: null };
}

/**
 * Fold units that several sites publish byte-for-byte into one, for a network-wide search.
 *
 * Every site's index carries its own copy of the shared glossary, so before this a broad query
 * with no `site` returned the same `concepts:wwtp` definition once per site, with the same
 * score, and those copies took 8 of the top 10 places. A unit is shared when its id, feed, title,
 * text, url and source all match. Site-scoped units never match, because their url carries the
 * site root. The first copy is kept, so ranking still sees one vector for it. It is reported with
 * no `site`: it belongs to the network, and naming whichever site happened to be listed first
 * would attribute a shared definition to one site's record.
 *
 * Returns the surviving units and the keys of the survivors that stood for more than one site.
 */
function collapseSharedUnits(
  units: AskUnit[],
  originals: Map<string, AskUnit>,
): { units: AskUnit[]; shared: Set<string> } {
  const firstBySig = new Map<string, string>();
  const shared = new Set<string>();
  const kept: AskUnit[] = [];
  for (const u of units) {
    const o = originals.get(u.id) ?? u;
    const sig = JSON.stringify([o.id, o.feed, o.title, o.text, o.url, o.source ?? null]);
    const first = firstBySig.get(sig);
    if (first === undefined) {
      firstBySig.set(sig, u.id);
      kept.push(u);
    } else {
      shared.add(first);
    }
  }
  return { units: kept, shared };
}

const EMPTY: Governed<SearchHit> = { results: [], token_estimate: 0, truncated: false, next_cursor: null };

export async function handleSearchCorpus(
  params: unknown,
  requestUrl: string,
  env: HybridRetrievalEnv = {},
): Promise<Array<{ type: "text"; text: string }>> {
  const p = (params ?? {}) as SearchCorpusParams;
  const query = typeof p.query === "string" ? p.query.trim() : "";
  if (!query) return governedContent(EMPTY);

  const intent = parseIntent(p.intent);
  const preset = intent ? INTENTS[intent] : null;
  const mode = parseMode(p.response_mode) ?? preset?.search.responseMode ?? DEFAULT_MODE;
  const snippetTokens =
    parseSnippetTokens(p.snippet_tokens) ?? preset?.search.snippetTokens ?? DEFAULT_SNIPPET_TOKENS;

  // `limit` is the legacy page-size knob; `max_results` supersedes it under governance.
  const knobs = resolveKnobs({
    intent: p.intent,
    max_results: p.max_results ?? p.limit,
    max_tokens: p.max_tokens,
    max_tokens_per_result: p.max_tokens_per_result,
  });
  const offset = decodeCursorOffset(p.cursor);

  // Structured facet filters (#1582): narrow the pool to units matching every present facet
  // over indexed fields (site/feed/source_kind/verified/date/confidence) before ranking, so
  // unrelated feeds and records don't crowd the results. Legacy top-level site/collection are
  // folded in by parseFilters. Site stays a special case (tagged-index guard) inside the helper.
  const filters = parseFilters(p);

  // The site facet also picks WHICH index to load. The root `/ask-index.json` holds Lima's units
  // only, so filtering it by any other slug returned nothing — a peer's record was unsearchable
  // however it was asked for. A named site loads its own index (and the vectors beside it); no
  // site searches every published site's index as one pool.
  const corpus = await loadCorpus(requestUrl, filters.site ?? null, env);
  const deduplicate = parseDeduplicate(p.deduplicate);
  // Facets are applied before the cross-site fold, so a facet a copy carries per site (its
  // county) still selects it; `deduplicate:"none"` keeps every site's copy, as it keeps every
  // version.
  const filtered = applyCorpusFilters(corpus.units, filters);
  const { units, shared } =
    corpus.originals && deduplicate !== "none"
      ? collapseSharedUnits(filtered, corpus.originals)
      : { units: filtered, shared: new Set<string>() };

  // Rank the whole (filtered) matched pool at a page-independent depth, then slice the
  // cursor window. Ranking the full pool — not just `offset + maxResults` deep — keeps the
  // hybrid order stable across cursor pages: RRF's last-place penalty depends on each input
  // list's length, so truncating the lists to the page depth would let single-list hits
  // drift between pages. The corpus is small (low hundreds of units) so full-depth ranking is
  // cheap, and only the sliced window (`maxResults + 1`, one look-ahead) is rendered, so
  // `full` mode still never materializes hits we'll drop.
  const prepared = prepare(units);
  const pool = await hybridSearch(prepared, query, prepared.n, env, requestUrl, corpus.embeddings);
  // Collapse a filing's version/duplicate cluster to its canonical member (#1590), retaining a
  // superseded version only when it carries a query-relevant term the canonical lacks. Runs over the
  // full ranked pool (before the cursor slice) so the canonical is chosen across every page and
  // pagination stays stable. Default-on; `deduplicate:"none"` reproduces the raw pool.
  const versionPolicy = parseVersionPolicy(p.version_policy);
  // Only load the version map when dedup will actually run — `none`/`all` are no-ops, so skip the
  // fetch entirely. Otherwise fail open: an unloadable map degrades dedup to a no-op, never a hard
  // failure (it's a refinement, not an essential like the ask-index).
  const versions: Map<string, VersionInfo> =
    deduplicate === "none" || versionPolicy === "all" ? new Map() : await loadDocVersionsSafe(requestUrl);
  const deduped = dedupeByCluster(pool, {
    deduplicate,
    versionPolicy,
    query,
    versions,
    access: { relOf: (h) => h.unit.doc_rel, textOf: (h) => `${h.unit.title} ${h.unit.text}` },
  });
  // Tier each hit's relevance band against the pool's top score (deduped is score-sorted, so
  // deduped[0] is the strongest match across every page) — not the page-local top, which would
  // spuriously promote page 2's leader to `direct` (#1591).
  const topScore = deduped.length > 0 ? deduped[0].score : 0;
  // A network-wide pool ranked on site-qualified keys; hand back each site's own unit (its id).
  const originals = corpus.originals;
  const ranked = originals
    ? deduped.map((h) => {
        const unit = originals.get(h.unit.id) ?? h.unit;
        return { ...h, unit: shared.has(h.unit.id) ? { ...unit, site: undefined } : unit };
      })
    : deduped;
  const window = renderHits(
    ranked.slice(offset, offset + knobs.maxResults + 1),
    query,
    mode,
    snippetTokens,
    topScore,
    requestUrl,
  );
  const governed = govern(window, { knobs, baseOffset: offset, shrink: shrinkSearchHit });

  return governedContent(governed);
}
