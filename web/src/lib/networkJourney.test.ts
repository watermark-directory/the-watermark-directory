import { describe, expect, it } from "vitest";
import { SITES, siteFeedCount } from "@watermark/core/sites";
import { BASINS } from "@watermark/core/placement";
import { mapFacilities } from "./networkMap";
import { regionalCoverage } from "./regionCoverage";
import { STAGES, SYMBOLS } from "./mapFacilities";

// Cross-check the same exported network the homepage, explorer and investigations read.
// Counts must continue to agree as sites are added and projects change stage.
const places = SITES.map((site) => ({
  name: site.place,
  slug: site.slug,
  href: site.href,
  basin: site.basinMajor,
  topics: [],
  facilities:
    mapFacilities(site.slug)?.map((group) => ({
      kind: group.kind,
      stage: group.stage,
      count: group.rows.length,
      keys: group.rows.map((row) => row.key),
    })) ?? null,
}));

describe("Watershed Atlas across the exported network", () => {
  it("can address every facility individually and accounts for every manifest row", () => {
    for (const place of places) {
      const keys = place.facilities?.flatMap((group) => group.keys) ?? [];
      expect(keys.every(Boolean), place.slug).toBe(true);
      expect(new Set(keys).size, place.slug).toBe(keys.length);
      expect(keys.length, place.slug).toBe(siteFeedCount(place.slug, "facility") ?? 0);
    }
  });

  it("partitions the network by watershed without dropping places or double counting facilities", () => {
    const baseline = regionalCoverage(places, 0);
    const basins = BASINS.map((basin) => places.filter((place) => place.basin === basin.slug));
    expect(basins.flat()).toHaveLength(SITES.length);
    for (const group of basins) {
      const total = regionalCoverage(group, 0);
      const byKind = Object.keys(SYMBOLS).map((kind) => regionalCoverage(group, 0, kind));
      const byStage = Object.keys(STAGES).map((stage) => regionalCoverage(group, 0, "", stage));
      for (const breakdown of [byKind, byStage]) {
        expect(breakdown.reduce((n, item) => n + item.facilities, 0)).toBe(total.facilities);
      }
    }
    expect(basins.reduce((n, group) => n + regionalCoverage(group, 0).facilities, 0)).toBe(
      baseline.facilities,
    );
  });
});
