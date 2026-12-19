# Tiffin / Seneca Co., OH — Data-Center Activity Register

Discover-and-pin register for the Tiffin watershed point (Sandusky River, mid-basin). Status **as of
2026-12-18** (#1287). Tags are BOSC evidentiary discipline: `[verified]` = cited primary/government
source, `[reference]` = secondary source or a party's own self-report (leads only, never a finding),
`[inference]` = arithmetic or pattern from cited inputs, `[open]` = not found in any public source
yet. Nothing here is fabricated; every figure is cited or marked `[open]`.

**No data-center project found in the City of Tiffin or Seneca County, Ohio.** The one instrument
is the City's own: a twelve-month moratorium resolution, read in the Council's minutes. The City
Administrator told Council on the record that no proposal exists.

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

- **Second reading, 2026-04-06** `[verified]`. The Council minutes record Resolution 2026-42,
  introduced by Kyle Daugherty and read for the second time: a temporary moratorium "on the
  establishment, conversion of other structures or buildings into a data center, including the
  development and construction of any building, structure, use or change of use that would allow
  data centers for a period of twelve months within the City of Tiffin and declaring an emergency"
  (Tiffin City Council minutes, 2026-04-06).
- **No proposal exists, per the administration** `[verified]` (same minutes). City Administrator
  Dutro told Council there are no proposals for data centers in Tiffin or Seneca County and that
  he is not aware of any company marketing Tiffin for one; that Council could lift the moratorium
  early; and that the administration would use the period to study zoning. The Law Director
  reported attending a data-center presentation at Bowling Green State University. This is the
  City's statement of what it knows, not proof that no party holds an option or a parcel.
- **Adoption, 2026-04-20, 6–0** `[reference]` `[open]`. Reported by TiffinOhio.net, Citizen Portal
  and a syndicated wire item; the 2026-04-20 minutes were not on the City's past-meetings page
  when read (2026-12-18), so the vote, the adopted text and the effective date are unread.
- **Expiry on or about 2027-04-20** `[inference]` — twelve months from the reported adoption, if
  the adopted text runs from passage. `[open]` until the resolution itself is read.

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

1. Resolution 2026-42 as adopted, and the 2026-04-20 Council minutes — the City links an "Approved
   Legislation" folder from its past-meetings page. Confirms the vote, the text and the expiry.
2. The 2026-04-06 Council minutes into the corpus (`data/documents/`, vaulted), so the `[verified]`
   entries above rest on a held copy rather than a URL. sha256 of the copy read:
   `92a7d2a63f7019de5af7130c8b252ac78b2b6021c78a44ff96dc0e48856ded52`.
3. Any 2027 Council action extending, lifting or replacing the moratorium with zoning text.
4. Ohio EPA permit and fact sheet for OH0052949 (receiving water, design flow, limits).
5. Seneca County commissioners' journal and the townships' trustees' minutes for a moratorium or
   an abatement; Seneca County Auditor parcel service for a later parcel pass.

## Sources

- Tiffin City Council minutes, 2026-04-06: <https://www.tiffinohio.gov/sites/default/files/docs/2026.04.06%20City%20Council%20Meeting%20Minutes.pdf> `[verified]`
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
