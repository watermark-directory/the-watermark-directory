import { describe, expect, it } from "vitest";
import type { Element, Root } from "hast";
import rehypeStudyLinks, { type StudyLinkOptions } from "./rehype-study-links";

/** Run the plugin over a single `<a href>` in `filePath` and return the rewritten href. */
function rewrite(filePath: string, href: string, opts?: StudyLinkOptions): string {
  const node: Element = { type: "element", tagName: "a", properties: { href }, children: [] };
  const tree: Root = { type: "root", children: [node] };
  rehypeStudyLinks(opts)(tree, { path: filePath } as never);
  return node.properties!.href as string;
}

const FISCAL = "/repo/web/src/content/study/sidney/fiscal.mdx";
const GOVERNANCE = "/network/sidney/study/f/cmh-232/governance/";

describe("rehype-study-links (#2516)", () => {
  it("resolves a sibling chapter to its route on the note's own site", () => {
    expect(rewrite(FISCAL, "./governance")).toBe(GOVERNANCE);
    expect(rewrite(FISCAL, "governance/")).toBe(GOVERNANCE);
  });

  it("gives the cover and a facility-scoped note the same target as a chapter", () => {
    expect(rewrite("/repo/web/src/content/study/sidney/_cover.mdx", "./governance")).toBe(GOVERNANCE);
    expect(rewrite("/repo/web/src/content/study/sidney/amazon/fiscal.mdx", "./governance")).toBe(GOVERNANCE);
  });

  it("keeps a fragment and applies the deploy base", () => {
    expect(rewrite(FISCAL, "./governance#watch", { base: "/preview" })).toBe(`/preview${GOVERNANCE}#watch`);
  });

  it("fails the build on a relative link that names no chapter", () => {
    for (const href of ["./goverance", "../governance", "./governance.mdx", "./", "power/feeders"]) {
      expect(() => rewrite(FISCAL, href), href).toThrow(/names no study chapter/);
    }
  });

  it("leaves absolute, external and in-page links alone", () => {
    for (const href of ["/network/sidney/record/", "https://x.test/a", "mailto:a@b.test", "#sec"]) {
      expect(rewrite(FISCAL, href)).toBe(href);
    }
  });

  it("ignores files outside the study collection", () => {
    expect(rewrite("/repo/web/src/content/walk/lima/project-bosc/water.mdx", "./nope")).toBe("./nope");
  });
});
