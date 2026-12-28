import { join } from "node:path";
import { afterAll, beforeAll, describe, expect, it, vi } from "vitest";
import type { GeoFeature } from "./geoStyle";

// The corridor map's merged feed is per site. It used to be assembled with no slug and served
// from one network-root endpoint, so a peer's island drew Lima's ~130 features (RSEI, wellfield,
// JSMC) under a lead that counted the peer's own. Pin the committed `web/sites` bundles.
async function load(): Promise<typeof import("./geo")> {
  vi.resetModules();
  return import("./geo");
}

describe("mergedGeo — per-site scoping", () => {
  beforeAll(() => {
    process.env.WATERMARK_BUNDLE_DIR = join(process.cwd(), "sites");
  });
  afterAll(() => {
    delete process.env.WATERMARK_BUNDLE_DIR;
  });

  it("merges exactly the named site's geo feeds, minus imagery", async () => {
    const { geoFeedNames, loadGeo, mergedGeo } = await load();
    for (const slug of ["lima", "bowling-green", "fort-wayne", "wpafb"]) {
      const expected = geoFeedNames(slug)
        .filter((n) => n !== "geo/imagery")
        .flatMap((n) => loadGeo(n, slug).features);
      expect(mergedGeo(slug).features).toEqual(expected);
    }
  });

  it("never carries Lima's layers onto a peer's map", async () => {
    const { mergedGeo } = await load();
    const layers = (slug: string): Set<string> =>
      new Set((mergedGeo(slug).features as GeoFeature[]).map((f) => f.properties.layer));
    const lima = layers("lima");
    expect(lima.has("rsei")).toBe(true);
    expect(lima.has("jsmc")).toBe(true);
    for (const peer of ["bowling-green", "fort-wayne", "sidney"]) {
      const own = layers(peer);
      expect(own.has("rsei")).toBe(false);
      expect(own.has("jsmc")).toBe(false);
      expect(mergedGeo(peer).features.length).toBeLessThan(mergedGeo("lima").features.length);
    }
  });

  it("keeps the imagery feed out of the merge", async () => {
    const { mergedGeo } = await load();
    const fw = mergedGeo("fort-wayne").features as GeoFeature[];
    expect(fw.length).toBeGreaterThan(0);
    expect(fw.every((f) => f.properties.layer !== "imagery")).toBe(true);
  });
});
