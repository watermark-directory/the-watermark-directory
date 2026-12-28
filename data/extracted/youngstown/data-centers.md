# Youngstown / Mahoning Co., OH — Data-Center Activity Register

Discover-and-pin register for the Youngstown watershed point (**Mahoning** River mainstem). Status
**as of 2026-12-17** (#1292; first opened 2026-11-02). Tags are BOSC evidentiary discipline:
`[verified]` = cited primary/government source, `[reference]` = secondary source or a party's own
self-report (leads only, never a finding), `[inference]` = arithmetic or pattern from cited inputs,
`[open]` = not found in any public source yet. Valor's SEC filings and Glorious Star's Ohio SOS
filings are shelved in the corpus; everything else is cited by URL, with the primary instruments
still to *pull* listed below. Every figure is cited
or marked `[open]`. Do not bridge the Lima/Allen County graph onto Mahoning County; there is no
evidentiary link.

**The finding has moved from a pursuit to a project.** On 2026-11-02 the record showed City leaders
seeking a data center with no named developer, parcel or instrument. As of 2026-12-17 the record
holds **Valor Energy Inc.**'s SEC filings on its acquisition of a computing center project at **1911
Logan Avenue** (§2), shelved under `data/documents/youngstown/sec/`; the county GIS parcel and
zoning record at its electricity service address, 1775 Logan Avenue (§2a,
`valor-logan-ave.parcels.yaml`), with the recorded deeds to its three parcels
(`data/documents/recorder/youngstown/`); and the target LLC's Ohio Secretary of State filings (§2b,
`data/documents/sos/youngstown/`). Those are corporate disclosures, a state business register and
county land records, not a local approval. **No City instrument (ordinance, rezoning, permit, CRA/PILOT, moratorium) has been
found**; Council's posted 2026 agendas and minutes, through 2026-12-02, carry no data-center
legislation (§4). Youngstown still carries no pinned facility.

## Disambiguation guardrail — run first, always

- **The City of Youngstown, Mahoning County, Ohio** is the scope.
- **Campbell** is a separate Mahoning County city. The Poland Avenue site in §1 straddles the line;
  a Campbell-side instrument is not a Youngstown one.
- **Hubbard is in Trumbull County**, not Mahoning. It borders Youngstown on the northeast and is
  carried here (§4) as context. It is not a Youngstown entry, and Hubbard is not a registered site.
- **Lordstown** (Trumbull County) has its own register: `data/extracted/lordstown/data-centers.md`.
- **Two different Youngstown leads were conflated on trackers.** 1911 Logan Ave (Valor) is a
  conversion project; Ark at 1343 Belmont Ave is an existing colocation facility (§3).

## 1 — City pursuit of a "major data center" (Wharton Equity / LightHouse)

- Emails obtained by WFMJ show City economic-development staff pursuing a "major data center" for
  about a year `[reference]` (WFMJ watchdog report). The report names **Adam Krupp of Wharton
  Equity**, then partnering with **LightHouse Data Centers**, as the counterparty `[reference]`.
- Sites discussed in the emails: a **Poland Avenue** site partly in Youngstown and partly in
  Campbell, along the Mahoning River, and farmland at the Lansdowne airport `[reference]`.
- FirstEnergy told the group the next step was a "conceptual load study" `[reference]`. No load
  study, MW figure, water figure or parcel number is reported `[open]`.
- The emails themselves were not read here `[open]`. Nothing in the reporting ties this pursuit to
  the Valor project in §2 `[open]`.

## 2 — Valor Energy, 1911 Logan Avenue (closed acquisition)

- **Closing:** on **2026-11-17** Valor Energy Inc. (Nasdaq: VAI; SEC CIK 1711012) completed the
  acquisition of 100% of **Glorious Star, LLC**, an Ohio LLC, from **Ke Gao** `[verified]` (Form 8-K,
  Item 2.01).
- **Price:** **$3,600,000** cash, $360,000 paid 2026-11-03 and $3,240,000 paid 2026-11-17
  `[verified]` (8-K). The underlying agreement is dated 2026-10-17, entered 2026-10-18, and was
  amended 2026-11-03 `[verified]` (8-K).
