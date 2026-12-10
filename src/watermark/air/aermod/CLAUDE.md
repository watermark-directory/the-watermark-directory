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
  NOx-as-NO2 biases HIGH.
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
- **Terrain is still FLAT** — the AERMAP half of AQ-17 (#2112) is open: AERMAP has to process
  the screening grid itself before `TERRAIN ELEV` can follow. **Never commit a fabricated
  AERMET met file** — an unvalidatable invented input violates corpus discipline; the
  end-to-end test skips until a validated `.sfc`/`.pfl` pair exists.
- **Site-agnostic.** Emission rate, fleet, and (future) stack data resolve from the active
  site's profile / permit extraction via `watermark.air.emissions` — never hardcoded to
  Lima/Bistrozzi.
