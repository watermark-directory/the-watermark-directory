/**
 * Geometry tests for the network locator map (#2034).
 *
 * Fixtures, not the live registry — deliberately. This package is DOM-free and node-free (its
 * tsconfig sets `"types": []`), and `@watermark/core/sites` reaches `./bundle`, which reads
 * `node:fs`. The tests that must run against the *real* 38 sites — nothing dropped, no site on
 * the wrong side of its own drainage, the phase vocabulary still in sync — live in
 * `src/lib/networkMap.test.ts`, where the registry is in scope.
 */
import { describe, expect, it } from "vitest";
import {
  basinView,
  buildMaumeeMap,
  buildNetworkMap,
  divideLatAt,
  HIT_HALF_MAX,
  MAP_BOUNDS,
  type MappableSite,
  projector,
  riverGuide,
  RIVERS,
  STANDARD_PARALLEL,
} from "./networkMap";

const site = (slug: string, point: { lat: number; lon: number } | null): MappableSite => ({
  slug,
  place: slug,
  badge: slug.slice(0, 3).toUpperCase(),
  basin: `${slug} river`,
  basinMajor: "maumee",
  divide: "erie",
  status: "queued",
  href: `/network/${slug}`,
  open: false,
  point,
});

// Two real coordinates from the registry, and two rows with none.
const LIMA = { lat: 40.792, lon: -84.122 };
const TOLEDO = { lat: 41.6529, lon: -83.5378 };
const WEST_UNION = { lat: 38.6067, lon: -83.4 };

const rows = [
  site("lima", LIMA),
  site("toledo", TOLEDO),
  { ...site("west-union", WEST_UNION), basinMajor: "ohio-brush-creek" },
  site("akron", null),
  site("athens", null),
];
const model = buildNetworkMap(rows);
const at = (slug: string) => model.markers.find((m) => m.slug === slug);