- **Seller:** Ke Gao, who signs as the target's CEO; the transferor's notice address is 1911 Logan
  Ave `[verified]` (EX-2.1). The closing 8-K states that, other than the transaction, the seller "has no
  material relationship with the Company or its affiliates, directors or officers" `[verified]`.
  Valor has a director named Jie Gao (10-Q); a shared surname establishes nothing, and no link is
  asserted.
- **What was bought:** Glorious Star holds interests in a computing center project at **1911 Logan
  Avenue, Youngstown, Mahoning County**, including lease and site-use rights to about **30,888 sq ft**
  of warehouse space and power-related contractual rights `[verified]` (8-K). The agreement gives
  the project's **electricity service address as 1775 Logan Avenue** `[verified]` (EX-10.1 §2.1).
  The agreement lists the target's interests as "land ownership or lease, use and development
  rights", and its delivery terms describe a **land use contract valid through 2030-12-31**,
  renewable, with rent prepaid to the landlord through 2026-12-31 `[verified]` (EX-10.1, an unsigned
  form). Whether any land is owned is `[open]`, and the landlord is not named `[open]`. The pro forma books
  ~$823K of operating-lease right-of-use assets and ~$3.92M of intangibles "related to 18 MW
  electrical infrastructure and transformer equipment" `[verified]` (EX-99.1).
- **Power:** an existing **23 kV** utility interconnection with about **18 MVA** (18,000 kVA) of
  site-level apparent power capacity, **supplied by Ohio Edison** `[verified]` as Valor's disclosure
  (8-K of 2026-10-22; EX-10.1 §2.2; press release). Valor says it "believes" the connection is
  "approved and energized" `[reference]`; no Ohio Edison record has been read `[open]`. **The
  filings contradict themselves on load:** EX-10.1 §2.2 says the 18 MVA "is site apparent-power
  capacity, not IT load", while its §3.1 and the press release call the site an "18 MW" computing
  center. Do not restate 18 MVA as an 18 MW load.
- **Plan:** Valor "intends to pursue conversion" to an AI/HPC data center, "subject to further
  development, required approvals and the availability of financing" `[verified]` (8-K). The
  **$700M** phased investment with a **$200M** first phase is Valor's own announcement
  `[reference]` (WKBN, WFMJ).
- **Current use:** reported as bitcoin mining `[reference]`. Not confirmed from a primary record
  `[open]`.
- **Local posture:** a City official told WKBN the land is already zoned industrial, so the City
  has no zoning lever `[reference]`. The county GIS bears that out for the 1775 Logan address points
  (§2a). No building, electrical, air or water permit has been located `[open]`: Youngstown has no
  online permit search. City zoning permits are paper filings with the Zoning Department; building
  permits are administered by Mahoning County Building Inspection. Either is a records request.
- **Water:** the Mayor said closed-loop cooling would not draw water `[reference]` (WFMJ); the
  Regional Chamber's president referred to use of City water `[reference]`. Neither is a utility or
  permit record `[open]`.

## 2a — Parcels and zoning at Logan Avenue (county GIS)

Read 2026-12-17 from the Mahoning County GIS public map services; the record, with every query, is
`data/extracted/youngstown/valor-logan-ave.parcels.yaml`.

- **1911 Logan Ave is not a county situs address.** No parcel and no address point carries it
  `[verified]`. What it denotes is `[open]`.
- **1775 Logan Ave** (the electricity service address) is the situs of three parcels `[verified]`:
  - 53-011-0-628.00-0, 9.808 ac, and 53-011-0-293.00-0, 0.59 ac: **Middlefield Industrial Complex
    Inc**; last sale 2013-10-04, $415,000 on both.
  - 53-011-0-629.00-0, 15.946 ac: **Star Manufacturing LLC**; last sale 2016-12-02, $623,200.
  - The county's two 1775 Logan address points fall in parcels 629.00 and 628.00 `[verified]`.
