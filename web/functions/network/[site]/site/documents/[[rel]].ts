// Legacy document-path redirects (#1887, epic #1884 phase 3).
//
// Until this phase, a source document lived at `…/site/documents/<rel>/` — the corpus directory
// tree used verbatim as the URL tree, reaching sixteen segments. Those URLs are cited, so they
// have to keep resolving; they now 301 to the document's stable handle at `/network/<site>/doc/<id>/`.
//
// WHY A FUNCTION AND NOT `_redirects`: Cloudflare Pages caps `_redirects` at 2,000 static + 100
// dynamic rules. Lima alone has 3,247 documents. A line per document is not merely ugly, it is
// over the platform limit and the deploy fails. Because the handle is a pure function of the rel
// (`documentId`), this computes the target at the edge and needs no map at all — one file instead
// of 3,247 impossible rules.
//
// A document that later MOVES to a different rel keeps its handle via `DOCUMENT_ID_PINS`, and the
// old URL still resolves here: the legacy path hashes to the handle it was minted under, which is
// the handle the pin preserves. So neither side of a move goes dead.
//
// LANDING-FIRST: the same prefix also held real pages — the documents index, the collection and
// container landings, `page-N`, and `catalog.json`. The URL-shortening pass moved all of them to
// `…/record/documents/…` (The record's own segment), so nothing real lives under this prefix any
// more and the whole of it is legacy. Rather than telling a landing from a document by shape (91
// documents genuinely sit at the same depth as a container landing), it asks the asset server
// whether the SAME path exists under `/record/documents/` and, if so, 301s there; only what is
// absent there too is treated as a document. No heuristics, and a new landing route needs no
// change here.
//
// WHY THIS STAYS A FUNCTION AT THE OLD PATH: `_redirects` is not applied to a route a Function
// serves, so the `/network/:site/site/* → /record/:splat` rule never reaches this prefix. This
// file is the only thing that answers here, which is why it handles the landing move as well.
//
// A retired site id (Lima's `american-sugar-creek-allen-co`) resolves to its owner here, so an old
// citation lands on `/network/lima/…` in one hop instead of chaining through a second 301.
import { documentId } from "@watermark/core/documentId";
import { siteBase, slugForSiteId } from "@watermark/core/routes";

interface RequestContext {
  request: Request;
  params: { site?: string | string[]; rel?: string | string[] };
  next: () => Promise<Response>;
  env?: { ASSETS?: { fetch(req: Request | string): Promise<Response> } };
}

/** Join a Pages catch-all param (string or string[]) back into a path, or "" when absent. */
function joinParam(value: string | string[] | undefined): string {
  if (Array.isArray(value)) return value.join("/");
  return value ?? "";
}

/**
 * Recover the `data/documents` rel from the legacy URL path.
 *
 * `docPagePath` escaped only what would break path parsing when Astro materialized the route
 * (`%`, `#`, `?`); spaces and `&` were left literal and the browser percent-encodes them on the
 * wire. `decodeURIComponent` per segment reverses both, and rejecting traversal keeps a crafted
 * path from addressing anything outside the corpus.
 */
export function relFromLegacyPath(raw: string): string | null {
  if (!raw) return null;
  let rel: string;
  try {
    rel = raw
      .split("/")
      .map((segment) => decodeURIComponent(segment))
      .join("/");
  } catch {
    return null; // malformed percent-encoding
  }
  rel = rel.replace(/^\/+/, "").replace(/\/+$/, "");
  if (!rel || rel.includes("..") || rel.includes("\0")) return null;
  // A rel always has a collection and a file: the catalog skips anything directly under
  // data/documents (`watermark.site.documents.build_documents`), so a single segment is a
  // collection landing, never a document.
  if (!rel.includes("/")) return null;
  return rel;
}

/** The permalink a legacy rel redirects to, site-scoped (a retired site id resolves to its owner). */
export function legacyRedirectTarget(site: string, rel: string): string {
  return `${siteBase(slugForSiteId(site))}/doc/${documentId(rel)}/`;
}

/**
 * Where a legacy `…/site/documents/<rest>` landing lives now: the same rest under the site's
 * `/record/documents/`, with the path's own encoding and trailing slash kept. `null` when the
 * path isn't under this prefix (a defensive no-op: the route only matches that prefix).
 */
export function movedLandingPath(pathname: string, site: string): string | null {
  const m = /^\/network\/[^/]+\/site\/documents(\/.*)?$/.exec(pathname);
  if (!m) return null;
  return `${siteBase(slugForSiteId(site))}/record/documents${m[1] ?? "/"}`;
}

function redirect(location: string): Response {
  return new Response(null, {
    status: 301,
    headers: {
      location,
      // The mapping is derived from the path and never changes for a given rel.
      "cache-control": "public, max-age=86400",
    },
  });
}

export const onRequest = async (ctx: RequestContext): Promise<Response> => {
  const site = joinParam(ctx.params.site);
  const url = new URL(ctx.request.url);
  const moved = site ? movedLandingPath(url.pathname, site) : null;
  if (!moved) return ctx.next();

  // Is this a landing that moved? Ask for the asset at its new address.
  const assets = ctx.env?.ASSETS;
  if (assets) {
    const there = await assets.fetch(new Request(new URL(moved, url).href, { method: "GET" }));
    if (there.status !== 404) return redirect(moved + url.search);
  }

  const raw = joinParam(ctx.params.rel);
  // The prefix itself and a bare collection were always landings, never documents.
  if (!raw.replace(/\/+$/, "").includes("/")) return redirect(moved + url.search);
  const rel = relFromLegacyPath(raw);
  if (!rel) return new Response("Not found", { status: 404 });
  return redirect(legacyRedirectTarget(site, rel));
};
