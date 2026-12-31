import { describe, it, expect } from "vitest";
import {
  filterUrl,
  facilityLink,
  regionalSelection,
  setRegionContext,
  readFilters,
  matchesFacility,
  matchesSite,
  matchesQuery,
  requiresFacility,
  type FilterAxis,
} from "./networkFilters";

const axes = new Map<string, FilterAxis>([
  ["view", { values: ["sites", "facilities", "watersheds"], initial: "sites", multiple: false }],
  ["layout", { values: ["map", "table"], initial: "map", multiple: false }],
  ["q", { values: [], initial: "", multiple: false }],
  ["kind", { values: ["paper_mill", "data_center", "battery_manufacturer"], initial: "", multiple: true }],
  ["sort", { values: ["registry", "records"], initial: "registry", multiple: false }],
]);
const read = (query: string) => readFilters(new URLSearchParams(query), axes);

describe("network filter links", () => {
  it("keeps search and layout when sharing a watershed view", () => {
    const filters = read("view=watersheds&layout=table&q=+Mill+%26+River+");
    expect(filters).toEqual({ view: "watersheds", layout: "table", q: "Mill & River" });
    const url = new URL("https://example.org/network/?q=previous");
    expect(readFilters(filterUrl(url, axes, filters).searchParams, axes)).toEqual(filters);
    expect(filterUrl(url, axes, {}).search).toBe("");
  });
  it("drops blank terms and bounds pasted query strings", () => {
    expect(read("q=+++&layout=map")).toEqual({});
    expect(read(`q=${"a".repeat(200)}`).q).toHaveLength(120);
  });
  it("round trips multi-select and sort without disturbing site anchors or other parameters", () => {
    const url = new URL("https://example.org/network/?ref=share&sort=registry#town");
    const filters = read("view=facilities&kind=data_center,paper_mill&sort=records");
    const shared = filterUrl(url, axes, filters);
    expect(readFilters(shared.searchParams, axes)).toEqual(filters);
    expect(filterUrl(shared, axes, {}).href).toBe("https://example.org/network/?ref=share#town");
  });
  it("ignores unknown options, normalizes defaults and preserves an empty selection", () => {
    expect(read("view=bad&kind=foreign&sort=registry")).toEqual({});
    expect(read("kind=paper_mill,data_center,battery_manufacturer")).toEqual({});
    expect(read("kind=data_center,data_center,unknown")).toEqual({ kind: "data_center" });
    expect(read("kind=none")).toEqual({ kind: "none" });
  });
});

describe("map and directory selection", () => {
  it.each(["sites", "facilities", "watersheds"])("keeps project filters in the %s view", (view) => {
    const filters = { view, kind: "steam_electric_station", stage: "ended" };
    expect(requiresFacility(filters)).toBe(true);
    expect(matchesFacility(filters, "steam_electric_station", "ended", "decommissioned")).toBe(true);
    expect(matchesFacility(filters, "steam_electric_station", "confirmed", "confirmed")).toBe(false);
    expect(matchesFacility(filters, "data_center", "ended", "withdrawn")).toBe(false);
  });
  it("includes places without a facility unless the view or filters require one", () => {
    expect(requiresFacility({})).toBe(false);
    expect(requiresFacility({ view: "watersheds" })).toBe(false);
    expect(requiresFacility({ view: "facilities" })).toBe(true);
    expect(requiresFacility({ stage: "construction" })).toBe(true);
    expect(requiresFacility({ kind: "none" })).toBe(true);
  });
  it("matches literal place and facility text without interpreting search punctuation", () => {
    expect(matchesQuery("adams county", "West Union · Adams County, OH")).toBe(true);
    expect(matchesQuery("killen", "Killen Station")).toBe(true);
    expect(matchesQuery(".*", "Killen Station")).toBe(false);
    expect(matchesQuery(undefined, "")).toBe(true);
  });
  it("combines site facets and matches secondary statuses", () => {
    const data = { state: "OH", divide: "ohio", access: "watch", facility: "confirmed decommissioned" };
    expect(matchesSite(data, { facility: "decommissioned", state: "OH", divide: "ohio" })).toBe(true);
    expect(matchesSite(data, { facility: "decommissioned", access: "open" })).toBe(false);
  });
  it("requires all facility filters to match the same row", () => {
    const filters = { view: "facilities", kind: "data_center", stage: "ended", facility: "decommissioned" };
    expect(matchesFacility(filters, "data_center", "confirmed", "confirmed")).toBe(false);
    expect(matchesFacility(filters, "steam_electric_station", "ended", "decommissioned")).toBe(false);
    expect(matchesFacility(filters, "data_center", "ended", "rejected")).toBe(false);
    expect(matchesFacility(filters, "data_center", "ended", "decommissioned")).toBe(true);
    expect(matchesFacility({ ...filters, kind: "none" }, "data_center", "ended", "decommissioned")).toBe(
      false,
    );
  });
});

describe("cross-page network journeys", () => {
  it("keeps only the regional context and preserves the target topic and places", () => {
    const target = new URLSearchParams("topic=disclosure&left=a&right=b&stage=ended");
    setRegionContext(
      target,
      new URLSearchParams("kind=paper_mill,data_center&basin=maumee&q=mill&view=table&left=c"),
    );
    expect(Object.fromEntries(target)).toEqual({
      topic: "disclosure",
      left: "a",
      right: "b",
      kind: "paper_mill,data_center",
      basin: "maumee",
    });
    setRegionContext(target, new URLSearchParams());
    expect(target.toString()).toBe("topic=disclosure&left=a&right=b");
  });
  it("uses the rendered labels for advanced selections and discards unknown values", () => {
    const options = new Map([
      ["a", "A"],
      ["b", "B"],
      ["c", "C"],
    ]);
    expect(regionalSelection("b,other,a,a", options)).toEqual({ value: "a,b", label: "A + B" });
    expect(regionalSelection("a,b,c", options).value).toBe("");
    expect(regionalSelection("unknown", options).value).toBe("");
    expect(regionalSelection("none", options).value).toBe("none");
  });
  it("opens the same filtered geography in a new tab even before the current history entry updates", () => {
    const fullAxes = new Map(axes);
    fullAxes.set("location", { values: ["a:one", "a:two"], initial: "", multiple: false });
    const page = new URL(
      "https://example.org/base/network/?q=previous&layout=table&location=a:one#network-results",
    );
    const href = facilityLink(page, fullAxes, { q: "A & B", kind: "paper_mill" }, "a:two", "map-location");
    const link = new URL(href);
    expect(link.pathname).toBe("/base/network/");
    expect(link.hash).toBe("#map-location");
    expect(readFilters(link.searchParams, fullAxes)).toEqual({
      view: "facilities",
      kind: "paper_mill",
      q: "A & B",
      location: "a:two",
    });
  });
});
