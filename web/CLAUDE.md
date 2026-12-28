# CLAUDE.md — `web/`

The presentation tier. Loaded when you work under `web/`; moved here from the root
`CLAUDE.md`, which keeps the rules that hold repo-wide (never commit a bundle, don't edit
`docs/**` to fix cross-links). `web/README.md` is the long-form architecture.

## Two tiers, the workspace, the network

The **public site** is built in two tiers. The Python data tier (`src/watermark/site/`)
emits a typed **content bundle** — JSON feeds + a manifest with a `CONTRACT_VERSION`,
Pydantic models in `watermark.site.feeds`, written by `watermark export`. The presentation tier lives
in **`web/`**: an Astro + MDX static site that reads that bundle at build time
(Epic #54). It's pure Node (pnpm) and its gate builds against the **offline bundles** under
`web/sites/<slug>/` — a lean export of every registered site, **generated and git-ignored**
(`watermark export --offline --all`; `mise run //web:check` rebuilds them first, a few seconds
for the network). **Never commit a bundle**: they were committed while an export took minutes,
and a committed build artifact is recomputed by nothing — the drift gate, the weekly re-export
bot and a re-export in three of every four commits all existed to chase it. Production never
read that tree (`pages.yml` exports fresh). See `web/sites/README.md`. deck.gl map/graph
visualizations are the only React islands. **`web/` is a pnpm workspace of focused packages, not one flat
package** (Epic #1549): the Astro app is **`@watermark/site`** (`web/` itself —
pages, layouts, residual components, plugins, config, middleware, content), depending on
**`@watermark/core`** (`web/packages/core` — DOM-free domain logic: feeds, catalog, sites,
nav, readiness, evidence, dilution, storyCompile, …), **`@watermark/charts`**
(`web/packages/charts` — the SVG chart geometry `charts.ts`), **`@watermark/viz`**
(`web/packages/viz` — the deck.gl/MapLibre React island cluster), and **`@watermark/functions`**
(`web/functions` — the Pages Functions; stays physically at the project root so Cloudflare
discovers them). Dependency order `core → {functions, charts, viz} → site`; the `@fn/*`
alias is retired (workspace packages resolve via `node_modules`) and the surviving `~/*`
is **site-internal only** (`web/src/*`). Each package owns its `tsconfig.json`; one
shared-root `web/vitest.config.ts` scopes each package's tests via `projects` (site / core /
charts / viz / functions — the Functions tests live under `web/functions/_test`). The
frontend is structured as **the BOSC network** (Epic #308):
one build hosting a network of watershed-point sites — every site lives at
**`/network/<slug>`** (Lima, the live reference build, at `/network/lima`; it was `/bosc`, then
`/network/american-sugar-creek-allen-co`, both 301'd) so sites are clean siblings, with
cross-cutting pages (about, wiki, ask, search, the `/network/*` hub) global at the root
and a topbar switcher (`@watermark/core`'s `sites.ts`) between them. Charts are a hand-rolled SVG
library (`@watermark/charts` + `web/src/components/charts/`) — indigo encodes data, the evidence
palette only encodes evidence. The legacy Python SSG was retired at the parity cutover —
the Astro `web/` is now the sole presentation tier. Production is
**Cloudflare Pages** (`.github/workflows/pages.yml` + `web/wrangler.toml`,
where the `web/functions/api/*` Pages Functions — `/api/submit`, `/api/ask` —
also deploy), **not** GitHub Pages: that deploy was never flipped and Cloudflare
supersedes it. See
`web/README.md` for the architecture; **don't edit `docs/**` to fix the new
site's cross-links** — they're rewritten at build time (`@watermark/core`'s `rehype-doc-links.ts`,
base-aware: Lima routes get the `/bosc` prefix, network-global ones don't), keeping the
`docs/**` source canonical. After a base/`LINK_MAP` change, clear
`node_modules/.astro` (Astro caches markdown rehype output there).

## Links in authored prose

In a study note, link a sibling chapter as `./<chapter-id>`: `rehype-study-links.ts` resolves it
to the chapter's route, and an id that is not in `STUDY_CHAPTERS` **fails `astro build`** (#2516).
Everywhere else write a root-relative href. A page is served with a trailing slash, so a relative
one resolves inside the page it sits on; `check:links` follows them and fails on a dead one.

## Words a reader can follow

Residents are the main audience, so project shorthand is never a label on a page (#2521). Print
a feed string of our own prose or citation through `ReaderText.astro`: a file path becomes the
document's title, a lead id the lead's title, a tracker number words, and **each still links to
what it named**. `@watermark/core/readerParts` holds the rules; `rehype-reader-text` applies the
tracker half to the essays and dataset READMEs at build. Transcribed text is the source's own and
goes through neither. On its first mention on a page the 7Q10 is `LowFlowTerm.astro`, and after
that "drought low flow (7Q10)". `check:reader-text` reads `dist/` and fails on a tracker number or
a lead id in our prose, and on a raw path on the record hub, the leads board or the gap inventory.

## Readiness on the frontend

The readiness block is computed in Python at every `watermark export`; the domain model is
in `src/watermark/site/CLAUDE.md`.

The frontend (`web/packages/core/src/readiness.ts`) is a **thin reader** of the block: primary
sections gate on their parent domain, leaf facets add a feed/registry check so an active domain
never opens an empty page, and it surfaces a needs/leads board for the locked ones.
`is_reference_site` survives **only** for the **network-global-host role** (routed-hydrograph,
the hypothesis matrix, the catalog, concepts, the `docs/` long-form) — it is **not** a readiness
backdoor: Lima renders as available because its manifest says every domain is `live`. Chrome is
**two-tier by the current path** — site-level tabs when standing on a site (locked tabs render
non-navigable), network tabs otherwise; a non-`selectable` site gets registry-only locked tabs.

## The site home's key findings

Every open site's home mounts `HomeFindings.astro` (#2522): one block per row of the `facility`
feed, then one for the place. `web/packages/core/src/homeFindings.ts` composes it from feeds that
already ship, and **lifts each figure and its tag from the chapter that publishes it**. Never
compute a figure there, and never add one up across facilities. A new `FacilityKind` reports its
name, stage and operator until its figures are declared in `facilityFigures`. A second live
data center links to its own study at `/study/f/<facility-key>/` (#1837), one page with a chapter
per anchor. That page renders the chapter model only: **never mount a bespoke chapter section
there**, because those read site-level feeds that describe the primary campus.
