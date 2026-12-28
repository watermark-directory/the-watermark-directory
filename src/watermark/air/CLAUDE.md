# CLAUDE.md — `watermark.air`

Air-quality & backup-generation dispatch modeling (epic #1172). The direct sibling of
[`watermark.hydrology`](../hydrology/CLAUDE.md): a **Tier-0 analytic emissions inventory**
(this package) escalating to a **Tier-1 AERMOD dispersion** engine
([`air/aermod/`](aermod/CLAUDE.md), #1178 — deck generation + binary wrapper built, gated
behind Tier-0). Defers to the root [`CLAUDE.md`](../../../CLAUDE.md).

The investigable question: when grid reliability stress forces the "emergency" diesel
backup fleet into runtime, what is the air burden — and does forced generation breach the
**synthetic-minor NSR caps** the permit was engineered to stay under?

- **Tag every quantity with provenance** (`ProvenancedValue`, reused from
  `watermark.hydrology.model`). AP-42 factors are `reference` (a published prior, *not* a
  fact about the site); permit rates/caps are `document`; the grid→runtime bridge and the
  runtime band are `assumption`/`[inference]`; tonnages are `derived`.
- **Two emission-factor sources, reconciled** (`emissions.py`): **AP-42 §3.4** (generic
  prior, the `#1175` model default) vs the **site air permit** certified rates.
  `reconcile()` reports the ratio — AP-42 "uncontrolled" runs ~15–75% hot vs a Tier-2
  engine, which is the point of carrying the permit cross-check. The AP-42 table is
  committed under `data/reference/air/emission-factors/` (regenerable from the cited EPA
  PDF; not connector-fetched).
- **Load regime is not optional** (`LoadRegime`). A genset's per-hour emissions depend on
  load: readiness testing is `idle` (≤25% load), a reliability dispatch carries real load
  (`load`, >25%). The permit isolates both points and the cap is tracked against them —
  so `baseline_scenario` (idle testing) is **compliant**, while a sustained forced
  dispatch at load can breach. Never model testing at full-load rates (it false-breaches).
- **The scenario runner defaults to the `permit` basis** (`scenario.py`), not AP-42:
  it carries both load points and is the source the synthetic-minor cap is tracked
  against, so the cap-exceedance check is faithful. AP-42 (`factors_basis="ap42"`) is the
  conservative cross-check, at `load` only. (The `#1175` *factor model* stays AP-42-primary
  per its reconciliation — a separate concern from the compliance question.)
- **The cap check obeys three rules** (#2096/#2097/#2098/#2110 — each was a live bug):
  1. **Cumulative.** The cap is a rolling-12-month total over the permitted units, so a
     dispatch is measured as *testing baseline + dispatch* (`PollutantTonnage.annual_tpy`),
     never dispatch alone; `tpy` keeps the net-new figure. `cap_breach_runtime` subtracts the
     testing baseline before dividing.
  2. **The fleet the cap covers.** The profile's `genset_count` is the identical data-hall
     fleet; every other unit in the permit's rate table rides along as
     `GensetEmissionFactors.auxiliary`, at its own rate — the rows the permit rates separately
     (Lima's P115 HUBGEN) and any units of the fleet's own row the profile does not count.
     Lima models 114 + 1. A pollutant is computable only if **every** row has a figure for it:
     a fleet tonnage that left a row out would read low against the cap. Portsmouth models
     94 + 103: its cap is "P001 through P197 combined" and its profile counts the 94 units of
     the two planned buildings, so 92 more units of the same row ride along
     (`AuxiliaryUnits.shares_fleet_rate` — covered by the cap, **not** "rated separately") with
     the two smaller ratings. There the scope can decide the verdict on its own (18 hr of
     dispatch is over the NOx cap for 197 units and at 54% of it for 94), so `evaluate`'s note
     says the tonnage is the permitted build-out and puts the profile's fleet alone beside it.
  3. **No permit ⇒ `unknown`, never compliant.** Without wired caps every pollutant is
     `cap_status="unknown"` and `any_cap_exceeded` is `None`. The ledger likewise never falls
     back to another site's permit: `_burden_air` resolves only through the active campus's
     `air_permit_relpath`.
- **The permit's limits are read in the form the permit states them** (`permit.py`,
  `read_permit_limits`). A synthetic-minor permit caps tons and then says how tons are counted,
  and the network's permits do that two ways. **Hours at load** (Lima, Portsmouth, and Fort Wayne since its 2026 modification): a table of
  per-unit `lb/hr` at ≤25% and >25% load, one row per unit range, so a mixed-rating fleet is
  several rows. **Fuel use** (Sandusky, Springfield, Fort Wayne's superseded 2024 permit): `lb/gal` factors times gallons
  burned. A fuel-use permit counts gallons, not hours, so a tonnage per engine-hour exists only
  where the record **also states the unit's hourly fuel burn** and the permit fixes one factor
  (Sandusky licenses Groups 3-5 against alternate engine models: a range, not a factor). Then
  the per-engine figure is `gal/hr x lb/gal`, tagged `derived`. Otherwise the pollutant is
  **not computable**: it is left out of `factors`, named in `not_computable` with the missing
  figure, and nothing stands in — not Lima's rate, not AP-42 (a separate, `reference` basis),
  not a burn rate worked out from heat input or from the ratio of two caps. Supplying one of
  those is an evidentiary decision for a person, recorded in the extraction, not a default here.
  **The permit-limits contract** — the structured extraction fields the reader takes (it never
  parses prose; `mechanism_text` is carried verbatim for a human):
  - the limits block: `action.facility_wide_limits`, else top-level `facility_wide_limits`,
    else `limits`;
  - caps: `nox_tpy` (or `nox_tpy_combined`), `co_tpy`;
  - hours at load: `per_engine_rates_lb_per_hr: {<unit range>: {nox_le_25pct_load,
    nox_gt_25pct_load, co_le_25pct_load, co_gt_25pct_load}}`, or `{nox, co}` for a unit the
    permit rates at one point;
  - fuel use: `<nox|co>_emission_factors_lb_per_gal: {le_25pct_load: {<key>: factor |
    {<model>: factor}}, gt_25pct_load: {...}}`, where `<key>` is a unit range or `group_<N>…`
    resolved through `emission_unit_groups.groups`; and, only where the record states it,
    `fuel_use_gal_per_hr: {<key>: {le_25pct_load, gt_25pct_load}}`.
  A table the extraction lacks is a line in `PermitLimits.gaps`. The PDF may carry it, and
  transcribing it is a **reviewed re-extraction** read off the page image, never an edit made to
  get a site wired. Portsmouth's Tables 1-2, Sandusky's CO Tables 3-4 and Fort Wayne's D.1.3
  formula were added that way on 2026-12-23; what is left in `gaps` for Sandusky and Fort Wayne
  is what their permits do not state (an hourly fuel burn). Fort Wayne's TSD does tabulate
  vendor gal/hr, for two candidate engines at five loads, and it is recorded under
  `tsd_appendix_a` — deliberately **not** under `fuel_use_gal_per_hr`, because picking the
  engine and the load row that stand for a whole bin is the assumption the model refuses to
  make. That TSD also prints the two compliance factors under the opposite headings from
  Condition D.1.3; the extraction keeps both and follows the condition. **All of that is the
  2024 permit.** The one in force (`48840f.idem.yaml`, #1450) counts hours at load and reads with
  no gap. It is still unwired: wiring it publishes Fort Wayne's air-scenario and dispersion feeds,
  and that needs its own review.
- **A cap the permit supports no tonnage for is undetermined, never passed.** `evaluate` leaves
  that pollutant out of `emissions`, says why in `note`, and reports `any_cap_exceeded=None`
  unless something that was computed is over. On the AP-42 cross-check of such a site the
  dispatch tonnage exists but the testing baseline does not, so the row keeps `cap_tpy` and
  reads `cap_status="unknown"` (or `exceeded` when the dispatch alone is over — a lower bound
  over a cap is over it). **Lima and Portsmouth are wired** (test-enforced): each other peer's
  reason is the comment beside its facility in `sites/_profiles.py`.
- **No new grid work** (`dispatch.py`): consume `watermark.grid` interchange outputs
  (`net_import_hours_fraction`, `peak_import_need_mw`, `import_dependent_at_peak`).
  The grid→runtime magnitude is `[inference]` (the escalation fraction) and stays so until
  the real reliability-triggered event is captured (#1174). For PJM's comfortable window
  the BA-wide band is small and honestly says so — don't inflate it.
- **Event-anchored calibration** (`calibration.py`, #1174 → the Tier-0 half of #1182):
  #1174 captured a real event — the PJM §202(c) order (`data/extracted/grid/*.event.yaml`).
  The calibration reads it and dimensions the runtime band by the order's **verified
  authorization window** (`runtime = window_hours × duty_fraction × events_per_year`),
  a firmer anchor than the abstract fraction. Discipline: the window is `[verified]`/
  `[derived]`; the intra-window **duty** stays `[inference]`, and the annual **recurrence** is the record's
  count unless overridden (then `[inference]`);
  and `facility_dispatch_confirmed` stays **False** — the order is RTO-wide and names no
  facility, so this never asserts a specific fleet ran (omission over invention).
  The high band is `[derived]` **only** at one event a year at full duty; any other recurrence
  makes it an `assumption`, and no surface calls it a "verified ceiling" (AQ-14). A record with
  no bounded window loads as `None`, never a 0-hour event; timestamps keep their zone; and the
  facility-dispatch linkage is matched by its full key shape, not a `facility_` prefix (AQ-23).
  **The window and the recurrence come from the record** (AQ-13): only orders marked
  `backup_generation: true` dimension it (Order 202-26-32 directs generating units and is named
  in `other_orders`, not counted); every such bounded window is kept as a set and measured by
  their union; the statutory emergency window rides beside it with its end date **inclusive**
  (June 29 through July 3 is 120 h, not 96); and an extension the record did not capture is
  listed in `uncaptured_extensions`, never used. `events_per_year` defaults to `None` = the
  record's count (one event, `derived`, "a floor, not a forecast"); a number is an `assumption`.
- **Testing hours come from the permit** (AQ-12): `baseline_runtime` reads the permit's
  `engine_hour_conditions.non_emergency_hr_per_yr` (Lima: 100 hr, `derived` — the fleet at its
  whole allowance, an upper bound since the permit requires no testing), and falls back to the
  generic 40 CFR 60.4211(f) / NFPA 110 100 hr only as a labelled `assumption`. Every scenario
  carries `hour_checks` against the permit's non-emergency cap and PTE basis (500 hr). A dispatch
  over the non-emergency cap is **conditional**: whether hours under a grid emergency order count
  as emergency operation is `[open]`, and the check's `meaning` says so — never "lost emergency
  status".
- **AP-42's bases are stated, not silently mixed** (AQ-25): the per-engine citation says the
  shaft-output factor is applied to the electrical rating (a few percent low; no generator
  efficiency is on record), VOC is TOC-as-CH4 x 0.91 standing in for regulatory VOC, and the PM
  size split's basis is in `ap42_factors`'s docstring. `evaluate` / `cap_breach_runtime` refuse
  injected factors rated for another site's engines, since fleet and caps always come from the
  active site. The connectors keep a sentinel a sentinel: ISD's 22000 ceiling is
  `ceiling_unlimited`, a mid-year station move is kept in `positions`, and an IGRA sounding
  with a missing hour has `time=None` (its `date` still drives AERMET's `XDATES`).
- **Provenance follows the basis, not the citation.** The engine rating's tag comes from
  `SiteFacility.genset_rating_basis` — Fort Wayne's rating, derived from engine output, is an `assumption`
  though it cites an air permit (AQ-11). `reconcile()` refuses factor sets at different load
  points or ratings (AQ-10).
- **Site-agnostic.** Engine rating, fleet count, permit rates, and caps resolve from the
  active site's `SiteFacility` / permit extraction — never hardcoded to Bistrozzi/Lima. A
  site with `facility=None` has no fleet: the loaders return `None` (grid-backdrop only,
  per the readiness layer). The air-permit path is `SiteFacility.air_permit_relpath` (**#1180**,
  wired): `emissions._permit_path` resolves it per-site (Lima sets `permits/4132514.epa.yaml`);
  a facility-bearing site that hasn't wired its own (`air_permit_relpath is None`) refuses cleanly
  rather than inheriting another site's rates/caps.
- **Tier-1 AERMOD engine** (`air/aermod/`, #1178) **is built**: the deck builders + the
  binary wrapper (located on disk, degrades when absent) + plotfile parsing + the NAAQS
  concentration screen (`aermod/dispersion.py`, **#1182**). Stack geometry is `assumption`
  (the permit redacts engine specs as CBI) unless the site discloses it via
  `SiteFacility.genset_stack_*` (`inp.stack_params_from_profile`, **#1180**); the emission
  rate is grounded. See [`aermod/CLAUDE.md`](aermod/CLAUDE.md) and
  [`docs/AERMOD.md`](../../../docs/AERMOD.md).
- **NAAQS screen** (`aermod/dispersion.py`, **#1182**): `run_dispersion` /
  `run_calibration_dispersion` build the deck, run the (absent-degrading) engine, and screen the
  peak concentration per averaging period against the committed NAAQS reference table
  (`data/reference/air/naaqs/naaqs.yaml`, `reference`). Screening only: the whole permitted
  fleet, one `POINT` per unit (#2099), but no monitored background, so a peak under the
  standard is a lower bound, not a clearance; a peak over it flags a full demonstration.
  The calibration run is event-anchored (permit load-point rate, cited to the captured order);
  the window is `[verified]`, facility dispatch stays `[open]`. **The bundle reads a committed
  run, never the engine** (`aermod/runs.py`, contract 2.18.0; `run.parts`, 2.19.0):
  `watermark air run` writes one where the engine exists, and the export publishes it only
  while its deck hash still equals the deck the current permit, fleet and profile generate. No
  run, or a stale one ⇒
  `available=False`, empty screens, and `any_naaqs_exceeded=None` — the deck + NAAQS basis are
  real, no concentration is fabricated, and nothing screened is never a pass (`False` means a
  period was compared and none is over; per-period `exceeds_naaqs` obeys the same rule on both
  feeds). The study's air chapter follows the same rule:
  it is `data` only when **every** pollutant the site screens has a current run, and says which
  does not (`impact_study.dispersion_flags`); a stale pollutant keeps its table rows, peak
  withheld.
  The screen compares **ambient air** at the **statistic the standard's form names** (AQ-08/09):
  in-property receptors (inside the facility parcels — an `assumption` fenceline) are modeled
  but not screened, with the in-property peak kept beside the ambient one. Each short-term
  period reports its form's rank from `naaqs.yaml` (8th-highest daily-max 1-hr NO2, H2H CO,
  …), and NOx runs as `POLLUTID NO2` with ARM2 by default. See `aermod/CLAUDE.md`.
- **AERMET/AERMAP preprocessing connectors** (`connectors/`, #1179) **are built**: the AERMOD
  met/terrain input layer, under the same offline/cache/committed-fixture discipline as
  hydrology (`connectors/_cache.py` → `AirOfflineError`, fixtures at
  `tests/fixtures/air/<connector>/`). Three live pulls — `isd.py` (NOAA ISD hourly surface,
  the AERMET SURFACE/ISHD input), `igra.py` (NOAA IGRA v2 upper-air soundings, the AERMET
  UPPERAIR input), `ned.py` (USGS 3DEP/NED DEM raster, the AERMAP terrain input; a raster, so
  it follows `gis/raster.py`'s fixture-GeoTIFF discipline, **not** the JSON cache) — and two
  emitters, `aermet.py` (surface + upper-air → AERMET-ready files + a two-stage runstream)
  and `aermap.py` (DEM → bilinearly-sampled receptor/source elevations + an AERMAP control
  file). CLI: `watermark air aermet` / `watermark air aermap`. **No fabricated meteorology:** the
  staged runstream stops after Stage 1 — the METPREP surface characteristics (albedo/Bowen/
  roughness) are a modelling choice, so METPREP is a commented template unless the caller
  passes a `MetPrep` naming an AERSURFACE table; the `.SFC`/`.PFL` and the AERMAP hill-height
  scale come from the **binaries** (#1178). Sampled
  elevations are a deterministic DEM read, tagged `[derived]`. Per-site station IDs are
  `SiteProfile.air_surface_station` / `air_upperair_station` (**#1180**, `PROFILE_SETTINGS_FIELDS`
  → the `air_*` `Settings` knobs), and **every fleet site pins both** (AQ-16, test-enforced),
  copied from its committed derivation `data/reference/air/<site>/met-stations.yaml`
  (`watermark air stations`, `air.met_stations`): the nearest ISD station with a WBAN whose
  met-year recovery meets the floor, and the nearest WMO-network IGRA station with soundings
  that year. Picks are `[derived]`; representativeness is `[open]`. The surface elevation is
  the **ISD record's**, not the station history's (they differ; AERMET checks it, W43).
  AERMET's `LOCATION` takes a numeric id (WBAN; WMO for IGRA, which lists no WBAN), positive
  coordinates with **N/S/E/W suffixes** (it ignores signs), and — for upper air, from AERMET
  24142 — the sonde's elevation from the IGRA list (User's Guide §3.3.4 / §3.4.4.1). AERMET's GMT field resolves in order (AQ-05): an explicit
  `--utc-offset` / `utc_offset=`; else the **standard-time** offset of the stations' IANA zone —
  `--timezone`, or the site's (`air_met_timezone`, else the state's when the whole state keeps
  one zone — Ohio; split-state Indiana pins it). The site's zone holds only for the site's
  stations: a `--surface-station`/`--upperair-station` override refuses without its own
  `--timezone`/`--utc-offset`. Only a direct `write_aermet_inputs` call with neither falls back
  to longitude/15 (wrong by an hour across most of Ohio), logged and marked VERIFY in the runstream. The IGRA level parser follows the v2 readme (WSPD cols 47-51 →
  `[46:51]`) and is pinned to verbatim NOAA records — don't "fix" it to `[45:50]` (#2101).
  The terrain domain — and the published dispersion field — centre on
  `air.domain.air_domain_center`: the facility's committed parcel centroid (`derived`), the
  hydrology loop centroid only as a logged `assumption` substitution (AQ-20), +
  `air_terrain_halfwidth_deg`. AERMAP reads geographic NED itself and `ANCHORXY` is the UTM
  identity (User's Guide §3.2.7); `write_aermap_inputs` refuses a compressed or non-UTM-projected
  DEM rather than staging one AERMAP can't read (AQ-19). `watermark air aermap --screening` stages the screening deck's own receptors and sources for
  AERMAP, and `air dispersion --terrain-dir` models ELEV terrain from the binary's output (AQ-17;
  see `aermod/CLAUDE.md`). Without one the run is flat terrain + the committed or canned met.
- **`watermark air met` makes a site's meteorology** (`metbuild.py`): AERMINUTE → AERSURFACE →
  AERMET with the pinned tools, written to `data/reference/air/<site>/met/` with a `met.yaml`
  that hashes every input. It takes **no modelling option**: the tower position, anemometer
  height, ice-free-wind date, AERSURFACE settings and AERMET options are read from the committed,
  cited `data/reference/air/<site>/met-inputs.yaml`, and a site without one is refused. Add a
  site by writing that file from sources, never by copying another site's values. Two silent
  failures are refused in code: AERMET compares the 1-minute file's station id with the surface
  id **as text**, so a WBAN with a leading zero (KAOH 04850) drops the 1-minute winds with only
  a `W56` (the runstream writes the id without the zero, and `build_met` fails on `W56`); and
  AERSURFACE's table must not be named `aersurface.out`, its own echo file. The suite never
  sees the developer's `data/cache/air` (`conftest._no_local_air_cache`): the connectors read
  the cache before a fixture, so a real pull would otherwise replace the trimmed fixtures.
- **Feeds / CLI / ledger** (**#1181**, wired): the bundle exports `air-scenarios` (Tier-0) +
  `air-dispersion` (Tier-1) feeds (`site/export.py`, contract 1.17.0, facility+permit-gated);
  `watermark air scenarios|calibrate|dispersion` (`cli/air.py`, alongside `aermet`/`aermap`)
  is the thin CLI; `ledger._burden_air` now cites the modeled cap-exceedance from the committed
  air scenario (degrades to the static permit fact when unmodeled).
- **Status.** The epic's threads have landed: the Tier-0 inventory + dispatch + event-anchored
  calibration, the #1179 AERMET/AERMAP connectors, the #1182 NAAQS dispersion screen, the #1180
  profile stack/permit/met knobs, the #1181 feeds/CLI/ledger wiring, and the committed-run path
  with its pinned toolchain (`mise run aermod-build`, checked against EPA's test cases by
  `mise run aermod-validate`). CI still runs no engine, by design: it reads committed runs.
  **Lima and Portsmouth each have a committed NOx and CO run**, on 2023 AERMET meteorology with
  AERSURFACE characteristics at the met tower (`docs/AERMOD.md`). A change to a permit, the
  fleet, a profile's stack or parcels, or the meteorology marks the run stale; re-run it with
  `watermark --site <slug> air run` on a machine with the build. `air run` splits a deck's
  receptors across several AERMOD executions by default (`--parts`, `aermod/split.py`) and
  commits the same artifact one execution would; the four committed runs were each made as one.
