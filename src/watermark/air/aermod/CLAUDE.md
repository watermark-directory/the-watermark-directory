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
  meaningless. The **array layout** (`FleetLayout`, a uniform grid) is an `assumption` like the
  stack geometry: no record places the stacks. Caveats come from one function,
  `dispersion.screening_caveats`, for both feeds, and each says **which way** it moves the
  answer: omitting background biases LOW (so a pass is a lower bound, never a clearance);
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
  pip wheel (unlike `pyswmm`). Resolution: `WATERMARK_AERMOD_BIN` → `aermod` on `PATH` →
  nothing. Absent ⇒ `AermodResult(available=False)`, mirroring `swmm_available()`; deck
  generation + plotfile parsing stay testable without it (that's what CI runs). Provenance /
  version pinning: [`docs/AERMOD.md`](../../../../docs/AERMOD.md).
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
  an unvalidatable invented input violates corpus discipline; the end-to-end test skips until a
  validated `.sfc`/`.pfl` pair exists.
- **Site-agnostic.** Emission rate, fleet, and (future) stack data resolve from the active
  site's profile / permit extraction via `watermark.air.emissions` — never hardcoded to
  Lima/Bistrozzi.
