/**
 * The URL roots for the network's sites and their stories — the single source of truth.
 *
 * Plain string constants/functions with NO Astro/runtime dependency, so `astro.config.ts`
 * can import them too (it feeds `SITE_BASE` to the base-aware `rehype-doc-links` plugin).
 * The live site was historically rooted at `/bosc`; every site now lives under
 * `/network/<id>` so they're clean siblings, and an investigation is a *story* beneath a
 * site (so a site can host several over time — `/network/<id>/stories/<codename>`).
 *
 * The parameterized core (`siteBase`/`walkBase`) keys off the registry `slug` (the same
 * key the Python `bosc.sites` peer uses for facility maps, grouping, …). Every site's URL id
 * IS its slug; Lima's was `american-sugar-creek-allen-co` until the URL-shortening pass (see
 * `LEGACY_SITE_URL_IDS`). This module keeps its zero-dependency contract so `sites.ts` can
 * import `siteBase` from it without a cycle.
 */

/** The live reference site's registry slug. */
export const LIMA_SLUG = "lima";

/** The default (and, today, only) story codename hosted under the Lima site. */
export const DEFAULT_STORY_CODENAME = "project-bosc";

/**
 * Retired site URL ids → the registry slug that now owns them.
 *
 * Lima was the one site whose URL id differed from its slug: it lived at
 * `/network/american-sugar-creek-allen-co` (the historical re-root). The URL-shortening pass gave
 * it `/network/lima`, like every other site, so a site's URL id IS its slug with no exceptions.
 * The old id survives only here, for the two places that must still recognize an old address:
 * `slugForSiteId` (a request that reaches the build under the old id still resolves to Lima) and
 * the legacy-document Function, which emits its redirect under the new id so it never chains
 * through a second 301. `public/_redirects` carries the static half.
 */
export const LEGACY_SITE_URL_IDS: Readonly<Record<string, string>> = {
  "american-sugar-creek-allen-co": LIMA_SLUG,
};

/**
 * A site's URL root from its registry slug, with NO deploy-base prefix.
 * `siteBase("lima")` → `/network/lima`; `siteBase("fort-wayne")` → `/network/fort-wayne`.
 */
export function siteBase(slug: string): string {
  return `/network/${slug}`;
}

/**
 * Resolve a registry slug from a `/network/<id>/` URL segment — the inverse of `siteBase`.
 * The id IS the slug, except a retired id (`LEGACY_SITE_URL_IDS`), which resolves to its owner.
 * Used by the middleware to set the active site from the request path (#724/#739).
 */
export function slugForSiteId(id: string): string {
  return LEGACY_SITE_URL_IDS[id] ?? id;
}

/**
 * A walk's URL root (`<siteBase>/walk/<codename>`) — a site can host several walks.
 * `walkBase("lima", "project-bosc")` → the Project BOSC walk root.
 *
 * **`/walk/`, not `/stories/`, since #1972** (epic #1968). The editorial walk and the
 * reader-composed **Walk** (#1090 — `/stories/compose|mine|read`) shared one route namespace and
 * one noun while being unrelated systems: one is a curated teaching artifact the project authors,
 * the other is user-generated content a reader assembles. `Walk` now means only the latter.
 * Old `/stories/<codename>/…` paths redirect (`public/_redirects`).
 */
export function walkBase(slug: string, codename: string): string {
  return `${siteBase(slug)}/walk/${codename}`;
}

/** The live reference site's URL root (was `/bosc`). The Lima specialization of `siteBase`. */
export const SITE_BASE = siteBase(LIMA_SLUG);

/** The Project BOSC walk under that site — the Lima specialization of `walkBase`. */
export const WALK_BASE = walkBase(LIMA_SLUG, DEFAULT_STORY_CODENAME);

/**
 * Build a Lima-site URL with NO deploy-base prefix — the Astro-free peer of `withSite()`
 * (`src/lib/site.ts`). Use this in `.ts` modules that must stay free of `import.meta.env`
 * (anything `astro.config.ts` / the rehype plugin can reach) or that emit *stored* canonical
 * paths (the search / ask index), where the deploy base is applied at render, not at storage.
 * `siteUrl("/record/")` → `/network/lima/record/`.
 *
 * This is the Lima-pinned convenience; the slug-parameterized peer is `siteBase(slug) + path`.
 */
export function siteUrl(path = ""): string {
  return `${SITE_BASE}${path}`;
}

/** The story-root peer of `siteUrl()` — `storyUrl("/water")` → the flattened chapter path. */
export function storyUrl(path = ""): string {
  return `${WALK_BASE}${path}`;
}
