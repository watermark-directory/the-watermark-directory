import { describe, expect, it } from "vitest";
import { NARRATIVE } from "@watermark/core/narrative";
import { essays, researchGroups, readingMinutes } from "./essays";

describe("essay guide", () => {
  it("lists every published piece once under a distinct anchor", () => {
    const readingGroups = [essays, ...researchGroups];
    const items = readingGroups.flatMap((group) => group.items);
    expect(items.map((doc) => doc.slug).sort()).toEqual(NARRATIVE.map((doc) => doc.slug).sort());
    expect(new Set(readingGroups.map((group) => group.id)).size).toBe(readingGroups.length);
  });

  it("keeps supporting material out of the essay sequence", () => {
    expect(essays.items.map((doc) => doc.slug)).toEqual([
      "end-use-and-workloads",
      "defense-nexus",
      "toxics-and-the-corridor",
      "the-load-and-the-grid",
      "the-economic-ledger",
    ]);
  });

  it("counts words across paragraphs without counting blank lines", () => {
    expect(readingMinutes("")).toBe(1);
    expect(readingMinutes("word  \n\n".repeat(440))).toBe(2);
  });
});
