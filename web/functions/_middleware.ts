/**
 * Global Pages Function middleware — pre-launch gate (deploy/features.yaml `preLaunch`).
 *
 * When PRE_LAUNCH_ENABLED=true:
 *   GET /                      → rewrite to /pre-launch (URL stays /; no redirect)
 *   GET /<any non-asset route> → 302 redirect to /
 *   /api/* and static assets   → pass through unchanged
 *
 * Exception: a request carrying a valid __ea cookie (HMAC-signed, non-expired) passes
 * through all routes regardless of PRE_LAUNCH_ENABLED (#1013).
 *
 * Revocation note: the __ea cookie is stateless and carries a 7-day embedded expiry.
 * Revoking early-access group membership (via the admin UI) removes the user from
 * Cognito but does NOT immediately invalidate outstanding cookies — they remain valid
 * until they expire or EARLY_ACCESS_SECRET is rotated. For the beta cohort this
 * window is acceptable; rotate the secret if immediate revocation is required.
 *
 * After the gate, old record citations redirect to their document anchors (#2583).
 * Other requests pass through to static assets or the API.
 *
 * ## Host canonicalization (runs first, independent of the pre-launch flag)
 *
 * The site is canonical at `APP_BASE_URL` (the.watermark.directory). Cloudflare Pages also
 * serves every deploy at `the-watermark-directory.pages.dev` and at per-branch/per-commit
 * preview hosts under it, and for a while the build named pages.dev as canonical, so Google
 * indexed that copy. Now:
 *
 *   - GET/HEAD on the production alias (`<project>.pages.dev`, exactly) outside `/api/` →
 *     301 to the same path + query on `APP_BASE_URL`. API calls are never redirected: a POST
 *     must not be bounced, and MCP clients configured against the old host keep working.
 *   - Every response served from a `*.pages.dev` host carries `X-Robots-Tag: noindex`, so
 *     neither the alias's API nor a preview deploy is ever indexed.
 *
 * With `APP_BASE_URL` unset (`wrangler pages dev`, tests) the step is a no-op.
 */

import { recordRedirect } from "./api/_lib/recordRedirect";
import { isValidEaCookie } from "./api/_lib/eaCookie";

interface Env {
  /** The canonical public origin (wrangler.toml `[vars]`), e.g. https://the.watermark.directory. */
  APP_BASE_URL?: string;
  /** Written by `pulumi up` from deploy/features.yaml `preLaunch`. */
  PRE_LAUNCH_ENABLED?: string;
  AUTH_ENABLED?: string;
  /** Shared secret for __ea HMAC verification. Absent = bypass branch unreachable. */
  EARLY_ACCESS_SECRET?: string;
  /** Cloudflare Pages asset-serving binding — always available in Pages Functions. */
  ASSETS: { fetch(req: Request | string, init?: RequestInit): Promise<Response> };
}

type PagesFunction = (context: {
  request: Request;
  env: Env;
  next: () => Promise<Response>;
}) => Promise<Response>;

function parseCookieValue(cookieHeader: string, name: string): string | null {
  for (const part of cookieHeader.split(";")) {
    const [k, ...rest] = part.trim().split("=");
    if (k.trim() === name) return rest.join("=").trim();
  }
  return null;
}

const PAGES_DEV_SUFFIX = ".pages.dev";

/** Whether `host` is a Cloudflare Pages host (the production alias or any preview under it). */
function isPagesDevHost(host: string): boolean {
  return host === PAGES_DEV_SUFFIX.slice(1) || host.endsWith(PAGES_DEV_SUFFIX);
}

/**
 * The production alias is `<project>.pages.dev` — exactly one label before `pages.dev`.
 * A preview is `<branch-or-hash>.<project>.pages.dev` (two or more), and is left in place.
 */
function isProductionAlias(host: string): boolean {
  if (!host.endsWith(PAGES_DEV_SUFFIX)) return false;
  const label = host.slice(0, -PAGES_DEV_SUFFIX.length);
  return label.length > 0 && !label.includes(".");
}

/** Copy a response with `X-Robots-Tag: noindex` added (headers on a fetched Response are immutable). */
function withNoindex(res: Response): Response {
  const out = new Response(res.body, res);
  out.headers.set("X-Robots-Tag", "noindex");
  return out;
}

/**
 * The host step: a 301 to the canonical origin for a page request on the production alias,
 * `null` otherwise. Exported for tests.
 */
export function canonicalRedirect(request: Request, canonicalOrigin: string | undefined): Response | null {
  if (!canonicalOrigin) return null;
  const url = new URL(request.url);
  if (!isProductionAlias(url.hostname)) return null;
  if (request.method !== "GET" && request.method !== "HEAD") return null;
  if (url.pathname.startsWith("/api/")) return null;
  let target: URL;
  try {
    // Parse the origin first and SET the path. Resolving `pathname` against it as a relative
    // reference would read a `//other.host/x` path as an authority and redirect off-site.
    target = new URL(canonicalOrigin);
  } catch {
    return null; // a malformed APP_BASE_URL must not take the site down
  }
  target.pathname = url.pathname;
  target.search = url.search;
  target.hash = "";
  if (target.host === url.host) return null;
  return new Response(null, { status: 301, headers: { Location: target.href, "X-Robots-Tag": "noindex" } });
}

export const onRequest: PagesFunction = async (context) => {
  const { request, env } = context;
  const host = new URL(request.url).hostname;
  const redirect = canonicalRedirect(request, env.APP_BASE_URL);
  if (redirect) return redirect;
  const res = await preLaunchGate({
    ...context,
    next: async () => (await recordRedirect(request, env.ASSETS)) ?? context.next(),
  });
  return env.APP_BASE_URL && isPagesDevHost(host) ? withNoindex(res) : res;
};

const preLaunchGate: PagesFunction = async ({ request, env, next }) => {
  if (env.PRE_LAUNCH_ENABLED !== "true") {
    return next();
  }

  const url = new URL(request.url);
  const { pathname } = url;

  // Pass through: API routes and anything with a file extension (assets, fonts, etc.)
  if (pathname.startsWith("/api/") || /\.[a-zA-Z0-9]+$/.test(pathname)) {
    return next();
  }

  // A visitor must be able to complete sign-in before they have an early-access cookie.
  if (env.AUTH_ENABLED === "true" && /^\/account\/(login|callback)\/?$/.test(pathname)) {
    return next();
  }

  // Early-access bypass: verify __ea cookie before any redirect.
  if (env.EARLY_ACCESS_SECRET) {
    const cookieHeader = request.headers.get("cookie");
    const eaValue = cookieHeader ? parseCookieValue(cookieHeader, "__ea") : null;
    if (eaValue && (await isValidEaCookie(eaValue, env.EARLY_ACCESS_SECRET))) {
      return next();
    }
  }

  // / → serve the pre-launch page content (rewrite; URL stays /)
  if (pathname === "/" || pathname === "") {
    return env.ASSETS.fetch(new URL("/pre-launch", request.url).toString());
  }

  // Every other non-asset route → redirect to / so the pre-launch page is the only exit
  return Response.redirect(new URL("/", request.url).toString(), 302);
};
