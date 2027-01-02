import { describe, expect, it } from "vitest";
import { fundingScenario } from "@watermark/core/hb176";
import { SITES } from "@watermark/core/sites";
import { hb176Href, hb176Pages } from "./hb176";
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
    expect(pages.find((p) => p.facility.key === "buck-canyon")?.facility.hb176).toBeFalsy();
  });

  it("computes a conditional floor and rejects invalid or out-of-scope inputs", () => {
    expect(fundingScenario(348, 15)).toEqual({ annual: 8700000, total: 130500000 });
    expect(fundingScenario(25.5, 1)?.annual).toBe(637500);
    for (const mw of [0, 25, NaN, Infinity]) expect(fundingScenario(mw, 1)).toBeNull();
    for (const years of [0, -1, 1.5]) expect(fundingScenario(100, years)).toBeNull();
  });
});
