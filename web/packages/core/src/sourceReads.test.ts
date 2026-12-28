import { describe, expect, it } from "vitest";
import { loadFeed } from "./bundle";
import type { DocumentEntry, ExhibitItem, RecordItem, TimelineEntry } from "./feeds";
import {
  citedPages,
  pageMarks,
  pageRuns,
  pageSpanLabel,
  siteSourceReads,
  sourceReadsFor,
  sourceReadsIndex,
  sourceStages,
  type SourceReads,
} from "./sourceReads";

const record = (over: Partial<RecordItem> = {}): RecordItem =>
  ({
    rel: "aedg/opc.yaml",
    group: "opc",
    title: "OPC",
    source_doc_rel: "aedg/bundle.pdf",
    ...over,
  }) as RecordItem;
const event = (over: Partial<TimelineEntry> = {}): TimelineEntry =>
  ({
    date: "2025-07-11",
    title: "Estimate filed",
    source_doc_rel: "aedg/bundle.pdf",
    ...over,
  }) as TimelineEntry;
const exhibit = (over: Partial<ExhibitItem> = {}): ExhibitItem =>
  ({
    slug: "opc",
    title: "OPC exhibit",
    source: "aedg/bundle.pdf",
    pages: "317-327",
    ...over,
  }) as ExhibitItem;

describe("sourceReadsIndex", () => {
  it("inverts the three joins onto the document they name", () => {
    const index = sourceReadsIndex({ records: [record()], timeline: [event()], exhibits: [exhibit()] });
    const reads = index.get("aedg/bundle.pdf");
    expect(reads?.records.map((r) => r.rel)).toEqual(["aedg/opc.yaml"]);
    expect(reads?.timeline.map((t) => t.title)).toEqual(["Estimate filed"]);
    expect(reads?.exhibits.map((x) => x.slug)).toEqual(["opc"]);
  });

  it("attributes nothing to a document no row names — a connector record belongs to no file", () => {
    const index = sourceReadsIndex({
      records: [record({ source_doc_rel: null })],
      timeline: [event({ source_doc_rel: undefined })],
    });
    expect(index.size).toBe(0);
  });

  it("keeps every record read from one document, in feed order", () => {
    const index = sourceReadsIndex({
      records: [record({ rel: "aedg/a.yaml" }), record({ rel: "aedg/b.yaml" })],
    });
    expect(index.get("aedg/bundle.pdf")?.records.map((r) => r.rel)).toEqual(["aedg/a.yaml", "aedg/b.yaml"]);
  });
});

describe("against the committed Lima bundle", () => {
  it("accounts for every record that names a source — none dropped, none invented", () => {
    const records = loadFeed<RecordItem[]>("records", "lima");
    const joined = records.filter((r) => r.source_doc_rel);
    const indexed = [...siteSourceReads("lima").values()].flatMap((reads) => reads.records);
    expect(indexed.length).toBe(joined.length);
    expect(new Set(indexed.map((r) => r.rel))).toEqual(new Set(joined.map((r) => r.rel)));
  });

  it("returns empty reads, not undefined, for a document nothing was read from", () => {
    expect(sourceReadsFor("no/such/file.pdf", "lima")).toEqual({ records: [], timeline: [], exhibits: [] });
  });
});

describe("page spans", () => {
  it("reads the span when present, the single page otherwise, and nothing when neither", () => {
    expect(citedPages({ page: 318, pages: [318, 319, 320] })).toEqual([318, 319, 320]);
    expect(citedPages({ page: 4, pages: null })).toEqual([4]);
    expect(citedPages({ page: null, pages: null })).toEqual([]);
    expect(citedPages(null)).toEqual([]);
  });

  it("never turns a missing or malformed page into page 1", () => {
    expect(citedPages({ page: 0, pages: null })).toEqual([]);
    expect(citedPages({ page: null, pages: [0, -2, 1.5, 3] })).toEqual([3]);
  });

  it("sorts and de-duplicates", () => {
    expect(citedPages({ page: 7, pages: [7, 2, 2, 3] })).toEqual([2, 3, 7]);
  });

  it("collapses consecutive pages into runs", () => {
    expect(pageRuns([1, 2, 3, 7, 9, 10])).toEqual([
      { from: 1, to: 3 },
      { from: 7, to: 7 },
      { from: 9, to: 10 },
    ]);
    expect(pageRuns([])).toEqual([]);
  });

  it("prints the locator a citation would", () => {
    expect(pageSpanLabel([4])).toBe("p. 4");
    expect(pageSpanLabel([318, 319, 320])).toBe("pp. 318–320");
    expect(pageSpanLabel([1, 2, 3, 7])).toBe("pp. 1–3, 7");
    expect(pageSpanLabel([])).toBeNull();
  });

  it("marks every page while they fit, and one mark per run once they don't", () => {
    expect(pageMarks([318, 319, 320])).toEqual([
      { page: 318, label: "318" },
      { page: 319, label: "319" },
      { page: 320, label: "320" },
    ]);
    const long = Array.from({ length: 40 }, (_, i) => i + 1);
    expect(pageMarks(long)).toEqual([{ page: 1, label: "1–40" }]);
    expect(pageMarks([...long, 60])).toEqual([
      { page: 1, label: "1–40" },
      { page: 60, label: "60" },
    ]);
  });
});

describe("sourceStages", () => {
  const anchors = { reads: "reads", uses: "uses", custody: "custody" };
  const held = { available: true } as DocumentEntry;
  const none: SourceReads = { records: [], timeline: [], exhibits: [] };

  it("lights only ingest for a document nothing has been read from", () => {
    const stages = sourceStages(held, "AEDG", none, anchors);
    expect(stages.map((s) => [s.id, s.reached])).toEqual([
      ["ingest", true],
      ["extract", false],
      ["analyze", false],
    ]);
    expect(stages[1].fact).toBe("Not yet read");
    // An unreached stage has nothing to jump to.
    expect(stages[2].anchor).toBeUndefined();
  });

  it("counts what was read and what cites it, in words", () => {
    const stages = sourceStages(
      held,
      "AEDG",
      { records: [record(), record()], timeline: [event()], exhibits: [exhibit(), exhibit()] },
      anchors,
    );
    expect(stages[1]).toMatchObject({ reached: true, fact: "2 records read from it", anchor: "reads" });
    expect(stages[2]).toMatchObject({ reached: true, fact: "1 timeline event · 2 exhibits", anchor: "uses" });
  });

  it("treats the stages as independent — cited without ever being extracted", () => {
    const stages = sourceStages(held, "AEDG", { ...none, exhibits: [exhibit()] }, anchors);
    expect(stages.map((s) => s.reached)).toEqual([true, false, true]);
  });

  it("does not call a redacted copy the file as received", () => {
    const copy = { available: true, redaction: { role: "copy" } } as DocumentEntry;
    expect(sourceStages(copy, "Minutes", none, anchors)[0].fact).toBe(
      "Redacted copy, made by Watermark · Minutes",
    );
    const original = { available: true, redaction: { role: "original" } } as DocumentEntry;
    expect(sourceStages(original, "Minutes", none, anchors)[0].fact).toBe("Held as received · Minutes");
  });

  it("says so when the bytes are not held, rather than calling the file ingested as received", () => {
    const stages = sourceStages({ available: false } as DocumentEntry, "AEDG", none, anchors);
    expect(stages[0].fact).toBe("Catalogued · bytes not held · AEDG");
  });
});
