# CLAUDE.md — guidance for agents working in this repo

Project BOSC is an **agentic research platform** that deconstructs public-records
source documents (degraded scans, OCR PDFs) into reviewed structured data and
runs Claude-driven analysis over it. Spun out from Periplus.

## Architecture

Three-stage pipeline under `src/watermark/pipeline/`: **ingest → extract → analyze**.
The `src/watermark/agent/` layer wraps the Claude Agent SDK and exposes in-process
tools so the agent inspects real data. Entry point is the `watermark` Typer CLI
(the `src/watermark/cli/` package). **`watermark` is the only installed command**
(`[project.scripts]`); docs invoke `watermark <cmd>`. `BOSC`/`bosc` is the project
codename and survives only as vocabulary — the platform name, the `/bosc` Lima
site re-root, the `bosc` GitHub repo, and `bosc-`-prefixed Lima filenames — never
as an executable.

A second subsystem, `src/watermark/hydrology/`, runs water-balance / stormwater models
of the Lima municipal loop. `src/watermark/hydrology/connectors/` pulls **live public
data** (USGS NWIS, NOAA Atlas-14, EPA ECHO) through `_cache.cached_get` — on-disk
cache + TTL + offline/committed-fixture fallback, so tests never hit the network.
A new connector is a pure sync `fn(..., settings) -> pydantic` in that dir, with a
committed fixture under `tests/fixtures/hydrology/<connector>/`. External-data
pulls land as committed reference datasets under `data/reference/<source>/` and
are regenerable via a `watermark` subcommand (e.g. `watermark npdes` → the EPA ECHO Maumee
NPDES inventory; columns are selected by ECHO **ObjectName**, never by index). A regenerated
dataset is **never** hand-edited — the next pull reverts it. A reviewed, document-cited
correction goes in a committed **overlay** the connector merges on every pull
(`echo_curation.py` / `data/reference/echo/curation/`, #1698), and a correction that stops
reconciling against upstream **refuses the write** instead of overriding it silently.

The **public site** is built in two tiers. The Python data tier (`src/watermark/site/`)
emits a typed **content bundle** — JSON feeds + a manifest with a `CONTRACT_VERSION`,
Pydantic models in `watermark.site.feeds`, written by `watermark export`. The presentation
tier is **`web/`**: an Astro + MDX pnpm workspace that reads that bundle at build time and
hosts **the BOSC network**, every site at **`/network/<slug>`**. Its architecture, package
split, offline bundles and deploy are in **`web/CLAUDE.md`** (loaded when you work under
`web/`) and `web/README.md`. Three rules hold from anywhere in the repo:

- **Never commit a bundle.** The offline bundles under `web/sites/<slug>/` are generated and
  git-ignored (`watermark export --offline --all`; `mise run //web:check` rebuilds them first).
- **Don't edit `docs/**` to fix the new site's cross-links** — they're rewritten at build
  time (`@watermark/core`'s `rehype-doc-links.ts`), keeping the `docs/**` source canonical.
- Production is **Cloudflare Pages** (`.github/workflows/pages.yml` + `web/wrangler.toml`),
  **not** GitHub Pages.

The **investigative-method layer** is the methodology the platform's analysis and
prose are held to: `.claude/skills/` carries six abstract, agent-discoverable
skills (evidentiary-discipline is the spine; the rest defer to it), and
`docs/investigative-method/` carries the candidate agent system prompt plus the
`ENRICHMENT.md` that binds those skills to this repo's artifacts (the `[verified]`/
`[inference]`/`[reference]`/`[open]` tag vocabulary, the `EntityGraph`,
`ProvenancedValue`, `docs/legal/`, the corpus audit). The skills are usable by
repo-working agents now. How the in-app `watermark.agent` research agent loads them, and how
the yidam corpus mirror and its vector index are served to it, is in
`src/watermark/agent/CLAUDE.md`.

**The yidam split — projection is ours, reports are upstream's.** BOSC is a *non-vendoring*
derived repo: no `yidam/` · `sadhana/` · `samudaya/` overlay, no vendored prelude. It owns the
**projection** (`watermark.site.corpus_mirror` — sites, leads, hypotheses, the claim vocabulary;
pure Python, so `watermark export` still runs offline with no Rust). It does **not** own the four
corpus **reports** over that mirror (`graph-check` · `lint` · `corpus-index` · `open-questions`) —
those come from the real `yidam` binary via `watermark.site.yidam_cli`, which parses
`--format json` (the RFC-0016 Phase 0 envelope: `format_version`, a `yidam` build block, and a
per-violation `in_baseline` flag). **Never re-implement a yidam report in Python.** BOSC did,
for the sound reason that the binary once required the whole native ML stack; RFC-0003's default
build retired that (no protoc, no lancedb, ~1 min to compile) and the replica was deleted
because it had silently drifted: over the same mirror the replica reported 20 open
questions where the binary saw 2, and nothing could detect the gap.

The operating detail loads where it is used. These rules hold everywhere:

- **Never bless on advice, and never bless a leftover.** `lint` gates against
  `.yidam/lint-baseline.yml`; re-bless deliberately (`yidam lint --bless`), on a measurement
  of this repo's mirror, and review the diff. A leftover in-repo workdir (`.yidam/peers/`)
  poisons Lima's own `lint`: delete the directory, never bless it into the baseline.
- **Do not "fix" the baselined `broken-prose-link` findings.** Five are LINK_MAP pages that
  `rehype-doc-links.ts` rewrites at build time, and 15 sit in `docs/reference/periplus/`, a
  frozen, unmodified import that must not be edited to satisfy a linter.
- **Never "fix" a graph-export divergence by changing the expectation** (#2053): the
  `graph_exports.py` renderers must agree with the binary, or the difference must be a
  deliberate, recorded decision.
- **`[build] features` in `.yidam.toml` is load-bearing.** Its absence makes the RDF
  conformance check skip silently, so it stays written even where it looks redundant.
- **`corpus_peers.KNOWN_UNSOURCED` ratchets both ways**: closing a gap means deleting its entry.
- **BOSC declines `yidam vault materialize`.** The filename is evidence: `watermark documents
  hydrate` places files under their as-received names and refuses to overwrite a divergence.
- **MCP tool names, descriptions and schemas come from the vendored contract file**
  (`src/watermark/agent/mcp_contract.json`), never hand-written.
- **Declare every relationship the projection CAN author** in `corpus_mirror.ONTOLOGY`, and
  leave `rests-on` undeclared in every `<class>.ont.yml`.

Where the rest lives:

- Install, run, re-pin, the lint baseline, `corpus-peers`, and the mirror's class contract,
  catalog, record class and graph exports: `src/watermark/site/CLAUDE.md`. **Read it before
  touching `.yidam.toml`, `.yidam/`, or a failing `corpus` CI job.**
- The artifact vault: `src/watermark/documents/CLAUDE.md`.
- The MCP tool contract: `src/watermark/agent/CLAUDE.md`.

## Conventions

- **Tooling & CI (full task reference + CI rationale: [DEVELOPMENT.md](DEVELOPMENT.md)):**
  mise manages the toolchain (Python 3.11, uv, ruff, mypy `strict`, pytest, node 24;
  `Brewfile` fallback) as a **monorepo** — backend tasks at the repo root, `web/` tasks
  namespaced `//web:*`, and a bare task name runs the project you're standing in.
  **`mise run check` is the gate to run before declaring done** (`mise run //web:check` for
  `web/` changes; `mise run ci` for both). `markdown` (`pnpm exec markdownlint-cli2`) is a
  **separate required CI check** on any `.md` edit — run it locally (common failures
  `MD032` missing-blank-before-list, `MD012` consecutive-blanks; config + excludes in
  `.markdownlint-cli2.yaml`). That root config **ignores `web/**`** — the Astro tree has its
  own config + task (`web/.markdownlint-cli2.yaml`, `mise run //web:markdown`, also folded
  into `//web:check` and the CI `markdown` job), so a `web/**/*.md` edit is linted there, not
  by the root run. Same rules; `.mdx` is linted by neither (Biome + `astro check` own it).
  CI (`.github/workflows/ci.yml`) gates its two halves at the
  **job** level via a `changes` job, **not** a trigger-level `paths:` filter — a skipped
  job reports success and satisfies the required `check`, whereas a path-filtered-away
  workflow leaves it stuck "pending". **Don't add a top-level `paths:` to `ci.yml`.**
- **Python 3.11+**, `from __future__ import annotations` at the top of modules.
- **Config:** never read `os.environ` directly — go through `watermark.config.get_settings()`.
  Settings are `WATERMARK_`-prefixed; the model default is `claude-opus-4-8`, bulk
  extraction uses `claude-sonnet-4-6`.
- **Site axis (the BOSC network):** the platform hosts a network of watershed-point
  sites (Lima today; Fort Wayne/Defiance/… queued — #323/#308). Per-site values are
  **not** baked in: they live on a `SiteProfile` in `watermark.sites` (the Python peer of
  `web/packages/core/src/sites.ts`), selected by `WATERMARK_SITE` (`Settings.site`, default
  `lima`) or the global `watermark --site <slug>` flag. `Settings` fills the per-site config
  knobs (`PROFILE_SETTINGS_FIELDS`: `nwis_sites`, `rsei_fips`, `eia861_utility_number`,
  the GIS URLs, …) from the active profile unless a knob is set explicitly (env/`.env`/
  kwarg still win); deeper hydrology/grid/rsei constants read `watermark.sites.active_profile(settings)`.
  **Add a site by registering a profile in `watermark.sites.SITES`; never re-hardcode a
  Lima/Allen-County value.** Profile `*_relpath`s are relative to `settings.data_dir`,
  and `bosc-`-prefixed reference/extracted filenames are Lima-specific by convention — a
  new site supplies its own paths. (The `--site` callback writes `WATERMARK_SITE` to the env
  before the first `get_settings()`; that's the one sanctioned `os.environ` write.)
  **A site's facility is not always a data center** (#1664, #2418): `SiteFacility.kind` also
  admits a `federal_installation` and a `paper_mill`, and a facility's lifecycle can end
  (`withdrawn`, `rejected`, `decommissioned`). Anything that models a campus reads the narrower
  `SiteProfile.campus` (frontend: `campusToSize` in `@watermark/core`'s `facility.ts`), never
  `.facility` or the primary `facility` row directly. A stage is set on what an instrument says,
  and a kind or a facility is added on an instrument and named in its words; a register row, an
  announcement or a press report adds neither. The kinds, the lifecycle and the enclave data
  path are in `src/watermark/sites/CLAUDE.md`.
  Onboard a registered site with `watermark onboard <slug>` (`watermark.onboard`; runbook
  `docs/onboarding.md`): it scaffolds the per-site data dirs, runs the portable reach
  connectors (per-site point outputs are slug-scoped so Lima is never clobbered; basin-level
  outputs stay shared), and prints a **blocking review checklist** — promotion to
  `live`/`selectable` in `data/sites.yaml` (then `watermark sites sync`) stays a manual,
  parity-gated edit.
  **Registered ≠ selectable, and a thin peer is still engageable** (#781/#782): a non-reference
  `/network/<site>` page **degrades, doesn't break**. Readiness is **domain activation, not
  Lima-shape-matching** (#1220), computed in Python at every `watermark export`
  (`watermark.site.readiness`), and `is_reference_site` is **not** a readiness backdoor. So
  **never fake a value to make a partial site look complete** — let it lock and ask for the
  source. The domains and the tier are in `src/watermark/site/CLAUDE.md`; the frontend reader
  and the two-tier chrome are in `web/CLAUDE.md`.
- **Models:** structured extractions are validated with the Pydantic models in
  `watermark.models`. Scan transcriptions may be **approximate**, written `~12345`
  in YAML; `ApproxInt`/`_coerce_number` handle that — preserve the marker in
  source data, don't silently drop it.
- **YAML reads:** `watermark.yamlio.safe_load`, never `yaml.safe_load` (ruff `TID251`) —
  same safe loader on libyaml, ~8× faster, and parsing dominated every export before it.
  Writers stay on `yaml.safe_dump`/the custom dumpers: output bytes are committed.
- **Heavy imports stay inside the function that needs them** (torch, sentence-transformers):
  a module-level one on the CLI's import path costs every `watermark` command ~5 s.

## Data discipline (important)

- `data/documents/**` is raw, immutable, and **held in a yidam artifact vault, not in git**
  (#2147). Nothing under it that matches `VAULTED_SUFFIXES` is tracked or committed: the bytes are
  content-addressed in R2 and the repository holds the *record* of them in
  `data/*/*/vault.yaml`. `watermark documents hydrate` fills a working tree; `git lfs pull` does
  nothing here any more.
  ⚠️ **A new source type goes in the collection manifest, not in LFS tracking.** A new *extension*
  goes in `watermark.documents.vault.VAULTED_SUFFIXES`; a source **carrying no extension at all**
  (three do — a received name is never "fixed") goes in `VAULTED_EXTENSIONLESS` by its exact
  basename. Either way: edit the constant, regenerate the `.gitignore` block, then
  `watermark documents manifest` — **in that order**, because a name the ignore block does not cover
  gets **committed as a source byte no manifest records**, which is the one state the vault exists to
  make impossible. `watermark documents manifest --check` catches it wherever the bytes are, and
  `test_the_gitignore_block_matches_the_vaulted_set` fails if the constants and the block disagree.
  **Publication is by default** (2026-12-17): every document is served by the portal and the web
  MCP corpus *except* a **new** one in which the citizen-PII screen found PII or could not read a
  page. So after `manifest`, run **`watermark documents pii-screen`** (bytes hydrated), then
  `watermark passages` and `watermark export`. A document with no `data/site/pii-screen.yaml`
  entry at its current sha256 is unscreened and **stays private**; `pii-screen --check` gates it.
  Never `--baseline` a new document: that flag was the one-time cutover. See
  `data/site/published-documents.README.md`.
  The `history/` sub-tree is for secondary/reference sources (public-domain books,
  surveys) and nests **by site** (`history/allen-oh/`, `history/allen-in/`, …) so
  books for different watershed points don't collide. All claims from `history/`
  sources are tagged `[reference]`, never `[verified]`.
  Two derived things are admitted to that tree, each in a sibling of its source directory.
  A directory named `<dir>-redacted/` holds the **redacted public copies** declared in
  `data/site/redactions.yaml` (`watermark documents redact`): the entry keeps its source off the
  public site, and a copy is never cited as the record.
  A directory named `<dir>-text/` is the other (#1757): committed
  **text sidecars** for the legacy binaries (`.doc/.dot/.xls/.rtf`) in its `<dir>/` sibling,
  which have no in-process reader and would otherwise be unsearchable. They mirror the source
  layout, keep the source's full name plus `.txt`, and are pinned to their source's sha256 by a
  `text-sidecars.yaml` manifest — `watermark text-sidecars <dir>` regenerates, `--check` reports
  drift. **Never hand-edit one** (the next run reverts it) and **never cite one**: the sidecar is
  a reading aid, the source is the record. Everything else (`.txt/.htm/.docx/.xlsx`) is read in
  process by `watermark.documents.office`; no sidecar exists for a format that can be read.
- `data/extracted/**` is the committed, reviewed artifact and what tests run on.
  **Reviewed is not final** (#2469): an extraction may be re-run under a newer model, as its
  own change whose diff against the reviewed file is what gets reviewed. Every new extraction
  records its `producer` (model id + run date) and is refused at the write without one; the
  270 that predate the field are listed in `data/producer-unrecorded.yaml`, which only
  shrinks. **Never backfill a producer** from memory or from the configured default. The rule
  and its two triggers are in `src/watermark/pipeline/CLAUDE.md`.
- `data/reference/**` is committed **authoritative data from outside sources**
  (EPA ECHO, USGS/NOAA, parcels). Each folder carries a `README.md` naming its
  source and gaps; raw API responses stay cached under `data/cache/` (git-ignored)
  so the committed CSV/YAML is regenerable.
- When transcribing figures: dollar totals/subtotals are high-confidence; mark
  uncertain quantities `~`. **Never fabricate line items or sources.** Prefer
  omission over invention. Cite source page/file.
- **A commitments ledger restates a register; it is never a second reading** (#2421).
  `data/extracted/<slug>/commitments.yaml` holds each promise in a site's incentive register as
  one row (party, quantity, unit, period, tag), beside the later records that bear on it. It is
  hand-authored and reviewed like the register, and `watermark.commitments.load_ledger`
  **refuses** it when a row names a term the register does not carry, rests a commitment on a
  term the register does not tag `[verified]`, or states a figure the term does not print. So
  correct a figure in the register first. The models hold the rest: a **commitment** is
  `[verified]` with a page, anything else is a **claim**; a comparison is `matched` only when
  unit, geography and period all match, `inference` when a later record bears on it and one
  does not, and `open` (with the holder named) when no later record is held. **No field
  carries a verdict.** A row records a difference; whether it breaks a covenant is the
  instrument's own question. What the corpus holds of the instrument (`held`) is read from the
  register at load, never restated. Fort Wayne's was the first, and Lima's is now committed
  beside it. It is **published** as the `commitments` bundle feed (`watermark.site.commitments`,
  contract 2.26.0) and read by `/network/<site>/record/commitments`, a record facet that opens
  only where a ledger is committed (`readiness.ts`'s `FACETS_NOT_ON_REFERENCE` is now empty).
  The page shows every row with its standing and derives nothing. It prints the feed's figures
  and never computes one.
- **Chain of custody — the corpus is litigation evidence.** Never alter a source
  byte under `data/documents/**`, and don't rename or "fix" malformed/typo'd
  source filenames in place: keep the as-received name and record the canonical
  name + a **content-verified** date (text layer or OCR, *not* the filename or
  outside knowledge) in a non-destructive alias manifest — see
  `data/extracted/commissioners/minutes/filename-map.yaml`. Removing a source
  file is only OK when it's a checksum-verified byte-identical duplicate — e.g. the
  commissioners' meeting record is now connector-sourced under
  `data/documents/commissioners/meetings/`, the legacy `minutes/raw/` tree retired
  under exactly this rule (`data/extracted/commissioners/meetings/cutover-reconciliation.yaml`).
  Captured
  third-party web evidence may embed secrets/tokens — that's evidence, not a leak
  to redact. The standing completeness audit is
  `data/extracted/legal/corpus-completeness-audit.md`.

## What "extract" must achieve

The reference target is `data/extracted/aedg/roundabouts.*.opc.yaml`: the six Tetra
Tech OPC estimates at 0-based PDF pages **317 (summary), 318-327 (detail)** of
`data/documents/aedg/PRR-01-bundle.ocr.pdf` (printed sheets `pdf_page` 318-328).
The extracted tree **mirrors `data/documents/` by collection** — an artifact lands
under the same first-level collection as its source (`recorder/`, `oepa/`, `aedg/`).
When the source is filed under a **site** subdirectory of that collection
(`oepa/van-wert/`), the extraction must keep it: `<collection>/<slug>/` *is* the site
attribution the corpus scope reads (#1405 — `watermark.sites._eponymous_prefixes`), so
an extraction shelved flat lands in Lima's reference record instead of its own site's,
and that site's record domain can never rise from permit ingest. Other sub-nesting
(`permits/bistrozzi-permits/` → `permits/`) carries no such meaning and need not mirror.
Ohio SOS business filings shelve under **`sos/<slug>/`** (#1952, `data/documents/sos/README.md`)
for the same reason. The three `permits/bistrozzi-permits/sos-*.pdf` are legacy placement,
left in place on chain-of-custody grounds, not a precedent. One of them, Tilted Gate LLC's, is
Portsmouth's campus holder: its extraction is read as Portsmouth's record by an exact-path
`corpus_relpaths` entry, which is how a legacy shelf is corrected without moving a byte.

The extract stage (`watermark.pipeline.extract`) is a hybrid, profile-driven read; its
mechanics are in `src/watermark/pipeline/CLAUDE.md`. Two rules hold for any extraction work.
The OCR text layer is badly garbled (e.g. `$109,307.69` → `$108.307.89`), so **never trust
its digits — figures come from the image.** And the entrypoint is not tied to one contractor:
**add a contractor by registering a `Profile`; don't add fixed section fields.**