describe("network locator map geometry (#2034)", () => {
  it("projects a coordinate inside the frame", () => {
    const lima = at("lima");
    expect(lima).toBeDefined();
    expect(lima?.x).toBeGreaterThan(0);
    expect(lima?.x).toBeLessThan(model.width);
    expect(lima?.y).toBeGreaterThan(0);
    expect(lima?.y).toBeLessThan(model.height);
  });

  // Latitude climbs north, SVG y climbs south. The easiest thing in the module to get backwards.
  it("inverts y: the northern point sits above the southern one", () => {
    expect(at("toledo")!.y).toBeLessThan(at("west-union")!.y);
  });

  it("puts a western point left of an eastern one", () => {
    // Lima (−84.12) is west of Toledo (−83.54).
    expect(at("lima")!.x).toBeLessThan(at("toledo")!.x);
  });

  it("scales x and y uniformly, so the frame is not stretched to fit a layout", () => {
    const { project } = projector(MAP_BOUNDS, 640);
    const perDegreeLat = project(40, -83).y - project(41, -83).y;
    // A degree of longitude covers cos(φ) of a degree of latitude on the ground; the projection
    // must reproduce that ratio rather than filling whatever box the layout offered.
    const perDegreeLon = project(40, -82).x - project(40, -83).x;
    expect(perDegreeLon / perDegreeLat).toBeCloseTo(Math.cos((STANDARD_PARALLEL * Math.PI) / 180), 6);
  });

  it("derives height from the frame's aspect, not from the caller", () => {
    const narrow = buildNetworkMap(rows, { width: 320 });
    expect(narrow.width).toBe(320);
    // Halving the width halves the drawn extent; only the fixed padding keeps it off exactly 2:1.
    expect(narrow.height).toBeLessThan(model.height);
    expect(narrow.viewBox).toBe(`0 0 320 ${narrow.height}`);
  });

  // The completeness guarantee: `unplaced` is a return value, not a filter.
  it("places or names every site — nothing is dropped", () => {
    expect(model.markers.length + model.unplaced.length).toBe(rows.length);
  });

  it("never guesses a coordinate: a row with none lands in unplaced", () => {
    expect(model.unplaced.map((u) => u.slug)).toEqual(["akron", "athens"]);
    expect(at("akron")).toBeUndefined();
    expect(at("athens")).toBeUndefined();
  });

  it("carries the row through to the marker, so the caller keeps its destination", () => {
    for (const m of model.markers) {
      expect(m.href).toBeTruthy();
      expect(m.badge).toBeTruthy();
      expect(m.point).not.toBeNull();
    }
  });

  it("keeps the projected outline, frame, and divide inside the viewBox", () => {
    for (const path of [model.outline, model.frame, model.divide]) {
      expect(path.points.length).toBeGreaterThan(1);
      for (const p of path.points) {
        expect(p.x).toBeGreaterThanOrEqual(0);
        expect(p.x).toBeLessThanOrEqual(model.width);
        expect(p.y).toBeGreaterThanOrEqual(0);
        expect(p.y).toBeLessThanOrEqual(model.height);
      }
    }
    expect(model.outline.d.endsWith(" Z")).toBe(true); // the border closes
    expect(model.divide.d.endsWith(" Z")).toBe(false); // the divide runs off both ends
  });

  it("labels Indiana and nothing else", () => {
    // The drainage is explained in the component's key, not on the map: an on-map label has to be
    // re-tuned every time a site is registered, on a component whose point is that it never is.
    expect(model.stateLabels.map((s) => s.code)).toEqual(["IN"]);
    const [ind] = model.stateLabels;
    expect(ind.x).toBeGreaterThanOrEqual(0);
    expect(ind.x).toBeLessThanOrEqual(model.width);
    expect(ind.y).toBeGreaterThanOrEqual(0);
    expect(ind.y).toBeLessThanOrEqual(model.height);
  });

  describe("divideLatAt", () => {
    it("interpolates between vertices", () => {
      const lat = divideLatAt(-83.0);
      expect(lat).not.toBeNull();
      expect(lat!).toBeGreaterThan(40.3);
      expect(lat!).toBeLessThan(41.4);
    });

    it("rises west-to-east across the state", () => {
      expect(divideLatAt(-80.6)!).toBeGreaterThan(divideLatAt(-83.0)!);
    });

    // The divide is drawn across Ohio and stops at the state line. Outside that span it returns
    // null rather than extrapolating a drainage claim into geography it does not cover.
    it("declines to answer outside its span", () => {
      expect(divideLatAt(-85.14)).toBeNull(); // Fort Wayne, in Indiana
      expect(divideLatAt(-79.0)).toBeNull(); // east of Pennsylvania
    });
  });
});

