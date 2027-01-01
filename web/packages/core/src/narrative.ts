/**
 * The narrative content collection (issue #69): the public prose under `docs/`
 * surfaced in the Astro site.
 *
 * Single-source decision: `docs/` STAYS at the repo root — it's also the legacy
 * Python SSG's input (`bosc.site.build` mirrors it) and general repo docs, so the
 * frontend reads it *as-is* (a content collection over `../docs`), never moving or
 * editing it. Cross-links are rewritten at build time by the rehype plugin
 * (`rehype-doc-links.ts`) so the source stays valid for both tiers.
 *
 * This module is the single source of truth for which docs are published, their
 * slugs/titles/sections, and the legacy→IA link map — consumed by the route, the
 * search index, AND the rehype plugin (via astro.config).
 */

export interface NarrativeDoc {
  /** Path under `docs/` (the migrated file). */
  repo: string;
  /** Slug relative to the essay or research index (lowercased repo path, no extension). */
  slug: string;
  title: string;
  kind: "essay" | "note" | "background";
  blurb: string;
}

export function narrativeSection(doc: NarrativeDoc) {
  return doc.kind === "essay" ? "docs" : "research";
}

export function narrativePath(doc: NarrativeDoc) {
  return `/${doc.kind === "essay" ? "essays" : "research"}/${doc.slug}/`;
}

export const NARRATIVE: NarrativeDoc[] = [
  {
    repo: "COURSE.md",
    slug: "course",
    title: "Research course",
    kind: "note",
    blurb: "A living outline of the investigation and its open questions.",
  },
  {
    repo: "bigger-picture.md",
    slug: "bigger-picture",
    title: "The bigger picture",
    kind: "background",
    blurb: "How Project BOSC fits into the national data center boom.",
  },
  {
    repo: "DOSSIER.md",
    slug: "dossier",
    title: "Research dossier",
    kind: "background",
    blurb: "The people, companies and land transactions behind Project BOSC.",
  },
  {
    repo: "legal/mandamus-analysis.md",
    slug: "legal/mandamus-analysis",
    title: "Mandamus analysis",
    kind: "note",
    blurb: "A review of the draft complaint seeking access to public records.",
  },
  {
    repo: "legal/proponent-analysis.md",
    slug: "legal/proponent-analysis",
    title: "Proponent analysis",
    kind: "note",
    blurb: "What four submissions to Ohio’s data center committee say in favor of development.",
  },
  {
    repo: "HYDROLOGY.md",
    slug: "hydrology",
    title: "Municipal water flows",
    kind: "background",
    blurb: "Preliminary estimates and assumptions behind the water balance dashboard.",
  },
  {
    repo: "ECONOMICS.md",
    slug: "economics",
    title: "Regional demand and public benefits",
    kind: "background",
    blurb: "Who uses cloud services in the region and what public incentives support them.",
  },
  {
    repo: "end-use-and-workloads.md",
    slug: "end-use-and-workloads",
    title: "End use and workloads",
    kind: "essay",
    blurb:
      "Google is the customer. What do public records tell us about who could use the campus and what they could run there?",
  },
  {
    repo: "defense-nexus.md",
    slug: "defense-nexus",
    title: "The defense nexus",
    kind: "essay",
    blurb:
      "A defense plant sits nearby. How much does that tell us about the campus and its potential customers?",
  },
  {
    repo: "toxics-and-the-corridor.md",
    slug: "toxics-and-the-corridor",
    title: "Toxics and the corridor",
    kind: "essay",
    blurb:
      "At low flow, treated wastewater makes up 93% of the river. What would another discharge mean downstream?",
  },
  {
    repo: "the-load-and-the-grid.md",
    slug: "the-load-and-the-grid",
    title: "The load and the grid",
    kind: "essay",
    blurb: "How much electricity could the campus draw, and who would pay to supply it?",
  },
  {
    repo: "the-economic-ledger.md",
    slug: "the-economic-ledger",
    title: "The economic ledger",
    kind: "essay",
    blurb:
      "What could the tax deal cost over 15 years? The answer depends on figures the public record leaves out.",
  },
];

/** Repo paths (under docs/) of the migrated docs, e.g. "docs/DOSSIER.md". */
export const MIGRATED: Set<string> = new Set(NARRATIVE.map((d) => `docs/${d.repo}`));

/** slug for a migrated repo path: "docs/DOSSIER.md" → "dossier". */
export function slugForRepoPath(repoPath: string): string {
  return repoPath
    .replace(/^docs\//, "")
    .replace(/\.md$/, "")
    .toLowerCase();
}

/**
 * Legacy generated-page targets (repo-root-relative, as the docs link to the old
 * `web/` layout) → their new-IA routes. Used by the rehype link rewriter.
 */
// Values are site-relative WITHOUT the /network/lima prefix — the rehype-doc-links plugin prepends
// the Lima base (`/network/lima`, #307 PR 2) at build time, so prefixing here would double it.
// Exception: network-global routes (`/wiki/…`) live at the site root and are NOT base-prefixed
// (the plugin's GLOBAL_ROUTE guard passes them through), so they stay correct here too.
export const LINK_MAP: Record<string, string> = {
  "entities.md": "/wiki/entities/",
  "timeline.md": "/timeline",
  "meetings.md": "/record/legal",
  "people/index.md": "/record/people/",
  "places/index.md": "/record/people/",
  "documents/index.md": "/record/documents/",
  "exhibits.md": "/record/exhibits",
  "records/index.md": "/record/records/",
  "records/opc.md": "/record/records/opc/",
  "candidates.md": "/wiki/",
  "gis-map.md": "/environment/map",
  "economics-baseline.md": "/research/economics/",
  // The legacy "notebooks" page is superseded by the native OPC scenario explorer (the
  // marimo POC was retired — see docs/marimo-integration-investigation.md). Base-relative.
  "notebooks.md": "/reports/opc-scenario",
};

export const bySlug = new Map(NARRATIVE.map((d) => [d.slug, d]));
