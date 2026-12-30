import { describe, expect, it, vi } from "vitest";
import { onRequest } from "../_middleware";

const origin = "https://example.org";
const leaf = "/network/sample/record/records/permits/file-yaml";
const target = "/network/sample/doc/abc12345/#file-yaml";
function request(path: string, method = "GET", destination = target) {
  const fetch = vi.fn(async () => Response.json({ [`${leaf}/`]: destination }));
  const next = vi.fn(async () => new Response("next"));
  const result = onRequest({
    request: new Request(origin + path, { method }),
    env: { ASSETS: { fetch } },
    next,
  });
  return { result, fetch, next };
}

describe("record citation Function", () => {
  for (const method of ["GET", "HEAD"]) {
    for (const suffix of ["", "/"]) {
      it(`${method} preserves the query before the record fragment for ${leaf}${suffix}`, async () => {
        const { result, fetch, next } = request(`${leaf + suffix}?a=x%26y&a=2`, method);
        const response = await result;
        expect(response.status).toBe(301);
        expect(response.headers.get("Location")).toBe(
          `${origin}/network/sample/doc/abc12345/?a=x%26y&a=2#file-yaml`,
        );
        expect(fetch).toHaveBeenCalledWith(`${origin}/record-redirects.json`);
        expect(next).not.toHaveBeenCalled();
      });
    }
  }
  it("handles the old record segment and retired aliases without chaining", async () => {
    const { LEGACY_SITE_URL_IDS, SITE_BASE } = await import("@watermark/core/routes");
    const suffix = "/records/permits/file-yaml/";
    for (const prefix of [
      "/site",
      "/bosc/site",
      ...Object.keys(LEGACY_SITE_URL_IDS).flatMap((id) => [`/network/${id}/site`, `/network/${id}/record`]),
    ]) {
      const response = await onRequest({
        request: new Request(origin + prefix + suffix),
        env: {
          ASSETS: {
            fetch: async () =>
              Response.json({ [`${SITE_BASE}/record${suffix}`]: `${SITE_BASE}/doc/abc12345/#file-yaml` }),
          },
        },
        next: async () => new Response("miss"),
      });
      expect(response.headers.get("Location")).toBe(`${origin}${SITE_BASE}/doc/abc12345/#file-yaml`);
    }
  });
  it("does not redirect to a loop, another origin or the wrong anchor", async () => {
    for (const bad of [leaf, `https://other.example${target}`, target.replace("#file", "#other")]) {
      const { result, next } = request(leaf, "GET", bad);
      await result;
      expect(next).toHaveBeenCalledOnce();
    }
  });
  it("passes through standalone records, other sites, unknown paths and non-read methods", async () => {
    for (const path of [`${leaf}-other`, leaf.replace("sample", "other"), "/unknown"]) {
      expect(await (await request(path).result).text()).toBe("next");
    }
    const post = request(leaf, "POST");
    await post.result;
    expect(post.fetch).not.toHaveBeenCalled();
    expect(post.next).toHaveBeenCalledOnce();
  });
});
