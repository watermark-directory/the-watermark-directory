// search_passages over D1 FTS5 + Vectorize. The D1 binding is
// stood in for by node:sqlite running the COMMITTED schema (web/d1/passages/schema.sql), so the
// FTS5 SQL under test is the SQL production runs; Vectorize and Workers AI are stubbed.

import { readFileSync } from "node:fs";
import { DatabaseSync } from "node:sqlite";
import { describe, expect, it, vi } from "vitest";
import { MCP_TOOLS } from "@watermark/core/mcpTools";
import { dispatch } from "@watermark/functions/api/_lib/mcpDispatch";
import { handleSearchPassages } from "@watermark/functions/api/_lib/mcpTools/searchPassages";
import {
  type D1Like,
  docKey,
  FILTER_BATCH,
  ftsQuery,
  fusePassageHits,
  rankPassagesD1,
  type VectorizeLike,
} from "@watermark/functions/api/_lib/passagesD1";

import { rrf } from "@watermark/functions/api/_lib/retrieval";

const SCHEMA = readFileSync(new URL("../../d1/passages/schema.sql", import.meta.url), "utf8");

interface Row {
  id: string;
  document_id: string;
  page: number;
  text: string;
}

const ROWS: Row[] = [
  {
    id: "oepa/2PE00000.pdf#p12",
    document_id: "oepa/2PE00000.pdf",
    page: 12,
    text: "total phosphorus effluent limit 0.5 mg/L monthly average",
  },
  {
    id: "oepa/2PE00000.pdf#p13",
    document_id: "oepa/2PE00000.pdf",
    page: 13,
    text: "ammonia nitrogen summer limits and sampling frequency",
  },
  {
    id: "aedg/PRR-01.pdf#p318",
    document_id: "aedg/PRR-01.pdf",
    page: 318,
    text: "roundabout earthwork subtotal opinion of probable cost",
  },
];

const vec = (id: string) => `v-${id}`;

function d1(rows: Row[] = ROWS): D1Like {
  const db = new DatabaseSync(":memory:");
  db.exec(SCHEMA);
  const ins = db.prepare(
    "INSERT INTO passages (id, vec_id, document_id, collection, title, page, section, method, text) VALUES (?, ?, ?, ?, ?, ?, NULL, 'pdf_text', ?)",
  );
  for (const r of rows)
    ins.run(r.id, vec(r.id), r.document_id, r.document_id.split("/")[0], r.document_id, r.page, r.text);
  db.exec("INSERT INTO passages_fts (passages_fts) VALUES ('rebuild')");
  return {
    prepare: (sql) => ({
      bind: (...values) => {
        // D1's own ceiling, which node:sqlite does not share.
        if (values.length > 100) throw new Error("too many SQL variables");
        return {
          all: async <T>() => ({ results: db.prepare(sql).all(...(values as never[])) as T[] }),
        };
      },
    }),
  };
}

function vectorize(order: string[]): VectorizeLike {
  return { query: async () => ({ matches: order.map((id, i) => ({ id, score: 1 - i / 10 })) }) };
}

const AI = { run: async () => ({ data: [Array(384).fill(0.1)] }) };

describe("ftsQuery", () => {
  it("drops filler without joining across it or stripping identifiers", () => {
    expect(ftsQuery("what is the")).toBeNull();
    expect(ftsQuery("pH of 7")).toBe('"ph" OR "7"');
    expect(ftsQuery("Érosion AND 水")).toBe('"érosion" OR "水"');
    expect(ftsQuery("NO limits no limits")).toBe('"no" OR "limits" OR "no limits" OR "limits no"');
    expect(ftsQuery("permit permit")).toBe('"permit"');
  });

  it("bounds phrase expansion but retains late terms", () => {
    const query = Array.from({ length: 50 }, (_, i) => "term" + i).join(" ");
    const clauses = ftsQuery(query)?.split(" OR ");
    expect(clauses).toHaveLength(66);
    expect(clauses).toContain('"term49"');
  });

  it("quotes every retained token so FTS5 operators in the query are literal", () => {
    expect(ftsQuery('phosphorus NEAR "limit"')).toBe(
      '"phosphorus" OR "near" OR "limit" OR "phosphorus near" OR "near limit"',
    );
    expect(ftsQuery("   ")).toBeNull();
  });
});

