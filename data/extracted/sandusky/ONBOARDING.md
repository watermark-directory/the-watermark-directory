# Onboarding — Sandusky · Perkins Twp (sandusky)

Living record for the Sandusky · Perkins Twp watershed point (basin: sandusky), scaffolded by `watermark onboard`. Check items as you complete them; the site is **not** promoted (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`) until the gate is clear.

## Dimension coverage

- [x] **Hydrology** — onboard reach connectors (low-flows, corridor DDF, SSURGO HSG, climatology)
- [x] **Economics** — county baseline, RSEI toxics, consumer energy, grid profile
- [ ] **Data-center activity** — extracted permits/records + entity graph (corpus extraction; seed proposals via `watermark onboard --research`, #247)
- [ ] **Civic records** — per-site subdivisions registry + meeting minutes/agendas (feeds record; scaffolded empty, evidence-gated)
- [ ] **Per-jurisdiction GIS** — parcels/zoning connector (the known lift; see docs/onboarding.md)

## Last onboard run

| step | status | output |
|---|---|---|
| scaffold | ok | created 6 dir(s); 6 README(s) |
| civic-registry | ok | reference/subdivisions/sandusky/subdivisions.yaml |
| derive-low-flows | ok | reference/hydrology/low-flow-7q10.derived.yaml |
| corridor-ddf | ok | reference/hydrology/sandusky/atlas14-corridor-ddf.yaml |
| ssurgo-hsg | ok | HSG C/D; matches profile (dual group: drained C / undrained D; record it verbatim and let pre_drainage_condition/post_drainage_condition resolve it) |
| climatology | ok | reference/hydrology/sandusky/nasa-power-climatology.yaml |
| basin-screen | ok | 0/31 dischargers screened (0 violations, 0 tight) |
| econ-baseline | ok | reference/economics/sandusky/baseline.yaml |
| rsei | ok | reference/rsei/sandusky/inventory.yaml |
| consumer-energy | ok | reference/eia/sandusky/consumer-energy.yaml |
| demand-pressure | skipped | no disclosed facility, or its IT load is entirely [open] |
| grid-profile | ok | reference/eia/sandusky/grid-profile.yaml |

## Reference-value review (2026-12-21, #1283)

Method: `watermark onboard sandusky` re-run live into a clean checkout of `main` (a fresh git
worktree, whose git-ignored connector cache was therefore empty), so every value was fetched from its
source, then `git diff` against the committed files. All eight regenerated outputs were rewritten
by the run and none differs. What the onboard run does not regenerate was checked by hand.

| value | source checked | result |
|---|---|---|
| `hydrology/sandusky/nasa-power-climatology.yaml` | NASA POWER climatology API | identical |
| `hydrology/low-flow-7q10.derived.yaml` | USGS NWIS daily values | identical |
| `hydrology/sandusky/atlas14-corridor-ddf.yaml` (20 depths) | NOAA HDSC PFDS point query, PDS English depths | identical (the onboard step failed on a local TLS error; fetched directly with curl) |
| `economics/sandusky/baseline.yaml` | BLS QCEW + Census ACS | identical |
| `rsei/sandusky/inventory.yaml` | EPA RSEI v2.3.12 bulk tables (448 MB) | identical |
| `eia/sandusky/consumer-energy.yaml`, `grid-profile.yaml`, `demand-pressure.yaml` | EIA API v2 + EIA-861 | identical (they already carry EIA's revised 2025 Ohio figures, 161,909 GWh retail) |
| `air/sandusky/met-stations.yaml` | NOAA ISD history + IGRA station list (`watermark air stations`) | identical: KLPR surface, White Lake MI upper air |
| SSURGO dominant HSG | NRCS Soil Data Access | `C/D`, matches the profile |
| demand-pressure arithmetic | profile IT load | recomputes: 480 MW IT x PUE 1.3 = 624 MW (band 437 x 1.1 = 480.7 to 524 x 1.5 = 786); 624 x 8,760 x 0.9 = 4,919.6 GWh/yr; 3.04% of Ohio retail |
| IT load and generator count | final PTI P0137086 Groups 1-4 | 14 + 28 + 63 + 77 = 182 units x 3.0 MW = 546 MW; 0.88 / 0.80 / 0.96 x 546 = 480 / 437 / 524 MW, labelled `[inference]` |
| `nwis_sites` 04199000, 04199155 | USGS NWIS site service | names and drainage areas (371, 22.1 mi²) match |
| `rsei_fips` / `econ_fips` 39043 | Census TIGERweb | Erie County, Ohio |
| `eia861_utility_number` 13998 | live grid-profile pull + OPSB 26-0527-EL-BLN | Ohio Edison Co |
| `parcel-assemblage.geojson` | Erie County auditor CAMA layer, live | every attribute matches (owner, deeded name, 128.6567 ac, class, land use, sale fields, appraisal, legal description); geometry identical (zero symmetric difference, 129.647 ac planar both); the ownership scan still returns exactly one parcel |
| `zoning_url` / `PERKINS_ZONING_SCHEMA` | Perkins Township zoning layer, live | 32-01325.000 reads I-2 (wired in this review) |
| `lmp_usd_mwh` 45.84 (ATSI, pnode 116013753) | PJM Data Miner 2 | **not attested live**: the key was rejected (HTTP 401). It matches the recorded fixture (`tests/fixtures/economics/pjm_lmp/62605ace3de17f2f.json`, 45.8444 over 8,760 h, fetched 2026-06-21), which keeps only the reduced mean |

Findings, none of which changes a published number:

- **Two profile citation strings were stale and are corrected.** `operator_citation` and
  `disclosure_citation` still tagged the OPSB 26-0527-EL-BLN naming of Aligned and of Ohio Edison
  `[reference]` "not yet read"; the register has carried it `[verified]` (LoN pp. 1-2) since #1385.
- **The profile's `design_lat/lon` is labelled "city centroid" but is a named point.** 41.4489,
  -82.7080 is the GNIS coordinate for Sandusky; the Census place centroid is 41.4565, -82.7143,
  about 1 km away. The NOAA and NASA values match their sources at the committed point.
- **The Perkins zoning layer is dated 2019-05-23.** Its owner field predates Aligned, so owners are
  taken from the auditor layer only (recorded in the schema's caveats).
- **Profile placeholders stay honest absences, not values**: pre/post/developed cover, the NOAA
  24-h fallback, the toxics bounding box, the two supply gages and passby flows are `TODO` / zero,
  each tagged `[open]`, pending a water-balance model for the site.
- **This machine builds `dist/` about 33 MB larger than CI** (497 vs 464 MB for the same
  `main`), so the deploy budget is judged on CI's measurement, not a local one (see the PR).

## Review gate (blocking)

- [ ] Every written reference value is reviewed against a cited source (no fabricated values). **Reviewed 2026-12-21, attested except one value; see Reference-value review above.** Every connector output was re-pulled live into a clean checkout with an empty cache and is byte-identical to the committed file; the profile constants, parcel geometry and derived values were checked by hand. **Not attested: the PJM ATSI LMP (45.84 $/MWh).** The PJM key in this environment was rejected (HTTP 401), so it could only be matched to the recorded fixture, which keeps the reduced mean and not the hourly rows. The box stays unticked until that value is re-pulled live.
- [x] SSURGO dominant HSG matches the profile, or the SiteProfile is updated with a citation. (C/D over the committed Aligned parcel, 2026-12-18, #1375; profile updated with the citation)
- [x] basin-screen coverage is sane for this site's receiving waters. Reviewed 2026-12-21: `0/31 dischargers screened` is the correct answer, not a gap. The campus's sanitary flow goes to the City of Sandusky WPC (Ohio EPA PTI DSWPTI-251011, 0.0079 MGD design), whose outfall 001 discharges "approximately 1900 feet north into Sandusky Bay" (`../oepa/sandusky/2PF00001.npdes.yaml`). A bay is an embayment whose mixing is set by lake level and seiche, so a river 7Q10 there would be a category error (`data/reference/echo/sandusky-wwtp.potw.yaml` caveats; profile `plant_receiving`). The 2026-12-20 Ohio EPA portal search found no process or cooling-water discharge authorization for the campus. Still `[open]`: Mills Creek, which takes the campus's industrial stormwater (2GR02489\*AG Outfall 001), is ungaged and has no 7Q10 in the corpus. It carries stormwater only, so it is not a low-flow dilution case today.
- [x] A per-jurisdiction County/City GIS connector exists (the known lift — see docs/onboarding.md). Parcels: `ERIE_PARCEL_SCHEMA`, the Erie County auditor CAMA layer (#1375). Zoning: `PERKINS_ZONING_SCHEMA`, Perkins Township's parcel-level layer, wired 2026-12-21 (#1283); field names from the live layer-0 metadata, 32-01325.000 reads I-2. That layer was last edited 2019-05-23 and its owner field predates the Aligned transfer, both recorded as caveats. Flood: national FEMA NFHL. The City of Sandusky's own zoning is not wired; the campus is outside the city.
- [x] Civic registry: enumerate the county's meeting-holding bodies for 'sandusky' from a committed roster into data/reference/subdivisions/sandusky/subdivisions.yaml; run `watermark --site sandusky subdivisions discover` and fold confirmed platforms in BY HAND (discovery is read-only). An empty registry does not make record live. **Filled 2026-12-21:** 30 bodies, each cited by `grounded_from` to one of eleven committed captures under `data/documents/sandusky/reference/` (`filename-map.yaml`). Erie County publishes no directory of officials, so the Board of Elections elected-officials roster grounds every city, village, township and school board (names and office lines, no cadence); the county's pages ground the commissioners' office and the Erie Regional Planning Commission (4th Thursday, 5:00 P.M., as needed); Perkins Township's own pages ground its trustees, its Zoning Commission (second Monday, 4:00 P.M.) and its BZA (third Monday, 4:00 P.M.); the City of Sandusky's ground its Commission (2nd and 4th Mondays, 5:00 pm). The commissioners' cadence (Res. No. 26-01, a PDF) was read but not committed, so it stays null. `subdivisions discover` folded in by hand: discovery proposed the wrong body's minutes page for the Perkins and Sandusky zoning bodies, so each body's own page is recorded.
- [x] Self-research first pass reviewed (2026-12-21, below).
- [x] PROMOTION DONE 2026-12-21: `status: live` + `selectable: true` in `data/sites.yaml`, then `watermark sites sync` (#1283). Readiness at promotion: tier `reference`; backdrop, facility, places, record and inquiry all `live`.

## Self-research (Phase 5; #247) — 2026-12-21

`watermark onboard sandusky --research` step, run on its own (26 turns, $2.11, 5 proposals):
`data/research/onboard-sandusky-sandusky-perkins-twp-data-cente-2026-12-21/`. Triage:

- **The agent read Lima's graph through the per-site tools** (`entities`, `timeline`,
  `hydrology_*` ran under `WATERMARK_SITE=lima`). It says so itself and attributes nothing from
  them to Sandusky; everything it reports about Sandusky comes from files it read directly.
- **Nothing it states contradicts the record.** Its facility, incentive, air-permit, OPSB and
  water summaries restate `data-centers.md` with the same tags.
- **F8 (stale 3.8 MGD note in `2PF00001.npdes.yaml`) — done**: the warning is marked resolved.
- **F9 (Perkins / Erie GIS connector) — done**: `PERKINS_ZONING_SCHEMA` (review gate, above).
- **Kept as open questions, already on the register's pull list**: F3 file the nine Ohio EPA water
  instruments in the vault (#1384); F4 OPSB 26-0527 Staff Report for the MW behind 155 / 540 MVA;
  F5 the VAP file (Aligned's own read 2026-12-25, #2364; the prior owner's still unread); F6 the
  KBI → Aligned deed and the Erie County water-service record (#1382, #1384).
- **New, not acted on**: F1 register a Sandusky River mainstem gage (basin-level, and never to be
  aliased to the bay or Mills Creek); F2 whether Mills Creek can carry a drainage-area 7Q10;
  F7 an Aligned entity graph from SOS filings; F10 a watch on a Title V application for facility
  0322022037. Each is a future issue, not a promotion blocker.
