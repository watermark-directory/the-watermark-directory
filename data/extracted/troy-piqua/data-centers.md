# Troy–Piqua / Miami County, OH — Data-Center Activity Register

Discover-and-pin register for the Troy–Piqua watershed point — the upper **Great Miami River**
corridor. Status **as of 2026-07-02**, with dated updates through **2026-12-26** (last section) (#1482 facility, #1483 parcels, #1485
leads board, #1486 water & regulatory watch, #1487 governance & opposition watch). Tags are BOSC evidentiary discipline: `[verified]` =
on-record in a government/primary source (often two+), `[reported]` = credible secondary /
investigative journalism, not officially confirmed, `[reference]`, `[inference]`, `[open]`.
Every figure is cited; none is fabricated.

⚠️ **Sections 1 to 3 are a July 2026 reading of web pages and press, kept as written.** The City has
since posted the signed instruments and they are now held. **Where the two differ, the instruments
govern:** [`incentive-instruments.yaml`](incentive-instruments.yaml) for the tax and development
agreements, and [`city-commission/`](city-commission/) for water, power and the NDA. The corrections
are listed under *Update 2026-12-26*.

## Disambiguation guardrail

The confirmed project is in the **City of Piqua**, Miami County, OH — upper Great Miami basin.
The developer of record is J5 LLC, doing business as Shaytura LLC, and it is the only private party
to any signed agreement. The City and Meta now both name **Meta** as the company behind the project
(*Update 2026-12-26*). No filing showing who owns J5 LLC is held, so the two entity records stay
separate.

Two further disambiguation guards apply to the governance record (§ *Opposition / litigation*):

- **The City of Troy's Unified Development Code data-center provisions are a distinct thread** from
  Piqua's Project Klondike. Troy (the county seat, Piqua's downstream sister city) is writing
  data-center *siting rules* into a new UDC; that is regulatory pre-positioning, **not** a disclosed
  Troy data-center project. Do not conflate the two. `[open]` on whether any Troy project exists.
- **The statewide policy threads** (the data-center-ban ballot amendment, the OTCA sales-tax-exemption
  pause) are Ohio-wide context, not Piqua-specific instruments — filed here as context, never
  cross-referenced as a connection to J5/Klondike unless an instrument ties them.

## 1 — "Project Klondike" (Piqua I-75 Business Park data-center campus)

