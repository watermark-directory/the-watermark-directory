/**
 * Which sites the MCP server can read, and where each one's assets live.
 *
 * The MCP bundle readers (`get_timeline`, `get_entities`, `get_documents`, `get_document`,
 * `get_facts`, `aggregate_facts`) and `search_corpus` used to read only the root-absolute
 * `/feeds/<name>.json` and `/ask-index.json` assets. Those are built with no site argument, so
 * they are Lima's bundle: `get_timeline {site:"sidney"}` returned Lima's chronology (the `site`
 * argument was accepted and ignored), and `search_corpus {site:"sidney"}` filtered a Lima-only
 * index down to nothing. Every peer's own record sat in its committed bundle, unserved.
 *
 * So each published peer now ships its own copy under its site root, and the Functions resolve a
 * slug to it here. Lima keeps the root paths — they ARE its assets, and `/api/ask` reads them.
 *
 * Zero-dependency apart from `routes.ts`, because the Pages Functions import it: the build side
 * (which sites to emit) lives in the Astro routes, keyed off `searchShardRefs()`.
 */
import { LIMA_SLUG, siteBase } from "./routes";

/** The bundle feeds the MCP readers fetch, and so the ones every published peer must ship. */
export const MCP_SITE_FEEDS = ["timeline", "entities", "documents", "records", "facts"] as const;
export type McpSiteFeed = (typeof MCP_SITE_FEEDS)[number];

/** A registry slug is lower-case kebab; anything else never names a site and never reaches a URL. */
const SLUG_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;

/** True when `site` is shaped like a registry slug (says nothing about whether it is published). */
export function isSiteSlug(site: string): boolean {
  return SLUG_RE.test(site);
}

/**
 * The URL root (no deploy base) holding `site`'s MCP assets: `""` for Lima — the root
 * `/feeds/*` and `/ask-index.json` — else the site's `/network/<id>` root.
 */
export function mcpSiteRoot(site: string | null | undefined): string {
  if (!site || site === LIMA_SLUG) return "";
  return siteBase(site);
}
