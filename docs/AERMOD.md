# AERMOD — engine provenance & binary sourcing

**Status:** live. Deck generation and output parsing (#1178), the committed-run path the bundle
reads, and a pinned toolchain build (`mise run aermod-build`). **Lima and Portsmouth each carry a
committed run** for NOx and CO, on AERMET meteorology made with the same toolchain (see
[How a site's meteorology is made](#how-a-sites-meteorology-is-made)).

The Tier-1 air-dispersion engine behind [`watermark.air.aermod`](../src/watermark/air/aermod/) —
the air sibling of the SWMM5 integration in [`watermark.hydrology.swmm`](../src/watermark/hydrology/swmm/).
`watermark.air.aermod.inp` builds an AERMOD control + source deck from the site's genset
stack parameters and permit-certified emission rates; `watermark.air.aermod.engine` runs the
EPA binary and parses the modeled ground-level concentrations. This note covers **where the
binary comes from and how it is pinned**, the explicit sub-task of #1178.

## Why this differs from SWMM

SWMM5 reaches us as a Python wheel (`pyswmm`, pinned in `pyproject.toml`) — `pip`/`uv`
resolves and installs the native engine. **AERMOD has no such package.** EPA distributes it
through [SCRAM](https://www.epa.gov/scram) as a Fortran **source** release plus reference
executables; running it is a build/vendor step, not a dependency install. So the engine is
**located on disk**, never imported:

- `Settings.aermod_bin` (`WATERMARK_AERMOD_BIN`) — an explicit path to the executable.
- else this repository's own pinned build, `.aermod/bin/aermod` (`mise run aermod-build`).
- else `aermod` on `PATH`.
- else nothing → `aermod_available()` is `False` and `run()` degrades to
  `AermodResult(available=False)`, exactly like `swmm_available()`. Deck generation and
  plotfile parsing stay fully testable **without** the binary (that's what CI exercises).

The pinned build outranks `PATH` for the reason `.yidam/bin` does: a result is reproducible only
against a stated engine, and whichever `aermod` another install left on `PATH` is not one.

The binary is **not committed** to the repo (platform-specific, ~MB Fortran build, and the
corpus tree is evidence — not a place for third-party executables). It is an operator-
provided artifact, the way AERMET-processed met is.

## The pinned toolchain

`.aermod.toml` pins each component by **version stamp and source-zip sha256**; `mise run
aermod-build` (`scripts/aermod_build.py`) fetches the source from EPA SCRAM, checks it, compiles
it with `gfortran`, and installs `.aermod/bin/<component>`. Nothing is vendored and `.aermod/` is
git-ignored.

| Component | What it is | Built by default |
| --- | --- | --- |
| `aermod` | the dispersion model | yes |
| `aermet` | the met preprocessor that writes the `.sfc` / `.pfl` pair | yes |
| `aersurface` | derives surface characteristics from NLCD land cover | yes |
| `aerminute` | folds 1-minute ASOS winds into the hourly record | yes |

- **Why a hash.** EPA serves these under unversioned names (`aermod_source.zip`), overwrites
  them at each release, and publishes no checksum, so the URL pins nothing. A pin with an empty
  `sha256` is a *first fetch*: the task downloads the zip, prints its hash, and stops without
  building, for a person to review and record. A recorded hash that no longer matches is EPA
  having replaced the file, which is a re-pin to make on purpose.
- **Why the version matters.** AERMOD versions are `YYDDD` stamps (`26135` is the regulatory
  release of 9 July 2026). Regulatory AERMOD is version-sensitive: a re-run under a newer engine
  is a *different model*, not a refresh of the old one. The stamp is checked in the source before
  anything is compiled, and the banner AERMOD prints is recorded in every committed run.
- **Compile order** is read from EPA's own gfortran batch file inside the zip, so it follows the
  release. The flags are each component's own, as its EPA batch file gives them, minus
  `-static`, which macOS cannot link.
- **The build is not EPA's executable, so it is checked against it.** A gfortran build on
  another architecture can differ from EPA's reference executable in the last digits.
  `mise run aermod-validate` (`scripts/aermod_validate.py`) fetches EPA's AERMOD test cases
  (`aermod_test_cases.zip`, 489 MB, pinned by hash like the sources), runs every case with the
  local binary, and compares each plotfile value with the one EPA's executable wrote. The
  result goes into `.aermod/build.json` beside the binary's hash. The build that made the
  committed runs (gfortran 16.2.0, macOS arm64) ran all 53 cases with no failure: 60 of 62
  plotfiles identical, 6,782 of 6,808 values identical, and a largest relative difference of
  1.9e-4 (375.116 against 375.044 µg/m³, in `CAPPED_STACK1C_01H.PLT`). That is agreement to
  four significant figures, not bit-identity, and a committed run says so in its manifest.
  Only AERMOD is checked this way: AERMET's test cases are a separate archive that was not run.
- `.aermod/build.json` records what was built (version, source hash, compiler, flags, binary
  hash, validation result). A committed run copies that block into its manifest.

CI never builds any of this. The export calls no engine.

## Committed runs

A concentration computed at export time can never be published: every bundle is exported
fresh, in CI and for production, on machines that have no engine, so an export that ran AERMOD
would publish a number on one machine and none on the next. A result is therefore an
**artifact**, written once where the engine exists and read by every export after it.

```bash
watermark --site lima air run            # needs the engine and the met pair; writes the artifact
```

```bash
watermark --site lima air run --parts 1  # the same artifact from one execution (see "A run made in parts")
```

```bash
watermark --site lima air run --check    # no engine: is each committed run still current?
```

One run is one directory, `data/scenarios/air-dispersion/<site>/<pollutant>/`:

- `run.yaml` — the manifest: the version banner AERMOD printed, the binary's hash and build
  record, the hash of the deck it ran, the met pair's identity (stations, year, file hashes, the
  AERMET version in the `.sfc` header, and how the surface characteristics were chosen), AERMOD's
  own message summary, and the date.
- `aermod.inp` — the deck it ran, verbatim.
- `<period>.plt` — AERMOD's `PLOTFILE` for each averaging period, verbatim. The export parses
  these with the same code a live run uses. For a run made as several executions the data rows
  are verbatim and one header number is restated ([A run made in parts](#a-run-made-in-parts)).

`aermod.out` is not committed (megabytes of receptor tables); its hash is.

**What is refused at write time.** A timeout, a non-zero exit, no message summary (AERMOD writes one after
reading the deck and one after executing; a clean first with no second is a run that stopped
part-way), any fatal error, a missing or short plotfile, a plotfile whose own `AVE` and `RANK`
columns or header are not the statistic the deck asks that period for, a non-finite
concentration, a plotfile whose `MODELING OPTIONS USED` line names another terrain option than
the deck, no version banner, a `.sfc` whose header names other stations than the deck, and a
met directory with no `met.yaml`. `met.yaml` is the modeller's account of the
meteorology; at minimum it states the surface-characteristics method, its evidence standing and
its citation. A concentration from meteorology nobody can describe is not publishable here.

**A run never outlives its inputs.** The deck text is a function of the permit's rates, the
fleet, the stack values, the facility parcels (the fenceline receptors), the station record and
the NAAQS forms. The export rebuilds it and compares hashes:

| State | `air-dispersion` row | Study air chapter |
| --- | --- | --- |
| no run committed | `available: false`, no screens, `run: null` | `partial` |
| run committed, deck matches | `available: true`, screens, `run.state: current` | `data` |
| run committed, deck differs | `available: false`, no screens, `run.state: stale` + `reasons` | `partial` |

The chapter column is per site, and the rows are per pollutant: the chapter is `data` only when
**every** pollutant the site screens has a current run. A corrected NOx rate makes the NOx run
stale and leaves CO current; the chapter then reads `partial` and names NOx, and the table keeps
the NOx rows with the peak withheld and the verdict "run is stale: result withheld" (each feed
row carries its `standards` for this). Dropping them would leave "CO below the standard before
background" as the only thing a reader sees, for a site whose withheld run is the one over.

A stale run is marked, not refused. An upstream correction (a re-read permit rate, a parcel
edit) must be able to land without an engine; what it must not do is leave a concentration
standing that was computed from the superseded input. The bundle re-export that the correction
forces is what shows the air chapter dropping back to `partial` in the diff. A plotfile whose
hash no longer matches its manifest, or a met file under `data/reference/air/<site>/met/` that
differs from the one the run read, makes the run stale the same way. So does a plotfile that is
not what the manifest calls it: the resolver reads each file's own `AVE` and `RANK` columns, its
statistic header and its options line, so swapping two `averaging_period` labels in `run.yaml`
cannot publish an annual mean as a 1-hour value. A non-finite value makes the run stale too, and
`parse_plotfile` raises on one: `NaN > standard` is false, so a NaN that reached the screen
would read as "not over".

**What AERMOD ran is read from AERMOD.** `run.terrain` and `run.model_options` are the
plotfiles' `MODELING OPTIONS USED` line, never the deck's request. The two differed once. The
flat deck was written `MODELOPT DFAULT CONC FLAT`; `FLAT` is not a regulatory default option,
so AERMOD overrode it (`CO W206 MODOPT: Regulatory DFAULT Overrides Non-DFAULT Option For
FLAT`), ran `ELEV` with every elevation defaulted to zero (`RE W214 RECART: ELEV Input
Inconsistent With Option: Defaults Used`), and said so only in its own output, while the
manifest and the published caveat said FLAT. A flat deck now never asks for `DFAULT`
(`inp.control_pathway`); AERMOD labels the run `NonDFAULT CONC FLAT`, and no other option
departs from the regulatory default. An `ELEV` deck still asks for `DFAULT`. The measured
effect of the override, by re-making all four runs with `FLAT` honoured and comparing every
receptor of every plotfile with the overridden run's: none. All 24,272 values (eight plotfiles,
2,855 receptors each at Lima and 3,213 at Portsmouth) are identical as printed, so with every
elevation and hill height at zero AERMOD's `ELEV` and `FLAT` paths agree here and the station's
`PROFBASE` did not enter. The published figures did not move; what was wrong was the stated
option. The override also accounted for most of each run's warnings: 258 to 617 before, 3 on
each NOx run and 51 on each CO run now, every one listed by code in `warning_tally`.

**Warnings are recorded by code.** `aermod.out` is megabytes of receptor tables and is not
committed, so `run.warning_tally` lists each warning code AERMOD raised, how often, and the
first message of it. A count alone cannot tell a default AERMOD filled in from an option it
overrode.

**A re-pin does not make a run stale.** A run made by an older pinned build is still that
engine's result, and its manifest names the source it was built from. `air run --check` reports
a current run made by a different build than `.aermod.toml` now pins; re-running it is a
decision, made with the new build's `aermod-validate` result in hand.

The published configuration is fixed in one function (`runs.published_deck`): permit load-point
rate, every NAAQS period the pollutant has, flat terrain, ±2.5 km at 100 m. `watermark air run`
takes no modelling options, so it cannot write a run the export would not read.
`watermark air dispersion` remains the exploratory live verb (`--no2-conversion`,
`--terrain-dir`); nothing it computes is committed.

Tests build runs from **synthetic plotfiles** written to a temp directory. A manifest marked
`synthetic: true` is honoured only from an explicit `WATERMARK_AIR_RUNS_DIR` override, and a
test fails if one is ever committed under `data/`.

### A run made in parts

AERMOD is single-threaded, and a published deck is long: 115 sources at Lima and 197 at
Portsmouth, against 2,855 and 3,213 receptors, for 8,760 hours. All of that time is the
calculation for one source and one receptor at a time. `watermark air run` therefore runs a deck
as several executions at once, each holding a subset of the receptors, and puts the plotfile
rows back in the order one execution writes them (`watermark.air.aermod.split`). `--parts N`
sets how many; the default is 8, or the machine's core count if that is fewer, and `--parts 1`
is one execution of the whole deck. It is an operator option, not a modelling one: the rows do
not depend on it, so `air run` still takes no option that changes a result.

**What is split is the receptor list and nothing else.** Every line outside `RE STARTING` …
`RE FINISHED` is copied byte for byte, so each execution reads the same sources, meteorology
and options. The met pair is copied once, before any execution starts
(`engine.met_snapshot`): every part reads that copy, and the manifest's record of the pair is
taken from it. `watermark air met` replaces a site's met files in place and nothing coordinates
it with a run, so without the one copy a replacement during a run could give two parts
different meteorology, or put a file in the record that no part read.

- Part `k` of `N` takes grid rows `k`, `k+N`, `k+2N`, … as one `GRIDCART` under the deck's own
  network id, with a Y increment `N` times as wide. The id is kept so that the plotfile's
  `NET ID` column is unchanged; writing grid nodes as `DISCCART` would compute the same numbers
  and blank that column.
- The rows are interleaved, not cut into bands, so every part holds receptors at every distance
  from the stacks and the parts take about as long as each other.
- The fenceline `DISCCART` receptors are dealt in contiguous runs, each next one to the part
  holding fewest receptors so far. The parts then hold equal counts (Lima in 8 parts: seven of
  357 and one of 356), and the runs concatenated in part order are the deck's own list.

**The committed artifact is the same one an unsplit run writes**: `run.yaml`, the unsplit
`aermod.inp` (so staleness is judged by the same hash) and one plotfile per period. Every data
row of a plotfile is a part's own row, verbatim. The header is part 1's, so its first two lines
carry that execution's date and time. **One number in the file was printed by no execution**:
the header's `FOR A TOTAL OF n RECEPTORS`, which each part prints for its own receptors and the
merge restates for the whole deck. The reader, the resolver and the feeds need no second path,
and the plotfile still answers for itself (its `AVE` and `RANK` columns, statistic header and
options line are AERMOD's).

`run.yaml` says how the run was made. `parts` is empty for one execution. Otherwise it lists
each execution in part order: its receptor count, the sha256 of the part deck it ran, of its own
`aermod.out` and of each plotfile it wrote, and its own warning count. For such a run
`output_sha256` is over the parts' `aermod.out` texts concatenated in part order. No part's file
is committed. The part decks do not need to be: they are cut again from the committed deck, and
a manifest whose `parts` are not that split (another deck hash, another receptor count, a
missing period) makes the run stale.

**Warnings are worked out from the parts' listings.** Every part repeats the warnings about the
deck and the meteorology, so a message is counted as often as the part that reports it most. A
warning on the `RE` pathway is about one receptor line, which one part holds, so those are
summed. `warnings` and `warning_tally` are that result; each part's own count is in `parts`. A
part whose listing does not hold as many messages as its summary counts is refused, because the
whole deck's count could not then be derived.

**That a subset of the receptors reproduces the whole deck's rows is measured. AERMOD does not
document it.** In this configuration (`POINT` sources, `NonDFAULT CONC FLAT`, ARM2 for NO2, no
background, no `MAXDCONT` or `EVENT` output) a receptor's hourly value, its ARM2 conversion, its
daily maxima and its ranked values come out the same whether or not the other receptors are in
the run. What was compared, on 2026-12-23 with the pinned build, is a split run made through
`watermark air run --parts 8` (into a scratch `WATERMARK_AIR_RUNS_DIR`) against each of the four
committed runs, which were each made as one execution:

| Run | Plotfile | Data rows | Values compared | Values differing |
| --- | --- | --- | --- | --- |
| Lima NOx | `1.plt` | 2,855 | 34,006 | 0 |
| Lima NOx | `annual.plt` | 2,855 | 28,296 | 0 |
| Lima CO | `1.plt` | 2,855 | 31,151 | 0 |
| Lima CO | `8.plt` | 2,855 | 31,151 | 0 |
| Portsmouth NOx | `1.plt` | 3,213 | 37,944 | 0 |
| Portsmouth NOx | `annual.plt` | 3,213 | 31,518 | 0 |
| Portsmouth CO | `1.plt` | 3,213 | 34,731 | 0 |
| Portsmouth CO | `8.plt` | 3,213 | 34,731 | 0 |

A value is one column of one data row: the coordinates, the concentration, the labels, and the
per-year value and date where the plotfile has them. That is 263,528 values in 24,272 rows, and
none differs. The comparison is of the text AERMOD wrote, with no tolerance: in all eight files
the data rows are byte for byte the committed ones, and the whole file is too once its first two
header lines (the run's date and time) are left out, the restated receptor total included.

The merged warnings equal the committed manifests': 3 on each NOx run and 51 on each CO run,
with the same `warning_tally`. Every part reported the whole deck's count (3, or 51), which is
the case the merge's rule is written for; no deck here raises a warning on the `RE` pathway, so
the summing of those is covered by tests on synthetic listings and by no real run.

The four committed runs were left as they are: each is still the single execution its manifest
describes.

**What it buys**, measured on one machine (Apple M4 Pro, 8 performance and 4 efficiency cores)
that was busy with other work throughout, so the load average is given beside each figure and
the CPU seconds are the steadier comparison:

| Run | One execution: wall clock | user CPU | load average, start → end | 8 parts: wall clock | user CPU | load average, start → end |
| --- | --- | --- | --- | --- | --- | --- |
| Lima NOx | 3,989 s (66.5 min) | 1,670 s | 63.9 → 42.3 | 242 s (4.0 min) | 1,698 s | 23.1 → 14.4 |
| Lima CO | 3,981 s (66.3 min) | 1,667 s | 63.9 → 40.7 | 570 s (9.5 min) | 1,764 s | 12.4 → 23.1 |
| Portsmouth NOx | 5,636 s (93.9 min) | 3,066 s | 63.9 → 10.8 | 410 s (6.8 min) | 3,075 s | 12.9 → 12.9 |
| Portsmouth CO | 5,686 s (94.8 min) | 3,109 s | 63.9 → 14.4 | 400 s (6.7 min) | 3,045 s | 14.4 → 12.9 |

The two sides were not run under the same conditions, and the table should not be read as if
they were. The one-execution figures are the committed decks run by the engine alone, all four
at once and at lowered priority (`nice 5`), on a machine whose load average was 64 when they
started and still about 40 when the Lima runs ended: each held a core for between 42% and 55% of
its wall clock, which is therefore far above what the same run takes alone. The eight-part
figures are the whole `watermark air run` command (deck, eight executions, merge, write), one
run at a time, with the load average between 12 and 23 at each run's start and end. The Lima CO
run took more than twice as long as the Lima NOx run for the same work; the load rose while it
ran.

What holds across those conditions is the CPU time. A single-threaded execution cannot finish
in less wall clock than the CPU seconds it uses, so one execution takes at least 28 minutes for
a Lima deck and 51 for a Portsmouth one, however idle the machine; in eight parts those decks
took 4.0 to 9.5 and 6.7 to 6.8 minutes on a machine that was not idle. No unsplit run was timed
alone on a quiet machine, so no speed-up factor is claimed beyond that. The split costs almost
no extra work: summed over the eight executions the CPU time is within 6% of one execution's
(1,698 and 1,764 s against 1,670 and 1,667 s at Lima; 3,075 and 3,045 s against 3,066 and
3,109 s at Portsmouth).

**What is refused.** At planning (`air run` then stops and names `--parts 1`): an `RE` pathway
that is anything other than one `GRIDCART … XYINC` network followed by `DISCCART x y` lines, so
an `ELEV` deck (every receptor a `DISCCART` with its elevation and hill height), a second
network, a polar network or an `ELEVUNIT` line; and a part count that would leave a part fewer
than two grid rows. At write: each part must pass every check a single execution passes (no
timeout, exit 0, a message summary, no fatal error, a version banner), and the refusal names
the part. The parts must then add up to the deck: each wrote exactly its receptors (the row
count, the header's own total, and every row's X and Y against the part deck), under a header
that differs from part 1's only in the run date, the run time and that total. The merged
plotfiles go through the same label, receptor-count and finite-value checks as a single
execution's. None of this was measured for an `ELEV` deck, building downwash, or any option
the published deck does not use, which is why those are refused and not assumed.

**When to measure again.** At an engine re-pin, and whenever `MODELOPT`, the source types or
the `OU` pathway change: make the run both ways into two scratch directories and compare the
plotfiles.

```bash
WATERMARK_AIR_RUNS_DIR=/tmp/one watermark --site lima air run --pollutant CO --parts 1
```

```bash
WATERMARK_AIR_RUNS_DIR=/tmp/parts watermark --site lima air run --pollutant CO --parts 8
```

The files differ only in their first two header lines (the run's date and time). An NO2 deck
can only be checked on the full year: AERMOD refuses a shorter met period for it (`MX E480 …
Less than 1yr for MULTYEAR, MAXDCONT or ANNUAL Ave`), so a quick check on a few days has to use
the CO deck.

## Met & terrain inputs (#1179)

A real AERMOD run also needs **AERMET-processed** surface (`.SFC`) and profile (`.PFL`) met
files, and (for elevated terrain) **AERMAP** receptor elevations. The #1179 connectors stage
both; what reaches the deck so far:

- **Met stations are wired** (AQ-16/17): each fleet site commits its AERMET stations at
  `data/reference/air/<site>/met-stations.yaml` (`watermark air stations`), and the deck's `ME`
  pathway names them — `SURFDATA` (WBAN), `UAIRDATA` (WMO), the met year, `PROFBASE` (the
  surface station's elevation) and METPREP's `<site>.sfc` / `<site>.pfl`. The `.sfc`/`.pfl`
  themselves are AERMET output, made by `watermark air met` (below).
- **Terrain follows AERMAP's output** (AQ-17). `watermark air aermap --screening` stages an
  AERMAP run over the screening deck's own receptors (grid and fenceline) and sources. The deck's
  frame is true-north metres about the facility, and UTM grid north is about 2° off that at
  Lima, so each point is reprojected to UTM individually rather than shifted by one
  `ANCHORXY` offset; `aermap-points.yaml` records both coordinates. After the AERMAP binary runs
  there, `watermark air dispersion --terrain-dir <dir>` reads its `aermap_receptors.rou` and
  `aermap_sources.src` back by those coordinates and builds the deck with `MODELOPT ... ELEV`:
  `RE ELEVUNIT METERS`, then `RE DISCCART x y zelev zhill` for every receptor, and each source's
  base elevation. Every receptor and source must have an AERMAP value, or the run is refused: the
  hill-height scale is AERMAP's to compute, and nothing is filled in. Without a terrain directory
  the deck stays `FLAT`, which is what the published bundle models.
- We do **not** commit a fabricated `.SFC`/`.PFL` — a met file we can't validate against a
  real engine would be an invented input, which the corpus discipline forbids. A pair produced
  by the pinned AERMET from NOAA observations is not that; where it is kept and what must sit
  beside it is the next section.

## How a site's meteorology is made

`watermark --site <slug> air met --nlcd-dir <dir> [--asos-dir <dir>]`
(`watermark.air.metbuild`) runs the pinned tools in order and writes
`data/reference/air/<slug>/met/`:

1. **AERMINUTE** folds the year's 1-minute ASOS winds into hourly averages (Appendix W
   8.4.2(a) says they "should be used, in most cases"). Without them each hour is one
   two-minute observation: at Lima that left 604 calm hours in 2023, against 106 with them.
2. **AERSURFACE** derives albedo, Bowen ratio and roughness length at the met tower from NLCD
   land cover, impervious surface and tree canopy.
3. **AERMET** runs both of its stages in one pass (the pinned version has two: the old `MERGE`
   stage is gone) and writes `<slug>.sfc` and `<slug>.pfl`.

The command takes **no modelling option**. Everything that is a choice is read from the
committed `data/reference/air/<slug>/met-inputs.yaml`, where each value carries its citation or
its basis: the tower position, the anemometer height, the ice-free-wind commission date, each
AERSURFACE setting, and the AERMET options. A site without that file is refused. The two
directories it does take are raw downloads that are too large to commit and are pinned by hash
in `met.yaml` instead: the unpacked EPA NLCD archive named in the inputs file, and the monthly
`asos-1min-pg1-<ICAO>-<YYYYMM>.dat` files from NCEI.

| Input | Lima | Portsmouth | Source |
| --- | --- | --- | --- |
| Hourly surface (ISHD), 2023 | KAOH, WBAN 04850 (13 km) | KHTS, WBAN 03860 (Huntington WV, 36.6 km) | NCEI ISD |
| Upper air (IGRA v2), 2023 | Wilmington OH, WMO 72426 | same | NCEI IGRA |
| 1-minute ASOS winds | KAOH | KHTS | NCEI DSI-6405 |
| Land cover | NLCD 2021, EPA region 5 archive | NLCD 2021, EPA region 3 archive | EPA `Air/aqmg/nlcd` |

Two things in the build are easy to get silently wrong, and both are refused rather than
written:

- **AERMET matches the 1-minute file to the surface station by comparing ids as text.**
  AERMINUTE prints the WBAN as a bare integer, so a WBAN with a leading zero (KAOH is 04850)
  never matches: AERMET warns (`W40`, `W56`) and processes no 1-minute winds, while the run
  still finishes. The runstream therefore writes the surface id without the zero when a
  1-minute file is named, and the build fails on `W56`.
- **AERSURFACE's table must not be named `aersurface.out`.** That is the name AERSURFACE gives
  its own echo file, so the table AERMET includes is `aersurface-sfcchar.txt`.

## Surface characteristics: the choice made

AERMET's second stage needs three values for the land around the measurement site, by wind
sector and by month or season: **albedo**, **Bowen ratio** and **surface roughness length**.
Roughness drives mechanical turbulence, so for a low release like a generator stack it moves the
near-field peak directly. Nothing in the permit record supplies them. They are a modelling
choice, recorded in `met.yaml` and printed in the run's caveats. **Option A was chosen** (project
owner, 2026-12-23) from these four:

| Option | What it is | Standing of the choice |
| --- | --- | --- |
| A. AERSURFACE at the met tower | EPA's AERSURFACE over NLCD land cover, impervious surface and canopy: roughness within 1 km of the tower by sector, Bowen ratio and albedo over a 10 km square | `[derived]`: a deterministic EPA tool over a federal dataset, at the place the guidance prescribes (Appendix W 8.4.2(b); Implementation Guide 3.1). Its own inputs (moisture class, snow cover, airport sectors, NLCD year) are stated beside it |
| B. AERSURFACE at the facility | the same tool, centred on the campus | `[inference]`: a departure from the guidance, which allows an application-site domain only for Bowen ratio and albedo and only with a justified protocol. Useful as a sensitivity run beside A, not instead of it |
| C. Published table values | the seasonal values EPA tabulates per land-use class, picked by reading the land use around the tower; one sector | values `[reference]`, their selection an `assumption`. No NLCD and no AERSURFACE build, and the weakest footing: the first question is why AERSURFACE was not used |
| D. A bracket | two runs, a low-roughness and a high-roughness set, published as a range | `[inference]`, but robust to the choice: the reader sees how much the answer depends on it. Doubles the run time |

Option A's own settings are in each site's `met-inputs.yaml`. For 2023 both towers are run as
airport sites, with dry surface moisture (each county's 2023 precipitation was under the 30th
percentile of 1991-2020), no continuous snow cover, twelve 30° sectors, monthly values and
AERSURFACE's default seasons. Three of those are weaker than the rest and say so in the file:
moisture is classed on the annual total where the guide recommends seasonal or monthly; the
airport reading is applied to every sector; and no state season assignment was found, so
November is read as autumn with unharvested cropland.

Under every option the published concentration stays `[inference]`: the stack geometry is
assumed and no background is added. The choice decides something narrower, which is whether the
meteorology under that concentration follows EPA's prescribed method or stands on a judgement.

Three limits hold under every option and are stated in the caveats. One met year is modeled,
where a regulatory demonstration takes five years of NWS data (Appendix W 8.4.2(e)). Whether an
airport 13 km (Lima) or 37 km (Portsmouth) away represents the facility is `[open]`; Ohio EPA's
own default meteorology for Allen County is Dayton, not Lima (Engineering Guide 69, Table 1),
while Huntington is its default for Scioto County. The published deck is flat terrain, which is
a larger simplification at Portsmouth, in the Ohio River valley, than at Lima.

## Provenance discipline (stack geometry)

The Lima permit (P0138965) **redacts engine make/model/size as CBI** (Comments 16/19,
Response 16), so it states **no** stack geometry. `assumed_stack_params()` therefore returns
`assumption`-tagged screening values for a large (~2.75 MW) stationary diesel genset — a
stated modeling input, never presented as the permit's. The **emission rate** *is* grounded
(permit-certified `lb/hr` → `g/s`, `derived`). A deck is thus honestly "assumed stack
geometry + certified emission rate"; a site that later obtains manufacturer stack data
supplies a `document`-tagged `GensetStackParams` instead (the #1180 seam).

## What the screen compares (AQ-08, AQ-09)

- **Ambient air only.** A NAAQS applies where the public has access (40 CFR 50.1(e)), so the
  screen leaves out receptors on the facility's land. The boundary is the facility's committed
  parcel assemblage, projected into the deck's metre frame about the same anchor the grid
  centres on (`aermod/ambient.py`). Receptors are added **on** that line (`RE DISCCART`, every
  25 m), where a low-release-height peak usually falls. Treating the parcel line as where public
  access ends is an `assumption`: no record documents a fence. Each screen therefore also
  reports the in-property peak. A peak on the grid's outer ring is flagged as a lower bound:
  the true maximum may lie beyond the domain.
- **The standard's own statistic.** Each short-term period reports the rank its form names,
  read from `naaqs.yaml` (AERMOD User's Guide, EPA-454/B-26-001, §3.2.16–3.2.17):
  - 1-hr NO2: the 8th-highest **daily maximum** 1-hr value.
  - 1-hr SO2: the 4th-highest daily maximum.
  - 24-hr PM2.5: the 8th-highest value.
  - The once-per-year forms (CO, PM10, and the 3-hr SO2 secondary standard): the
    high-second-high. The 3-hr SO2 row is the table's one secondary standard; it is there
    because AERMOD's `3` period has no primary standard to compare against.
  - Annual standards: the mean.

  The screen models one met year. Most forms average over three years (`years_averaged` in
  `naaqs.yaml`): 1-hr NO2 and SO2, both PM2.5 standards, and PM10. For those, a single year's
  value stands in for the average. CO's once-per-year forms and annual NO2 cover one year.
  ANNUAL/PERIOD plotfiles take no rank.
- **Units are stated, not defaulted.** The deck carries `SO EMISUNIT 1.0E6 GRAMS/SEC
  MICROGRAMS/M**3`, and the parsed result's unit reads the same constant (`aermod/model.py`), so
  the two cannot drift apart.
- **NOx is modeled as NO2.** `POLLUTID NO2` is what lets AERMOD rank by daily maximum, and what
  the conversion options require. The default conversion is **ARM2** (Tier 2,
  `MODELOPT ARM2`, default 0.50–0.90 bounds). `full` (Tier 1) is selectable. The Tier 3
  methods (OLM, PVMRM) are not offered, because they need in-stack NO2/NOx ratios and hourly
  ozone that no record supplies. Each run records its tier.
- **Intermittent units are modeled anyway.** EPA's 1 March 2011 memo lets a reviewing
  authority leave intermittent emergency units out of a 1-hr NO2 compliance demonstration. The
  screen deliberately does not do that, and says so. It models the fleet firing every hour,
  because its question is what a forced dispatch would do.
