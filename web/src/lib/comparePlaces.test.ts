import { describe, expect, it } from "vitest";
import { comparisonPair } from "./comparePlaces";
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
    const pair = (q: string) => comparisonPair(new URLSearchParams(q), new Set(["a", "b"]));
    expect(pair("left=a&right=b")).toEqual(["a", "b"]);
    expect(pair("left=a&right=a")).toEqual(["a", ""]);
    expect(pair("left=missing&right=b")).toEqual(["", "b"]);
  });
});