- **The deeds** (Mahoning County Recorder, pulled 2026-12-18; free "UNOFFICIAL COPY" images, shelved
  with hashes in `data/documents/recorder/youngstown/filename-map.yaml`, read in
  `data/extracted/recorder/youngstown/`). Each point is `[verified]` as to the deed:
  - **201300029057**, recorded 2013-10-04 (OR 6053/2428): a limited warranty deed from
    **Parker-Hannifin Corporation** to **Middlefield Industrial Complex, Inc.** It conveys ten
    Youngstown parcels in one instrument, among them Lot 14942 (9.8079 ac, "1775 Logan Avenue") and
    Lot 14925 (0.59 ac, "1775 Logan"). Those lots are the ones the auditor's legal text gives for 628.00
    and 293.00. So the two Middlefield parcels were one conveyance. The deed states no price; that
    $415,000 is the price of all ten parcels is `[inference]` from the conveyance fee.
  - That deed gives Middlefield's tax mailing address as **1052 Mahoning Avenue, Warren**. Glorious
    Star's 2025-07-25 amendment gives the same street address for Glorious Sky, LLC (§2b). The match is
    `[verified]` on each record, twelve years apart. Any relationship between Middlefield and Glorious
    Sky is `[inference]` from the address alone.
  - **201600026642**, recorded 2016-12-02 (OR 6206/1350): a limited warranty deed from **Steel
    Forming, Inc.** to **Star Manufacturing, LLC** (a Delaware LLC) of all of Lot 14943 in the Replat
    of Parker-Hannifin Plat No. 1. That lot is parcel 629.00, so the replat the auditor's truncated
    text implied is confirmed. The sale was approved in Steel Forming's parent's Chapter 11 case
    (In re Constellation Enterprises LLC, Bankr. D. Del. No. 16-11213).
  - Neither deed names a tenant, Glorious Star or a data center. The Recorder's index has no
    instrument naming Glorious Star, Glorious Sky or Valor Energy as of 2026-12-18 `[verified]` (a
    dated negative). Middlefield's same-day mortgage to Parker-Hannifin (201300029058) and Star
    Manufacturing's mortgages through 2026-03-30 are index rows only, not pulled `[open]`.
- **The two leases recorded with the 2013 deed** (pulled 2026-12-18; same shelf, read in
  `data/extracted/recorder/youngstown/*.lease*.yaml`). Each point is `[verified]` as to the
  instrument:
  - **Assignment of lease 201300029060** (OR 6053/2453): Parker-Hannifin assigns to Middlefield its
    **2001 lease of 1775 Logan Avenue** (dated 2001-08-31, amended 2005-02-15) to **Commercial Metal
    Forming, "successor in interest to Steel Forming Inc."**. Parker-Hannifin's letter of 2012-02-27
    had made that tenancy **month-to-month**, and the tenant disputed the letter's "Buyout Price".
    Middlefield took on a 2005 rent-abatement agreement whose effect the two sides disputed, including
    any buyout owed if it ended the tenancy before 2015-02-16. So in 2013 Commercial Metal Forming was
    the tenant of record at 1775 Logan, and Middlefield became its landlord. The assignment
    describes no lot or parcel.
  - **Lease 201300029059** (OR 6053/2441): a leaseback in which Middlefield rents Parker-Hannifin
    **20,125 sq ft at 38 Hubbard Road**, rent-free for 48 months, with two one-year renewals at
    $2.00/sq ft. Middlefield's notice address is 1052 Mahoning Avenue, Warren (1053 in its notices
    clause, as filed); it was signed for Middlefield by its President, William E. Marsteller. The
    exhibit sketch carries four figures of the deed's Lot 14942 description, so the leased "easement
    area" reaching onto Lot 14942 (parcel 628.00) is `[inference]`.
  - Neither names Glorious Star, Glorious Sky or a data center. Both were recorded eight years
    before Glorious Sky's 2021 Texas formation.
  - **The 2001 lease itself was not located in the Recorder's index.** On 2026-12-18, party-name
    searches under Steel Forming (2001-2013), Parker-Hannifin (2001-2012) and Commercial Metal
    (all dates) returned no lease or lease-memorandum row, a dated negative limited to those searches.
    It may be recorded under another party name or indexed differently `[open]`. A party to the lease
    or litigation files are possible follow-up sources.
