import type { FeatureCollection } from "geojson";
import { describe, expect, it } from "vitest";
import { SITES } from "@watermark/core/sites";
import { boundaryPolygons, facilityGeography, fitLocation } from "./facilityGeography";
import { mapFacilities } from "./networkMap";

const ring = [
  [-83, 40],
  [-83, 41],
  [-82, 41],
  [-83, 40],
];
const geo: FeatureCollection = {
  type: "FeatureCollection",
  features: [
    {
      type: "Feature",
      properties: { parcel_id: "A" },
      geometry: { type: "MultiPolygon", coordinates: [[ring, ring], [ring]] },
    },
    { type: "Feature", properties: { parcel_id: "B" }, geometry: { type: "Polygon", coordinates: [ring] } },
  ],
};
const boundary = { basis: "holding" as const, identifiers: ["A"], citation: "Auditor" };
describe("facility geography", () => {
  it("retains multipart outlines and holes, never substitutes a neighbour or partial boundary", () => {
    expect(boundaryPolygons(boundary, geo)).toEqual([[ring, ring], [ring]]);
    expect(boundaryPolygons({ ...boundary, identifiers: ["A", "missing"] }, geo)).toEqual([]);
    expect(fitLocation({}, geo, 680)).toBeNull();
    expect(fitLocation({ map_boundary: boundary }, null, 680)).toBeNull();
  });
  it("keeps independently reported points separate, north up, without inventing land", () => {
    const point = { latitude: 40, longitude: -83, citation: "Filing" };
    const fit = fitLocation(
      {
        project_points: [
          point,
          { ...point, latitude: 40.01 },
          { ...point, citation: "" },
          { ...point, longitude: -200 },
        ],
      },
      null,
      680,
    );
    expect(fit?.points).toHaveLength(2);
    expect(fit!.points[0].y).toBeGreaterThan(fit!.points[1].y);
    expect(fit?.paths).toEqual([]);
    expect(fit?.bar).toBeGreaterThan(0);
  });
  it("resolves every reviewed feature against its site's offline feed", () => {
    const counts = new Map<string, number>();
    for (const { slug } of SITES) {
      for (const group of mapFacilities(slug) ?? []) {
        for (const row of group.rows) {
          const fit = facilityGeography(slug, row, 680);
          if (row.map_boundary) {
            expect(fit?.boundary, slug).toEqual(row.map_boundary);
            expect(fit?.paths.join("")).not.toMatch(/NaN|Infinity/);
            counts.set(row.key, fit!.paths.length);
          }
          if (!row.map_boundary && !row.project_points?.length) expect(fit).toBeNull();
        }
      }
    }
    expect(counts.get("npdes-oh0026921")).toBe(3);
    expect(counts.get("npdes-oh0021059")).toBe(2);
    expect(counts.get("npdes-oh0026328")).toBe(1);
    expect(counts.get("npdes-oh0052949")).toBeGreaterThanOrEqual(4);
    expect(counts.get("buck-canyon")).toBe(1);
    expect(counts.has("killen-station")).toBe(false);
    expect(counts.get("cosler-farm-campus")).toBe(1);
    expect(counts.get("ardent-tac-corridor")).toBe(4);
    expect(counts.get("bowling-green-data-center-project-accordion")).toBe(12);
    expect(counts.get("wright-patterson-afb")).toBeGreaterThan(0);
  });
});
