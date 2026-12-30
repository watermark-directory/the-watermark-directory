# Development

## Toolchain

Managed by [mise](https://mise.jdx.dev/) (Python 3.11, uv, node 24, git-lfs).
`brew bundle` is the fallback (`Brewfile` lists the same tools).

```bash
mise install          # provision pinned tools
mise run setup        # uv sync --extra dev + git lfs install
cp .env.example .env  # set ANTHROPIC_API_KEY (+ WATERMARK_SITE if needed)
```

The repo is a **mise monorepo**: the backend (repo root) and `web/` each
have their own task set. A bare task name runs the project you are standing in;
`//web:<task>` targets the web project from anywhere.

## Task reference

### Backend

```bash
mise run check    # gate: ruff + format-check + markdown + mypy strict + pytest
mise run test     # pytest only
mise run lint     # ruff check
mise run types    # mypy
mise run fmt      # ruff format (auto-fix)
mise run export   # run watermark export → data/site/bundle/
mise run dev -- … # run the watermark CLI
```

`watermark export --offline --all` writes the **offline bundles** — a lean export of every
registered site into the git-ignored `web/sites/<slug>/` tree the web gate reads. It sweeps in
parallel — one process per site, `--jobs/-j` to change it (`0` = one per core capped at 8, the
default; `1` = serial, which is the one to use under a profiler) — and takes a few seconds for
the whole network. Results print in slug order either way. The tree is a build artifact: never
commit it (`tests/test_offline_bundle.py` fails if one is tracked).

**Read YAML through `watermark.yamlio.safe_load`, never `yaml.safe_load`.** It is the
same safe loader backed by libyaml, about 8× faster, and parsing was 46 s of a 50 s Lima
export before the switch. Ruff's `TID251` enforces it in `src/`; `tests/test_dev_loop_speed.py`
guards it, along with the rule that importing `watermark.cli` must not load torch (import
a heavy dependency inside the function that needs it, or every command pays for it).

### Frontend (Astro)

```bash
mise run //web:check      # gate: Biome + Markdown + astro check + vitest + build + links (~25 s; steps run concurrently)
mise run //web:dev        # astro dev server  → http://localhost:4321
mise run //web:test       # vitest only
mise run //web:lint       # biome ci
mise run //web:markdown   # markdownlint over web/**/*.md (web/.markdownlint-cli2.yaml)
mise run //web:fmt        # biome format (auto-fix) + markdownlint --fix
mise run //web:build      # static build  → web/dist/
mise run //web:dev:stack  # wrangler + mocked externals (Pages Functions)
```

### Whole-repo

```bash
mise run ci           # runs both check gates
mise tasks --all      # list every task
```

### Data tasks

```bash
mise run oepa-permit <permit_id> <site>   # fetch → ingest → extract → catalog sync
```

After adding or editing an extraction, sync the data catalog (see
[CONTRIBUTING.md → Adding extractions](CONTRIBUTING.md#adding-extractions)):

```bash
watermark catalog reconcile      # refresh _observed.yaml
watermark catalog audit --apply  # apply inferred fields
watermark catalog check          # gate — must pass before committing
```

### The floor pull — unattended, into a pull request

```bash
watermark catalog floor --dry-run          # what would be pulled, for every site
watermark catalog floor --site sidney      # pull one site's floor now
watermark catalog floor                    # pull every site's
```

The floor is the four datasets keyed only by a site's county, state or utility number
(`readiness.BACKDROP_FLOOR_FEEDS`): the economics baseline, consumer energy, the grid profile
and the toxics inventory. They carry no curation and no overlay, so they are the ones safe to
regenerate with nobody watching. [`floor-refresh.yml`](.github/workflows/floor-refresh.yml)
runs the command on the 2nd of each month and opens a pull request with whatever changed
(#2420). It never pushes to `main`.

- **By the clock.** A dataset is pulled when the catalog says it is overdue, undated, or was
  never pulled for that site. `--force` ignores the clock.
- **A missing key is a skip, said out loud.** The economics baseline without
  `WATERMARK_CENSUS_API_KEY` does not fail; it carries old figures forward and marks them
  possibly stale. So a dataset whose key is absent is not run, and the report names it. The
  workflow reads `WATERMARK_CENSUS_API_KEY` and `WATERMARK_EIA_API_KEY` from repository
  secrets of the same names.
- **A failure is loud.** Every site is attempted, the report lists each failure, and the
  command exits 1. The workflow opens its pull request with what succeeded and then fails. A
  pull that failed partway can have written some of its files, so the report sends the reader
  to the diff for those datasets.
- **Always from the default branch.** The workflow checks out the default branch even when a
  manual run is started from another one, and refuses any change outside `data/reference/`
  and the catalog snapshot, completeness report and check dates.
- **Check dates.** The workflow passes `--record-checks` to record each successful connector
  run in `data/catalog/_checks.json` by site and dataset (UTC). Review a date-only PR even
  when data is identical. Skips and failures preserve prior dates. A check can use cached
  or pinned inputs, so it leaves `last_refreshed` and freshness calculations alone.

### Staleness — a report, never a gate

```bash
watermark corpus staleness          # which registers/watches have aged out of their cadence
watermark corpus staleness --json       # the same reduction, machine-readable
watermark corpus staleness --markdown   # the same reduction, as an issue body
watermark corpus staleness -v           # include the current subjects
```

Once its arguments validate it exits 0 whatever it finds, on the `mise run yidam-vendor-status`
precedent: the answer to "this register is 86 days old" is a human deciding whether the world
moved, not a failed build. Nothing in `ci.yml` consumes it and nothing should. (A bad `--kind`
still fails the way any Typer misuse does — that is an invocation error, not a finding.)

**It runs on a timer** (#2420). [`staleness-report.yml`](.github/workflows/staleness-report.yml)
runs `--markdown` every Monday and rewrites one tracking issue, "Staleness report: what is
overdue", with the result. It is its own workflow and adds no required check. An edited issue
body notifies nobody, so the job also comments on the issue when something is overdue that was
not on the previous run; that comment is how a person hears about it.

It also lists the **catalog datasets on a schedule** that are overdue or carry no date, read
through the catalog's own rule (`clock_standing`) and never re-derived.

It measures every data-center register and standing watch on **three independently authored
axes** — the date the file claims for itself, the last commit touching its path (`git log %aI`,
author date, because a rebase rewrites committer dates), and a cadence declared somewhere else
again (the catalog entry for a register, a dated trigger for a watch). That independence is the
point: a check that parsed a register's own `Status **as of …**` line and compared it to nothing
would only confirm the file says what it says (the #2069 lesson).

Four standings, and **nothing unknowable is reported as fresh**:

- `overdue` — a cadence exists and the subject is past it.
- `current` — a cadence exists and the subject is within it.
- `uncheckable` — the declared cadence is `on-demand` or `static`. Reported in its own section
  with a count, because a cadence that can never be overdue is a finding, not a pass.
- `unknown` — everything absent or unreadable: no catalog entry, a prose date the regex cannot
  read, a cadence written in English, a watch with no top-level dated trigger. Never `current`.

Two things it deliberately refuses to do. A **slug-scoped template** catalog entry
(`extracted/{site}/data-centers.md`) nominally matches every register and shares one
`last_refreshed`, so honouring its cadence would announce full coverage over registers that have
no entry of their own — a template-only match resolves to `unknown`. And a watch's `next_check`
**nested inside a thread** does not count: that is how `van-wert/water-watch.yaml` ran thirty days
late against a trigger sitting on its first pull entry.

### Producers: which model made an extraction

```bash
watermark corpus producers          # count committed extractions by the model each records
watermark corpus producers --check  # exit 1 if they disagree with data/producer-unrecorded.yaml
watermark corpus producers --json   # the same audit, machine-readable
```

Since #2469 the extract stage writes a `producer` block (model id + run date) on every
extraction and refuses to save one without it. The 270 committed before that are listed in
`data/producer-unrecorded.yaml`, with no model id attached to any. That list only shrinks and
no command regenerates it. Unlike staleness this one has a `--check`, because its findings are
not judgment calls: a new extraction with no producer, an entry whose file has since been
re-run or removed, or a `producer` block that does not validate. `tests/test_producers.py`
runs the same audit, so `mise run check` gates it. The re-run rule itself is in
[`src/watermark/pipeline/CLAUDE.md`](src/watermark/pipeline/CLAUDE.md).

## CI

`.github/workflows/ci.yml` uses a `changes` job to gate the two halves:

- **Python `check` job** (ruff/format/mypy/pytest) — runs when `src/`, `tests/`,
  `data/`, `pyproject.toml`, `uv.lock`, or `mise.toml` changed.
- **Astro `web` job** — runs when `web/` changed.
- Either `mise.toml` or `ci.yml` edit triggers both.

`check` is the one **required** status check on `main`. Filtering is at the job
level (skipped job = success), not the workflow trigger level (path-filtered
workflow = stuck pending). Don't add a top-level `paths:` to `ci.yml`.

Markdown is a **separate required CI check**: any PR that adds or edits `.md`
files runs `pnpm exec markdownlint-cli2`. Config in `.markdownlint-cli2.yaml`;
generated docs are excluded. Run it locally before pushing.

## Settings

Never read `os.environ` directly — use `watermark.config.get_settings()`.
Settings are `WATERMARK_`-prefixed. Key ones:

| Env var | Default | What |
|---|---|---|
| `WATERMARK_SITE` | `lima` | Active site slug |
| `ANTHROPIC_API_KEY` | — | Required for agent/extract |
| `WATERMARK_MODEL` | `claude-opus-4-8` | Research agent model |
| `WATERMARK_EXTRACT_MODEL` | `claude-sonnet-4-6` | Bulk extraction model |
| `WATERMARK_DATA_DIR` | `data/` | Root data directory |

The `--site` flag on the root CLI writes `WATERMARK_SITE` to the env before the
first `get_settings()` call — that is the one sanctioned `os.environ` write.

## Testing

Tests are hermetic — no network. Hydrology/connector tests use the `hydro_settings`
fixture (`conftest.py`, `hydro_offline=True`, `hydro_fixtures_dir` →
`tests/fixtures/hydrology/`). A new connector needs a committed fixture; an
offline cache miss raises `HydroOfflineError` naming the key to record.

`test_extracted_yaml_valid.py` validates every committed extraction against
`watermark.models`. Adding extractions means keeping them schema-valid.

Tests run against committed `data/extracted/` (the reviewed artifact), not raw
`data/documents/`. If a live connector run populates `data/cache/` before a test
run it can pollute offline tests; remove `data/cache/{hydrology,economics}` if
tests fail spuriously after a live pull.

### Shard balance and `.test_durations`

CI splits the suite over six runners with pytest-split (`--splits 6 --group N`),
and `check` waits on the slowest shard. The split is balanced from the committed
`.test_durations` — and a test **missing** from that file is not skipped by the
balancer, it is priced at the *average* of the tests that are in it. So the file
does not degrade gracefully: let it go stale and the shards invert, with the
cheapest-looking shard running longest (#1772).

```bash
mise run test:durations   # full rebuild: pytest -n0 --store-durations --clean-durations
uv run pytest -n0 --store-durations tests/test_new.py   # merge one module in
```

`-n0` is required — durations have to be timed serially, since under xdist the
workers' clocks overlap. `tests/test_split_durations.py` fails the suite once
more than 10% of collected tests are unpriced, and names the modules to cover.

Record on a machine where the suite actually *runs*: a test that skips locally is
recorded at ~0 s and under-prices the CI shard that runs it for real. On macOS the
SWMM engine is the one that bites — ad-hoc sign it first, or `test_hydro_tier1.py`'s
engine tests skip out of the manifest.

```bash
codesign -s - -f .venv/lib/python3.11/site-packages/swmm/toolkit/*.dylib
```

## Modules

```
src/watermark/
  cli/            Typer CLI — root app + one module per subcommand group
  config.py       Settings (WATERMARK_* env) and data-dir helpers
  models.py       Pydantic models for all extracted data shapes
  profiles.py     Per-contractor document-format profiles (OPC, NPDES, …)
  sites/          SiteProfile registry + per-site path helpers
  agent/          Claude Agent SDK wrapper (research agent + in-process tools)
  pipeline/       ingest / extract / analyze + cross-document assembly
  hydrology/      Water-balance + stormwater models; USGS/NOAA/EPA connectors
  oepa/           Ohio EPA DAM discovery and permit fetch
  gis/            Parcel/zoning GIS connectors (ArcGIS REST, OGRIP)
  grid/           EIA-861, PJM LMP/interchange, federal generation
  economics/      EIA utility baseline, RSEI toxics, USASpending
  site/           Data-tier export (watermark export → content bundle)
  research/       Agent recipe runner and finding publisher
  catalog*.py     Data catalog registry and CI check
```

## Adding a site

1. `watermark sites new <slug>` — prints a paste-ready `SiteProfile` stub.
2. Fill every field from a cited source; `watermark onboard <slug> --check`
   flags unfilled placeholders.
3. Register in `web/packages/core/src/sites.ts` with `status: "open"`,
   `selectable: false`.
4. `watermark onboard <slug>` — scaffolds per-site data dirs, runs portable
   reach connectors, prints the blocking review checklist.
5. Promotion to `selectable: true` is a manual, parity-gated edit after the
   checklist clears.

See [docs/onboarding.md](docs/onboarding.md) for the full runbook.

## Frontend

The frontend is a self-contained Node project. Its gate builds against the generated
per-site bundles in `web/sites/` (`mise run //web:bundles`, which `//web:check` runs first —
no source bytes, no API keys). See
[web/README.md](web/README.md) for the Pages Functions (submit/ask/doc)
local testing approach, the wrangler dev stack, and the Cloudflare deployment.
