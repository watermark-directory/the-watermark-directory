/**
 * The set of `data/documents` rels the PUBLIC `/api/doc` gate admits (#280, fixed in #2149).
 *
 * `/published-documents.json` is a **network-global** static endpoint — one asset, at the domain
 * root, for one origin — while `documents` is a **per-site** feed. That mismatch is the whole
 * reason this module exists.
 *
 * `getStaticPaths` and a global route both run **outside** the request-time active-site ALS, so a
 * bare `loadFeed("documents")` there resolves *Lima's* bundle whatever site is being built (see
 * `withSitePaths` in `sites.ts`, which documents the same hazard for dynamic routes). The gate
 * asset was written that way, so it carried Lima's published set and nobody else's — and the
 * Function 404s anything the set does not name, **before** it ever asks R2. Measured on production
 * 2026-09-04: of 392 published documents the build offered, the gate admitted 140 and served 26.
 * 252 were unreachable by construction, at any deploy freshness, with the bytes present in R2 for
 * 24 of them.
 *
 * Include selectable site catalogs and the exact published editions linked from the
 * research pages. Loading a queued site's bundle for those pages
 * must never grant access to the rest of its catalog.
 */

import { adamsRecords, adamsSite } from "./adamsRecords";
import { hasFeed, loadFeed, manifestOrNull } from "./bundle";
import type { DocumentCollectionItem } from "./feeds";
import { fortRecoveryRecords, fortRecoverySite } from "./fortRecoveryRecords";
import { exportedSiteSlugs } from "./sites";

/** Reads one site's `documents` feed, or returns `null` when that site has no such feed. */
export type DocumentFeedReader = (slug: string) => DocumentCollectionItem[] | null;

/**
 * The published rels across `slugs`, sorted and de-duplicated — the testable core (#2149).
 *
 * Sorted so the emitted asset is byte-stable across builds: the union's iteration order follows
 * the site list, which would otherwise reshuffle the whole file when a site is promoted.
 */
export function publishedRelsFrom(slugs: readonly string[], read: DocumentFeedReader): string[] {
  const rels = new Set<string>();
  for (const slug of slugs) {
    const collections = read(slug);
    if (collections === null) continue; // no bundle / no documents feed for that site
    for (const coll of collections) {
      for (const entry of coll.entries) {
        if (entry.published) rels.add(entry.rel);
      }
    }
  }
  return [...rels].sort();
}

/** The research page and the gate share the exact same feed filter. */
export function adamsSections() {
  return adamsRecords(loadFeed<DocumentCollectionItem[]>("documents", adamsSite));
}

export function stormwaterFilings() {
  return fortRecoveryRecords(loadFeed<DocumentCollectionItem[]>("documents", fortRecoverySite));
}

export function publishedRels(): string[] {
  const sites = publishedRelsFrom(exportedSiteSlugs(), (slug) =>
    manifestOrNull(slug) && hasFeed("documents", slug)
      ? loadFeed<DocumentCollectionItem[]>("documents", slug)
      : null,
  );
  const research = adamsSections().flatMap((s) => s.records.map(({ entry }) => entry.rel));
  return [...new Set([...sites, ...research, ...stormwaterFilings().map(([rel]) => rel)])].sort();
}