describe("rankPassagesD1", () => {
  it("prefers adjacent terms without losing scattered hits or matching filler alone", async () => {
    const rows = ["storm site water", "storm water site", "water sample site", "where is the"].map(
      (text, i) => ({ id: "p" + i, document_id: "report", page: i + 1, text }),
    );
    const { pool } = await rankPassagesD1({ PASSAGES_DB: d1(rows) }, "where is the storm water", null);
    expect(pool.map((h) => h.unit.id)).toEqual(["p1", "p0", "p2"]);
  });

  it("requires two content terms for longer queries, including scoped and stemmed hits", async () => {
    const env = { PASSAGES_DB: d1() };
    const ids = async (q: string, scope: Set<string> | null = null) =>
      (await rankPassagesD1(env, q, scope)).pool.map((h) => h.unit.id);
    expect(await ids("antarctic penguin migration cost")).toEqual([]);
    expect(await ids("the cost cost of travel")).toEqual([ROWS[2].id]);
    expect(await ids("summer sampling winter autumn")).toEqual([ROWS[1].id]);
    expect(await ids("winter autumn summer sampling")).toEqual([ROWS[1].id]);
    expect(await ids("winter summer autumn samples")).toEqual([ROWS[1].id]);
    expect(await ids("winter summer autumn samples", new Set([ROWS[2].document_id]))).toEqual([]);
    expect(await ids("summer sampling winter", new Set([ROWS[1].document_id]))).toEqual([ROWS[1].id]);
  });

  it("ranks by FTS5 bm25 alone without the vector bindings", async () => {
    const { pool, byId } = await rankPassagesD1({ PASSAGES_DB: d1() }, "phosphorus limit", null);
    expect(pool[0].unit.id).toBe("oepa/2PE00000.pdf#p12");
    expect(byId.get("oepa/2PE00000.pdf#p12")?.document_id).toBe("oepa/2PE00000.pdf");
  });

  it("fuses a semantic match the keywords miss", async () => {
    const env = { PASSAGES_DB: d1(), PASSAGES_BGE_INDEX: vectorize([vec("aedg/PRR-01.pdf#p318")]), AI };
    const { pool } = await rankPassagesD1(env, "phosphorus", null);
    const ids = pool.map((h) => h.unit.id);
    expect(ids).toContain("aedg/PRR-01.pdf#p318");
    expect(ids).toContain("oepa/2PE00000.pdf#p12");
  });

  it("drops vectors whose row is gone and honours document_ids", async () => {
    const env = {
      PASSAGES_DB: d1(),
      PASSAGES_BGE_INDEX: vectorize(["v-withdrawn", vec("aedg/PRR-01.pdf#p318")]),
      AI,
    };
    const { pool } = await rankPassagesD1(env, "limit", new Set(["oepa/2PE00000.pdf"]));
    expect(pool.map((h) => h.unit.id).every((id) => id.startsWith("oepa/2PE00000.pdf"))).toBe(true);
  });
});

describe("document_ids", () => {
  const others = Array.from({ length: 150 }, (_, i) => `oepa/other-${i}.pdf`);

  it("takes more documents than D1 can bind parameters", async () => {
    const docs = new Set([...others, "oepa/2PE00000.pdf"]);
    const { pool } = await rankPassagesD1({ PASSAGES_DB: d1() }, "phosphorus", docs);
    expect(pool.map((h) => h.unit.id)).toEqual(["oepa/2PE00000.pdf#p12"]);
  });

  it("is applied inside Vectorize, before topK, in batches under its filter limit", async () => {
    const wanted = await docKey("aedg/PRR-01.pdf");
    const filters: string[][] = [];
    const index: VectorizeLike = {
      query: async (_v, { filter }) => {
        const keys = filter?.doc_key.$in ?? [];
        filters.push(keys);
        // Unfiltered, the requested document would not be among the candidates at all.
        return { matches: keys.includes(wanted) ? [{ id: vec("aedg/PRR-01.pdf#p318"), score: 0.4 }] : [] };
      },
    };
    const env = { PASSAGES_DB: d1(), PASSAGES_BGE_INDEX: index, AI };
    const { pool } = await rankPassagesD1(env, "zzz", new Set([...others, "aedg/PRR-01.pdf"]));
    expect(pool.map((h) => h.unit.id)).toEqual(["aedg/PRR-01.pdf#p318"]);
    expect(filters.length).toBe(Math.ceil(151 / FILTER_BATCH));
    for (const keys of filters) {
      expect(JSON.stringify({ doc_key: { $in: keys } }).length).toBeLessThan(2048);
    }
  });

  it("hashes a document id the way the loader does", async () => {
    // hashlib.sha1(b"oepa/a.pdf").hexdigest(), pinned in tests/test_passages_index.py too.
    expect(await docKey("oepa/a.pdf")).toBe("37d55f2576684c479c546e4264e21c7d6ec5b356");
  });
});

