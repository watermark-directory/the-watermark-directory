/**
 * `readerParts` — our own prose, cut into runs a page can print without the project's shorthand
 * (#2521). Three kinds of token in a lead, a citation or a hypothesis mean nothing to a resident:
 *
 *  - a **file path** (`data/extracted/sidney/regulatory-watch.yaml`) becomes the document's title,
 *    linked to its page here, or to the file on GitHub when the site publishes no page for it;
 *  - a **lead id** (`WATER-50K-VS-600K`) becomes the lead's title, linked to its place on the board;
 *  - a **tracker number** (`#1451`) becomes words, linked to the issue (`splitTrackerRefs`).
 *
 * **Nothing is taken away.** The path is how a figure gets checked, so every path stays one click
 * from its label. The feeds are untouched; this is a projection at render.
 *
 * Not for transcribed text. A deed or a set of minutes is printed as the source has it, and the
 * numbers in it are the source's own.
 *
 * NOT client-safe (reads the bundle through `cite.ts`).
 */
import { existsSync } from "node:fs";
import { siteHref } from "./base";
import { activeSite, hasFeed, loadFeed, manifestOrNull, repoPath } from "./bundle";
import { citeCorpusPath, DOCUMENTS_PREFIX, EXTRACTED_PREFIX } from "./cite";
import { splitTrackerRefs, TRACKER_URL } from "./readerText";
import { SITES } from "./sites";

export interface ReaderPart {
  text: string;
  href?: string;
  /** The corpus path this run stands for: the link's tooltip. */
  path?: string;
}

const GITHUB = "https://github.com/watermark-directory/the-watermark-directory/";

/** A repo file, by path. A URL is matched first so a path inside one is left alone; a backticked
 *  path runs to its closing backtick, because received filenames have spaces in them. */
