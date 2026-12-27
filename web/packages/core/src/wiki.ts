/**
 * Wiki cross-linking (issue #68): resolve inline `[[wiki links]]` and compute
 * backlinks across the concepts, entities, and people feeds.
 *
 * A `[[Target]]` in a concept/profile body resolves — by normalized title, key,
 * slug, or alias — to the page for that concept, entity, or person. Unresolved
 * links render as a dotted "missing" span (a TODO marker), never a dead anchor.
 */
import { activeSite, getHypotheses, hasFeed, loadFeed } from "./bundle";
import {
  slugify,
  type ConceptItem,
  type EntityNode,
  type HypothesisAssessmentItem,
  type HypothesisItem,
  type OpenQuestionItem,
  type PersonItem,
} from "./feeds";
import { escapeHtml } from "./format";
import { splitTrackerRefs, TRACKER_URL, withoutTrackerRefs } from "./readerText";
import { withBase, withSite } from "./site";
import { TAXONOMY } from "./taxonomy";

export interface WikiTarget {
  url: string;
  label: string;
  kind: "concept" | "entity" | "person";
}

/** Normalize any label/key/slug to a comparable token. */
export function norm(s: string): string {
  return s
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim();
}

/**
 * The concept page URL for a slug — always the network-global wiki, the noun's one canonical
 * build (#1892). The per-site glossary render this used to switch to (#1567's `scoped` mode)
 * is retired; which terms *linkify* on a site is still the active site's own `concepts` feed.
 */
function conceptHref(slug: string): string {
  return `${withBase(TAXONOMY.concept.index)}${slug}/`;
}

// Keyed by `activeSite()` — a single module-level Map that isn't site-aware silently
// serves the first site's index to every other site in a multi-site build (#1567),
// bleeding e.g. Lima's concepts into a peer's pages.
const cache = new Map<string, Map<string, WikiTarget>>();

/** The resolution index: normalized name/alias/slug → its page, for the active site. */
export function wikiIndex(): Map<string, WikiTarget> {
  const key = activeSite();
  const hit = cache.get(key);
  if (hit) return hit;

  const index = new Map<string, WikiTarget>();
  const add = (names: (string | null | undefined)[], target: WikiTarget): void => {
    for (const n of names) {
      const k = n ? norm(n) : "";
      if (k && !index.has(k)) index.set(k, target);
    }
  };

  if (hasFeed("concepts")) {
    for (const c of loadFeed<ConceptItem[]>("concepts")) {
      add([c.slug, c.title, ...c.aliases], {
        url: conceptHref(c.slug),
        label: c.title,
        kind: "concept",
      });
    }
  }
  if (hasFeed("entities")) {
    for (const e of loadFeed<EntityNode[]>("entities")) {
      add([e.key, e.display, ...e.variants], {
        url: `${withBase("/wiki/entities/")}${slugify(e.key)}/`,
        label: e.display,
        kind: "entity",
      });
    }
  }
  if (hasFeed("people")) {
    for (const p of loadFeed<PersonItem[]>("people")) {
      add([p.slug, p.name, ...p.aliases], {
        url: `${withSite("/record/people/")}${p.slug}/`,
        label: p.name,
        kind: "person",
      });
    }
  }
  cache.set(key, index);
  return index;
}

/** Holds a code span's place while the other inline rules run — a private-use character. */
const CODE_SLOT = "\uE000";

/**
 * Whether a markdown link destination may become an `href`. Relative paths, fragments and
 * queries carry no scheme and pass; of the schemes, only `http(s)` and `mailto` do. Anything
 * else — `javascript:`, `data:`, `vbscript:` — is refused, because this HTML goes out through
 * `set:html` and a README or a wiki body is text someone typed, not markup someone reviewed.
 */
function safeHref(url: string): boolean {
  // A browser drops control characters from the front of a URL before it reads the scheme, so
  // `\u0001javascript:` would pass a check that only looks for letters at the start. No real
  // destination holds one; nor a code-span slot, which would put a tag inside the attribute.
  for (const ch of url) {
    const c = ch.charCodeAt(0);
    if (c <= 0x20 || c === 0x7f || ch === CODE_SLOT) return false;
  }
  const scheme = url.match(/^([a-z][a-z0-9+.-]*):/i);
  return !scheme || /^(?:https?|mailto)$/i.test(scheme[1]);
}

