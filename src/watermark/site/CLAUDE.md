# CLAUDE.md — `watermark.site`

The site's **data tier**: turns the committed corpus into the typed **content bundle**
(`watermark export` → `data/site/bundles/<slug>/`, per network site #724/#727) that the Astro
frontend (`web/`) reads at build time. The committed, site-agnostic contract
(`README`, `schemas/`, example manifest) stays shared at `data/site/bundle/`. Defers to the
root [`CLAUDE.md`](../../../CLAUDE.md).

- **`export.py` is the entry point** (`export_bundle`): loads the corpus once through the
  shared loaders (`load_corpus`, `build_timeline`, `build_entity_graph`, `load_people`,
  `load_pois`, …) + the per-section builders here, and writes versioned, schema-validated
  JSON feeds plus a `manifest.json` carrying a `CONTRACT_VERSION`. The contract (README,
  `schemas/`, `manifest.example.json`) is committed; the generated `manifest.json` + `feeds/`
  are regenerable and git-ignored.
- **The feed models live in `feeds.py`** — JSON Schemas are generated from them (serialization
  mode), so schema and code never drift. Add a feed by adding its Pydantic model there + a
  builder; never hand-write a schema.
- **Per-section builders** (`records`, `economics`, `candidates`, `documents`, `exhibits`,
  `gleif`, `graph`, `meetings`, `people`, `places`, `concepts`, `rsei`, `gismap`) each emit
  one or more typed feeds **from committed corpus data** — don't fabricate records or links.
- **`gismap.py`** lifts the committed `data/site/gis-findings.geojson` into typed per-layer
  `GeoFeatureCollection` feeds for the frontend's DeckGL map (`export_geo` /
  `export_watershed_geo` / `export_imagery_geo`); `merge_rsei_layer` / `merge_corridor_layer`
  fold the RSEI facility points + the frozen-Periplus corridor in first. Geometry is WGS84
  verbatim (display-only, no reprojection). Two per-site land layers sit beside them and are
  **not interchangeable**: `campus_from_parcels` (county CAMA — owner / situs / transfer date)
  and `enclave_from_federal_land` (#1664, the DoD MIRTA boundary — reporting component /
  operational status). A federal enclave is off the tax rolls, so the second is the *only* land
  path it can ever have; `readiness.PLACES_GEOMETRY_FEEDS` activates `places` on either.
- **`enclave.py`** publishes the committed federal-enclave profile
  (`data/reference/<slug>/enclave.yaml`, built by `watermark enclave`) as the `enclave` object
  feed — the peer of `rsei.py`: the artifact is already a provenance-carrying model, so the feed
  **is** the model. It is where the enclave's own RSEI/TRI row and the county-scope severance
  that hides it from the site's `rsei` backdrop are published.
- **The yidam mirror is three modules, and they are one artifact** (#2134): `corpus_mirror.py`
  projects the nodes, `corpus_catalog.py` projects `.yidam/catalog/` from BOSC's own
  `data/catalog/**`, and `corpus_records.py` loads the committed extractions the `record` class
  is built from. `Mirror` carries its catalog and `write_mirror` writes both — a corpus written
  without its registry has dangling citations and fails the projection's own edge invariant.
  A citation is a **link resolving to the catalog file**, never a mention; see the root
  `CLAUDE.md` for why `rests-on` stays undeclared in every `.ont.yml`.
- **`study_modules.py`** holds the impact study's **local assessments** — screens only some sites
  can carry (Lima's reservoir drawdown, Urbana's groundwater-fed fen), attached to a host chapter
  and riding its
  `impact-study` row as `modules`. A module exists only where a **committed, cited artifact**
  triggers it; a site without one ships no row, and that silence is the claim — never add an
  `na` state, a profile flag, or a per-site branch. Composed in Python only: there is no
  `study.ts` mirror, so the parity suite does not cover it. See `docs/impact-study-feed.md` §5.
- **`study_baseline.py`** holds the study's **place baselines** (#2419): what a chapter says
  about the place itself, with or without a project. A baseline rides the `impact-study` row as
  `baseline`, **beside** `model` and never in it, so it cannot move a verdict or raise
  `inquiry`. It is handed the feeds with `facility` removed, so it cannot read the project.
  Python only, like a module. ⚠️ **A chapter with no baseline defined ships no block. Never
  register a placeholder that says a record is missing**: the absence means "not built yet",
  and most of the records a later baseline needs are committed and simply not in a feed. Six
  are defined today: `air` (from `rsei`), `water-supply` (the county's Ohio DNR withdrawal
  register), `heat` (USGS's published low flows at the site's registered gages),
  `groundwater` (the county's Ohio DNR well-log census), `stormwater` (NOAA Atlas 14 and
  NASA POWER at the site's own point) and `fiscal` (the State's local property-tax
  registers, keyed by county FIPS), the last five read through `PlaceRecords`. Only
  `balance` has none, by design. ⚠️ **A county-keyed record must be checked
  against the site's state.** "Allen County" is Lima's in Ohio and Fort Wayne's in Indiana, and
  `county_slug` gives both the same file name. See `docs/impact-study-feed.md` §7.
- **`offline.py`** writes the offline `web/sites/<slug>/` bundles (`export --offline [--all]`):
  the lean export — no vectors, no per-site `schemas/` — the web gate builds and tests against.
  **Generated and git-ignored; never commit one.** They were committed (as `committed.py`, with an
  `export --check` drift gate) while an export took minutes; a tree rebuilt from the commit cannot
  drift, so the gate, its `corpus-index.updated` exemption and the weekly re-export are gone.
  CI's `bundles` job still exports every site — as a required "does it still export" gate and as
  the artifact the frontend jobs build against. `corpus-index.updated` is a git date, so any job
  whose bundle is published or built against needs full history (`fetch-depth: 0` — `bundles`
  here, the build job in `pages.yml`). A shallow clone does not fail the date walk, it dates
  every row to HEAD, so `corpus_index._git_commit_dates` refuses one: `updated: null` on every
  row plus an ERROR log (`corpus_index.shallow_clone`). It does not raise, because the test
  shards check out at depth 1 and export through the shared fixtures.
- **`catalog[].last_changed` is the bundle's second git date** (#2420), read through the same
  walk and under the same rules: the day a site's **own** copy of a dataset last changed in the
  repository. It exists because nothing else dated a site's copy. `last_refreshed` is one
  hand-typed value for every site that holds a dataset, and `observed.asof` is null on every
  row because no committed dataset states its own date. It is a **floor, never a check date**:
  a pull that returned identical bytes leaves no commit. So the pages label it "last changed"
  and keep it apart from the declared "pull date"; do not merge the two into a "last checked".
  It is computed at export and deliberately kept **out of `_observed.yaml`**, which
  `catalog check` compares on depth-1 checkouts where git has no answer. `catalog[].own` rides
  along: false only on the reference build's rows for other sites' datasets, so a per-site
  listing there does not have to re-derive `owner_matches` in TypeScript.
- **`objectstore.py`** backs the object-store CLI (serving real source bytes from R2), not the
  bundle.
- The legacy Python SSG (`build.py` / `render.py` / `nav` / `templates/` / `assets/`, the
  `watermark site build|serve` CLI, the generated `web/` + `site/` trees) was **removed at the
  parity cutover** — the Astro `web/` is now the sole presentation tier.
