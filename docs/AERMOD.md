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

### Inferred hall layouts

After building the pinned engine and preparing the site's meteorology, run

```sh
WATERMARK_SITE=lima uv run python scripts/air_layouts.py --parts 10
```

The script skips current runs unless given `--force`. Each layout gets its own
`data/scenarios/air-layouts/<count>-hall/<site>/<pollutant>/` directory. Export checks the
input deck, weather and output hashes independently for each case. The original
`air-dispersion` run remains the uniform-array reference. The `air-dispersion-field` feed
adds source offsets in metres east and north of the grid origin, the ambient screens
(including boundary receptors) and the masked concentration grids under `layouts`. Period `boundary_values`
correspond to the common `boundary_m` points in deck order. They are kept separate
from the 100 m grid so they can be queried without snapping to a grid cell.

Lima's sanitary plan shows Building 01 and two parking areas. The east, then south
hall additions are hypotheses. Use the registered cutaway row span across 34 traced
pads, placing 38 equal intervals per hall with a source at each midpoint. Translate the
row to each candidate footprint. The final source in every deck is P115 at the center
of the proposed hub area, a proxy with its own permit rate and the same assumed stack
as the other engines. None of these points is a surveyed exhaust location.

All 39, 77 or 115 engines in a case run continuously at the permit load-point rates.
Only the 115-engine comparison holds emissions constant. Compare the same receptor
across cases separately from comparing maxima, which can move. The runs retain the
reference screen's single weather year, flat terrain, ARM2 for NO₂, averaging periods
and ranks. They exclude background and other facilities. These sensitivity tests
cannot establish actual exposure or compliance.

### Residential receptor comparisons

```sh
WATERMARK_SITE=lima uv run python scripts/air_layouts.py --residential --parts 10
```

Use the committed [USA Structures inventory](../data/reference/air/README.md)
for every layout and the uniform generator array. The script replaces only the
RE pathway of each deck. It projects each building point into the parcel-centered
metre frame, rounds to 0.01 m for the input file and supplies a DISCCART receptor.
That precision describes the input format. The inventory does not locate people,
windows or air intakes. The original grid and boundary peak statistics remain separate.

Runs live under `data/scenarios/air-residential/<uniform or N-hall>/<site>/<pollutant>/`.
Each part receives every Nth point and the merge checks the coordinate on every row.
The export checks the current deck, input and output hashes and joins each period by
coordinate. The feed's `residential_values` follow `residential.points` in BUILD_ID
order. An unavailable residential run leaves its values empty. The map never fills
gaps with the shaded grid's interpolated concentrations.

### Hourly testing and outage scenarios

```bash
WATERMARK_SITE=lima uv run python scripts/air_schedules.py
```

