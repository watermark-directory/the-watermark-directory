// Resolve a tool call's `site` argument to the assets that hold that site's record.
//
// The MCP readers used to fetch only the root `/feeds/<name>.json` and `/ask-index.json`, which
// are Lima's bundle. A call naming another site therefore got Lima's rows (`get_timeline` ignored
// `site`) or nothing at all (`search_corpus` filtered Lima's units by a slug none of them carry).
// Each published peer now ships its own copy under `/network/<id>/`, and this is the one place a
// slug becomes a URL. An absent site keeps the historical default, Lima.

import { isSiteSlug, mcpSiteRoot } from "@watermark/core/mcpSites";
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
