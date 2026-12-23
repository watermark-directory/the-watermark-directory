# AERMOD — engine provenance & binary sourcing

**Status:** live. Deck generation and output parsing (#1178), the committed-run path the bundle
reads, and a pinned toolchain build (`mise run aermod-build`). **No run is committed yet** for
any site: the meteorology is not produced, and how its surface characteristics are chosen is an
open decision (see [What a run still needs](#what-a-run-still-needs)).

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
| `aersurface` | derives surface characteristics from NLCD land cover | no — depends on an open decision |
| `aerminute` | folds 1-minute ASOS winds into the hourly record | no |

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
  release. The flags are EPA's minus `-static`, which macOS cannot link.
- **The build is not EPA's executable.** A gfortran build on another architecture can differ
  from EPA's reference executable in the last digits. EPA publishes test cases with expected
  output (`aermod_test_cases.zip`, 489 MB); running them is the only evidence a local build
  reproduces the reference.
- `.aermod/build.json` records what was built (version, source hash, compiler, flags, binary
  hash). A committed run copies that block into its manifest.

CI never builds any of this. The export calls no engine.

## Committed runs

A concentration computed at export time can never be published: CI gates every committed bundle
with `watermark export --check`, CI has no engine, and so an export that ran AERMOD would never
match one that did not. A result is therefore an **artifact**, written once where the engine
exists and read by every export after it.

```bash
watermark --site lima air run            # needs the engine and the met pair; writes the artifact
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
  these with the same code a live run uses.

`aermod.out` is not committed (megabytes of receptor tables); its hash is.

**What is refused at write time.** A non-zero exit, no message summary, any fatal error, a
missing or short plotfile, no version banner, a `.sfc` whose header names other stations than
the deck, and a met directory with no `met.yaml`. `met.yaml` is the modeller's account of the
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

A stale run is marked, not refused. An upstream correction (a re-read permit rate, a parcel
edit) must be able to land without an engine; what it must not do is leave a concentration
standing that was computed from the superseded input. The bundle re-export that the correction
forces is what shows the air chapter dropping back to `partial` in the diff. A plotfile whose
hash no longer matches its manifest, or a met file under `data/reference/air/<site>/met/` that
differs from the one the run read, makes the run stale the same way.

The published configuration is fixed in one function (`runs.published_deck`): permit load-point
rate, every NAAQS period the pollutant has, flat terrain, ±2.5 km at 100 m. `watermark air run`
takes no modelling options, so it cannot write a run the export would not read.
`watermark air dispersion` remains the exploratory live verb (`--no2-conversion`,
`--terrain-dir`); nothing it computes is committed.

Tests build runs from **synthetic plotfiles** written to a temp directory. A manifest marked
`synthetic: true` is honoured only from an explicit `WATERMARK_AIR_RUNS_DIR` override, and a
test fails if one is ever committed under `data/`.

## Met & terrain inputs (#1179)

A real AERMOD run also needs **AERMET-processed** surface (`.SFC`) and profile (`.PFL`) met
files, and (for elevated terrain) **AERMAP** receptor elevations. The #1179 connectors stage
both; what reaches the deck so far:

- **Met stations are wired** (AQ-16/17): each fleet site commits its AERMET stations at
  `data/reference/air/<site>/met-stations.yaml` (`watermark air stations`), and the deck's `ME`
  pathway names them — `SURFDATA` (WBAN), `UAIRDATA` (WMO), the met year, `PROFBASE` (the
  surface station's elevation) and METPREP's `<site>.sfc` / `<site>.pfl`. The `.sfc`/`.pfl`
  themselves are AERMET output the modeller produces: METPREP needs land-use surface
  characteristics that are not modeled here.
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

## What a run still needs

Beyond the binary, a run for a site needs one year of AERMET output for its committed stations
(`data/reference/air/<site>/met-stations.yaml`). Lima and Portsmouth both use 2023.

| Input | Lima | Portsmouth | Source |
| --- | --- | --- | --- |
| Hourly surface (ISHD) | KAOH, WBAN 04850 | KHTS, WBAN 03860 (Huntington WV, 36.6 km) | NCEI ISD, `pub/data/noaa/2023/` |
| Upper air (IGRA v2) | Wilmington OH, WMO 72426 | same | NCEI IGRA `data-por` |
| 1-minute ASOS winds (optional) | KAOH | KHTS | NCEI DSI-6405, via AERMINUTE |
| Surface characteristics | at the KAOH tower | at the KHTS tower | **undecided — see below** |

`watermark air aermet` already pulls the surface and upper-air files and stages a runstream. That
runstream was written for the three-stage AERMET (it ends at `MERGE`); AERMET 21112 and later
have two stages, so it has to be brought to the pinned version's layout before it can run.

AERMET's second stage needs three values for the land around the measurement site, by wind
sector and by month or season: **albedo**, **Bowen ratio** and **surface roughness length**.
Roughness drives mechanical turbulence, so for a low release like a generator stack it moves the
near-field peak directly. Nothing in the permit record supplies them. They are a modelling
choice, and whichever way it is made is recorded in `met.yaml` and printed in the run's caveats.

| Option | What it is | Standing of the choice |
| --- | --- | --- |
| A. AERSURFACE at the met tower | EPA's AERSURFACE over NLCD land cover, impervious surface and canopy: roughness within 1 km of the tower by sector, Bowen ratio and albedo over a 10 km square | `[derived]`: a deterministic EPA tool over a federal dataset, at the place the guidance prescribes (Appendix W 8.4.2(b); Implementation Guide 3.1). Its own inputs (moisture class, snow cover, airport sectors, NLCD year) are stated beside it |
| B. AERSURFACE at the facility | the same tool, centred on the campus | `[inference]`: a departure from the guidance, which allows an application-site domain only for Bowen ratio and albedo and only with a justified protocol. Useful as a sensitivity run beside A, not instead of it |
| C. Published table values | the seasonal values EPA tabulates per land-use class, picked by reading the land use around the tower; one sector | values `[reference]`, their selection an `assumption`. No NLCD and no AERSURFACE build, and the weakest footing: the first question is why AERSURFACE was not used |
| D. A bracket | two runs, a low-roughness and a high-roughness set, published as a range | `[inference]`, but robust to the choice: the reader sees how much the answer depends on it. Doubles the run time |

Whatever is chosen, the published concentration stays `[inference]`: the stack geometry is
assumed and no background is added. The choice decides something narrower, which is whether the
meteorology under that concentration follows EPA's prescribed method or stands on a judgement.

Three limits hold under every option and are stated in the caveats. One met year is modeled,
where a regulatory demonstration takes five years of NWS data (Appendix W 8.4.2(e)). Whether an
airport 13 km (Lima) or 37 km (Portsmouth) away represents the facility is `[open]`. The
published deck is flat terrain, which is a larger simplification at Portsmouth, in the Ohio
River valley, than at Lima.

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