describe("badge placement (#2044)", () => {
  const open = (slug: string, lat: number, lon: number): MappableSite => ({
    ...site(slug, { lat, lon }),
    open: true,
  });

  // Real coordinates from the registry, at the width the collisions actually appeared: the
  // homepage's 420-unit compact instance.
  const SIDNEY = open("sidney", 40.284, -84.156);
  const TROY = open("troy", 40.0921, -84.2024);
  const BOWLING_GREEN = open("bgn", 41.402, -83.64);
  const FINDLAY = open("fin", 41.0428, -83.6422);
  const TOLEDO = { ...site("tol", { lat: 41.6529, lon: -83.5378 }), open: false };
  const at = (m: ReturnType<typeof buildNetworkMap>, slug: string) => m.markers.find((k) => k.slug === slug);

  it("moves a long name to the side to keep it inside the frame", () => {
    const m = buildNetworkMap([{ ...open("west", 40, -85.42), badge: "Western town" }], { width: 420 });
    expect(m.markers[0].badgePlacement).toBe("right");
    expect(m.markers[0].badgeBox!.x0).toBeGreaterThan(0);
  });

  it("keeps a lone badge above its marker", () => {
    const m = buildNetworkMap([open("alone", 40.0, -83.0)], { width: 420 });
    expect(m.markers[0].badgePlacement).toBe("above");
  });

  it("moves the shadowed label below — the Sidney / Troy-Piqua case", () => {
    const m = buildNetworkMap([SIDNEY, TROY], { width: 420 });
    expect(at(m, "sidney")!.y).toBeLessThan(at(m, "troy")!.y);
    expect(at(m, "sidney")!.badgePlacement).toBe("above");
    expect(at(m, "troy")!.badgePlacement).toBe("below");
  });

  /**
   * The regression that killed the one-pass version. Toledo's square shadows Bowling Green, so
   * Bowling Green flips down — straight onto Findlay's label, which a single flip pass never
   * reconsiders. Greedy placement sees the placed label as an obstacle and resolves it.
   */
  it("never drops a flipped label onto another label", () => {
    const m = buildNetworkMap([TOLEDO, BOWLING_GREEN, FINDLAY, SIDNEY, TROY], { width: 420 });
    const placed = m.markers.filter((k) => k.open && k.badgePlacement !== "none");
    const boxes = placed.map((k) => ({ slug: k.slug, ...k.badgeBox! }));
    const overlaps: string[] = [];
    for (let i = 0; i < boxes.length; i++) {
      for (let j = i + 1; j < boxes.length; j++) {
        const a = boxes[i];
        const b = boxes[j];
        if (a.x0 < b.x1 && a.x1 > b.x0 && a.y0 < b.y1 && a.y1 > b.y0) {
          overlaps.push(`${a.slug}×${b.slug}`);
        }
      }
    }
    expect(overlaps).toEqual([]);
  });

  it("clears every marker square, not just the labelled ones", () => {
    const m = buildNetworkMap([TOLEDO, BOWLING_GREEN, FINDLAY, SIDNEY, TROY], { width: 420 });
    for (const k of m.markers.filter((x) => x.open && x.badgePlacement !== "none")) {
      const { x0, x1, y0, y1 } = k.badgeBox!;
      for (const o of m.markers) {
        if (o === k) continue;
        const clear = x0 >= o.x + 5 || x1 <= o.x - 5 || y0 >= o.y + 5 || y1 <= o.y - 5;
        expect(clear, `${k.slug}'s label runs through ${o.slug}'s marker`).toBe(true);
      }
    }
  });

  it("reserves compact labels for open sites and names other towns on the full map", () => {
    const m = buildNetworkMap([TOLEDO, BOWLING_GREEN], { width: 420 });
    expect(at(m, "tol")!.badgeBox).toBeUndefined();
    const full = buildNetworkMap([TOLEDO, BOWLING_GREEN], { width: 680 });
    expect(at(full, "tol")!.badgeBox).toBeDefined();
  });

  it("withholds a label rather than drawing it through a neighbour", () => {
    // Five open sites stacked on one meridian, closer together than a label is tall: some of them
    // cannot be labelled at all, and `none` is the honest answer.
    const stack = [40.5, 40.44, 40.38, 40.32, 40.26].map((lat, i) => open(`s${i}`, lat, -83.0));
    const m = buildNetworkMap(stack, { width: 420 });
    expect(m.markers.some((k) => k.badgePlacement === "none")).toBe(true);
    // And every site is still on the map with its link intact.
    expect(m.markers).toHaveLength(5);
    expect(m.markers.every((k) => k.href)).toBe(true);
  });
});

describe("water (lake + rivers)", () => {
  const m = buildNetworkMap([], { width: 420 });

  it("projects every lake and river vertex inside the viewBox", () => {
    for (const path of [m.lake, ...m.rivers]) {
      expect(path.points.length).toBeGreaterThan(2);
      for (const p of path.points) {
        expect(p.x).toBeGreaterThanOrEqual(0);
        expect(p.x).toBeLessThanOrEqual(m.width);
        expect(p.y).toBeGreaterThanOrEqual(0);
        expect(p.y).toBeLessThanOrEqual(m.height);
      }
    }
    expect(m.lake.d.endsWith(" Z")).toBe(true);
    expect(m.rivers.map((r) => r.name)).toEqual(RIVERS.map((r) => r.name));
  });

  // The same accountability as the divide's: a river drawn across the line as drawn would show
  // water flowing over a ridge. Vertices outside the divide's span (Fort Wayne) have no answer.
  it("keeps every river on its own side of the divide", () => {
    const wrong: string[] = [];
    for (const r of RIVERS) {
      for (const [lat, lon] of r.vertices) {
        const d = divideLatAt(lon);
        if (d === null) continue;
        if ((r.drains === "erie") !== lat > d)
          wrong.push(`${r.name} at ${lat},${lon} (divide ${d.toFixed(3)})`);
      }
    }
    expect(wrong).toEqual([]);
  });
});

