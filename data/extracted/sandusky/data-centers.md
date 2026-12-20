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

- **Water supply: Erie County** — "Water supply to this development is supplied by Erie County"
  `[verified]` as the township's written answer (trustees minutes, 2025-03-25). Volumes and the
  service agreement are `[open]`.
- **Zoning: I-2 Heavy Industrial** `[verified]` (same minutes). No rezoning was found.
- **Wastewater:** Ohio EPA reportedly dropped the statewide data-center general NPDES permit
  (OHD000001) on about 2026-07-21 and now reviews data-center discharges case by case
  `[reference]` (ABC6). Any NOI coverage under it is therefore moot. The "NEO01 SITE STORM SEWER"
  permit carried in #1283 is an Ohio EPA **isolated wetland permit**: Ohio EPA's public-notice
  index lists "Aligned Data Centers - NEO01 Site Storm Sewer" (application noticed 2026-03-05,
  final issuance 2026-05-21) and "Aligned Data Centers - NEO01 Phase 2" (2026-08-06, final
  2026-09-30), both Surface Water Programs, Erie County `[verified]` as index entries (searched
  2026-12-20). Neither permit has been read; that is #1384.
- **Brownfield (VAP):** a public-notice listing on Notice Registry
  (<https://www.noticeregistry.com/ohio/notice/public-hearing-sandusky-271684>) read, in search
  results, that Aligned Data Centers NEO PropCo LLC submitted a Proposed Interim Remedial Action
  Plan for the 129-acre site to Ohio EPA's Northwest District (DERR/VAP), with notice dates
  2026-03-28 and 2026-04-04 `[reference]`. The page now returns HTTP 410, no copy was kept, and the
  newspaper of record for the notice is unidentified, so **the submission and its date (2026-03-23,
  as the snippet gave it) are `[open]`** until the notice or the Ohio EPA file is read.

## Instruments to pull (priority order)

1. OPSB 26-0527-EL-BLN Staff Report (2026-07-17) and the Staff data-request responses — hand
   download from PUCO DIS (the LoN itself is read, from the applicant's site).
2. Ohio EPA VAP file for 2509 Hayes Ave (the reported interim RAP; submission date `[open]`).
3. Ohio EPA isolated wetland permits "NEO01 Site Storm Sewer" and "NEO01 Phase 2" (#1384), and
   any Title V application for facility 0322022037. The air PTI is read (#1377).
4. The executed Perkins Twp development agreement and TIF agreement (Res. 2023-184 / 2023-214).
5. Erie County Recorder deed for the KBI parcel(s); Erie County water service agreement.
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
