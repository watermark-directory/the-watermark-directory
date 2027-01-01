import { describe, expect, it } from "vitest";
import { SITES, sitePoint } from "@watermark/core/sites";
import { facilityAnchor, facilityMapHref, localFacilities } from "./localFacilities";
import { facilityFindings } from "@watermark/core/homeFindings";
import { resolveStudyFacility, studySiblings } from "@watermark/core/study";

describe("local facility navigation", () => {
  it("keeps the place, project and map identity in sync across every exported site", () => {
    for (const site of SITES.filter((s) => !s.locked)) {
      const rows = localFacilities(site.slug);
      if (site.selectable)
        expect(facilityFindings(site.slug).map((f) => f.key)).toEqual(rows.map((row) => row.key));
      const ids = rows.map((row) => facilityAnchor(row.key));
      expect(new Set(ids).size).toBe(rows.length);
      for (const row of rows) {
        const link = facilityMapHref(site.slug, row.key);
        if (!sitePoint(site.slug)) expect(link).toBeNull();
        else {
          const url = new URL(link!, "https://example.org");
          expect(url.searchParams.get("location")).toBe(`${site.slug}:${row.key}`);
          expect(url.searchParams.get("view")).toBe("facilities");
          expect(url.hash).toBe("#nxmap-location");
        }
      }
    }
  });
  it("keeps decommissioned stations separate from the active West Union study", () => {
    const rows = localFacilities("west-union");
    expect(rows.find((f) => f.key === "buck-canyon")?.status).toBe("construction");
    for (const key of ["killen-station", "stuart-station"]) {
      expect(rows.find((f) => f.key === key)).toMatchObject({
        status: "decommissioned",
        status_reached: "operating",
      });
      expect(studySiblings("west-union").some((s) => s.key === key)).toBe(false);
    }
    expect(resolveStudyFacility("west-union")?.key).toBe("buck-canyon");
  });
});
