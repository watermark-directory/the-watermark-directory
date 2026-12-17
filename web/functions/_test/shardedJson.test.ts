// The shard-aware asset reader (publish-by-default, 2026-12-17): a feed past Cloudflare's 25 MiB
// per-file limit is served as `{ shards: [...] }`, and vectors may ship int8-quantized. These pin
// that a sharded feed reads back identical to the unsharded one, and that a missing shard fails
// loudly rather than silently dropping documents from search.

import { afterEach, describe, expect, it, vi } from "vitest";
import { _resetAskEmbeddingsCache, loadAskEmbeddings } from "@watermark/functions/api/_lib/askEmbeddingsLoad";
import { _resetPassagesCache, loadPassages } from "@watermark/functions/api/_lib/passagesLoad";
import { cosineScore } from "@watermark/functions/api/_lib/retrieval";
import { decodeEmbedding, fetchJsonArray } from "@watermark/functions/api/_lib/shardedJson";
import { jsonResponse, routingFetch } from "./_routeHarness";

const REQ = "https://directory.example/api/mcp";

const row = (n: number) => ({
  id: `d.pdf#p${n}`,
  document_id: "d.pdf",
  collection: "d",
  title: "d",
  page: n,
  section: null,
  text: `page ${n}`,
});

afterEach(() => {
  vi.unstubAllGlobals();
  _resetPassagesCache();
  _resetAskEmbeddingsCache();
});

describe("fetchJsonArray", () => {
  it("reads a plain array unchanged", async () => {
    vi.stubGlobal(
      "fetch",
      routingFetch([
        { test: (u) => u.pathname === "/feeds/x.json", respond: () => jsonResponse(200, [1, 2]) },
      ]),
    );
    expect(await fetchJsonArray<number>("https://h/feeds/x.json", "x")).toEqual([1, 2]);
  });

  it("follows a shard index in order", async () => {
    vi.stubGlobal(
      "fetch",
      routingFetch([
        {
          test: (u) => u.pathname === "/feeds/x.json",
          respond: () => jsonResponse(200, { shards: ["/feeds/x/0.json", "/feeds/x/1.json"], count: 3 }),
        },
        { test: (u) => u.pathname === "/feeds/x/0.json", respond: () => jsonResponse(200, [1, 2]) },
        { test: (u) => u.pathname === "/feeds/x/1.json", respond: () => jsonResponse(200, [3]) },
      ]),
    );
    expect(await fetchJsonArray<number>("https://h/feeds/x.json", "x")).toEqual([1, 2, 3]);
  });

  it("returns null when the feed is absent", async () => {
    vi.stubGlobal("fetch", routingFetch([{ test: () => true, respond: () => jsonResponse(404, {}) }]));
    expect(await fetchJsonArray("https://h/feeds/x.json", "x")).toBeNull();
  });

  it("throws on a missing shard instead of returning a partial index", async () => {
    vi.stubGlobal(
      "fetch",
      routingFetch([
        {
          test: (u) => u.pathname === "/feeds/x.json",
          respond: () => jsonResponse(200, { shards: ["/feeds/x/0.json"] }),
        },
        { test: () => true, respond: () => jsonResponse(404, {}) },
      ]),
    );
    await expect(fetchJsonArray("https://h/feeds/x.json", "x")).rejects.toThrow(/shard/);
  });
});

describe("loaders read sharded feeds", () => {
  it("loadPassages stitches shards", async () => {
    vi.stubGlobal(
      "fetch",
      routingFetch([
        {
          test: (u) => u.pathname === "/feeds/passages.json",
          respond: () => jsonResponse(200, { shards: ["/feeds/passages/0.json", "/feeds/passages/1.json"] }),
        },
        { test: (u) => u.pathname === "/feeds/passages/0.json", respond: () => jsonResponse(200, [row(1)]) },
        { test: (u) => u.pathname === "/feeds/passages/1.json", respond: () => jsonResponse(200, [row(2)]) },
      ]),
    );
    const rows = await loadPassages(REQ);
    expect(rows.map((r) => r.page)).toEqual([1, 2]);
  });

  it("loadAskEmbeddings decodes q8 rows", async () => {
    const v = [0.6, -0.8, 0];
    const q8 = btoa(String.fromCharCode(...v.map((x) => Math.round(x * 127) & 0xff)));
    vi.stubGlobal(
      "fetch",
      routingFetch([
        {
          test: (u) => u.pathname === "/feeds/passage-embeddings.json",
          respond: () => jsonResponse(200, [{ id: "a", q8 }]),
        },
      ]),
    );
    const entries = await loadAskEmbeddings(REQ, "https://directory.example/feeds/passage-embeddings.json");
    expect(entries).not.toBeNull();
    expect(cosineScore(entries?.[0].embedding ?? [], v)).toBeGreaterThan(0.999);
  });
});

describe("decodeEmbedding", () => {
  it("passes float rows through and rejects empty ones", () => {
    expect(Array.from(decodeEmbedding({ id: "a", embedding: [0.5, -0.25] }) ?? [])).toEqual([0.5, -0.25]);
    expect(decodeEmbedding({ id: "a" })).toBeNull();
  });
});
