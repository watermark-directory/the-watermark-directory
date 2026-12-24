// `resources/read` site resolution. The URI scheme is `watermark://{site}/feeds/{name}`, and the
// reader used to parse `{site}` and fetch the root `/feeds/{name}.json` anyway, which is Lima's:
// `watermark://sidney/feeds/timeline` returned Lima's chronology under Sidney's URI.

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { readResource } from "@watermark/functions/api/_lib/mcpResources";
import { type FetchRoute, type RoutingFetch, jsonResponse, routingFetch } from "./_routeHarness";

const REQ = "https://directory.example/api/mcp";

const LIMA_TIMELINE = [{ date: "2020-05-01", category: "permit", title: "Lima permit" }];
const SIDNEY_TIMELINE = [{ date: "2025-06-01", category: "permit", title: "Sidney WWTP renewal" }];
const HYPOTHESES = {
  hypotheses: [{ id: "water" }],
  assessments: [
    { site: "lima", hypothesis: "water", tag: "verified" },
    { site: "sidney", hypothesis: "water", tag: "open" },
  ],
};

const at = (pathname: string, data: unknown): FetchRoute => ({
  test: (url) => url.pathname === pathname,
  respond: () => jsonResponse(200, data),
});

let fetched: RoutingFetch;

beforeEach(() => {
  fetched = routingFetch([
    at("/feeds/timeline.json", LIMA_TIMELINE),
    at("/feeds/graph.json", { nodes: ["lima-only"] }),
    at("/feeds/hypotheses.json", HYPOTHESES),
    at("/network/sidney/feeds/timeline.json", SIDNEY_TIMELINE),
    { test: () => true, respond: () => new Response("", { status: 404 }) },
  ]);
  vi.stubGlobal("fetch", fetched);
});

afterEach(() => {
  vi.unstubAllGlobals();
});

async function read(uri: string): Promise<unknown> {
  const { contents } = await readResource({ uri }, REQ);
  expect(contents[0].uri).toBe(uri);
  return JSON.parse(contents[0].text);
}

describe("resources/read site resolution", () => {
  it("reads the named site's own feed, never Lima's", async () => {
    expect(await read("watermark://sidney/feeds/timeline")).toEqual(SIDNEY_TIMELINE);
    expect(fetched.calls.map((c) => new URL(c.url).pathname)).toEqual([
      "/network/sidney/feeds/timeline.json",
    ]);
  });

  it("keeps Lima on the root feeds", async () => {
    expect(await read("watermark://lima/feeds/timeline")).toEqual(LIMA_TIMELINE);
  });

  it("does not serve Lima's copy of a feed the named site does not publish", async () => {
    // `graph` exists at the root only. Under a peer's URI that is "not found", not Lima's graph.
    await expect(read("watermark://sidney/feeds/graph")).rejects.toMatchObject({ code: -32602 });
    // And a site with no published bundle at all gets the same answer for every feed.
    await expect(read("watermark://atlantis/feeds/timeline")).rejects.toMatchObject({ code: -32602 });
    expect(fetched.calls.map((c) => new URL(c.url).pathname)).not.toContain("/feeds/graph.json");
    expect(fetched.calls.map((c) => new URL(c.url).pathname)).not.toContain("/feeds/timeline.json");
  });

  it("rejects a malformed site before it reaches a URL", async () => {
    await expect(read("watermark://Not_A_Slug/feeds/timeline")).rejects.toMatchObject({ code: -32602 });
    expect(fetched.calls).toEqual([]);
  });

  it("serves the network-global matrix from the root, filtered to the URI's site", async () => {
    expect(await read("watermark://sidney/feeds/hypotheses")).toEqual(HYPOTHESES);
    expect(await read("watermark://sidney/feeds/hypothesis-assessments")).toEqual([
      { site: "sidney", hypothesis: "water", tag: "open" },
    ]);
  });
});
