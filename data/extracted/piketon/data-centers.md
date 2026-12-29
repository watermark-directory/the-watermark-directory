# Piketon / Pike Co., OH — Data-Center Activity Register

Discover-and-pin register for the Piketon watershed point (Scioto River at the DOE Portsmouth
site, "PORTS"). Status **as of 2026-12-29** (#1282; first opened 2026-11-02). Tags are BOSC
evidentiary discipline: `[verified]` = cited primary/government source, `[reference]` = secondary
source or a party's own self-report (leads only, never a finding), `[inference]` = arithmetic or
pattern from cited inputs, `[open]` = not found in any public source yet. Nothing here is fabricated;
every figure is cited or marked `[open]`.

**Most of this record is now in the BOSC corpus.** The [Piketon vault manifest](../../documents/piketon/vault.yaml)
records 33 files:

- six OPSB filings: the Energy Center I public narrative, Exhibits I and K, the fourth data
  response and the Staff Report, plus the Energy Center II letter;
- DOE's 2025 environmental report, sixteen annual groundwater reports (2010–2025) and three well logs;
- added 2026-12-29: DOE's two categorical exclusions for the Batch 1 lease and its March fact
  sheet, the two FAST-41 documents, and the County's fact sheet and map.

Ohio EPA's file is held separately under `documents/oepa/piketon/`: the Village of Piketon permit
(0PB00031) and 43 documents from the agency's 401 file for the campus, fetched 2026-12-29. Each
shelf has a custody map ([agency file](../../documents/oepa/piketon/filename-map.yaml),
[Piketon shelf](../../documents/piketon/filename-map.yaml)). What could not be obtained, and why,
is in the [pull log](../../research/piketon-instruments-2026-12-29/manifest.yaml).

**The finding has moved from a designation to instruments, and now to two issued ones.** On
2026-11-02 the only government record read was a FAST-41 press release. As of 2026-12-29 the
record holds:

- **Ohio EPA's Section 401 Water Quality Certification and Level Two Isolated Wetland Permit for
  the PORTS Technology Campus, both issued 2026-12-18** (§4). They authorize fill. They are held and read;
- **the Power Siting Board's certificate for the Baku–Gavin 765 kV line, issued 2026-12-17**
  (26-0426-EL-BTX), known from the docket index only (§3);
- an OPSB certificate case for 1.77 GW of gas generation (26-746-EL-BGN), docket indexed, evidentiary
  hearing 2027-01-06, and a second-plant case at pre-application (26-1070-EL-BGN);
- a DOE lease and two DOE categorical exclusions for a ~189-acre federal parcel;
- a PJM-planned 800 MW customer load near Piketon;
- the developer's own SEC registration statement, which discloses 17 signed building leases.

**No instrument reviewed here grants a local approval, a water withdrawal, a wastewater discharge
permit or an air permit for the campus.** The two December permits cover the filling of streams and
wetlands on one part of the site. The Corps of Engineers' own permit decision is a separate action
and was still pending. The S-1 itself says the project is still pending local approval.

## Disambiguation guardrail — run first, always

- **"Portsmouth" here is the DOE plant, not the city.** The Portsmouth Gaseous Diffusion Plant
  ("PORTS") is in **Pike County**, at Piketon. The City of Portsmouth is in **Scioto County**. Its
  project (Tilted Gate LLC / "Project Dazzler", Green Twp) is in
  `data/extracted/portsmouth/data-centers.md`. The FAST-41 dashboard slug
  `portsmouth-data-center` names the DOE site; it does not put the project in Scioto County.
- **The USACE Huntington notice LRH-2025-00939-OHR (rev., 2026-09-02) is Dazzler's, not this
  project's.** It names Tilted Gate LLC, 792 ac, Green Twp, Scioto County. It surfaces in any
  "Huntington District data center" search. Do not attach it here.
- **"Portsmouth" recurs in this project's own entity and project names**: Portsmouth Gas DevCo,
  Pike County Portsmouth DC LLC, the "Portsmouth Energy Project". These are all Pike County.
- **Pike County, Ohio (FIPS 39131)** is the scope. The May 401 application places the private land
  in **Seal Township**.

## 1 — SB Energy / "PORTS Technology Campus"

### Parties and vehicles

| entity | role | source |
|---|---|---|
| SB Energy (SoftBank) | sponsor; S-1 registrant | S-1/A No. 3 `[verified]` |
| Pike County Portsmouth DC LLC ("PORTS DC") | SB Energy subsidiary; DOE lessee | S-1; DOE CX-270956 `[verified]` |
| PORTS Building 1, LLC | landlord, Building 1 lease | S-1 Ex. 10.46 `[verified]` |
| VELA I Holdings, LLC | tenant, Building 1 lease | S-1 Ex. 10.46 `[verified]` |
| NVIDIA Corporation | guarantor, Building 1 lease | S-1 Ex. 10.46 `[verified]` |
| SE DC DevCo, LLC | applicant, the May 2026 Ohio EPA 401 application (262715P) | agency copy `[verified]` (§4) |
| Portsmouth DevCo, LLC | holder of the December 401 certification and isolated wetland permit; applicant for Dutch Run and Bobo | Ohio EPA letters `[verified]` (§4) |
| Portsmouth Gas DevCo, LLC | applicant, OPSB 26-746-EL-BGN and the Artemis 401 application | OPSB bulletin; Ohio EPA letter `[verified]` |
| AEP Ohio Transmission | 765/345/138-kV build-out | AEP project pages `[reference]`; dockets checkable |
| OpenAI | announced participant | OpenAI post 2026-08-17 `[reference]` |
| Woodburn Heights LLC, Green Eyes LLC, Roe Farms LLC | reported landowners under purchase options | WOUB 2026-06-15 `[reference]` |

- **Who VELA I Holdings is** (OpenAI, an NVIDIA vehicle, or someone else) is `[open]`. Equating it
  with OpenAI because both appear on 2026-08-17 would be `[inference]` at best. Do not assert it.
- The gas plants' owner, per the S-1, is a SoftBank affiliate outside SB Energy's subsidiaries,
  acting for a U.S. Department of Commerce / JBIC (U.S.–Japan partnership) vehicle. No agreement had
  been executed as of the filing `[verified]` for what the S-1 says. Whether Portsmouth Gas DevCo
  is that affiliate is `[open]`.

### Federal record

- **FAST-41 coverage.** Covered per the Permitting Council release of 2026-06-16. The sponsor is
  "SB Energy" and the lead agency is USACE `[verified]`.
- **The FAST-41 timetable** was read from the dashboard on 2026-12-29 `[verified]` for what the
  dashboard states:
  - a Corps Section 10/404 permit: application received 2026-05-27, complete 2026-07-10, public
    notice 2026-07-13, provisional notification 2026-11-30;
  - final permit decision and final environmental assessment both targeted for **2027-01-29**;
  - Endangered Species Act consultation concluded 2026-09-11 and Section 106 concluded 2026-09-24;
  - "2 of 4" processes complete, and no litigation listed.
- **The sponsor's initiation notice** is held and read `[verified]` for what SB Energy told the
  Permitting Council ([extraction](../piketon/fast41/FAST-41%20Initiation%20Notice_Portsmouth%20Data%20Center_0.epa.yaml)).
  It describes 10 GW on "approximately 2,700 acres of private land", a Corps application submitted
  2026-05-27, and gas generation funded under the U.S.–Japan trade agreement.
- **The timetable has slipped once by more than 30 days.** The Executive Director's determination
  signed 2026-09-29 moved the final decision from 2026-12-23 to 2027-01-29 `[verified]`
  ([extraction](../piketon/fast41/PORTS%20Technology%20Campus%20Executive%20Director%20Determination%209-28-2026.epa.yaml)).
  It names Ohio EPA's 401 certification as a critical dependency. It says the sponsor made a
  significant change to the project area to avoid a cultural site, and reduced the project's size.
  The cooperating agencies are the Fish and Wildlife Service, DOE and EPA.
- **DOE lease.** On 2026-02-26 Pike County Portsmouth DC LLC entered a lease with DOE at the
  Portsmouth Site for **one** data-center building. Most buildings sit on private land held under
  "binding arrangements" `[verified]` (S-1).
- **DOE NEPA CX-270956** (DOE no. 451.1a-090), signed 2026-04-29, held and read
  ([extraction](../piketon/doe/nepa/CX-270956.epa.yaml)). It is an environmental site
  assessment of the **"Batch 1" leased premises, ~189 ac**, under a phased lease; lessee PORTS DC
  `[verified]`.
- **DOE NEPA CX-270875** (DOE no. 451.1a-086), signed 2025-11-17, is the categorical exclusion for
  the lease itself: "Lease of Real Property (Batch 1 Property)", 189 acres, under the Hall
  Amendment and CERCLA section 120(h) `[verified]` ([extraction](../piketon/doe/nepa/CX-270875.epa.yaml)).
  The lease instrument is attached to neither document and is not public `[open]`. A DOE EM article of 2026-03-24 says SB Energy helps fund accelerated cleanup
  `[verified]` as DOE's statement.
- **No EA/EIS, NOI or Federal Register notice** was found `[open]`. Whether later "batches" of the
  lease each get their own NEPA determination is `[open]`.
- **SEC S-1/A No. 3** (2026-11-19). SB Energy and affiliates have "engaged with" USACE and the
  Permitting Council. Construction awaits **local approval** and financing `[verified]` for what the
  filing says.

### Leases and tenant

- **17 building leases, all dated 2026-08-17**, 20-year terms. Together about **8.0 GW of IT load**
  (10 GW gross) `[verified]` per the S-1 and Ex. 10.46 (Building 1).
- The Building 1 lease refers to a tax-abatement or incentive agreement for the land. No such
  agreement has been found `[open]`.
- **OpenAI** announced its participation on 2026-08-17, with an **$80M** community fund
  ($40M + $40M) `[reference]`.
- The County's fact sheet says SB Energy will lease the majority of the 10 GW to OpenAI under a
  20-year agreement, with NVIDIA as compute partner `[reference]`. It is the County restating the
  parties. It does not settle who VELA I Holdings is.

### Acreage — twelve figures, none reconcile

| figure | what it measures | source | tag |
|---|---|---|---|
| ~189 ac | DOE "Batch 1" leased premises | DOE CX-270875, CX-270956 | `[verified]` |
| ~776 ac | gas generation site | OPSB 26-746-EL-BGN | `[verified]` |
| ~1,016 ac | "private land", the May 401 application's project area | [agency copy](../oepa/piketon/edoc-4132720.epa.yaml) | `[verified]` (as stated) |
| ±1,316 ac | "overall property area" on the May plan sheets | [Kimley-Horn sheets](../oepa/piketon/edoc-4132724.epa.yaml) | `[verified]` (as stated) |
| 930 ac | the "Original 930-Acre Project area" delineated in 2025 | [October analysis](../oepa/piketon/edoc-4285179.epa.yaml) | `[verified]` (as stated) |
| 547.74 ac | the reduced project area of the campus 401 application | [October response](../oepa/piketon/edoc-4283029.epa.yaml), p. 4 | `[verified]` (Ohio EPA's figure) |
| 486.27 ac | land graded under the preferred alternative | [October analysis](../oepa/piketon/edoc-4285179.epa.yaml) | `[verified]` (as stated) |
| ~1,410 ac | Dutch Run project area | [Verdantas letter](../oepa/piketon/edoc-4360142.epa.yaml) | `[verified]` (as stated) |
| 68 ac | AEP's Baku 765 kV station | [Ohio EPA authorization](../oepa/piketon/edoc-4449411.epa.yaml) | `[verified]` |
| ~1,300 ac | FAST-41 dashboard description | dashboard, read 2026-12-29 | `[verified]` (as stated) |
| ~2,700 ac | FAST-41 initiation notice | sponsor's notice, held | `[verified]` (as stated) |
| "several thousand" | whole project | S-1 | `[verified]` (as stated) |

These figures measure different parcels and are not alternatives to choose between. Adding them up
would double-count wherever the parcels overlap `[inference]`. The total controlled acreage is
`[open]` until deeds or option memoranda are read.

The campus application shrank between May and October. Ohio EPA's September comments record that
the revised preferred alternative covers 547.74 acres against 1,016.4 first proposed, and that the
applicant said the areas left out "will not be proposed for impact as part of future development"
`[verified]` ([October response](../oepa/piketon/edoc-4283029.epa.yaml), p. 4). The Dutch Run and Bobo
applications filed in October cover other ground. Whether they include land dropped from the
first application is `[open]`.

### Schedule (as stated by parties)

- PJM: an 800 MW customer in service **12/2027** `[verified]` (planning record; see §3).
- Pike County fact sheet: 17 buildings; construction 2027; first servers 2028; complete 2032
  `[reference]`.
- Fox19, 2026-12-11: construction to start early 2027 `[reference]`.
- The December 401 certification bars any impact to waters until executed mitigation agreements
  are provided, due within 30 days of 2026-12-18 `[verified]`.
- **No evidence that construction had started** as of 2026-12-29 `[open]`.

## 2 — USACE (lead agency)

- **The approved jurisdictional determination LRH-2026-00354-SCR is held and read** `[verified]`,
  as Ohio EPA's copy ([extraction](../oepa/piketon/edoc-4132721.epa.yaml)). It is a Huntington District
  memorandum of 2026-05-18. It reviews 239 features and finds 66 jurisdictional: 54 of 150 stream
  reaches, 12 of 29 wetlands, none of 9 open waters and none of 51 upland drainage features. The
  nearest traditional navigable water is the Scioto River.
- **The second determination, 2026-308-SCR (Woodburn Heights Parcels), is not held.** The May form
  lists it as an upload, but the portal does not serve it under that permit id `[open]`.
- **Two Corps notices were open on 2026-12-29** `[verified]` from the Corps' public notice list:
  - LRH-2026-00354-SCR, PORTS Technology Campus Project, SB Energy Corp.: a virtual public
    meeting notice posted 2026-12-04, with comments ending **2026-12-30**;
  - LRH-2026-00976-SCR, Bobo Technology Project, Portsmouth DevCo, LLC: a public hearing notice
    posted 2026-12-14, with comments ending 2027-01-20.
- The notices and impact maps themselves were not obtained `[open]`. The Corps' permit decision on
  the campus is targeted for 2027-01-29 (§1).
- Ohio EPA identifies three more Huntington District numbers in its Artemis, Dutch Run and Bobo
  proceedings `[verified]` (see §4).

## 3 — Generation and transmission

### Gas generation

- **OPSB 26-746-EL-BGN, "PORTS Energy Center"** (bulletin 2026-10-22) `[verified]`:
  - applicant Portsmouth Gas DevCo, LLC;
  - **1.77 GW** natural-gas, **behind-the-meter** to a nearby data center;
  - ~776 ac adjacent to the DOE site, five miles south of the Village of Piketon;
  - OPSB states it has no authority over the data center itself.
- **The docket** (DIS, read 2026-12-17) — the full record is
  `data/extracted/grid/piketon/opsb-26-0746-el-bgn.docket.yaml`. It is `[verified]` for what DIS
  lists. The [December 27 review](../../research/piketon-generation-2026-12-27/findings.md)
  covers five filing PDFs and the expanded index of 120 Center I filings.
  - the case opened 2026-07-08; the application was filed 2026-08-31 and made effective
    2026-10-15; **103 filings** at the December 17 snapshot;
  - the **evidentiary hearing is 2027-01-06**, at the PUCO in Columbus, per DIS's summary of the
    2026-10-22 ALJ entry. The bulletin's printed "Jan. 6, 2026" was a typo;
  - the rest of the schedule: the Staff Report (60 pp.) was filed 2026-12-04; 13 applicant
    witnesses filed testimony 2026-12-16; intervenor and Staff testimony is due 12-23; a prehearing
    conference is set for 12-29; any stipulation is due 12-30;
  - the local public hearing was held 2026-12-10 at Piketon High School, and its 145-page
    transcript is on the docket;
  - **Pike County noticed intervention** (2026-09-23). The Ohio Environmental Council, the City of
    Athens, a ~28-person landowner group (Rudolph Legal) and two pro se petitioners also sought
    intervention. Which petitions were granted is `[open]`;
  - **four filings are sealed**: the application narrative (121 pp.), the economic impact report,
    a waiver motion, and a third-party system impact study.
- **The docket on 2026-12-29** `[verified]` for what DIS lists: 126 filings, 23 of them since
  December 17.
  - An ALJ entry of 2026-12-28 granted Bryan Sewell's motion to intervene and the petitions of the
    City of Athens and Kyle Pfeifer.
  - The landowner group moved the same day for a ruling on scope, objecting to the removal of
    the Artemis Substation and the 345 kV generation tie-line from the case.
  - That removal is in the held fourth data response (p. 1): the applicant does not intend the
    application to include the substation or the tie-line and will seek them by a later Letter
    of Notification `[verified]`.
- **Staff's "November 17 response" is an email, not a filing.** Note 40 of the Staff Report reads
  "Applicant's November 17, 2026, email response to Staff", and note 49 takes from it an estimate
  that approximately 515 acres would require grading `[verified]`. The docket index lists no filing
  of that date. The email is a record in Staff's hands `[open]`.
- **The 9.2 GW total vs. the 1.77 GW case.** The March announcement put generation at ~9.2 GW of
  gas `[reference]`. The Center I narrative (p. 1) proposes up to 1.77 GW [verified].
- **A second plant is on the docket: OPSB 26-1070-EL-BGN, "PORTS-Pike Energy Center II"**
  `[verified]`. Same applicant, Portsmouth Gas DevCo; opened 2026-10-15. It is still at the
  pre-application stage: two pre-application letters and one compliance notice, with no application
  filed as of December 27. The October 22 letter filed October 23 (p. 1) proposes up to
  **5 GW** of simple- and combined-cycle generation [verified] (Staff Report p. 7, note 20).
  Ohio EPA's December 11 letter on the Bobo application says this project "intends to use the
  laydown yard identified in the southern portion of the site in the application as an energy
  center", and asks the applicant to clarify the end use `[verified]`
  ([extraction](../oepa/piketon/edoc-4424102.epa.yaml)).
- **Air PTI for the gas plants:** none found `[open]`. The S-1 says the air and wastewater permits
  for the gas plants belong to their developer/owner, not SB Energy. SB Energy's own air permits are
  for backup generators only `[verified]` (as stated). Ohio EPA wrote on 2026-12-18: "Currently,
  Ohio EPA does not have an air permit application to consider for this site" `[verified]`
  ([certification](../oepa/piketon/edoc-4450469.epa.yaml), Response 13). The site it means is the campus
  site that the certification covers.

### Load (PJM)

- **PJM TEAC, AEP supplemental projects, 2026-04-07, Need AEP-2026-OH004** `[verified]` for what the
  planning record states:
  - a customer requested **800 MW** of new demand near Piketon, in service 12/2027;
  - the solution is the new **Monza 345 kV** station, two 1.8-mile Don Marquis–Monza 345 kV lines
    and two customer feeds;
  - estimated cost **$156.6M**.
- The customer is unnamed. That it is the PORTS campus's first phase (the 800 MW by 2028 in the
  March announcement) is `[inference]` from the match of load, place and date.
- No PJM *generation* queue entry was found `[open]`. That fits behind-the-meter supply
  `[inference]`.

### AEP transmission ("Piketon Area Improvements")

AEP's project pages `[reference]`. The OPSB docket numbers are checkable. The customer named is an
unnamed data center on the PORTS site that "has committed to funding" the work.

| OPSB case | facility | status (per AEP) |
|---|---|---|
| 26-0426-EL-BTX | Baku–Gavin 765 kV, ~50 mi Pike → Gallia; new Baku Substation off Wakefield Mound Rd | filed 07-24, complete 08-28 |
| 26-0866-EL-BLN | Monza 345 kV Station | filed |
| 26-0867-EL-BLN | Baku 765 kV Station | filed |
| 26-0868-EL-BLN | Baku 765 kV Extension No. 2 | filed |
| 26-0869-EL-BLN | Baku 765 kV Extension No. 1 | filed |
| 26-1061-EL-BLN | Baku 138 kV extension | filed |
| 26-1062-EL-BLN | Lucasville–Sargents 138 kV modification | filed |
| 26-0870-EL-BTX | Hanging Rock–Baku 765 kV, ~30 mi new + ~7 rebuilt + ~9 relocated | planned early 2027 |
| 26-1060-EL-BTX | Baku–Adkins 765 kV, ~56 mi Pike → Pickaway | planned mid-2027 |

The docket indexes, read 2026-12-29, are `[verified]` for what DIS lists
(`data/extracted/grid/piketon/opsb-26-0426-el-btx.docket.yaml`). No filing in these three cases is
held.

- **Baku–Gavin (26-0426-EL-BTX): certificate issued.** The Board's Opinion and Order of
  **2026-12-17** approved the stipulation between the applicant and Staff and issued the
  certificate "along the preferred route", subject to conditions. The conditions are `[open]`
  until the order is read. No rehearing application was on the index by December 29.
- **Its cost basis is sealed.** The applicant filed a motion for protective order over Part I,
  Section 6 (Project Cost Information) with the application on 2026-07-24, and filed the unredacted
  application as a confidential document.
- **Monza 345 kV Station (26-0866-EL-BLN): suspended.** An ALJ entry of 2026-12-02 suspended
  consideration on the homeowners' motion. An entry of December 8 ordered a sound study, filed
  December 21, with comments due 2026-12-30.
- **Baku 765 kV Station (26-0867-EL-BLN).** Staff's report is dated 2026-11-18. Bryan Sewell filed
  an application for rehearing on 2026-12-28. Ohio EPA separately authorized the station's fill of
  0.08 acres of isolated wetland on 2026-12-18, for a new 68-acre substation at 1450 Wakefield
  Mound Road `[verified]` ([extraction](../oepa/piketon/edoc-4449411.epa.yaml)).
- The **$4.2B** transmission figure (SB-Energy-funded) comes from the March announcement, DOE's
  fact sheet and the county fact sheet `[reference]`. No cost filing that totals it has been read
  `[open]`.
- **Baku–Adkins ends in Pickaway County**, where the **ashville** site sits. A cross-site link
  through the 765-kV backbone is a lead, `[open]`, not a finding.

## 4 — Water

### What Ohio EPA granted on 2026-12-18

The Director issued two final actions for the PORTS Technology Campus on **2026-12-18**
`[verified]`. Both are held. Both name Portsmouth DevCo, LLC. Both state that a lowering of water
quality in the Lower Scioto watershed "is necessary".

| | [401 certification 262779A2](../oepa/piketon/edoc-4450469.epa.yaml) | [isolated wetland permit 263075W](../oepa/piketon/edoc-4450514.epa.yaml) |
|---|---|---|
| streams filled or culverted | 20,089 lf jurisdictional (3,666 perennial, 16,423 intermittent), plus 863 lf non-jurisdictional | none |
| wetlands filled | 0.48 ac, six wetlands | 1.65 ac, twelve isolated wetlands |
| open water filled | 1 ac, four ponds | none |
| mitigation | 44,445 stream credits (Stream + Wetlands Foundation in-lieu fee) and 1.1 wetland credits (Redstone Farm Mitigation Bank) | 3.4 credits (Redstone Farm Mitigation Bank) |
| term | the life of the Corps permit or seven years, whichever is earlier | five years |

- Fourteen streams are in the project area. **Little Beaver Creek (Stream 23, Warmwater Habitat)
  is avoided.** The application first proposed impacts to 4,158 feet of it.
- No in-water work in perennial streams from March 15 through June 30 without written approval
  from the Ohio Department of Natural Resources.
- No impact may occur until the executed mitigation agreements are provided, due within 30 days.
- Each action may be appealed to the Environmental Review Appeals Commission within 30 days.
  Whether an appeal was filed is `[open]`.
- Ohio EPA held a public hearing on 2026-11-04 and received 481 comments.
- Neither permit states an acreage, a megawatt figure or a water quantity. They authorize fill.
  They do not authorize a withdrawal or a discharge.

### The May application, and what changed

- **The May application is now read from the agency's copy** `[verified]`
  ([form](../oepa/piketon/edoc-4132720.epa.yaml), Application ID 556681545, signed 2026-05-28). It agrees
  with the press-hosted copy on every field compared. Its own statements:
  - project "Portsmouth Energy Project"; applicant SE DC DevCo, LLC; consultant Stantec;
  - a 10 GW data-center complex on ~1,016 ac of private land;
  - 1003 Bobo Rd, Beaver 45613; Pike County, Seal Twp;
  - HUC-12s 050600021303 (Little Beaver Creek–Big Beaver Creek) and 050600021602 (Big Run–Scioto
    River);
  - an Isolated Wetland Permit Level 1.
- **Its antidegradation analysis** ([Item 5](../oepa/piketon/edoc-4132723.epa.yaml)) set out three
  alternatives. The preferred one would have filled 2.03 acres of wetland and 63,574 feet of
  stream on about 1,016 acres `[verified]` (the stream total is this register's sum of the three
  printed lengths).
- **The plan sheets filed with it print megawatts** `[verified]` as stated: 1,050 MW under the
  no-degradation layout and **5,500 MW** under the maximum-degradation layout, on a property of
  about 1,316 acres ([sheets](../oepa/piketon/edoc-4132722.epa.yaml), [sheets](../oepa/piketon/edoc-4132724.epa.yaml)).
  The three properties on the second sheet sum to 5,250 MW, not 5,500.
- **The application was cut down before it was granted.** By October the preferred alternative
  graded about 486 acres ([October analysis](../oepa/piketon/edoc-4285179.epa.yaml)). The certification
  authorizes fill of 20,952 feet of stream. It classes 20,089 feet as perennial or intermittent.
  The other 863 feet are two non-jurisdictional streams, of 656 and 207 feet. Its table types
  both as intermittent (p. 4), while its narrative says they "have intermittent and perennial
  flow" (p. 3). It does not reconcile the two. The 207-foot one is listed as Stream 13, and the
  jurisdictional table also lists a Stream 13, 2,851 feet typed perennial (p. 2). The October
  analysis prints the same total as 3,873 feet perennial and 17,079 intermittent. That is 207
  and 656 feet more than the certification's jurisdictional classes, so that analysis appears to
  count the 207-foot stream as perennial `[inference]`. The May analysis proposed 40,994 feet of
  those two classes, so about half `[inference]`. The certification's tables list no ephemeral
  stream; the May analysis counted 22,580 feet of it.

### Proposed stream and wetland fill

Three more Section 401 reviews were pending on 2026-12-29 [verified]. They are separate from the
campus certification above. Each count describes proposed fill in the agency notice. Neither notice
establishes operating water demand, a wastewater outfall or approval. Overlap with the May
application is [open]. Keep the applications separate until the impact maps and revisions can be
reconciled.

| Ohio EPA proceeding | Applicant and scope | Corps ID as printed by Ohio EPA | Proposed fill [verified] | Hearing [verified] |
|---|---|---|---|---|
| [Artemis 263101A1](https://ohioepa.commentinput.com/?id=QaUK73CA4) | Portsmouth Gas DevCo, LLC, power generation on Big Run Road | LRH-2026-00981-SCR | 104 streams, 56 wetlands | 2026-12-30 |
| [Dutch Run 263162A](https://ohioepa.commentinput.com/?id=E6SYecFCt) | Portsmouth DevCo, LLC, data storage warehouses for an IT load of up to 3.3 GW, Dutch Run Road (per Ohio EPA's December 10 letter) | LRH-2026-00959-SCR | 200 streams, 74 wetlands | 2027-01-06 |
| [Bobo 263102A1](https://ohioepa.commentinput.com/?id=rTN7UGjJb) | Portsmouth DevCo, LLC, six data center buildings near Bobo Road | 2026-LRH-00976-SCR | 417 streams, 16 wetlands | 2027-01-13 |

All three hearings start at 6 p.m. at the OSU Endeavor Center, Room 160, 1862 Shyville Road,
Piketon [verified]. Ohio EPA's own comment letters give the end of each public comment period
`[verified]`: **2027-01-07** for Artemis, **2027-01-13** for Dutch Run and **2027-01-20** for Bobo.

What the agency asked each applicant in December `[verified]`:

- **Artemis** ([letter of December 7](../oepa/piketon/edoc-4410943.epa.yaml)). The stated purpose is an "up
  to 1.77-gigawatt (GW) natural gas-fired electric generating facility in Pike County". Ohio EPA
  asks for an off-site alternative within Pike County.
- **Dutch Run** ([letter of December 10](../oepa/piketon/edoc-4421665.epa.yaml)). The application would
  impact 1,525 feet of Little Beaver Creek for laydown areas and a relocated ditch. Ohio EPA says
  the off-site alternative offered is a federal facility under remediation and asks for a
  feasible one.
- **Bobo** ([letter of December 11](../oepa/piketon/edoc-4424102.epa.yaml)). Midland Mud Salamanders, a state
  threatened species, were found in a stream the application would fill. Ohio EPA rates the
  connected wetland Category 3 and asks for an alternative that avoids both. The application would
  also impact 2,746 feet of Millstone Run, a State Resource Water, and 5,376 feet of Little Beaver
  Creek.

No response to any of the three letters is held `[open]`.

The [Ohio EPA application index](https://epa.ohio.gov/divisions-and-offices/surface-water/permitting/water-quality-certification-and-isolated-wetland-permits)
lists two Bobo archives (263102A1 and 263102A1_2) for review alongside Artemis (263101A1)
and Dutch Run (263162A) [verified]. The extent of any shared footprint is [open].

### Operating water

- **Supply, as the applicant stated it to Ohio EPA** `[verified]` for what the filing says. On
  2026-11-20 Ohio EPA asked for the data center's proposed water supplies, because pumping
  groundwater near the DOE site could pull its trichloroethylene plumes off-site
  ([letter](../oepa/piketon/edoc-4363923.epa.yaml)). The applicant answered on 2026-11-23
  ([response](../oepa/piketon/edoc-4368522.epa.yaml)):
  - the planned supply is "purchased potable water from the US Department of Energy's (DOE) water
    treatment plant", delivered through a new line;
  - the plant's source water is the Scioto Well Field along the Scioto River;
  - the project proposes no onsite groundwater wells;
  - raw construction water will come through DOE-authorized supply points.
- Ohio EPA repeated that answer in its Response to Comments and added: "Water withdrawal is
  managed by Ohio Department of Natural Resources" `[verified]`
  ([certification](../oepa/piketon/edoc-4450469.epa.yaml), Responses 4 and 12).
- **No quantity is stated anywhere in the agency file read.** No gallons, no rate and no cooling
  demand. No agreement with DOE is attached or cited. The answer is a plan stated to a regulator,
  not a commitment in an instrument. DOE's capacity to serve the campus, and any withdrawal
  registration with the Department of Natural Resources, are `[open]`.
- **The applicant first called the project water dependent, then withdrew it** `[verified]`. The
  May analysis said: "The Project will need to utilize local water sources in order to cool the
  proposed data center. Therefore, proximity to a large body of water such as the Scioto River is
  imperative" ([Item 5](../oepa/piketon/edoc-4132723.epa.yaml), PDF p. 7). Ohio EPA replied that a data
  center is not water dependent in the regulatory sense, because cooling water can come from
  elsewhere. The October revision says the project "does not require access to water resources to
  fulfill its primary purpose" ([revision](../oepa/piketon/edoc-4285179.epa.yaml), Item 5.2). The change
  answers a regulatory test. It is not a cooling design.
- **The County's fact sheet** says the campus will use closed-loop cooling and that the initial
  fill "will require about as much water as used in an Olympic-sized swimming pool"
  `[reference]`. It is the County restating the parties and it cites no filing.
- **Supply and cooling [reference].** OpenAI (2026-08-17) says the project is working with DOE
  on using its existing system. It describes air-cooled, closed-loop data center cooling with
  an initial fill, then domestic use, washdown, maintenance and landscaping. The
  [campus FAQ](https://portscampus.com/faqs/) emphasizes employee use. Neither provides a
  quantified water balance or establishes the gas plants' cooling design.
- **Existing infrastructure [verified].** DOE's [2024 environmental report](https://www.energy.gov/sites/default/files/2025-11/PPPO%20Portsmouth%20ASER%202024%20-%2010.25%20submittal.pdf#page=34)
  identifies X-608 and X-6609 in the Scioto River Valley buried aquifer as PORTS drinking
  water well fields (pp. 2-13–2-14, Table 2.5). Section 5.2.1.1 identifies the X-6619 sewage
  treatment plant as Fluor-BWXT Portsmouth Outfall 003. Campus connections to either system
  remain [open]. Village permit 0PB00031 covers a separate facility. Capacity adequacy is
  [open] without project flows and available treatment capacity.
- **Energy Center I [verified].** The narrative (pp. 11–13, 42) and Staff Report (pp. 7–9,
  22, 47) describe air-cooled simple-cycle generation without process cooling water. Typical
  domestic demand and sanitary return are each estimated at 1,200 gallons/day. Pike Water Inc.,
  Piketon and DOE are supply candidates. Piketon and DOE are sanitary alternatives. Fire
  protection requires up to 240,000 gallons per design event. Equipment washing is intermittent.
  Final service arrangements, wash volume and net consumption remain [open].
- **Energy Center II [open].** The October letter gives no cooling or water balance. Keep
  Center I estimates separate from Center II and the data centers.
- **Construction stormwater** `[verified]`. On 2026-12-18 the general-permit coverage for "the
  overall Roe Farms project area" was still under review. Three smaller areas had coverage: a
  laydown area south of Dutch Run Road and geotechnical investigations north and south of it
  ([certification](../oepa/piketon/edoc-4450469.epa.yaml), Response 10).
- **Receiver [open].** Keep `receiving_water: null`. The May application's watershed codes
  describe drainage geography. They cannot identify an operating discharge point [inference].

### Hydrology screen

[verified] Staff pp. 23–24 and 32 revise proposed permanent impacts after removal of the
northernmost laydown yard to 42,950 stream feet (including 2,775 feet of Big Run), 5.757
wetland acres and 5.6 open-water acres. Staff p. 38 retains the earlier 6.15 wetland acres.

[verified] Exhibit K (pp. iii, 15, 26–27) models existing conditions for a 100-year storm.
Exhibit I (sheets 1–2) assumes a 10-year storm for preliminary drainage and marks tentative
outfalls. The narrative (p. 12) and staff (p. 9) describe no pond outlet to a receiving stream.
Final routing and post-construction performance remain [open]. See the
[filing comparison](../../research/piketon-generation-2026-12-27/findings.md) and
[source filenames and hashes](../../research/piketon-generation-2026-12-27/manifest.yaml).

[open] No confirmed direct draw for a low-flow comparison. Backdrop gages are Scioto at
Piketon 03237020 and Scioto at Higby 03234500.

## 5 — Local / financial instruments

- **Pike County "Pike 2040" non-binding term sheet**, dated 2026-11-18, with public forums on
  2026-11-23 and 11-24 `[reference]` (Herald-Dispatch 2026-11-21; Scioto Post 2026-11-28). Its
  terms:
  - ~**$3.3B** to the county over 15 years, as a "PILOT or similar";
  - a Pike 2040 Community Foundation;
  - SB Energy funding roads, water and wastewater.
- **No executed agreement, resolution or vote** was found `[open]`. That is consistent with the
  S-1's "pending local approval" `[verified]`.
- **The county's project fact sheet** (pikecountyohcommissioners.gov/ports, PDF dated 2026-11-18)
  is now held, with the County's map. It is a county publication restating the parties' claims, so
  `[reference]`. Its own metadata says it was generated with ChatGPT; cite figures from it only
  as the county's statement.
- **The County's page posts nothing else** (read 2026-12-29). Its Project Documents section says
  "Future Information Coming Soon", and it says the Commissioners have not made a final decision.
  The page says the campus could include 18 buildings; the fact sheet says 17.
- **Land prices, as the applicant put it to Ohio EPA** `[verified]` for what the filing says:
  "Project land purchases are being made at prices substantially above market value"
  ([October response](../oepa/piketon/edoc-4283029.epa.yaml), p. 5). It names no price and no seller. The same
  response estimates about 675 employees across the first permit area's three buildings.
- **No CRA, PILOT, enterprise-zone or JEDD instrument; no recorder deeds or option memoranda**
  `[open]`.

## Instruments to pull (priority order)

The 2026-12-29 pull worked the eight items below. What each route returned is in the
[pull log](../../research/piketon-instruments-2026-12-29/manifest.yaml).

1. **OPSB 26-746-EL-BGN.** *Indexed; PDFs owed.* The docket serves each PDF behind a CAPTCHA, so
   Exhibit A, Exhibit B, data responses 1–3 and the December 28 entry are a hand download. The
   "November 17 response" is an email to Staff, so it takes a records request to the Board.
2. **The FAST-41 dashboard and initiation notice.** *Done.* Both read; the notice and the
   extension determination are held.
3. **Ohio EPA's 401 file.** *Partly done.* The May application package and both December permits
   are held, 43 documents in all. About 470 more rows are listed on the campus permit ids, most
   of them large application attachments. The next ones to take are the September application
   for 262779A2, the stormwater plan in the "P1B1-B2 Mass Grading Set", and the December 29
   Artemis filings.
4. **USACE Huntington.** *Partly done.* The AJD 2026-354-SCR is held. The AJD 2026-308-SCR, the
   public notices and the impact maps are not; the Corps' sites need a person at the keyboard.
5. **Pike County commissioners: the term sheet and any PILOT / abatement resolution.** *Not
   posted.* A records request. The Building 1 lease presumes one.
6. **Pike County recorder.** *Not attempted.* The index needs a guest session. Options and deeds
   for Woodburn Heights, Green Eyes and Roe Farms are what would resolve the acreage.
7. **The DOE lease of 2026-02-26.** *Not public.* Both categorical exclusions are held. The lease
   takes a FOIA request.
8. **OPSB 26-0426-EL-BTX** (Baku–Gavin). *Indexed; PDFs owed.* The order, the stipulation, the
   Staff Report and the public Part I are a hand download. The cost section is under seal.
9. **New: the executed mitigation agreements** due to Ohio EPA within 30 days of 2026-12-18, and
   any appeal to the Environmental Review Appeals Commission.
10. **New: the DOE water service arrangement.** No agreement for the DOE water treatment plant to
    serve the campus has been seen. A FOIA request to DOE, with the lease.

## Sources

- <https://www.permitting.gov/newsroom/press-releases/ports-technology-campus-latest-gain-fast-41-coverage>
  — Permitting Council release, 2026-06-16 `[verified]`.
- <https://www.permits.performance.gov/permitting-project/fast-41-covered-projects/portsmouth-data-center>
  — FAST-41 dashboard, read in a browser 2026-12-29 `[verified]`. The initiation notice and the
  Executive Director's determination are held under `documents/piketon/fast41/`.
- Ohio EPA eDocument portal, 401 program, Pike County — 43 documents held under
  `documents/oepa/piketon/`, 21 of them extracted under `extracted/oepa/piketon/` `[verified]`.
- <https://www.energy.gov/sites/default/files/2025-11/CX-270875.pdf> — DOE CX-270875, 2025-11-17
  `[verified]`; held.
- <https://www.energy.gov/sites/default/files/2026-03/FACT_SHEET_Portsmouth_AI.pdf> — DOE fact
  sheet, March 2026 `[reference]`; held.
- <https://dis.puc.state.oh.us/CaseRecord.aspx?CaseNo=26-0426-EL-BTX> — PUCO DIS filing index,
  read 2026-12-29 `[verified]`; recorded with 26-0866 and 26-0867 in
  `data/extracted/grid/piketon/opsb-26-0426-el-btx.docket.yaml`.
- <https://www.sec.gov/Archives/edgar/data/0002133037/000162828026075026/sbenergy-sx1a3.htm>
  — SB Energy S-1/A No. 3, 2026-11-19 `[verified]`.
- <https://www.sec.gov/Archives/edgar/data/0002133037/000162828026075026/exhibit1046-sx1a3.htm>
  — Ex. 10.46, Building 1 lease, 2026-08-17 `[verified]`.
- <https://www.energy.gov/nepa/articles/cx-270956-environmental-site-assessment-esa-batch-1-leased-property-portsmouth>
  — DOE CX-270956, 2026-04-29 `[verified]`.
- <https://dis.puc.state.oh.us/CaseRecord.aspx?CaseNo=26-0746-EL-BGN> and
  <https://dis.puc.state.oh.us/CaseRecord.aspx?CaseNo=26-1070-EL-BGN> — PUCO DIS case records and
  filing indexes, read 2026-12-17 and 2026-12-29 `[verified]`; recorded in
  `data/extracted/grid/piketon/opsb-26-0746-el-bgn.docket.yaml`.
- <https://content.govdelivery.com/accounts/OHPUC/bulletins/4301f41> — OPSB bulletin, 26-746-EL-BGN,
  2026-10-22 `[verified]`.
- <https://www.pjm.com/-/media/DotCom/committees-groups/committees/teac/2026/20260407/20260407-item-04---aep-supplemental-projects.pdf>
  — PJM TEAC, AEP supplemental projects, 2026-04-07 `[verified]`.
- <https://aeptransmission.com/ohio/PiketonArea/>, `/Baku-Gavin/`, `/Baku-Adkins/`,
  `/hangingrock-baku/` — AEP project pages `[reference]`.
- <https://woub.org/wp-content/uploads/2026/06/SB-Energy-application.pdf> — Ohio EPA 401
  application 556681545, press-hosted copy `[reference]`; superseded by the agency copy.
- <https://www.pikecountyohcommissioners.gov/ports/file/project-overview> — county fact sheet
  `[reference]`; held under `documents/piketon/county/`.
- <https://openai.com/index/openai-joins-ports-pike-project> — OpenAI, 2026-08-17 `[reference]`.
- <https://www.wyso.org/2026-03-20/feds-announce-huge-natural-gas-plant-data-center-project-in-southern-ohio>
  — announcement `[reference]`.
- <https://docs.google.com/presentation/d/1YeR0zJn4W4ssbTCEp63W1D4BkBZau1tw/htmlpresent> — "PORTS
  Testimony and Commenting Workshop", SaveOhioParks / BEN, Dec. 2026, slides 9, 25, 26 — advocacy
  `[reference]`.
- Herald-Dispatch 2026-11-21; Scioto Post 2026-11-28; Fox19 2026-12-11; WOUB 2026-06-15 — press
  `[reference]`.
