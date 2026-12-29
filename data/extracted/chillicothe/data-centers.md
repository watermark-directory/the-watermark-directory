# Chillicothe / Ross Co., OH — Data-Center Activity Register

Discover-and-pin register for the Chillicothe watershed point (**Paint Creek** at its mouth and
the Scioto River, Lower Scioto). Status **as of 2026-12-28** (#2557). Tags are BOSC evidentiary
discipline: `[verified]` = cited primary/government source, `[reference]` = secondary source (leads
only, never a finding), `[inference]` = arithmetic or pattern from cited inputs, `[open]` = not
found in any public source yet. The 21 Ohio EPA documents cited here by docid are held under
`data/documents/oepa/chillicothe/` and read in `data/extracted/oepa/chillicothe/` (shelved
2026-12-29). The council minutes and the press are not in the corpus and are cited by URL. Page
numbers here are the ones a document prints; the extractions count pages from 0. Every figure is
cited or marked `[open]`.

**The finding is a filed water figure, not an announced one.** In August 2026 the owner of the
former Chillicothe paper mill updated its discharge-permit renewal with Ohio EPA. Its water-flow
schematic shows a use it calls "Digital Infrastructure Manufacturing" going from **0 MGD** in June
2026 to **15.8 MGD** by the fourth quarter of 2026, and the mill's discharge to Paint Creek going
from **13.7 MGD** to **27.5 MGD** `[verified]`. No megawatt figure, no air permit for new
generation and no zoning application has been found on any public record `[open]`.

## Disambiguation guardrail — run first, always

- **Chillicothe, Ross County, Ohio** is the scope (Census place 3914184). Chillicothe, Missouri and
  Chillicothe, Illinois are different cities. The register's coordinate is the city centroid, not
  the mill.
- **The owner's name appears in two forms in its own filings** `[verified]`: "US Paper Mill LLC"
  (the NPDES permit) and "US Paper Mill Company, LLC" (the Title V air permit, the company's
  letterhead). Whether these are one registered entity is `[open]` until the Secretary of State
  record is pulled. This register writes "US Paper Mill" for both.
- **"Aligned" and "Alignment Engine" are the names in the press, not in any filing.** The July 2
  release says "Aligned"; later reporting and the council minutes say "Alignment Engine". No
  instrument read here names the data-hall company at all, so its legal identity is `[open]`. Do
  not equate it with any other company that uses the word "Aligned".
- **The mill is in a different HUC-8 from the city centroid** `[verified]`. The centroid is in
  05060002 Lower Scioto (HUC-12 050600020503, Ross Lake-Scioto River). The mill's outfall 001 is in
  05060003 Paint (HUC-12 050600031003, Outlet Paint Creek). Both are the Scioto basin.
- **The federal data center reported in Pike County belongs to the Piketon register**, not this
  one.
- **"Permitted" is not "applied for".** The city says a data center would likely be a permitted use
  at the mill. It also says it has received no application (section 4).

## 1 — The site and its owner

- **Transfer:** Ohio EPA approved the transfer of NPDES permit **0IA00002\*LD** from P.H. Glatfelter
  Company to US Paper Mill LLC, effective **2025-10-07** `[verified]` (approval letter of
  2025-10-08, docid 3859188; transfer application, docid 3858854). The facility address is 232 E.
  Eighth Street. The new permittee's mailing address is in Harvard, Illinois, and its contact
  email is at a medical-glove company's domain.
- **What the transfer application said about change** `[verified]`: asked to describe any change
  that may alter the discharge, the applicant wrote "change of ownership, no change to facility"
  (docid 3858854, p. 1).
- **Air:** Ohio EPA issued Title V permit **P0138974** to US Paper Mill Company, LLC on 2026-04-09
  as an **administrative permit modification**, facility ID 0671010028, expiring 2029-07-11
  `[verified]` (docid 4077196, cover letter and title page). The permit describes itself as an
  update of "the ownership from Pixelle Specialty Solutions LLC to US Paper Mill Company, LLC" with
  "No changes to the permit terms and conditions" (p. 6).
- **Pulping is idle** `[verified]`. The company told Ohio EPA on 2026-03-13 that it "took ownership
  of the Pixelle Chillicothe facility in October 2025" and that pulping operations "are currently
  idled". It reported an average load to the treatment plant of about 3,100 lb COD/day since
  January 2026, against action levels of 214,000 and 230,000 lb/day set for the working pulp mill.
  Ohio EPA accepted an end to daily COD testing on 2026-03-16 (docid 4045385).
- **Acreage is stated two ways in the press** `[reference]`: 462 acres (Scioto Post, 2026-08-09)
  and 490 acres (WSYX, 2026-09-08, quoting the data-hall company). The deed and the auditor's
  parcel record settle it `[open]`.
- **Purchase price, seller of record and deed:** `[open]`. The Ohio EPA file names P.H. Glatfelter
  Company as the former permit holder. The press names Pixelle Specialty Solutions as the seller.

## 2 — What the owner filed with Ohio EPA

All `[verified]` as statements in a filed application, read from the portal PDFs on 2026-12-28.
The application is APP285476632, on the portal under 2026-08-21, for renewal of NPDES permit
0IA00002 (US EPA ID OH0004481).

### Three submissions

| Date (2026) | Cover letter says |
|---|---|
| 02-28 | The company "is currently evaluating the facility's future operations and strategic direction. A revised application may need to be submitted once operational plans are finalized." (docid 4238877) |
| 06-18 | It is updating the application "to reflect current operations, which includes glove manufacturing". (docid 4238875) |
| 08-20 | It filed on March 2 and updated on June 22, and is updating again "to reflect current operations". (docid 4238881) |

Each letter is signed by the company's chief revenue officer. Each of the last two says the company
"continues to evaluate the facility's future operations and strategic direction for the remainder
of the property".

### How the application describes the business

- **Industry codes** (Form 1, p. 2, docid 4238874): first, SIC 3842 surgical appliances and
  supplies. Second, **SIC 7374 "Data Processing And Preparation"** and **NAICS 518210 "Computing
  Infrastructure Providers, Data Processing, Web Hosting, and Related Services"**. Third, SIC 3499
  fabricated metal products.
- **Nature of business** (Form 1, p. 3): glove manufacturing, power boilers, the wastewater plant,
  metal fabrication, "possible digital infrastructure manufacturing, and possible recycle paper
  operations".

### The water-flow schematic

Two sheets of Form 2C item II.A (docid 4238876), one labeled "June 2026 (Current)" and one labeled
"Q4 2026 (Anticipated)". Figures are read from the page images.

| Line on the schematic | June 2026 (current) | Q4 2026 (anticipated) |
|---|---|---|
| Well water in | 10–12 MGD | 19.6 MGD |
| Surface water in | 0 MGD (as needed) | 10.3 MGD (as needed) |
| Digital Infrastructure Manufacturing | 0 MGD | 15.8 MGD |
| Utilities (power, steam, water, compressed air) | 10 MGD | 6.3 MGD |
| US Paper Mill (glove, metal fabrication, paper) | 2 MGD | 3.6 MGD |
| Process waste water to treatment | 12 MGD | 25.7 MGD |
| Misc. cooling water to treatment | 2 MGD | 2 MGD |
| Outfall 001 | 13.7 MGD | 27.5 MGD |

- Both sheets carry the notes "approximately 1 MGD loss to evaporation" and "approximately 1 MGD
  recycle".
- `[inference]` The three users on the anticipated sheet sum to the process waste water line:
  15.8 + 6.3 + 3.6 = 25.7 MGD. The anticipated intake is 19.6 + 10.3 = 29.9 MGD.
- `[inference]` The anticipated outfall flow is 27.5 − 13.7 = 13.8 MGD above the current sheet,
  about double. At 1.547 cfs per MGD, 27.5 MGD is about 42.5 cfs and 13.7 MGD is about 21.2 cfs.
- **The same figure is in the form, not only the drawing** `[verified]`. Form 2C item II.B lists
  "Digital Infrastructure Manufacturing" at 15.8 mgd among the operations contributing flow to
  outfall 001, beside utilities at 6.3 mgd, the glove-and-fabrication operation at 3.6 mgd, cooling
  water at 2 mgd, storm water runoff at 1 mgd and landfill leachate at 0.07 mgd (docid 4238874,
  Form 2C pp. 1–3).
- **The surface-water source is not named on the schematic** `[open]`.
- **What "Digital Infrastructure Manufacturing" is, is not defined in the application** `[open]`.
  The application does not use the words "data center", "data hall" or "server", and gives no
  megawatt figure.

### Two entries in the same application that differ

- Form 1 item IX asks "Does your facility use cooling water?" The **No** box is marked (docid
  4238874, p. 2).
- The schematic carries a "Misc cooling water 2 MGD" line on both sheets, and the additives list
  filed with it names four cooling-tower water additives (docid 4238883).

This register records the difference and draws no conclusion from it. The schematic's 15.8 MGD is
routed with process waste water, not with the cooling-water line.

### What the application says about load and about past flow

- The antidegradation addendum marks the application as a "Renewal NPDES application or PTI
  application with no requested increase in loading of currently permitted pollutants"
  `[verified]` (docid 4238874, addendum p. 1, read from the page image). The boxes for an
  expansion and for an increase in any pollutant are not marked.
- The effluent table filed with it gives flow at outfall 001 for 2025-01-01 to 2026-08-01: 32.1
  mgd maximum daily, 28.2 mgd maximum 30-day and **27.7 mgd long-term average**, from 365 analyses
  `[verified]` (Form 2C Part V, docid 4238880, the second sheet, read from the page image). That period
  covers the months Pixelle ran the mill and the months after it stopped. The table does not
  separate them.
- `[inference]` The anticipated 27.5 MGD is 0.2 MGD below that long-term average. The "current"
  13.7 MGD is about half of it.

This register sets these entries beside the schematic and draws no conclusion from them. Whether
a flow that returns to about its earlier volume from a different source is an increase in loading
is for Ohio EPA's review, and no review document is on the portal `[open]`.

### Ohio EPA's response so far

- **Notice of violation, 2026-09-10** (docid 4260036): on reviewing the renewal, Ohio EPA found that
  eight of the nine listed treatment additives need approval before use under OAC 3745-33-03(G),
  and asked for an additive request within 30 days. Whether the company answered is `[open]`. The
  letter places the company at "401 South Paint Street"; its own address block and every other
  document in the file give 232 East 8th Street.
- **Noncompliance report** (docid 4304747): nine daily-maximum pH readings above the 9.0 limit in
  October 2025, which the company attributes to a probe fault. Grab samples those days read 8.1 to
  8.3. The form is dated 2025-11-24 and is on the portal under 2026-10-30.
- **A draft renewed permit, a fact sheet or an antidegradation review:** none is on the portal
  `[open]`. A discharge that grows is the kind of change those documents would have to address.

## 3 — What the companies have said in public

All `[reference]`: press reports of company statements. None is in a filing.

| Statement | Figure | Source |
|---|---|---|
| Investment | "an anticipated $1.5 billion investment" | July 2 release, as quoted by WOSU, 2026-07-06 |
| Data-hall footprint | 6.5 acres, 1.3% of 490 | Alignment Engine's CTO, WSYX, 2026-09-08 |
| Power | "85 megawatts at capacity", self-generated | same |
| Water | "28 million gallons of water a day", from wells on the property | same |
| Jobs | "73 positions representing 240 jobs" | same |
| Incentives | "We have not asked for any abatement" | same |
| Hardware | AMD systems, a "high-performance computing campus" | release, via WOSU |

- **The public water figure and the filed ones are close** `[inference]`. The company's 28 MGD
  sits beside 27.5 MGD at the outfall and 29.9 MGD of intake on the anticipated sheet. The
  schematic assigns 15.8 MGD to digital infrastructure. Which of these the 28 MGD refers to is not
  stated `[open]`.
- **The company said it would use no more power or water than the paper mill did** `[reference]`
  (WCHO, 2026-09-16). The mill's reported withdrawals and discharge monitoring would test that
  `[open]`.
- **Other tenants named in the release** `[reference]`: U.S. Medical Glove Company, Amphibian
  Aerospace Industries, U.S. Box Company, and the fabrication of "modular artificial intelligence
  pods". Paper making was reported set to restart on one machine by December 2026 (Spectrum News,
  2026-09-24); whether it did is `[open]`.
