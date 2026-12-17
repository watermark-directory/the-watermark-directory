// search_passages over D1 FTS5 + Vectorize (publish-by-default, 2026-12-17). The D1 binding is
// stood in for by node:sqlite running the COMMITTED schema (web/d1/passages/schema.sql), so the
// FTS5 SQL under test is the SQL production runs; Vectorize and Workers AI are stubbed.

import { readFileSync } from "node:fs";
import { DatabaseSync } from "node:sqlite";
import { describe, expect, it } from "vitest";
import { handleSearchPassages } from "@watermark/functions/api/_lib/mcpTools/searchPassages";
import {
  type D1Like,
  ftsQuery,
  rankPassagesD1,
  type VectorizeLike,
} from "@watermark/functions/api/_lib/passagesD1";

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

function d1(): D1Like {
  const db = new DatabaseSync(":memory:");
  db.exec(SCHEMA);
  const ins = db.prepare(
    "INSERT INTO passages (id, vec_id, document_id, collection, title, page, section, method, text) VALUES (?, ?, ?, ?, ?, ?, NULL, 'pdf_text', ?)",
  );
  for (const r of ROWS)
    ins.run(r.id, vec(r.id), r.document_id, r.document_id.split("/")[0], r.document_id, r.page, r.text);
  db.exec("INSERT INTO passages_fts (passages_fts) VALUES ('rebuild')");
  return {
    prepare: (sql) => ({
      bind: (...values) => ({
        all: async <T>() => ({ results: db.prepare(sql).all(...(values as never[])) as T[] }),
      }),
    }),
  };
}

function vectorize(order: string[]): VectorizeLike {
  return { query: async () => ({ matches: order.map((id, i) => ({ id, score: 1 - i / 10 })) }) };
}

const AI = { run: async () => ({ data: [[0.1, 0.2, 0.3]] }) };

describe("ftsQuery", () => {
  it("quotes every token so FTS5 operators in the query are literal", () => {
    expect(ftsQuery('phosphorus NEAR "limit"')).toBe('"phosphorus" OR "near" OR "limit"');
    expect(ftsQuery("   ")).toBeNull();
  });
});

describe("rankPassagesD1", () => {
  it("ranks by FTS5 bm25 alone without the vector bindings", async () => {
    const { pool, byId } = await rankPassagesD1({ PASSAGES_DB: d1() }, "phosphorus limit", null);
    expect(pool[0].unit.id).toBe("oepa/2PE00000.pdf#p12");
    expect(byId.get("oepa/2PE00000.pdf#p12")?.page).toBe(12);
  });

  it("fuses a semantic match the keywords miss", async () => {
    const env = { PASSAGES_DB: d1(), PASSAGES_INDEX: vectorize([vec("aedg/PRR-01.pdf#p318")]), AI };
    const { pool } = await rankPassagesD1(env, "phosphorus", null);
    const ids = pool.map((h) => h.unit.id);
    expect(ids).toContain("aedg/PRR-01.pdf#p318");
    expect(ids).toContain("oepa/2PE00000.pdf#p12");
  });

  it("drops vectors whose row is gone and honours document_ids", async () => {
    const env = {
      PASSAGES_DB: d1(),
      PASSAGES_INDEX: vectorize(["v-withdrawn", vec("aedg/PRR-01.pdf#p318")]),
      AI,
    };
    const { pool } = await rankPassagesD1(env, "limit", new Set(["oepa/2PE00000.pdf"]));
    expect(pool.map((h) => h.unit.id).every((id) => id.startsWith("oepa/2PE00000.pdf"))).toBe(true);
  });
});

describe("handleSearchPassages with D1 bound", () => {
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
