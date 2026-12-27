import type { Element, ElementContent, Root } from "hast";
import type { VFile } from "vfile";
import { describe, expect, it } from "vitest";
import rehypeReaderText from "./rehype-reader-text";

const el = (tagName: string, ...children: (string | Element)[]): Element => ({
  type: "element",
  tagName,
  properties: {},
  children: children.map((c): ElementContent => (typeof c === "string" ? { type: "text", value: c } : c)),
});
const show = (n: ElementContent): string =>
  n.type === "text"
    ? n.value
    : n.type === "element"
      ? `<${n.tagName}${n.properties.href ? ` ${String(n.properties.href).split("/").at(-1)}` : ""}>${n.children.map(show).join("")}</${n.tagName}>`
      : "";
function run(node: Element, path = "/repo/docs/essay.md"): string {
  const tree: Root = { type: "root", children: [node] };
  rehypeReaderText()(tree, { path } as VFile);
  return show(tree.children[0] as Element);
}

describe("rehypeReaderText", () => {
  it("turns a tracker number into linked words, with or without its hash", () => {
    expect(run(el("p", "See #1451."))).toBe("<p>See <a 1451>the tracking issue</a>.</p>");
    expect(run(el("p", "See issue 1461."))).toBe("<p>See <a 1461>the tracking issue</a>.</p>");
  });

  it("reads a code span that is only a tracker number as prose", () => {
    expect(run(el("p", "A ", el("code", "#233"), " extension narrative."))).toBe(
      "<p>A <a 233>tracked</a> extension narrative.</p>",
    );
    expect(run(el("p", "a public record, ", el("code", "#1536"), "). Next"))).toBe(
      "<p>a public record). Next</p>",
    );
  });

  it("keeps a register number whose name sits outside the inline element", () => {
    expect(run(el("p", "Lot ", el("strong", "#7658"), " was created"))).toBe(
      "<p>Lot <strong>#7658</strong> was created</p>",
    );
    expect(run(el("td", "utility ", el("strong", el("code", "#2054"))))).toBe(
      "<td>utility <strong><code>#2054</code></strong></td>",
    );
    // The name has to be on the same line of text.
    expect(run(el("ul", el("li", "Lot"), el("li", "#7658")))).toContain("racking issue");
  });

  it("leaves code, and files that are not our prose, alone", () => {
    expect(run(el("p", el("code", "fix #1451")))).toBe("<p><code>fix #1451</code></p>");
    expect(run(el("p", "See #1451."), "/repo/web/src/content/x.mdx")).toBe("<p>See #1451.</p>");
  });

  it("puts no link inside a link", () => {
    expect(run(el("p", el("a", "issue #1451")))).toBe("<p><a>The tracking issue</a></p>");
  });
});
