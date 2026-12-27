import { describe, expect, it } from "vitest";
import { hasFeed, loadFeed, manifestOrNull } from "./bundle";
import type { OpenQuestionItem } from "./feeds";
import type { Lead } from "./leads";
import { leadPart, pathPart, pathWords, readerParts, readerPlain, withoutLinks } from "./readerParts";
import { trackerRef } from "./readerText";
import { SITES } from "./sites";

const GITHUB = "https://github.com/watermark-directory/the-watermark-directory/";

describe("a file path prints as the document's title", () => {
  it("links a published record to its page, by title", () => {
    const part = pathPart("data/extracted/permits/4132514.epa.yaml", "lima");
    expect(part.text).not.toContain(".yaml");
    expect(part.href).toMatch(/^\/network\/lima\//);
    expect(part.path).toBe("data/extracted/permits/4132514.epa.yaml");
  });

  it("resolves the bare rel the timeline writes to the same record", () => {
    expect(pathPart("permits/4132514.epa.yaml", "lima")).toEqual(
      pathPart("data/extracted/permits/4132514.epa.yaml", "lima"),
    );
  });

  it("sends a file with no page here to its public copy", () => {
    expect(pathPart("data/extracted/sidney/data-centers.md", "sidney")).toEqual({
      text: "Data-center research notes (Sidney)",
      href: `${GITHUB}blob/main/data/extracted/sidney/data-centers.md`,
      path: "data/extracted/sidney/data-centers.md",
    });
  });

  it("offers no link to a file this checkout does not hold", () => {
    expect(pathPart("data/extracted/lima/never-existed.yaml", "lima").href).toBeUndefined();
  });

  it("makes words from a name, and never tidies a received one", () => {
    expect(pathWords("data/extracted/oepa/findlay/2PD00008.fs.npdes.yaml")).toBe(
      "2PD00008 fact sheet discharge permit (Findlay)",
    );
    expect(pathWords("data/documents/oepa/OHP000001_FS.pdf")).toBe("OHP000001_FS.pdf");
  });
});

describe("a lead id prints as the lead's title", () => {
  it("keeps the id as the link's target", () => {
    const lead = leadPart("PRR-04", "lima");
    expect(lead?.text).toContain("cost-benefit analysis");
    expect(lead?.href).toBe("/network/lima/leads#PRR-04");
  });

  it("is null for an id no board carries, and leaves such a token in prose alone", () => {
    expect(leadPart("NO-SUCH-LEAD", "lima")).toBeNull();
    expect(readerPlain("under OAC 3745-1 and SSO-12", "lima")).toBe("under OAC 3745-1 and SSO-12");
  });
});

it("leaves a number inside a URL alone, and still replaces one after it", () => {
  expect(readerPlain("see https://example.org/#1451 and #1452", "lima")).toBe(
    "see https://example.org/#1451 and the tracking issue",
  );
});

it("leaves a URL whole, and strips links on request", () => {
  const url = "https://example.gov/data/extracted/file.yaml";
  expect(readerPlain(`see ${url}`, "lima")).toBe(`see ${url}`);
  const parts = withoutLinks(readerParts("data/extracted/permits/4132514.epa.yaml", "lima"));
  expect(parts.every((p) => p.href === undefined)).toBe(true);
});

it("no lead or open question on any site prints a tracker number or a raw yaml path", () => {
  const left: string[] = [];
  let changed = 0;
  for (const { slug } of SITES) {
    if (manifestOrNull(slug) === null) continue;
    const leads = hasFeed("leads", slug) ? loadFeed<Lead[]>("leads", slug) : [];
    const questions = hasFeed("open-questions", slug)
      ? loadFeed<OpenQuestionItem[]>("open-questions", slug)
      : [];
    const strings = [
      ...leads.flatMap((l) => [l.title, l.detail, l.source, l.note ?? ""]),
      ...questions.flatMap((q) => [q.question, q.detail, q.source]),
    ];
    for (const raw of new Set(strings)) {
      const out = readerPlain(raw, slug);
      if (out !== raw) changed++;
      const hit = trackerRef(out) ?? /(?:[\w-]+\/)+[\w.-]+\.ya?ml\b/.exec(out)?.[0];
      if (hit) left.push(`${slug}: [${hit}] ${out.slice(0, 120)}`);
    }
  }
  expect(left).toEqual([]);
  expect(changed).toBeGreaterThan(0); // the sweep is reading real citations
});
