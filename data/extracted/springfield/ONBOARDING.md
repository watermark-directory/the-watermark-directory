# Onboarding — Springfield (springfield)

Living record for the Springfield watershed point (basin: great-miami), scaffolded by `watermark onboard`. Check items as you complete them. Promotion is the `status`/`selectable` pair for `springfield` in `data/sites.yaml`, then `watermark sites sync`; it was made on 2026-12-21 (#1270), with checklist item 1 still open on one value (see the review gate).

Springfield is the network's **second Miami-basin site** (epic #451 / onboarding #452): the **Mad River mid-corridor** node — ~20 mi downstream of the Urbana headwaters (#441) and ~25 mi upstream of Dayton / Wright-Patterson AFB (#442) — on the same **Mad River buried-valley sole-source aquifer** (US-EPA designated; the Springfield municipal **well field** is the textbook draw on that outwash sand & gravel). What distinguishes it from headwater Urbana is a **second, managed supply water**: Buck Creek, regulated by USACE **C.J. Brown Reservoir** — a two-source, partly-impounded hydrology versus Urbana's single free-flowing reach. The geology is the deliberate **inverse** of the Maumee lake-plain sites (groundwater-dominated HSG B vs. poorly-drained Black Swamp clays HSG D; sink = Ohio River, not Lake Erie; no Maumee-style nutrient TMDL).

## Dimension coverage

- [x] **Hydrology** — corridor-DDF + climatology connectors ran (Springfield-specific, cited).
  **Receiving-water screen now real (#455 / #445 / #446):** the **Mad River 7Q10 is derived** at
  USGS 03269500 (Springfield reach) = **166.55 cfs** in `low-flow-7q10.derived.yaml`, and the
  basin-screen runs against a committed **Great Miami** ECHO inventory (`great-miami-wwtp.potw.yaml`,
  81 POTW) — **14 screened**, replacing the meaningless Maumee 7/129. The distinguishing **Buck Creek
  / C.J. Brown Reservoir** second supply has **no derivable discharge 7Q10** — gage 03268100 is a
  reservoir-release / stage gage with no daily-discharge record (1980-2024) — recorded as a finding.
  SSURGO now runs over the committed CMH01 holding (#1411): plurality **B** on a drained basis
  (B 45% + B/D 26%; undrained B/D tie), confirming the prior `[inference]` with that qualification.
- [x] **Economics** — county baseline + consumer-energy ran (high-confidence: Clark Co). RSEI toxics ran (Clark Co, 35 facilities / 28 scored; top by modeled Score: International Steel Wool). grid-profile ran on the now-pinned serving utility **Dayton Power & Light** (AES Ohio, EIA-861 #4922; PJM/PUCO) — verified from the EIA-861 2024 Service_Territory: Clark Co is DP&L/Duke/Ohio-Edison, no AEP.
- [~] **Data-center activity** — self-research first pass (#247) found `[verified]` **zero** Springfield
  primary documents in the corpus. The follow-up discover-and-pin sweep (#454) found the activity is
  **real and pinnable** — recorded in [`data-centers.md`](data-centers.md): **5C Data Centers / Vultr**
  at PrimeOhio (601 Benjamin Drive — 150 MW, closed-loop, up to **300k gal/day** permitted municipal
  water) + a separate **Crusoe** build (75 MW), both with state/city subsidy instruments; the giant
  "New Carlisle" hyperscale story is **Indiana**, not Clark County (guardrail). The Roshel / International
  Motors "Springfield APA" prose note is **scoped out** (#453) — an armored-vehicle plant Asset Purchase
  Agreement, no data-center link; it stays a quarantined out-of-graph note. **Ingested 2026-12-20 (#1413, #1414, #1416,
  #1417):** the final air FEPTIO P0137676 (facility → live), ATSI's OPSB 24-0809-EL-BNR tap to the
  Benjamin Substation, City Ord. 24-341 (Enterprise Zone) and Ord. 26-189 (moratorium), and the
  county's ZA-2026-01 and five airport/JEDD rezonings (record → live, 8 records). **Still
  `[open]`:** the SOS filing chain (#1954), the deed / auditor transfers, the TCA agreement, the
  water-service agreement.
- [x] **Per-jurisdiction GIS** — Clark County **parcels wired** (`CLARK_PARCEL_SCHEMA`, county AGOL `parcel_joined`, #1411):
  the 7-parcel, ~154-ac `CMH01 HOLDINGS LP` holding at 601 Benjamin Dr is committed as
  `reference/springfield/parcel-assemblage.geojson` → **places live**. **Zoning wired 2026-12-21**
  (`SPRINGFIELD_ZONING_SCHEMA`): the City's own `WMAS/City_Zoning` layer 0, polygon-only, city
  limits only; catalog in `reference/springfield-gis/zoning-districts.yaml`. The county's township
  layer (`FS/Zoning`) is not wired. Flood = national NFHL (wired).

## Last onboard run (2026-06-21, `--research`)

| step | status | output |
|---|---|---|
| scaffold | ok | per-site dirs + READMEs |
| derive-low-flows | ok | low-flow-7q10.derived.yaml — now **includes Mad River 166.55 cfs (03269500)** + Great Miami River 407.67 (03274000) (#455/#445) |
| corridor-ddf | ok | reference/hydrology/springfield/atlas14-corridor-ddf.yaml |
| ssurgo-hsg | skipped | footprint missing: extracted/springfield/bosc-site-footprint.yaml |
| climatology | ok | reference/hydrology/springfield/nasa-power-climatology.yaml |
| basin-screen | ok (Great Miami) | **14/81 POTW** screened vs Mad River + Great Miami 7Q10 (`great-miami-wwtp.potw.yaml`, #446/#455) |
| econ-baseline | ok | reference/economics/springfield/baseline.yaml |
| rsei | ok | reference/rsei/springfield/inventory.yaml — 35 facilities (28 scored) |
| consumer-energy | ok | reference/eia/springfield/consumer-energy.yaml |
| grid-profile | ok | reference/eia/springfield/grid-profile.yaml — Dayton Power & Light #4922, PJM |
| self-research | ok | research/onboard-springfield-springfield-data-center-acti-2026-06-21/ |

## Self-research (Phase 5; #247) — 2026-06-21

`watermark onboard springfield --research` (claude-opus-4-8, 13 turns, $0.53). Findings + manifest in
`data/research/onboard-springfield-springfield-data-center-acti-2026-06-21/`.

**Bottom line.** Springfield is scaffolded but **not promotable** — both load-bearing dimensions
are open: the data-center dimension is the **barest in the network** (a single quarantined
corridor-context note, no primary record), and the receiving-water screen has **no Mad-River
denominator** (same hole as Urbana).

- **Data-center activity — `[open]`, no primary record (and one quarantined note).** `[verified]`
  there are **zero** Springfield/Clark-County primary documents in the corpus — no deed, NPDES,
  SOS shell, CRA/PILOT, or zoning instrument; nothing in the entity graph. The single in-corpus
  signal is `docs/COURSE.md`'s **Roshel / International Motors (Springfield APA, 2026-03-30)**
  note, logged **strictly as corridor context, not a connection** — it is explicitly *not* linked
  to BOSC and **must not enter the entity graph**. **Method note:** the Lima/Allen Bistrozzi
  land-assembly graph is **not** bridged in (no evidentiary link); any Springfield land assembly
  stays a separate register, and the Roshel note stays quarantined until pinned to a filed
  instrument.
- **Receiving-water screen — empty.** `receiving_water_name` is the Mad River `[verified]`
  (the Springfield WRF reach), but it is in **neither** 7Q10 table (cited = the three Lima
  streams; derived = the four Maumee mainstems), and the only committed ECHO inventory is
  Maumee-scoped. The "7/129 screened" basin-screen is the **Maumee** inventory — it does not
  cover the Great Miami / Ohio-River basin. The Mad River **is gaged at Springfield (03269500)**
  and upstream at Eagle City (03267900), so a derived 7Q10 is obtainable — the denominator is
  missing, not impossible.
- **The screen is a *source-water / abstraction* screen, with a two-source twist.** Like Urbana,
  Springfield's thesis is **consumptive cooling draw vs. Mad River baseflow + the sole-source
  buried-valley aquifer**, not Lima's effluent-vs-tiny-7Q10. Unlike Urbana, Springfield has a
  **second, USACE-managed supply** (Buck Creek / C.J. Brown Reservoir, gage 03268100) — the
  screen must reflect the managed/impounded source, not copy a single-reach denominator.
- **Grid is now pinned — no AEP/DAY seam.** The "AEP/DAY seam" premise is **stale**: verified from
  the EIA-861 2024 Service_Territory, Clark County is served by **Dayton Power & Light** (AES Ohio,
  EIA-861 #4922) / Duke Energy Ohio / Ohio Edison — **with no AEP**. grid-profile is pinned on DP&L
  #4922, PJM/PUCO (Ohio, so the cross-state connector axis isn't re-triggered). A *different* zone than
  Urbana here would itself be a finding (the "complex mix of influences" thesis).
- **Watershed-axis concern raised by the agent is already resolved.** The run (working from a
  read-only Lima-bound view) flagged a possible "Maumee-axis mismatch" and proposed escalating it.
  That premise is **stale**: the network is deliberately multi-basin — the Maumee lake-plain branch
  alongside the Great Miami buried-valley branch opened with Urbana (#440/#451). Springfield/Clark-Co →
  Mad River → Great Miami → Ohio River is the *intended* placement, not a mismatch — no escalation
  needed.

**Proposals — triaged.** Of the run's 5 drafts, two are **resolved by this onboarding** (disambiguate
"Springfield" → Clark County OH, Great Miami; register the `SiteProfile`) and one is **moot** (the
watershed-axis escalation — see above), so they are recorded here rather than filed. The genuinely-open
work is filed as sub-issues of #452: source-or-scope the Roshel/International Motors APA thread;
discover/pin Clark County (New Carlisle ↔ Springfield I-70) data-center activity; the Springfield WRF
NPDES + Mad-River-at-Springfield 7Q10 (with #445/#446); and ~~pin the Clark County utility + PJM zone~~
(**done** — DP&L/AES Ohio #4922, PJM/PUCO, verified from EIA-861 2024 Service_Territory; no AEP).

## Reference-value review (2026-12-21, #1270)

Method: `watermark onboard springfield` re-run live in a clean checkout of `main` (0ab711718)
whose connector cache was empty, so every value was fetched from its source (USGS NWIS, NOAA
Atlas-14, NRCS Soil Data Access, NASA POWER, BLS QCEW + Census, EPA RSEI, EIA API + EIA-861),
followed by `watermark --site springfield eia` and `air stations`, then `git diff` against the
committed files. What the onboard run does not regenerate was checked by hand against its source.

| value | source checked | result |
|---|---|---|
| `low-flow-7q10.derived.yaml` (incl. Mad River 03269500 166.55 cfs) | USGS NWIS daily values | identical |
| `atlas14-corridor-ddf.yaml` (20 depths) | NOAA HDSC PFDS point query, PDS depths | identical: 20 of 20 (the onboard step failed on a local TLS error; fetched directly with the connector's own query) |
| `nasa-power-climatology.yaml` | NASA POWER climatology API | identical |
| SSURGO dominant HSG | NRCS Soil Data Access over the committed holding | `B`, matches the profile |
| `economics/springfield/baseline.yaml` | BLS QCEW + Census ACS | identical |
| `rsei/springfield/inventory.yaml` | EPA RSEI v2.3.12 bulk tables (fresh download) | identical |
| `eia/springfield/consumer-energy.yaml`, `demand-pressure.yaml`, `grid-profile.yaml` | EIA API v2 + EIA-861 2024 | identical |
| `air/springfield/met-stations.yaml` | NCEI ISD history + IGRA v2 station list | identical (KFFO surface, Wilmington OH radiosonde) |
| demand-pressure arithmetic | `facility_draw` over the P0137676 IT-load band | recomputes: 84 MW IT × PUE 1.325 = 111.3 MW (band 77 × 1.15 = 88.5 to 92 × 1.5 = 138.0); × 8,760 h × 0.9 = 877.5 GWh/yr; 0.54% of Ohio retail (161,909 GWh); 83,571 households at 10,500 kWh |
| grid-profile shares | the same 877.5 GWh | 6.35% of DP&L's 13,817.6 GWh (EIA-861 2024); 0.108% of PJM's 815,056 GWh (EIA-930 2024) — recompute |
| `nwis_sites` (03269500, 03267900, 03268100) | USGS NWIS site service | IDs and names match; all three in Clark County (FIPS 023) |
| `rsei_fips` / `econ_fips` 39023 | live RSEI / BLS / Census pulls | resolve to Clark County, Ohio |
| `eia861_utility_number` 4922 | EIA-861 (live grid-profile pull) | Dayton Power & Light Co |
| `parcel-assemblage.geojson` | Clark County auditor CAMA layer, live, empty cache | the live response is identical to the committed 2026-12-20 fixture (same request key) on all seven parcels, attributes and geometry; every copied CAMA property matches; planar acres recompute (153.975 ac; CAMA farm total 115.65 ac) |
| zoning readings | City `WMAS/City_Zoning` + county `FS/Zoning`, live point queries | campus parcel `CITY I-LI`; six township parcels `A` (see the GIS item) |
| `lmp_usd_mwh` 45.84 (ATSI) | PJM Data Miner 2 | **not attested** — HTTP 401 on 2026-12-21 (#2343); matches its recorded fixture only |

Findings, none of which changes a published value:

- **The PJM ATSI LMP is not attested.** `lmp_usd_mwh=45.84` (pnode 116013753, 2025 day-ahead
  annual mean, pinned from Toledo's 2026-06-21 pull) matches its recorded fixture
  (`tests/fixtures/economics/pjm_lmp/62605ace3de17f2f.json`: ATSI, 8,760 h, mean 45.8444). That
  fixture holds only the reduced mean, so the value can be matched but not recomputed, and a live
  pull is refused: PJM's API returned **HTTP 401** to the configured key on 2026-12-21, as it did
  at Sandusky's review. Tracked in #2343. Item 1 stays unticked on this value alone.
- **The design point is labelled "city centroid" but is a named point.** 39.9242, −83.8089
  (39°55′27″N 83°48′32″W) is about 1.4 km west of the Census place centroid of Springfield city
  (GEOID 3974118: 39.9296, −83.7946). Both lie inside the city. The NOAA and NASA values match
  their sources at the committed point.
- **The grid profile's utility shares use the county benchmark utility.** The 6.35% load share is
  against Dayton Power & Light (EIA-861 #4922), the county's benchmark load-serving entity; the
  campus is on ATSI territory, served by Ohio Edison `[inference]`. The arithmetic is right; the
  label is the open item already proposed as its own task ("Grid profile: label a
  county-benchmark serving utility").

## Review gate (blocking)

Walked 2026-12-21 against `docs/onboarding.md` §4 (#1270). Promoted the same day.

- [ ] Every written reference value is reviewed against a cited source (no fabricated values). **Reviewed 2026-12-21 except one value**; see **Reference-value review** above. Every connector output was re-pulled live into a clean checkout (empty cache) and diffed against the committed file; the profile constants, parcel geometry and derived values were checked against their cited sources by hand. **Not attested: the PJM ATSI LMP ($45.84/MWh)** — PJM rejects the key (HTTP 401, #2343), so it is matched to its recorded fixture only. The box stays unticked until that value is pulled live.
- [x] SSURGO dominant HSG matches the profile, or the SiteProfile is updated with a citation. (Re-run 2026-12-21: `ssurgo-hsg ok — HSG B; matches profile`, over the committed CMH01 holding, drained basis — #1411.)
- [x] basin-screen coverage is sane for this site's receiving waters. (Re-run 2026-12-21: **17/81** Great Miami POTWs screened, 0 violations, 5 tight, against the derived Mad River and Great Miami 7Q10s; the June figure was 14/81. The re-pulled low-flow table is byte-identical to the committed one, so the rise is not a changed 7Q10; which code change since June screens the three extra plants is not traced here `[open]`. The screen writes no committed file, so no published value moves. The Springfield WWTP itself is unscreened — ECHO carries no receiving water for it — exactly like Lima WWTP. Its NPDES 1PE00007 is in hand (Mad River RM 25.35) but `plant_receiving` waits on a watch-items layer.)
- [x] A per-jurisdiction County/City GIS connector exists (the known lift — see docs/onboarding.md). (`CLARK_PARCEL_SCHEMA` auditor CAMA, #1411; **`SPRINGFIELD_ZONING_SCHEMA`**, the City's own `WMAS/City_Zoning` layer 0, wired 2026-12-21 — 30 codes over 16,268 polygons, currency bounded by its own fields at Edit_Date 2025-07-23 / Ord. 25-184 of 2025-07-01; national NFHL. The campus parcel 3300700004000071 reads `CITY I-LI`; the six Springfield Township holding parcels fall outside the City layer and read `A` Agricultural on the county's `FS/Zoning` layer, which is not wired because a profile holds one `gis_zoning`. Both are layer readings `[reference]`, not instruments; see `reference/springfield-gis/README.md`.)
- [x] The civic registry is enumerated (`data/reference/subdivisions/springfield/subdivisions.yaml`). **Filled 2026-12-21**: 35 bodies, each cited by `grounded_from` to one of ten committed captures under `data/documents/springfield/reference/` (`filename-map.yaml`). The Clark County Board of Elections roster (a form POST, "last updated 12/18/26") is the completeness anchor for every city, village, township and school board (no cadence); the county's own pages ground the commissioners, Planning Commission (1st Wednesday), Rural Zoning Commission (2nd Thursday), BZA (4th Thursday) and the Central CEDA Regional Planning Commission (1st Thursday); the City Commission page grounds its Tuesday-evening cadence; the City's PrimeGov 2026 archive (JSON) is the only capture naming the City Planning Board and BZA. Left out by rule: three school boards whose office line prints outside the county, and the Clark and Greene ESC boards. **`[open]`:** Springfield Township's site answered with a bot challenge (HTTP 403), so its zoning commission and BZA are not enumerated; which school district covers the six township parcels (Ord. 24-341 names Clark-Shawnee LSD for 601 Benjamin Dr only).
- [x] Self-research first pass reviewed (Phase 5, 2026-06-21; data-center = barest leg, receiving-water screen empty; proposals triaged — 4 filed as sub-issues of #452, 3 resolved/moot recorded above). The data-center leg it found bare is now the record: facility, places and record are all `live`.
- [x] PROMOTION DONE 2026-12-21: `status: live` + `selectable: true` in `data/sites.yaml`, then `watermark sites sync` (#1270). Readiness at promotion: tier `reference`; backdrop, facility, places, record and inquiry all `live` (`web/sites/springfield/manifest.json`).
