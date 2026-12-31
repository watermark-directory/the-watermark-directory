// Host canonicalization in the global Pages middleware: the production pages.dev alias 301s to
// the canonical origin, and anything served from a *.pages.dev host is marked noindex — so
// Google indexes the.watermark.directory, not the Cloudflare alias it found first.

import { describe, expect, it } from "vitest";
import { canonicalRedirect, onRequest } from "@watermark/functions/_middleware";

const CANONICAL = "https://the.watermark.directory";
const ALIAS = "https://the-watermark-directory.pages.dev";
const PREVIEW = "https://3f2a91c0.the-watermark-directory.pages.dev";

type Ctx = Parameters<typeof onRequest>[0];

function ctx(url: string, init: RequestInit = {}, env: Partial<Ctx["env"]> = {}): Ctx {
  return {
    request: new Request(url, init),
    env: {
      APP_BASE_URL: CANONICAL,
      ASSETS: { fetch: async () => new Response("pre-launch page") },
      ...env,
    },
    next: async () => new Response("page", { status: 200, headers: { "content-type": "text/html" } }),
  };
}

describe("canonicalRedirect", () => {
  it("301s a page on the production alias to the same path + query on the canonical origin", () => {
    const res = canonicalRedirect(new Request(`${ALIAS}/network/lima/study/?h=water#x`), CANONICAL);
    expect(res?.status).toBe(301);
    expect(res?.headers.get("Location")).toBe(`${CANONICAL}/network/lima/study/?h=water`);
  });

  it("keeps a double-slash path on the canonical origin (no open redirect)", () => {
    const res = canonicalRedirect(new Request(`${ALIAS}//outside.example/path?q=1`), CANONICAL);
    expect(res?.status).toBe(301);
    const location = new URL(res?.headers.get("Location") ?? "");
    expect(location.origin).toBe(CANONICAL);
    expect(location.pathname).toBe("//outside.example/path");
    expect(location.search).toBe("?q=1");
  });

  it("redirects HEAD too, and static assets", () => {
    expect(canonicalRedirect(new Request(`${ALIAS}/robots.txt`, { method: "HEAD" }), CANONICAL)?.status).toBe(
      301,
    );
    expect(canonicalRedirect(new Request(`${ALIAS}/sitemap-index.xml`), CANONICAL)?.status).toBe(301);
  });

  it("never redirects the API or a non-GET method", () => {
    expect(canonicalRedirect(new Request(`${ALIAS}/api/ask`), CANONICAL)).toBeNull();
    expect(
      canonicalRedirect(new Request(`${ALIAS}/submit`, { method: "POST", body: "x" }), CANONICAL),
    ).toBeNull();
  });

  it("leaves preview deploys and the canonical host alone", () => {
    expect(canonicalRedirect(new Request(`${PREVIEW}/about`), CANONICAL)).toBeNull();
    expect(canonicalRedirect(new Request(`${CANONICAL}/about`), CANONICAL)).toBeNull();
  });

  it("is a no-op without a configured or valid canonical origin", () => {
    expect(canonicalRedirect(new Request(`${ALIAS}/about`), undefined)).toBeNull();
    expect(canonicalRedirect(new Request(`${ALIAS}/about`), "not a url")).toBeNull();
  });
});

describe("onRequest", () => {
  it("redirects the alias before the pre-launch gate", async () => {
    const res = await onRequest(ctx(`${ALIAS}/about`, {}, { PRE_LAUNCH_ENABLED: "true" }));
    expect(res.status).toBe(301);
    expect(res.headers.get("Location")).toBe(`${CANONICAL}/about`);
  });

  it("marks the alias's API responses noindex without redirecting them", async () => {
    const res = await onRequest(ctx(`${ALIAS}/api/submit`, { method: "POST", body: "{}" }));
    expect(res.status).toBe(200);
    expect(res.headers.get("X-Robots-Tag")).toBe("noindex");
  });

  it("serves preview deploys with noindex", async () => {
    const res = await onRequest(ctx(`${PREVIEW}/about`));
    expect(res.status).toBe(200);
    expect(res.headers.get("X-Robots-Tag")).toBe("noindex");
    expect(await res.text()).toBe("page");
  });

  it("does not touch the canonical host", async () => {
    const res = await onRequest(ctx(`${CANONICAL}/about`));
    expect(res.status).toBe(200);
    expect(res.headers.get("X-Robots-Tag")).toBeNull();
  });

  it("still applies the pre-launch gate on the canonical host", async () => {
    const res = await onRequest(ctx(`${CANONICAL}/about`, {}, { PRE_LAUNCH_ENABLED: "true" }));
    expect(res.status).toBe(302);
    expect(new URL(res.headers.get("Location") ?? "").pathname).toBe("/");
  });

  it("is inert under wrangler pages dev (no APP_BASE_URL)", async () => {
    const res = await onRequest(ctx(`${ALIAS}/about`, {}, { APP_BASE_URL: undefined }));
    expect(res.status).toBe(200);
    expect(res.headers.get("X-Robots-Tag")).toBeNull();
  });
});

describe("pre-launch sign-in", () => {
  it.each([
    "/account/login",
    "/account/callback/?code=test",
    "/account",
    "/submit",
    "/ask",
  ])("only allows the two sign-in steps before early access is granted (%s)", async (path) => {
    const env = { PRE_LAUNCH_ENABLED: "true", AUTH_ENABLED: "true" };
    const response = await onRequest(ctx(CANONICAL + path, {}, env));
    expect(response.status).toBe(path.startsWith("/account/") ? 200 : 302);
    const disabled = await onRequest(ctx(CANONICAL + path, {}, { ...env, AUTH_ENABLED: "false" }));
    expect(disabled.status).toBe(302);
  });
});