/** The committed corpus, as published: the same fallback `rehype-doc-links` sends a corpus link to. */
const CORPUS_SOURCE = "https://github.com/watermark-directory/the-watermark-directory/blob/main/data/";

/**
 * Where a link into the corpus tree goes, `null` when there is nowhere to send it, or the
 * destination unchanged when it is not one (#2516).
 *
 * An entity note cites its file as `../extracted/aedg/x.yaml`, a path in the repo and not in the
 * site, so published as written it 404s. Everything up to the collection root is dropped rather
 * than resolved: the notes were authored a level higher than they now sit, so their `../` count
 * is wrong. A source document's bytes are in the artifact vault and not in git, so a link to
 * one has no page on GitHub and renders as its text alone.
 */
function corpusHref(url: string): string | null {
  const m = url.match(/^(?:\.\.\/)+((documents|extracted|reference|site)\/.+)$/);
  if (!m) return url;
  return m[2] === "documents" ? null : `${CORPUS_SOURCE}${m[1]}`;
}

/**
 * Inline markdown on an already-HTML-escaped string: code spans, `[[wiki links]]`,
 * `[text](url)` links, then `**bold**` and `*italic*`. Code spans are lifted out first and
 * put back last, so their contents stay literal: resolving them to `<code>` up front is not
 * enough, since the emphasis rules that run afterwards would still match inside the tag.
 * Wiki links run before markdown links so `[[x]]` isn't mistaken for a `[x](y)`. The order is
 * load-bearing — don't reshuffle.
 *
 * A link destination may hold one level of balanced parentheses (`report_(2020).pdf`); one
 * whose scheme `safeHref` refuses renders as its text alone, with no anchor.
 */
function inlineMd(escaped: string, index: Map<string, WikiTarget>): string {
  const code: string[] = [];
  let h = escaped.replaceAll(CODE_SLOT, "").replace(/`([^`]+)`/g, (_m, inner: string) => {
    code.push(inner);
    return `${CODE_SLOT}${code.length - 1}${CODE_SLOT}`;
  });
  h = h.replace(/\[\[([^\]]+)\]\]/g, (_m, inner: string) => {
    const t = index.get(norm(inner));
    return t
      ? `<a href="${t.url}">${inner}</a>`
      : `<span class="wikilink-missing" title="unresolved wiki link">${inner}</span>`;
  });
  h = h.replace(/\[([^\]]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)/g, (_m, text: string, url: string) => {
    const href = safeHref(url) ? corpusHref(url) : null;
    return href === null ? text : `<a href="${href}">${text}</a>`;
  });
  h = h.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  h = h.replace(/\*([^*\n]+)\*/g, "<em>$1</em>");
  return h.replace(
    new RegExp(`${CODE_SLOT}(\\d+)${CODE_SLOT}`, "g"),
    (_m, i: string) => `<code>${code[Number(i)]}</code>`,
  );
}

/**
 * Inline markdown for a one-line string — escaped, then `inlineMd`, with no block wrapper.
 * For text that is markdown at its source but sits inside an element the page already owns:
 * a collection description is the first paragraph of that collection's README, and printed
 * raw it shows its `**bold**` and backticks. The index defaults to empty because such a line
 * is not a wiki body; pass `wikiIndex()` to resolve `[[links]]`.
 */
export function renderInline(text: string, index: Map<string, WikiTarget> = new Map()): string {
  return inlineMd(escapeHtml(text), index);
}

/** Markdown that is not plain prose: a code span, a wiki link, a link (its label is group 1), a URL. */
const MD_TOKEN = /`[^`]+`|\[\[[^\]]+\]\]|\[([^\]]+)\]\((?:[^()\s]|\([^()\s]*\))+\)|https?:\/\/\S+/g;

/**
 * Body prose with each tracker number as linked words, still markdown (#2521). Code, wiki links and
 * URLs are left as written; inside a link's label the words carry no link of their own.
 */
