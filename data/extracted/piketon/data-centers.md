# Piketon / Pike Co., OH — Data-Center Activity Register

Discover-and-pin register for the Piketon watershed point (Scioto River at the DOE Portsmouth
site, "PORTS"). Status **as of 2026-12-17** (#1282; first opened 2026-11-02). Tags are BOSC
evidentiary discipline: `[verified]` = cited primary/government source, `[reference]` = secondary
source or a party's own self-report (leads only, never a finding), `[inference]` = arithmetic or
pattern from cited inputs, `[open]` = not found in any public source yet. **Nothing here is in the
BOSC corpus yet**; this records the public record and the primary instruments to *pull*. Nothing
here is fabricated; every figure is cited or marked `[open]`.

**The finding has moved from a designation to instruments.** On 2026-11-02 the only government
record read was a FAST-41 press release. As of 2026-12-17 the record holds:

- an OPSB certificate case for 1.77 GW of gas generation (26-746-EL-BGN);
- a DOE lease and a DOE categorical exclusion for a ~189-acre federal parcel;
- a PJM-planned 800 MW customer load near Piketon;
- an AEP 765-kV OPSB docket (26-0426-EL-BTX);
- the developer's own SEC registration statement, which discloses 17 signed building leases.

**No instrument grants a local approval, a water permit or an air permit for the campus.** The
S-1 itself says the project is still pending local approval.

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
- **Pike County, Ohio (FIPS 39131)** is the scope. The 401 application places the private land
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
| SE DC DevCo, LLC | applicant, Ohio EPA 401 certification | 401 application `[reference]` (copy, see §4) |
| Portsmouth Gas DevCo, LLC | applicant, OPSB 26-746-EL-BGN | OPSB bulletin `[verified]` |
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
- **The dashboard entry and the initiation-notice PDF** both returned HTTP 403 again on
  2026-12-17. Search snippets of those pages give the following, all `[reference]` until the pages
  are read:
  - a USACE Individual Permit;
  - an estimated permitting completion of **2027-01-29**;
  - "2 of 4" processes complete.
- **DOE lease.** On 2026-02-26 Pike County Portsmouth DC LLC entered a lease with DOE at the
  Portsmouth Site for **one** data-center building. Most buildings sit on private land held under
  "binding arrangements" `[verified]` (S-1).
- **DOE NEPA CX-270956** (DOE no. 451.1a-090), posted 2026-04-29. It is an environmental site
  assessment of the **"Batch 1" leased premises, ~189 ac**, under a phased lease; lessee PORTS DC
  `[verified]`. A DOE EM article of 2026-03-24 says SB Energy helps fund accelerated cleanup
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

### Acreage — six figures, none reconcile

| figure | what it measures | source | tag |
|---|---|---|---|
| ~189 ac | DOE "Batch 1" leased premises | DOE CX-270956 | `[verified]` |
| ~776 ac | gas generation site | OPSB 26-746-EL-BGN | `[verified]` |
| ~1,016 ac | private land, data-center complex | Ohio EPA 401 application | `[reference]` |
| 1,300 ac | FAST-41 dashboard | search snippet only | `[reference]` |
| ~2,700 ac | FAST-41 initiation notice / WYSO | snippet / press | `[reference]` |
| "several thousand" | whole project | S-1 | `[verified]` (as stated) |

These figures measure different parcels and are not alternatives to choose between. Adding them up
would double-count wherever the parcels overlap `[inference]`. The total controlled acreage is
`[open]` until deeds or option memoranda are read.

### Schedule (as stated by parties)

- PJM: an 800 MW customer in service **12/2027** `[verified]` (planning record; see §3).
- Pike County fact sheet: 17 buildings; construction 2027; first servers 2028; complete 2032
  `[reference]`.
- Fox19, 2026-12-11: construction to start early 2027 `[reference]`.
- **No evidence that construction had started** as of 2026-12-17 `[open]`.

## 2 — USACE (lead agency)

- **No Huntington District public notice** for SB Energy, SE DC DevCo or a Pike County data center
  was found `[open]`.
- The 401 application attaches USACE **approved jurisdictional determinations 2026-354-SCR and
  2026-308-SCR**. They are cited only, not read `[reference]`.

## 3 — Generation and transmission

### Gas generation

- **OPSB 26-746-EL-BGN, "PORTS Energy Center"** (bulletin 2026-10-22) `[verified]`:
  - applicant Portsmouth Gas DevCo, LLC;
  - **1.77 GW** natural-gas, **behind-the-meter** to a nearby data center;
  - ~776 ac adjacent to the DOE site, five miles south of the Village of Piketon;
  - OPSB states it has no authority over the data center itself.
- **Hearings** `[verified]`:
  - the local public hearing was 2026-12-10, at Piketon High School;
  - the evidentiary hearing is **printed "Jan. 6, 2026"**, a date before the bulletin was issued.
    It is almost certainly 2027 `[inference]`. Confirm on the docket.
- **The 9.2 GW total vs. the 1.77 GW case.** The March announcement put generation at ~9.2 GW of
  gas `[reference]`. Only 1.77 GW is in an OPSB case that has been read.
- **A "PORTS Energy Center II"** of up to 5,000 MW, as case **26-1070-EL-BGN**, appears only in an
  advocacy slide deck `[reference]`. The deck is "PORTS Testimony and Commenting Workshop",
  published by SaveOhioParks and BEN (Dec. 2026; file name dated 12-8-26). The claim is on slides 9
  and 25; slide 26 says Center II's hearing is not yet scheduled. Both groups oppose the
  certificate. **Whether the case exists is `[open]`** until the OPSB docket is read.
- The same deck gives Center I as 1,700 MW. OPSB's bulletin gives a 1,770 MW maximum; use OPSB's
  figure.
- **Air PTI for the gas plants:** none found `[open]`. The S-1 says the air and wastewater permits
  for the gas plants belong to their developer/owner, not SB Energy. SB Energy's own air permits are
  for backup generators only `[verified]` (as stated).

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

- The **$4.2B** transmission figure (SB-Energy-funded) comes from the March announcement and the
  county fact sheet `[reference]`. No cost filing that totals it has been read `[open]`.
- **Baku–Adkins ends in Pickaway County**, where the **ashville** site sits. A cross-site link
  through the 765-kV backbone is a lead, `[open]`, not a finding.

## 4 — Water

- **Ohio EPA Section 401 WQC application, ID 556681545**, submitted 2026-05-28. Read from a copy
  WOUB hosts, not from Ohio EPA, so it is `[reference]` until captured from the agency. Its own
  statements:
  - project "Portsmouth Energy Project"; applicant SE DC DevCo, LLC; consultant Stantec;
  - a 10 GW data-center complex on ~1,016 ac of private land;
  - 1003 Bobo Rd, Beaver 45613; Pike County, Seal Twp;
  - HUC-12s 050600021303 (Little Beaver Creek–Big Beaver Creek) and 050600021602 (Big Run–Scioto
    River);
  - an Isolated Wetland Permit Level 1, an antidegradation analysis (2026-05-27), and ecological
    surveys of the "Woodburn Heights Parcels".
- **Withdrawal / consumption / source:** `[open]`. The only statements are OpenAI's (2026-08-17),
  that the project will use DOE's existing onsite water system and report usage once the design is
  final, and the county fact sheet's "closed-loop cooling". Both are `[reference]`.
- **Wastewater:** `[open]`. The Village of Piketon WWTW (NPDES 0PB00031, ~0.45–0.5 MGD, Scioto
  River — `data/extracted/oepa/piketon/0PB00031.npdes.yaml`) is far too small for a campus of this
  scale `[inference]`; it is context only. The county term sheet has SB Energy funding water and
  wastewater infrastructure `[reference]`.
- `data/sites.yaml` keeps `receiving_water: null`. The 401 HUCs put the private land in **Big
  Beaver Creek and Big Run**, both Scioto tributaries. The Scioto mainstem remains the likely,
  unconfirmed receiver for any discharge `[inference]`.

### Hydrology screen

`[open]` — no disclosed draw, so no screen. The backdrop gages are pinned in the profile: Scioto at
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
- **The county's project fact sheet** (pikecountyohcommissioners.gov/ports, PDF dated 2026-11-18).
  It is a county publication restating the parties' claims, so `[reference]`. Its own metadata
  says it was generated with ChatGPT; cite figures from it only as the county's statement.
- **No CRA, PILOT, enterprise-zone or JEDD instrument; no recorder deeds or option memoranda**
  `[open]`.

## Instruments to pull (priority order)

1. **OPSB 26-746-EL-BGN docket.** The application, the staff report and the confirmed evidentiary
   hearing date. Also check whether **26-1070-EL-BGN** exists.
2. **The FAST-41 dashboard and initiation notice.** The permit list and schedule (still 403).
3. **Ohio EPA eDocs: 401 application 556681545** and its attachments, especially the antidegradation
   analysis. Capturing it from the agency is what would make §4 `[verified]`.
4. **USACE Huntington: the AJDs 2026-354-SCR and 2026-308-SCR**, and any Individual Permit notice.
5. **Pike County commissioners: the term sheet and any PILOT / abatement resolution.** The Building
   1 lease presumes one.
6. **Pike County recorder.** Options and deeds for Woodburn Heights, Green Eyes and Roe Farms.
   These are what would resolve the acreage.
7. **The DOE lease of 2026-02-26 and the CX-270956 PDF.**
8. **OPSB 26-0426-EL-BTX** (Baku–Gavin) application and its cost basis.

## Sources

- <https://www.permitting.gov/newsroom/press-releases/ports-technology-campus-latest-gain-fast-41-coverage>
  — Permitting Council release, 2026-06-16 `[verified]`.
- <https://www.permits.performance.gov/permitting-project/fast-41-covered-projects/portsmouth-data-center>
  — FAST-41 dashboard. Returned 403 on 2026-11-02 and 2026-12-17; not read.
- <https://www.sec.gov/Archives/edgar/data/0002133037/000162828026075026/sbenergy-sx1a3.htm>
  — SB Energy S-1/A No. 3, 2026-11-19 `[verified]`.
- <https://www.sec.gov/Archives/edgar/data/0002133037/000162828026075026/exhibit1046-sx1a3.htm>
  — Ex. 10.46, Building 1 lease, 2026-08-17 `[verified]`.
- <https://www.energy.gov/nepa/articles/cx-270956-environmental-site-assessment-esa-batch-1-leased-property-portsmouth>
  — DOE CX-270956, 2026-04-29 `[verified]`.
- <https://content.govdelivery.com/accounts/OHPUC/bulletins/4301f41> — OPSB bulletin, 26-746-EL-BGN,
  2026-10-22 `[verified]`.
- <https://www.pjm.com/-/media/DotCom/committees-groups/committees/teac/2026/20260407/20260407-item-04---aep-supplemental-projects.pdf>
  — PJM TEAC, AEP supplemental projects, 2026-04-07 `[verified]`.
- <https://aeptransmission.com/ohio/PiketonArea/>, `/Baku-Gavin/`, `/Baku-Adkins/`,
  `/hangingrock-baku/` — AEP project pages `[reference]`.
- <https://woub.org/wp-content/uploads/2026/06/SB-Energy-application.pdf> — Ohio EPA 401
  application 556681545, press-hosted copy `[reference]`.
- <https://www.pikecountyohcommissioners.gov/ports/file/project-overview> — county fact sheet
  `[reference]`.
- <https://openai.com/index/openai-joins-ports-pike-project> — OpenAI, 2026-08-17 `[reference]`.
- <https://www.wyso.org/2026-03-20/feds-announce-huge-natural-gas-plant-data-center-project-in-southern-ohio>
  — announcement `[reference]`.
- <https://docs.google.com/presentation/d/1YeR0zJn4W4ssbTCEp63W1D4BkBZau1tw/htmlpresent> — "PORTS
  Testimony and Commenting Workshop", SaveOhioParks / BEN, Dec. 2026, slides 9, 25, 26 — advocacy
  `[reference]`.
- Herald-Dispatch 2026-11-21; Scioto Post 2026-11-28; Fox19 2026-12-11; WOUB 2026-06-15 — press
  `[reference]`.