describe("handleSearchPassages with D1 bound", () => {
  it("pages through every keyword match before it returns a null cursor", async () => {
    const many = Array.from({ length: 250 }, (_, i) => ({
      id: `oepa/big.pdf#p${i + 1}`,
      document_id: "oepa/big.pdf",
      page: i + 1,
      text: "phosphorus limit",
    }));
    const env = { PASSAGES_DB: d1(many) };
    const seen = new Set<string>();
    let cursor: string | null = null;
    do {
      const out = await handleSearchPassages(
        { query: "phosphorus", deduplicate: "none", max_results: 100, max_tokens: 40_000, cursor },
        "https://directory.example/api/mcp",
        env,
      );
      const body = JSON.parse(out[0].text) as { results: { id: string }[]; next_cursor: string | null };
      for (const r of body.results) {
        expect(seen.has(r.id)).toBe(false);
        seen.add(r.id);
      }
      cursor = body.next_cursor;
    } while (cursor);
    expect(seen.size).toBe(250);
  });

  it("returns cited passages without touching the static feed", async () => {
    const out = await handleSearchPassages({ query: "phosphorus" }, "https://directory.example/api/mcp", {
      PASSAGES_DB: d1(),
    });
    const body = JSON.parse(out[0].text) as {
      results: { id: string; page: number; citation: { page: number } }[];
    };
    expect(body.results[0].id).toBe("oepa/2PE00000.pdf#p12");
    expect(body.results[0].citation.page).toBe(12);
  });
});

const call = {
  jsonrpc: "2.0",
  id: 3,
  method: "tools/call",
  params: {
    name: "search_passages",
    arguments: { query: "phosphorus", deduplicate: "none" },
  },
};
const endpoint = "https://directory.example/api/mcp";

it("applies the same document limits and empty scopes before either backend runs", async () => {
  const tool = MCP_TOOLS.find((t) => t.name === "search_passages");
  expect(tool?.inputSchema.properties.document_ids.maxItems).toBe(160);
  const prepare = vi.fn(() => {
    throw new Error("unexpected database query");
  });
  const fetchSpy = vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("unexpected fetch"));
  try {
    for (const env of [{}, { PASSAGES_DB: { prepare } }]) {
      const scoped = (document_ids: unknown) =>
        dispatch(
          { ...call, params: { ...call.params, arguments: { ...call.params.arguments, document_ids } } },
          endpoint,
          env,
        );
      for (const ids of [null, [], 9, "one", [null], [""], ["   "], [ROWS[0].document_id, false]]) {
        expect((await scoped(ids)).result).toMatchObject({ structuredContent: { results: [] } });
      }
      expect((await scoped(Array(161).fill(ROWS[0].document_id))).error?.code).toBe(-32602);
    }
    expect(prepare).not.toHaveBeenCalled();
    expect(fetchSpy).not.toHaveBeenCalled();
  } finally {
    fetchSpy.mockRestore();
  }
});

it("routes the MCP request to D1 and keeps keyword results when AI fails or Vectorize stalls", async () => {
  const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
  vi.useFakeTimers();
  try {
    for (const provider of [
      {
        AI: {
          run: async () => {
            throw new Error("private input");
          },
        },
        PASSAGES_BGE_INDEX: vectorize([]),
      },
      { AI, PASSAGES_BGE_INDEX: { query: () => new Promise<never>(() => {}) } },
    ]) {
      const response = dispatch(call, endpoint, { PASSAGES_DB: d1(), ...provider });
      await vi.advanceTimersByTimeAsync(3000);
      expect((await response).result).toMatchObject({ structuredContent: { results: [{ id: ROWS[0].id }] } });
    }
    expect(warn).toHaveBeenCalledTimes(2);
    expect(JSON.stringify(warn.mock.calls)).not.toContain("private input");
  } finally {
    vi.useRealTimers();
    warn.mockRestore();
  }
});

it("never falls back to a broader static feed after D1 failure", async () => {
  const fetchSpy = vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("unexpected fetch"));
  try {
    const response = await dispatch(call, endpoint, {
      PASSAGES_DB: {
        prepare() {
          throw new Error("private input");
        },
      },
    });
    expect(response.error?.message).toBe("Internal error");
    expect(fetchSpy).not.toHaveBeenCalled();
  } finally {
    fetchSpy.mockRestore();
  }
});

