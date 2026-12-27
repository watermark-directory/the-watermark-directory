/**
 * Rehype plugin: print our long-form prose without the project's tracker numbers (#2521).
 *
 * The essays (`docs/**`) and the dataset READMEs (`data/reference/**`) are rendered as they are in
 * the repo, where `#1451` is a working link to a person who has the tracker open. On the page it
 * is noise, so it becomes words that link to the issue. The source files are not edited, which is
 * the same bargain `rehype-doc-links` makes for their cross-links.
 *
 * Code is left alone, unless the whole span is a tracker number (`` `#233` ``). So are the record's
 * own numbers (`Resolution #548-25`, `Lot #7658`), which are recognised from the whole line of
 * text: in `Lot **#7658**` the word that says what the number is sits outside the bold. Inside an
 * existing link the number becomes words only, since a link cannot hold another.
 */
import type { Element, ElementContent, Root, Text } from "hast";
import type { VFile } from "vfile";
import { holdRegisterIds, isTrackerRef, splitTrackerRefs, TRACKER_URL } from "./readerText";

const PROSE_ROOT = /(?:^|\/)(?:docs|data\/(?:reference|extracted|site))\/.+$/;
const VERBATIM = new Set(["code", "pre", "script", "style"]);
/** Elements that sit inside a line of text. Any other starts a new one. */
const INLINE = new Set([
  "a",
  "abbr",
  "b",
  "code",
  "del",
  "em",
  "i",
  "s",
  "small",
  "span",
  "strong",
  "sub",
  "sup",
]);

type Parent = Root | Element;
type Leaf = { parent: Parent; node: Text; code: Element | null };

/** Every line of text under `parent`, as the text nodes that make it up. */
function lines(parent: Parent, line: Leaf[], out: Leaf[][]): void {
  for (const node of parent.children) {
    if (node.type === "text") line.push({ parent, node, code: null });
    if (node.type !== "element") continue;
    const [only] = node.children;
    if (node.tagName === "code") {
      if (node.children.length === 1 && only.type === "text") line.push({ parent, node: only, code: node });
    } else if (INLINE.has(node.tagName)) lines(node, line, out);
    else if (!VERBATIM.has(node.tagName)) {
      const own: Leaf[] = [];
      out.push(own);
      lines(node, own, out);
    }
  }
}

/** Mark the register numbers of one line, and turn a code span that is only a reference into text. */
function markLine(line: readonly Leaf[]): void {
  const held = holdRegisterIds(line.map((l) => l.node.value).join(""));
  let at = 0;
  for (const { parent, node, code } of line) {
    const value = held.slice(at, at + node.value.length);
    at += node.value.length;
    if (code === null) node.value = value;
    else if (value === node.value && isTrackerRef(value)) {
      (parent.children as ElementContent[])[(parent.children as ElementContent[]).indexOf(code)] = node;
    }
  }
}

function project(parent: Parent, inLink: boolean): void {
  const out: ElementContent[] = [];
  const children = parent.children as ElementContent[];
  for (let i = 0; i < children.length; i++) {
    const node = children[i];
    if (node.type === "element" && !VERBATIM.has(node.tagName)) project(node, inLink || node.tagName === "a");
    if (node.type !== "text") {
      out.push(node);
      continue;
    }
    // A code span that became text joins the words around it, so `(…, #1536)` reads as one aside.
    let value = node.value;
    for (let next = children[i + 1]; next?.type === "text"; next = children[i + 1]) {
      value += next.value;
      i++;
    }
    for (const piece of splitTrackerRefs(value)) {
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
    if (!PROSE_ROOT.test(String(file.path ?? "").replace(/\\/g, "/"))) return;
    const all: Leaf[][] = [[]];
    lines(tree, all[0], all);
    all.forEach(markLine);
    project(tree, false);
  };
}
