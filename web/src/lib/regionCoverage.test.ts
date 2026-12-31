import { describe, it, expect } from "vitest";
import { evidenceState, regionalCoverage, type RegionPlace } from "./regionCoverage";

const places: RegionPlace[] = [
  {
    href: "/",
    slug: "a",
    name: "A",
    basin: "one",
    topics: ["on-record", "unrecorded"],
    facilities: [
      { kind: "mill", stage: "operating", count: 2 },
      { kind: "station", stage: "ended", count: 1 },
    ],
  },
  { href: "/", slug: "b", name: "B", basin: "one", topics: ["unmeasured", "unmeasured"], facilities: null },
  { href: "/", slug: "c", name: "C", basin: "one", topics: ["unrecorded", "on-record"], facilities: [] },
];

describe("watershed coverage", () => {
  it("includes places without facility records in the baseline and counts each topic independently", () => {
    expect(regionalCoverage(places, 2)).toEqual({ matches: places, facilities: 3, counts: [1, 1] });
  });
  it("counts each matching place once even with multiple facilities", () => {
    expect(regionalCoverage(places, 2, "mill")).toEqual({
      matches: [places[0]],
      facilities: 2,
      counts: [1, 0],
    });
    expect(regionalCoverage(places, 2, "", "ended").facilities).toBe(1);
  });
  it("requires both filters to match the same facility group", () => {
    expect(regionalCoverage(places, 2, "mill", "ended")).toEqual({
      matches: [],
      facilities: 0,
      counts: [0, 0],
    });
  });
});

it("distinguishes empty records from unavailable evidence and respects locked topics", () => {
  const metric = { feeds: ["one", "two"], label: "example", gloss: "", kind: "presence" as const };
  expect(evidenceState("on-record", metric, () => 0)).toBe("empty");
  expect(evidenceState("on-record", metric, () => null)).toBe("unmeasured");
  expect(evidenceState("on-record", metric, (feed) => (feed === "one" ? 1 : 0))).toBe("on-record");
  expect(
    evidenceState("unrecorded", metric, () => {
      throw new Error("locked");
    }),
  ).toBe("unrecorded");
});

it("honors advanced explorer selections without mixing stages across projects", () => {
  expect(regionalCoverage(places, 2, "mill,station", "ended").facilities).toBe(1);
  expect(regionalCoverage(places, 2, "mill", "operating,ended").facilities).toBe(2);
  expect(regionalCoverage(places, 2, "none").matches).toEqual([]);
});