- **Location within the mill** `[reference]`: the "Chilpaco" part, east of South Bridge Street
  (Scioto Post, 2026-08-09 and 08-13). A parcel split was described to council as not yet filed.

## 4 — What the City has done

| Date (2026) | What happened |
|---|---|
| 02-12, 02-20 | The mill's owner asks for a zoning verification letter. The City answers that the site is zoned General Industrial and a data center "would likely be treated as permitted use" `[reference]` (the mayor, as reported by WSRW, 09-16). The letters themselves are `[open]` |
| 07-02 | The redevelopment is announced by news release `[reference]` |
| 08-24 | Council waives the three-reading rule and adopts **Ord. 44-26**, a moratorium "on the acceptance and issuance of zoning permits and approvals for new data center uses", as an emergency. All eight members present vote yes; one is excused `[verified]` (minutes, 08-24, pp. 1 and 3) |
| 09-08 | Council holds a review session at the high school, with a company presentation `[reference]` |
| 09-14 | A motion "to reconsider the moratorium passed on August 24th" passes 6–1 with 2 abstaining. The ordinance is then "placed before council for a vote": 1 yes, 8 no. The president declares "that the Ordinance failed" `[verified]` (minutes, 09-14, p. 2) |
| 11-10 | The City announces an open house on land-use standards for data centers, battery storage and cryptocurrency mining `[verified]` (city release) |
| 11-16 | The date the release sets for the open house, at the Armory `[verified]`. What was presented is `[open]` |