function trackerWords(text: string): string {
  const linked = (s: string): string =>
    splitTrackerRefs(s)
      .map((p) => (p.issue ? `[${p.text}](${TRACKER_URL}${p.issue})` : p.text))
      .join("");
  let out = "";
  let at = 0;
  for (const m of text.matchAll(MD_TOKEN)) {
    const token = m[1] === undefined ? m[0] : `[${withoutTrackerRefs(m[1])}]${m[0].slice(m[1].length + 2)}`;
    out += linked(text.slice(at, m.index)) + token;
    at = m.index + m[0].length;
  }
  return out + linked(text.slice(at));
}

/**
 * Render a markdown-ish body to a block of HTML — `##`–`######` headings, `- `/`* `
 * bullet lists (soft-wrapped items folded into one `<li>`), and paragraphs (soft wraps
 * collapsed to spaces) — with inline markdown via `inlineMd`. Blocks are split on blank
 * lines. Returns one HTML string for `set:html` (no per-block `<p>` wrapping — headings
 * and lists are block-level). Full markdown/MDX rendering is still #69; this covers the
 * constructs the corpus bodies actually use.
 */
export function renderBody(body: string, index = wikiIndex()): string {
  const inline = (text: string): string => inlineMd(escapeHtml(trackerWords(text)), index);
  const out: string[] = [];
  for (const block of body.split(/\n\s*\n/)) {
    const lines = block.replace(/\s+$/, "").split("\n");
    if (!lines.some((l) => l.trim())) continue;

    // Heading — `##`+ on the first line; any remaining lines fall through as a paragraph.
    const head = lines[0].match(/^\s*(#{2,6})\s+(.*)$/);
    if (head) {
      const level = Math.min(head[1].length, 4);
      out.push(`<h${level}>${inline(head[2].trim())}</h${level}>`);
      const rest = lines
        .slice(1)
        .map((l) => l.trim())
        .filter(Boolean);
      if (rest.length) out.push(`<p>${inline(rest.join(" "))}</p>`);
      continue;
    }

    // Bullet list — a `- `/`* ` line starts an item; non-bullet lines continue the prior one.
    if (/^\s*[-*]\s+/.test(lines[0])) {
      const items: string[] = [];
      for (const line of lines) {
        const m = line.match(/^\s*[-*]\s+(.*)$/);
        if (m) items.push(m[1].trim());
        else if (items.length) items[items.length - 1] += ` ${line.trim()}`;
      }
      const lis = items.map((it) => `<li>${inline(it)}</li>`).join("");
      out.push(`<ul>${lis}</ul>`);
      continue;
    }

    // Paragraph — soft wraps collapse to spaces.
    const text = lines
      .map((l) => l.trim())
      .filter(Boolean)
      .join(" ");
    out.push(`<p>${inline(text)}</p>`);
  }
  return out.join("\n");
}

/** Concepts that point at `slug` — via `related` or a `[[link]]` in their body. */
export function conceptBacklinks(slug: string): { url: string; label: string }[] {
  if (!hasFeed("concepts")) return [];
  const concepts = loadFeed<ConceptItem[]>("concepts");
  const self = concepts.find((c) => c.slug === slug);
  const names = self
    ? new Set([norm(self.slug), norm(self.title), ...self.aliases.map(norm)])
    : new Set([slug]);
  const out: { url: string; label: string }[] = [];
  for (const c of concepts) {
    if (c.slug === slug) continue;
    const viaRelated = c.related.some((r) => norm(r) === norm(slug));
    const viaBody = [...c.body.matchAll(/\[\[([^\]]+)\]\]/g)].some((m) => names.has(norm(m[1])));
    if (viaRelated || viaBody) {
      out.push({ url: conceptHref(c.slug), label: c.title });
    }
  }
  return out;
}

/** A concept that names an entity in its prose — one "Related concepts" row on an entity page. */
export interface RelatedConcept {
  slug: string;
  title: string;
  url: string;
}

/**
 * The concepts that *name* an entity — the glossary terms an entity page cross-links to (#1572).
 * The corpus concepts don't `[[link]]` to entities (entities are network-global, concept bodies
 * cite terms, not parties), so this is a prose match, not an edge lookup: a concept qualifies when
 * any of the entity's names (its display + variants, passed in) appears as a **whole normalized
 * phrase** in the concept's title/summary/body — the same specificity floor as the open-questions
 * and hypothesis backlinks (`backlinkable`), so a two-letter initialism can't match noise. Reads
 * the active site's `concepts` feed; a build without one yields none.
 */
export function relatedConcepts(names: (string | null | undefined)[]): RelatedConcept[] {
  if (!hasFeed("concepts")) return [];
  const tokens = [...new Set(names.filter((n): n is string => n != null && backlinkable(n)).map(norm))];
  if (!tokens.length) return [];
  const out: RelatedConcept[] = [];
  for (const c of loadFeed<ConceptItem[]>("concepts")) {
    const hay = ` ${norm(`${c.title} ${c.summary} ${c.body}`)} `;
    if (tokens.some((t) => hay.includes(` ${t} `))) {
      out.push({ slug: c.slug, title: c.title, url: conceptHref(c.slug) });
    }
  }
  return out;
}

/** One open question that raises a node — the backlink row on a concept/entity page (#1569). */
export interface OpenQuestionBacklink {
  id: string;
  question: string;
  origin: OpenQuestionItem["origin"];
  kind?: OpenQuestionItem["kind"];
  status?: OpenQuestionItem["status"];
  /** The `/wiki/open-questions/#…` deep link to this row on the board. */
  url: string;
}

/** The stable `#anchor` an open-question row is addressable at on the board page. */
export function openQuestionAnchor(id: string): string {
  return slugify(id);
}

/**
 * Whether a normalized name is specific enough to raise a backlink. The `open-questions` feed
 * carries plain prose, not `[[wiki links]]`, so a name is matched as a whole phrase against a
 * question's text — but a very short single token (`pH`, an initialism of two) would match noise,
 * so only multi-word names or single tokens of ≥4 chars qualify.
 */
function backlinkable(name: string): boolean {
  const n = norm(name);
  return n.length > 0 && (n.includes(" ") || n.length >= 4);
}

/**
 * Open questions whose prose (`question` + `detail`) *raises* any of these names — the reverse of
 * the `[[wiki link]]` backlink (#68), for a feed that names its subjects in prose rather than in
 * bracket syntax (#1569). Pass a node's own names (a concept's title/aliases, an entity's
 * display/variants); a name matches only as a whole normalized phrase (`ohio epa`, not a substring
 * of `ohio epated`), so the resulting backlinks stay on-topic. Reads the active site's feed, so a
 * build whose site ships no `open-questions` feed yields none — no empty backlink block.
 */
export function openQuestionBacklinks(names: (string | null | undefined)[]): OpenQuestionBacklink[] {
  if (!hasFeed("open-questions")) return [];
  const tokens = [...new Set(names.filter((n): n is string => n != null && backlinkable(n)).map(norm))];
  if (!tokens.length) return [];
  const out: OpenQuestionBacklink[] = [];
  for (const q of loadFeed<OpenQuestionItem[]>("open-questions")) {
    const hay = ` ${norm(`${q.question} ${q.detail}`)} `;
    if (tokens.some((t) => hay.includes(` ${t} `))) {
      out.push({
        id: q.id,
        question: q.question,
        origin: q.origin,
        kind: q.kind,
        status: q.status,
        url: `${withBase("/wiki/open-questions/")}#${openQuestionAnchor(q.id)}`,
      });
    }
  }
  return out;
}

// --- hypothesis nodes (`/wiki/hypotheses/*`, issue #1570, epic #1560 workstream B) ------------
// The network-global hypothesis matrix, surfaced as first-class wiki node pages cross-linked to
// the concepts, entities, and open questions each boom-origin reading bears on. Every link is
// derived from prose (the reading + its committed cells), never a hand-maintained edge list — the
// forward peer (`hypothesisRelatedNodes`) drives the "Related" rails on the hypothesis page, the
// reverse peer (`hypothesisBacklinks`) drives the "Hypotheses" backlink on a concept/entity page.

/** The wiki node-page URL for a hypothesis id ("water" | "defense" | "surveillance"). */
export function hypothesisHref(id: string): string {
  return `${withBase("/wiki/hypotheses/")}${id}/`;
}

/**
 * The name-matching haystack for a hypothesis, space-padded and normalized so a node name matches
 * only as a whole phrase. It is the hypothesis's own reading (claim + thesis + predicted evidence)
 * plus the prose of every evidence cell committed under it — the `fields` values and citation
 * notes, where the real operators and federal nexuses are actually named (an entity like a named
 * air base or shell LLC never appears in the abstract thesis, only in a cell).
 */
function hypothesisHaystack(h: HypothesisItem, cells: readonly HypothesisAssessmentItem[]): string {
  const cellText = cells
    .filter((c) => c.hypothesis === h.id)
    .map((c) => `${Object.values(c.fields).join(" ")} ${c.citations.map((ci) => ci.note ?? "").join(" ")}`)
    .join(" ");
  return ` ${norm(`${h.question ?? ""} ${h.claim} ${h.thesis} ${h.predicted_evidence.join(" ")} ${cellText}`)} `;
}

/** The committed evidence cells for the active build, or `[]` — shared by both link directions. */
function assessmentCells(): HypothesisAssessmentItem[] {
  return hasFeed("hypothesis-assessments")
    ? loadFeed<HypothesisAssessmentItem[]>("hypothesis-assessments")
    : [];
}

/** A concept/entity node a hypothesis bears on — one "Related" row on the hypothesis page. */
export interface HypothesisRelated {
  concepts: WikiTarget[];
  entities: WikiTarget[];
}

/**
 * The concept and entity nodes a hypothesis *names* — every wiki node whose title/alias appears as
 * a whole phrase in the hypothesis haystack (#1570). People fold in with entities (both are graph
 * nodes). Deduped by page URL, with the same specificity floor as the open-questions backlink so a
 * two-letter initialism can't match noise. This is the forward peer of `hypothesisBacklinks`: the
 * same match drives the "Related" rails here and the "Hypotheses" backlink on the node page.
 */
export function hypothesisRelatedNodes(
  h: HypothesisItem,
  cells: readonly HypothesisAssessmentItem[] = assessmentCells(),
): HypothesisRelated {
  const hay = hypothesisHaystack(h, cells);
  const seen = new Set<string>();
  const concepts: WikiTarget[] = [];
  const entities: WikiTarget[] = [];
  for (const [name, target] of wikiIndex()) {
    if (!backlinkable(name) || seen.has(target.url)) continue;
    if (!hay.includes(` ${name} `)) continue;
    seen.add(target.url);
    (target.kind === "concept" ? concepts : entities).push(target);
  }
  return { concepts, entities };
}

/** One hypothesis that raises a node — the backlink row on a concept/entity page (#1570). */
export interface HypothesisBacklink {
  id: string;
  number: string; // "H1" | "H2" | "H3"
  name: string;
  status: HypothesisItem["status"];
  url: string;
}

/**
 * The boom-origin hypotheses whose reading *raises* any of these names — the backlink a concept or
 * entity page shows ("the readings this node bears on"), the reverse of `hypothesisRelatedNodes`.
 * Pass a node's own names (a concept's title/aliases, an entity's display/variants); a name matches
 * only as a whole normalized phrase against the hypothesis haystack (its thesis prose plus its
 * cells' fields and citation notes). Reads the active build's `hypotheses` +
 * `hypothesis-assessments` feeds — a build without the network-global matrix yields none.
 */
export function hypothesisBacklinks(names: (string | null | undefined)[]): HypothesisBacklink[] {
  const hyps = getHypotheses();
  if (!hyps.length) return [];
  const tokens = [...new Set(names.filter((n): n is string => n != null && backlinkable(n)).map(norm))];
  if (!tokens.length) return [];
  const cells = assessmentCells();
  const out: HypothesisBacklink[] = [];
  for (const h of hyps) {
    const hay = hypothesisHaystack(h, cells);
    if (tokens.some((t) => hay.includes(` ${t} `))) {
      out.push({ id: h.id, number: h.number, name: h.name, status: h.status, url: hypothesisHref(h.id) });
    }
  }
  return out;
}