The [final Ohio EPA permit](https://edocpub.epa.ohio.gov/publicportal/ViewDocument.aspx?docid=4132514)
(P0138965, PDF pp. 16–17, responses 50–52 and 55, pp. 52–53, B.4 tables, and
p. 59, C.1.d(2)) describes typical testing at similar facilities of up to 12 hours
per year per engine. The ordinary maintenance and readiness limit is 100 hours.
The 500 hours used to calculate potential emissions do not describe expected use.
Emergency operation also counts toward the rolling emissions caps. The permit
does not supply the actual test calendar, simultaneous unit count or outage dates.

- **Testing** assigns each engine one hour per month, sequentially by permit ID,
  weekdays starting at 08:00 through the slot ending at 16:00 local standard time.
  Holidays count as weekdays. Absent units leave their slots empty. The hub keeps
  the same hour across layouts. Tests use the at-or-below-25% rate.
- **Outage** adds an assumed loss of utility supply from July 1 at noon to July 2
  at 06:00 in the original example, all included engines above 25% load. This illustrative 18-hour interval
  has complete wind data in the 2023 met file. No grid sales or routine dispatch
  are assumed. The hub has a single rate across both bands.

Both scenarios retain assumed stack parameters across loads. Each deck references
a generated HOUREMIS file with a record for each hour ending 1–24 and each unit,
including explicit zero rates. The script regenerates this temporary file and binds
its SHA-256 to the deck. Export recomputes the same hash before using any results
in `data/scenarios/air-schedules/<schedule>/<grid or homes>/<layout>/<site>/<pollutant>/`.
Scheduled hours include any calm or missing weather hours, which remain subject to
AERMOD's normal processing. The extra `1MAX` field uses the 1-hour first-high plot
without a standard comparison. It can capture a brief outage missed by the ranked
statistic. Each difference uses the uniform run for the same schedule.

### Seasonal outage windows

The site's `air_outage_dates` lists two Saturdays per meteorological season.
Dates were chosen from the same met year for contrasting winds before examining
concentrations. Each date is an alternative, with no outages accumulated across
dates. The first date preserves the original `outage` run. Other annual runs
use `outage-YYYY-MM-DD`. The 18-hour interruption is hypothetical. The feed reports
the observed AERMET surface wind speed and direction (columns 16 and 17), the
arithmetic mean speed and the circular mean wind origin with equal hourly weights.
The resultant vector length describes how consistently the wind blows from one
direction. No mean wind replaces the input series.

A second set of runs (`event-YYYY-MM-DD`, regenerate with the same command and
`--events-only`) isolates the highest hour during the outage. `ME STARTEND`
includes hours ending 13 through 24 on Saturday and 1 through 6 on Sunday.
The same load rates apply throughout. `NO2 H1H` retains ARM2 and requests
first-high hourly output without annual daily-maximum processing (W276).
The runner checks for 18 processed hours, zero calm and zero missing. The feed
labels the result `EVENT` and makes no comparison to a standard. For identical
receptors the maximum of this event peak and the tests-only first high should
match the corresponding combined annual first high. The map ranks buildings
individually and resolves equal peaks in favor of the earliest date. These
windows provide examples, with no probability or return period attached.

### Every 18-hour outage start

Run `WATERMARK_SITE=lima uv run python scripts/air_windows.py` with the pinned
engine and met files. The script skips current artifacts. It writes one
residential run per layout and pollutant to `data/scenarios/air-windows/`.
The site export publishes the metadata index. The [simulation publication
workflow](simulation-storage.md) stores the SHA-256-addressed binaries in R2.
The map fetches the selected series on demand.

For an outage alone, the emission rate above 25% load is constant. In this
steady-state setup each hour is independent, so one annual hourly POSTFILE
supplies all contiguous 18-hour runs. There is no startup ramp, concurrent
testing or background. For NO₂ we use H1H and ARM2. The engine's separate
PLOTFILE maxima check the hourly series at every dwelling. A one-receptor
pass on the same meteorology captures I440 and I460 flags, checked against
the full run totals. AERMOD hour ending 01 corresponds to start 00:00 local
standard time. Starts never wrap into the next year.

For each building in receptor order, store the largest available hourly
contribution in each window to five decimal places. The index contains
zero-based calm and missing hour offsets. Any flagged hour excludes a window
from percentiles and complete-window frequencies. Its available peak can
still establish a threshold hit. With no usable hours the peak is unknown.
Starts overlap and are equally weighted. Frequencies are conditional on
this weather record and layout, not forecasts of actual residential exposure.

The v2 zlib stream expands to six byte planes of equal length. The first
contains run lengths, the second the winning hour offset from the run's
first start, and the last four the little-endian bytes of the concentration
scaled by 100,000. A run ends when the winning hour changes or at a dwelling
boundary. Offsets use the earliest unrounded maximum. A stored zero has no
attributed peak hour (255). The surface file supplies hourly wind from
degrees and speed in m/s. Its hash and timestamps must match the model run.

Wind attribution counts a layout-only threshold hit at the layout peak hour,
and a grid-only hit at the grid peak hour. Their difference sums to the
change in complete-window hits. Multiple starts can share one peak hour.
Compare each dwelling's highest complete-window peaks separately, since
a layout can move the maximum to another hour.

### Separating translation from the three-hall pattern

The same window script writes three additional annual runs per pollutant
under `data/scenarios/air-placement/`. These are controlled experiments.
No land suitability or actual equipment location is implied. Keep the
original receptor order, meteorology, release parameters and rates fixed.
Measure displacement between the two centroids of the equal-rate main
engines in local model coordinates, rounded to the nearest centimeter.
For Lima this gives 384.56 m north and 67.05 m east across 114 main units.
Translate the auxiliary unit with its template. Its placement relative to
the main units changes with the pattern, so spreading includes that change.

| Symbol | Run | Pattern | Main engine center |
| --- | --- | --- | --- |
| G | uniform | grid | original |
| N | north | grid | original plus north |
| S | spread | three halls | original |
| C | north-spread | three halls | original plus north |
| F | 3-hall | three halls | inferred, including east |

Compute the selected statistic at each dwelling for each run on identical
starts before taking differences. For example, the maximum may fall on
different dates. North alone gives N − G and spreading alone gives S − G.
The difference between the combined change and their sum is the interaction
I = C − N − S + G. The default map averages the two orders of applying
the changes, assigning half of I to each. East is always applied last
(F − C), so that term includes its interactions. All three contributions
then sum to F − G. The separate interaction view exposes the two direct
effects and I without allocating it. Frequency uses percentage points.
The tradeoff subset selects homes with more hits and a lower maximum
in F than G on complete starts in the selected period.

### Separating the steps within spreading

The same script generates six more annual controls per pollutant at
`data/scenarios/air-placement/`. Each row represents one hall. Replay this
sequence once at the original center and once with the common northward
translation (prefix the control names with `north-`). Keep the eastward
translation out of both paths. The five configurations for each path are

1. Start from the grid at the selected center, including its hub location.
2. In `compact`, form three parallel east–west rows. For Lima each holds
   38 main generators at approximately 6.52 m pitch. Align the row centers
   on the main centroid's meridian and space them by the grid pitch of 15 m.
   This isolates repacking the array, including the change in linear density.
3. In `apart`, use the three inferred row centers. Preserve each source's
   signed distance along its row and keep the rows parallel to the x axis.
   Separating the halls includes displacements along both axes.
4. In `turned`, use the inferred main coordinates exactly, rotating the
   rows about their centers by approximately 1.2° toward north from east.
   Coordinates in every deck are rounded to centimeters.
5. End at `spread` or `north-spread` by moving only the auxiliary unit
   to its inferred relative position, approximately 315 m away.

For each complete-start statistic, take differences between successive
configurations at each home. The first path sums to S − G, the second
to C − N. Their equal-weight mean recovers the spreading contribution in
the translation experiment. A single start uses the same arithmetic on
that start's peaks. The eastward shift plays no part in this subtotal.
This is a sequential allocation. Interactions are attributed to the later
step and the attribution is conditional on the chosen order and compact
spacing. The optional tradeoff filter still compares F to G for both paths.

### East–west versus north–south hall separation

The same script also runs `ew`, `ns`, `north-ew` and `north-ns` for each
pollutant. The endpoints from the row experiment already supply two
corners of a two-factor comparison. At each center define the following
four configurations in the local east/north coordinate system.

| Corner | Main generator x | Main generator y |
| --- | --- | --- |
| K (compact) | compact | compact |
| X (ew) | apart | compact |
| Y (ns) | compact | apart |
| A (apart) | apart | apart |

Use matching unit IDs, unchanged row order, east–west orientation, pitch,
rates and stack parameters. Hold the hub at its grid slot for that center.
The controls are geometric projections. They need not be practical hall
sites. In particular Y retains the actual northing difference of the two
nearly aligned rows. Do not collapse them onto each other or reassign rows
to minimize translation. Neither factor is a shift of the whole site.

Compute each statistic first per dwelling over identical complete starts
(or one selected start). East–west alone is X − K and north–south alone is
Y − K. Their interaction is A − X − Y + K. Average each isolated change
with its corresponding second-step effect (A − Y for east–west and A − X
for north–south). These directional contributions add to A − K. Average
over the original and north-shifted centers to recover the Hall spacing
component of the preceding experiment. Neither subtraction of maxima nor
averaging of effects implies coincident peak hours. The cohort filter
remains based on F and G, independently of the four corners.

### Wind and start attribution for the directional peak gap

For each dwelling, group by the larger absolute directional contribution
after averaging the two orders and the selected centers. Keep signs when
taking means. The east–west contribution minus north–south reduces to X − Y.
Positive differences mean the north–south-only maximum is lower. A home
can have a larger absolute contribution from an increase, so counts by
magnitude and counts by signed advantage answer different questions.

For each center separately take maxima over complete starts in the period.
Assign X − Y to the peak wind of the higher isolated maximum. Split this
amount equally among all complete starts attaining that stored maximum,
using each window's stored winning hour. Ignore equal maxima. Weight both
centers equally in the combined view. Keep the denominator fixed when
filtering wind direction, speed, three-hour start block, start day, exact
start or peak hour. With filters cleared the signed contributions recover
the period gap exactly up to floating point rounding. Wind is from the
surface record in degrees from north. The reported hour is the beginning
of the model hour in local standard time. These allocations describe which
windows contain extremes. They are neither probabilities nor a simulation
of interventions on weather.

### Same-hour row overlap

Run `uv run python scripts/air_plumes.py` after the annual placement series.
Select the 25 largest positive mean X − Y gaps across both centers over
all complete starts. At each center take the union of the two isolated
layouts’ winning hours at those buildings. Replay each hour in both layouts
with ME STARTEND (hour ending), the original receptors and a 20 m grid
extending at least 200 m beyond these buildings and sources. Keep emissions,
conversion, meteorology and all sources together. Add SO SRCGROUP for
each consecutive main row and the auxiliary unit. Read five concurrent
POSTFILEs. Require the groups to sum to ALL at every node and building,
and check the winning totals against annual values at published precision.

The deflated JSON holds row-major grids from southwest, one byte per
node per group times a common frame scale. The map blends row colors
by concentration and interpolates between nodes. Building figures use
separate discrete outputs to six decimals. The sum beyond the strongest
main row excludes the hub and describes simultaneous contributions.
A same-hour drop can exceed the drop between annual maxima when another
hour takes over. These are hypothetical placements under observed weather.
The exercise does not isolate wind speed from other meteorological changes.

Each frame records an input digest. The index binds the payload to all
four parent indexes, including deck, weather quality and series hashes.
The exporter omits stale replays. This fixed sample is independent of
monthly, center-specific and conditional rankings.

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
