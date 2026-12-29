# Onboarding — Portsmouth · Green Twp (portsmouth)

Living record for the Portsmouth · Green Twp watershed point (basin: little-scioto-tygarts), scaffolded by `watermark onboard`. Check items as you complete them; promotion is the `status`/`selectable` edit in `data/sites.yaml` (done 2026-12-21; see Promotion review).

## Dimension coverage

- [x] **Hydrology** — onboard reach connectors (low-flows, corridor DDF, SSURGO HSG, climatology)
- [x] **Economics** — county baseline, RSEI toxics, consumer energy, grid profile
- [x] **Data-center activity** — the Project Dazzler 404/401/JD file (`permits/dazzler-permits/`), Ohio EPA final air PTI
  P0140356 (`oepa/portsmouth/P0140356.pti.yaml`, facility live, #2256), the Tilted Gate SOS registration, and the
  land-assembly register (`portsmouth/land-assembly.yaml`: the Recorder's index against the auditor's roll, #2256).
  Open questions are on the leads board (`data/site/portsmouth/leads.yaml`).
- [~] **Civic records** — the subdivisions registry is enumerated (38 Scioto County bodies, 2026-12-21; see item 5).
  No meeting minutes or agendas are ingested yet, so it adds nothing to `record`.
- [~] **Per-jurisdiction GIS** — Scioto County **parcels wired** (`SCIOTO_PARCEL_SCHEMA`, the county engineer's OneView
  `ParcelDocuments` layer 0, an ArcGIS 10.3 server read as Esri JSON without paging, #2256): the 26-parcel Tilted Gate
  holding is committed (`reference/portsmouth/parcel-assemblage.geojson`), so places is live. Flood is the national NFHL.
  Zoning is not wired (`gis_zoning=None`): no Green Township zoning layer has been found.

## Last onboard run

| step | status | output |
|---|---|---|
| scaffold | ok | created 6 dir(s); 6 README(s) |
| civic-registry | ok | reference/subdivisions/portsmouth/subdivisions.yaml |
| derive-low-flows | ok | reference/hydrology/low-flow-7q10.derived.yaml |
| corridor-ddf | ok | reference/hydrology/portsmouth/atlas14-corridor-ddf.yaml |
| ssurgo-hsg | ok | re-run 2026-12-21 over the committed holding (#2256). The default 8x8 grid ties B 8 / C 8 of 21 and reports B; a 24x24 grid gives C 56% of 297, and the profile records **C** with that citation. Expect this step to report "DIFFERS" at the default grid |
| climatology | ok | reference/hydrology/portsmouth/nasa-power-climatology.yaml |
| basin-screen | ok | 11/30 dischargers screened — re-run 2026-12-29 on the site's own unit, **Little Scioto–Tygarts** (HUC8 05090103, #2256), after binding the Ohio River's cited 7Q10 by permit (#2369): 10,000 cfs above Greenup Dam, 10,600 cfs below. West Portsmouth `violation` (regulator Q7,10 0.0 cfs); the ten Ohio River plants `ok`. 18 no_7q10 + 1 no_receiving_water; gate item 3 stays open |
| econ-baseline | ok | reference/economics/portsmouth/baseline.yaml |
| rsei | ok | reference/rsei/portsmouth/inventory.yaml |
| consumer-energy | ok | reference/eia/portsmouth/consumer-energy.yaml |
| demand-pressure | ok | reference/eia/portsmouth/demand-pressure.yaml — re-run 2026-12-21 on the P0140356 facility: 227.5 MW IT `[inference]` x PUE 1.3 = 295.8 MW, 4.79% of AEP Ohio retail |
| grid-profile | ok | reference/eia/portsmouth/grid-profile.yaml — re-run 2026-12-17 after pinning AEP Ohio #14006 (the first run errored on utility #0) |

## Readiness (2026-12-21)

Tier **reference**: backdrop, facility, places, record and inquiry are all `live` (#2256), on the committed bundle
before and after the promotion review (`web/sites/portsmouth/manifest.json`, contract 2.14.0). Facility rose on final
air PTI P0140356, places on the Tilted Gate parcel holding.

## Promotion review (2026-12-21, #2256)

The sections above are the onboarding record and are kept as written; where they disagree with this review, this
review is current. Four PRs carried the work before this one: #2344 (facility), #2346 (places), #2347 (the entity
chain and the land-assembly register) and #2348 (leads).

### Reference-value review

Method: `watermark onboard portsmouth` re-run live into a fresh git worktree of `main` (`fab964fa1`), whose
git-ignored connector cache was therefore empty, then `watermark --site portsmouth eia`, `air stations`,
`derive-low-flows --site-gauges`, `lmp` and `parcels --owner "TILTED GATE"` (to a scratch path), and
`watermark npdes --basin little-scioto-tygarts --bulk --refresh-bulk` (freshly downloaded archives); then a diff
against the committed files. What the runs do not regenerate was checked by hand.

| value | source checked | result |
|---|---|---|
| `hydrology/portsmouth/nasa-power-climatology.yaml` | NASA POWER climatology API | identical |
| `hydrology/portsmouth/atlas14-corridor-ddf.yaml` (20 depths) | NOAA HDSC PFDS point query, PDS English depths | identical, 20 of 20 (the onboard step failed on a local TLS error; fetched directly with curl, using the connector's own query and grid layout). The file's `meta.subject` still reads the scaffold label `TODO`; the values are unaffected |
| `hydrology/low-flow-7q10.derived.yaml` | USGS NWIS daily values | identical. USGS reset connections on six gauges in other basins (Maumee, Little Miami, Sandusky, Ohio Brush Creek, Stillwater; Caesar Creek has no data in the window); none is a Portsmouth gauge |
| `hydrology/portsmouth/low-flow-7q10.site-gages.derived.yaml` | USGS NWIS daily values, LP3 | **new, committed**: 03216600 Ohio River at Greenup Dam 9,463.62 cfs at the gauge; 03216070 Ironton omitted (7 complete years, under the 20-year floor). Not a screening denominator |
| `economics/portsmouth/baseline.yaml` | BLS QCEW + Census ACS | identical |
| `rsei/portsmouth/inventory.yaml` | EPA RSEI bulk tables | identical |
| `eia/portsmouth/consumer-energy.yaml`, `demand-pressure.yaml`, `grid-profile.yaml` | EIA API v2 + EIA-861 | identical (Ohio residential 16.90 ¢/kWh, retail 161,909.38 GWh, residential gas 13.93 $/Mcf; AEP Ohio #14006, 48,652.9 GWh) |
| `air/portsmouth/met-stations.yaml` | NOAA ISD / IGRA station inventories | **regenerated, committed**: the anchor moved from the loop centroid to the holding's centroid (38.607655, −82.838733) now that parcel geometry exists. Same stations (surface 724250-03860, Huntington Tri-State; upper-air USM00072426); surface distance 36.5 → 36.6 km |
| `echo/little-scioto-tygarts-wwtp.*` | EPA ECHO bulk downloads, published 2026-12-20 | **refreshed, committed**. The POTW set the screen reads is unchanged (30; same design flows and receiving waters). EPA's newer files add nine NON-POTW general-permit facilities (174 → 183), clear Deering Elem's and Worthington's compliance flags, and move Ironton WWTP's HUC-12 |
| `portsmouth/parcel-assemblage.geojson`, geometry and CAMA | Scioto County OneView `ParcelDocuments` layer 0, live | the live response is **identical** to the recorded fixture (26 parcels; every attribute and geometry). Every derived property reproduces from it: the CAMA fields verbatim (dates from epoch-ms, legal descriptions with runs of spaces collapsed), `acres` (null at the ten zero-acre parcels), total CAMA 703.617 ac, planar 712.944 ac in UTM 17N. Three `situs_address` values now carry the town and ZIP, as the connector composes them from `LocCity`/`LocZipCode`; the connector layer is re-synced, nothing authored changed |
| `nwis_sites` 03216600, 03216070 | USGS NWIS site service | Ohio River at Greenup Dam near Greenup, KY; Ohio River at Ironton, OH |
| `rsei_fips` / `econ_fips` 39145 | Census geocoder at the design point | Scioto County (39145); county subdivision Green township (3914531836) |
| `hydro_utm_epsg` 32617 | longitude −82.8392 | between 84°W and 78°W, so UTM zone 17 |
| `design_lat/lon` 38.606686, −82.839197 | the committed holding | inside it; 0.11 km from the holding's centroid |
| facility (`it_load_mw` 227.5 [206.8–248.2], PUE, `load_scope`) | P0140356 (#2344) | the 258.5 MW DC1/DC2 backup fleet is verified against the permit's page images; the IT band is `[inference]` from that fleet by the network's ratios, and is tagged so |
| demand and grid arithmetic | recomputed | 227.5 × 1.3 = 295.75 MW; × 8,760 h × 0.9 = 2,332.1 GWh on the rounded 295.8 MW the citation names; 1.44% of Ohio retail, 4.79% of AEP Ohio, 0.286% of PJM; 222,105 household-equivalents |
| `lmp_usd_mwh` 45.81 (AEP zone, pnode 8445784) | PJM Data Miner 2 | **not attested live**: PJM rejected the key (HTTP 401, #2343). It matches its recorded fixture (`tests/fixtures/economics/pjm_lmp/1ea1516ff7ce4741.json`: 8,760 h, mean 45.8075) only |

Findings:

- **The parcel geometry is the roll's reading on 2026-12-21, not the holding.** The Recorder's index shows deeds to
  Tilted Gate for seven parcel IDs the roll does not carry in its name (06-1410, 06-0274.002, 06-0178, 06-0179,
  06-0661, 06-0001.001, 06-2998). Why is `[open]` (a roll lag, a later conveyance out, or a renumbering), so the
  712.9 ac is not shown to be either a floor or the whole holding. Lead `ROLL-MISMATCH`. The re-pull confirms the
  roll is unchanged; it cannot settle the disagreement.
- **Profile placeholders stay honest absences**: `zoning_url`, `corridor_name`, the cover scenarios, the abstraction
  and supply gauges, the passby flows and the toxic-corridor box read `TODO`/zero. Each is `[open]`, and nothing
  publishes a value from them.
- **The research pass's "entity-graph scope leak" is not one.** Portsmouth's entity feed carries the General
  Dynamics / JSMC chain, but so do every other site's (Springfield's, WPAFB's, Sandusky's): the defense-contractor
  overlay is folded into every site's graph by design, and the feed says to treat a match as a cross-reference, not a
  site-local finding. Whether a network-wide overlay belongs on a peer's entity pages is a network question, not this
  promotion's.

### Self-research triage (2026-12-21)

`onboard`'s research step, run on its own (claude-opus-4-8, 38 turns, $1.95;
`data/research/onboard-portsmouth-portsmouth-green-twp-data-cen-2026-12-21/`). Five proposals:

1. **A screening denominator for the unit**: the Lawson Run WWTP fact sheet's regulatory 7Q10 (10,600 cfs, Ohio
   River at MP 353.9). Not adopted. It is permit-scoped to Lawson Run, and ECHO gives that plant no receiving water,
   so binding it would screen nothing. It is never transferred to another outfall. Item 3 was instead worked plant by
   plant from each Ohio permit's own record; see item 3.
2. **The General Dynamics "leak"**: declined, see Findings.
3. **The campus wastewater pathway** (Lawson Run vs an on-site plant): already lead `WATER-SOURCE`; the air permit's
   `WWTPGEN1/2` IDs are a new angle, now added to that lead's detail.
4. **The 2026-08-26 NOV and the stormwater coverages**: read 2026-12-28. The violation was resolved
   2026-11-09, and lead `WETLAND-AO-SEDIMENT` carries what is still open.
5. **A Tier-0 runoff screen for Ginat Creek and Grays Branch**: valid, blocked on the footprint (`TODO` covers) and
   on the halls' placement (lead `HALLS-ON-PARCELS`).

## Review gate (blocking)

Walked 2026-12-21 against `docs/onboarding.md` §4 (#2256).

- [ ] Every written reference value is reviewed against a cited source (no fabricated values). **Reviewed 2026-12-21, attested except one value; see Reference-value review.** Every connector output was re-pulled live into a clean checkout with an empty cache: all are identical except the met-stations anchor (now the holding's centroid), the new site-gauge file and EPA's ECHO revision, whose regenerated files are committed. The parcel geometry, the CAMA properties, the profile constants and the derived demand and grid values were checked against their sources by hand. **Not attested:** the PJM AEP-zone LMP, $45.81/MWh (key rejected, HTTP 401, #2343; matches its recorded fixture only). **Also open, and not a defect of any value:** the parcel geometry is the roll's reading, and seven parcels the Recorder shows deeded to Tilted Gate are not on it, cause `[open]` (`ROLL-MISMATCH`). The box stays unticked until the LMP is re-pulled live.
- [x] SSURGO dominant HSG matches the profile, or the SiteProfile is updated with a citation. (C over the Tilted Gate holding on a 24x24 grid, 2026-12-21, #2256; the default grid's B/C tie is recorded in the citation. The 2026-12-21 re-pull reports "B; DIFFERS" at the default grid, as recorded.)
- [ ] basin-screen coverage is sane for this site's receiving waters. **Improved, not met: 11 of 30 screened, 1 violation (re-run 2026-12-29, #2369; it was 2 of 30 on 2026-12-21).** The 11 carry about 94% of the unit's listed design flow, leaving out Raceland's placeholder. Each value is bound to its own permit (`permits:` in `data/reference/hydrology/low-flow-7q10.yaml`), never to the river's name.
  - **West Portsmouth WWTP** (OH0076309 / 0PH00010, Hygean Run): `violation`, 0.000:1. Ohio EPA's own "Facility Report" for the `*ED` issuance states "Critical flow: Q 7,10 0.0 cfs" (`edoc-3779422.pdf`, 0-based p.384, public notice 2001-02-06). The `*CX` (p.478) and `*B` (p.540) worksheets say the same. Read from the page images `[verified]`. Zero is the regulator's own denominator: the effluent *is* the stream at design low flow. It is not a compliance finding.
  - **Ohio River above Greenup Dam, 10,000 cfs** (seven plants, all `ok`). Three Ohio EPA fact sheets state this 7Q10 and attribute it to ORSANCO, the Ohio River commission; the Hanging Rock Power sheet names the reach, "Big Sandy River to Greenup Dam" (`0IB00032.fs.pdf` p.28, `0IF00004.fs.pdf` p.33, `0PD00007.fs.pdf` p.21) `[verified]`.
    - Ironton (OH0025852) is bound to its own fact sheet: 3,802:1.
    - Four Kentucky plants are bound to their own Kentucky fact sheets, each stating 10,000 cfs `[verified]`: Ashland (KY0022373, 588:1, the lowest of the ten), Greenup County (KY0048348), Greenup Joint Sewer Agency (KY0033553) and Worthington (KY0022926). The files are under `data/documents/kdow/portsmouth/`.
    - South Point (OH0021814) and Coal Grove (OH0029432) are bound by position `[inference]`: each outfall 001 lies between the Big Sandy and the dam. South Point's is just below the Big Sandy confluence.
  - **Ohio River below Greenup Dam, 10,600 cfs** (three plants, all `ok`). Lawson Run (OH0027197, 1,054:1) is bound to its own fact sheet (`0PD00013.pdf`, 0-based p.57) `[verified]`. South Shore (KY0026131), at mile point 354.4, is bound to its own Kentucky fact sheet, which states the same figure `[verified]`. Sciotoville (OH0027201), just upstream of Lawson Run in the same pool, is bound by position `[inference]`. Sciotoville's own 2022 fact sheet states no low flow (`edoc-2171159.pdf`), so it had been bound to our derived Greenup Dam value of 9,463.62 cfs; the cited figure replaces that, and the verdict does not change.
  - **Limits on these figures.** ORSANCO's own standards table was not read; its site refused an automated fetch. Kentucky's five fact sheets state the same two figures but give no basis for them. Ashland's sheet dates from 2020; its permit's stated term ended 2021-04-30, and the state portal holds only a draft renewal. The screen credits the river's whole low flow; Ohio EPA credits 10% of it for average aquatic-life toxics, so its own ratios are about a tenth of these (381:1 at Ironton, 107:1 at Lawson Run). Our derived 9,463.62 cfs at the dam is lower than ORSANCO's 10,000 cfs upstream of it: the methods differ, and no verdict turns on it.
  - **Unscreened Ohio permits, with reasons.**
    - New Boston (OH0020613): no fact sheet was found, and ECHO carries no design flow for it.
    - South Webster (OH0041416, Skull Creek): no fact sheet was found, and no critical flow appears anywhere in its record.
    - Wheelersburg, Tanglewood and Purtee Acres: the portal did not resolve their permits, so there is no record to read.
    - Portsmouth Regional Airport, Deering Elementary, Rock Hill LSD and Minford HS: small permits whose low flows were not sought.
  - **Unscreened Kentucky permits.**
    - Olive Hill and Berrytown: these are KPDES permits on small streams. They have not been looked up; the state's eSearch portal, where the five Ohio River fact sheets were found, is the route. USGS lists a 7Q10 of 0.0 cfs for Tygarts Creek at Olive Hill (03216800), but from only ten years, 1957–1967. It is not bound.
    - The six KYP collection-system permits and Raceland's KYG general permit discharge to another plant, not to a stream.
  - **No receiving water in ECHO:** French Landing. Ironton's and Lawson Run's are now supplied from their own Ohio EPA documents (`data/reference/echo/curation/little-scioto-tygarts-wwtp.receiving-water.yaml`).
  - None of these is unaffected; each is unscreened. The campus's own receiving water is `[open]` (leads `WATER-SOURCE`, `COOLING`). The box stays unticked because 19 of 30 remain unscreened. Seven of those (the six KYP permits and Raceland's) discharge to no stream and never will be.
- [~] A per-jurisdiction County/City GIS connector exists (the known lift — see docs/onboarding.md). Parcels: `SCIOTO_PARCEL_SCHEMA` (#2346), live-verified 2026-12-21. Flood: national FEMA NFHL. Zoning: `gis_zoning=None`. No Green Township or Scioto County zoning layer has been found, and whether the township zones at all is not grounded by a committed source `[open]`; the box stays partial until one is.
- [x] The civic registry is enumerated (`data/reference/subdivisions/portsmouth/subdivisions.yaml`, 2026-12-21). 38 bodies, each `grounded_from` one of two committed captures (`data/documents/portsmouth/reference/filename-map.yaml`): the Scioto County BOE roster anchors every city, village, township and school board (no cadence); the county site's JavaScript bundle (the site renders client-side) grounds the commissioners, Land Bank, Health Department, Planning Commission and Southern Ohio Port Authority with cadences. Roster-only rows carry null cadence and office; the roster's local-office lines are officeholders' home addresses and are not transcribed. Green Township has no website that a search found. `subdivisions discover` ran read-only; only the county board had a homepage to probe (platform `unknown`, folded in).
- [x] Self-research first pass reviewed (2026-12-21; five proposals triaged above).
- [x] PROMOTION DONE 2026-12-21: `status: live` + `selectable: true` in `data/sites.yaml`, then `watermark sites sync` (#2256). Readiness at promotion: tier `reference`; backdrop, facility, places, record and inquiry all `live` (`web/sites/portsmouth/manifest.json`). Items 1, 3 and 4 are open as recorded above; promotion is the user's call on that record.
