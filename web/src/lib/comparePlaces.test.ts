import { describe, expect, it } from "vitest";
import { comparisonSlots, setPlaces } from "./comparePlaces";
import { topicReadings, type LensResolvers } from "@watermark/core/lensView";

const open: LensResolvers = {
  tierOf: () => "reference",
  statusOf: () => "available",
  countOf: (_, feed) => (feed === "meetings" ? null : feed === "records" ? 8 : 0),
};

describe("place comparisons", () => {
  it("keeps a measured zero distinct from a missing reading", () => {
    expect(topicReadings("disclosure", "town", open).values).toEqual(["0", "8", "—"]);
  });
  it("withholds metric values for locked and unmeasured topics", () => {
    const countOf = () => {
      throw new Error("unavailable feed read");
    };
    expect(topicReadings("land", "town", { ...open, countOf, statusOf: () => "locked" })).toEqual({
      state: "unrecorded",
      values: [],
    });
    expect(topicReadings("land", "town", { ...open, countOf, tierOf: () => null })).toEqual({
      state: "unmeasured",
      values: [],
    });
  });
  it("accepts only distinct registered places in shared URLs", () => {
    const pair = (q: string) => comparisonSlots(new URLSearchParams(q), new Set(["a", "b"])).slice(0, 2);
    expect(pair("left=a&right=b")).toEqual(["a", "b"]);
    expect(pair("left=a&right=a")).toEqual(["a", ""]);
    expect(pair("left=missing&right=b")).toEqual(["", "b"]);
  });
});

it("round trips four places and removes stale slots without clearing filters", () => {
  const params = new URLSearchParams("kind=paper_mill");
  const places = ["a", "b", "c", "d"];
  setPlaces(params, places);
  expect(comparisonSlots(params, new Set(places))).toEqual(places);
  params.set("third", "a");
  expect(comparisonSlots(params, new Set(places))).toEqual(["a", "b", "", "d"]);
  setPlaces(params, ["b"]);
  expect(params.toString()).toBe("kind=paper_mill&left=b");
});
