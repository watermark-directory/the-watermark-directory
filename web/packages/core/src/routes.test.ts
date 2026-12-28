import { describe, expect, it } from "vitest";
import {
  DEFAULT_STORY_CODENAME,
  LEGACY_SITE_URL_IDS,
  LIMA_SLUG,
  SITE_BASE,
  siteBase,
  slugForSiteId,
  WALK_BASE,
  walkBase,
} from "./routes";
import { siteHref, walkUrl, withSite, withStory } from "./site";

describe("routes", () => {
  it("SITE_BASE is the network-rooted live site path (was /bosc)", () => {
    expect(SITE_BASE).toBe("/network/lima");
  });

  it("WALK_BASE nests the project-bosc story under the site", () => {
    expect(WALK_BASE).toBe(`${SITE_BASE}/walk/project-bosc`);
  });

  it("siteBase gives Lima its slug as URL id, like every other site", () => {
    expect(siteBase(LIMA_SLUG)).toBe(SITE_BASE);
    expect(siteBase("lima")).toBe("/network/lima");
  });

  it("a retired URL id still resolves to the site that owns it", () => {
    expect(slugForSiteId("american-sugar-creek-allen-co")).toBe(LIMA_SLUG);
    expect(slugForSiteId("lima")).toBe(LIMA_SLUG);
    expect(slugForSiteId("fort-wayne")).toBe("fort-wayne");
    // No live site may be addressed by a retired id.
    for (const id of Object.keys(LEGACY_SITE_URL_IDS))
      expect(siteBase(LEGACY_SITE_URL_IDS[id])).not.toContain(id);
  });

  it("siteBase maps every other slug to itself under /network", () => {
    expect(siteBase("fort-wayne")).toBe("/network/fort-wayne");
    expect(siteBase("defiance")).toBe("/network/defiance");
  });

  it("walkBase nests a codename under a site", () => {
    expect(walkBase(LIMA_SLUG, DEFAULT_STORY_CODENAME)).toBe(WALK_BASE);
    expect(walkBase("fort-wayne", "some-story")).toBe("/network/fort-wayne/walk/some-story");
  });

  it("withSite prefixes the site root (deploy base '/')", () => {
    expect(withSite()).toBe(SITE_BASE);
    expect(withSite("")).toBe(SITE_BASE);
    expect(withSite("/leads")).toBe(`${SITE_BASE}/leads`);
    expect(withSite("/record/")).toBe(`${SITE_BASE}/record/`);
  });

  it("withStory prefixes the story root", () => {
    expect(withStory()).toBe(WALK_BASE);
    expect(withStory("/water")).toBe(`${WALK_BASE}/water`);
  });

  it("siteHref is the slug-parameterized peer of withSite", () => {
    expect(siteHref(LIMA_SLUG, "/record/")).toBe(withSite("/record/"));
    expect(siteHref("fort-wayne")).toBe("/network/fort-wayne");
    expect(siteHref("fort-wayne", "/timeline")).toBe("/network/fort-wayne/timeline");
  });

  it("walkUrl is the slug-parameterized peer of withStory", () => {
    expect(walkUrl(LIMA_SLUG, DEFAULT_STORY_CODENAME, "/water")).toBe(withStory("/water"));
    expect(walkUrl("fort-wayne", "some-story")).toBe("/network/fort-wayne/walk/some-story");
  });
});
