# Onboarding — Wright-Patterson AFB (wpafb)

Living record for the Wright-Patterson AFB watershed point (basin: great-miami), scaffolded by `watermark onboard`. Check items as you complete them; promotion is the `status`/`selectable` edit in `data/sites.yaml` (done 2026-12-21; see Promotion review).

WPAFB is the **downstream terminus of the Mad River corridor** (Urbana → Springfield → **Dayton/WPAFB**) and the **richest node** of the Miami expansion — the SW-Ohio analog to Lima's JSMC / tank-plant defense nexus, and the **only Miami site that already carries a corpus thread**. Two distinctive choices are baked into the profile and both are correct: it is the network's **first UTM 16N site** (`hydro_utm_epsg=32616`; the base at ~84.05°W is *west* of the 84°W meridian, not in zone 17 like the other Miami sites), and its economic/toxics unit is **Montgomery County (Dayton metro, FIPS 39113)** even though the base straddles Greene + Montgomery (see the economics caveat below). The water story here is deliberately **groundwater** — the Great Miami / Mad River Buried Valley sole-source aquifer + a documented TCE/PFAS plume — **not** the surface-7Q10 dilution screen the other sites run.

## Dimension coverage

- [~] **Hydrology** — corridor-DDF + climatology connectors ran (WPAFB-specific, cited; Atlas-14 24h 2-yr 2.71 in → 100-yr 5.45 in). The surface receiving-water screen is **both blocked and the wrong screen**: blocked because there's no Great Miami / Mad River 7Q10 (the derived table is Maumee mainstems only — none of the three WPAFB gages 03270000/03270500/03263000 has a low flow; this run's `derive-low-flows` also hit a transient USGS 503, but the shared Maumee file is already committed and unchanged) and no WWTP ingested (`plant_receiving={}`); the *wrong* screen because the load-bearing risk is the **Buried Valley sole-source aquifer + the TCE/PFAS plume** (`[inference]`/`[reference]` in the profile — **to-verify**, not yet findings). SSURGO skipped (no footprint → HSG B stays `[inference]`).
- [x] **Economics** — Montgomery County baseline + consumer-energy ran (high-confidence: pop 535,528, 248,053 jobs). **CAVEAT (a real one):** the defense Professional/Scientific/Technical signature is **invisible in this unit** — Montgomery NAICS 54 LQ **0.81** (not elevated), NAICS 51 (Information) LQ **0.90** (near national). The defense-supplier concentration the WPAFB thesis rests on (NAICS 54 LQ **2.11**) lives in **adjacent Greene County**, which **Xenia (#444)** already covers. The straddle splits coherently — Greene/Xenia = the defense-employment cluster (the contractor bedroom communities), Montgomery/WPAFB = the well-field + plume + Dayton-metro toxics — but a reader of WPAFB's baseline alone would wrongly conclude "no defense concentration." A two-county treatment is filed as a follow-up. RSEI toxics ran (Montgomery Co, 141 facilities / 111 scored — the Dayton-metro toxics mass; top by modeled Score: EFTEC North America + Delphi Energy & Chassis Vandalia); grid-profile ran on the now-pinned serving utility **Dayton Power & Light** (AES Ohio, EIA-861 #4922; PJM/PUCO; verified from the EIA-861 2024 Service_Territory).
- [~] **Data-center activity** — self-research first pass run (#247); **the only Miami node with an existing corpus thread — but as published record, not a primary instrument.** The corpus carries the **regulated/air-gapped DoD cloud** variant: written testimony §8 "Ohio defense footprint" + `cloud-consumer-candidates.yaml` (Google Distributed Cloud air-gapped IL5/IL6, the **Air Force Rapid Sustainment Office** a named early customer, **GDIT + Google Public Sector** at Exercise Mobility Guardian 2025) — analyst-built from published record (Google Cloud blog, Breaking Defense, Defense One, GDIT) and explicitly **entity-level, not tied to a sited facility** (`docs/legal/mandamus-analysis.md:495`). `[verified]` there is **no primary deed, SOS shell, or permit** of a sited data-center facility here. **Method note:** this is the defense-cloud *customer* register (legitimately WPAFB's relevance), **not** the Lima Bistrozzi land-assembly graph, which is not bridged in.
- [ ] **Per-jurisdiction GIS** — Montgomery County parcels / City of Dayton zoning connector (the known lift), **plus the WPAFB federal enclave as its own register** (federal/military land won't appear in county CAMA — cf. Lima's `UNITED STATES` parcel-owner). Flood = national NFHL (wired).

## Last onboard run (2026-06-22, `--research`)

| step | status | output |
|---|---|---|
| scaffold | ok | per-site dirs + READMEs |
| derive-low-flows | error | transient USGS 503; shared `low-flow-7q10.derived.yaml` (Maumee mainstems) already committed, unchanged |
| corridor-ddf | ok | reference/hydrology/wpafb/atlas14-corridor-ddf.yaml |
| ssurgo-hsg | skipped | footprint missing: extracted/wpafb/bosc-site-footprint.yaml |
| climatology | ok | reference/hydrology/wpafb/nasa-power-climatology.yaml |
| basin-screen | ok (Maumee) | 7/129 dischargers — the Maumee inventory; **no Great-Miami coverage** |
| econ-baseline | ok | reference/economics/wpafb/baseline.yaml (Montgomery Co 39113) |
| rsei | ok | reference/rsei/wpafb/inventory.yaml — 141 facilities (111 scored) |
| consumer-energy | ok | reference/eia/wpafb/consumer-energy.yaml |
| grid-profile | ok | reference/eia/wpafb/grid-profile.yaml — Dayton Power & Light #4922, PJM |
| self-research | ok | research/onboard-wpafb-wright-patterson-afb-data-center-a-2026-06-22/ |

## Self-research (Phase 5; #247) — 2026-06-22

`watermark onboard wpafb --research` (claude-opus-4-8, 30 turns, $1.09). Findings + manifest in
`data/research/onboard-wpafb-wright-patterson-afb-data-center-a-2026-06-22/`.

**Bottom line.** WPAFB is registered + half-seeded but **not promotable**, and it is unusual on both
load-bearing dimensions: data-center activity is **documented (but only as published record, no sited
facility)**, and the receiving-water screen is **the wrong screen** until reframed to groundwater.

- **Receiving-water screen — reframe to groundwater (the defining WPAFB task).** The surface 7Q10
  screen is blocked (no Great Miami / Mad River low flow; no WWTP), but more importantly it is not
  WPAFB's water story. The load-bearing risk is the **Great Miami / Mad River Buried Valley Aquifer**
  (a US-EPA designated sole-source aquifer the Dayton municipal + WPAFB production well fields draw on)
  plus a documented **TCE / PFAS groundwater plume** on that same drinking-water aquifer. **Both are
  asserted in the profile as `[inference]`/`[reference]` with no primary cited source in the corpus —
  treat as to-verify, not findings** (likely sources: US-EPA SSA designation; the Air Force IRP/CERCLA
  record, ATSDR, OEPA).
- **Data-center activity — published-record DoD cloud, not a sited facility.** The distinctive variant
  is regulated/air-gapped **DoD cloud (IL5/IL6)**, documented in the corpus as published record and
  explicitly entity-level (not tied to a sited facility). The analytical frame is the testimony's
  **government-cloud premium** (~20-30% above commercial) and the **structurally-barred-local-tenants**
  argument (an IL5/IL6 enclave cannot host a local hospital, bank, or county). There is no primary
  instrument of a sited facility — the open work is to confirm/expand the published thread and, only if
  one is sited, pin a parcel; otherwise record a flat no-primary-record finding.
- **Economic-unit caveat.** Choosing Montgomery (39113) for the well-field/plume/metro-toxics context
  makes the defense Prof-Sci-Tech concentration (which lives in Greene, LQ 2.11 — Xenia #444) invisible
  in WPAFB's own baseline (Montgomery NAICS 54 LQ 0.81). Decide whether WPAFB needs a two-county
  (Greene + Montgomery) treatment so the defense signature the thesis depends on is visible.
- **Grid is unpinned at AES Ohio / DAY.** Montgomery County is AES Ohio (Dayton) territory — pin the
  EIA-861 utility + PJM zone (likely DAY) before publishing any grid figure (Ohio, so the cross-state
  connector axis isn't re-triggered).

**Proposals — all 5 filed** as sub-issues of #442 (none moot — the run knew the site was registered;
the missing-artifacts work is done by this PR): verify the sole-source aquifer + TCE/PFAS plume (the
groundwater screen); extend `derive-low-flows` to the Great Miami / Mad River + ingest the WPAFB/Dayton
WWTP NPDES; resolve the economic-unit scope (two-county Greene + Montgomery); complete the connector set
(RSEI 39113 + pin the utility/EIA-861/PJM zone — **DONE**: RSEI ran (141 fac/111 scored) + utility pinned
to DP&L #4922/PJM); and the data-center activity sweep (confirm the DoD-cloud
thread + scan for a sited facility).

## Batch progress (2026-07-02, #463–#467)

- **#461 / #466 grid (DONE).** DP&L / **AES Ohio #4922** registered in `watermark.grid.utility._UTILITY_GRID`
  (holding company **The AES Corporation (AES Ohio)**, PJM **DAY** zone) — the WPAFB + Xenia grid profiles
  now carry a specific holding-company citation instead of the generic EIA-861 fallback. The requested
  Ohio-hardcoding re-scan of the grid/econ connectors came back **clean** (no AEP leak; the utility
  registry falls back gracefully for unlisted numbers).
- **#465 economic unit (DONE — Montgomery-only + cross-ref note).** No multi-FIPS code change; instead a
  durable `SiteProfile.econ_unit_note` field, surfaced by `economics.baseline.build_baseline` into the
  committed baseline `note`, states the Greene/Montgomery straddle plainly and points the reader at the
  Xenia (Greene 39057) baseline for the defense-supplier concentration (NAICS 54 LQ 2.11). So a reader of
  the Montgomery-only unit is no longer misled into "no defense concentration."
- **#464 WWTP (DONE, connector-sourced).** `plant_receiving` populated from the committed EPA ECHO
  Great-Miami inventory: **Fairborn WRC** (OH0025062, 6.0 MGD → Mad River; at the base's northern edge on
  WPAFB's abstraction reach 03270000) + **Western Regional WRF** (OH0026638, 20.0 MGD → Great Miami River).
  Dayton WRF (72 MGD) + Tri-Cities North (11.2 MGD) stay `[open]` — ECHO returned no receiving_water;
  passby minimums pending the OEPA fact sheets. **RESOLVED 2026-12-22 (#464):** both permits are
  committed (`oepa/wpafb/1PF00000.pdf`, `1PD00020.pdf`) and both name the **Great Miami River** —
  Dayton at RM 76.11, Tri-Cities at RM 86.45 — so the `great-miami` ECHO overlay now supplies the
  receiving water and both screen. Neither modification fact sheet states a stream low flow.
- **#464 low-flow reaches (DONE — derived: Mad River near Dayton 178.05 cfs, Great Miami at Dayton
  217.77 cfs, `low-flow-7q10.derived.yaml`).** The WPAFB at-Dayton reaches
  (**03270000** Mad River near Dayton, **03270500** Great Miami at Dayton) were added to
  `hydrology.basin._MAINSTEM_GAGES` with non-colliding aliases (the Urbana/Sidney precedent). Their 7Q10s
  populate on the next connectivity-permitting `derive-low-flows` run (this environment can't reach USGS —
  same transient-503 situation recorded above).
- **#467 / #460 / #463 scaffolds (DONE as sourced skeletons; web pass to-run).** Committed and catalogued:
  `extracted/wpafb/data-centers.md` (DoD-cloud thread from the corpus + the flat no-sited-facility scan +
  instruments to pull), `extracted/xenia/data-centers.md` (flat-no-activity prior + instruments), and
  `extracted/wpafb/groundwater-screen.md` (the buried-valley sole-source aquifer + TCE/PFAS plume overlay,
  each claim pinned to the primary instrument that must verify it — EPA SSA record, AF IRP/CERCLA, DoD
  PFAS, ATSDR, OEPA — and kept **to-verify, not findings**). The live web research (parcel/SOS/permit +
  primary-source verification) is the remaining pass.

## Promotion review (2026-12-21, #1272)

Readiness on the committed bundle before and after this review: tier `reference`; backdrop,
facility, places, record and inquiry all `live` (`web/sites/wpafb/manifest.json`). The sections
above are the 2026-06/07 onboarding record and are kept as written; where they disagree with this
review, this review is current. Three PRs carried the review's work: #2349 (civic registry),
#2350 (leads, the #1399 watch and the #1400 posture layer), and the promotion PR.

**Read this site as a federal installation, not a campus.** WPAFB's `facility` is the enclave
(`FacilityKind.FEDERAL_INSTALLATION`, #1664): IT load, gensets and cooling are forbidden at the type
level, its land is the DoD MIRTA boundary rather than a CAMA parcel, and its toxics row is reduced
against its own reporting county (Greene, 39057), not the site's `rsei_fips` (Montgomery, 39113).
Checklist items that assume a parcel layer or an IT load are marked as such below, not ticked.

### Reference-value review

Method: `watermark onboard wpafb` re-run live into a fresh git worktree of `main` (git-ignored
connector cache therefore empty), plus `watermark --site wpafb derive-low-flows --site-gauges`,
`watermark --site wpafb enclave` and `watermark --site wpafb lmp`; then `git diff` against the
committed files. What the runs do not regenerate was checked by hand.

| value | source checked | result |
|---|---|---|
| `hydrology/wpafb/nasa-power-climatology.yaml` | NASA POWER climatology API | values identical; the `meta.subject` label now reads "Dayton · WPAFB" (from `data/sites.yaml`), regenerated file committed |
| `hydrology/wpafb/atlas14-corridor-ddf.yaml` (20 depths) | NOAA HDSC PFDS point query, PDS English depths | identical (the onboard step failed on a local TLS error; fetched directly with curl) |
| `hydrology/low-flow-7q10.derived.yaml` | USGS NWIS daily values | identical |
| `hydrology/wpafb/low-flow-7q10.site-gages.derived.yaml` | USGS NWIS daily values, LP3 | identical: 03270000 178.05, 03270500 217.77, 03263000 67.88 cfs |
| `economics/wpafb/baseline.yaml` | BLS QCEW + Census ACS | identical |
| `rsei/wpafb/inventory.yaml` (Montgomery 39113) | EPA RSEI v2.3.12 bulk tables (448 MB) | identical |
| `rsei/wpafb/enclave.yaml` (one-facility reduction, Greene 39057) | same RSEI bulk, `build_enclave_rsei` | identical: 45433SDDSFDEPAR, Score 9,862.9, 1,837,521.2 lb, 1994–2022 |
| `eia/wpafb/grid-profile.yaml` | EIA API v2 + EIA-861 | identical: Dayton Power & Light Co #4922, 13,817.6 GWh, 540,836 customers |
| `eia/wpafb/consumer-energy.yaml` | EIA API v2 | **refreshed**: EIA revised its 2025 Ohio figures (residential 16.96 → 16.9 ¢/kWh; retail sales 161,934 → 161,909 GWh; residential gas 13.85 → 13.93 $/Mcf), and the connector now writes the series points. Regenerated file committed |
| `wpafb/federal-land.geojson` | DoD MIRTA, live | geometry identical (zero symmetric difference); FEATURENAME, USAF, `Act`, not joint. UTM-16N area recomputes 5,230.4 ac, −36.2% against the FFA's ~8,200 |
| `wpafb/enclave.yaml` water | EPA SDWIS, live | identical: OH2903412 (16,551 served, 479 connections) and OH2903312 (11,034, 545), both active CWS on groundwater |
| `wpafb/enclave.yaml` wastewater | EPA ECHO | permit status attested from the ECHO Detailed Facility Report captured 2026-12-21 (`data/documents/wpafb/watch/echo-dfr-OH0010243.json`): both permits Effective, FRS 110001987958. **Not attested: the 1.152 MGD reported average flow.** `watermark enclave`'s ECHO call returned HTTP 429 for the whole session |
| `wpafb/enclave.yaml` record figures | `cercla-ffa-1991.epa.yaml` against the FFA PDF's text layer | ~8,200 acres, ≥58 disposal sites, 3 well fields / 17 supply wells, 5 air-stripping units, NPL 54 FR 41021: all read in the source |
| `nwis_sites`, gauge names | USGS NWIS (the live re-derivation) | 03270000 Mad River near Dayton, 03270500 Great Miami at Dayton, 03263000 Great Miami at Taylorsville |
| `rsei_fips` / `econ_fips` 39113; `tri_county_fips` 39057 | live Census/BLS pulls; RSEI facility row | Montgomery County; the enclave's TRI row is in Greene |
| `hydro_utm_epsg` 32616 | longitude −84.0494 | west of 84°W, so UTM zone 16 |
| `design_lat/lon` 39.8261, −84.0494 ("base centroid") | MIRTA polygon | inside the base; 0.97 km from the polygon's centroid (39.8174, −84.0507). A named point, not the geometric centroid; NOAA/NASA values match at the committed point |
| `lmp_usd_mwh` 46.42 (DAY, pnode 34508503) | PJM Data Miner 2 | **not attested**: the key was rejected (HTTP 401, #2343), and unlike ATSI/AEP there is no recorded DAY fixture to match it to |

Findings:

- **`groundwater-screen.md` was stale** (still "no primary cited source in the corpus" for claims
  #1397 verified). It carries a dated status block now; the text below it is kept as written.
- **`cercla-ffa-1991.epa.yaml` overstated its reach.** It called the 1991 FFA the verified
  instrument behind the "TCE/PFAS" plume and tagged it `pfas`. The FFA names TCE among the VOCs in
  the supply wells and predates PFAS entirely. Both notes now say so, and the `pfas` tag is
  dropped; the PFAS half rests on `regulatory-watch.md`.
- **`hsg_citation` now records the SSURGO measurement** (item 2), without changing the letter.
- **Western Regional WRF is screened against the downstream Hamilton gauge** (03274000, 7Q10
  407.67 cfs; 13.17:1, ok). The at-Dayton gauge's at-gauge 7Q10 is 217.77 cfs, which would give
  about 7.0:1 `[inference: arithmetic]`. The basin screen does not read the site-gauge file by
  design; recorded, not changed.
- **Profile placeholders stay honest absences**: `parcels_url`/`zoning_url` `TODO`, the cover
  scenarios, the NOAA fallback, the toxics box, the passby flows. Each is `[open]` and nothing
  reads a value from them.
- **The issue's "Fairborn restrictions ~2026-04" is not supported** (#1400); the instrument is
  Res. 38-26 of 2026-08-17. See `data-centers.md` §3.3.

## Review gate (blocking)

Walked 2026-12-21 against `docs/onboarding.md` §4 (#1272).

- [ ] Every written reference value is reviewed against a cited source (no fabricated values). **Reviewed 2026-12-21, attested except two values; see Reference-value review.** Every connector output was re-pulled live into a clean checkout with an empty cache: all are identical except the EIA consumer-energy revision, whose regenerated file is committed. The enclave geometry, water systems, RSEI row and record figures were checked against their sources by hand. **Not attested:** (1) the PJM DAY-zone LMP, $46.42/MWh (PJM key rejected, HTTP 401, #2343; no fixture to match); (2) ECHO's 1.152 MGD reported average flow for the base's permits (ECHO throttled every request, HTTP 429). The box stays unticked until both are re-pulled live.
- [ ] SSURGO dominant HSG matches the profile, or the SiteProfile is updated with a citation. **Not met, and recorded.** There is no development footprint or parcel geometry, so onboard skips the step. Run by hand over the only committed geometry, the MIRTA boundary, SSURGO gives no stable dominant group: grid 8 → B (6 rated points), grid 12 → C (16), grid 16 → C 9 / B/D 8 / B 6 / C/D 4 (27 rated of 70 sampled); most points fall on unrated urban or made land. The profile keeps `B` as `[inference]`, and `hsg_citation` now records this measurement. Whether HSG matters at all here is open: it parameterises a development stormwater scenario, and a federal installation with no sited campus has none to run.
- [x] basin-screen coverage is sane for this site's receiving waters. Great Miami inventory, 17/81 dischargers screened, 0 violations, 5 tight (2026-12-21 live run); **19/81, 0 violations, 6 tight after #464** (2026-12-22). Both of the site's own plants are screened: Fairborn WRC → Mad River 17.94:1 (proxy 03269500, Mad River near Springfield, 166.55 cfs, conservative against the at-Dayton 178.05) and Western Regional WRF → Great Miami 13.17:1 (proxy 03274000 at Hamilton; see the finding above). Dayton WRF and Tri-Cities North stayed unscreened for want of a receiving water in ECHO until #464 supplied it from their permits: **Dayton WRF 3.66:1 tight**, **Tri-Cities North 23.52:1 ok**. ⚠️ Both are read against the Hamilton proxy (03274000, 407.67 cfs), which sits far downstream of both outfalls and so overstates their dilution. Against the nearer derived gages: Dayton WRF 1.95:1 at Great Miami at Dayton (217.77 cfs), still tight; Tri-Cities 12.57:1 at Dayton and 2.58:1 at Troy (03262700, 44.75 cfs, upstream), which would read tight. No gage sits at either outfall, and neither permit states its own 7Q10, so which reach stands in is an open modelling choice `[open]`, not a finding. The site's defining water screen is groundwater (the sole-source aquifer and the plume), which no surface screen models; it is carried as record (`groundwater-screen.md`, `regulatory-watch.md`), not as a number.
- [x] A per-jurisdiction County/City GIS connector exists, **read for a federal enclave**. Parcels: `gis_parcel=None` is the correct answer, not a gap. The base is off the tax rolls, so no CAMA layer will ever hold it; its land path is the DoD MIRTA register (`watermark.connectors.federal`, `reference/wpafb/federal-land.geojson`), which is what makes `places` live (#1664). Zoning: `None`; a federal enclave is outside municipal zoning, and with no sited campus there is no parcel for a Dayton or Montgomery County layer to zone. The Montgomery County and Dayton layers are not wired, and nothing reads them. Flood: national FEMA NFHL. This item is ticked on the enclave reading; for a data-center campus it would be unmet.
- [x] The civic registry is enumerated (`data/reference/subdivisions/wpafb/subdivisions.yaml`, #2349). 58 bodies, each `grounded_from` one of 23 committed captures (`data/documents/wpafb/reference/filename-map.yaml`). The Montgomery County BOE roster anchors the site's county (no cadence); the Greene County BOE list grounds the enclave's Greene neighbours with cadences; 13 cadences grounded, 45 null. Not enumerated: the Greene County RPCC and the Montgomery County Land Bank (their hosts refused capture). `subdivisions discover` ran read-only; **its platforms are not folded in yet** (every row `platform: unknown`), which is a follow-up.
- [x] Self-research first pass reviewed (Phase 5, 2026-06-22; groundwater reframe, the entity-level DoD-cloud thread, the economic-unit caveat; all 5 proposals filed as sub-issues of #442).
- [x] PROMOTION DONE 2026-12-21: `status: live` + `selectable: true` in `data/sites.yaml`, then `watermark sites sync` (#1272). Readiness at promotion: tier `reference`; backdrop, facility, places, record and inquiry all `live`. Items 1 and 2 are open as recorded above; promotion is the user's call on that record.
