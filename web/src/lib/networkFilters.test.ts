import { describe, it, expect } from "vitest";
import { filterUrl, readFilters, matchesFacility, matchesSite, type FilterAxis } from "./networkFilters";

const axes = new Map<string, FilterAxis>([
  ["view", { values: ["sites", "facilities"], initial: "sites", multiple: false }],
  ["kind", { values: ["paper_mill", "data_center", "battery_manufacturer"], initial: "", multiple: true }],
  ["sort", { values: ["registry", "records"], initial: "registry", multiple: false }],
]);
const read = (query: string) => readFilters(new URLSearchParams(query), axes);

describe("network filter links", () => {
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
