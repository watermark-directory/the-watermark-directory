import { describe, expect, it } from "vitest";
import {
  CORRIDOR_MAX_ZOOM,
  DEFAULT_OFF,
  corridorViewState,
  IMAGERY_ZOOM,
  imageryCenter,
  imageryViewState,
  featureBounds,
  hexToRgb,
  layerLabel,
  layersPresent,
  rgba,
  type GeoFeature,
} from "./geoStyle";

const FALLBACK: [number, number, number] = [120, 120, 130];

const feat = (layer: string): GeoFeature => ({
  type: "Feature",
  geometry: { type: "Point", coordinates: [0, 0] },
  properties: { layer },
});

describe("hexToRgb", () => {
  it("parses a 6-char hex", () => {
    expect(hexToRgb("#3f51b5")).toEqual([63, 81, 181]);
    expect(hexToRgb("ffffff")).toEqual([255, 255, 255]);
    expect(hexToRgb("#000000")).toEqual([0, 0, 0]);
  });

  it("expands a 3-char shorthand", () => {
    expect(hexToRgb("#fff")).toEqual([255, 255, 255]);
    expect(hexToRgb("#abc")).toEqual([0xaa, 0xbb, 0xcc]);
  });

  it("falls back to slate grey for undefined / empty / malformed input", () => {
    expect(hexToRgb(undefined)).toEqual(FALLBACK);
    expect(hexToRgb("")).toEqual(FALLBACK);
    expect(hexToRgb("#xyzxyz")).toEqual(FALLBACK); // NaN
    expect(hexToRgb("#12345")).toEqual(FALLBACK); // wrong length (not 3 or 6)
    expect(hexToRgb("#1234567")).toEqual(FALLBACK);
  });

  it("tolerates surrounding whitespace and a missing #", () => {
    expect(hexToRgb("  #3f51b5  ")).toEqual([63, 81, 181]);
  });
});

describe("rgba", () => {
  it("appends the alpha to the parsed colour", () => {
    expect(rgba("#3f51b5", 210)).toEqual([63, 81, 181, 210]);
  });
  it("uses the fallback colour but keeps the requested alpha", () => {
    expect(rgba(undefined, 22)).toEqual([120, 120, 130, 22]);
  });
});

describe("layerLabel", () => {
  it("maps known layers to friendly names", () => {
    expect(layerLabel("rsei")).toBe("RSEI facilities");
  });
  it("passes an unknown layer through unchanged", () => {
    expect(layerLabel("mystery")).toBe("mystery");
  });
});

describe("layersPresent", () => {
  it("returns distinct layers in canonical draw order regardless of input order", () => {
    const features = [feat("roadwork"), feat("watershed"), feat("campus"), feat("roadwork")];
    expect(layersPresent(features)).toEqual(["watershed", "campus", "roadwork"]);
  });

  it("appends unknown layers after the canonical ones, first-seen", () => {
    const features = [feat("zeta"), feat("campus"), feat("alpha")];
    expect(layersPresent(features)).toEqual(["campus", "zeta", "alpha"]);
  });

  it("is empty for no features", () => {
    expect(layersPresent([])).toEqual([]);
  });
});

describe("DEFAULT_OFF", () => {
  it("hides the heavy RSEI overlay by default, nothing else", () => {
    expect(DEFAULT_OFF.has("rsei")).toBe(true);
    expect(DEFAULT_OFF.has("corridor")).toBe(false);
  });
});

describe("corridorViewState — a site's map opens on that site", () => {
  const pt = (lon: number, lat: number): GeoFeature => ({
    type: "Feature",
    geometry: { type: "Point", coordinates: [lon, lat] },
    properties: { layer: "campus" },
  });

  it("centres on the registry viewport, never closer than the corridor zoom cap", () => {
    // Lima's registry viewport (zoom 14) → its historic corridor-map opening, unchanged.
    expect(corridorViewState({ lat: 40.792, lon: -84.122, zoom: 14 }, [])).toEqual({
      longitude: -84.122,
      latitude: 40.792,
      zoom: CORRIDOR_MAX_ZOOM,
      pitch: 0,
      bearing: 0,
    });
    // Bowling Green's wider registry zoom is kept.
    expect(corridorViewState({ lat: 41.402, lon: -83.64, zoom: 11 }, [])).toMatchObject({
      longitude: -83.64,
      latitude: 41.402,
      zoom: 11,
    });
  });

  it("falls back to the site's own feature bounds, then to null", () => {
    const v = corridorViewState(null, [pt(-83.7, 41.3), pt(-83.5, 41.5)]);
    expect(v?.longitude).toBeCloseTo(-83.6);
    expect(v?.latitude).toBeCloseTo(41.4);
    expect(v?.zoom).toBeLessThanOrEqual(CORRIDOR_MAX_ZOOM);
    expect(corridorViewState(null, [])).toBeNull();
  });

  it("bounds every coordinate of nested geometries", () => {
    const poly: GeoFeature = {
      type: "Feature",
      geometry: {
        type: "Polygon",
        coordinates: [
          [
            [0, 0],
            [2, 0],
            [2, 3],
            [0, 0],
          ],
        ],
      },
      properties: { layer: "campus" },
    };
    expect(featureBounds([poly, pt(-1, 5)])).toEqual([-1, 0, 2, 5]);
  });
});

describe("imageryViewState — a site's imagery opens on that site", () => {
  const bbox = [-83.66, 41.39, -83.62, 41.41];

  it("centres on the AOI's own bbox, at the imagery zoom", () => {
    expect(imageryViewState(bbox, { lat: 40, lon: -80, zoom: 9 })).toEqual({
      longitude: -83.64,
      latitude: 41.4,
      zoom: IMAGERY_ZOOM,
      pitch: 0,
      bearing: 0,
    });
  });

  // The fallback this replaces was Lima's coordinates, hard-coded, for every site without a bbox.
  it("falls back to the site's own registry point, never Lima's", () => {
    const v = imageryViewState(undefined, { lat: 41.0428, lon: -83.6422, zoom: 11 });
    expect(v).toMatchObject({ longitude: -83.6422, latitude: 41.0428, zoom: 11 });
    expect(imageryCenter([], { lat: 41.0428, lon: -83.6422 })).toEqual([-83.6422, 41.0428]);
  });

  it("caps a tighter registry zoom at the imagery zoom", () => {
    expect(imageryViewState(undefined, { lat: 40.792, lon: -84.122, zoom: 14 })?.zoom).toBe(IMAGERY_ZOOM);
  });

  it("answers null — not another site's ground — when the site has neither", () => {
    expect(imageryCenter(undefined, null)).toBeNull();
    expect(imageryViewState(undefined, null)).toBeNull();
  });
});