it("requires a restart across ranking changes, scope changes and legacy offsets", async () => {
  const db = { PASSAGES_DB: d1() };
  const hybrid = { ...db, AI, PASSAGES_BGE_INDEX: vectorize([vec(ROWS[2].id)]) };
  const params = { query: "limit ammonia", deduplicate: "none", max_results: 1 };
  for (const [a, b] of [
    [db, hybrid],
    [hybrid, db],
  ]) {
    const cursor = JSON.parse((await handleSearchPassages(params, endpoint, a))[0].text).next_cursor;
    expect(cursor).toMatch(/^d1[.]/);
    await expect(handleSearchPassages({ ...params, cursor }, endpoint, b)).rejects.toThrow("Restart");
    await expect(
      handleSearchPassages({ ...params, cursor, document_ids: [ROWS[0].document_id] }, endpoint, a),
    ).rejects.toThrow("Restart");
    await expect(handleSearchPassages({ ...params, cursor: "eyJvIjoxfQ" }, endpoint, a)).rejects.toThrow(
      "Restart",
    );
  }
});

it("bounds scoped searches before calling any provider", async () => {
  const ids = Array.from({ length: 401 }, (_, i) => "trial/" + i);
  const query = vi.fn(async () => ({ matches: [] }));
  const run = vi.fn(AI.run);
  const db = d1();
  const prepare = vi.spyOn(db, "prepare");
  const env = { PASSAGES_DB: db, AI: { run }, PASSAGES_BGE_INDEX: { query } };
  for (const n of [161, 401]) {
    const result = await dispatch(
      {
        ...call,
        params: { ...call.params, arguments: { ...call.params.arguments, document_ids: ids.slice(0, n) } },
      },
      endpoint,
      env,
    );
    expect(result.error?.code).toBe(-32602);
  }
  expect(run).not.toHaveBeenCalled();
  expect(query).not.toHaveBeenCalled();
  expect(prepare).not.toHaveBeenCalled();
  for (const n of [159, 160]) {
    await rankPassagesD1(env, "limit", new Set(ids.slice(0, n)));
    expect(query).toHaveBeenCalledTimes(4);
    query.mockClear();
  }
});

it("uses mean-pooled BGE Small only for the dedicated index", async () => {
  const run = vi.fn(AI.run);
  const query = vi.fn(async () => ({ matches: [] }));
  const env = { PASSAGES_DB: d1(), AI: { run }, PASSAGES_INDEX: { query } };
  await rankPassagesD1(env, "limit", null);
  expect(run).not.toHaveBeenCalled();
  await rankPassagesD1({ ...env, PASSAGES_BGE_INDEX: { query } }, "limit", null);
  expect(run).toHaveBeenCalledWith("@cf/baai/bge-small-en-v1.5", { text: ["limit"], pooling: "mean" });
  expect(query).toHaveBeenCalledTimes(1);
  await rankPassagesD1(
    { ...env, PASSAGES_BGE_INDEX: { query }, AI: { run: async () => ({ data: [[1]] }) } },
    "limit",
    null,
  );
  expect(query).toHaveBeenCalledTimes(1);
});

describe("passage ranking", () => {
  const hits = (ids: string[]) =>
    ids.map((id) => ({ unit: { id, title: "", feed: "passages" as const, url: "", text: "" }, score: 1 }));
  const keyword = hits(["literal", "a", "b", "c", "d", "e", "f", "g"]);
  const semantic = hits(["meaning", "a", "b", "c", "d", "e", "f", "g"]);
  const ids = (pool: ReturnType<typeof rrf>) => pool.map((h) => h.unit.id);
  const base = rrf(keyword, semantic, 100);
  it("protects the keyword leader for a short lookup and keeps stable, unique results", () => {
    const ranked = fusePassageHits("dissolved oxygen", keyword, semantic);
    expect(ids(ranked)).toEqual(["literal", ...ids(base).filter((id) => id !== "literal")]);
    expect(ids(ranked)).toHaveLength(9);
    expect(ids(ranked)).toEqual(ids(fusePassageHits("dissolved oxygen", keyword, semantic)));
  });
  it("preserves the top three fused results for questions and includes both leaders by five", () => {
    const ranked = fusePassageHits("when may residents speak about permits", keyword, semantic);
    expect(ids(ranked).slice(0, 3)).toEqual(ids(base).slice(0, 3));
    expect(ids(ranked).slice(0, 5)).toEqual(expect.arrayContaining(["literal", "meaning"]));
    expect(ids(ranked).sort()).toEqual(ids(base).sort());
    expect(ranked.every((h, i) => !i || h.score <= ranked[i - 1].score)).toBe(true);
  });
  it("handles a shared leader, missing signals and small pools", () => {
    expect(ids(fusePassageHits("a", keyword, []))).toEqual(ids(keyword));
    expect(ids(fusePassageHits("a", [], semantic))).toEqual(ids(semantic));
    expect(ids(fusePassageHits("one two three four", hits(["a"]), hits(["a"])))).toEqual(["a"]);
  });
});
