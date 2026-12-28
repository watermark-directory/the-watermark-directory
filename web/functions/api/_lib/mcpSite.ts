// Resolve a tool call's `site` argument to the assets that hold that site's record.
//
// The MCP readers used to fetch only the root `/feeds/<name>.json` and `/ask-index.json`, which
// are Lima's bundle. A call naming another site therefore got Lima's rows (`get_timeline` ignored
// `site`) or nothing at all (`search_corpus` filtered Lima's units by a slug none of them carry).
// Each published peer now ships its own copy under `/network/<id>/`, and this is the one place a
// slug becomes a URL. An absent site keeps the historical default, Lima.

import { isSiteSlug, mcpSiteRoot } from "@watermark/core/mcpSites";
import { fetchWithTimeout } from "./http";
import { McpError, RPC } from "./mcpDispatch";

/** The call's `site`, trimmed; null when absent or blank (→ the default site, Lima). */
export function siteParam(p: Record<string, unknown>): string | null {
  return typeof p.site === "string" && p.site.trim() ? p.site.trim() : null;
}

/** A tool-level rejection for a site this deploy publishes nothing for. */
export function unknownSite(site: string): McpError {
  return new McpError(
    RPC.INVALID_PARAMS,
    `No published MCP bundle for site "${site}". Use a registry slug of a published site ` +
      `(e.g. lima, sidney, findlay); get_hypotheses lists the sites under investigation.`,
  );
}

/**
 * The absolute URL of `asset` (e.g. `feeds/timeline.json`, `ask-index.json`) for `site`. Throws
 * `unknownSite` for a value that cannot be a slug, so a malformed argument never reaches a URL.
 */
export function siteAssetUrl(asset: string, requestUrl: string, site: string | null): string {
  if (site !== null && !isSiteSlug(site)) throw unknownSite(site);
  return new URL(`${mcpSiteRoot(site)}/${asset}`, requestUrl).toString();
}

// Keyed by resolved URL, like the ask-index cache: the manifest is immutable per deploy.
const sitesCache = new Map<string, Promise<string[]>>();

/** Test seam: drop the isolate cache. */
export function _resetMcpSitesCache(): void {
  sitesCache.clear();
}

async function fetchMcpSites(url: string): Promise<string[]> {
  const res = await fetchWithTimeout(url);
  if (!res.ok) throw new Error(`mcp-sites fetch failed: ${res.status}`);
  const body = (await res.json()) as { sites?: unknown };
  const sites = Array.isArray(body?.sites) ? body.sites : null;
  if (!sites || sites.length === 0 || !sites.every((s) => typeof s === "string" && isSiteSlug(s))) {
    throw new Error("mcp-sites.json is malformed");
  }
  return [...new Set(sites as string[])];
}

/**
 * Every site whose MCP assets this deploy publishes, from the build-time `/mcp-sites.json`
 * (`src/pages/mcp-sites.json.ts`). A network-wide read fans out over exactly this list, so it can
 * never name a shard the build did not write, and a newly published peer joins with no edit here.
 * Throws when the manifest is missing or malformed: answering from Lima alone would silently
 * narrow a search the caller was told spans the network.
 */
export function loadMcpSites(requestUrl: string): Promise<string[]> {
  const url = new URL("/mcp-sites.json", requestUrl).toString();
  let inflight = sitesCache.get(url);
  if (!inflight) {
    inflight = fetchMcpSites(url);
    // Don't pin a failure for the isolate's lifetime — a transient fetch error retries next call.
    inflight.catch(() => sitesCache.delete(url));
    sitesCache.set(url, inflight);
  }
  return inflight;
}
