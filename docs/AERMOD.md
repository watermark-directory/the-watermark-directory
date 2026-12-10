# AERMOD — engine provenance & binary sourcing

**Status:** live (deck generation + output parsing, #1178); the vendored binary and
AERMET/AERMAP met/terrain inputs (#1179) are an operator step, documented below.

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
- else `aermod` on `PATH`.
- else nothing → `aermod_available()` is `False` and `run()` degrades to
  `AermodResult(available=False)`, exactly like `swmm_available()`. Deck generation and
  plotfile parsing stay fully testable **without** the binary (that's what CI exercises).

The binary is **not committed** to the repo (platform-specific, ~MB Fortran build, and the
corpus tree is evidence — not a place for third-party executables). It is an operator-
provided artifact, the way AERMET-processed met is.

## Obtaining and pinning the binary

1. Download the current AERMOD release from EPA SCRAM
   (<https://www.epa.gov/scram/air-quality-dispersion-modeling-preferred-and-recommended-models#aermod>).
   Record the **version stamp** (e.g. `23132` — AERMOD versions are `YYDDD` Julian dates)
   and the SCRAM download date; the version banner is echoed in every `aermod.out` and
   captured into `AermodResult.engine_version`.
2. Either use EPA's precompiled executable for your platform, or build from the published
   Fortran source with a Fortran compiler (`gfortran`), per EPA's `aermod_readme`. Pin the
   exact source zip you built from (filename + SCRAM date) alongside your deployment.
3. Point `WATERMARK_AERMOD_BIN` at the resulting `aermod` (or `aermod.exe`) and make it
   executable. Confirm with `watermark`'s engine probe (or a bare `aermod` run in a scratch
   dir with a valid `aermod.inp`).

Pin the **version stamp** in your run provenance so a concentration result is reproducible:
regulatory AERMOD is version-sensitive, and a re-run under a newer engine is a *different*
model, not a refresh of the old one.

## Met & terrain inputs (deferred — #1179)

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
  real engine would be an invented input, which the corpus discipline forbids. The
  end-to-end test skips until a validated canned pair (or the #1179 connector) exists.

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
