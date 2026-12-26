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
  bundle. **Clearing a document does not upload it.** After a new clearance, run
  `watermark objectstore sync --target remote --published`; `pages.yml` runs `objectstore preflight`
  and refuses to deploy a build that offers a document the bucket does not hold.
- The legacy Python SSG (`build.py` / `render.py` / `nav` / `templates/` / `assets/`, the
  `watermark site build|serve` CLI, the generated `web/` + `site/` trees) was **removed at the
  parity cutover** — the Astro `web/` is now the sole presentation tier.

## Readiness: domain activation

Moved from the root `CLAUDE.md`. The frontend reader of this block is in `web/CLAUDE.md`.

**Registered ≠ selectable, and a thin peer is still engageable** (#781/#782): a non-reference
`/network/<site>` page **degrades, doesn't break**. Readiness is **domain activation, not
Lima-shape-matching** (#1220): a site is defined by the **domains that actually have a story
there**, not by its deficits against Lima's taxonomy. It is computed **in Python at export**
(`watermark.site.readiness`) and written into `manifest.json` as a `readiness` block — the five
domains (**backdrop, facility, places, record, inquiry**), each `absent | seeded | live`, plus a
derived **tier** (`stub → backdrop → case → reference`). It is a **standing property recomputed
at every `watermark export`**: it rises when a source lands and falls when one dries up — never
an onboard-time snapshot. The **floor is always pulled** (backdrop = the
coordinate/FIPS/state-keyed connectors — economics-baseline, consumer-energy, RSEI); **above the
floor triggers on evidence, never scaffolds** (facility on a disclosed permit + its feed, places
on committed campus/footprint **or federal-enclave** geometry, record on extracted
`records`/`documents`, inquiry on the site's own **`impact-study` verdicts**). **`inquiry` was
`story` until #1971 (epic #1968), and the rename is the point:** its predicate was a registered
MDX walk + a leads feed — the only domain whose signal was *authored prose* — so van-wert read
`absent` while carrying three merged investigations, and findlay read `live` for a walk that was
`comingSoon` and could not be opened. It now asks whether the site's study **answers**: a
substantive chapter count **and** at least one of the two corpus-keyed chapters
(`assembly`/`governance`) substantive, because most chapters derive from connector pulls and a
count alone lets a zero-record site out-score a worked corpus. **The tier is derived from the
four record-bearing domains only** — `inquiry` is reported and never gates, so a walk is no
longer the price of a site's tier and a guided walk is never a "need" on a peer's board. Lima's
`project-bosc` is the network's ONE surviving walk, kept as a method demo, not a per-site
obligation.

So **never fake a value to make a partial site look complete** — let it lock and ask for the
source. Onboarding only needs the verifiable knobs; the page is useful before parity. (Leads are
a per-site `leads` bundle feed, #796 — Lima's live in `data/site/leads.yaml`, a peer ships its
own.)

## Running the yidam reports

Moved from the root `CLAUDE.md`, which keeps the split itself (projection is ours, reports
are upstream's) and its never-rules. Read this before touching `.yidam.toml`, `.yidam/`, or
a failing `corpus` CI job.

- **Install:** `mise run yidam-build` — clones the pinned commit and installs to **`.yidam/bin/`**,
  upstream's convention (its own `mise.yidam.toml` and the VS Code extension both resolve that
  path as "this repository's own build"), never the shared `~/.cargo/bin`, which any other yidam
  checkout silently overwrites. mise puts it on `PATH`. Rust is scoped to that task, not a
  repo-wide `[tools]` entry. The build is the **default feature set** plus `.yidam.toml`'s
  `[build] features` — *not* `--no-default-features --features reports`, which upstream now
  names as a mistake (`reports` gates nothing, and the flag drops `tonpa`, `vault-s3` and
  `export-graph`).
- **Run:** `mise run yidam-reports`. Locally the binary is *optional* — `watermark corpus-mirror`
  projects and says so when it cannot report. CI installs it and **gates** (the `corpus` job).
  That job also runs **`watermark corpus-peers`** (#2137), which runs the reports over **every
  registered site's** mirror (27, ~50 s), not just the selectable ones: an unpublished site's
  `[verified]` claim is no more sourced for waiting on promotion, and #2137's last four gaps sat
  on exactly such sites. Without it, a peer is checked only when someone lints it by hand,
  which is how 23 `verified-unsourced` findings accumulated unseen. Any accepted `[verified]`
  gap goes in `corpus_peers.KNOWN_UNSOURCED` (empty since #2137 closed the last three). That
  list ratchets both ways: closing a gap means deleting its entry. ⚠️ The binary resolves its root **upward**, so a workdir inside
  the repo reports on Lima's mirror for every site; the default is a temp dir, and a guard
  refuses a mismatched root. A leftover in-repo workdir (`.yidam/peers/`, git-ignored, so
  local-only) also poisons Lima's *own* `lint`: the binary walks its copied mirror as authored
  prose, so a generator-owned broken link there surfaces as an introduced `broken-prose-link`.
  Delete the directory; never bless it into the baseline.
- **The pin is `.yidam.toml`**, on upstream's schema (`origin`/`commit`/`template`/`committed`;
  the old `cli`/`cli_ref` names are dead and fail `yidam-build`), currently **`cli/v0.23.0`**.
  `mise run yidam-vendor-status` reports drift — a report, never a gate.
  **At a re-pin, read upstream's `docs/upgrading.md` first.** It is the one file that records
  what stops working without anyone having changed it, and it is filed per tag — cheaper and
  more reliable than re-deriving the delta from the commit log. Then *measure*: build the
  candidate out-of-tree (so `.yidam/bin` stays at the pin, since `usable()` compares the two and
  an un-rebuilt binary makes the graph-export conformance tests **skip silently**) and run it
  over the live mirror. Upstream's notes are written for every derived repo, not this one — at
  the v0.10.0 re-pin four of its five applied to nobody here, and its headline (`node-too-long`
  re-bless) would have **loosened this baseline for nothing**: the check counts `.md` prose and
  BOSC's mirror nodes are YAML, so it reports zero at both pins. Blessing on advice rather than
  on a measurement is how a ratchet quietly stops ratcheting.
- ⚠️ **`[build] features` is the one part of that file BOSC writes, and it is load-bearing.**
  It declares what this repo's gates need beyond the released default set — today
  `export-graph`, which makes `export --format rdf` available. Its absence is **silent**: the
  RDF half of the #2053 conformance check *skips* on a binary that cannot answer, so a build
  without the feature does not fail, it stops checking. Through `cli/v0.7.0` the released
  binary carried no `export-graph`, so adopting upstream's download channel would have deleted
  half that gate unnoticed; reported from here and fixed in v0.8.0 (goedelsoup/yidam#532), which
  put it in `default` **and** added this table. It is redundant at the current pin and written
  anyway — it costs nothing until it would cost a capability. Both `mise run yidam-build` and
  the CI `corpus` job read it, so the feature set is stated in exactly one place.
- **`lint` gates against `.yidam/lint-baseline.yml`**, the one committed file under `.yidam/`
  (the rest is regenerable and ignored). It enumerates accepted inherited debt so only a
  *regression* fails; `orphan-in` is `info` upstream and never gates. Re-bless deliberately
  (`yidam lint --bless`) and review the diff, like an extraction.
- ⚠️ **The five baselined `broken-prose-link` findings are LINK_MAP pages — do not "fix" them.**
  `entities.md`, `candidates.md`, `gis-map.md` and `economics-baseline.md` (×2) are legacy
  generated pages that no longer exist as files; `@watermark/core`'s `rehype-doc-links.ts`
  rewrites them to their new-IA routes at build time, matching by basename so a wrong-depth
  `../economics-baseline.md` resolves too. They are dead only as raw files, which is the
  documented cost of keeping the `docs/**` source canonical. Repointing them at real files
  would break the rewrite and lose the route. Everything else that check found was genuine rot
  and is fixed.
- **`broken-prose-link` walks `docs/**`, not just the corpus.** Its baselined findings include
  15 in `docs/reference/periplus/` — a **frozen, unmodified import**, which must not be edited
  to satisfy a linter.

## The mirror's contract and the graph exports

Moved from the root `CLAUDE.md`.

- **The graph exports (`graph_exports.py`) are the one surviving renderer replica**, and they
  stay: they are rendered inside `watermark export` (under the bundle's `exports/`), so sourcing
  them from the binary would put Rust back in the export path. Their fidelity is enforced instead — CI runs the real binary over the
  same mirror and compares structurally (#2053). **Never "fix" a divergence by changing the
  expectation**; the renderers must agree, or the difference must be a deliberate, recorded
  decision. Re-measured at the `cli/v0.10.0` re-pin: RDF subject IRIs, the `yidam:` predicate
  vocabulary, and GraphML nodes / edges / key schema are all identical to the previous pin's
  (GraphML byte-identical; the Turtle byte diff is statement/prefix ORDER only, which is why
  the check is structural — `diff` on these files fails on serialization and teaches everyone
  to ignore it). **At `cli/v0.23.0` the RDF identity changed, deliberately, on both sides**: a
  subject is `urn:yidam:<genesis[:12]>/node/<class>/<name>` (a catalog citation
  `…/catalog/<entry>`), named by the corpus's **own root commit**, because the old
  `yidam://corpus/<id>` minted the same subject for `concept/foo` in every corpus and merging
  two corpora's triples conflated them; the `yidam:` namespace moved to
  `https://goedelsoup.github.io/yidam/ontology#`. A checkout with no identity of its own — a
  **shallow clone** (its boundary commit looks like a root) or a directory nested in another
  repo — gets **no RDF**, only GraphML, never a substituted name. The conformance tests build
  a full-history repo in `tmp_path` for this reason, so CI's depth-1 checkout cannot make the
  RDF half skip.
- **The mirror's classes declare a contract** (#2132): each `<class>.ont.yml` names the
  properties its instances carry and the relationships it licenses, `edge_policy: exhaustive`,
  with the genuinely optional properties in `.yidam/corpus/universal.yml`. Declared as data in
  `corpus_mirror.ONTOLOGY` and rendered from there, so the MCP tools read the same object the
  binary reads a rendering of. **An instance's provenance nests under `properties:`** — yidam
  reads properties from that mapping and nowhere else, and the bare top-level keys this
  projection wrote until #2132 were invisible to the whole ontology layer. Four
  `missing-property` warnings are deliberate and documented in the declaration; every other
  ontology check reports zero, and now that means something.
  ⚠️ **Declare every relationship the projection CAN author, not just the ones it did.** Two of
  them (`concept -in-corpus->`, `relation -in-site->`) are fallback links no instance writes
  against today's corpus, so a vocabulary read off the emitted mirror looks complete and is not
  — and under `exhaustive` the first isolated glossary term or unresolved entity key is an
  **ERROR**, not a warning. Such an edge is marked `fallback=True` (a fact about the projection,
  never rendered into the YAML), which is what keeps "declared for a path not yet taken" apart
  from "the ontology reached past its corpus". `test_every_relationship_the_projection_can_author_is_licensed`
  reads the relationship literals out of the **source** for exactly this reason.
- **The mirror carries a catalog, and a record class (#2134).** `.yidam/catalog/` is projected
  from BOSC's own `data/catalog/**` (199 reviewed `CatalogEntry` records) by
  `watermark.site.corpus_catalog`; `.yidam/corpus/record/` is one node per committed extraction
  in the site's scope (`watermark.site.corpus_records`). Together they make **`verified-unsourced`
  answerable**: a node cites a source by linking to `../../catalog/<slug>.md`, and a `[verified]`
  claim with no such link is a standing the corpus cannot demonstrate. Before this the mirror
  held **zero** `[verified]` claims while `data/extracted/**` held 2,145, so the check returned
  early at zero — the same false green #2132 was filed to end.
  ⚠️ **`rests-on` is deliberately undeclared in every `<class>.ont.yml`.** yidam's
  `unlicensed-edge` / `edge-target-class` walk `instance_links`, which pairs a link with the
  *node* it resolves to; a catalog entry is a **file**, so citations are invisible to the class
  contract and fully visible to `linked_paths` (what the evidence checks read). That split is
  what lets an `exhaustive` edge policy coexist with citing sources. Declaring it would need a
  `target:` class, and an empty target licenses every class for every edge.
  ⚠️ **A record carries its claim profile, not its prose** — `claim_standings` (one bracketed
  token per standing, so yidam counts the record once) plus `claim_counts` (the true totals).
  Excerpting the assertion a tag belongs to is an editorial act with no mechanical answer, and
  the flattering direction is exactly what the check exists to catch. `README.md` /
  `ONBOARDING.md` / `COMPLETENESS.md` are **not records**: they carry tag legends, which would
  manufacture six ungrounded `[verified]` claims out of prose about filing.
