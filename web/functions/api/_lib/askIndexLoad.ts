// Fetch the build-time ask-index (`/ask-index.json`, #209) as a static asset from the
// same origin and cache the parsed units in module scope. The asset is immutable per
// deploy, so caching across requests in the same Workers isolate is safe and saves a
// fetch + parse on every question. Mirrors how the search box fetches its index — the
// retrieval glue stays dependency-free.

import { fetchWithTimeout } from "./http";
import type { AskUnit } from "./retrieval";

// Keyed by resolved URL: the root `/ask-index.json` is Lima's, and each published peer ships its
// own `/network/<id>/ask-index.json`, so one isolate may hold several.
const cached = new Map<string, AskUnit[]>();

/** Test seam: drop the isolate cache. */
export function _resetAskIndexCache(): void {
  cached.clear();
}

/** The index asset does not exist at that URL — for a site-scoped load, the site is unpublished. */
export class AskIndexNotFound extends Error {}

/**
 * Load the ask-index. `indexUrl` overrides the default same-origin asset URL (set via
 * the optional `ASK_INDEX_URL` var, e.g. for a sharded/CDN index). Throws if the asset
 * is missing or malformed — the route turns that into a 500 (misconfigured deploy).
 */
export async function loadAskIndex(requestUrl: string, indexUrl?: string): Promise<AskUnit[]> {
  const url = indexUrl ?? new URL("/ask-index.json", requestUrl).toString();
  const hit = cached.get(url);
  if (hit) return hit;
  const res = await fetchWithTimeout(url);
  if (res.status === 404) throw new AskIndexNotFound(`ask-index not found: ${url}`);
  if (!res.ok) throw new Error(`ask-index fetch failed: ${res.status}`);
  const units = (await res.json()) as AskUnit[];
  if (!Array.isArray(units)) throw new Error("ask-index is not an array");
  cached.set(url, units);
  return units;
}
