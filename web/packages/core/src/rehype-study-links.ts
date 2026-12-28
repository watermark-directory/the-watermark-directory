/**
 * Rehype plugin (#2516): resolve the sibling-chapter links in an impact-study note to the
 * chapter's real route, and fail the build on one that names no chapter.
 *
 * An author writes `[governance](./governance)`, which reads right beside the file it names. Left
 * alone it 404s: a chapter page is served with a trailing slash, so the browser looks INSIDE the
 * current chapter (`…/study/fiscal/governance`). The same link works from the study cover, one
 * level up, which is how the mistake shipped. So no relative href survives this plugin.
 *
 * It throws rather than leaving an unknown target for `check-links.mjs`, because the production
 * build (`pages.yml`) runs `astro build` and not the link check.
 */
import { visit } from "unist-util-visit";
import type { Element, Root } from "hast";
import type { VFile } from "vfile";
import { siteBase } from "./routes";
import { STUDY_CHAPTERS } from "./study";

export interface StudyLinkOptions {
  /** Astro `base` to prefix onto the chapter routes (default ""). */
  base?: string;
}

/** Hrefs that do not depend on the page's own URL: a scheme, a root path, a fragment. */
const NOT_RELATIVE = /^(?:[a-z][a-z0-9+.-]*:|\/|#)/i;
const CHAPTER_IDS: ReadonlySet<string> = new Set(STUDY_CHAPTERS.map((c) => c.id));

export default function rehypeStudyLinks(options: StudyLinkOptions = {}) {
  const base = options.base ?? "";

  return (tree: Root, file: VFile): void => {
    const path = String(file.path ?? "").replace(/\\/g, "/");
    const site = path.match(/(?:^|\/)src\/content\/study\/([^/]+)\/.+\.mdx?$/)?.[1];
    if (!site) return;

    visit(tree, "element", (node: Element) => {
      if (node.tagName !== "a") return;
      const href = node.properties?.href;
      if (typeof href !== "string" || NOT_RELATIVE.test(href)) return;

      const [, chapter, suffix] = href.match(/^(?:\.\/)?([^/?#]*)\/?([?#].*)?$/) ?? [];
      if (!chapter || !CHAPTER_IDS.has(chapter)) {
        throw new Error(
          `${path}: the link "${href}" names no study chapter. Link a sibling chapter as ` +
            `"./<chapter>" (one of: ${[...CHAPTER_IDS].join(", ")}), and anything else by its ` +
            "root-relative path.",
        );
      }
      node.properties.href = `${base}${siteBase(site)}/study/${chapter}/${suffix ?? ""}`;
    });
  };
}
