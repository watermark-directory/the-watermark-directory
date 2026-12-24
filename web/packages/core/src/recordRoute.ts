/**
 * Where a record lives — the **one** place a record's route is minted.
 *
 * A record is what the extract stage read out of a source document, and until this module the site
 * kept the two on separate pages joined by a single link each way: the document page listed record
 * titles, the record page printed a filename in its footer. The ingest → extract coupling the
 * pipeline is built on was a thing a reader had to reconstruct by clicking.
 *
 * So a record now renders **on its source document's page** (`/doc/<handle>/`), as an anchored
 * section beside the pages it was read from. The document is the unit of ingest and the handle is
 * already the stable citation key in three runtimes (`documentId`), which is why the document's
 * address is the page and the record's is an anchor on it — not the other way round.
 *
 * Two things keep their own leaf at `/record/records/<group>/<id>/`:
 *
 *  - a record **not joined to a source document** — its extraction names no catalogued file
 *    (3 of Lima's 190: one connector pull, and the two OPC estimates, whose YAML carries no
 *    resolvable `source_path` even though the bundle they were read from is in the corpus);
 *  - a record whose source has **no page on this site** — the documents facet is locked, or the
 *    file is one the route filter excludes (`isRoutableDoc`).
 *
 * Resolution is per site and never optimistic, on the same terms as `cite.ts`: the unified address
 * is returned only when that document's page is actually built for the site being rendered.
 * Anything else falls back to the leaf, which always exists. No caller can mint a link into a 404.
 *
 * Every other route for the same record — the old leaf of a record that moved — is a forwarding
 * stub (`records/[group]/[id].astro`), so a citation printed before this change still lands.
 *
 * Before this module the leaf path was spelled out in six files, with and without its trailing
 * slash. `recordHref` is now the only function that may build one.
 *
 * NOT client-safe (`routableDocRels` reads the bundle). The `*In` variants are pure and take the
 * routable set as an argument, so a test drives them from a fixture.
 */
import { activeSite, hasFeed, loadFeed } from "./bundle";
import { isRoutableDoc } from "./docRouting";
import { docPermalinkForRel } from "./documentId";
import { slugify, type DocumentCollectionItem, type RecordItem } from "./feeds";
import { facetAvailable } from "./readiness";

/** The prefix every record leaf and group index shares — site-relative, pre-deploy-base. */
export const RECORD_ROUTE_BASE = "/record/records/";

/** What a route needs to know about a record — a `RecordItem` satisfies it. */
export type RecordRouteKey = Pick<RecordItem, "rel" | "group" | "source_doc_rel">;

/**
 * The record's anchor id — on the unified page, and on its own leaf. One function so the page that
 * prints the id and every link that targets it cannot disagree about how a rel is slugged.
 */
export function recordAnchor(rel: string): string {
  return slugify(rel);
}

/**
 * The record's own leaf, `/record/records/<group>/<id>/`. This is the address a record-only page
 * is served at and the address a forwarding stub occupies — **not** where to link a record. Link
 * with `recordHref`.
 */
export function recordLeafPath(record: Pick<RecordItem, "rel" | "group">): string {
  return `${RECORD_ROUTE_BASE}${record.group}/${slugify(record.rel)}/`;
}

/** A record group's index, `/record/records/<group>/`. */
export function recordGroupPath(group: string): string {
  return `${RECORD_ROUTE_BASE}${group}/`;
}

/** Per-site cache — the documents feed is read once per build, not once per link. */
const routableCache = new Map<string, ReadonlySet<string>>();

/**
 * The `data/documents` rels that have a page on this site. Empty when the documents facet is
 * locked or the feed is absent — the honest answer, and the one that sends every record on such a
 * site to its own leaf.
 */
export function routableDocRels(slug: string = activeSite()): ReadonlySet<string> {
  const hit = routableCache.get(slug);
  if (hit) return hit;
  const rels = new Set<string>();
  if (facetAvailable(slug, "documents") && hasFeed("documents", slug)) {
    for (const collection of loadFeed<DocumentCollectionItem[]>("documents", slug)) {
      for (const entry of collection.entries) if (isRoutableDoc(entry)) rels.add(entry.rel);
    }
  }
  routableCache.set(slug, rels);
  return rels;
}

/**
 * The source document whose page this record renders on, or `null` when it keeps its own leaf.
 * Pure: `routable` is the set of document rels that have a page.
 */
export function unifiedDocRelIn(record: RecordRouteKey, routable: ReadonlySet<string>): string | null {
  const docRel = record.source_doc_rel;
  return docRel && routable.has(docRel) ? docRel : null;
}

/** `unifiedDocRelIn` against a site's own documents. */
export function unifiedDocRel(record: RecordRouteKey, slug: string = activeSite()): string | null {
  return unifiedDocRelIn(record, routableDocRels(slug));
}

/**
 * Where to link a record — site-relative and pre-deploy-base, so callers wrap it in `withSite`.
 * Pure: `routable` is the set of document rels that have a page.
 */
export function recordHrefIn(record: RecordRouteKey, routable: ReadonlySet<string>): string {
  const docRel = unifiedDocRelIn(record, routable);
  return docRel ? `${docPermalinkForRel(docRel)}#${recordAnchor(record.rel)}` : recordLeafPath(record);
}

/** `recordHrefIn` against a site's own documents. The function every record link goes through. */
export function recordHref(record: RecordRouteKey, slug: string = activeSite()): string {
  return recordHrefIn(record, routableDocRels(slug));
}
