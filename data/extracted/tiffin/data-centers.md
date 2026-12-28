# Tiffin / Seneca Co., OH — Data-Center Activity Register

Discover-and-pin register for the Tiffin watershed point (Sandusky River, mid-basin). Status **as of
2026-12-19** (#1287). Tags are BOSC evidentiary discipline: `[verified]` = cited primary/government
source, `[reference]` = secondary source or a party's own self-report (leads only, never a finding),
`[inference]` = arithmetic or pattern from cited inputs, `[open]` = not found in any public source
yet. Nothing here is fabricated; every figure is cited or marked `[open]`.

**No data-center project found in the City of Tiffin or Seneca County, Ohio.** The one instrument
is the City's own: a twelve-month moratorium, Resolution 2026-42, adopted and effective 2026-04-20.
The City Administrator told Council on the record that no proposal exists. The resolution and the
minutes are held in the corpus (`data/documents/tiffin/council/`); the structured read is
`data/extracted/tiffin/council/2026-04-20-res-2026-42-data-center-moratorium.resolution.yaml`.

## Disambiguation guardrail — run first, always

- **Seneca County, Ohio (FIPS 39147)** is the scope `[verified]` (`data/sites.yaml`; Census place
  GEOID 3976778, Tiffin city). **Seneca County, New York** is excluded: it has its own, unrelated
  data-center record (a Town of Tyre moratorium and county supervisors' hearings, fingerlakes1.com),
  and a search for "Seneca County data center" returns it first.
- **The City of Tiffin ≠ the Tiffin River.** The river is a Maumee-basin tributary in Williams,
  Fulton and Defiance counties (Bryan's subbasin, `data/extracted/bryan/`); nothing on it is in
  scope here. This site's water is the **Sandusky River** (HUC-8 04100011) `[verified]`.
- **Fostoria** straddles Seneca, Hancock and Wood counties. A Fostoria item belongs here only when
  its parcel is in Seneca County.
- **Findlay** (Hancock County) adopted its own moratorium the same week and is reported in the
  same press items; it is its own site (`data/extracted/findlay/`).

## The moratorium — City of Tiffin Resolution 2026-42

- **Introduced 2026-03-16 by Kyle Daugherty** `[verified]` (the resolution, p. 0, handwritten date).
- **Second reading, 2026-04-06** `[verified]`. The Council minutes record Resolution 2026-42,
  introduced by Kyle Daugherty and read for the second time: a temporary moratorium "on the
  establishment, conversion of other structures or buildings into a data center, including the
  development and construction of any building, structure, use or change of use that would allow
  data centers for a period of twelve months within the City of Tiffin and declaring an emergency"
  (Tiffin City Council minutes, 2026-04-06, p. 1).
- **No proposal exists, per the administration** `[verified]` (same minutes). City Administrator
  Dutro told Council there are no proposals for data centers in Tiffin or Seneca County and that
  he is not aware of any company marketing Tiffin for one; that Council could lift the moratorium
  early; and that the administration would use the period to study zoning. The Law Director
  reported attending a data-center presentation at Bowling Green State University. One resident
  said he had heard a data center was planned for Tiffin; nothing in the record names a project
  behind that. This is the City's statement of what it knows, not proof that no party holds an
  option or a parcel.
- **Adopted 2026-04-20, approved by the Mayor and effective the same day** `[verified]`. The
  signed resolution's authentication reads that it "received the necessary affirmative votes
  required for adoption on Apr. 20, 2026", signed by the President of Council and the Clerk;
  Mayor Wilkinson approved it 4/20/2026; "Effective date: 4-20-2026". It is an emergency measure
  under Tiffin Charter §4.07(A), in immediate effect (Sec. 7).
- **Vote 6–0** `[reference]`. Reported by TiffinOhio.net, Citizen Portal and a syndicated wire
  item. The resolution records no tally, and the 2026-04-20 minutes are still not posted
  (2026-12-19). The 2026-05-04 minutes, which should have approved them, print that the "May 4,
  2026" minutes were approved: the City's error, kept as printed.
- **Scope** `[verified]` (Sec. 1). It bars the submission, consideration and approval of any
  permit, licence, use, variance or development plan that would allow a data center in the City.
  It covers six named kinds of data center, a catch-all with a 5,000 sq ft figure, and accessory
  uses on the same site: utilities, external mechanical equipment, **water towers** and security
  facilities. Whether the 5,000 sq ft figure limits every kind or only the catch-all is `[open]`.
  Sec. 3 tolls all deadlines, so no application can be deemed approved by delay. It has no water
  limb and reaches nothing outside the city limits.
- **Expiry on or about 2027-04-20** `[inference]`, twelve months from the `[verified]` effective
  date (Sec. 2). Council may extend it by majority vote or lift it early. No resolution through
  Res. 2026-58 (adopted 2026-12-07) does either `[verified]`; all fifteen later resolutions are
  held and none mentions data centers. Whether an ordinance does is `[open]`: the 2026 ordinances
  are unread.

## Site context for a future filing

- **Electric: AEP Ohio (Ohio Power Co., EIA-861 #14006)** `[verified]` — the City's utilities page
  names AEP as the electric utility and NOPEC separately as the aggregation supplier; EIA-861
  (2024) lists Ohio Power in Seneca County's service territory, alongside Ohio Edison, Toledo
  Edison and three cooperatives elsewhere in the county. A site outside the city may sit in
  another territory.
- **Transmission** `[reference]` — AEP Transmission's Republic–Tiffin Area Improvements Project
  (about 8 miles of 69-kV line, Republic Substation to Tiffin Substation, construction in 2026) is
  described by AEP as a reliability project. No customer or load growth is named, and no OPSB case
  number is stated on the project page `[open]`.
- **Water: Aqua (investor-owned); sewer: City of Tiffin** `[verified]` (City utilities page). The
  split matters: a large water user contracts with a private utility, and its discharge goes to a
  municipal plant.
- **Tiffin Water Pollution Control Center, NPDES OH0052949, 4.0 MGD design flow** `[reference]`
  (EPA ECHO, `data/reference/echo/sandusky-wwtp.potw.yaml`). ECHO carries no receiving water for
  it; the permit and fact sheet are unread `[open]`.
- **Gage: USGS 04197137 Sandusky River at Tiffin** `[verified]` — drainage area 966 mi², regulated,
  discharge record from 2009-10-01. USGS publishes a **7Q10 of 22.5 ft³/s** there `[reference]`
  (SIR 2024-5075 appendix 1, table 1.1, water years 2010–2020 — eleven years, on a regulated
  gage; `data/reference/usgs/low-flow/sir20245075_app1_table1.1.csv`).
  `data/reference/hydrology/mainstem-gages.yaml` carries it as a cross-check gage, not a
  screening denominator, and no dilution ratio is stated for the plant: its receiving water is
  not yet read from the permit `[open]`.

## Pending confirmation

- **County-level posture** `[reference]`. TiffinOhio.net reports a Seneca County commissioner
  candidate opposing data centers and the incumbent taking no stated position. No county
  resolution, zoning action or abatement is known `[open]`; the commissioners' journal is unread.
- **Township moratoria** `[open]`. No Seneca County township resolution was found in this pass;
  none was searched for body by body.
- **HB 646 (Data Center Study Commission)** `[reference]` — sponsored by the representative whose
  district covers Seneca and Sandusky counties. State context, not a Tiffin instrument.

## Instruments to pull (priority order)

1. The 2026-04-20 Council minutes, for the vote. Still not posted on 2026-12-19 (the page links
   meetings through 2026-11-16; eight likely file names return 404), so this is now a records
   request to the Clerk of Council. Journal pages 4443–4450 sit between the 2026-04-06 and
   2026-05-04 minutes.
2. The 2026 ordinances in the City's "Approved Legislation" Drive folder, for an extension, lift or
   zoning replacement made by ordinance. Due before 2027-04-20. The resolutions are done: Res.
   2026-43 through 2026-58 are held and none touches the moratorium.
3. Res. 2026-56, absent from the Drive folder, and any 2027 Council action extending, lifting or
   replacing the moratorium.
4. Ohio EPA permit and fact sheet for OH0052949 (receiving water, design flow, limits).
5. Seneca County commissioners' journal and the townships' trustees' minutes for a moratorium or
   an abatement; Seneca County Auditor parcel service for a later parcel pass.

## Sources

- City of Tiffin Resolution 2026-42, as adopted and signed: `data/documents/tiffin/council/Res. 2026-42.pdf` (City "Approved Legislation" Drive folder) `[verified]`
- Tiffin City Council minutes, 2026-04-06: `data/documents/tiffin/council/2026.04.06 City Council Meeting Minutes.pdf` (<https://www.tiffinohio.gov/sites/default/files/docs/2026.04.06%20City%20Council%20Meeting%20Minutes.pdf>) `[verified]`
- Tiffin City Council minutes, 2026-05-04: `data/documents/tiffin/council/2026.05.04 - City Council Meeting Minutes.pdf` `[verified]`
- City of Tiffin Res. 2026-43 through 2026-58 (no 56), as adopted: `data/documents/tiffin/council/Res. 2026-4*.pdf`, `Res. 2026-5*.pdf` (custody in `filename-map.yaml`) `[verified]`
- City of Tiffin, past meetings (read 2026-12-18): <https://www.tiffinohio.gov/departments/city-council/past-meetings> `[verified]`
- City of Tiffin, utilities (read 2026-12-18): <https://www.tiffinohio.gov/residents/utilities> `[verified]`
- EIA-861 (2024), Service Territory file — Seneca County, OH rows `[verified]`
- USGS NWIS 04197137, Sandusky River at Tiffin OH `[verified]`
- TiffinOhio.net, adoption report: <https://tiffinohio.net/posts/tiffin-city-council-approves-12-month-data-center-moratorium/> `[reference]`
- Citizen Portal, enactment summary: <https://citizenportal.ai/articles/10603552/Ohio/Seneca-County/Tiffin/Tiffin-City-Council/Tiffin-council-enacts-12month-moratorium-on-datacenter-development> `[reference]`
- Yahoo News (syndicated), Findlay and Tiffin moratoriums: <https://www.yahoo.com/news/articles/findlay-tiffin-pass-12-month-221406735.html> `[reference]`
- TiffinOhio.net, commissioner race: <https://tiffinohio.net/posts/ziegler-rejects-data-centers-frankart-avoids-stance/> `[reference]`
- AEP Transmission, Republic–Tiffin Area Improvements Project: <https://aeptransmission.com/Ohio/Republic-Tiffin/> `[reference]`
- OSU Extension Seneca County, HB 646 summary: <https://u.osu.edu/senecacountyanr/2026/01/15/bill-proposes-a-data-center-study-commission-for-ohio/> `[reference]`
