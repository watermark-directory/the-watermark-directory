import { afterEach, expect, it, vi } from "vitest";

afterEach(() => {
  vi.unstubAllGlobals();
  vi.resetModules();
});

// A static /search page always starts with an empty input, even for a shared URL.
async function openSearch(search: string) {
  const shards = ["east", "west"].map((slug) => ({ slug, label: slug, url: `/${slug}` }));
  const input = { value: "", dataset: { shards: JSON.stringify(shards) }, addEventListener: vi.fn() };
  const results = { innerHTML: "", addEventListener: vi.fn() };
  const elements = new Map<string, unknown>([
    ["search-page-input", input],
    ["search-page-results", results],
  ]);
  const location = new URL(`https://example.org/search/${search}`);
  const replaceState = vi.fn();
  vi.stubGlobal("document", { getElementById: (id: string) => elements.get(id) });
  vi.stubGlobal("window", { location, history: { replaceState } });
  const fetch = vi.fn(async (url: string) => {
    const doc = { title: "Water & soil", text: "", section: "Records", kind: "Record", url };
    return Response.json(url === "/search-index.json" ? [{ ...doc, section: "Wiki", url: "/wiki/" }] : [doc]);
  });
  vi.stubGlobal("fetch", fetch);
  await import("./search-page");
  return { input, results, fetch, replaceState };
}

it.each([
  ["&site=east", "site"],
  ["&site=east&scope=site", "site"],
  ["&site=east&scope=network", "network"],
  ["", "network"],
])("loads a shared query without typing (%s)", async (suffix, scope) => {
  const { input, results, replaceState } = await openSearch(`?q=Water+%26+soil${suffix}`);
  expect(input.value).toBe("Water & soil");
  await vi.waitFor(() => expect(results.innerHTML).toContain('href="/east"'));
  expect(results.innerHTML.includes('href="/west"')).toBe(scope === "network");
  const params = replaceState.mock.lastCall?.[2].searchParams;
  expect(params.get("q")).toBe(input.value);
  expect(params.get("site")).toBe(suffix ? "east" : null);
  expect(params.get("scope")).toBe(suffix ? scope : null);
});

it.each(["", "?q=", "?q=x"])("does not fetch indexes for a missing or short query (%s)", async (search) => {
  const { fetch } = await openSearch(search);
  expect(fetch).not.toHaveBeenCalled();
});

it("restores a shared section filter and drops it for a new query", async () => {
  const { input, results, replaceState } = await openSearch("?q=Water&section=Wiki");
  await vi.waitFor(() => expect(results.innerHTML).toContain('href="/wiki/"'));
  expect(results.innerHTML).not.toContain('href="/east"');
  input.value = "soil";
  input.addEventListener.mock.calls[0][1]();
  await vi.waitFor(() => expect(results.innerHTML).toContain('href="/east"'));
  expect(replaceState.mock.lastCall?.[2].searchParams.has("section")).toBe(false);
});
