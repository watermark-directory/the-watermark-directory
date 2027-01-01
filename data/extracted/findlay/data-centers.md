# Findlay / Hancock County, OH — Data-Center Activity Register

Discover-and-pin register for the Findlay onboarding — the **I-75 corridor** sweep required by
#1459 (epic #1265). Status **as of 2026-07-16** (research refresh 2026-07-10). Tags are BOSC
evidentiary discipline: `[verified]` = cited public source, `[inference]`, `[open]`, `[reference]`.
Unlike a pure discover-and-pin sweep, this one has an **affirmative, doubly-sourced finding**: a
disclosed, operating large-load facility whose MW is verified from both sides via SEC instruments
(entry 1). Every figure is cited; none is fabricated. Do not bridge the Lima/Allen County graph
onto Hancock County — there is no evidentiary link.

## Disambiguation guardrail

Findlay is **not** an affirmative-negative county (contrast Ottawa #1423). Every entry below is
confirmed as genuinely Hancock County, OH.

⚠️ **The critical guard: MARA Holdings, Inc. ≠ Marathon Petroleum Corp.** Two unrelated companies,
both attachable to the string "Marathon … Findlay, Ohio":

- **MARA Holdings, Inc.** (NASDAQ: **MARA**) — a bitcoin-mining company, formerly **Marathon
  Digital Holdings**. It is the 150 MW take-or-pay customer of the One Power hub (entry 1).
  `[verified]`
- **Marathon Petroleum Corp** (NYSE: **MPC**) — the petroleum refiner **headquartered in Findlay,
  OH**, and a Hancock-County NPDES/air permittee. It has **no** relationship to the data-center
  activity here. `[reference]`

Never merge these two entities in the EntityGraph. Add an explicit disambiguation note to both
entity records. The name collision ("Marathon … Findlay") is exactly the trap this guard exists
to catch.

## 1 — MARA Holdings at the One Power "Findlay Megawatt Hub" (MWHub 01)

The one confirmed operating large-load facility in the county. Verified from **both sides** — the
host's SEC filing and the customer's own release.

- **Host / operator:** One Power Co (privately held; CEO Jereme Kent). `[verified]`
  Source: One Power Co Form S-1, EDGAR CIK 2039139.
- **Anchor customer:** MARA Holdings, Inc. (NASDAQ: MARA; ex-Marathon Digital Holdings) — bitcoin
  mining. `[verified]` Source: One Power S-1 + MARA 2024-11-11 release.
- **Facility name:** MWHub 01, the "Findlay Megawatt Hub." `[verified]`
- **Location:** ~170-acre campus in Allen Township, Hancock County — I-75 at TR 215 / CR 99.
  `[verified]` Source: One Power S-1.
- **Capacity:** "Current Capacity 30 MW, Planned Maximum 150 MW, Status: **Operating**." First
  energized 2023 with "the first fully digital substation in the United States." `[verified]`
  Source: One Power S-1.
- **Contract:** MARA leases **150 MW for 15 years, take-or-pay** — payment "due regardless of
  whether or not the customer elects to purchase power." `[verified]` Source: One Power S-1.
- **Customer corroboration:** MARA's 2024-11-11 release describes "a **150-megawatt operation in
  Findlay, Ohio**, which already has **30 megawatts of capacity**," part of ~372 MW across three
  Ohio sites, with full energization **intended by end-2025**. `[verified]`
  Source: [ir.mara.com/news-events/press-releases/detail/1375](https://ir.mara.com/news-events/press-releases/detail/1375/mara-adds-372-megawatts-of-capacity-in-ohio-with-152-megawatts-operational-and-220-megawatts-in-development).
- **Operating phase:** [reference] The June 4, 2026 hearing record below still
  describes a 30 MW site. [inference] MARA's quarterly charts strongly link
  Findlay to 60 MW operational as of September 30, 2026. See the
  [Ohio comparison](../../research/findlay-expansion-2027-01-01/findings.md).
  [open] Actual draw, expansion equipment and full 150 MW energization.
- **Gross capacity and cooling, December 31, 2026.** [reference] The Findlay
  card in [MARA's location directory](https://www.mara.com/locations) labels
  150 MW as gross site capacity. [verified] One Power's S-1 describes the
  30 MW transformer bay and the 150 MW site lease. [inference] At full
  capacity, the mining cooling scenario below implies 100–130.4 MW
  IT with 113.2 MW at PUE 1.325. Use the gross 150 MW once for grid comparisons.
  The historical transformer rating supplies no floor on present server load.
- [open] The [operator's water discussion](https://www.mara.com/posts/the-digital-gold-rush-how-much-water-does-bitcoin-mining-actually-use)
  describes immersion technology and a different facility's water use. The
  Findlay aerial identifies containers without specifying their heat rejection.
  Neither source establishes cooling water consumption here.

### Corporate chain

- **One Power Co** — IPO Form S-1 filed **2025-01-23**; **withdrawn (Form RW) 2025-05-09**; Form D
  private placement **2025-07-23** (EDGAR CIK 2039139; DRS 2024-11-12). September 2025
  reorganization / layoffs + a lender workout. `[reference]`
- **OnSite Partners acquired One Power Company** — announced **2026-02-16**. OnSite is owned by
  funds advised by **Basalt Infrastructure Partners**. `[verified]`
  Source: [onsitepartners.com/news/onsite-partners-acquires-one-power-company](https://onsitepartners.com/news/onsite-partners-acquires-one-power-company-to-expand-distributed-generation-portfolio/).
- **OnSite + AEP + Basalt** data-center-power collaboration (Bloom fuel cells) — announced
  **2025-06-12**. `[verified]`
  Source: [onsitepartners.com/news/onsite-partners-aep-and-basalt-infrastructure-partners-collaborate](https://onsitepartners.com/news/onsite-partners-aep-and-basalt-infrastructure-partners-collaborate-to-bring-power-solutions-to-data-centers/).

### Land assembly

- 110 ac @ **$5.9M closed 2026-03-05** (North Findlay Industrial Park) + 40 ac in 2025 + the 74-ac
  wind campus. `[reference]` The Ohio Register.
- **The land of record is now committed** (#1462):
  [`data/reference/findlay/parcel-assemblage.geojson`](../../reference/findlay/parcel-assemblage.geojson)
  — **eight Allen Township parcels, 108.65 ac CAMA / 105.873 ac planar**, standing in **three One
  Energy vehicles**: `ONE ENERGY ENTERPRISES LLC` (the 4.07-ac office at 12411 TR 215),
  `OEE XX LLC` (69.82 ac at CR 216) and `OEE XXX LAND LLC` (six parcels on TR 99). The holding is
  **two blocks 200 m apart**; the **north block is 73.89 ac**, matching the reported 74-ac wind
  campus, and **seven of Hancock County's ten wind turbines** (USGS USWTDB) stand inside the
  holding. `[verified]`
- **The grantee vehicle for the 2026 and 2025 purchases is still `[open]`, and that is
  *unsearched*, not empty.** Hancock County publishes no parcel ArcGIS REST; the only
  machine-readable source is the OGRIP statewide public view, whose Hancock slice is a
  **2023-05-08** export that predates both closings. The Auditor's live CAMA is Beacon/Schneider
  only and returns **Cloudflare HTTP 403**; the Recorder's index is **Kofile CountyFusion**, whose
  guest login 404s outside a browser session (both probed 2026-08-02). The instrument to pull is
  the deed, by hand or with a recorder account.
- **The S-1's "~170-acre campus" is not reconciled to the 108.65 ac of record and is not forced to
  be** — the 61-ac gap is consistent with the 2025 40-ac purchase plus land held by lease, option,
  or a vehicle whose mailing label reads neither `OEE` nor `ONE ENERGY`. No parcel was invented to
  close it. Likewise **12385 TR 215**, the hub's own SEC address, appears in no parcel in the 2023
  slice (12411 TR 215, the office, is the nearest) — `[open]`.
- [verified] The [October 6, 2026 trustee minutes, p. 1](https://allentwphancockoh.gov/wp-content/uploads/2026/11/10-06-2026.pdf#page=1)
  record OnSite Partners presenting maps for a possible data center near
  TR 99. [open] The minutes do not identify the purchased parcels by deed
  or establish an operator for the proposed campus. See the proposal below.

### Water / hydrology hook

- **Cooling design:** `[open]` — MARA has not stated the Findlay cooling design. The One Power hub
  is a behind-the-meter natural-gas-generation compute campus; bitcoin-mining loads span
  air-cooled, immersion, and hydro-cooled designs. `cooling_model` stays `UNKNOWN` (bracketed
  range, never the evaporative default).
- **Max withdrawal / consumption:** `[open]` — no disclosed water-service agreement or withdrawal
  figure for the hub (contrast Sidney's Res 26-26 1.0 MGD ceiling). No figure invented.
- **Receiving water (context):** the Blanchard River at Findlay — design 7Q10 **0.21 cfs** at the
  city WPCC's outfall (RM 56.42), cited to Ohio EPA fact sheet 2PD00008\*UD Table 12. `[verified]`
  The derived 8.67 cfs at gage 04189000 this bullet used to carry was retired for this reach by
  #1458: that gage is regulated (Findlay Reservoir low-flow augmentation) and sits below the WPCC
  outfall. Unregulated Blanchard gages publish 0–0.03 cfs. Note this is the *municipal plant's*
  denominator, not the hub's — MARA discloses no water draw, so no facility screen is run.

### Hydrology screen

`[open]` — no disclosed water draw for the MARA operation, so no assimilative screen is run. Leave
open until a water-service agreement, an NPDES industrial permit, or a cooling spec discloses a
figure. Do not invent one.

### Regulatory record (status as of 2026-07-16)

- **Ohio EPA air PTI (generator banks):** `[open]` — **no One Power / MARA generator-bank PTI
  found at web level.** The behind-the-meter natural-gas generation implies air permitting, but no
  instrument was reachable. Instrument to pull: OEPA Air Pollution Control / NWDO **eSuite**,
  search "One Power," "MARA," "Marathon Digital," Hancock County / Allen Township, 2023–2026.
- **Construction-stormwater NOI:** `[open]` — a NOI for the 110-ac North Findlay parcel is
  expected but not confirmed. Instrument to pull: OEPA Division of Surface Water CGP NOI.
- **OHD000001** (the statewide data-center-discharge general permit) is **WITHDRAWN**, not
  pending: public-noticed as a draft 2025-10-31 (hearing 2025-12-17), comments closed
  **2026-01-16**, and on **2026-07-21** Ohio EPA published a Community Notice declining to
  finalize it and calling individual NPDES issuance "the most appropriate path forward."
  `[verified]` Two consequences here. (1) The **comment record survives the permit** and is still
  worth pulling — the docket is now the record of *why* the permit died, and it should be scanned
  for Findlay-area commenters. `[open]` (2) The **discharge ask is re-aimed** (#1883): no coverage
  list will ever exist, so on a direct-discharge path only an **individual** NPDES permit remains,
  and a campus blowing down to the City sanitary sewer holds no NPDES permit at all — its
  disclosing instrument is the City of Findlay's **industrial-user / pretreatment permit and
  sewer-use agreement** (#1688). Which route MARA takes is not established `[open]`.
  Source (hearing slides): [dam.assets.ohio.gov … OHD_DataCenter_PP-FINAL-PresentationFull-Slides](https://dam.assets.ohio.gov/image/upload/epa.ohio.gov/Portals/35/permits/Data_Centers/OHD_DataCenter_PP-FINAL-PresentationFull-Slides-Correct.pdf).
  Source (withdrawal): `data/documents/oepa/2026-07-21-ohio-epa-will-not-finalize-data-center-general-permit.npdes-general-permits.html`.
- **Ohio SOS entity registrations:** One Power Co, MARA Holdings, Inc. `[open]` — not pulled.

## 2 — Watch surface (in-county, no instrument yet)

- **+300 MW made available in 2024** via a One Power "standalone interconnection site" expansion
  (S-1) — **no named customer.** `[open]` **Still open after a four-route search (#1464)**, and
  the search itself is now the record: the claim is one sentence in a registration statement that
  was **withdrawn** before it went effective, and that filing never names AEP or PJM anywhere. PJM
  is structurally the wrong forum (its queue is a *generation* queue; large load reaches PJM only
  as an aggregate zone forecast), AEP's load contracts are not published, OPSB may have no
  jurisdiction — and the one decisive route, PUCO's docket, **could not be searched at all**
  because `dis.puc.state.oh.us` rejects automated retrieval. So this is an open question with a
  known next step, not a negative finding. Read it as a *disclosed development claim*, never as
  documented grid capacity. **Not** in the `SiteFacility` basis.
  Source: `data/extracted/grid/findlay/megawatt-hub-interconnection.gap.yaml`.
- **Tall Timbers West** and **Findlay International Park** — industrial-park capacity to watch; no
  disclosed data-center tenant. `[open]`

### Grid posture (the tariff the load would sit under)

The power side of this facility story is worked in
[`data/extracted/grid/findlay/`](../grid/findlay/) (#1464). Three things bear directly on the
entries above:

- **AEP Ohio Schedule DCT names crypto mining outright.** Its "Mobile Data Center" definition
  reaches electronic information services "(including mining of cryptocurrency)" above 25,000 kW,
  and MARA's contracted 150 MW is six times that threshold. A Mobile Data Center customer must
  also give a **sworn statement under penalty of perjury** that it is not affiliated with a foreign
  adversary under 15 C.F.R. § 7.4 — the only attestation anywhere in the schedule. `[verified]`
  Source: P.U.C.O. No. 22, Original Sheet Nos. 223-1, 223-7.
- **The +300 MW would convert the site to New Load by the tariff's own definition.** "Existing
  Load that signs a new ESA to increase its contract capacity by more than 25,000 kW" *is* New
  Load — and +300 MW is twelve times that trigger, so the pre-tariff grandfather cannot absorb it.
  `[inference]` — the conclusion follows from the sheets; the premise (an executed pre-2025-07-23
  agreement) is `[open]`.
- **Who holds the AEP Ohio service agreement here is unestablished.** One Power owns the site and
  its own transmission-voltage substation; MARA leases capacity behind it. Whether Schedule DCT
  reaches the host, the tenant, or neither turns on a contract nobody has produced. `[open]` —
  lead `HUB-ESA-CUSTOMER`.

## 3 — Corridor context (adjacent counties, out of scope for this site)

Context only — these are **not** Hancock County entries and are **not** in scope for the Findlay
node (the disambiguation guardrail: adjacent-county projects are context, not entries):

- **Meta "Project Accordion" ($800M+)** — Bowling Green / Wood County (the Bowling Green node,
  epic #1433). `[reference]`
- **Shawnee Township 18-month data-center moratorium** — Allen County (the Lima node's county).
  `[reference]`

## 4 — Negative checks (per-source)

- **stopohiodatacenters.org:** no Hancock County entry as of the 2026-07-10 sweep. `[verified]`
- **EPA ECHO / NPDES:** no NAICS 518210 or data-center-type NPDES permittee in the committed
  Maumee NPDES inventory (0 matches). `[verified]`
  Source: `data/reference/echo/maumee-wwtp.all-npdes.yaml`.
- **RSEI TRI inventory (Hancock County, v234, 29 facilities):** no NAICS 518210 entry; no
  data-center SIC. `[verified]` Source: `data/reference/rsei/findlay/inventory.yaml` (FIPS 39063).
- **OEPA air PTI web search:** no One Power / MARA generator-bank PTI reachable at web level
  (see Regulatory record). `[verified — negative]`
- **PJM committee material (2026-07-31 sweep):** AEP's own 2025-09-16 Load Analysis Subcommittee
  presentation of Ohio large-load additions names **no county, substation, customer or project**
  in seven slides — only zone totals (38 GW queue → 13.0 GW of DCT study requests → 11.1 GW after
  the tariff provision). `[verified — negative, structural]` A Findlay load could not have appeared
  there even if one exists. Source: `data/documents/grid/findlay/20250916-item-04f---aep-large-load-request.pdf`.
- **AEP Ohio filings + DCT reporting (2026-07-31 sweep):** the Ohio regulatory-filings index carries
  exactly two Hancock County entries, both the Rocky Ford *solar* interconnection pair; AEP's
  2026-02-13 report to the PUCO (5,642 MW signed under the tariff, 17,861 MW total through 2035) is
  territory-wide and mentions neither Findlay, Hancock County, One Power nor MARA.
  `[verified — negative, web-level]`
- **Hancock-Wood Electric Cooperative (re-checked 2026-07-31):** no large-load or data-center
  customer on the co-op's own news feed, and Ohio's Electric Cooperatives' 2026-05-25 statement
  that "some of Ohio's 24 electric distribution cooperatives have been approached" names no
  cooperative, county or MW figure and never mentions Hancock-Wood or Findlay.
  `[verified — negative, web-level]`
- **PUCO Docketing Information System:** ⚠️ **not a negative — an access failure.** Every request
  returned an application-firewall page, so the docket that would actually carry a Findlay
  large-load instrument is **unsearched**. Do not read its silence as absence.
  `[open — access blocked]` Lead `PUCO-DIS-ACCESS`.

A negative check tagged `[verified]` is a result, not a gap — it protects the record.

## Instruments to pull (priority order)

1. **One Power Co Form S-1** (EDGAR CIK 2039139) — the primary disclosure of the hub capacity +
   the MARA take-or-pay contract (already cited; ingest for the corpus).
2. **MARA Holdings 10-K / operations updates** — resolve the 2026 energization status `[open]`.
3. **Hancock County Recorder / Auditor** — deed(s) for the 110-ac (2026-03-05, $5.9M) and 40-ac
   (2025) purchases: grantee vehicle, parcel IDs, consideration, instrument number. ⚠️ **Both county
   systems refuse automated retrieval** (Beacon/Schneider CAMA = Cloudflare 403; Kofile CountyFusion
   recorder index = login-gated, guest POST 404s), so this is a **manual or account-authenticated
   pull**, not a scriptable one — probed 2026-08-02 under #1462. The **74-ac wind campus is already
   answered** (parcels `020000004530` + `020001001794`); what is missing is the post-2023 chain.
4. **OEPA Air PTI** (NWDO eSuite) — One Power / MARA generator-bank permit(s), Allen Township.
5. **OEPA CGP stormwater NOI** — the North Findlay Industrial Park construction coverage.
6. **OHD000001 comment docket** — scan for Findlay-area commenters.
7. **The hub's AEP Ohio electric service agreement / letter of agreement** — the single document
   that would settle who the Schedule DCT customer is, whether the site is Existing or New Load,
   and whether the +300 MW is contracted. Not published; a PUCO records request is the route
   (#1464 narrowed the target from "PJM / PUCO / AEP interconnection" to this).
8. **PUCO docket 24-508-EL-ATA (by hand)** — the Commission's Opinion and Order, and any filing
   naming One Power / One Energy. `dis.puc.state.oh.us` blocks automated retrieval, so this needs
   a browser or a written request. Lead `PUCO-DIS-ACCESS`.
9. **Ohio SOS** — One Power Co and MARA Holdings, Inc. registrations.

## Sources

- One Power Co Form S-1 (EDGAR CIK 2039139): [sec.gov/Archives/edgar/data/2039139/…/onepowercompany-sx1a.htm](https://www.sec.gov/Archives/edgar/data/2039139/000162828025002278/onepowercompany-sx1a.htm)
- MARA release, 2024-11-11: [ir.mara.com/news-events/press-releases/detail/1375](https://ir.mara.com/news-events/press-releases/detail/1375/mara-adds-372-megawatts-of-capacity-in-ohio-with-152-megawatts-operational-and-220-megawatts-in-development)
- OnSite acquires One Power (2026-02-16): [onsitepartners.com/news/onsite-partners-acquires-one-power-company](https://onsitepartners.com/news/onsite-partners-acquires-one-power-company-to-expand-distributed-generation-portfolio/)
- OnSite + AEP + Basalt (2025-06-12): [onsitepartners.com/news/onsite-partners-aep-and-basalt-infrastructure-partners-collaborate](https://onsitepartners.com/news/onsite-partners-aep-and-basalt-infrastructure-partners-collaborate-to-bring-power-solutions-to-data-centers/)
- The Ohio Register (2026-03-25, land assembly + speculation, use for leads not primary facts): [theohioregister.com/findlay-hiding-looming-data-center-project](https://www.theohioregister.com/findlay-hiding-looming-data-center-project/)
- Baxtel MARA listing (secondary): [baxtel.com/data-centers/mara-holdings](https://baxtel.com/data-centers/mara-holdings)
- OHD000001 hearing slides (OEPA): [dam.assets.ohio.gov … OHD_DataCenter_PP-FINAL-PresentationFull-Slides](https://dam.assets.ohio.gov/image/upload/epa.ohio.gov/Portals/35/permits/Data_Centers/OHD_DataCenter_PP-FINAL-PresentationFull-Slides-Correct.pdf)
- Grid posture (#1464), committed source bytes + structured reads:
  [`data/documents/grid/findlay/`](../../documents/grid/findlay/) ·
  [`data/extracted/grid/findlay/`](../grid/findlay/)

**Citation correction (#1464).** This file and `_FINDLAY` previously cited One Power's
registration statement as a "Form S-1/A." EDGAR types the 2025-01-23 filing (accession
0001628280-25-002278) as **S-1** — only the exhibit filename `onepowercompany-sx1a.htm` suggests
an amendment, which is what a JOBS Act confidential-submission lineage looks like: the first
*public* filing after a DRS and DRS/A is a Form S-1 even though its content amends the draft. All
citations here now read S-1.

## December 31, 2026 · Mining cooling and the operating boundary

[reference] MARA's [environmental response](https://financialfilings.com/filings/mara-holdings-inc/environmental-social-information/2026/76080955/)
identifies Findlay alongside Hannibal and Hopedale in §7.1.1.3. In §3.6.1 the
company reports no water for cooling mining server hardware and describes
air and immersion systems. The example with measured gallons is in Texas.

[reference] In the [June 4 Ohio committee record](../legal/select-committee-2026/hearings-audio/bosc-committee-hearing-2026-06-04-pm2.index.yaml),
MARA's representative describes those methods across the Ohio mines and says
they avoid freshwater cooling. See the [machine transcript](../legal/select-committee-2026/hearings-audio/bosc-committee-hearing-2026-06-04-pm2.transcript.md)
at 01:09 and 01:33. The 12:42 discussion concerns testing and a Long Ridge example.

### January 1, 2027 · Which phase does the cooling statement cover?

[reference] At 03:09 the witness lists three Ohio locations. At 16:09–16:28
the witness describes their capacities separately. The transcript renders
Findlay as “Finley.” [inference] The other two names (Hannibal and Hopedale)
and the third site's 30 MW match [MARA's November 2024 announcement](https://ir.mara.com/news-events/press-releases/detail/1375/mara-adds-372-megawatts-of-capacity-in-ohio-with-152-megawatts-operational-and-220-megawatts-in-development).
That ties the Ohio freshwater statement to the 30 MW mining operation.
The witness does not assign air or immersion to the individual locations.

[inference] If all 30 MW were drawn at the same assumed PUE range used below,
IT would account for 20–26.1 MW (central 22.6 MW). The remaining 7.4 MW at
the midpoint includes all non-IT loads. It cannot be assigned to cooling
alone. This is a sensitivity case within the lease, never additive to 150 MW.

[verified] MARA's [Q3 2026 Form 10-Q](https://ir.mara.com/sec-filings/all-sec-filings/content/0001507605-26-000028/mara-20260930.htm)
reports a move from 30 to 60 MW of operational capacity at its Central Ohio
site during the quarter. The [June chart, p. 7](https://ir.mara.com/_assets/_e0e76c9c626120b978def8cfcf59b716/marathondh/db/440/7581/earnings_presentation/Q2+2026+Earnings+Deck.pdf#page=7)
and [September chart, p. 13](https://d1io3yog0oux5.cloudfront.net/_4bbfbfa7ed8d42e3754dfc026a9ee26e/marathondh/db/440/7599/earnings_presentation/Q3_2026_Earnings_Deck.pdf#page=13)
pair those values with the same 150 MW total. East Ohio remains at 94 MW
operational out of 227 MW in both charts. The 2025 Form 10-K (pp. 12–13)
describes one Central Ohio facility and two East Ohio cities.

[inference] Only Findlay matches both the June operating figure and the
150 MW gross capacity among the three sites MARA named in November 2024.
The charts strongly corroborate the expansion by elimination. [open] The
quarterly figures carry no city name or cooling specification. At 60 MW
the same dry scenario would imply 40–52.2 MW IT (central 45.3 MW). The June
testimony predates this expansion and cannot establish its cooling design.
See the [phase comparison](../../research/findlay-cooling-2027-01-01/findings.md).

[inference] For the 150 MW full-build mining scenario, assume dry heat rejection
and zero operating cooling makeup. Both statements support the water assumption.
Immersion by itself would leave the external heat exchanger unspecified. Applying
the dry PUE range of 1.15–1.50 gives 100–130.4 MW IT, central 113.2 MW.
This supersedes the previous unknown-method screen. [open] The particular
circuit at Findlay, meter readings, domestic demand and any future AI build.

[verified] MARA's [2025 Form 10-K](https://www.sec.gov/Archives/edgar/data/1507605/000150760526000007/mara-20251231.htm)
pp. 12–13 reports 28 MW operational, 150 MW total and 1.3 EH/s energized
for Central Ohio at year end. [inference] The capacity matches Findlay, but
the row is regional. Do not treat 28 MW as a dated Findlay IT measurement.

## Checking the mining boundary, January 1, 2027

[verified] The [December 31 Ohio EPA construction list, p. 342](https://dam.assets.ohio.gov/image/upload/epa.ohio.gov/Public/DSW/Construction.pdf#page=342)
identifies 2GC07756*BG at 12385 Township Road 215 as One Energy Solutions’
North Findlay Wind Campus. This record cannot establish MARA’s cooling system.
[reference] [MARA’s 2024 recap](https://www.mara.com/posts/mara-insights-2024-series-recap)
names Findlay in its Ohio expansion. It reports a 25% immersion share across
operations without assigning equipment to Findlay. [inference] Retain the dry
mining scenario from the Ohio testimony above. Leave both the local technology
mix and the external heat rejection equipment open.

[verified] [One Power’s Net Zero construction plan, §2, p. 5](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=3673775#page=5)
describes four stone drives and two stone pads. Its statement about wastewater
concerns those construction sites. It cannot verify a dry cooling circuit for
the mining operation. The Hancock County eDocument results for MARA also
include unrelated Marathon Petroleum records. Keep those separate.

## January 1, 2027 · Mechanical and pressure piping permits

[verified] The [Wood County public portal](https://www.citizenserve.com/woodco)
opened through Reports → Issued Permits by Jurisdiction. This resolves the
earlier access gap for issued permit summaries. From November 1, 2024 through
December 31, 2026 the Allen Township and Findlay reports returned 1,044
distinct permits, including 153 mechanical and 77 pressure piping permits.
[open] None of the reviewed descriptions and addresses identifies the mine's
cooling equipment. The reports do not include complete mechanical plans.

[verified] At 12385 Township Road 215, EL23-000615 covers an electric semi
charger and power feed for One Energy Solutions. On County Road 99, the
cooling towers in A22-000185 share file 22-000256 with Ball Metal's can line
(B22-000068). EL26-000425 describes temporary electrical service across from
12715 Township Road 215. It names Online Partners and gives no cooling scope.

[inference] Keep the reference dry scenario for mining. A missing match cannot
exclude equipment installed inside containers, work described under another
address, or a wet heat rejection stage. See the [permit review](../../research/findlay-mechanical-2027-01-01/findings.md)
for report filters, pending applications and the township trade permit list.

[verified] [MARA's Ohio House HB 18 testimony, May 27, 2025, pp. 1–2](https://search-prod.lis.state.oh.us/api/v2/general_assembly_136/committees/cmte_h_tech_innovation_1/meetings/cmte_h_tech_innovation_1_2025-05-27-1000_496/testimony/9033/mara.oh.hb.18.testimony.pdf)
names Findlay, Hopedale and Hannibal, then describes its sites as requiring
no water. Page 1 reports a **$60 million commitment to Findlay**. That is a
capital commitment, separate from the later Central Ohio operating MW figure.
[verified] [One Power's Ohio Senate testimony, February 18, 2025, p. 1](https://search-prod.lis.state.oh.us/api/v2/general_assembly_136/committees/cmte_s_energy_1/meetings/cmte_s_energy_1_2025-02-18-1000_109/testimony/1199/onepowertestimony.pdf)
uses 12385 Township Road 215 on its letterhead. This corroborates the
company address without locating each mining container.

[inference] MARA's written statement supports the dry mining assumption
alongside the June 2026 testimony. It supplies neither a water measurement
nor a description of heat rejection for the original or expanded installation.

[verified] [Shane Hazel's written MARA testimony, pp. 1 and 3](https://search-prod.lis.state.oh.us/api/v2/general_assembly_136/committees/cmte_h_data_centers_1/meetings/cmte_h_data_centers_1_2026-06-04-1000_1392/testimony/18737/mara_testimony.pdf),
dated June 3 for the [June 4, 2026 hearing](https://www.ohiohouse.gov/committees/select-committee-on-data-centers/meetings/cmte_h_data_centers_1_2026-06-04-1000_1392),
explicitly places Findlay in Hancock County. Its water section qualifies
the technology claim to **most sites** and says the methods can reduce
or eliminate freshwater withdrawals. Page 3 invites visits to see cooling
systems at the three Ohio sites without assigning a method to any one.
Use this narrower wording when interpreting the oral transcript above.

## January 1, 2027 · Visible equipment and vendor records

[reference] The [MARA tour photograph shared by Jayson Browder](https://www.linkedin.com/posts/jaysonbrowder_bitcoin-activity-7359360626806116354-d-M6)
shows a long metal enclosure with repeated banks of horizontal louvers on
its side. Browder identifies Findlay in the surrounding post. MARA describes
an Ohio tour and mentions Findlay. [inference] The caption supports a Findlay
attribution, though the picture lacks a readable site or model plate.
[reference] [MARA's labeled Findlay aerial](https://www.mara.com/locations)
shows rows of outdoor containers. Neither view establishes which units were
operating when the Central Ohio capacity increased.

[inference] The louvers fit a ventilated enclosure. They cannot distinguish
air flowing through mining hardware from ventilation of a liquid-cooled
container. Compare [Giga Box Air](https://www.gigaenergy.com/giga-box-air) with the
[ANTSPACE HK3 water-cooled manual, §6.3, printed p. 20](https://miningstore.com/downloads/bitmain/antspace/bitmain-antspace-hk3-v6-plate-heat-exchanger-product-manual.pdf#page=27).
Both designs use louvers. Neither vendor is established as a Findlay supplier.
[open] The heat path from the miners to the outdoors, equipment make and
model, and any water used for heat rejection remain unresolved. Keep the dry
scenario at reference strength. See the [photo and supplier review](../../research/findlay-photo-review-2027-01-01/findings.md).

## January 1, 2027 · Video, operating jobs and equipment purchases

[reference] MARA's [November 11, 2024 Ohio announcement](https://www.youtube.com/watch?v=VM_q-X1p5jw&t=13s)
shows fan guards at 0:13 and container rows at [0:28](https://www.youtube.com/watch?v=VM_q-X1p5jw&t=28s).
The description covers three sites. Neither shot is labeled Findlay. The
[same-day release](https://ir.mara.com/news-events/press-releases/detail/1375/mara-adds-372-megawatts-of-capacity-in-ohio-with-152-megawatts-operational-and-220-megawatts-in-development)
distinguishes the two acquired sites from the Findlay development. [open]
The location of the equipment in those shots and the equipment added in 2026.

[reference] A [Findlay Miner Tech listing](https://www.career.com/job/mara/miner-tech/j202610281820310455336)
describes repairs, installation and monitoring. The duties overlap with
[MARA recruiting material for Spearman, Texas](https://builtin.com/job/site-operations-talent-community/7729248).
The Findlay listing specifies no cooling technology or equipment model.

[verified] MARA's [June](https://www.sec.gov/Archives/edgar/data/1507605/000150760526000022/mara-20260630.htm)
and [September](https://ir.mara.com/sec-filings/all-sec-filings/content/0001507605-26-000028/mara-20260930.htm)
2026 Forms 10-Q, Note 15 and the contractual obligations table, report
company-wide miner and mining equipment purchase commitments. [inference]
Their change during the Central Ohio expansion does not establish a delivery
to Findlay. Retain the dry mining scenario at reference strength. See the
[review and purchase figures](../../research/findlay-miner-records-2027-01-01/findings.md).

## January 1, 2027 · Aerial evidence and the separate OnSite proposal

[reference] Ohio’s [HAN_2025 aerial](https://maps.ohio.gov/image/rest/services/osip_most_current/ImageServer/exportImage?bbox=-83.6384%2C41.0897%2C-83.6359%2C41.0946&bboxSR=4326&imageSR=3857&size=560%2C1440&format=jpg&compressionQuality=98&mosaicRule=%7B%22mosaicMethod%22%3A%22esriMosaicLockRaster%22%2C%22lockRasterIds%22%3A%5B236990%5D%7D&f=image)
shows 22 long enclosures in two rows beside the elongated pond. The
[detail view](https://maps.ohio.gov/image/rest/services/osip_most_current/ImageServer/exportImage?bbox=-83.63776%2C41.091125%2C-83.63740%2C41.091295&bboxSR=4326&imageSR=3857&size=790%2C500&format=jpg&compressionQuality=98&mosaicRule=%7B%22mosaicMethod%22%3A%22esriMosaicLockRaster%22%2C%22lockRasterIds%22%3A%5B236990%5D%7D&f=image)
shows repeated side housings and roof runs. [inference] The layout fits the
[operator’s photo](https://www.mara.com/locations) and the earlier louver
observation. It does not resolve the internal heat path or a water connection.
The 2025 image predates the Q3 2026 expansion. See the
[imagery, plans and fire record review](../../research/findlay-aerial-2027-01-01/findings.md).

[verified] Allen Township trustees recorded OnSite Partners discussing a
potential fuel-cell and battery project with closed-loop cooling on
[July 28, 2026, p. 1](https://allentwphancockoh.gov/wp-content/uploads/2026/09/07-28-2026.pdf#page=1).
The [October 6 minutes, p. 1](https://allentwphancockoh.gov/wp-content/uploads/2026/11/10-06-2026.pdf#page=1)
describe maps with 250-foot setbacks and about 129 buildable acres. On
[November 3, p. 1](https://allentwphancockoh.gov/wp-content/uploads/2026/12/11-03-2026.pdf#page=1)
OnSite described closed-loop water cooling, a study of water supply options
and no identified build partner. [open] No approved mechanical design or
link to the operating mine’s equipment is established by these discussions.
Keep the proposal out of MARA’s capacity, cooling and footprint inputs.

## January 1, 2027 · Comparing container designs

[reference] In the [2025 pair view](https://maps.ohio.gov/image/rest/services/osip_most_current/ImageServer/exportImage?bbox=-83.63776%2C41.091125%2C-83.63740%2C41.091295&bboxSR=4326&imageSR=3857&size=790%2C500&format=jpg&compressionQuality=98&mosaicRule=%7B%22mosaicMethod%22%3A%22esriMosaicLockRaster%22%2C%22lockRasterIds%22%3A%5B236990%5D%7D&f=image),
both roofs measure roughly 40 feet long. Seven projections face outward
and six broad sections face the aisle on each unit. Two designs fit parts of this pattern.
[FTI’s Excellerate mining eHouse](https://www.faithtechinc.com/project/cryptocurrency-mining-e-house/) has an
[exhaust face](https://www.faithtechinc.com/wp-content/uploads/2024/08/Crypto-Outside-Fans.jpg)
with seven columns of two louvered fans. The [intake face](https://www.faithtechinc.com/wp-content/uploads/2024/08/Crypto-Outside-hoods.jpg)
has four tiers of hoods. FTI specifies 24 hoods and says the fans draw air
through the mining machines. [RK’s DISRUPTOR at 0:08](https://www.linkedin.com/posts/rk-mission-critical_the-disruptors-variable-speed-fans-stand-activity-7072226205717991424-o20I)
also shows seven columns of paired fans. Its wider gaps resemble Findlay’s.
[Rensa’s Texas case, p. 1](https://www.rensafiltration.com/company/resources/crypto-mining-case-study-cholla-energy)
documents an immersion installation with filtered air intakes for heat removal.

[inference] Paired exhaust fans and hooded intakes could explain both sides of the Findlay
enclosures and the louvers in the tour photo. [open] The aerial cannot
verify the vertical counts, fan diameter or internal circuit. No reviewed
record ties either supplier to Findlay. Keep the dry scenario at reference
strength and leave water assistance and expansion equipment open. See the
[measurements and competing designs](../../research/findlay-container-match-2027-01-01/findings.md).

## January 1, 2027 · Who supplied the containers?

[reference] The [satellite view](https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export?bbox=-83.6379%2C41.0904%2C-83.6372%2C41.0929&bboxSR=4326&imageSR=3857&size=262%2C1233&format=jpg&f=image)
shows two rows of eleven enclosures, including the staggered north pair.
[Esri’s imagery index](https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/9/query?f=json&where=1%3D1&geometry=-83.6379%2C41.0904%2C-83.6372%2C41.0929&geometryType=esriGeometryEnvelope&inSR=4326&outFields=%2A&returnGeometry=false&spatialRel=esriSpatialRelIntersects)
dates the source to October 18, 2024, two weeks before the
[new HUB01 lease](https://www.sec.gov/Archives/edgar/data/2039139/000162828025002278/onepowercompany-sx1a.htm)
began. The layout matches Ohio’s 2025 view. [open] Physical continuity
of the individual units and any change of ownership remain unverified.

[verified] [MARA’s 2024 subsidiary list](https://ir.mara.com/sec-filings/all-sec-filings/content/0001507605-25-000003/exhibit211q4_2024.htm)
includes Hancock Leasing Company LLC. [Hancock’s counsel](https://www.paulweiss.com/insights/client-news/hancock-leasing-company-wins-dismissal-of-counterclaim-in-breach-of-contract-dispute)
describes a Findlay dispute over Solvenz Server Farms IV’s responsibility
for fixed assets. The [federal docket](https://dockets.justia.com/docket/ohio/ohndce/3%3A2026cv00446/325151)
links both Solvenz and Hypertec Construction to ONE MWHUB 01 LLC
(entries 39 and 44). It lists invoice 300071 and purchase order 5045
as attachments to Hypertec’s filing. The turnkey agreement was filed
under seal (entries 56–57).

[verified] In the [Hancock County filing](https://courtsvc.co.hancock.oh.us/eservices/)
(2025 CV 00549, December 19, 2025 complaint, ¶¶15–19, 23–27, 31–32),
Hancock says it signed the lease on September 26, 2024. The October
image therefore falls between signing and commencement. Hancock describes
Hypertec’s invoice as covering one 120 MVA transformer, 71 step-down
transformers rated 3 MVA each, cables and substation infrastructure.
Delivery and title were disputed. These allegations establish neither
installed capacity nor a purchase of mining enclosures.

[open] No reviewed record identifies RK Mission Critical or FTI as
the container manufacturer. The docket titles do not identify the goods.
Keep the spacing comparison as a visual lead only. See the
[supplier review](../../research/findlay-container-supply-2027-01-01/findings.md).

## January 1, 2027 · Public federal exhibits and vendor disclosures

[verified] The federal [copy of Hancock’s complaint, pp. 7–8](https://archive.org/download/gov.uscourts.ohnd.325151/gov.uscourts.ohnd.325151.1.1.pdf#page=7)
reproduces its electrical equipment list. The contracts are omitted
(p. 4, footnote 1). [Solvenz’s motion, p. 3](https://archive.org/download/gov.uscourts.ohnd.325151/gov.uscourts.ohnd.325151.22.0.pdf#page=3)
places an Ohio site visit in August 2024, before the October agreement.
It cites a declaration for the visit and the complaint for the purchase
amounts. It supplies no independent inventory of mining units.

[reference] [Submer’s March 2024 announcement](https://submer.com/blog/press/solvenz-unveils-plans-for-cutting-edge-datacenters/)
describes Hypertec and Submer working with Solvenz on three planned
data centers totaling 465 MW of critical IT load. Site selection was
still underway. [open] No reviewed source connects those immersion
plans to the Findlay rows or identifies the mining container supplier.
Keep the cooling scenario unchanged. See the
[exhibit inventory and supplier checks](../../research/findlay-exhibits-2027-01-01/findings.md).

## January 1, 2027 · Purchase order 5045 and One Hydro

[verified] The [federal docket](https://dockets.justia.com/docket/ohio/ohndce/3%3A2026cv00446/325151)
describes exhibit 44-2 as “PO 5045 to One Hydro” and 44-1 as
“ARInvoice_300071”. Hypertec’s third-party complaint names ONE MWHUB
01 LLC as defendant. That company answered at entry 61. [One Power’s
registration statement](https://www.sec.gov/Archives/edgar/data/2039139/000162828025002278/onepowercompany-sx1a.htm)
identifies the hub company’s former name as OE Mining LLC.

[open] Only the attachment titles were available in the public indexes
reviewed. The purchase-order title names One Hydro as the apparent
recipient. It does not establish a legal identity, the goods ordered,
delivery or any connection to the cooling system. Keep One Hydro
separate from the hub company and leave supplier attribution open.
See the [docket and name checks](../../research/findlay-one-hydro-2027-01-01/findings.md).
