# Onboarding — Wilmington (wilmington)

Living record for the Wilmington watershed point (basin: little-miami), scaffolded by `watermark onboard`. Check items as you complete them; the site is **not** promoted (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`) until the gate is clear.

## Dimension coverage

- [x] **Hydrology** — onboard reach connectors (low-flows, corridor DDF, SSURGO HSG, climatology)
- [x] **Economics** — county baseline, RSEI toxics (Clinton Co, 21 facilities / 13 scored; top = Stanley Works), consumer energy, grid profile pinned to **Dayton Power & Light** (AES Ohio #4922, PJM/PUCO; EIA-861 2024 Service_Territory — the Wilmington Air Park LSE)
- [~] **Data-center activity** — self-research first pass run (#247, 2026-06-22). `[verified]` **zero** Wilmington / Clinton-County records in the corpus — a flat no-data finding, *not* evidence none is proposed. `facility=None`. Sweep register + load-driver record committed: `data-centers.md` (#519 / #891) — the Air Park comparator thread + the six-instrument load-driver pass (JobsOhio, AES Ohio DAY-zone interconnect, OEPA air/NPDES, recorder/SOS, Port Authority), all `[open]`/to-run. **Method note:** the Lima/Allen Bistrozzi land-assembly graph is **not** bridged in.
- [x] **Per-jurisdiction GIS** — **parcels and zoning both wired to county/city layers** (#1470, superseding the #887 substitute). `gis_parcel` = `CLINTON_PARCEL_SCHEMA` (`clinton_gis`) — the Clinton County GIS Department's `cntyparcelsRealPropData_gdb` layer 0, the full auditor CAMA join (owner, deed instrument, conveyance date + consideration, appraised values, legal description, tax district). It **replaced** the #887 OGRIP statewide substitute, which is owner-redacted *and* reports a null `CurrentTo` for Clinton — it could name no grantee, so the whole corridor was invisible through it. `gis_zoning` = `WILMINGTON_ZONING_SCHEMA` — the City's published districts via CCRPC `ProposedZoning9` layer 0 (13 districts, polygon-only, city limits only). Flood = national NFHL (wired).

## Last onboard run

| step | status | output |
|---|---|---|
| scaffold | ok | created 6 dir(s); 6 README(s) |
| derive-low-flows | ok | reference/hydrology/low-flow-7q10.derived.yaml |
| corridor-ddf | ok | reference/hydrology/wilmington/atlas14-corridor-ddf.yaml |
| ssurgo-hsg | ok | HSG C; matches profile (was `skipped` for want of committed parcel geometry — #1470) |
| climatology | ok | reference/hydrology/wilmington/nasa-power-climatology.yaml |
| basin-screen | ok | 7/129 dischargers screened (1 violations, 2 tight) |
| econ-baseline | ok | reference/economics/wilmington/baseline.yaml |
| rsei | ok | reference/rsei/wilmington/inventory.yaml — 21 facilities (13 scored) |
| consumer-energy | ok | reference/eia/wilmington/consumer-energy.yaml |
| grid-profile | ok | reference/eia/wilmington/grid-profile.yaml — Dayton Power & Light #4922, PJM DAY zone (AES Ohio holding co, #888) |

## Batch follow-up (2026-07-03) — #516 / #519 / #886 / #887 / #888 / #891

- **#888 grid** — grid-profile `serving_utility` enriched to the `_UTILITY_GRID[4922]` citation (The AES Corporation (AES Ohio) holding co; PJM **DAY** transmission zone). Utility number + BA + LMP zone all cited.
- **#516 / #886 low-flow** — upstream Little Miami reach at Oldtown (`03240000`) added to `basin._MAINSTEM_GAGES`, bracketing the ungaged Todd Fork with Milford (`03245500`); the drainage-area-ratio method + instruments-to-pull documented in `low-flow-screen.md`. Receiving water = Todd Fork → Little Miami (HUC 05090202); WWTP → Lytle Creek (NPDES OH0028134, cited). `[open]` the specific drainage areas (StreamStats / NWIS) and the `hydrology_balance`/`hydrology_scenario` scope-guard (needs an identified footprint, #887).
- **#887 GIS parcels** — OGRIP Clinton connector wired; footprint geometry `[open]` (no identified site). **Superseded 2026-08-01 by #1470** — see below.
- **#519 / #891 sweep** — `data-centers.md` register + load-driver verification record committed; corpus records zero; six external instruments to-run.

## Places domain (2026-08-01) — #1470

The corridor geometry is committed and `readiness.places` goes **absent → live**. The tier was
already **case** — #1405 derived a site's corpus scope from its slug, which pulled the
`oepa/wilmington` permits into scope and floated `record` to live. Nothing else moves here:
`facility` stays `seeded` (the #1630 documentary-depth rule — the IT load is a floor-area
SCREENING bracket, not a permit) and `story` stays `absent`.

- **`data/reference/wilmington/parcel-assemblage.geojson`** — seven contiguous Clinton County
  parcels, **1,023.764 ac deeded / 1,023.786 ac planar**, in two groups (`corridor_role`): the
  three deeded to **Amazon Data Services, Inc.** (478.885 ac; the 471.609-ac campus tract at
  1488 S US 68 plus two ROW strips, one deed — instrument **2025-00005287**, 2025-12-10,
  **$86,436,000**) and the four rezoned by **O-26-04 – O-26-07** (544.879 ac, ownership
  unchanged — no Ardent/TAC entity holds any of the four, and no Clinton County parcel is held
  under an ARDENT or TAC name; the developer's legal name is unknown, so wider holdings stay
  `[open]`). Their union is a **single**
  polygon whose area equals the sum of the parts, so the register's "~1,000+ ac corridor" is now a
  measurement rather than a sum of press acreages.
- **`data/extracted/wilmington/bosc-site-footprint.yaml`** — the parcel-grounded footprint record;
  `dominant_hsg` **`C`** `[verified]` (SSURGO, grid-stable over the campus at 8×8–16×16), zoning
  **`LI`** `[verified]` for the campus. Building / impervious / developed stay `[open]`.
- **Profile** — `parcels_url` + `gis_parcel` re-pointed to the county auditor CAMA;
  `zoning_url` + `gis_zoning` wired to the City layer; `dominant_hsg` `C` upgraded
  `[inference] → [verified]`; `pre_cover` / `post_cover` / `developed_pervious_cover` set to
  `cropland` / `developed_campus` / `open_space` from the corridor's own auditor land use (all
  seven parcels are Ohio use 110/111, CAUV farmland); `toxic_corridor_bbox` set to
  `(39.400, 39.429, -83.870, -83.833)` — the committed geometry's own envelope rounded outward,
  not a drawn box.
- **Still `[open]`** — the site-plan PDFs and therefore the 9-vs-12 building count (the City
  publishes agendas but no exhibits and no 2026 minutes; the county GIS site-plan layers stop at
  2024 — the pull is an R.C. 149.43 request); the four petitioned tracts' city zoning district
  (the City layer predates their rezoning by nine days); the grantor and recorded easements.
  What *was* obtained from the Planning Commission record: the **2026-01-06** and **2026-03-25**
  agendas, both listing *Property Owner: Amazon Data Services, Inc / Address: 1488 S US 68 /
  Agent: **Bohler Engineering** / Zoning: Light Industrial*. Ingesting those two PDFs is left to
  **#1471** with the rest of the ordinance stack — corpus ingest is that issue's subject.

## Reference-value review (2026-12-21, #1277)

Method: `watermark --site wilmington onboard wilmington` re-run live into a clean checkout whose
connector cache was empty, so every value was fetched from its source (USGS NWIS, NRCS Soil Data
Access, NASA POWER, BLS QCEW, Census, EIA API + EIA-861, EPA RSEI), then `git diff` against the
committed files. What the onboard run does not regenerate was checked by hand against the cited
source.

| value | source checked | result |
|---|---|---|
| `nasa-power-climatology.yaml` | NASA POWER climatology API | identical |
| `atlas14-corridor-ddf.yaml` (20 depths) | NOAA HDSC PFDS point query, PDS depths | identical (the onboard step failed on a local TLS error; fetched directly) |
| `low-flow-7q10.derived.yaml` | USGS NWIS daily values | identical |
| `economics/wilmington/baseline.yaml` | BLS QCEW + Census ACS | identical |
| `rsei/wilmington/inventory.yaml` | EPA RSEI v2.3.12 bulk tables | identical |
| SSURGO dominant HSG | NRCS Soil Data Access | `C`, matches the profile |
| `eia/wilmington/consumer-energy.yaml`, `grid-profile.yaml`, `demand-pressure.yaml` | EIA API v2 | **refreshed**: EIA revised its 2025 Ohio figures (residential 16.96 → 16.9 ¢/kWh; retail sales 161,934 → 161,909 GWh). The committed values were EIA's at pull time; the files now carry the current release |
| demand-pressure arithmetic | `floor_area_screen(1_920_299)` | recomputes: 312.1 MW IT × PUE 1.29 = 402.6 MW; 3,174.1 GWh/yr; 1.96% of Ohio retail |
| `routing.yaml` design flow | Ohio EPA fact sheet 1PD00013.fs p. 3–4 | 3.0 MGD avg / 6.25 peak; PTI #1543170 → 4.5 / 9.0 MGD — matches |
| `lytle creek` 7Q10 | 03244000 LP3 7Q10 × drainage-area ratio | 0.1654 × 9.0/219 = 0.0068 cfs — matches |
| `nwis_sites` + Todd Fork gages | USGS NWIS site service | all five IDs, names and drainage areas match |
| `rsei_fips` / `econ_fips` 39027 | live BLS/Census pulls | resolve to Clinton County, Ohio |
| `eia861_utility_number` 4922 | EIA-861 (live grid-profile pull) | Dayton Power & Light Co |
| `parcel-assemblage.geojson` | Clinton County auditor CAMA layer, live | campus tract and the four rezoned tracts match on owner, acreage, land use and last sale. **The two ROW strips (`290-26-01-12`, `270-13-02-01`) no longer resolve**; see below |

Findings, none of which changes a published value:

- **The two right-of-way strips are gone from the live auditor layer.** An owner search returns only
  the 471.609-ac tract under Amazon. Their legal descriptions read `RES TO BE … ROW 2026DUP`, which
  fits a transfer to road right-of-way in the 2026 duplicate `[inference]`. The committed 478.885-ac
  Amazon total is therefore true **as of the 2026-07-30 extract**, not today; the geometry is a
  dated extract and is left as recorded.
- **`demand-pressure.yaml` carries a wrong generic caveat.** It says the facility draw comes from an
  "air-permit IT load"; Wilmington's comes from the floor-area screen, as the value's own citation
  says. The sentence is written by shared code (`watermark.economics.energy`) into ten sites' files,
  so the fix is a cross-site change, not part of this promotion.
- **The profile's `design_lat/lon` is labelled "city centroid" but is a named point.** The Census
  place centroid is 39.4362, −83.8140, about 1.5 km away; both lie inside the city. The NOAA and
  NASA values match their sources at the committed point.

## Review gate (blocking)

Walked 2026-12-20 against `docs/onboarding.md` §4 (#1277). Promoted the same day.

- [x] Every written reference value is reviewed against a cited source (no fabricated values). Reviewed 2026-12-21; see **Reference-value review** below. Every connector output was re-pulled live into a clean checkout (empty cache) and diffed against the committed file; the profile constants, parcel geometry and derived values were checked against their cited sources by hand.
- [x] SSURGO dominant HSG matches the profile, or the SiteProfile is updated with a citation. (`ssurgo-hsg ok — HSG C; matches profile`; `bosc-site-footprint.yaml` dominant_hsg C `[verified]`, #1470.)
- [x] basin-screen coverage is sane for this site's receiving waters. The site's own plant is screened by `watermark --site wilmington hydro` (Lytle Creek 7Q10 0.0068 cfs vs 4.64 cfs → 0.0015:1 chronic, flagged by the screen), from the `lytle creek` entry in `low-flow-7q10.yaml` (03244000 LP3 7Q10 0.1654 cfs × 9.0/219 mi²) and `routing.yaml`. The basin-wide `basin-screen` does **not** reach it: it now runs over the 37-plant POTW inventory (2 screened), and ECHO records no receiving water for OH0028134. The earlier "7/129, 1 violation" was the pre-#2244 all-NPDES run. The Lytle Creek result is a finding, not a coverage defect.
- [x] A per-jurisdiction County/City GIS connector exists (the known lift — see docs/onboarding.md). (`CLINTON_PARCEL_SCHEMA` auditor CAMA + `WILMINGTON_ZONING_SCHEMA` + national NFHL, #1470.)
- [x] The civic registry is enumerated (`data/reference/subdivisions/wilmington/subdivisions.yaml`). Waived for promotion on 2026-12-20 (Urbana / Troy-Piqua / Fort Wayne precedent); **filled 2026-12-21**: 32 bodies, each cited by `grounded_from` to one of nine committed captures under `data/documents/wilmington/reference/` (`filename-map.yaml`). Clinton County publishes no directory of officials, so the Board of Elections elected-officials roster grounds every city, village, township and school board (names only, no cadence); the county's own pages ground the commissioners (Mon/Wed), the Port Authority (monthly at the Air Park), the RPC (third Tuesday, 6:15 pm), the Rural Zoning Commission and the county BZA. No City of Wilmington page prints a standing cadence for Council, the Planning Commission or the BZA, so those stay null. `subdivisions discover` folded in by hand: the city's bodies are ProudCity/WordPress (the classifier's `granicus` is a false positive), the RPC posts PDFs at `/minutes` for three bodies at once (left without a `records_url` until a body-aware route exists), and neither the commissioners' archive (empty) nor the Port Authority's minutes link (301 to its homepage) yields a document as of 2026-12-21.
- [x] Self-research first pass reviewed (2026-06-22, below).
- [x] PROMOTION DONE 2026-12-20: `status: live` + `selectable: true` in `data/sites.yaml`, then `watermark sites sync` (#1277). Readiness at promotion: tier `case`; facility `seeded` (no air permit on the record as of 2026-12-20 — see `../oepa/wilmington/1GC10581.cgp.epa.yaml`).

## Self-research (Phase 5; #247) — 2026-06-22

- [x] Self-research first pass reviewed (`watermark onboard wilmington --research`; ~$1.0, 30 turns; 5 proposals in `data/research/onboard-wilmington-…-2026-06-22/`). The Little Miami's second tracking point (with Xenia), defined by a single dominant large-load tenant — the **Wilmington Air Park** (ex-DHL super-hub → Amazon Air / ATSG). Receiving water is **Todd Fork → Little Miami** (a National & State Scenic River, the same anti-degradation overlay as Xenia).
- `[verified]` **zero** Wilmington/Clinton-County records in the BOSC corpus as of 2026-06-22 — a flat no-data finding. **Gage gap:** Todd Fork is **ungaged** (the old 03244000 is discontinued; Clinton County has no active gage), so the profile brackets it with the downstream Little Miami integrator (Milford, 03245500) + the upstream Oldtown reach — a drainage-area-ratio adjustment is needed before the at-site screen is trustworthy.
- Proposals filed as sub-issues of **#492**: derive the Little Miami / Todd Fork 7Q10 + re-run basin-screen; document a **drainage-area-ratio adjustment** for ungaged Todd Fork; run the Air-Park data-center sweep; ~~pin the Clinton County EIA-861 utility (grid-profile)~~ **done** — Dayton Power & Light #4922 (AES Ohio), PJM/PUCO, from EIA-861 2024 Service_Territory; stand up the Clinton County GIS connector (situs-verified).
