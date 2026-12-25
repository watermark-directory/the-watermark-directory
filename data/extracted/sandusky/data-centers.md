# Sandusky / Erie Co., OH — Data-Center Activity Register

Discover-and-pin register for the Sandusky watershed point (Sandusky Bay → Lake Erie). Status **as
of 2026-12-20** (#1283; first opened 2026-11-02). Tags are BOSC evidentiary discipline:
`[verified]` = cited primary/government source, `[reference]` = secondary source or a party's own
self-report (leads only, never a finding), `[inference]` = arithmetic or pattern from cited inputs,
`[open]` = not found in any public source yet. The Perkins Township minutes and the county's
2025-10-01 journal are **in the BOSC corpus** (#1382): filed under `data/documents/sandusky/`. Three
of the township's acts on the project (Res. 2023-184, 2023-214 and 2025-37) are extracted to
`data/extracted/sandusky/perkins-township/`; the 2026-05-26 minutes and the county journal record
statements, not acts, and are filed and cited but not extracted. Everything else here records the
public record and the primary instruments still to *pull*. Nothing here is fabricated; every figure
is cited or marked `[open]`.

**The finding has moved from press to local instruments.** On 2026-11-02 no primary instrument had
been read. As of 2026-12-17 the record holds:

- the Perkins Township trustees' development agreement (Res. 2023-184) and TIF (Res. 2023-214) with
  the developer, and the 2025 Tax Incentive Review Council continuation (Res. 2025-37);
- the Ohio Tax Credit Authority's 75%, 15-year Data Center Tax Exemption (2023-09-25);
- the township's own written answers that the site is zoned I-2 and is served water by Erie County;
- FirstEnergy's OPSB filing for a new 345/138 kV substation whose stated purpose is to serve the
  developer (26-0527-EL-BLN);
- Ohio EPA's final air permit-to-install P0137086 (2024-12-27) for **186 emergency diesel
  generators** at 2509 Hayes Ave (#1377).
- Ohio EPA's water instruments for the site (#1384): a sanitary-sewer PTI naming the City of
  Sandusky's plant as the receiving facility at 0.0079 MGD, stormwater-only NPDES coverages, and
  two isolated-wetland permits. **No process or cooling-water discharge authorization was found**
  in the 2026-12-20 portal search (§4).

**The ~282 MW on-site gas generation carried since #1283 is not attributed to this site by any
source found.** It is withdrawn to `[open]` (§3). The air instrument that does exist is for diesel
backup, not gas prime power.

## Disambiguation guardrail — run first, always

- **Erie County, Ohio (FIPS 39043)** is the scope. **Erie County, PA** and **Sandusky County, OH**
  (Fremont's) are excluded.
- **Do not attribute Veolia's 350 MW "undisclosed Ohio campus"** to this site; no source places it
  here.
- **Do not attribute the Wärtsilä 282 MW / fifteen-engine order** to this site; the order names no
  customer (§3).
- **Upper Sandusky** (Wyandot County) is a different place; its six-month pause is context only.

## 1 — Aligned Data Centers NEO-01, Perkins Township

### 1.1 — Parties and vehicles

- **Aligned Data Centers (NEO) Propco, LLC** is the party named in the township's development
  agreement, at **2509 Hayes Avenue** `[verified]` (Perkins Twp trustees, 2023-11-14, Res.
  2023-184). The minutes record that "the KBI property has transferred to a new owner." The
  FirstEnergy's OPSB Letter of Notification names the customer "Aligned Data Centers NEO PropCo
  LLC" and its parcel 32-01325.000 `[verified]`.
- **Owner of record:** ALIGNED DATA CENTERS NEO PROPCO LLC holds parcel 32-01325.000
  `[verified]` (Erie County auditor CAMA, tax year 2025; `bosc-site-footprint.yaml`, #1375). The
  conveyance from KBI is not on that layer, whose last-sale fields still read 2008, so the deed is
  `[open]`.
- **Ownership of Aligned:** AIP, MGX and BlackRock's GIP reportedly closed their ~$40B purchase of
  Aligned from Macquarie funds on about **2026-07-20/21** `[reference]` (company press release and
  DCD, seen in search results only). This changes the parent, not the Propco.

### 1.2 — What the press reported `[reference]`

- **129 acres**, the former KBI plant, bought for about **$52M**; groundbreaking **May 2024**; four
  buildings, the first about **96 MW / 200k sq ft** (DCD).
- First building to finish "this year" (News5 Cleveland, about March 2026); investment above
  $200M; about 18 jobs by February 2027; cooling described as air plus a closed-loop water-glycol
  system (company statement).
- An aggregator (Baxtel) says phase 1 went live in **January 2026**, citing the Sandusky Register,
  and puts building completion in H2 2027. This conflicts with News5. **Whether any capacity is
  energized is `[open]`.**
- **No tenant is named** in any source found `[open]`.

## 2 — Local and state incentives

- **Development agreement:** Res. 2023-184, adopted 2-0 on 2023-11-14 `[verified]`. The same
  night the trustees approved a $12,537 payment to the township's outside counsel, Ice Miller (Res.
  2023-188) `[verified]`; that it was disbursed is `[open]`. The administrator said Aligned "will
  be paying for these fees" under the agreement `[verified]` as his statement; whether it has paid
  is `[open]` (same minutes). The township's
  2025-03-25 summary says it also provides "annual payments to the Township, Perkins Schools and
  EHOVE" `[verified]` as the township's statement; amounts are `[open]`. The executed agreement is
  not in hand `[open]`.
- **TIF:** Res. 2023-214, "Approve a Tax Increment Finance Agreement with Aligned Data Centers",
  adopted 3-0 on 2023-12-19 `[verified]`. The administrator described it as a **70-30** agreement
  (the prior one was 80-20) with **no bonds** issued `[verified]`. Taxes on the new development are
  deferred; the existing taxes continue `[verified]`.
- **One-time payment: $475,000** — $300,000 to Perkins Local Schools, $150,000 to the township,
  $25,000 to EHOVE — "to offset the pilot payments which will not be received until 2025"
  `[verified]` (2023-12-19 minutes). This **supersedes the ~$325k** carried from press in #1283;
  the press figure may be the schools' share net of something unstated `[open]`.
- **TIRC continuation:** Res. 2025-37, adopted 3-0 on 2025-03-25, continues the TIF "per current
  agreement" `[verified]`.
- **State:** the Ohio Tax Credit Authority approved a **75%, 15-year Data Center Tax Exemption** for
  Aligned Data Centers (NEO) Propco, LLC, with 18 jobs and $1.6M new annual payroll `[verified]`
  (Governor's TCA release, 2023-09-25).
- **Erie County commissioners, 2025-10-01** (read in #1382): an information session on expanding
  the Homestead Exemption. The board took **no action** on the project. In discussion, Erie County
  Auditor Rick Jeffrey "clarified that Perkins Schools have not yet seen the financial impact of the
  Data Center, but it is anticipated in the future", and a Perkins school board member said he voted
  on "the TIF Data Center" `[verified]` as statements made at the meeting (journal, printed p3).
- The Erie County Auditor's county TIF listing (tax years 2023 and 2024) does not carry this project
  `[verified]` as an absence from that list; consistent with a township TIF, not a county one.

## 3 — Generation and transmission

### Gas generation — withdrawn to `[open]`

- #1283 carried **~282 MW of on-site gas engines (15 engines, late 2026/early 2027)** for this site.
  The figure matches Wärtsilä's 2025-07-15 order for fifteen 18V50SG engines, and the trade press
  says "The data center developer was not named" `[reference]` (Power Engineering). **No source
  ties that order to Aligned or to Perkins Township.** It is not this site's until an instrument
  says so.
- No OPSB generation case for Aligned has been found `[open]`.
- **Correction (2026-12-20):** this register said a draft PTI **P0134570** for 132 diesel
  generators "names no facility". It does: it is Montauk Innovations LLC, 1101 Beech Rd SW, New
  Albany (Licking County), Ohio EPA facility 0145000570. It is not this site's.

### Emergency generation — Ohio EPA PTI P0137086 `[verified]`

The site's air instrument is a **final permit-to-install, P0137086**, issued 2024-12-27 to
"Aligned NEO01 Sandusky", 2509 Hayes Ave (Ohio EPA facility 0322022037; application A0077067,
received 2024-10-09; draft noticed 2024-11-19). It is filed under `data/documents/oepa/sandusky/air/`
and read in `data/extracted/oepa/sandusky/P0137086.pti.yaml`. All of the following is `[verified]`
from the permit unless tagged:

- **186 emergency generators burning only ultra-low sulfur diesel**, in five groups: 14 Caterpillar
  C-175 with SCR and 28 Caterpillar 3516E without SCR (building NEO01); 63 without SCR and 77 with
  SCR (buildings NEO02–NEO04); and 4 house generators at 14.14 mmBtu/hr. Every hall unit (Groups
  1–4, 182 units) is rated **3000 ekW** in the issued permit. The building split comes from Ohio
  EPA's write-up in the draft.
- **Synthetic minor for NSR:** facility-wide caps of **NOx 215.0** and **CO 207.9 tons per rolling 12
  months**, enforced by a fuel-use formula. Ohio EPA's write-up in the draft puts unrestricted NOx
  PTE at 1,771 tpy (500 h per engine) and calls the facility a **Title V major source** and a true
  minor for HAPs.
- Maintenance and readiness testing is limited to 100 hours a year per engine; emergency
  operation is unlimited.
- **Arithmetic `[inference]`:** 182 × 3 MW = **546 MW** of permitted backup across four buildings,
  126 MW of it in NEO01. No source states a total. The PTI authorizes installation; it does not
  show how much is built.
- This answers the resident's 2026-05-26 statement to the trustees that generators visible on
  both sides of the building "consume a large amount of diesel fuel" (`[verified]` as a statement
  at the meeting): the permitted fleet is diesel.
- The permit neither confirms nor rules out a separate gas plant. Nothing in it is prime power.

### Transmission and utility

- **OPSB 26-0527-EL-BLN** — the Letter of Notification (filed 2026-04-27) is read. ATSI and **Ohio
  Edison** propose a new **345/138 kV Sandusky South Substation** (5.9 ac, on Aligned parcel
  32-01325.000, replacing New Departure Substation) "to provide two 138 kV retail delivery points
  for a new data center customer, Aligned Data Centers NEO PropCo LLC" `[verified]` as the
  applicants' statement in the filing (LoN pp. 1-2; applicant-hosted copy, `grid/sandusky/`).
  Ohio Edison will extend two 138 kV feeds to the **customer-owned Perkins Substation**.
- **Load: "approximately 155 MVA" for this phase** `[verified]` (LoN p. 3). It is **MVA, not MW**;
  no MW, power factor or IT-load figure is given. A PJM TEAC slide (2024-09-13, Exhibit 4) records a
  separate **540 MVA** request for the later 345 kV delivery point `[verified]` as that forecast.
  PJM found no planning-criteria violation from the load and assigned supplemental project s3660.2.
- **Schedule:** construction "as early as August 1, 2026, … completed by December 31, 2027" (LoN
  p. 5). The 2024 TEAC slides project Phase 2 in service **2028-05-25** and Phase 3 (345 kV, a
  future OPSB filing) **2029-11-28**. The two Phase 2 dates differ and no in-service date is stated
  in the LoN narrative, so the in-service date is `[open]`. Cost $30.1M (Class 4), allocated among
  ATSI, Ohio Edison and the customer.
- **On-site generation:** the LoN is silent on it (no generation, behind-the-meter or backup-set
  language) `[open]`. A transmission-connection filing has no reason to describe a customer's own
  plant, so the silence neither supports nor refutes self-generation; the ~282 MW gas-engine claim
  stays `[open]`.
- **Serving utility: Ohio Edison** (FirstEnergy, PJM ATSI) `[verified]` as the applicants' own
  filing (a co-applicant building the retail feeds), settling #1385 Ohio Edison vs Toledo Edison.
  It is not a service agreement or tariff. The township's 2025-03-25 answers also say Aligned
  "worked with Ohio Edison on supply updates" `[verified]` as the township's statement.
- **Tariff / reasonable arrangement:** none found. The LoN names none, and a web search
  (2026-12-18) found only AEP Ohio's data-center tariff (a different utility) `[open]`. DIS was not
  searched by company name, so this is an absence of results, not a proven negative.
- **Docket, not yet read:** DIS lists the OPSB Staff Report of Investigation (2026-07-17), Staff
  data-request responses (2026-06-22, 2026-07-06) and a Construction Start Notification
  (2026-08-03). DIS's document viewer is reCAPTCHA-gated, so these need a hand download. Structured
  read: `data/extracted/grid/sandusky/sandusky-south-substation-26-0527.project.yaml`.

## 4 — Water and land

Resolved as far as instruments allow on 2026-12-20 (#1384). Every Ohio EPA document below was read
from the eDocument portal (`h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=<n>`,
found by an Erie County entity search for `*ALIGNED*` and `2509 HAYES*`) and is pinned here by
sha256. **All nine are now held** (2026-12-25, #2370) under
`data/documents/oepa/sandusky/water/`, each file named `edoc-<docid>.pdf`. They were fetched again
from the portal and every one matched its 2026-12-20 pin, so the copies held are the ones read.

### The answer, in one paragraph

The campus is **served water by Erie County** (township's statement) and **sends its sanitary
sewage to the City of Sandusky's plant** (Aligned's own sewer-permit application). The first
building's sewer is designed for **0.0079 MGD** (about 7,900 gallons a day), which is sanitary
flow. **The 2026-12-20 portal search found no process or cooling-water discharge authorization
for this site**: no individual NPDES permit turned up, the statewide data-center general permit was
never finalized, and the site's NPDES coverages found are stormwater only. The search is a floor,
not an enumeration, so an individual permit stays an open question rather than a proven absence. **How much water the campus draws, and what it
uses it for, is `[open]`.** The company's "closed-loop" cooling statement stays a claim.

### Supply

- **Water supply: Erie County.** "Water supply to this development is supplied by Erie County"
  `[verified]` as the township's written answer (trustees minutes, 2025-03-25). The civil plans Ohio
  EPA stamped on 2025-07-21 agree: the cover sheet lists "Erie County Water Division" under "Water
  Service" `[verified]` (docid 4292822, PDF p. 8). No service agreement, tap permit or volume has been
  found `[open]`; the Erie County water department was not asked.
- **Two connections are drawn for the first building**, both to an existing 12-inch line: a 4-inch
  domestic service with its own meter pit, and a separate 10-inch fire line with a fire meter pit
  `[verified]` as drawn on the approved plans (docid 4292822, PDF p. 11). A pipe size is not a
  volume, and the plans state none. They also label no cooling or process water connection on that
  sheet, which is not evidence that none exists `[open]`.
- Both isolated-wetland permits (below) require the permittee to coordinate with Ohio EPA's
  Division of Drinking and Ground Water "in the event the facility proposes to purchase water, or
  plans to install wells or a surface water intake" `[verified]` (Part II.G of each: 252279W
  PDF p. 3, 262664W PDF p. 3). That is a
  **conditional**. It does not say any of those will happen, and it is not evidence of a well or an
  intake. No well log, intake permit or ODNR withdrawal registration has been looked for `[open]`.
- **Cooling:** "air plus a closed-loop water-glycol system" is the company's statement to the press
  `[reference]`. No instrument read here describes the cooling system. Do not read the small
  sanitary design flow as proof of a dry cooling design: it measures what goes down the sewer, not
  what is drawn or evaporated `[open]`.

### Wastewater — to the City of Sandusky WPC

- **Ohio EPA Surface Water PTI DSWPTI-251011** (DSW-5669, "Private Sanitary Main, 2509 Hayes Ave"),
  issued 2025-10-22 to Aligned Data Centers (NEO) PropCo, LLC `[verified]` (approval letter and
  permit, docid 3875578, PDF pp. 1-2). The application (docid 3875587, a scanned eBusiness form,
  read from the rendered pages; page numbers are the PDF's) states:
  - the project is "Aligned Data Center NEO01", a "+/-214,000 SF data center building", on
    +/-130.54 acres with about 45 acres disturbed (p. 9; the 214,000 SF figure also p. 3);
  - start-up and design flow **0.0079 MGD average daily, 0.027 MGD peak hourly**, non-residential;
    sewer hydraulic capacity 1.26 MGD (all p. 11);
  - receiving treatment facility **"Sandusky WWTP"**, and the system it connects to holds NPDES
    permit **"2PF00001\*QD"** (pp. 12 and 5), the prior revision of the City of Sandusky WPC permit in this corpus
    (`data/extracted/oepa/sandusky/2PF00001.npdes.yaml`, now `*SD`);
  - present plant flow "13" MGD and proposed "13.29" MGD (p. 12). Those two figures differ by 0.29 MGD,
    not by the 0.0079 MGD design flow; the form does not explain the gap `[open]`;
  - "Possibility for future buildings on same property to tie into this main" (p. 9), while the
    design flow covers this building only.
  All of the above is `[verified]` as the applicant's statements on the form, not as measured flow.
- **DSWPTI-250335**, an earlier private sanitary main for the same address, issued 2025-07-21 under
  the facility name "2509 HAYES LLC" `[verified]` (docid 4292822, an internal Ohio EPA forward of the
  issuance email with the stamped plan set). Its notice list includes Erie County and City of
  Sandusky addresses (PDF p. 1; permit issuance PDF p. 3). The plan sheets, read as images, give one
  flow: the on-site pump station's "design flow 705 GPM @ TDH = 18 FT" `[verified]` (PDF p. 15).
  That is what the pumps are sized to move while running, about 1.0 MGD if they never stopped
  `[inference]`, and not an expected daily flow. It is far above the 0.027 MGD peak hour in the
  DSWPTI-251011 application, and neither document explains the margin `[open]`. The average daily
  flow this permit was approved on is not in the copy held `[open]`; the application was not pulled.
- **The old plant's industrial NPDES permit is gone.** Ohio EPA terminated permit 2IC00011\*ND
  (OH0000264, Kyklos Bearing International) on 2025-10-27 because it had expired without a renewal
  application `[verified]` (docid 3881293, PDF p. 1).
- **No individual NPDES permit for the data center turned up** in the 2026-12-20 portal search
  (Erie County, entities `*ALIGNED*` and `2509 HAYES*`) `[verified]` as an absence from that
  search only. Whether one exists or has been applied for under another name is `[open]`.
- **OHD000001 (statewide data-center general permit):** Ohio EPA's notice index carries only the
  hearing notice (2025-10-09) and the draft (2025-10-30, "a first time issuance") `[verified]`
  (notices 215462 and 215991). No final-issuance notice was found. ABC6 reports that Ohio EPA
  "decided not to move forward with finalizing the general permit" (2026-07-21) `[reference]`.
  Ohio EPA's own permit page now returns 404, so the decision itself is `[reference]` only. **The
  standing watch on OHD000001 can stop; a discharge from this campus would need an individual
  permit, and none was found.** Watching for one is the watch to keep.
- `plant_receiving` in the site profile is populated from these two instruments. It is not 7Q10
  screened: Sandusky Bay is an embayment, not a river reach.

### Stormwater

- **Construction stormwater, 2GC07739\*AG** under the general permit OHC000006: NOI filed
  2024-05-07 by Aligned Data Centers Neo Propco, LLC for "Aligned Data Center", Hayes Avenue; **44.75
  acres** of disturbance; receiving stream "Lake Erie"; start 2024-05-01, estimated completion
  2026-01-31 `[verified]` (NOI, docid 2831261, PDF p. 1). The NOI answers "No" to PTI and isolated-wetland
  permits; both were later issued, for later phases. The portal holds 28 documents under this number
  through 2026-10-16; only the NOI is read.
- **Industrial stormwater, 2GR02489\*AG** under OHR000007, Sector AD: NOI filed 2026-03-11;
  approved 2026-03-23, effective 2026-04-01, expiring 2027-05-31 `[verified]` (NOI docid 4058132,
  PDF p. 1; approval docid 4060600, PDF p. 1, which carries the quotations below; limits table
  PDF p. 2). The approval reads: discharges "to Mills Creek, via Outfall 001 (existing
  onsite private 60" storm sewer)". It sets **weekly** monitoring for pH, TSS, COD, oil and grease,
  **PCBs**, arsenic, zinc, copper, molybdenum and nickel, and if PCBs are detected "you shall cease
  discharging until further notice." This is a stormwater permit, and the PCB condition belongs to
  the brownfield (the prior owner's coverage was 2GR02400\*BG), not to data-center operation.

### Isolated wetlands — the "NEO01 Site Storm Sewer" permit

- The "NEO01 SITE STORM SEWER" carried since #1283 is an **Ohio EPA Level Two Isolated Wetland
  Permit, ID 252279W** (portal DSW401252279W), issued 2026-05-21 to Aligned Data Centers, LLC
  `[verified]` (permit, docid 4124848, PDF p. 1; application noticed 2026-03-05, notice 219453;
  final notice 221729). It describes "a data center campus consisting of four data centers", in the **Mills Creek
  watershed**, and authorizes **0.004 ac permanent and 0.92 ac temporary** impact to Category 2
  Wetland 1/4 (Part I, PDF p. 2). Mitigation: 0.1 credits from Pearson Metropark (Part III, PDF
  p. 5). Part II.G: "The project area is located in an area of probable karst" (PDF p. 3). Valid 5
  years (Part II.A, PDF p. 2).
- **Phase 2, ID 262664W** (portal DSW401262664W), issued 2026-09-30 to Aligned Data Centers, LLC
  `[verified]` (permit, docid 4277524, PDF p. 1; notices 223485 and 224977): a 138 kV overhead
  transmission line and a permanent substation access road, **0.33 ac permanent and 1.27 ac
  temporary** impact to Wetland 1/4 (Part I, PDF p. 2). Mitigation: 1.0 credit from the Henry Creek
  Mitigation Bank (Part III, PDF p. 5). Same karst and water-purchase conditions (PDF p. 3).
- Correction: the 252279W issue date is **2026-05-21**. The 2025-09-11 date carried in #1283 is the
  date of the earliest portal document filed under that number (docid 3972543), not an approval.
- The two permits print the watershed differently: "HUC 04260000-02-00" in 252279W and "HUC
  04100011-1-03" in 262664W (Part I.A, PDF p. 2 of each). Both name Mills Creek and the Sandusky watershed (HUC 04100011). The
  first looks like a typo in the permit; it is recorded as printed.

### Land

- **Zoning: I-2 Heavy Industrial** `[verified]` (trustees minutes, 2025-03-25). No rezoning was
  found.
- **Brownfield (VAP):** the portal carries a Voluntary Action Program file for the site under
  322003519001 ("2509 HAYES LLC", 2021-2026) and 322003519002 ("ALIGNED DATA CENTER", 2026)
  `[verified]` as index entries; none is read. A public-notice listing on Notice Registry
  (<https://www.noticeregistry.com/ohio/notice/public-hearing-sandusky-271684>) read, in search
  results, that Aligned Data Centers NEO PropCo LLC submitted a Proposed Interim Remedial Action
  Plan for the 129-acre site to Ohio EPA's Northwest District (DERR/VAP), with notice dates
  2026-03-28 and 2026-04-04 `[reference]`. The page now returns HTTP 410 and no copy was kept, so
  **the submission and its date are `[open]`** until the VAP file is read.

## Instruments to pull (priority order)

1. OPSB 26-0527-EL-BLN Staff Report (2026-07-17) and the Staff data-request responses — hand
   download from PUCO DIS (the LoN itself is read, from the applicant's site).
2. Ohio EPA VAP file for 2509 Hayes Ave (the reported interim RAP; submission date `[open]`).
3. The application behind DSWPTI-250335 (its design flow), the rest of the 2GC07739 file, and any
   Title V application for facility 0322022037. The air PTI is read (#1377), and the nine water
   instruments in §4 are filed (#2370).
4. The executed Perkins Twp development agreement and TIF agreement (Res. 2023-184 / 2023-214).
5. Erie County Recorder deed for the KBI parcel(s); Erie County water service agreement or tap
   record (the supply volume is the open water question).
6. Ohio SOS filings for Aligned Data Centers (NEO) Propco, LLC — hand pull from
   businesssearch.ohiosos.gov, shelved under `sos/sandusky/` (#1953).

## Sources

- **In the corpus (#1382):** the four Perkins minutes below are filed under
  `data/documents/sandusky/perkins-township/` (sha256 matched the pins on 2026-12-18); Res.
  2023-184, 2023-214 and 2025-37 are extracted to `data/extracted/sandusky/perkins-township/`.
- Erie County commissioners, 2025-10-01 (Homestead Exemption session; no action on the project),
  filed as `data/documents/sandusky/commissioners/October 123_ADA.pdf`:
  <https://www.eriecounty.oh.gov/Downloads/October%20123_ADA.pdf> `[verified]` (sha256
  `6187d96ba03dc425657325febe0e2e59474ef427c5f23225176a2139e2804b28`, read 2026-12-18)
- Erie County Auditor, county TIF listing (2024 pay 2025):
  <https://auditor.eriecounty.oh.gov/media/Publications/Real%20Estate/Abatements%20and%20TIFs/2024Pay2025/Erie%20County%20Tax%20Incentive%20Financing.pdf>
  `[verified]` (read 2026-12-18; not filed)
- Perkins Twp trustees, 2023-11-14 (Res. 2023-184):
  <https://www.perkinstownship.com/wp-content/uploads/2023/12/11-14-23-Regular-Session-Meeting-1.pdf>
  `[verified]` (sha256 `c2f2704138d9b90541252d67d722032c108452e38ec992c342b54eb472bffbdb`, read 2026-12-17)
- Perkins Twp trustees, 2023-12-19 (Res. 2023-214):
  <https://www.perkinstownship.com/wp-content/uploads/2024/02/12-19-23-Regular-Session-Meeting.pdf>
  `[verified]` (sha256 `3cc7de17ed5c657142acba67b8eb333d999644d17bdc703a1d5c5798beb42dfa`, read 2026-12-17)
- Perkins Twp trustees, 2025-03-25 (Res. 2025-37; public-forum answers):
  <https://perkinstownship.com/wp-content/uploads/2025/10/March-25-2025-Regular-Session-Minutes.pdf>
  `[verified]` (sha256 `787b8008032ce28a27f8f44b0afd1c82c1e016d98c76685f750f72c38743a870`, read 2026-12-17)
- Perkins Twp trustees, 2026-05-26 (public forum):
  <https://perkinstownship.com/wp-content/uploads/2026/06/Trustees-Meeting-Minutes-May-26-2026.pdf>
  `[verified]` (sha256 `43fb94963c300898ff4844b72f38d4ac48547491355adef20896112952f50459`, read 2026-12-17)
- Ohio Governor, Tax Credit Authority release, 2023-09-25:
  <https://content.govdelivery.com/accounts/OHIOGOVERNOR/bulletins/371efc3> `[verified]`
- FirstEnergy, Sandusky South Substation (OPSB 26-0527-EL-BLN):
  <https://www.firstenergycorp.com/about/transmission_projects/ohio/sandusky-south-substations-and-138-kv-transmission-line-connections.html>
  `[reference]`
- ATSI/Ohio Edison, Letter of Notification, OPSB 26-0527-EL-BLN, 2026-04-27:
  <https://www.firstenergycorp.com/content/dam/corporate/transmission/Ohio/Sandusky-South-SS-and-138kV-Loops-LON-26-0527.pdf>
  `[verified]` (sha256 `9b4b4bb8015f5e1c12c305595ed88b862222d9a813010738c86509c2c33c9bf9`, read 2026-12-18)
- Ohio EPA, final air PTI P0137086 (Aligned NEO01 Sandusky, facility 0322022037), 2024-12-27,
  filed as `data/documents/oepa/sandusky/air/edoc-3351564.pdf`:
  <https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=3351564> `[verified]`
  (sha256 `2474a26544b8ad6d99fd6b70799307850037047f974d8bd88ad8de7dbdeecd02`, read 2026-12-20);
  the draft (docid 3298300) and the completeness letter (docid 3252475) are filed beside it
- Ohio EPA eDocument portal, Aligned water instruments (read 2026-12-20; filed 2026-12-25 as
  `data/documents/oepa/sandusky/water/edoc-<docid>.pdf`; URL form
  `https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=<n>`) `[verified]`:
  - docid 3875578, DSWPTI-251011 approval and permit, sha256
    `ca0a703ef55351d1a38b630681eed1e3aa33870e863b36e2f010fd76804f46b7`
  - docid 3875587, DSWPTI-251011 application (scanned), sha256
    `8ed8a1778257b355cc0df49eb337347b51c01e040f45d98c01f42bab1901afca`
  - docid 4292822, DSWPTI-250335 issuance forward and plan set, sha256
    `c3720be2b33cfc7dfcc9dbd32cba82c108c254c4d4f13ded006f52c57ee7d95f`
  - docid 3881293, termination of 2IC00011\*ND, sha256
    `2a336d8e9e7f2ee3e31cba4cbc46545909672e94e06ea4a08ff0ceafcba6762a`
  - docid 2831261, OHC000006 NOI for 2GC07739, sha256
    `1c035ab40246459798fd375c2661013e63b79e324f29b853ef111e5426e05c97`
  - docid 4058132, OHR000007 NOI for 2GR02489, sha256
    `d03200c096594cf1d38570ab53e92980942abb524bcd0ad0b36d6d35ec458fb0`
  - docid 4060600, OHR000007 approval for 2GR02489, sha256
    `1d134b873eeebe60da24c5aff9375546db3136b6628b9448e6e8295576bfa666`
  - docid 4124848, isolated wetland permit 252279W, sha256
    `541cd6e5a20d9371e1a727730e338dab0b2b74f5837139d36f0982d7c89c38a6`
  - docid 4277524, isolated wetland permit 262664W, sha256
    `9669975951387db47694fcb6dbec748fe67027ec6dc5f4d435c26953a0b5dcd7`
- Ohio EPA public notices, isolated wetland permits 252279W and 262664W:
  <https://notices.epa.ohio.gov/notices-view/219453>, <https://notices.epa.ohio.gov/notices-view/221729>,
  <https://notices.epa.ohio.gov/notices-view/223485>, <https://notices.epa.ohio.gov/notices-view/224977>
  `[verified]` (read 2026-12-20)
- Ohio EPA public notices, OHD000001 hearing and draft:
  <https://notices.epa.ohio.gov/notices-view/215462>, <https://notices.epa.ohio.gov/notices-view/215991>
  `[verified]` (read 2026-12-20; no final-issuance notice found)
- Ohio EPA public notices, P0137086 draft and final:
  <https://notices.epa.ohio.gov/notices-view/207900>, <https://notices.epa.ohio.gov/notices-view/208830>
  `[verified]` (read 2026-12-20)
- Notice Registry, VAP interim RAP notice (HTTP 410 since; search-result text only, no copy kept):
  <https://www.noticeregistry.com/ohio/notice/public-hearing-sandusky-271684> `[reference]`
- Power Engineering on the Wärtsilä order: <https://www.power-eng.com/?p=132064> `[reference]`
- ABC6 on OHD000001:
  <https://abc6onyourside.com/news/local/ohio-epa-drops-plan-statewide-data-center-wastewater-permit-shifts-national-pollutant-discharge-elimination-system-environmental-protection-agency-case-by-case>
  `[reference]`
- News5 Cleveland:
  <https://www.news5cleveland.com/news/local-news/one-northeast-ohio-community-is-welcoming-a-massive-data-center-others-are-pushing-back>
  `[reference]`
- Baxtel: <https://baxtel.com/data-center/aligned-cleveland-neo-01> `[reference]`
- DCD, Aligned acquisition closed:
  <https://www.datacenterdynamics.com/en/news/mgx-aip-and-blackrocks-gip-complete-40bn-acquisition-of-aligned-data-centers/>
  `[reference]` (search result only)
- DCD groundbreaking: <https://www.datacenterdynamics.com/en/news/aligned-breaks-ground-on-ohio-data-center-campus/> `[reference]`
- Perkins Local Schools: <https://www.perkinsschools.org/post-detail/~board/perkins-local-school-district/post/perkins-board-to-host-special-meeting> `[reference]`
