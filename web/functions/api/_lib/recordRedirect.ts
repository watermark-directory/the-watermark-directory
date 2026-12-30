import { SITE_BASE, siteBase, slugForSiteId } from "@watermark/core/routes";

// A Pages Function can intercept a request before _redirects applies. Recognize
// the earlier /site/ segment and retired site ids here as well (#2359, #2583).
// Limit the asset lookup to record leaves, never the group or document pages.
const LEAF =
  /^\/(?:network\/([a-z0-9-]+)\/(?:site|record)|site|bosc\/(?:site|record))\/records\/([a-z0-9-]+)\/([a-z0-9-]+)\/?$/;

export async function recordRedirect(
  request: Request,
  assets: { fetch(url: string): Promise<Response> },
): Promise<Response | null> {
  if (request.method !== "GET" && request.method !== "HEAD") return null;
  const url = new URL(request.url);
  const match = LEAF.exec(url.pathname);
  if (!match) return null;
  const [, site, group, id] = match;
  const base = site ? siteBase(slugForSiteId(site)) : SITE_BASE;
  const leaf = `${base}/record/records/${group}/${id}/`;
  const response = await assets.fetch(new URL("/record-redirects.json", url).href);
  if (!response.ok) return null;
  const redirects = (await response.json()) as Record<string, string>;
  const target = redirects[leaf];
  if (!target) {
    // Real standalone records and 404s still belong to the static server.
    if (url.pathname === leaf || url.pathname === leaf.slice(0, -1)) return null;
    url.pathname = leaf;
  } else {
    const destination = new URL(target, url);
    if (
      destination.origin !== url.origin ||
      !destination.pathname.startsWith(`${base}/doc/`) ||
      destination.hash !== `#${id}`
    )
      return null;
    url.pathname = destination.pathname;
    url.hash = destination.hash;
  }
  return Response.redirect(url.href, 301);
}