const PATH_RE =
  /https?:\/\/\S+|`((?:data|src|docs)\/[^`\n]+)`|`?((?<![\w./-])(?:\.\.\/)*(?:data|src|docs)\/[^\s"'`,;<>[\]()]*[^\s"'`,;<>[\]().:]|(?<![\w./])[\w.&-]+(?:\/[\w.&-]+)*\.ya?ml\b)`?/g;

/** What a compound suffix says the file is: `2PD00008.fs.npdes.yaml`. */
const KIND_WORDS: Record<string, string> = {
  cra: "CRA agreement",
  deed: "deed",
  epa: "EPA permit record",
  fs: "fact sheet",
  gap: "gap note",
  inspection: "inspection",
  minutes: "minutes",
  nda: "nondisclosure agreement",
  news: "press record",
  npdes: "discharge permit",
  opc: "cost estimate",
  order: "order",
  plan: "plan",
  policy: "policy",
  project: "project record",
  resolution: "resolution",
  "response-index": "records-response index",
  sanitary: "sanitary permit",
  sos: "Secretary of State filing",
  timeline: "timeline",
  watch: "watch log",
};

/** Files whose name is a convention of this repo rather than a name. */
const STOCK_NAMES: Record<string, string> = {
  "data-centers": "Data-center research notes",
  "filename-map": "List of files received",
  "meeting-index": "Meeting index",
  README: "Dataset notes",
  vault: "Custody record",
};

const LABEL_MAX = 110;
const clip = (s: string): string =>
  s.length <= LABEL_MAX ? s : `${s.slice(0, LABEL_MAX).replace(/[\s,;:—-]+\S*$/, "")}…`;
const capital = (s: string): string => s.charAt(0).toUpperCase() + s.slice(1);
const ACRONYM = /\b(?:aedg|bosc|cercla|cra|cso|epa|ffa|fema|gis|npdes|odnr|pws|sdwa|sso|tif|tp|wwtp)\b/gi;

/** The place a path is filed under, when one of its directories is a site's slug. */
function placeIn(segments: readonly string[]): string | null {
  return SITES.find((s) => segments.includes(s.slug))?.place ?? null;
}

/** Words for a file no page here describes, made only from its own path. Exported for the test. */
export function pathWords(path: string): string {
  const segments = path.replace(/\/$/, "").split("/");
  const isDir = path.endsWith("/") || path.includes("*") || !/\.[a-z0-9]{2,7}$/i.test(path);
  if (path.includes("*")) segments.pop();
  const file = segments.pop() ?? path;
  const place = placeIn(segments);
  const where = place && !SITES.some((s) => s.place === place && s.slug === file) ? ` (${place})` : "";
  if (isDir) return `${capital(file.replace(/[-_]+/g, " "))} files${where}`;
  if (path.startsWith("src/")) return "the model code";
  const [stem, ...suffixes] = file.replace(/\.[a-z0-9]+$/i, "").split(".");
  const stock = STOCK_NAMES[stem];
  if (stock) return `${stock}${where}`;
  // A received document's own filename is its name; it is never tidied.
  if (path.startsWith(DOCUMENTS_PREFIX) && !/\.(ya?ml|md)$/.test(path)) return file;
  // `reference/subdivisions/athens.yaml`: a file named for a site is that site's part of its folder.
  const own = SITES.find((s) => s.slug === stem);
  const parent = segments.at(-1);
  if (own && parent) return `${capital(parent.replace(/[-_]+/g, " "))} (${own.place})`;
  const words = stem.replace(/[-_]+/g, " ").replace(/\b(\d{4}) (\d{2}) (\d{2})\b/g, "$1-$2-$3");
  const kinds = suffixes.map((x) => KIND_WORDS[x] ?? x.replace(/[-_]+/g, " "));
  const extra = kinds.filter((k) => !words.toLowerCase().includes(k.toLowerCase()));
  const label = [words, ...extra].join(" ").replace(ACRONYM, (a) => a.toUpperCase());
  return `${capital(label)}${where}`;
}

/** The public copy of a file with no page here. Source bytes are vaulted, not in git, so a
 *  document resolves to its collection's folder, which holds the custody record that names it.
 *  A path this checkout does not hold gets no link: a citation can name a file since moved. */
function githubHref(path: string): string | null {
  if (!/^(data|src|docs)\//.test(path)) return null;
  const at = (kind: "blob" | "tree", p: string): string | null =>
    existsSync(repoPath(p))
      ? `${GITHUB}${kind}/main/${encodeURI(p.replace(/\/$/, "")).replaceAll("#", "%23")}`
      : null;
  if (path.startsWith(DOCUMENTS_PREFIX) && !/\.(ya?ml|md)$/.test(path)) {
    return at("tree", DOCUMENTS_PREFIX + path.slice(DOCUMENTS_PREFIX.length).split("/")[0]);
  }
  if (path.includes("*")) return at("tree", path.slice(0, path.indexOf("*")).replace(/[^/]*$/, ""));
  return at(/\.[a-z0-9]{2,7}$/i.test(path) ? "blob" : "tree", path);
}

/** The repo path a feed string means. Feeds write them from the repo root, from `data/`, and (the
 *  timeline) from `data/extracted/`; a bare filename names no folder and stays as it is. */
function feedPath(raw: string): string {
  const path = raw.replace(/^(?:\.\.\/)+/, "");
  if (/^(data|src|docs)\//.test(path) || !path.includes("/")) return path;
  if (/^(extracted|documents|reference|site|research)\//.test(path)) return `data/${path}`;
  return `${EXTRACTED_PREFIX}${path}`;
}

/** One path as a reader sees it. */
export function pathPart(raw: string, slug: string = activeSite()): ReaderPart {
  const path = feedPath(raw);
  const cited = citeCorpusPath(path, slug);
  if (cited) {
    // Some records are titled by their subject alone ("Bosc"), so a short title names its group.
    const title =
      cited.kind === "record" && cited.label.length <= 24
        ? `${capital(cited.label)} (${cited.detail})`
        : cited.label;
    return { text: clip(title), href: siteHref(slug, cited.href), path };
  }
  return { text: clip(pathWords(path)), href: githubHref(path) ?? undefined, path };
}

interface LeadRef {
  slug: string;
  title: string;
}
let leadIndex: Map<string, LeadRef[]> | null = null;
/** Every open lead on every open site, by id. Built once: ids are cited across sites. */
function leads(): Map<string, LeadRef[]> {
  if (leadIndex) return leadIndex;
  leadIndex = new Map();
  for (const { slug, selectable } of SITES) {
    if (!selectable || manifestOrNull(slug) === null || !hasFeed("leads", slug)) continue;
    for (const lead of loadFeed<{ id: string; title: string }[]>("leads", slug)) {
      leadIndex.set(lead.id, [...(leadIndex.get(lead.id) ?? []), { slug, title: lead.title }]);
    }
  }
  return leadIndex;
}

/** A lead by id: this site's own first, then whichever open site carries it. */
export function leadPart(id: string, slug: string = activeSite()): ReaderPart | null {
  const found = leads().get(id);
  const lead = found?.find((l) => l.slug === slug) ?? found?.[0];
  return lead
    ? { text: withoutRefs(lead.title), href: siteHref(lead.slug, `/leads#${encodeURIComponent(id)}`) }
    : null;
}
const withoutRefs = (s: string): string =>
  splitTrackerRefs(s)
    .map((p) => p.text)
    .join("");

/** An id has a hyphen. The few that do not (`COOLING`, `DEEDS`) are words when met in prose. */
const LEAD_RE = /`?(?<![\w./-])([A-Z0-9]+(?:-[A-Z0-9]+)+)(?![\w/-]|\.[a-z])`?/g;

function proseParts(text: string, slug: string): ReaderPart[] {
  const out: ReaderPart[] = [];
  for (const piece of splitTrackerRefs(text)) {
    if (piece.issue) {
      out.push({ text: piece.text, href: `${TRACKER_URL}${piece.issue}` });
      continue;
    }
    let at = 0;
    for (const m of piece.text.matchAll(LEAD_RE)) {
      const lead = leadPart(m[1], slug);
      if (!lead) continue;
      out.push({ text: piece.text.slice(at, m.index) }, { ...lead, text: `“${lead.text}”` });
      at = m.index + m[0].length;
    }
    out.push({ text: piece.text.slice(at) });
  }
  return out.filter((p) => p.text !== "");
}

/** Cut one string of our own prose or citation into runs. See the module doc. */
export function readerParts(raw: string, slug: string = activeSite()): ReaderPart[] {
  const out: ReaderPart[] = [];
  let at = 0;
  for (const m of raw.matchAll(PATH_RE)) {
    const path = m[1] ?? m[2];
    // No path means a URL, which is printed as it is: `…/x#1451` holds a fragment, not a reference.
    const part = path === undefined ? { text: m[0] } : pathPart(path, slug);
    out.push(...proseParts(raw.slice(at, m.index), slug), part);
    at = m.index + m[0].length;
  }
  out.push(...proseParts(raw.slice(at), slug));
  return out;
}

/** `readerParts` as a plain string, for a title attribute or a heading. */
export function readerPlain(raw: string, slug?: string): string {
  return readerParts(raw, slug)
    .map((p) => p.text)
    .join("");
}

/** The same runs with nothing to click, for text that already sits inside a link. */
export function withoutLinks(parts: readonly ReaderPart[]): ReaderPart[] {
  return parts.map(({ text, path }) => ({ text, ...(path ? { path } : {}) }));
}