- **The 2001 sale around the lease** (eight instruments, pulled 2026-12-18; read in
  `data/extracted/recorder/youngstown/2001*.yaml`). Each point is `[verified]` as to the instrument
  unless tagged otherwise:
  - **Deed 200100031908** (OR 5142/1197, recorded 2001-08-24): Parker-Hannifin, "successor in
    interest to Commercial Intertech Corp. aka Commercial Shearing, Inc.", conveys **Lot 14943**
    (16.9674 acres; today parcel 629.00, Star Manufacturing's) to Steel Forming Inc., a California
    corporation, for a nominal $10. Parker-Hannifin keeps the adjoining **Lot 14942** (9.8079 acres;
    today parcel 628.00, Middlefield's).
  - **Six easement agreements** (200100031909-200100031914, recorded the same afternoon) tie the two
    lots together: gas, water and fire-protection lines; access to Steel Forming's **transformer
    station** at the westerly border of Lot 14943; a front driveway; **reciprocal electricity
    lines** in a 50-foot strip across both lots; the Halleck Road extension; and sewers. They record
    that in 2001 the plant's electric supply ran across both lots, which bears on the 1775 Logan Ave
    service Valor's filings describe, though no instrument names a utility or a capacity.
  - Each easement is signed for Parker-Hannifin by Michael J. Hiemstra (Vice President) and Thomas L.
    Meyer (Assistant Secretary), and **for Steel Forming Inc. by the same two individuals**. That
    Steel Forming was then a Parker-Hannifin affiliate is `[inference]` from those signatures.
  - **Mortgage 200100032968** (OR 5144/663, recorded 2001-08-31, the lease's own date): Steel
    Forming, Inc., now a **Delaware** company (f/k/a SFI Merger Sub Corp., successor by merger to the
    California company) signing through William Kowal as President & CEO, grants Parker-Hannifin a
    second lien on Lot 14943 for up to **$20,000,000** of reimbursement obligations, behind a
    **$16,000,000** Heller Financial senior mortgage. The intercreditor agreement also names SFI
    Parent Co. and SF Holdings, Inc. Read together, the ten days look like Parker-Hannifin selling
    Steel Forming to a new owner, but that is `[inference]`: the recorded pages show the merger
    name change and the new officer, not a sale.
  - None of the eight names the 2001 lease.
- **The 2005 rearrangement** (three instruments recorded 2005-02-16, the day after the lease's
  2005-02-15 amendment; read in `data/extracted/recorder/youngstown/2005*.yaml`). Each point is
  `[verified]` as to the instrument unless tagged otherwise:
  - **Quit-claim deed 200500005192** (OR 5509/355): Steel Forming, Inc. (Delaware), signing through
    William Kowal, conveys back to Parker-Hannifin for $10 **Lot 62366**, a 1.0219-acre corner on
    Hubbard Road replatted out of Lot 14943 ("Part of PPN 53-011-0-629.00-0"). The 2013 deed
    201300029057 conveys Lot 62366 to Middlefield as **38 Hubbard Road**, the premises of the 2013
    leaseback to Parker-Hannifin. Lot 14943 is restated at 15.9455 acres.
  - **Reciprocal easement agreement 200500005193** (OR 5509/358), dated as of 2005-02-15: a shared
    driveway off Hubbard Road and a perpetual 25-foot south front driveway off Logan Avenue. It
    contemplates Parker-Hannifin ceasing to occupy both of its lots, and using the driveway only
    "periodically ... to satisfy **remediation requirements**" on Lot 62366. It also says Steel
    Forming is not responsible for hazardous substances in the easement area as of that date. What
    is being remediated, and under what program, is `[open]`.
- **The plant's environmental record** (searched 2026-12-18 for that remediation; detail in
  `valor-logan-ave.parcels.yaml` `environmental_records`):
  - **BUSTR** (the State Fire Marshal's tank bureau) registers six underground-storage-tank
    facilities to COMMERCIAL INTERTECH at 1775 Logan (`data/documents/youngstown/bustr/`) `[verified]`:
    12 oil, heating-oil and gasoline tanks removed or closed in place in 1989-1990, one release
    per facility from that work, five closed No Further Action in 1992 and the sixth (heating oil)
    "file closed 2/25/1993". No case records an environmental covenant.
  - **RCRAInfo** lists the plant's hazardous-waste handler, OHD004168597 "PARKER HANNIFIN CORP GEAR
    PUMP DIVISION", **at 1911 Logan Ave**, the address Valor gives the project, mailing 1775 Logan
    `[verified]` as to the registry (read 2026-12-18). It shows no cleanup, permit or public
    document; the plant was a large quantity generator through 2000.
  - None of these names Lot 62366 or 38 Hubbard Road, and the tank cases closed more than a
    decade before the 2005 easement, so they do not say what its "remediation requirements" were.
    No hit in EPA FRS (no 38 Hubbard Road facility; no Superfund or brownfield program at the
    plant), Ohio EPA's VAP No Further Action list, or the Recorder's party index (no environmental
    covenant). Ohio EPA's eDocument Search failed on every query that day, so Ohio EPA's files are
    unsearched, not negative.
  - **First amendment 200500005191** (OR 5509/348) makes the 2001 front-driveway easement
    perpetual, because the Hubbard Road access roadway "shall not be constructed".
  - Both easement instruments are signed in counterparts by William Kowal (Steel Forming) and Lee C.
    Banks (Parker-Hannifin, Vice President and President, Hydraulics Group). Prepared by Baker &
    Hostetler.
  - In both easement instruments Steel Forming gives its own address as **1775 Logan Avenue**,
    while it owned Lot 14943. So the address does not by itself place the 2001 leased premises on
    Lot 14942 (the 2013 deed's address for that lot), as an earlier reading of this register
    suggested. Which lot the leased premises were on is `[open]`. None of the three names the lease.
- **Which parcel holds the leased warehouse, and who the lessor is, is `[open]`.** The record owners
  above are not established counterparties to Glorious Star's land use contract.
- **Zoning:** both address points lie in a Youngstown City **IG** district, labelled "Industrial
  Green" in the county layer (layer dated 2015-04-15) `[verified]`. Its permitted uses are in the
  City zoning code, not read here `[open]`.

## 2b — Glorious Star, LLC at the Ohio Secretary of State

Five filings, downloaded from `businesssearch.ohiosos.gov` on 2026-12-17 in a browser session (a
script gets HTTP 403; the route note is #1951), shelved with hashes in
`data/documents/sos/youngstown/filename-map.yaml`. Four are extracted to
`data/extracted/sos/youngstown/`; the 2023 bulk address change (DOC 202328403266) is recorded in the
filename-map only, with no extract. Each is `[verified]` as to what it says. Dates are read off each document's SOS certificate.

- **Formation:** Glorious Star, LLC is an Ohio domestic LLC, **registration 4862053**, whose Articles
  of Organization took effect **2022-05-02** `[verified]` (DOC 202212300322). Organizer **Ke Gao**,
  signed by DocuSign 2022-04-29; purpose "WHOLE SALE AND BUSINESS MANAGEMENT"; statutory agent
  Incorporating Services, Ltd., Hilliard `[verified]`. The agent's acceptance block on the same form
  reads "Statutory agent for GLORIOUS SKY, LLC" with "KE GAO" in its signature box, as filed. The
  registration number fills the blank the SEC equity agreement left.
- **2023-10-12:** Glorious Star is one of the entities on Incorporating Services' own bulk change of
  agent address, to Marion OH `[verified]` (DOC 202328403266). It says nothing else about the LLC.
- **2025-07-25 amendment:** removes member **Glorious Sky, LLC** (1052 Mahoning Ave NW, Warren OH) and
  adds member **Hashunion Inc.**, a Texas corporation in Houston; signed by Haibin Zeng, filed
  through a Houston accounting firm `[verified]` (DOC 202520504058). The attached form names the
  signer's entity as Hashunion Inc.; the SOS's typed rendering shows Glorious Sky LLC.
- **2025-09-24:** statutory agent changed to **Registered Agents Inc**, Canton OH `[verified]`
  (DOC 202526701982).
- **2025-10-24 amendment (4-hour expedite):** removes Hashunion Inc. and adds Glorious Sky, LLC back
  as a member; signed **Ke Gao** `[verified]` (DOC 202529704946).
- **What the filings do not show.** None gives an address on Logan Avenue, and none names Valor
  Energy. The last member the five filings record is **Glorious Sky, LLC**, while the closing 8-K
  says Valor bought 100% of Glorious Star from **Ke Gao**, an individual. The filings state no
  members of Glorious Sky, and no SOS filing after 2025-10-24 was among those downloaded. How the
  member of record relates to the 8-K's seller is `[open]`; that both carry the name Ke Gao is not
  evidence that they are the same interest.
- **Glorious Sky LLC's Ohio record is one filing** (the only one the portal lists, downloaded
  2026-12-18): a **Texas** LLC's registration as a foreign LLC in Ohio, effective **2023-12-20**,
  Ohio **registration 5155302**; statutory agent C T Corporation System, Columbus; signed for the LLC
  by Dennis B. Angers `[verified]` (DOC 202335403300). It states **no member, manager or address**.
- **Glorious Sky in Texas:** the Texas Comptroller's franchise-tax account status for **GLORIOUS SKY,
  LLC** (record as of 2026-12-18; captured by the requester, shelved under
  `data/documents/youngstown/tx-comptroller/`) shows `[verified]` as to that record:
  - formed in Texas, SOS registration effective **2021-10-22**, Texas SOS file 0804283341; right to
    transact business and SOS status both ACTIVE; registered agent Mosaic Paradigm Law Group PC,
    Houston;
  - **mailing address 1911 Logan Ave, Youngstown OH 44505**, the project address and the address the
    equity agreement gives for the transferor (§2);
  - its **2023 Public Information Report lists Ke Gao as President and as Director**, at a Houston
    address.
- **What that settles, and what it does not.**
  - A Texas Glorious Sky existed by 2021-10-22, before Glorious Star's 2022 Articles named "GLORIOUS
    SKY, LLC" in the agent's acceptance block `[verified]`. That the Articles meant this entity is
    `[inference]`.
  - The Ohio registration (5155302) and the Comptroller record agree on the name and Texas formation
    but share no number, so reading them as one entity is `[inference]`. The same holds for the
    Warren-address "Glorious Sky, LLC" in Glorious Star's amendments, which carries neither the
    Logan Avenue nor the Houston address.
  - The 8-K's seller, Glorious Star's 2022 organizer, and Glorious Sky's 2023 President and Director
    are each named Ke Gao, and Glorious Sky's mailing address is the project's. That they are one
    person who controls the member of record is a reasonable `[inference]`, not a finding: no record
    here ties the three by anything but the name and the address.
  - A PIR reports officers and managers, not owners. Who holds Glorious Sky's equity is `[open]`, and
    so is why the 8-K names an individual rather than Glorious Sky as the seller.

## 3 — Ark Data Centers, 1343 Belmont Avenue (existing colocation)

- An existing colocation facility at **1343 Belmont Ave**, operated by Ark (formerly Involta)
  `[reference]` (Baxtel). Trackers report Edgecity 1343 LLC bought the building in September 2024
  `[reference]`. It is an operating facility, not a proposal. Its size and power are `[open]`.

## 4 — City Council response

- After the Valor announcement, WFMJ reported Council weighing a moratorium; Ward 1 Councilman
  Julius Oliver supports one and Ward 4 Councilman Mike Ray called it "a priority" `[reference]`
  (WFMJ, 2026-11-17).
- A community town hall on data centers was **scheduled** for 2026-12-03 at the McGuffey Centre
  `[reference]` (WKBN, a pre-event announcement). That it took place, and what was said, is `[open]`:
  no post-event report was located.
- **Council's own record has no data-center legislation through 2026-12-02** `[verified]`, as a
  dated negative scoped to what the City posts. On 2026-12-18 all 36 agendas and minutes the City
  Clerk posts for 2026 (<https://youngstownohio.gov/city_council/2026>; 18 meetings, 2026-01-07 to
  2026-12-02) were searched for "data center", "moratorium", Valor, Glorious
  Star, Logan Avenue, zoning and computing (text layer; the two scanned 2026-05-20 files by OCR). None
  carries a data-center ordinance, moratorium, rezoning or resolution. The four post-announcement
  meetings are shelved in `data/documents/youngstown/council/`; the rest are hashed in its
  filename-map. This does not cover the 2026-12-16 meeting or the 2026-12-22 special meeting, which
  had nothing posted.
- **2026-10-21:** four requests to speak `[verified]`; the minutes do not record content. A
  WYTV/WKBN story that a pastor asked Council to consider a moratorium surfaced only in a search
  summary (both pages refused automated readers on 2026-12-18), so which meeting it was is `[open]`.
- **2026-11-17:** a special session (12:15 pm) took up no data-center item `[verified]`. The 2026
  calendar lists a regular meeting on 2026-11-18, for which nothing is posted; whether it was held
  is `[open]`.
- **2026-12-02:** the minutes record five requests to speak, read and filed, but not what was said.
  Council then went into executive session on "pending litigation" (6-1, Turner voting no), which the
  minutes do not name `[verified]`. That the speakers urged a pause rests only on a search summary
  of a page that could not be read `[open]`; the meeting video is the instrument for it.

## 5 — Context: Hubbard, Trumbull County ("Project Milo")

- **Project:** "Project Milo", on a ~169-acre site at the closed Deer Creek Golf Course
  `[reference]`. A tracker attributes it to **Crane Data Centers**; that is unconfirmed `[open]`. The
  mayor said in July 2026 that "the project is dead" `[reference]`.
- **NDA:** the mayor signed a nondisclosure agreement in 2024 `[reference]`. At Council on
  2026-06-01 the mayor said it was signed so that "a business in question" would share what the
  City's water and electric departments needed (Hubbard runs both utilities), with the law
  director's approval, after a first contact in December 2024; and that no proposal for Project Milo
  had been made `[verified]` (minutes, 2026-06-01). The minutes do not name the counterparty. Baxtel
  alone names Crane, the City and Lake to River as parties `[reference]`; the counterparty is
  `[open]` until the NDA is read. The City does not post it.
- **Moratorium:** **Ordinance 12-26** imposes "a 12-month moratorium … on the construction,
  placement or operation of a data center within the City of Hubbard", as an emergency measure. It
  was passed and approved on 2026-06-01, with the second and third readings suspended; both votes
  are recorded "Vote unanimous" `[verified]` (the signed record copy and the 2026-06-01 minutes). The
  ordinance does not define "data center". That it runs to about 2027-06-01 is `[inference]` from
  "12-month" and the emergency clause; it states no end date.
- **Ballot:** on 2026-07-20 the mayor reported that the Board of Elections had certified **612 valid
  signatures** on the data-center ban petitions, enough to qualify `[verified]` (minutes,
  2026-07-20). The citizen-initiative ordinance banning data centers inside city limits **passed** on
  2026-11-03: **2,653 approve (76.61%), 810 reject (23.39%)**, 3,463 total `[verified]` (Trumbull
  County BOE summary report marked "OFFICIAL RESULTS", generated 2026-11-18). The report does not say
  "certified"; whether these are the certified figures is `[open]`. The ban's own text, and the
  ordinance number it carries once in force, were not among the City's posted legislation on
  2026-12-18 `[open]`.
- **Basin:** `[open]`. Do not assume Hubbard drains to the Mahoning.

## Instruments to pull (priority order)

1. **Valor / 1911 Logan Ave:** Glorious Sky, LLC's **Texas SOS** filings (file 0804283341: the
   certificate of formation, which names its organizer and initial managers or members, and the PIRs
   themselves, from SOSDirect, a paid search) (§2b); any
   Glorious Star filing after 2025-10-24; the auditor property cards for parcels 628.00, 293.00 and 629.00 (§2a); the land use contract;
   the 2001 lease itself, which the 2026-12-18 party-name searches did not locate (further index
   searches, a party to it or litigation files) (§2a); the record behind the "remediation
   requirements" on Lot 62366 (38 Hubbard Road) that the 2005 easement names, which the 2026-12-18
   registry searches did not find (Ohio EPA eDocument Search once it works, or a records request
   to Ohio EPA's Northeast District and BUSTR) (§2a); and any Mahoning County building or City
   zoning
   permit, by records request. A permit is what would pin a `SiteFacility`; the SEC filings do not.
2. **Youngstown City Council after 2026-12-02:** the 2026-12-16 and 2026-12-22 agendas and minutes
   once posted, any 2026-11-18 record, and the 2026-12-02 meeting video for what the five speakers
   said. The posted 2026 record (§4) carries no data-center legislation.
3. **The WFMJ emails**, by R.C. 149.43 request to the City, if the station does not publish them.
4. **Ohio Edison's record of the 1775 Logan Ave service** (the interconnection and its capacity),
   which Valor's filings describe but no utility record yet confirms.
5. **Hubbard:** the 2024 NDA (a records request to the City; it is not posted), the text of the
   initiative ordinance and its number once in force, and the BOE's certification of the 2026-11-03
   result. Ordinance 12-26 (the moratorium) and the official results are shelved (§5).

## Sources

- Valor Energy SEC filings, shelved with hashes in `data/documents/youngstown/sec/filename-map.yaml`
  `[verified]` as to each filing (read 2026-12-17):
  - <https://www.sec.gov/Archives/edgar/data/1711012/000121390026111763/ea0309444-8k_valor.htm>
    (8-K, agreement) and its EX-10.1
  - <https://www.sec.gov/Archives/edgar/data/1711012/000121390026117528/ea0311302-8k_valor.htm>
    (8-K, Amendment No. 1) and its EX-10.1
  - <https://www.sec.gov/Archives/edgar/data/1711012/000121390026122707/ea0313058-8k_valor.htm>
    (8-K, closing) and its EX-2.1, EX-99.1, EX-99.2
  - <https://www.sec.gov/Archives/edgar/data/1711012/000121390026119867/ea0311209-10q_valor.htm>
    (10-Q, quarter ended 2026-09-30)
- Ohio Secretary of State filings for Glorious Star, LLC (registration 4862053), five documents
  shelved with hashes in `data/documents/sos/youngstown/filename-map.yaml` `[verified]` as to each
  filing (downloaded 2026-12-17 from <https://businesssearch.ohiosos.gov/>), and Glorious Sky LLC's
  foreign registration (registration 5155302), shelved alongside (downloaded 2026-12-18)
- Texas Comptroller of Public Accounts, franchise tax account status for GLORIOUS SKY, LLC (taxpayer
  32081578588), record as of 2026-12-18, shelved with its hash in
  `data/documents/youngstown/tx-comptroller/filename-map.yaml` `[verified]` as to that record
  (captured from <https://comptroller.texas.gov/>)
- <https://gisapp.mahoningcountyoh.gov/arcgis/rest/services> `[verified]` (Mahoning County GIS public
  parcel, address and zoning layers; queried 2026-12-17; see `valor-logan-ave.parcels.yaml`)
- <https://rep5laredo.fidlar.com/OHMahoning/AvaWeb/> `[verified]` as to each deed (Mahoning County
  Recorder public index and images; deeds 201300029057 and 201600026642, pulled 2026-12-18; see
  `data/documents/recorder/youngstown/filename-map.yaml`)
- <https://boe.co.trumbull.oh.gov/pdfs/Election%20Results%2011032026.pdf> `[verified]` (Trumbull
  County BOE, 2026-11-03 general election, official results; read 2026-12-17, shelved 2026-12-18 in
  `data/documents/youngstown/hubbard/`)
- City of Hubbard Ordinance 12-26 and the Council minutes of 2026-06-01 and 2026-07-20, from
  <https://cityofhubbard-oh.gov/city-council/>, shelved with hashes in
  `data/documents/youngstown/hubbard/filename-map.yaml` `[verified]` as to each (downloaded
  2026-12-18)
- <https://www.wfmj.com/news/watchdog-report/watchdog-report-email-records-show-youngstown-leaders-have-sought-major-data-center-for-past-year/article_de1c0d7e-977e-43ed-978f-2b3082ff30be.html>
  `[reference]`
- <https://www.wfmj.com/news/local-news/youngstown/youngstown-council-weighs-moratorium-after-data-center-announcement/article_c977831f-199c-4837-a343-59174a29427e.html>
  `[reference]`
- <https://www.wkbn.com/news/local-news/youngstown-news/valor-energy-closes-acquisition-speeding-data-center-growth-in-youngstown/amp/>
  `[reference]`
- <https://www.wkbn.com/news/local-news/youngstown-news/community-invited-to-attend-town-hall-to-discuss-data-centers/amp/>
  `[reference]`
- <https://baxtel.com/data-center/ark-youngstown> `[reference]`
- <https://morethanjustparks.com/data-center-tracker/1911-logan-avenue-computing-center-valor-energy-youngstown-oh--bf7d0480-d626-43a8-9e04-093a7af06eea>
  `[reference]`
- <https://baxtel.com/data-center/crane-hubbard-project-milo> `[reference]`
- <https://www.vindy.com/news/local-news/2026/06/hubbard-passes-data-center-moratorium/>
  `[reference]`
- <https://www.tribtoday.com/news/local-news/2026/06/hubbard-passes-1-year-data-center-halt/>
  `[reference]`
- <https://www.wkbn.com/news/local-news/hubbard-news/hubbard-residents-to-vote-yes-or-no-on-data-center-ban/amp/>
  `[reference]`
