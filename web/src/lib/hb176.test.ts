import { describe, expect, it } from "vitest";
import { fundingScenario } from "@watermark/core/hb176";
import { SITES } from "@watermark/core/sites";
import { hb176Href, hb176Pages, reportContext } from "./hb176";
import { localFacilities } from "./localFacilities";

describe("HB 176 facility reports", () => {
  it("publishes the same facility links on full and tracking pages, independently of studies", () => {
    const pages = hb176Pages();
    const paths = pages.map(({ slug, facility }) => hb176Href(slug, facility.key));
    expect(new Set(paths).size).toBe(paths.length);
    expect(paths).toContain("/network/lima/hb176/project-bosc/");
    expect(paths).toContain("/network/wilmington/hb176/ardent-tac-corridor/");
    for (const site of SITES) {
      for (const row of localFacilities(site.slug)) {
        const eligible = !site.locked && site.state === "OH" && (row.kind ?? "data_center") === "data_center";
        const href = hb176Href(site.slug, row.key);
        expect(Boolean(href)).toBe(eligible);
        if (href) expect(paths).toContain(href);
      }
    }
    expect(hb176Href("lima", "unknown")).toBeNull();
  });

  it("keeps the reviewed scenario on its own facility", () => {
    const pages = hb176Pages();
    const pilot = pages.find((p) => p.facility.key === "project-bosc")?.facility.hb176;
    expect(pilot?.scenario_mw).toBe(348);
    const scenario = (key: string) => pages.find((p) => p.facility.key === key)?.facility.hb176;
    expect(scenario("buck-canyon")).toMatchObject({ scenario_mw: 1300, scenario_years: 1 });
    expect(scenario("findlay-megawatt-hub-mwhub-01")).toMatchObject({ scenario_mw: 150, scenario_years: 1 });
    expect(scenario("ardent-tac-corridor")).toBeFalsy();
    for (const { facility } of pages) {
      expect([facility.hb176, facility.hb176_assessment].filter(Boolean)).toHaveLength(1);
      if (facility.hb176_assessment) {
        expect(facility.hb176_assessment.analysis_url).toContain("#" + facility.key);
        expect(facility.hb176_assessment).not.toHaveProperty("scenario_mw");
      }
    }
  });

  it("separates water reservations from permits and holds scenarios for federal lease review", () => {
    const pages = hb176Pages();
    const context = (slug: string) => reportContext(pages.find((page) => page.slug === slug)!.facility);
    for (const slug of ["bowling-green", "van-wert", "urbana"]) {
      expect(context(slug).water).toBeNull();
      expect(context(slug).permit).toBeTruthy();
    }
    expect(context("troy-piqua").water?.metric).toBe("Reserved water capacity");
    expect(context("troy-piqua").permit).toBeNull();
    expect(context("piketon").showCalculator).toBe(false);
    const piketon = pages.find((p) => p.slug === "piketon")?.facility;
    expect(piketon?.hb176_assessment?.incentive).toContain("federal-land exclusion");
    expect(piketon?.hb176).toBeFalsy();
    expect(context("lima").showCalculator).toBe(true);
    expect(pages.find((p) => p.slug === "lima")?.facility.hb176?.incentive).toContain("our reading");
    expect(pages.find((p) => p.slug === "piketon")?.facility.hb176_federal_lease).toContain(
      "February 26, 2026",
    );
  });

  it("computes a conditional floor and rejects invalid or out-of-scope inputs", () => {
    expect(fundingScenario(348, 15)).toEqual({ annual: 8700000, total: 130500000 });
    expect(fundingScenario(25.5, 1)?.annual).toBe(637500);
    for (const mw of [0, 25, NaN, Infinity]) expect(fundingScenario(mw, 1)).toBeNull();
    for (const years of [0, -1, 1.5]) expect(fundingScenario(100, years)).toBeNull();
  });
});
