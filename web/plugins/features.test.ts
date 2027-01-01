import { describe, expect, it, vi } from "vitest";
import { resolveFeatures } from "./features";

const config = {
  ask: true,
  submissions: true,
  docs: true,
  auth: true,
  stories: true,
  contacts: true,
  mcp: true,
  rum: true,
  preLaunch: false,
};
const env = {
  PUBLIC_TURNSTILE_SITE_KEY: "test",
  PUBLIC_COGNITO_CLIENT_ID: "client",
  PUBLIC_COGNITO_DOMAIN: "auth.example.org",
};

describe("build-time feature switches", () => {
  it.each([
    [true, false],
    [false, true],
    [false, false],
    [true, true],
  ])("resolves Ask=%s and Submit=%s independently with a shared Turnstile key", (ask, submissions) => {
    expect(resolveFeatures({ ...config, ask, submissions }, env)).toEqual({ ...config, ask, submissions });
  });
  it("omits both forms without Turnstile and hides account-dependent tools without Cognito", () => {
    expect(resolveFeatures(config, {})).toEqual({
      ...config,
      ask: false,
      submissions: false,
      auth: false,
      stories: false,
    });
  });
  it("respects disabled features even with credentials and stale public flags", () => {
    expect(
      resolveFeatures(
        { ...config, auth: false, ask: false, contacts: false },
        {
          ...env,
          PUBLIC_ASK_ENABLED: "true",
          PUBLIC_CONTACTS_ENABLED: "true",
        },
      ),
    ).toEqual({ ...config, auth: false, stories: false, ask: false, contacts: false });
  });
  it("rejects malformed switches", () => {
    expect(() => resolveFeatures({ ...config, ask: "false" }, env)).toThrow("ask");
  });
});

describe("rendered feature destinations", () => {
  it.each([
    [true, false],
    [false, true],
    [false, false],
    [true, true],
  ])("keeps navigation, correction links and search handoffs consistent for Ask=%s Submit=%s", async (ask, submissions) => {
    vi.resetModules();
    vi.stubEnv("PUBLIC_ASK_ENABLED", String(ask));
    vi.stubEnv("PUBLIC_SUBMISSIONS_ENABLED", String(submissions));
    vi.stubEnv("PUBLIC_MCP_ENABLED", "false");
    try {
      const { sections, navSurfaces, contextualLeaves } = await import("@watermark/core/nav");
      const { renderAskHandoff } = await import("../src/scripts/searchEngine");
      const links = navSurfaces().flatMap((surface) => surface.links.map((link) => link.href));
      const indexed = sections().map((section) => section.href);
      for (const urls of [links, indexed]) {
        expect(urls.includes("/ask")).toBe(ask);
        expect(urls.includes("/submit")).toBe(submissions);
        expect(urls).not.toContain("/network/connect");
        expect(urls).not.toContain("/research/playground");
      }
      expect(contextualLeaves().some((leaf) => leaf.href.endsWith("/submit"))).toBe(submissions);
      expect(Boolean(renderAskHandoff("water", "", 0))).toBe(ask);
    } finally {
      vi.unstubAllEnvs();
      vi.resetModules();
    }
  });
});