- **Length of the moratorium:** 60 days, to October 23 `[reference]` (WBEX, 08-27; The Post,
  08-31). The ordinance text was not found `[open]`.
- **The press reported one 8–1 vote on September 14** `[reference]`. The minutes show two votes:
  6–1–2 to reconsider, then 1–8 on the ordinance `[verified]`.
- **Whether a vote taken three weeks after adoption undoes an emergency ordinance already in
  effect** is a legal question this register does not decide `[open]`. By its reported terms the
  ordinance would have lapsed on October 23 in any case.
- **Why council reversed** `[reference]`: members said they had not seen the February letter until
  that day's committee meeting (WCHO, 09-16).
- **A narrower replacement was sent toward the Law Director** `[reference]`: a committee voted 2–1
  on 09-14 for a version that would exclude the mill site and limit any other data center to 100
  megawatts, with its own power, water and wastewater treatment (WSRW, 09-16). No adoption was
  found `[open]`.
- **The code today** `[verified]` (city release, 11-10): "Under the current UDC, which City Council
  adopted in October 2025, data centers are not specifically defined." The process the City
  describes is public input, draft language, Planning Commission review, then Council.
- **Draft standards, and any Planning Commission or Council action on them:** not found `[open]`.
  The City's posted minutes ended at 09-28 and its agendas at 11-23 when this was written. The
  mayor was reported on 11-16 as hoping for a draft by December `[reference]`.
