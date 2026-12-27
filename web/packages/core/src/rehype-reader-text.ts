/**
 * Rehype plugin: print our long-form prose without the project's tracker numbers (#2521).
 *
 * The essays (`docs/**`) and the dataset READMEs (`data/reference/**`) are rendered as they are in
 * the repo, where `#1451` is a working link to a person who has the tracker open. On the page it
 * is noise, so it becomes words that link to the issue. The source files are not edited, which is
 * the same bargain `rehype-doc-links` makes for their cross-links.
 *
 * Code is left alone, and so are the record's own numbers (`Resolution #548-25`, `Lot #7658`):
 * `splitTrackerRefs` holds those out. Inside an existing link the number becomes words only, since
 * a link cannot hold another.
 */
import type { Element, ElementContent, Root } from "hast";
import type { VFile } from "vfile";
import { splitTrackerRefs, TRACKER_URL } from "./readerText";

const PROSE_ROOT = /(?:^|\/)(?:docs|data\/(?:reference|extracted|site))\/.+$/;
const VERBATIM = new Set(["code", "pre", "script", "style"]);

function project(parent: Root | Element, inLink: boolean): void {
  const out: ElementContent[] = [];
  for (const node of parent.children as ElementContent[]) {
    if (node.type === "element" && !VERBATIM.has(node.tagName)) project(node, inLink || node.tagName === "a");
    if (node.type !== "text" || !/#\d|readiness\(/.test(node.value)) {
      out.push(node);
      continue;
    }
    for (const piece of splitTrackerRefs(node.value)) {
      const text = { type: "text" as const, value: piece.text };
      out.push(
        piece.issue && !inLink
          ? {
              type: "element",
              tagName: "a",
              properties: { href: `${TRACKER_URL}${piece.issue}` },
              children: [text],
            }
          : text,
      );
    }
  }
  parent.children = out;
}

export default function rehypeReaderText() {
  return (tree: Root, file: VFile): void => {
    if (PROSE_ROOT.test(String(file.path ?? "").replace(/\\/g, "/"))) project(tree, false);
  };
}