describe("density: clusters and hit targets", () => {
  // A Miami-valley-shaped knot of real coordinates, plus one open site in the middle of it.
  const knot: MappableSite[] = [
    { ...site("urbana", { lat: 40.108, lon: -83.752 }), status: "tracking" },
    { ...site("springfield", { lat: 39.924, lon: -83.808 }), status: "queued" },
    { ...site("xenia", { lat: 39.685, lon: -83.93 }), status: "tracking" },
    { ...site("wpafb", { lat: 39.826, lon: -84.048 }), status: "building" },
    { ...site("troy", { lat: 40.039, lon: -84.203 }), open: true, status: "live" },
    { ...site("sidney", { lat: 40.284, lon: -84.156 }), status: "tracking" },
    { ...site("athens", { lat: 39.329, lon: -82.101 }), status: "tracking" },
  ];
  const R = 26;
  const m = buildNetworkMap(knot, { width: 420, clusterRadius: R });
  const bySlug = new Map(m.markers.map((k) => [k.slug, k]));

  it("clusters something in a real knot", () => {
    expect(m.clusters.length).toBeGreaterThan(0);
  });

  it("never folds an open site into a cluster", () => {
    for (const k of m.markers.filter((x) => x.open)) expect(k.clusterId).toBeUndefined();
    for (const c of m.clusters) for (const slug of c.members) expect(bySlug.get(slug)!.open).toBe(false);
  });

  it("accounts for every marker exactly once: clustered or drawn on its own", () => {
    const clustered = m.clusters.reduce((n, c) => n + c.count, 0);
    const alone = m.markers.filter((k) => !k.clusterId).length;
    expect(clustered + alone).toBe(m.markers.length);
    for (const c of m.clusters) {
      expect(c.count).toBe(c.members.length);
      expect(c.count).toBeGreaterThanOrEqual(2);
      for (const slug of c.members) expect(bySlug.get(slug)!.clusterId).toBe(c.id);
    }
  });

  it("keeps every member within the radius of its cluster's seed", () => {
    for (const c of m.clusters) {
      const [seed, ...rest] = c.members.map((s) => bySlug.get(s)!);
      for (const k of rest) expect(Math.hypot(k.x - seed.x, k.y - seed.y)).toBeLessThanOrEqual(R);
    }
  });

  it("gives a cluster its most advanced member's phase", () => {
    const rank = { live: 0, building: 1, queued: 2, tracking: 3 } as const;
    for (const c of m.clusters) {
      const best = Math.min(...c.members.map((s) => rank[bySlug.get(s)!.status]));
      expect(rank[c.phase]).toBe(best);
    }
  });

  const overlaps = (boxes: { id: string; x: number; y: number; h: number }[]): string[] => {
    const out: string[] = [];
    for (let i = 0; i < boxes.length; i++)
      for (let j = i + 1; j < boxes.length; j++) {
        const a = boxes[i];
        const b = boxes[j];
        if (Math.abs(a.x - b.x) < a.h + b.h - 1e-6 && Math.abs(a.y - b.y) < a.h + b.h - 1e-6)
          out.push(`${a.id}×${b.id}`);
      }
    return out;
  };

  it("never overlaps two click targets — every marker, as the zoomed view draws them", () => {
    expect(overlaps(m.markers.map((k) => ({ id: k.slug, x: k.x, y: k.y, h: k.hitHalf })))).toEqual([]);
  });

  it("never overlaps two click targets at rest — loose markers and cluster squares", () => {
    const rest = [
      ...m.markers.filter((k) => !k.clusterId).map((k) => ({ id: k.slug, x: k.x, y: k.y, h: k.hitHalf })),
      ...m.clusters.map((c) => ({ id: c.id, x: c.x, y: c.y, h: c.hitHalf })),
    ];
    expect(overlaps(rest)).toEqual([]);
  });

  it("leaves a lone marker its full target, and clusters nothing unless asked", () => {
    const plain = buildNetworkMap(knot, { width: 420 });
    expect(plain.clusters).toEqual([]);
    expect(plain.markers.every((k) => k.clusterId === undefined)).toBe(true);
    const alone = buildNetworkMap([site("alone", { lat: 40, lon: -83 })], { width: 420 });
    expect(alone.markers[0].hitHalf).toBe(HIT_HALF_MAX);
  });
});