- **The new standards would not reach the mill project** `[reference]` (WSYX, 11-16). No city
  document read here says so `[open]`.

## 5 — County and state

- **County commissioners** said the site is inside the city and under city code, and that they are
  not part of the process unless public incentives are involved `[reference]` (Scioto Post,
  2026-08-10).
- **Incentives:** no abatement, enterprise-zone agreement, TIF or state grant tied to the mill was
  found `[open]`. The data-hall company says it asked for none `[reference]`.
- **Electric territory:** the city centroid falls in Ohio Power Company's (AEP Ohio's) certified
  territory `[reference]` (PUCO certified-territory layer, company id 23, queried 2026-12-28). This
  is the territory at the watershed point. It is not a service arrangement, and the company says
  it will generate its own power.

## 6 — Air and power record

- **No air permit for new generation was found** `[verified]` as a search result. A sweep of every
  Ross County document in the portal's air-permit program on 2026-12-28 returned 387 documents and
  was complete. For this facility the newest is the April 2026 Title V modification. No document
  was found under the names Aligned, Alignment or Chilpaco. Ohio EPA publishes with a lag of up to
  about a month, so this is a negative as of the search date.
- **What the Title V permit already covers** `[verified]` (docid 4077196, pp. 23–24, 29 and 37):
  No. 7 Boiler, 422 MMBtu/hr, natural gas with fuel-oil backup; No. 8 Boiler, 555 MMBtu/hr, natural
  gas with fuel-oil backup. It classes both as "non-electric generating unit" NOx budget units
  (p. 23). The permit also lists a wood-residue boiler (B013, 539 MMBtu/hr "derated to 400
  MMBtu/hr"), two 189.5 MMBtu/hr gas package boilers, the recovery furnace, the lime kiln, the
  bleach plant and the paper machines, each with full operating terms. It does not say which are
  running.
- **What the Title V permit does not hold** `[verified]` as a read of all 197 pages. It lists no
  new generator, turbine or engine. Its only generator is a turbine-room standby unit, listed as
  insignificant with no size (pp. 25 and 27). It does not contain the words data center, digital,
  tenant or lease. Its two cooling towers are existing mill units of 1,641 and 6,100 gallons per
  minute (pp. 170 and 172).
- **Whether "self-generated" power means the mill's existing boilers and turbines, or new units,**
  is not stated anywhere `[open]`. New combustion units would need a permit-to-install.
- **Megawatts:** 85 MW "at capacity" is a spoken figure `[reference]`. No filing states a load
  `[open]`.

## 7 — Water / hydrology hook

- **Discharge point:** outfall 001 to **Paint Creek** at 39.3125, −82.966944 `[verified]` (Form 2C
  item I, docid 4238874). Storm water outfalls 003, 005, 007 and 009 go to Honey Creek
  `[verified]` (Form 2F item I, docid 4238874; EPA ECHO, permit OH0004481, as committed in
  `data/reference/echo/scioto-wwtp.all-npdes.yaml`).
- **Source:** wells, with surface water "as needed" `[verified]` (schematic). The well field, its
  capacity and its registration with ODNR are `[open]`. The mill's 2020 storm water plan says it
  drew "raw feed water from the groundwater extraction wells" and gives no count or rate
  `[verified]` (docid 3823012, the eighth page of the file; the plan prints no page numbers).
- **Treatment:** the mill's own plant, including activated sludge and aerated lagoons `[verified]`
  (Form 2C item II.B). The application lists an average flow of 3.6 MGD for the
  glove-and-fabrication operation.
- **Consumptive use:** the schematic states about 1 MGD lost to evaporation on both sheets
  `[verified]`.
- **Groundwater plume:** a council member said the owner spends $3 to $4 million a year pumping
  groundwater for a contamination plume at the site `[reference]` (WSRW, 09-16). The order or
  agreement that requires it is `[open]`.

### Hydrology screen

- **Receiving water:** Paint Creek near its mouth, then the Scioto River. A low-flow statistic for
  the reach is `[open]`; none is in the repo for Paint Creek.
- **Discharge against low flow:** `[open]` until a cited 7Q10 is held. The anticipated 27.5 MGD is
  about 42.5 cfs `[inference]`.
- **Effluent path:** all process water returns through outfall 001 under 0IA00002 `[verified]`.

## 8 — Not found

- A zoning application, site plan or building permit for a data hall. The mayor was reported as
  saying none had been received as of September `[reference]`.
- The legal entity behind "Aligned" / "Alignment Engine", and any lease, option or sale between it
  and US Paper Mill.
- Any megawatt figure, interconnection request or fuel-supply agreement in a filing.
- The text of Ord. 44-26.
- The July 2 news release itself. The wire copy refused an automated request; it is quoted here
  only as other outlets quoted it.

## Instruments to pull (priority order)

1. **What Ohio EPA does with the renewal** of permit 0IA00002: any draft permit, fact sheet or
   antidegradation review as they post, and the company's answer to the September notice of
   violation. The 21 post-transfer documents are held. The 106 other rows the portal lists under
   Pixelle for Ross County (71 NPDES, 35 air) are not.
2. **The current NPDES permit and its fact sheet**, for the permitted flow and limits the 27.5 MGD
   would be measured against.
3. **The February 2026 zoning verification request and the City's answer.** The mayor called them
   public records. A request to the City's chief building official.
4. **Ord. 44-26 and the Council record for 09-28 onward**, plus the Planning Commission's record on
   the draft standards.
5. **Ross County Auditor and Recorder:** the deed into US Paper Mill, the parcels, and any split of
   the Chilpaco tract.
6. **Ohio Secretary of State:** US Paper Mill LLC, US Paper Mill Company, LLC, and the data-hall
   company under each of its two names.
7. **ODNR water withdrawal registration** for the mill's wells and any surface intake, with the
   annual reported withdrawals.
8. **Ohio EPA air:** any permit-to-install application at facility 0671010028 or under a new
   facility ID. Re-run the Ross County sweep.
9. **Discharge monitoring reports** for OH0004481 from October 2025 on, to read the actual outfall
   flow against the schematic.

## Sources

Ohio EPA eDocument portal, `https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=<n>`,
fetched 2026-12-29. Each is held as `data/documents/oepa/chillicothe/edoc-<docid>.pdf`, with its
full sha256 in that folder's `filename-map.yaml`, and read in
`data/extracted/oepa/chillicothe/edoc-<docid>.epa.yaml`. The sha256 is given here as its first 8
and last 7 characters.

| docid | On the portal | What it is | sha256 |
|---|---|---|---|
| 3823012 | 2025-09-11 | Storm water pollution prevention plan, Pixelle, Revision 9 (105 pp.) | `ee8553da…1fb917e` |
| 3858854 | 2025-10-08 | Application to transfer NPDES permit 0IA00002\*LD | `01c678d8…bb8842c` |
| 3858855 | 2025-10-08 | The same application, scanned with the transferor's signature | `ffa79dc2…7c7173d` |
| 3859188 | 2025-10-08 | Ohio EPA approval of the transfer | `88ac055f…732155a` |
| 3978936 | 2026-01-21 | Pixelle's revised sludge reports for 2023 and 2024 | `45b64a10…61e8e05` |
| 4045385 | 2026-03-16 | Email thread: pulping idle, COD testing ended | `2665f5ee…a82e422` |
| 4077196 | 2026-04-09 | Final Title V permit P0138974 (197 pp.) | `38d7f44d…7899654` |
| 4092638 | 2026-01-29 | Sludge report for 2025 | `910cf174…c38ef35` |
| 4238874 | 2026-08-21 | Renewal application: Form 1, antidegradation addendum, Forms 2C and 2F (14 pp.) | `4c34627e…97e4413` |
| 4238875 | 2026-08-21 | Cover letter dated 2026-06-18 | `21754a17…67404b7` |
| 4238876 | 2026-08-21 | Schematic of water flow, two sheets | `08ac01c6…23b8ff5` |
| 4238877 | 2026-08-21 | Cover letter dated 2026-02-28 | `193fb7a6…e267b0f` |
| 4238878 | 2026-08-21 | Topographic and outfall maps, two sheets | `58748ef6…2505d08` |
| 4238879 | 2026-08-21 | Site drainage map, drawing 6P-2007-P-M | `1db6e6d0…a5621a6` |
| 4238880 | 2026-08-21 | Form 2C Part V, effluent data for outfall 001 (5 pp.) | `629d80e8…89f344a` |
| 4238881 | 2026-08-21 | Cover letter dated 2026-08-20 | `813e3ed8…39176fb` |
| 4238883 | 2026-08-21 | List of treatment additives | `2462da33…041081c` |
| 4238884 | 2026-08-21 | Form 2F Part VII, storm water data for four outfalls (205 pp.) | `78b5ae8f…97c9d2e` |
| 4246443 | 2026-08-27 | Glove line process flow diagram | `fe043da2…be22c2e` |
| 4260036 | 2026-09-10 | Notice of violation, treatment additives | `d98d599f…26f8aa1` |
| 4304747 | 2026-10-30 | Noncompliance notification, pH (form dated 2025-11-24) | `435d698c…e947de0` |

Portal sweeps, 2026-12-28: Ross County × NPDES for `*PIXELLE*` (74 documents) and `*PAPER MILL*`
(17); Ross County × air permit, all entities (387, complete).

City of Chillicothe:

- Council minutes, 2026-08-24:
  <https://www.chillicotheoh.gov/City%20Council/Minutes/2026/08-24-2026%20-%20Minutes.pdf>
  (sha256 `314168d3…5032a77`)
- Council minutes, 2026-09-14:
  <https://www.chillicotheoh.gov/City%20Council/Minutes/2026/09-14-2026%20-%20Minutes.pdf>
  (sha256 `4e276d99…93bf323`)
- "Data Center Standards Open House", posted 2026-11-10:
  <https://www.chillicotheoh.gov/news_detail_T6_R287.php>

Other government sources:

- US Census Bureau, 2024 Gazetteer, Ohio places (Chillicothe city, GEOID 3914184).
- USGS Watershed Boundary Dataset, point queries at the centroid and at outfall 001, 2026-12-28.
- PUCO certified electric territory:
  <https://maps.puco.ohio.gov/arcgis/rest/services/electric/Electric_Certified_Territory/MapServer>

Press (`[reference]` only):

- WOSU via WYSU, 2026-07-06:
  <https://wysu.org/ohio-news/2026-07-06/data-center-and-more-new-tenants-expected-for-shuttered-chillicothe-paper-mill-site>
- Scioto Post via iHeart stations, 2026-08-09, 08-10 and 08-13:
  <https://wchoam.iheart.com/content/2026-08-09-city-of-chillicothe-taking-action-on-data-center-concerns/>,
  <https://easy1350.iheart.com/content/2026-08-10-the-ross-county-commissioners-perspective-on-announced-data-center/>,
  <https://wsrw.iheart.com/content/2026-08-13-concerns-and-info-gathering-continue-on-announced-chillicothe-data-center/>
- WBEX, 2026-08-27:
  <https://wbex.iheart.com/content/2026-08-27-data-center-moratorium-passed-by-chillicothe-council/>
- The Post (Athens), 2026-08-31:
  <https://www.thepostathens.com/article/2026/08/data-center-chillicothe-moratorium-southeast-ohio>
- WSYX, 2026-09-08 and 2026-11-16:
  <https://abc6onyourside.com/news/local/chillicothe-demands-transparency-as-data-center-details-emerge-amid-nda-scandal-gunner-barnes-high-school-us-paper-mill-llc-alignment-engine>,
  <https://abc6onyourside.com/news/local/data-center-dispute-drives-debate-over-chillicothes-development-future-pixelle-paper-mill-alignment-engine>
- WCHO and WSRW, 2026-09-16:
  <https://wchoam.iheart.com/content/2026-09-16-chillicothe-city-council-reverses-course-lifts-moratorium-on-data-centers/>,
  <https://wsrw.iheart.com/content/2026-09-16-why-did-chillicothe-council-reverse-the-data-center-moratorium/>
- Spectrum News 1, 2026-09-24:
  <https://spectrumnews1.com/oh/cincinnati/news/2026/09/24/paper-production-comeback-chillicothe-mill>
