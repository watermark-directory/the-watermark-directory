// MCP Resources layer (#915): `resources/list` and `resources/read` handlers.
//
// Resources are exposed with the `watermark://{site}/feeds/{name}` URI scheme.
// The descriptor list is fetched from the `/mcp-resources.json` static endpoint
// (src/pages/mcp-resources.json.ts) which is built from the bundle manifest.
// Feed content is fetched from the static feed endpoints, and the `{site}` in the URI decides
// which: Lima's are the root `/feeds/{name}.json`, a peer's are its own
// `/network/{id}/feeds/{name}.json` (the same resolution the tool readers use, `mcpSite.ts`).
//
// This reader used to parse `{site}` and then fetch the root copy regardless, so
// `watermark://sidney/feeds/timeline` answered with Lima's chronology under Sidney's URI. The tool
// readers were moved off the root feeds first; this path was the one left behind. A peer feed that
// is not published is "not found", never Lima's rows.

import { fetchWithTimeout } from "./http";
import { McpError, RPC } from "./mcpDispatch";
import { siteAssetUrl } from "./mcpSite";

/**
 * Feeds that are one cross-site artifact rather than a site's record, served only at the root.
 * `hypotheses` is the network's matrix: its `assessments` rows each name their own site, and
 * `hypothesis-assessments` is filtered down to the URI's site below. An entry here is a claim that
 * the root file is not Lima's record. Check the endpoint before adding one.
 */
const NETWORK_GLOBAL_FEEDS: ReadonlySet<string> = new Set(["hypotheses"]);

interface McpResource {
  uri: string;
  name: string;
  description: string;
  mimeType: string;
}

/** Parse a `watermark://{site}/feeds/{name}` URI. Returns null if unrecognised. */
function parseWatermarkUri(uri: string): { site: string; feed: string } | null {
  const m = /^watermark:\/\/([^/]+)\/feeds\/([^/]+)$/.exec(uri);
  if (!m) return null;
  return { site: m[1], feed: m[2] };
}

export async function listResources(requestUrl: string): Promise<{ resources: McpResource[] }> {
  const url = new URL("/mcp-resources.json", requestUrl).toString();
  let res: Response;
  try {
    res = await fetchWithTimeout(url);
  } catch (e) {
    throw new McpError(RPC.INTERNAL_ERROR, `Failed to fetch resource manifest: ${String(e)}`);
  }
  if (!res.ok) {
    throw new McpError(RPC.INTERNAL_ERROR, `Resource manifest returned ${res.status}`);
  }
  const resources = (await res.json()) as McpResource[];
  return { resources };
}

export async function readResource(
  params: unknown,
  requestUrl: string,
): Promise<{ contents: Array<{ uri: string; mimeType: string; text: string }> }> {
  const p = (params ?? {}) as Record<string, unknown>;
  const uri = typeof p.uri === "string" ? p.uri : null;
  if (!uri) {
    throw new McpError(RPC.INVALID_PARAMS, "params.uri must be a string");
  }

  const parsed = parseWatermarkUri(uri);
  if (!parsed) {
    throw new McpError(
      RPC.INVALID_PARAMS,
      `Unknown resource URI: ${uri}. Expected watermark://{site}/feeds/{name}`,
    );
  }

  // Hypotheses and hypothesis-assessments share a combined static endpoint.
  const feedName = parsed.feed === "hypothesis-assessments" ? "hypotheses" : parsed.feed;

  // `siteAssetUrl` also rejects a `{site}` that is not slug-shaped, so it runs for every URI, the
  // network-global ones included: a malformed site never reaches a URL either way.
  const siteUrl = siteAssetUrl(`feeds/${feedName}.json`, requestUrl, parsed.site);
  const feedUrl = NETWORK_GLOBAL_FEEDS.has(feedName)
    ? new URL(`/feeds/${feedName}.json`, requestUrl).toString()
    : siteUrl;
  let res: Response;
  try {
    res = await fetchWithTimeout(feedUrl);
  } catch (e) {
    throw new McpError(RPC.INTERNAL_ERROR, `Failed to fetch feed: ${String(e)}`);
  }

  if (!res.ok) {
    throw new McpError(
      RPC.INVALID_PARAMS,
      `Resource not found: ${uri} (feed ${parsed.feed} returned ${res.status})`,
    );
  }

  const text = await res.text();

  // hypothesis-assessments: extract the assessments sub-key and filter by the
  // requested site so `watermark://lima/feeds/hypothesis-assessments` and
  // `watermark://fort-wayne/feeds/hypothesis-assessments` return distinct rows.
  let content = text;
  if (parsed.feed === "hypothesis-assessments") {
    try {
      const payload = JSON.parse(text) as { assessments?: Array<{ site?: string }> };
      const all = payload.assessments ?? [];
      const filtered = all.filter((a) => !a.site || a.site === parsed.site);
      content = JSON.stringify(filtered);
    } catch {
      // Return the raw text if parse fails.
    }
  }

  return {
    contents: [{ uri, mimeType: "application/json", text: content }],
  };
}