describe("Maumee basin", () => {
  const map = buildMaumeeMap(rows);
  it("uses the registry and accounts for towns without coordinates", () => {
    expect(map.markers.map((m) => m.slug)).toEqual(["lima", "toledo"]);
    expect(map.unplaced.map((m) => m.slug)).toEqual(["akron", "athens"]);
    expect(map.subbasins).toHaveLength(7);
  });
  it("shares connected tributaries with the locator and traces each downstream", () => {
    const main = map.rivers.find((r) => r.name === "Maumee")!;
    for (const river of map.rivers) {
      expect(RIVERS.some((r) => r.name === river.name)).toBe(true);
      expect(river.course.startsWith(river.d)).toBe(true);
      expect(river.course.split(" ").at(-1)).toBe(main.d.split(" ").at(-1));
    }
    for (const tributary of ["Ottawa", "Blanchard"]) {
      expect(map.rivers.find((r) => r.name === tributary)?.names).toEqual([
        tributary,
        "Auglaize",
        "Maumee",
        "Lake Erie",
      ]);
    }
  });
});

describe("basin framing", () => {
  it("includes all mapped tributaries and the registered towns", () => {
    const view = basinView(model, "maumee")!;
    expect(view.zoom).toBeGreaterThan(1);
    for (const { x, y } of [
      ...model.markers.filter((m) => m.basinMajor === "maumee"),
      ...model.rivers.filter((r) => r.basin === "maumee").flatMap((r) => r.points),
    ]) {
      expect(Math.abs(x / model.width - view.x) * view.zoom).toBeLessThanOrEqual(0.37);
      expect(Math.abs(y / model.height - view.y) * view.zoom).toBeLessThanOrEqual(0.37);
    }
  });

  it("bounds zoom around a lone site and skips empty basins", () => {
    const single = buildNetworkMap([{ ...site("one", TOLEDO), basinMajor: "test" }]);
    expect(basinView(single, "test")).toEqual({
      x: single.markers[0].x / single.width,
      y: single.markers[0].y / single.height,
      zoom: 4,
    });
    expect(basinView(single, "empty")).toBeUndefined();
  });
});

describe("river lettering", () => {
  it("measures by channel length, allowing an upright label on a reversed reach", () => {
    const line = [0, 1, 1, 10].map((x) => ({ x, y: 4 }));
    expect(riverGuide(line, 0.9, 0.3)).toBe("M9,4 Q6,4 3,4");
    expect(riverGuide([], 0, 1)).toBe("");
    expect(riverGuide(line, 0.3, 0.3)).toBe("");
  });

  it("follows bends and clears a sharp meander on the selected bank", () => {
    const line = [
      { x: 0, y: 0 },
      { x: 4, y: -3 },
      { x: 8, y: 0 },
    ];
    expect(riverGuide(line, 0, 1)).toBe("M0,-2 Q4,-4 8,-2");
    expect(riverGuide(line, 0, 1, true)).toBe("M0,0 Q4,-2 8,0");
  });
});