- **Developer of record:** J5 LLC, doing business as Shaytura LLC — stated on the City of Piqua's
  official project page ("securing site entitlements … to shield business plans from
  competitors"). `[verified]` Source: piquaoh.gov/1673.
- **Reported backer:** Meta Platforms (Facebook). `[reported]` — attribution originates with
  Hunterbrook's investigation, which traced J5 LLC's corporate filing to Meta's Menlo Park HQ
  address (1601 Willow Road). At the time Meta had not confirmed it and the City had not named the
  owner. **Superseded:** both now do; see *Update 2026-12-26*.
  - **Corporate-filing refresh (2026-07-11):** the prior Nevada-vs-Delaware ambiguity resolves as
    **Delaware-formed, Nevada-foreign-qualified** (not a contradiction — the two prior summaries
    were each describing a different filing layer). `[reported]` Manager named as **David Kling**
    (Meta's then-VP/Deputy General Counsel per a 2021 SEC filing). `[reported]` Signatory
    **Pamela Gregorski**, a Corporation Service Company (registered-agent vendor) manager who
    signs 78 OpenCorporates entities including 4 already-confirmed Meta data-center fronts
    elsewhere (Orla LLC/IN, Laidley LLC & Pelican Leap LLC/LA, Wurldwide LLC/TX) — this is
    **pattern evidence, not a Piqua-specific confirmation**. `[inference]` **Disambiguation guard:
    never merge the J5 LLC / Shaytura LLC entity record with a Meta entity in the graph** — the
    Meta attribution stays `[reported]` end-to-end, regardless of how strong this pattern reads.
  - **Prior-ownership lead (uncorroborated):** a single non-primary source (thislocallife.com)
    reports the land was first held by a "Piqua Land Company" tied to New Albany Company (NACO)
    before transfer to J5 LLC. `[reference]`, uncorroborated — a lead only, not independently
    confirmed; pending a primary deed-record check (Miami County Auditor/Recorder) — see
    Instruments to pull.
- **Project codename:** "Project Klondike" — `[reported]`, appears firmly in opposition coverage
  but not on the City page, DCD, or cleanview; origin (filing vs. community-coined) is `[open]`.
- **Location:** north of Farrington Road, east of Washington Road, in the Piqua I-75 Business &
  Industrial Park (near I-75 exit 78), City of Piqua. `[verified]` Source: piquaoh.gov; DCD.
- **Acreage — RESOLVED by the Miami County auditor pull (#1483, 2026-07-13).** The acreage gap was
  a **nested-scope** question, not a missing fourth parcel:
  - **Developer-owned campus = 607.842 ac** `[verified]` — the three parcels now deeded to **J5 LLC**
    (owner of record): `N44-101834` (359.475 ac, 2675 W Farrington Rd), `N44-101770` (245.367 ac,
    2305 Farrington Rd W), `N44-101846` (3.0 ac, N Washington Rd). Two of the three carry a
    **2025-12-24 conveyance for $62,234,725**; J5's auditor mailing is **52 E Gay St, Columbus OH**.
    This equals the "~607-ac phase-one" figure — it is the actual campus, committed as
    `data/reference/troy-piqua/parcel-assemblage.geojson`. Source: Miami County auditor CAMA
    (`parcel_joined` layer 0).
  - **+ adjacent J3 Development LLC** (`N44-101772`, 93.105 ac, 2332 W Farrington Rd) → 700.947 ac.
    Same `M40-WA022` auditor split lineage as the J5 parcels and physically adjacent, but a **different
    mailing** (Cincinnati, not J5's Columbus), so common control is `[inference]` — a **lead**, not
    committed to the assemblage. Worth confirming via OpenCorporates / a common registered agent.
  - **Full `M40-WA022` split-parent series = 963.794 ac** across 7 parcels `[verified lineage]` —
    262.847 ac stays farm-owned in Washington Twp (Hines, Holfinger ×2), never sold to the developer.
  - The City page's **~1,026-ac** figure = the cumulative **annexation record** (three tracts annexed
    2022–2025) and the **~1,200-ac** figure = the whole **I-75 Exit 78 Business & Industrial Park** —
    both LARGER scopes than the developer-owned campus. The campus (owner of record) is ~608 ac.
    `[verified]`/`[inference]` per the levels above; full reconciliation in
    `data/extracted/troy-piqua/bosc-site-footprint.yaml`.
- **Building program:** two buildings ~350,000 ft² each (~700,000 ft² total). `[verified]`
- **Investment:** "$1 billion plus" fixed-asset investment, plus ~$76M developer-funded utility
  infrastructure (water, wastewater, power, roads); projected >$180M community revenue over 30
  years. `[verified]` Source: piquaoh.gov; DCD.
- **Power draw (MW):** ~180 MW peak IT for the initial two buildings. `[reported]` — candidate-site
  trackers (ryangrissinger, cleanview, stopohiodatacenters); not on the City page or DCD
  ("capacity weren't shared"). Official MW is `[open]`.
- **Power utility (split by phase):** construction = Piqua Power System (municipal utility, an
  American Municipal Power member); long-term operations = **AES Ohio** (investor-owned).
  `[verified]` Source: piquaoh.gov. *Note: it is AES Ohio, NOT AEP Ohio.* Piqua runs its own
  municipal electric utility (Piqua Municipal Power System; EIA-861 utility #15095). `[verified]`
- **Jobs:** ~1,000+ average annual construction over 3–5 years; ~50+ permanent on-site (~$100,000+
  avg, ~$6M payroll); ~400+ contracted-services roles. `[verified]` Source: piquaoh.gov.

### Financial / tax instruments

- **Two stacked 100% exemptions:** 15-year, 100% CRA abatement on the improvements (buildings)
  valuation increase + 30-year, 100% real-property exemption via a TIF fund (land + buildings).
  `[verified]` Source: DCD; piquaoh.gov; Miami Valley Today.
- **PILOT:** ~$735,000 per building per year during the 15-year abatement (~$1.47M/yr for two
  buildings). `[verified]`
- **Instruments = CRA + TIF + Opportunity Zone;** no enterprise-zone abatement found. Land-value
  taxes are not abated; schools projected >$1M/yr additional. `[verified]` Source: MVT; piquaoh.gov.
- **Ohio data-center sales-tax exemption (OTCA, ORC 122.175):** `[open]` for this project — no
  primary record of an OTCA exemption granted (or applied for) by J5/Piqua. Governor DeWine directed
  a **pause on new OTCA data-center exemption approvals effective 2026-05-27**, pending the
  legislature's Joint Data Center Committee review; competing bills are unresolved — HB 975 (end the
  exemption 2026-10-01) vs. SB 374 (end 2027-10-01). `[reported]`. Do not assume an exemption exists.
  This is a **statewide** thread (context, not a J5 instrument); lead `OTCA-PAUSE` (#1487).
- **NDA:** the company "required a non-disclosure agreement" (City page) — but Miami Valley Today
  records commissioners saying they "never signed an NDA." The exact NDA signatory is contested.
  `[verified]`/contested.

### Water / hydrology hook

- **Contested draw figure (flag this tension):** the negotiated Water & Wastewater Agreement
  (effective Jan 23, 2026) reserves up to 500,000 GPD (Tier I) scaling to 2.0 MGD (Tier II / full
  operation) — ~30% of Piqua's ~6.75 MGD permitted intake; ~1.0 MGD wastewater reserved.
  `[verified]` Source: MVT; civiccapacity.com. **But** the City's public FAQ describes a
  closed-loop cooling system with only an "initial fill-up," occasional top-offs, and domestic-only
  ongoing use. `[verified]` These two framings conflict, and **neither has been reconciled against
  the executed agreement text** — the reserved figure and the closed-loop framing are each
  `[verified]` as *summaries*, but which one governs the consumptive-use screen is `[open]`. Pin to
  the instrument itself, not either summary. Tracked as standing lead `WATER-AGREEMENT` (#1486).
- **B1 reconciliation (#1681) — reservation_conflict, updated January 1, 2027.** The A3
  cooling-cycling reconciliation harness (`watermark cooling-reconcile`, closed-loop epic #1676) was
  run on this conflict, reconciling the FAQ's closed-loop (dry, ~0 makeup) *claim* against the
  disclosed reservation. Outcome: a **`reservation_conflict`** — the reserved 2.0 MGD makeup + ~1.0
  MGD wastewater back-solve to **cycles-of-concentration ≈ 2.0 (1.7–2.3)**, an `[inference]` bracket
  in evaporative-tower territory and flatly inconsistent with a dry sealed loop's ~0. **But a
  reservation is a ceiling, not a metered use, and not a discharge/withdrawal instrument** — so per
  the reconciliation rules the reservation does not override the two-building design below,
  and #1486 is **restated as a quantified `[open]` gap**, not resolved. The 2.0 MGD is an upper-bound
  ceiling, `[inference]` — never collapsed into a headline consumptive. The evidence packet is
  `data/reference/oepa/cooling-reconciliation.yaml` (row `troy-piqua`); the next move is C2 (#1688):
  the executed 2026-01-23 agreement text + metered water-service use vs the reserved ceiling.
- **WWTP headroom vs. the reserved wastewater draw:** Piqua WWTP (Ohio EPA 1PD00008\*WD / NPDES
  OH0027049; renewal eff. 2022-09-01 – 2027-08-31) is design **8.7 MGD** with an actual mean flow of
  **~3.224 MGD** (37.1% of design, 2023 DMR). `[verified]` Source: `1PD00008.fs.npdes.yaml`;
  `wwtp-oh0027049.dmr.yaml`. The reserved ~1.0 MGD data-center wastewater is ~11.5% of design and
  sits within the unused hydraulic capacity on that historical average [inference].
  [Ohio EPA Table 13, p. 28 and Table 16, p. 33](https://dam.assets.ohio.gov/image/upload/epa.ohio.gov/Portals/35/permits/doc/1PD00008.fs.pdf#page=28)
  use 8.7 MGD for outfall 001 [verified]. Both [sewer applications](../../research/campus-public-2026-12-31/findings.md#troy-piqua)
  show a proposed 6.89 MGD plant average. The revised design average plus the baseline
  is 6.59 MGD. The difference, J5 share and pollutant loads remain [open].
- **Water source:** Piqua municipal water — City-owned surface-water plant ($55M, online 2018),
  ~7.0 MGD rated / ~6.7 MGD permitted, PWSID OH5501211; sources are the Great Miami River (~58%,
  intake at RM 118.5), Ernst gravel pit (~30%), Piqua Hydraulic canal (~12%). `[verified]`
- **Wastewater / receiving water:** Piqua WWTP (4.5 MGD secondary-treatment rating; **8.7 MGD
  hydraulic design flow** per the 2023 DMR — the two are different bases, not a contradiction, and
  the 8.7 MGD figure is the permit/WLA denominator used in the headroom bullet above) discharges to
  the Great Miami River at RM 114.3 under Ohio EPA NPDES permit 1PD00008 (2022 renewal fact sheet);
  data-center wastewater routes to the Piqua Municipal Wastewater System (new gravity sewers
  Washington→Farrington Rd). `[verified]` Source: Ohio EPA 1PD00008 fact sheet; DMR.
- **Data-center wastewater NPDES:** the vehicle this site was tracking **no longer exists.** Ohio
  EPA **abandoned** the draft statewide data-center general permit **OHD000001** — its Community
  Notice of **2026-07-21** states the agency "has decided not to move forward with finalizing the
  general permit. The individual NPDES permit issuance process is the most appropriate path
  forward." `[verified]` The comment period had closed 2026-01-16 (hearing 2025-12-17) and the
  Director's final action was still pending at the 2026-07-11 refresh; it never came, so no
  Piqua/J5 coverage can ever exist under it.
  With the general permit gone, an **individual NPDES permit** is the only remaining instrument on
  a *direct-discharge* path — but that path is **not established** for this campus: the facility
  may instead blow down to the Piqua sanitary sewer, which files no DMR at all and is disclosed by
  an **industrial-pretreatment (IU) permit and sewer-use agreement**. No individual NPDES or IU
  record naming J5 LLC / Shaytura LLC has been located, and this has **not** been run as a dated,
  direct DAM/eSuite search — unsearched, not a searched negative. `[open]`. Lead `OHD000001`
  (#1486, #1871); the pretreatment/sewer-use records ask is #1688.

### Hydrology screen

- **Receiving water:** Great Miami River, upper reach at Piqua (RM 114.3 outfall / RM 118.5
  intake). The basin-screen mainstem proxy is gage 03274000 (Great Miami River at Hamilton OH,
  mouth-ward). `[verified]`
- **Abstraction vs. flow:** the reserved up-to-2.0 MGD draw (3.1 cfs) is a real quantity to screen
  against the upper Great Miami low flow near Piqua; the closed-loop / domestic-only framing (if
  accurate) would make consumptive use far smaller. `[inference]` — the actual consumptive figure
  is undetermined until the agreement's true operating draw is pinned; **no assimilative
  conclusion drawn.** `[open]`

### Regulatory record (status as of 2026-07-02)

- **Approval:** Piqua City Commission 4–0 on November 3, 2025 (public hearing; passed as an
  emergency resolution waiving three readings). `[verified]` Supporting school-compensation / TIF
  agreements passed by Piqua City Schools & Upper Valley Career Center boards October 2025; all
  agreements executed January 23, 2026; a further resolution April 9, 2026. `[verified]`
- **Zoning/annexation:** the **cumulative annexation record** totals **~1,026 acres** annexed and
  zoned heavy-industrial 2022–2025 (Statler Farms annex Jun 8, 2022 / zone Sep 20, 2022; 329.824-ac
  parcel annex Sep 19, 2024 / zone Jan 28, 2025; 33-ac parcel annex Mar 13, 2025 / zone May 20,
  2025). `[verified]` Source: piquaoh.gov (project page; annexation/zoning timeline). This is a
  **larger scope than the developer-owned campus** (~607.8 ac, above) — the annexed land was
  re-platted and only part sold to J5 LLC; the ~1,200-ac City figure is the whole business park.
  The ~174-ac "gap" was a scope artifact, now resolved (see Acreage, above).
- **Operations target:** ~December 2029 per a candidate-site tracker. `[reported]` — not on the
  City page (which states no target).
- **Ohio EPA air PTI (backup generators):** `[open]`, confirmed-negative as of 2026-07-11 — a
  direct search of OEPA eSuite/DAPC for "J5 LLC" / "Shaytura LLC" / the Farrington Road address
  found no filing. A clean dated no, not a gap. Re-check on the next sweep; a filing could still land
  ahead of construction. Lead `AIR-PTI` (#1486).
- **NPDES stormwater construction permit:** `[open]` — no construction general-permit NOI /
  site-specific coverage found for the ~607.8-ac campus. A filing would be expected ahead of
  earthwork; stays tracked until found or a dated negative is recorded. Lead `CONSTRUCTION-SWPPP`
  (#1486).
- **Construction/permanent power vote (2026-07-07):** the Piqua Commission approved a
  construction-power agreement (city to supply up to 10 MW temporary power during construction,
  ~$5.13M infrastructure cost paid by J5 via escrow) and gave first reading to a 40-year AES Ohio
  franchise ordinance for permanent service — approved **3–1**, with **Commissioner Paul Simmons
  dissenting** (the first recorded Commission dissent on this project; the original November 2025
  approval was 4-0). `[verified]` Source: Dayton Daily News, "Piqua takes step toward powering
  planned data center," 2026-07-09. Confirms the power-utility split already on record above:
  Piqua Power System (AMP muni) for construction, AES Ohio for the 40-yr permanent term.

### Opposition / litigation

- **Organized opposition:** "Save Piqua" (leader Cree St. Meyer); "Stand With Piqua" rallies; a
  petition with ~2,500+ signatures (water, noise, light, electric costs, air quality, property
  values). `[verified]` Source: WHIO; Dayton247Now; MVT.
- **Litigation — no suit filed as of 2026-07-11.** Save Piqua retained counsel and is fundraising
  (~$300,000 GoFundMe) toward an injunction. `[reported]` Source: WHIO, 2026-06-02. **No lawsuit has
  been filed as of 2026-07-11** — an indirect check of the Miami County Case Search portal found no
  docket. `[open]` on any actual filing. *Next check:* re-query Miami County Case Search. If a suit
  lands, ingest the complaint and open a litigation register (as Urbana's Thor v. Urbana thread was).
  Lead `SAVE-PIQUA-SUIT` (#1487).
- **Moratorium:** demanded by organizers but no evidence the City adopted one. `[open]`/no.
- **Statewide ballot amendment — RESOLVED negative for 2026.** The proposed "Ohio Prohibition of Data
  Center Construction Amendment 2026" **did not qualify** for the 2026 ballot: Conserve Ohio had only
  ~73,031 of the required 413,488 signatures (44 of 88 counties, ~17%) by the 2026-07-01 deadline.
  Organizers publicly shifted to a **2027** attempt (signatures do not expire). `[reported]` Source:
  Ohio Capital Journal, 2026-06-19. *Next check:* the 2027 signature cycle. Statewide context — not a
  Piqua instrument. Lead `BALLOT-2027` (#1487).
- **Troy's (the city) Unified Development Code data-center provisions — a DISTINCT thread.** The City
  of Troy (county seat, downstream sister city) is separately writing data-center siting rules into a
  new UDC — a 10-acre minimum lot and a 1,000-ft setback from hospitals/schools/parks; a 2026-01-27
  public meeting drew 100+ opposed residents. `[reported]` Source: Troy Times Tribune, 2026-01-27.
  This is regulatory pre-positioning, **not** a disclosed Troy data-center project — do not conflate
  with Project Klondike (Piqua), same discipline as the Meta-attribution guard above. `[open]` on
  whether any actual Troy project sits behind it, and on the UDC adoption vote. *Next check:* Troy
  City Council UDC adoption. Lead `TROY-UDC` (#1487).
- **Advocacy sites (leads only, not verified):** stopohiodatacenters.org, piquadata.center,
  piquawatch.com, change.org petition, hntrbrk.com (investigative, higher credibility but not
  official). *One circulating "Epstein ties" piece is unverified — treat with strong skepticism.*

## 2 — No other confirmed Miami County activity pinned yet

Troy (the county seat's sister city, downstream on the Great Miami) has no confirmed data-center
campus pinned as of 2026-07-02. `[open]` — re-sweep on the next pass.

## 3 — What `SiteProfile.facility` now carries (#1482)

`_TROY_PIQUA.facility` is a **site-plan-grounded** `SiteFacility` (contrast Lima / Fort Wayne,
which are air-permit-grounded — same distinction the Urbana Technology Hub precedent, #1327,
established): it records the disclosed non-power attributes (`facility_type`,
`gross_floor_area_sqft=700000`, `disclosed_investment_usd`, `disclosure_citation`) and an
`[inference]` IT-load screening bracket (`it_load_citation`), with **`genset_count` / `genset_mw`
/ `air_permit_citation` left `None`** (no disclosed generation, confirmed-negative air-PTI
search). The bracket is **52.5 MW low / ~113.75 MW central / 175 MW high**, from the disclosed
700,000 sq ft gross floor area × the same 75–250 W/sq ft whole-building screening density band
Urbana uses. The two-building cooling statement establishes no IT density.
The ~180 MW candidate-tracker figure (§1, "Power draw") sits
just above (~3%) the top of this bracket — a `[reported]` cross-check only, never a disclosure.
[verified] The [signed service agreement](city-commission/2026-01-23-water-wastewater-agreement.parties.yaml)
establishes the water reservation that qualifies this facility for Reference.
The two-building estimate remains separate from the four-building plan.

## Standing watch & leads board

The open threads on this register are seeded to the site's leads board —
`data/site/troy-piqua/leads.yaml` (#1485) — so they surface in the bundle's `leads` feed and flip
the `story` readiness domain `absent → seeded` (troy-piqua is not yet in `STORY_SLUGS`; story
*registration* is a separate, later editorial call). Each lead is dated and sourced; nothing is
asserted above its tag. Next-check triggers:

| Lead | Thread | Next check |
| --- | --- | --- |
| `WATER-AGREEMENT` | signed "consumed and evaporated" clause vs. the public no-water account | any amendment; metered use once service starts |
| `OHD000001` | City determined no pretreatment permit is needed | the City's pretreatment annual report; an eSuite search for J5 LLC / Shaytura LLC |
| `WWTP-WLA` | reserved 1.0 MGD wastewater vs. 1PD00008 headroom | reconcile the two plant projections and isolate J5 discharge |
| `CONSTRUCTION-SWPPP` | construction-stormwater NOI | re-sweep OEPA eSuite before earthwork |
| `AIR-PTI` | generator air PTI (confirmed-negative 2026-07-11) | re-run the eSuite/DAPC search |
| `AES-FRANCHISE-ACCEPTANCE` | franchise void without AES Ohio's written acceptance by 2026-10-17 | ask the City Clerk |
| `CAMPUS-LOAD` | a PJM filing that appears to be this campus asks for 1,400 MW by 05/2033 | seek a public load breakdown by building after the redactions in ER27-852 |
| `CHARTER-138-EFFECT` | 25 MW charter cap vs. a campus already under contract | the certified result and the City's statement |
| `SAVE-PIQUA-SUIT` | opposition litigation (no suit as of 2026-07-11) | re-query Miami County Case Search |
| `BALLOT-2027` | statewide ban amendment (failed 2026) | the 2027 signature cycle |
| `TROY-UDC` | Troy's UDC data-center provisions (distinct thread) | Troy City Council adoption vote |
| `OTCA-PAUSE` | statewide OTCA exemption pause | HB 975 vs. SB 374 resolution |
| `KLONDIKE-J5` | Meta named by the City and by Meta; J5's ownership filing not held | J5 LLC formation / foreign-registration filings |
| `KLONDIKE-J3` | adjacent J3 Development LLC common control (`[inference]`) | OpenCorporates / shared agent |
| `KLONDIKE-DEED` | recorder deed instrument numbers | Miami County Recorder pull |

## Instruments to pull (priority order)

1. **J5 LLC / Shaytura LLC corporate filing** — resolve the state of formation (Nevada vs.
   Delaware) and confirm the Menlo Park address (the Meta attribution's load-bearing document).
   **Update (2026-07-11):** the state-of-formation question resolves as Delaware-formed / Nevada-
   foreign-qualified (not a contradiction); a manager (David Kling) and registered-agent signatory
   (Pamela Gregorski, CSC) are named `[reported]`/`[inference]` (see §1, "Corporate-filing
   refresh"). The primary filing document itself is still not ingested into the corpus — that
   instrument, and independent (non-Hunterbrook) confirmation of the Meta linkage, stay the pull
   target.
2. **Piqua Land Company / New Albany Company (NACO) prior-ownership lead** — confirm or refute via
   the Miami County Auditor/Recorder deed chain (currently a single non-primary, uncorroborated
   source; see §1).
3. **Miami County Auditor / GIS — DONE (#1483, 2026-07-13).** Pulled the `parcel_joined` layer 0:
   the campus is the **3 J5 LLC parcels = 607.842 ac** (`N44-101834`/`N44-101770`/`N44-101846`),
   committed as `data/reference/troy-piqua/parcel-assemblage.geojson` with owner/acreage/transfer/
   split-lineage. The ~174-ac "gap" was a **nested-scope artifact** (campus ⊂ annexation record ⊂
   business park), not a fourth parcel (see Acreage). **Remaining `[open]`:** (a) confirm/refute the
   adjacent **J3 Development LLC** parcel (`N44-101772`, 93.1 ac) as a related SPE — same `M40-WA022`
   split lineage, different Cincinnati mailing; (b) pull the recorder **deed instrument numbers** for
   the J5 conveyances (the auditor shows sale date/amount but not the OR book/page or instrument #).
4. **City of Piqua — DONE (2026-12-26).** The executed Water & Wastewater Agreement (Jan 23, 2026)
   is held. It confirms the reservation and does not settle the cooling question.
5. **OEPA air PTI** — re-check periodically for a backup generator PTI filing (SWDO, Miami County,
   entity "J5 LLC"); confirmed-negative as of 2026-07-11.
6. **Ohio EPA / EPA ECHO** — the Piqua WWTP NPDES 1PD00008 fact sheet (committed reference), and —
   now that OHD000001 is withdrawn — any **individual** NPDES permit or **industrial-pretreatment /
   sewer-use** record naming J5 LLC / Shaytura LLC.
7. **OTCA** — confirm whether any data-center sales-tax exemption was granted.

## Sources

- City of Piqua (project page, primary): [piquaoh.gov/1673/Data-Center-Project](https://www.piquaoh.gov/1673/Data-Center-Project)
- City of Piqua Power System: [piquaoh.gov/228/Power-System](https://www.piquaoh.gov/228/Power-System)
- City of Piqua Source Water Assessment (PWSID OH5501211): [2025 report PDF](https://www.piquaoh.gov/DocumentCenter/View/3012/2025-Source-Water-Assessment-Report-PDF)
- Ohio EPA (Piqua WWTP NPDES 1PD00008, Great Miami RM 114.3): [1PD00008 fact sheet PDF](https://dam.assets.ohio.gov/image/upload/epa.ohio.gov/Portals/35/permits/doc/1PD00008.fs.pdf)
- Ohio EPA (data-center general permit OHD000001 — **abandoned**, Community Notice 2026-07-21): [wastewater-discharges-from-data-centers--general-permit](https://epa.ohio.gov/divisions-and-offices/surface-water/permitting/wastewater-discharges-from-data-centers--general-permit)
- Data Center Dynamics: [data-center-project-coming-to-piqua-ohio](https://www.datacenterdynamics.com/en/news/data-center-project-coming-to-piqua-ohio/)
- Miami Valley Today (commission plans): [piqua-commission-hears-plans-for-new-data-center](https://miamivalleytoday.com/piqua-commission-hears-plans-for-new-data-center/)
- CivicCapacity (water/wastewater agreement): [water-world-what-was-negotiated](https://www.civiccapacity.com/p/water-world-what-was-negoitated-between)
- WHIO (legal action): [community-group-planning-take-legal-action-over-piqua-data-center-plans](https://www.whio.com/news/local/community-group-planning-take-legal-action-over-piqua-data-center-plans/J2HTZOA2XZDFPBILJ646NNTTY4/)
- OpenEI (City of Piqua EIA utility ID 15095): [City_of_Piqua,_Ohio](https://openei.org/wiki/City_of_Piqua,_Ohio_(Utility_Company))
- Ryan Grissinger tracker (180 MW, ~Dec 2029): [OH-DC-0028](https://ryangrissinger.com/issues/data-centers/OH-DC-0028)
- Hunterbrook (Meta attribution, investigative): [hntrbrk.com/meta-data-centers](https://hntrbrk.com/meta-data-centers/)
- Stop Ohio Data Centers (advocacy, leads only): [stopohiodatacenters.org](https://stopohiodatacenters.org/)
- Dayton Daily News (2026-07-07 construction-power/franchise vote): "Piqua takes step toward
  powering planned data center" (2026-07-09)
- OpenCorporates (J5 LLC / Shaytura LLC entity filings; Pamela Gregorski registered-agent
  cross-reference) and Meta's 2021 SEC filing (David Kling, VP/Deputy General Counsel) —
  corporate-filing refresh, 2026-07-11
- thislocallife.com (Piqua Land Company / New Albany Company prior-ownership lead) — a single
  non-primary source, uncorroborated

## Ballot thread — 2026-11-03 (added 2026-09-16)

**Piqua — charter §138, 25 MW, certified to the ballot.** City of Piqua Ordinance
**O-11-26** (as amended) places a charter amendment titled "Prohibition of Construction of a data
center" on the 2026-11-03 ballot, capping data centers at **25 MW**. The Miami County Board of
Elections verified **352 of 440** submitted signatures. `[reference]`

- ⚠️ **A second amendment may also be on it.** Save Piqua submitted a further §138 amendment on
  **2026-08-11** prohibiting "the construction, use and expansion of data centers and
  cryptocurrency-mining operations", and the Miami County BOE asked the **Secretary of State**
  whether it was filed in time. Whether Piqua carries one question or two is `[open]`.
- **Three recall petitions** — Mayor Jim Vetter, Vice Mayor Frank DeBrosse, Ward 3 Commissioner
  Rick Walker — are reported at "more than 1,250 signatures on each of the four petitions."
  Recall is **not** a data-center measure; it is recorded so the count is not inflated by it.
  `[reference]`
- Piqua's law director is reported noting a **pending Supreme Court of Ohio case on signature
  requirements** that "could change the certification." Unidentified. `[open]`
- ⚠️ This is **not** lead `BALLOT-2027`. That lead tracks the *statewide* Conserve Ohio amendment,
  which failed to qualify for 2026. The Piqua charter amendment is a separate local instrument and
  it **did** qualify. Do not let the statewide failure read onto it.

The network-level record is
[`data/extracted/legal/datacenter-legislation/local-ballot-2026-11.md`](../legal/datacenter-legislation/local-ballot-2026-11.md)
and its structured peer. **No certification is captured** — the controlling instrument is a county
board of elections record and the R.C. 149.43 route is queued there, so everything in this thread
is `[reference]`. **A ballot measure is not an outcome**: until 2026-11-03 this is a pending
instrument and it does not move this site's `readiness`.

## Update 2026-11-02

A web sweep for deltas since the 2026-09-16 ballot thread. **Every item is press**, so all are
`[reference]` (or `[reported]`) unless marked otherwise. No primary instrument was captured:
citizenportal.ai returned HTTP 403 and the Miami County BOE notice was not read.

- `[reference]` **The recall is on 2026-11-03, on a separate special-election ballot.** It
  targets Mayor Vetter, Walker and DeBrosse, with successor races on the same ballot. Verified
  signatures are 1,356, 1,379 and 1,250 (Dayton Daily News; WYSO, 2026-10-26). The thread above
  holds: recall is not a data-center measure.
- `[reference]` **The second §138 amendment, in numbers.** This is the ban on "construction, use
  and expansion of data centers and cryptocurrency-mining operations". It had **1,319 of 1,645**
  signatures verified. The City says its charter requires 1,250; Save Piqua argues the Ohio
  Constitution sets the threshold instead (Dayton Daily News, Sept. 15 agenda).
- ⚠️ `[open]` **The two sources conflict on when it is voted.** citizenportal.ai (search summary
  only, fetch refused) reports that on 2026-10-06 the Commission put three charter measures,
  including the data-center/crypto ban, on a **2027-02-02** special election. Dayton Daily News
  reports it advanced "for the Nov. 3 ballot". Whether O-11-26's 25 MW question is still on
  2026-11-03 is also unconfirmed this pass. All of it waits on the Miami County BOE notice.
- `[inference]` **One candidate for the unidentified signature case** above is *State ex rel.
  Blankenship v. Trenton City Council*, 2026-Ohio-3406 (No. 2026-1035, decided 2026-09-01). It
  read Art. XVIII §§8–9 in pari materia with §14, so a charter-amendment petition needs 10% of the
  votes cast at the last general municipal election. That is the same dispute Save Piqua raises.
  Nothing ties Piqua's law director to that case, so it stays a candidate, not an identification.
- `[reference]` **Lead `TROY-UDC`: Ordinance O-39-2026.** The draft UDC allows data centers only in
  heavy industrial, through Planned Development review. It had a Council public hearing around
  2026-10-07 and has **not been adopted** (citizenportal.ai, search summary only). The lead's next
  check is unchanged: the adoption vote. It is still regulatory pre-positioning, not a disclosed
  Troy project.
- `[open]`, searched and not found: any Save Piqua suit, and any J5 air PTI.

Sources for this section:

- Dayton Daily News, two ballots for Nov. 3: <https://www.daytondailynews.com/local/piqua-voters-will-need-two-ballots-for-nov-3-elections/article_2a129c72-37bb-5824-9bfe-16e998d64429.html>
- WYSO, 2026-10-26: <https://www.wyso.org/news/2026-10-26/piqua-special-recall-election-has-its-roots-in-a-data-center-dispute>
- Dayton Daily News, recalls and crypto ban: <https://www.daytondailynews.com/local/piqua-may-hold-elections-on-recalls-and-proposed-crypto-ban/article_0a394081-33aa-5bd2-a869-3b6539d136cd.html>
- citizenportal.ai (403 on fetch), Piqua: <https://citizenportal.ai/articles/10592244/ohio/miami-county/piqua/piqua-commissioners-place-three-charter-measures-including-data-center-ban-on-special-election-ballot>
- citizenportal.ai (403 on fetch), Troy UDC: <https://citizenportal.ai/articles/10569722/ohio/miami-county/troy/residents-urge-limits-or-ban-on-data-centers-during-troy-udc-public-hearing>
- Ohio Supreme Court slip opinion 2026-Ohio-3406: <https://www.supremecourt.ohio.gov/rod/docs/pdf/0/2026/2026-Ohio-3406.pdf>

## Update 2026-11-17 — the 2026-11-03 returns

Two Miami County Board of Elections reports were read; neither is captured into the corpus, so
every figure is `[reference]`, and neither is the **official** canvass (reported due by
2026-11-24).

**Charter §138 (25 MW) — YES 4,061 (66.70%), NO 2,027 (33.30%).** 6,242 ballots, 153 undervotes,
1 overvote — the board's unofficial canvass, 2026-11-03 21:50:26,
<https://www.boe.ohio.gov/miami/c/elecres/20261103results.pdf>.

- **It settles the "one question or two" `[open]` above.** The board's report carries a single
  Piqua data-center contest. The 2026-08-11 data-center/crypto amendment was not on the
  2026-11-03 ballot, which is consistent with the citizenportal.ai report of a **2027-02-02**
  special election for it `[reference]`; that date is still unconfirmed by any board record.
- ⚠️ **Effect on the Meta/J5 campus is `[open]`, and the City says so.** "It is unclear at this
  time if and how this Charter amendment may affect the Meta data center project currently
  underway within the Piqua I-75 Business & Industrial Park" — the City, quoted by Dayton Daily
  News (~2026-11-13) `[reference]`. Note that the quotation is the **City** naming Meta; it does
  not upgrade the attribution in §1 above from `[reported]`, because a quoted press statement is
  not the City's record. Do not report the vote as stopping the project.

**Recall special election — all three carried** (board's unofficial canvass, 2026-11-03 22:03:19,
4,440 ballots, <https://www.boe.ohio.gov/miami/c/upload/SpecialElection_PiquaSpecialElection.pdf>):

| Seat | For the recall | Against | Successor |
|---|---|---|---|
| 1st Ward Commissioner | **3,226** (72.95%) | 1,196 | Jim Sheats 1,592 / Alexander Hessler 1,550 |
| 3rd Ward Commissioner | **3,094** (70.33%) | 1,305 | Damon Wilson 2,954 (unopposed) |
| 5th Ward Commissioner | **3,089** (70.16%) | 1,314 | Kim Heisler 2,997 (unopposed) |

- ⚠️ The board's report names **seats**. That the recalled members are Vetter (Ward 1), Walker
  (Ward 3) and DeBrosse (Ward 5) is press (WYSO 2026-11-04) `[reference]`.
- ⚠️ The Ward 1 successor margin is **42 votes** — the one result here the official canvass could
  plausibly move.
- `[reference]` The City has cancelled Commission meetings until the new members are seated.

### Instruments to pull (added 2026-11-17)

- The Miami County BOE **official certifications** for §138 and the special election — capture
  both.
- The City's own statement on §138 and the Meta project, from the City rather than the press.

### Sources (added 2026-11-17)

- <https://www.boe.ohio.gov/miami/c/elecres/20261103results.pdf> and
  <https://www.boe.ohio.gov/miami/c/upload/SpecialElection_PiquaSpecialElection.pdf> — board
  reports `[reference]` (read, not captured).
- <https://www.wyso.org/government-politics-news/2026-11-04/piqua-voters-reject-data-centers-recall-city-commissioners>
- <https://www.daytondailynews.com/local/piqua-and-trenton-voters-approved-bans-on-large-data-centers/article_31fd66e3-370d-5190-9115-413295a5e5da.html>

## Update 2026-12-26 — the signed instruments

The City's [Data Center Project page](https://piquaoh.gov/1673/Data-Center-Project) links thirteen
documents, and all thirteen are now held (`data/documents/troy-piqua/city-commission/`, with
provenance in `filename-map.yaml`). Everything below was read from the page images unless tagged
otherwise.

### What the instruments change

| Topic | This register said | The instrument says |
| --- | --- | --- |
| Meta | `[reported]`, unconfirmed | The City's page and Meta's own fact sheet both name Meta. `[verified]` as their statements. J5's ownership filing is not held `[open]` |
| AES Ohio franchise | 40 years, first reading only | Ordinance O-7-26 **passed 4-1 on 2026-08-18** for **30 years**. Void unless AES Ohio accepted within 60 days; no acceptance held `[open]` |
| Construction power | 10 MW, ~$5.13M | Confirmed: 10 MW maximum, $5,132,888, executed 2026-08-03 `[verified]` |
| Water reservation | 500,000 GPD to 2.0 MGD, from press | Confirmed, with a yearly limit of 500,000,000 gallons (1.37 MGD average) `[verified]` |
| Wastewater reservation | ~1.0 MGD | 1,000,000 GPD and 250,000,000 gallons a year `[verified]` |
| Pretreatment permit | expected to disclose the load | The City determined J5 is not a Significant Industrial User; none is expected `[verified]` |
| NDA | signatory contested | Dated 2024-07-03, signed by the **Piqua Improvement Corporation**, not the City `[verified]` |
| TIF | 100% of real property, "stacked" | 100% of the **increase** in value, and subordinate to the CRA `[verified]` |
| CRA | `[verified]` | The CRA legislation is not held; the terms are recitals `[verified: recital]` |
| PILOT | $735,000 per building for 15 years | Three tiers with a $1,470,000 floor in years 6-20 `[verified]` |
| Permanent jobs | ~50+ | 50 in the City's 2025-11-03 slides; 100+ in Meta's later fact sheet `[reference]`. No agreement commits to a number in the pages read |
| Utility infrastructure | ~$76M | $78M in the City's slides, ~$80M in Meta's fact sheet `[reference]`. The TIF agreement's estimate is $76,547,177 `[verified]` |
| Execution date | all agreements signed 2026-01-23 | That is the effective date. Signatures run from October 2025 to February 2026, and some are undated `[verified]` |

### The cooling conflict, sharper and still open

- `[verified]` The signed agreement says "a significant amount of Water entering the Project ... will
  be consumed and evaporated" (Section 6(f)).
- `[verified]` J5 represented that its discharge would be "primarily of unpolluted non-contact cooling
  water" (Section 2(d)).
- `[reference]` Meta's fact sheet says a closed loop with dry coolers "requires no operational water
  for cooling", with yearly use like "approximately two full-service restaurants".

Neither side is a measurement, and the agreement names no equipment. The fact sheet is the later
document and no amendment is held, so a design change is possible and not shown. The January 1 update below
models the two buildings described in the July minutes. Do not describe the difference as a breach: nothing in the agreement requires the
campus to use the water it reserves.

⚠️ **Metered use is contractually confidential** (Section 12(l)). The City must hold a records request
at least ten business days for J5 to contest it. The clause also says it does not override Ohio
public-records law. `[verified]`

### Load

No City instrument states an operating load. The 10 MW is construction power `[verified]`.

**PJM need `Dayton-2025-007` probably describes this campus** `[inference]`. AES Ohio reports "a
datacenter customer request for service in the vicinity of its Eldean Substation in Piqua, OH".
The filing names no customer. Read from the slide images `[verified]`:

| Requested in service | First schedule (need meeting 2025-07-08) | Current schedule (2026-02-03, repeated 2026-05-08) |
| --- | --- | --- |
| 12/2027 | 45 MW | 45 MW |
| 12/2028 | 205 MW | 205 MW |
| 05/2029 | | 365 MW |
| 12/2029 | 440 MW (struck out) | 600 MW |
| 05/2030 | | 870 MW |
| 12/2030 | 600 MW (struck out) | |
| 11/2031 | | 1,140 MW |
| 05/2033 | | 1,400 MW |

The February deck strikes the 440 and 600 MW rows and adds the new ones in red, so the second
schedule **replaces** the first and is not an alternative to it.

Why it is probably this campus:

- PJM's map marks the customer with a star. Fitted to the Census coordinates of seven towns on the
  same map, the star's center falls about 0.15 mile from the J5 parcels. The seven towns fit to
  within 0.45 mile, but the map draws its substations loosely: Eldean sits about a mile from its place
  in the federal line layer. So the star is good to about a mile, not to a parcel `[inference]`.
- Ordinance O-7-26 lets AES Ohio serve one customer in the City, J5 LLC, and says that customer
  seeks to connect directly to the interstate transmission grid `[verified]`.
- AES Ohio's construction service agreements for Piqua at the Federal Energy Regulatory Commission
  (FERC) are with J5. FERC's index lists the public copies as "AES Ohio - J5 - Piqua CSA" (docket
  ER26-3752, accession 20260910-5277) and "AES Ohio-J5-Piqua CSA" (ER27-852, 20261217-5158)
  `[verified]`, index read 2026-12-26. FERC rejected the first by order of 2026-12-16
  (20261216-3045), and AES filed the second the next day.

[verified] The [December 17 letter](https://elibrary.ferc.gov/eLibrary/filedownload?fileid=19270837-0BE0-CED9-9F7D-A2852DA00000)
(pp. 1, 4) identifies J5 and the new customer feeds. In [public Attachment B](https://elibrary.ferc.gov/eLibrary/filelist?accession_number=20261217-5158),
Exhibit C (PDF pp. 32–33) connects West Milton–Eldean to Concord and Miami–Shelby to
Brown. The three 138 kV and six 345 kV feeds match the May slides [inference].
The maximum contract capacity and schedule values are redacted (PDF pp. 31,
36, 46–47). See the [comparison](../../research/campus-demand-2026-12-31/findings.md#troy-piqua).

The May deck's plan has four phases with a new "Concord" substation near the customer and a new
"Brown" substation to the east. It totals **$591.5M**, is projected in service 2032-06-30, and has the
status "Conceptual". Two items, $8.4M and $14.8M of customer feeds, are marked "Paid by Customer"
`[verified]`.

⚠️ **1,400 MW is a request, not an approval, a contract or a use.** The 52.5 to 175 MW bracket in §3
is unchanged. It screens the computing load of the two disclosed buildings from their floor area
`[inference]`, while PJM's figure is a total grid request. J5's wetland filing describes four buildings.
The floor area and IT demand of the additional two remain [open].

Sources: [2026-02-03 deck, item 06](https://www.pjm.com/-/media/DotCom/committees-groups/committees/teac/2026/20260203/20260203-item-06---dayton-supplemental-projects.pdf),
slide 3, and [2026-05-08 deck, item 05](https://www.pjm.com/-/media/DotCom/committees-groups/committees/teac/2026/20260508/20260508-item-05---dayton-supplemental-projects.pdf),
slides 3-8, both held in `data/documents/grid/wilmington/`. The first schedule was also read in the
[2025-07-08 deck, item 05](https://www.pjm.com/-/media/DotCom/committees-groups/committees/teac/2025/20250708/20250708-item-05---dayton-supplemental-projects.pdf),
slide 7, held in `data/documents/grid/urbana/`. Line positions: the federal
[transmission-line layer](https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/US_Electric_Power_Transmission_Lines/FeatureServer/0),
read 2026-12-26.

## December 22 utility extension along the J5 property

[verified] [Ohio EPA DSWPTI-261217](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=4462046)
(PDF pp. 1–2) authorizes installation of Piqua's Drake Road and Washington
Road utility project, DSW-8482. The [engineering plans](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=4462047)
label J5 LLC and identify parcel N44-101834 at 2675 W Farrington Road
(PDF pp. 30–31). Page 10 calls for a cap for future connection. A property
label along the route cannot establish a completed customer connection.
The utility plans do not resolve the campus cooling design or electric load.

Permit SHA-256 `b8e8dbed17deb1519f3383e9fc31c2c7a3be82e0555ea221b0f5d0f13d960bd1`.
Plan SHA-256 `d1c0ce01b0f345ebaaf4efe94004cced76eb72f70b54f91143fce74e8d04ddb8`.

## December 31, 2026 · Four buildings in the wetland application

[verified] J5's [February 11 filing, §2C](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=4002783)
describes approximately 577 acres, four data center buildings, a network
building, an administrative building, six generator pads, one utility
substation and three data center substations. The [January filing](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=3973794)
already included the four buildings. This is a difference in scope from
the city's two-building estimate. It does not establish a later expansion.

[verified] [Ohio EPA authorization 262358W](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=4003729)
identifies J5, a data center and the same project point (40.113282, -84.251579).
The authorized impacts cover 0.09 acre of non-forested and 0.01 acre of forested
wetlands. A [March 19 receipt](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=4050698)
records one $139,920 payment for 0.2 acre of wetland credits and 334 linear feet
of stream credits. [Ohio EPA acknowledged the purchase](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=4051351)
on March 20. The notice closes the mitigation purchase requirement only.

[open] The 700,000 sq ft screen still covers two buildings. Neither their
floor area nor their power density can be assigned to the remaining pair.
Pad count cannot establish engine count or MW. The filing does not settle
the cooling question in the [signed water agreement](city-commission/2026-01-23-water-wastewater-agreement.parties.yaml).

## December 31, 2026 · Project Klondike cooling

[reference] In a [November 2 letter](https://miamivalleytoday.com/meta-ehs-lead-talks-about-data-centers/),
Meta's Christopher Hibbert explicitly includes Piqua among planned closed loops
using dry coolers. This corroborates [Meta's stated design](https://datacenters.atmeta.com/investing-in-piqua/).
It supplies neither a heat balance nor a revision to the
[January agreement](city-commission/2026-01-23-water-wastewater-agreement.parties.yaml)
§§2(d), 6(f). [open] A schedule showing whether the outdoor coolers include
evaporative assist, or an amended discharge calculation, could resolve the conflict.

## January 1, 2027 · Drake Road booster and campus operating demand

[verified] In the [December 22 City Commission packet](https://piquaoh.api.civicclerk.com/v1/Meetings/GetMeetingFileStream%28fileId=1551,plainText=false%29#page=88)
pp. 88–89, Water Department staff link project 24-17.3 to J5 Tier II
conveyance scope 6. The proposed 6 MGD booster serves the Western Pressure
Zone and connects it to the Central zone. J5 funds the work through escrow.
That shared hydraulic rating cannot size customer demand. Packet pp. 34–35
record the December 8 discussion of the earlier evaporation expectation.
The proposed resolution on pp. 90–91 has a blank vote block.

[reference] [Miami Valley Today, December 10](https://miamivalleytoday.com/new-piqua-commission-tables-data-center-booster-station/)
reports 150,000–200,000 gallons per day during construction and approximately
20,000 gallons per day in operation with closed-loop HVAC. It reports the
water director describing substantial evaporation as an earlier expectation.
The operating figure has no cooling breakdown, averaging interval or phase.

[inference] Even if all 20,000 gallons were consumed by cooling during
a day at the two-building IT midpoint of 113.8 MW, the implied intensity
would be only 0.028 L/kWh (20,000 × 3.78541 / (113,800 × 24)).
At the modeled 1.8 L/kWh tower assumption, that much water would serve
about 1.75 MW over a day. This comparison requires matching phases,
supply sources and operating periods. It favors low water use under those
assumptions but cannot separate dry coolers from intermittent wet assist.
Keep the operating projection out of the peak and metered fields. The
[agreement](city-commission/2026-01-23-water-wastewater-agreement.parties.yaml)
still reserves 2 MGD at Tier II. [open] Peak cooling makeup and design.

### Two-building design · January 1, 2027

[verified as a recorded statement] The [July 21 commission packet](https://piquaoh.api.civicclerk.com/v1/Meetings/GetMeetingFileStream%28fileId=1328,plainText=false%29#page=13)
includes July 7 minutes. Page 13 identifies Matt McQuade of Piqua Land Co.
and records municipal supply. On p. 14 he links **two buildings** to dry
cooling and predominantly domestic water demand. The minutes are included
for approval. [reference] [Meta](https://datacenters.atmeta.com/investing-in-piqua/)
specifies a closed loop and dry coolers.

[inference] Apply `closed_loop_dry` at reference grade to the **two-building**
700,000 sq ft scenario. This models negligible operational cooling makeup.
The 20,000 gallons/day estimate is a cross-check only. Keep the conflict
with the signed reservation in the reconciliation feed. [open] As-built
equipment, peak assist, fill and top-offs, metered use and the other two
buildings in the February wetland filing. No claim of zero campus water use.
