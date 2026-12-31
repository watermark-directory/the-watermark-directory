import { describe, expect, it } from "vitest";
import { NARRATIVE } from "@watermark/core/narrative";
import { essayGroups, readingMinutes, readingOrder } from "./essays";

describe("essay guide", () => {
  it("includes every published essay once, starting with the dossier", () => {
    expect(readingOrder[0].slug).toBe("dossier");
    expect(readingOrder.map((doc) => doc.slug).sort()).toEqual(NARRATIVE.map((doc) => doc.slug).sort());
    expect(new Set(essayGroups.map((group) => group.id)).size).toBe(essayGroups.length);
  });

  it("counts words across paragraphs without counting blank lines", () => {
    expect(readingMinutes("")).toBe(1);
    expect(readingMinutes("word  \n\n".repeat(440))).toBe(2);
  });
});
