# CLAUDE.md — `watermark.air.aermod`

The **Tier-1 AERMOD dispersion** engine — the air sibling of
[`watermark.hydrology.swmm`](../../hydrology/swmm/). Gated behind the Tier-0 emissions
inventory (`watermark.air`). Defers to [`../CLAUDE.md`](../CLAUDE.md) and the root
[`CLAUDE.md`](../../../../CLAUDE.md).

- **Build a deck, run the binary, parse the output.** `inp.py` writes the AERMOD five-pathway
  control file (`CO`/`SO`/`RE`/`ME`/`OU`); `engine.py` locates + runs the EPA Fortran binary
  and parses its `PLOTFILE`s; `screening.py` wires the permit emission rates into the fleet
  screening deck. `model.py` holds the typed, provenance-tagged deck inputs.
- **Model the fleet the dispatch fires, not one engine** (#2099). `build_screening_run` emits
  one `POINT` per permitted unit — the identical fleet plus every unit the permit rates
  separately (Lima: P001-P114 + P115 at its own rate), i.e. the same scope as the Tier-0 cap
  check. A one-engine screen is 1/115th of the source term, and a `False` from it is close to
  meaningless. Units of the fleet's OWN permit row that the profile does not count
  (Portsmouth's P095-P186, `AuxiliaryUnits.shares_fleet_rate`) are modeled too but are **not**
  "rated separately"; `ScreeningDeck.auxiliary_groups` keeps the two apart for the caveat. The
  **array layout** (`FleetLayout`, a uniform grid) is an `assumption` like the stack geometry:
  no record places the stacks. Caveats come from one function,
  `dispersion.screening_caveats`, for both feeds. It takes `ran`: a row with no published
  result states the same facts about the **deck** ("a run would…") and opens by saying nothing
  was run — never "each screened value is…" beside zero screens. Each says **which way** it
  moves the answer: omitting background biases LOW (so a pass is a lower bound, never a clearance);
  Tier-1 NO2 conversion biases HIGH; no ambient boundary biases HIGH; a grid-edge peak is a
  lower bound.
- **Screen ambient air, not the campus** (AQ-08, `ambient.py`). The boundary is the facility's
  committed parcel assemblage, projected into the deck's metre frame about the
  `air_domain_center` anchor (same flat-earth projection as the field's `geo_ref`); it is an
  `assumption` (no record documents a fence). The deck adds fenceline `DISCCART` receptors every
  25 m; `screen_receptors` takes the peak over receptors not strictly inside the line and keeps
  the in-property peak beside it; the published field nulls in-property nodes and never snaps a
  fenceline receptor onto a grid node. A site without committed parcels screens every receptor
  and says it biases HIGH.
- **Report the statistic the form names** (AQ-09, `naaqs.py`). Each short-term standard in
  `naaqs.yaml` carries its `rank` (and `daily_max` for NO2/SO2 1-hr); the deck's `OU` pathway
  asks for it (`RECTABLE 1ST-<deepest>`, `PLOTFILE <ave> ALL <rank>`; ANNUAL/PERIOD plotfiles
  take **no** rank). NOx runs as `POLLUTID NO2` — required for the daily-max ranking and for
  any conversion option — with `ARM2` (Tier 2) by default, `full` (Tier 1) selectable; Tier 3
  needs in-stack ratios and ozone nobody has recorded. The screen deliberately models the fleet
  continuously despite EPA's 2011 intermittent-emissions memo, and its caveat says why.
- **State the units** (AQ-25). `source_pathway` writes `SO EMISUNIT` from `model.EMISUNIT_*`
  after the last `LOCATION`, and `AermodResult.unit` is `model.CONC_UNIT`, so the deck and
  the parsed result name the same unit by construction.
- **The binary is located on disk, never imported** — AERMOD is a SCRAM Fortran build, not a
  pip wheel (unlike `pyswmm`). Resolution: `WATERMARK_AERMOD_BIN` → this repo's pinned build
  `.aermod/bin/aermod` (`mise run aermod-build`, pin `.aermod.toml`) → `aermod` on `PATH` →
  nothing. Absent ⇒ `AermodResult(available=False)`, mirroring `swmm_available()`; deck
  generation + plotfile parsing stay testable without it (that's what CI runs). `.aermod/bin` is
  **not** on mise's `PATH`, and `tests/conftest.py` hides the pinned build from the suite:
  otherwise the no-engine tests run real AERMOD on any machine that has built it. Provenance /
  version pinning: [`docs/AERMOD.md`](../../../../docs/AERMOD.md).
- **The export never calls the engine; it reads committed runs** (`runs.py`). A result computed
  at export time would exist only on a machine with the engine, and CI and production export on
  machines without one — which is why no published row ever held a concentration. `watermark air run` writes
  `data/scenarios/air-dispersion/<site>/<pollutant>/` (`run.yaml`, the deck, AERMOD's own
  plotfiles) from `engine.execute`; `dispersion.committed_dispersion` and the field feed read it
  through `runs.resolve_committed_run`. Three states, and only the middle one publishes a
  number: no run → `available=False`, `run=None`; run whose deck hash equals today's
  `runs.published_deck` → screens, `run.state="current"`; anything else → `available=False`,
  `run.state="stale"` with `reasons`. **The files answer for themselves** (#2413 review): the
  writer and the resolver read each plotfile's own `AVE`/`RANK` columns, statistic header and
  `MODELING OPTIONS USED` line (`engine.read_plotfile_labels`, `runs.plotfile_problems`), so a
  relabelled `run.yaml` or an option the engine overrode cannot publish a value under a
  description AERMOD did not produce; `run.terrain` / `run.model_options` are AERMOD's words,
  not the deck's. That last one happened: `DFAULT` overrides `FLAT` (W206) and the run goes
  `ELEV` silently, so **a flat deck never asks for `DFAULT`** (`inp.control_pathway`). A
  non-finite plotfile value raises `PlotfileError` (never let a NaN reach `>`), and the study
  chapter is `data` only when **every** pollutant's run is current
  (`impact_study.dispersion_flags` ↔ `study.ts` `dispersionFlags`, one shared fixture).
  **Stale is marked, never refused**: a permit correction
  must be able to land without an engine, and the re-export it forces is what shows the chapter
  falling back to `partial`. **Never widen what "current" tolerates** (a rounded hash, a
  "close enough" deck): the hash is the whole guarantee that a concentration was computed from
  the inputs on the record. `published_deck` is the one definition of the published
  configuration — the writer and both feeds call it, and `air run` takes no modelling options,
  so it cannot write a run the export would not read. `run_dispersion` /
  `watermark air dispersion` stay the exploratory live path; nothing they compute is committed.
- **A run may be made in parts; the artifact does not change** (`split.py`, `air run --parts`).
  AERMOD is single-threaded, so `air run` runs a deck as several executions at once, each over a
  subset of the receptors, and merges the plotfile rows back into the unsplit order.
  `plan_split` changes **only** the `RE` pathway: part `k` of `N` takes grid rows `k, k+N, …` as
  one `GRIDCART` under the deck's own network id (a `DISCCART` rewrite would blank the
  plotfile's `NET ID` column), and the fenceline `DISCCART` lines are dealt in contiguous runs
  to whichever part holds fewest. The met pair is copied **once**, before any part starts
  (`engine.met_snapshot`), and both the parts and the manifest's record of the pair read that
  copy: `air met` replaces the files in place, and parts that each copied the originals could
  merge rows from two generations with nothing to show it. What is committed is still
  `run.yaml`, the **unsplit** deck (staleness is judged by the same hash) and one plotfile per
  period, so the reader and the resolver have one path. The data rows are the parts' own, verbatim; the header is part 1's
  with `FOR A TOTAL OF n RECEPTORS` restated, **the one number no execution printed**, and the
  manifest's `parts` (empty for one execution) and its header comment say so. `stale_reasons`
  cuts the committed deck again and compares part deck hashes and receptor counts with
  `parts`. That a receptor subset reproduces the whole deck's rows is **measured, not
  documented by AERMOD** (`docs/AERMOD.md` has the comparison against the four committed runs),
  so `plan_split` refuses every `RE` shape it was not measured on (ELEV decks, a second or polar
  network) and `--parts 1` stays the fallback. **Never loosen that refusal to get a deck
  split, and never widen the merge's header or coordinate checks**: re-measure instead, at a
  re-pin and whenever `MODELOPT`, the source types or `OU` change. `--parts` is an operator
  option (the rows do not depend on it), which is why `air run` can take it and still take no
  modelling option. Merged warnings: a message every part repeats is counted as in the part
  with most of it, `RE`-pathway messages are summed (`merge_warning_messages`, built on
  `engine.parse_warning_messages`).
- **A committed run states its meteorology or is not written.** `write_committed_run` refuses a
  met directory with no `met.yaml` (`MetProvenance`: the surface-characteristics method, its
  evidence standing and citation), a `.sfc` whose header names other stations than the deck,
  any fatal error, a short plotfile, and a missing banner. The AERMET version is read from the
  `.sfc` header AERMET wrote, not typed in. Surface characteristics are a modelling choice with
  evidentiary weight — **never default one** to get a run written.
- **Tests use synthetic runs, and a synthetic run can never be a site's result.** The manifest
  flag `synthetic: true` is honoured only from an explicit `Settings.air_runs_dir` override;
  `test_no_run_committed_to_the_repository_is_synthetic` fails on one under `data/`, and a row
  read from one leads its caveats with "SYNTHETIC TEST FIXTURE".
- **Stack geometry is an `assumption`, the emission rate is grounded.** The Lima permit
  redacts engine specs as CBI, so `assumed_stack_params()` returns `assumption`-tagged
  screening values — **never** presented as the permit's. The per-engine `lb/hr` is
  permit-certified and converts to `g/s` (`derived`). Don't fabricate stack dimensions as
  documented; a site with manufacturer data passes a `document`-tagged `GensetStackParams`
  (the #1180 seam).
- **Parse the `PLOTFILE`, not `aermod.out`.** The plotfile is a stable columnar format
  (`X Y CONC ZELEV ZHILL ZFLAG AVE GRP NUM_HRS NET_ID`); `parse_plotfile` reads X/Y/conc and
  skips `*`-comment lines. The human-oriented `aermod.out` is mined for the version banner and
  its **message summary** — the authoritative run verdict (AQ-24): a fatal error, or no summary at
  all, means the plotfiles are not a result, whatever the exit code says.
- **Screen against the standard's own periods.** `dispersion.naaqs_periods` derives each
  pollutant's averaging periods from `naaqs.yaml` — the library default, CLI and export all use
  it. A requested period with no standard is named in the caveats; a request with none at all
  raises rather than reporting "no exceedance" (AQ-24).
- **The `ME` pathway follows the site's station record** (AQ-17 met half, AQ-18). With a
  committed `data/reference/air/<site>/met-stations.yaml`, the deck names that record's
  stations (`SURFDATA` WBAN / `UAIRDATA` WMO — the same ids the AERMET runstream writes, which
  AERMOD compares to the `.sfc` header), its year, `PROFBASE` = the surface station's elevation
  (never a stack base), and METPREP's `<site>.sfc` / `<site>.pfl`. **Naming your own met files
  opts out of the record** — they may come from any station, so the deck stamps them with no
  site ids, year or `PROFBASE` (pass `profile_base_elev_m` for theirs). Without a record it keeps
  `canned.*` + `00000` and a `**`-labelled 0 m `PROFBASE`, and the caveats call the station
  unknown. `watermark air aermet` stages the record's year by default and warns on a different
  `--year`. Station selection passes a candidate over only for a measured shortfall or an HTTP
  404; an outage propagates and leaves the committed record alone.
- **Terrain comes from AERMAP's own output, or not at all** (AQ-17, `terrain.py`).
  `stage_screening_aermap` stages the deck's receptors and sources, each **reprojected** to UTM
  (deck frame → `ambient.local_m_to_lonlat` → pyproj). Never translate the deck frame onto UTM
  with one `ANCHORXY`: grid north is ~2° off true north at Lima, which misplaces the grid's
  corners by tens of metres. `load_screening_terrain` pairs AERMAP's `.rou`/`.src` back by the
  manifest's UTM coordinates, and `build_screening_run(terrain_dir=)` then writes
  `MODELOPT ELEV`, `RE ELEVUNIT METERS` + `RE DISCCART x y zelev zhill` for every receptor (no
  `GRIDCART`; the same points, so plotfiles and the field line up) and each source's `Zs`. A
  missing receptor or source raises `TerrainMismatchError`; **never pad a zhill** — only the
  binary computes it, and the DEM samples staged beside it are a reading aid. The bundle export
  stays FLAT (no AERMAP output is committed). **Never commit a fabricated AERMET met file** —
  an unvalidatable invented input violates corpus discipline. A pair the pinned AERMET wrote
  from NOAA observations is a different thing; it lives at `data/reference/air/<site>/met/`
  beside its `met.yaml`.
- **Site-agnostic.** Emission rate, fleet, and (future) stack data resolve from the active
  site's profile / permit extraction via `watermark.air.emissions` — never hardcoded to
  Lima/Bistrozzi.
