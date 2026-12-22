# Wapakoneta / Auglaize Co., OH — Data-Center Activity Register

Discover-and-pin register for the Wapakoneta watershed point (upper Auglaize River → **Maumee** at
Defiance → Lake Erie). Status **as of 2026-11-03; CTS's November appearances and Duos's Q3 2026 10-Q added 2026-11-17; the 11-16 and December Council minutes added 2026-12-18; the developer's own site, projectapollo.co, and its three webinars added 2026-12-19; Duos's November 8-K exhibits, the December press, the sales-tax passage read from the audio, and a pass over the public sources added 2026-12-20** (#2184). Tags are BOSC evidentiary discipline:
`[verified]` = cited primary/government source, `[reference]` = secondary source or a party's own
self-report (leads only, never a finding), `[inference]` = arithmetic or pattern from cited inputs,
`[open]` = not found in any public source yet. This records the public record as of the date above
and the primary instruments to *pull*. The sources filed so far are under
`data/documents/wapakoneta/`; the rest are cited by URL. Nothing here is fabricated; every figure
is cited or marked `[open]`.

**The finding is a proposal with no instrument behind it.** One developer has asked about one site.
By the City's own account, nothing is negotiated, approved, committed, or filed. Wapakoneta's
`SiteProfile` therefore carries `facilities=()`, and the `facility` readiness domain stays
**locked**. The one instrument that exists is the City's own: in 2024 it legislated conditional-use
review for this class of use **before** any developer asked.

## Disambiguation guardrail — run first, always

- **"CTS" is not QTS.** QTS (Quality Technology Services) is the Van Wert Mega Site operator
  (`data/extracted/van-wert/`). The 2026-10-12 sweep found no web footprint for **Colocation
  Technology Services LLC**. On 2026-10-18 one turned up: **colotech.co**, a site whose footer reads
  "© 2026 Colocation Technology Services LLC" and whose privacy notice calls the company "CTS"
  (captured under `data/documents/wapakoneta/reference/`). Everything on it is the company's
  self-description `[reference]`: a "300+ MWs Development Pipeline", "6 DATA CAMPUSES Delivered",
  "up to 600kW per rack", "zero-water-waste" economizer designs, and a map of "five project states"
  that names only South Carolina. It names no Ohio project, no address and no officer, so that it
  is the company that approached WAEDC rests on the name alone `[inference]`. The Ohio SOS
  business search still answers a scripted client with a JavaScript "security check" (2026-10-18),
  which this repo does not get around; the record needs a browser. **Never resolve "CTS" by
  acronym**: the entity's formation, agent and principals stay `[open]` until the SOS record is
  pulled.
- **Auglaize County, Ohio (FIPS 39011)** is the scope. St. Marys is in the same county, and its
  moratorium (§3) is context, not an entry.
- **The Auglaize River is shared with Lima.** Wapakoneta sits on the upper Auglaize, upstream of the
  Ottawa River confluence. Lima's reservoirs refill from the Auglaize, gauged downstream at Fort
  Jennings (`SiteProfile.supply_gage_primary`, Lima). A shared river is a **hydrologic** relation,
  not an evidentiary link between the two sites' land or actors. Do not bridge the Lima/Allen
  County land-assembly graph onto Auglaize.

## 1 — Colocation Technology Services (CTS) / West Central Ohio Industrial Center

### 1.1 — What the City said

Source: City of Wapakoneta, "City Administration" statement, Facebook,
<https://www.facebook.com/cityofwapakoneta/posts/pfbid0uaLu5N75YRUZjhXZ1rGwkqYX7FL1fTTaB69UKmz2kZ8JJR1v3PoqZ4aNnuPaiyCCl>.
**The exact post date is `[open]`; the post was up by 2026-10-12.** Facebook serves no dated page to a
script, and the Wayback Machine has no snapshot of the post. The text in hand is a paste supplied
2026-10-12 (§Appendix). WLIO reprinted the statement in full on 2026-10-14, and that page is archived,
so the wording has an independent dated copy (§Update 2026-12-22). It is a republication, not a
capture of the post, so *that the City said these things* is `[reference]` until the post itself is
captured. Everything the City relays from CTS remains CTS's self-report, so it is `[reference]` too.

- **Status, as the City states it.** "The City has not entered into negotiations with the developer,
  Colocation Technology Services (CTS), approved any part of the project, or made any commitments to
  the development. CTS has also not submitted requests for annexation, conditional use approval, or
  other project-related approvals." The City has been aware of the project "for a few months."
- **The intermediary is WAEDC.** The Wapakoneta Area Economic Development Council is "a separate
  entity from the city." CTS approached WAEDC "about the possibility of developing a smaller sized
  data center in the industrial park."
- **Power: 50 MW `[reference]`.**
  - The City "requested an initial feasibility study with American Electric Power (AEP)." Its
    results "indicated that the facility could be served without improvements to AEP's existing
    infrastructure."
  - The facility would take "a new connection directly to an AEP electric line rather than supplying
    power through the City's existing electric distribution system."
  - CTS "would also be considered a Delivery Service Customer", buying "through separate contracts
    with American Municipal Power (AMP)". That class applies to "demands exceeding 10 megawatts."
  - The feasibility study itself is **not in hand** `[open]`.
- **Water: closed-loop cooling `[reference]`.** CTS indicated "approximately 5,000 to 10,000 gallons
  per day." Water from the cooling system "would not be discharged into the City's sewer system but
  would instead be periodically removed and properly disposed of off-site." Wastewater would
  "primarily come from normal restroom use."
- **Noise `[reference]`.** CTS estimates "approximately 60 decibels at their property edge."
- **Next step.** "In the coming weeks, CTS will be holding informational meetings, open to the
  public, prior to submitting any development requests to the City." Dates and venues are `[open]`.

### 1.2 — What the press reported, and where it differs

Source: Bob Neelski, "A Data Center In Wapakoneta?", *Wapakoneta Daily News*, 2026-10-08
<https://www.wapakdailynews.com/news/a-data-center-in-wapakoneta/article_30fa606e-99e6-4ea4-83e1-f45c0beaf5d8.html>
`[reference]`. The story reports WAEDC Executive Director **Josh Bloomfield**'s briefing to City
Council. That briefing was the **2026-10-05** Council meeting `[verified]` (§1.2a).

- **Site.** "a 30 acre 50 megawatt data center at the **West Central Ohio Industrial Center**." The
  City's post says only "the industrial park"; the press supplies the name.
  - WCOIC is at I-75 × US-33, inside city limits, and SiteOhio-authenticated per WAEDC's own site
    (<https://whywapakoneta.com/west-central-ohio-industrial-center>).
  - **Which parcel(s) the "30 acre" site is remains `[open]`.** The platted park and its zoning, as
    the City's published GIS layer shows them, are in §2.
- **Expansion.** "with the potential to eventually expand to **70 acres and 200 megawatts**." **This
  is not in the City's post**, which describes only the 50 MW first phase as "a smaller sized data
  center." The two are not in conflict. The 200 MW figure is an unfiled, secondhand ceiling, and it
  is the one that would matter to a grid or water screen.
- **Timeline.** Initial contact came "about 9 months ago" (≈ January 2026, `[inference]` from the
  article date). A "due diligence and feasibility period over the next 6 weeks" follows. If the
  project is viable, CTS "would seek a conditional use approval."
- **Economics `[reference]`.**
  - Jobs: 25 full-time jobs, about 25 vendors, and 200+ construction jobs over 12–18 months.
  - Tax: "$4+ million" a year in kWh tax and local taxes.
  - **No abatements requested.**
- **Instruments.** "No development agreements have been executed, no guarantees … no non-disclosure
  agreement."

### 1.2a — What the Council minutes record

Source: City Council minutes, 2026-10-05, p. 1 (`data/documents/wapakoneta/governance/10-5-2026-Minutes.pdf`;
image-only, read by OCR and checked against the rendered page). *That Bloomfield said these things to
Council* is `[verified]`. What he relays about the project is the developer's account, so it is
`[reference]`.

- **The announcement.** Bloomfield addressed Council "to announce the potential for a 30-acre, 50
  megawatt data center project within the West Central Ohio Industrial Center." **The minutes do not
  name the company.** That this is CTS rests on the City's post and the WDN story, which do.
- **Stage.** "due diligence and feasibility stage, with examination of the viability of electrical
  and utility needs for the site." Before a formal request, "the company involved will conduct a
  press release to the public, as well as provide a project-specific web page and webinars." He added
  that "the informational website should go live sometime this week." Whether colotech.co (see the
  guardrail) is that website is `[inference]`: it carries no Wapakoneta content.
- **Cooling.** "a closed-loop, oil-cooled system, which will limit its water and wastewater needs."
  **"Oil-cooled" is not in the City's post or the WDN story.** It reads as dielectric (immersion)
  cooling `[inference]`, which would make a 5,000–10,000 GPD demand plausible and the hauled
  "cooling water" of the City's post a different stream from the coolant. Neither is established.
- **No asks.** "The company has not requested tax abatements, extension of additional utilities to the
  site or the building of additional roadways."
- **Jobs and investment.** "25 permanent full-time positions plus 25 jobs from outside employers and
  200 construction workers", and "an estimated 500 million dollar investment". The **$500 million**
  figure is not in the WDN story, which gives "$4+ million" a year in taxes instead.
- **Expansion.** Asked by Mrs. Muhlenkamp, Bloomfield said "the company would ideally like to expand
  to a total of 70-acres and 200 megawatts if possible." Asked by Mr. Greve how the City can limit
  it, he "encouraged Council to codify these details if the project moves forward, noting that the
  conditional use parameters within the zoning code does provide additional protections."
- **Timeline.** "6 weeks of community engagement followed by a conditional use request to City
  Council, then potential to break ground in Spring of 2027 with a 12 month construction timeline."
  - **The forum is misstated.** Under §1282.04 and §1252.07 the conditional use is decided by the
    **Planning Commission**, not City Council (§2) `[verified]` as to the code. Whether Council has any
    role (an appeal, a development agreement, the "codify" route) is `[inference]`.
  - WDN gives construction as 12–18 months; the minutes say 12.
- **Council's response.** Ms. Behr, Mr. Dunlap and Mr. Greve "recommended that the developers conduct
  town hall style meetings for public input." No motion was made.

**Two earlier 2026 executive sessions** invited Bloomfield (the 2024–2025 ones are in §1.7). Neither names its subject, so **whether either
concerned CTS is `[open]`**:

- **2026-06-15** (p. 4): 9:10–9:56 pm, for pending or imminent litigation **and** "confidential
  information related to the marketing plans, specific business strategy, production techniques, trade
  secrets, or personal financial statements of an applicant for economic development assistance";
  6–0 `[verified]`. The WDN story says CTS asked for no abatement, so "an applicant for economic
  development assistance" need not be CTS. Another economic-development item was live in
  the same period: a development agreement with Elfie Properties LLC (Ord. 2026-50R, adopted on third
  reading 2026-10-05).
- **2026-09-08** (p. 4): 8:27–9:23 pm, "to discuss confidential information regarding economic
  development", inviting Bloomfield and City Administration; 7–0 `[verified]`.

### 1.3 — The capacity gap

- JobsOhio's site listing gives WCOIC "excess electric capacity of **5 MW** with a dual feed from
  dual substations." It also lists water at 1.5 MGD and sewer at 1.2 MGD
  (<https://jobsohio.com/available-sites/west-central-ohio-industrial-center>) `[reference]`.
- The 50 MW ask is ten times that, and the 200 MW ceiling is forty times. **`[inference]`** This is
  consistent with the City's account that the load bypasses the park's city-fed distribution
  entirely, through a direct AEP-line tap.
- The listing's vintage is `[open]`. So is who owns the line that crosses or abuts WCOIC.

### 1.4 — Water / hydrology hook

- **Max withdrawal:** not disclosed `[open]`.
- **Stated water demand:** 5,000–10,000 GPD, CTS's self-report via the City `[reference]`. The
  City's words are "requiring approximately 5,000 to 10,000 gallons per day". That figure is a
  demand on the City system, not a consumption figure.
  - At the 4× scale-up to 200 MW `[inference]`, demand would be ~20,000–40,000 GPD if it scaled
    linearly with load. That linear scaling is not a claim anyone has made.
  - It is an order of magnitude a closed-loop design makes plausible. It is not demonstrated.
- **Net consumption:** `[open]`. Part of the demand leaves as hauled cooling water rather than as
  evaporation. The split between the two is undisclosed, and so is the hauled volume and where it
  goes. Until both are known, no consumptive figure can be derived from the demand figure.
- **Water source:** the City system. That system is **groundwater**: "ancient Teays River Valley
  Aquifer … nine deep wells, located in two well fields." Ohio EPA rates the source "high
  susceptibility." Source: City of Wapakoneta 2025 Consumer Confidence Report
  (<https://files-backend.assets.thrillshare.com/documents/asset/uploaded_file/5500/Cow/9b742bf8-0c2b-4605-9be3-438522796072/Revised-FINAL-2025-CCR-Text---For-2026-Year.pdf>)
  `[verified]`.
  - There is no river intake, so a 7Q10 abstraction ratio does not apply to *supply*.
  - The City says its plant "currently treats more than a million gallons daily" `[reference]`.
- **Wastewater:** restroom sanitary to the City WRF `[reference]`. Cooling blowdown is **hauled
  off-site**, destination `[open]`.
  - That disposal path is the instrument to find. A hauled waste stream lands at *someone's* permit,
    whether a POTW receiving trucked waste or an industrial treater.
- **Stormwater:** `[open]`. No NPDES construction stormwater (OHC) coverage can exist before a
  project does.

### 1.5 — Hydrology screen

- **Receiving water for the city WRF:** the Auglaize River at **River Mile 84.9**.
  - Source: Ohio EPA, *Fact Sheet for NPDES Permit Renewal, Wapakoneta WRF, 2024*, permit
    **2PD00019** / NPDES **OH0027952** (p. 7)
    (<https://dam.assets.ohio.gov/image/upload/epa.ohio.gov/Portals/35/permits/doc/2PD00019.fs.pdf>)
    `[verified]`.
  - Instream design flows (Table 14, StreamStats basis): **7Q10 2.29 cfs**, 1Q10 1.49 cfs, summer
    30Q10 3.51 cfs. The StreamStats figure is reduced by its standard error from a 110 mi² drainage
    area.
  - The plant is expanding to an **average daily design flow of 6.0 MGD** with flow augmentation.
    This follows Director's Final Findings and Orders (DFFOs) over the effluent's toxicity from total
    filterable residue `[verified]`.
- **The WLA already carries the expansion.** The Maumee nutrient TMDL raised Wapakoneta WWTP's WLA
  design flow **4.0 → 6.0 MGD** (Group GP2), per
  `data/reference/hydrology/maumee-tmdl-responsiveness.yaml` `[verified]`.
- **Effluent-dominated `[inference]`.** 6.0 MGD ≈ 9.3 cfs against a 2.29 cfs 7Q10. At design flow
  in a 7Q10 week, the reach below RM 84.9 would be roughly **80% effluent**.
- **Restroom flow is immaterial to that ratio.** The CTS ask adds only restroom sanitary to it, and
  routes cooling water elsewhere by its own account `[reference]`.
- **Lima drinks downstream of this outfall `[verified]` as to the flow path.** Lima's Auglaize River
  pump stations (L107 "Auglaize Pump St." and L111 "Auglaize River St #2", 40°43'45"N 84°18'01"W)
  are in the City of Lima's own 2022 NPDES renewal application
  (`data/extracted/legal/prr-mandamus/prr-production-2026-08-lima/lima-wwtp-npdes-renewal-application-2022.application.yaml`).
  ODNR's withdrawal registry puts reg. 01320 "LIMA CITY PWS-AUGLAIZE" (2 intakes, 161 MGD capacity)
  at the same point (`data/reference/ohio-water-withdrawal/allen.yaml`). The WRF outfall is at
  40.5702, -84.2107 (`data/extracted/oepa/wapakoneta/2PD00019.npdes.yaml`). Both points snap to NHDPlus
  flowlines (outfall COMID 15652927, intake COMID 15652553), and the USGS NLDI downstream-mainstem
  trace from the outfall reaches the intake's flowline within 30–35 km of channel (queried
  2026-10-18; the bracket is NLDI's distance argument, not a river-mile figure).
  - So the Wapakoneta WRF's effluent, and whatever TDS it carries under the DFFO relief, is in the
    river Lima pumps to fill Bresler and Williams `[inference]`. How much depends on when Lima pumps,
    which is a refill-season, higher-flow question, not the 7Q10 one above `[open]`.
  - This is the **hydrologic** relation the guardrail allows. It does not tie the two sites' actors
    or land together.
- **Gage:** 04186500 Auglaize River near Fort Jennings (DA 332 mi²), downstream, above the Ottawa
  confluence. It is live per USGS IV, checked 2026-10-12. The at-Wapakoneta gage 04185800
  (DA 103 mi²) serves no series.

### 1.6 — Regulatory record (status as of 2026-10-18)

| Instrument | Status |
|---|---|
| Conditional-use application (§1282.04, M-3) | **Not filed**, per the City's statement (§1.1) |
| Annexation petition | **Not filed**, per City |
| Development agreement / NDA | **None executed**, per WDN `[reference]` |
| Council briefing | 2026-10-05, minutes `[verified]` (§1.2a); company not named |
| Ohio SOS: Colocation Technology Services LLC | `[open]`; registry behind a browser check (2026-10-18) |
| AEP feasibility study | Exists per City; not in hand `[open]` |
| PJM large-load / interconnection request | Not searched `[open]` |
| Ohio EPA air PTI (emergency generators) | None expected pre-application; not searched `[open]` |
| Ohio EPA NPDES (stormwater / industrial) | None; not searched `[open]` |
| AMP delivery-service contract | `[open]` |

### 1.7 — The City's people on WAEDC's board (status as of 2026-11-03)

WAEDC, the intermediary CTS approached (§1.1), is a private non-profit (EIN 34-1556135), not a
City body. Three City officials appear as directors on WAEDC's own returns: the Mayor, the Council
President, and Councilman Sheipline, who also holds Council's WAEDC representative seat. Each is
`[verified]` as to what the return reports. Each reaches WAEDC by a different route. This section
records which; it does not say any of them acted improperly. Whether any seat creates a conflict
on a CTS vote is a legal question nobody has asked yet `[open]`.

**What the returns are.** WAEDC's Form 990-EZ returns for the ten tax years ending 2016-09-30 to
2025-09-30 are held under `data/documents/wapakoneta/irs/`. They are the IRS's own TEOS copies,
which are image-only, so each officer list was read from the rendered page. The e-file XML for
the last three agrees with them name for name. Form 990-EZ's instructions have a return list
everyone who held the role at any time during the year, so a return dates a seat to a fiscal year
(October to September), not to a day.
No return marks any seat ex officio or as a City designation, and every director is shown at
1 hour a week and $0 `[verified]` as to the returns.

- **Councilman John Sheipline: Council's designated WAEDC representative, and a listed director.**
  - 2024-01-02 organizational meeting, p. 2: the "2024 Wapakoneta City Committees" table names
    John Sheipline as "WAEDC Rep" (and Terry Campbell as "CIC Rep"); approved Dunlap / Greve, 7–0
    `[verified]` (`governance/01-02-2024-Minutes.pdf`; column order checked on the rendered page).
  - So Sheipline held that seat when he seconded **Ord. 2024-46** (§2), adopted 7–0 on 2024-11-18
    `[verified]`.
  - 2025-12-15, pp. 2–3: re-appointed "WAEDC / John Sheipline - council rep" **and** "Community
    Improvement Corporation / John Sheipline - council rep", on his own motion (Sheipline /
    Miller) `[verified]` (`governance/12-15-2025-Minutes.pdf`). The minutes record that vote as
    "7 yeas, 0 nays" while p. 1 lists six members present (Greve absent) and every other vote that
    night is 6–0. Which count is right is `[open]`.
  - WAEDC's returns list "John Sheipline / Director" for the years ending 2024-09-30 and
    2025-09-30, and not for the year ending 2023-09-30 or any earlier return held `[verified]` as
    to the returns (`irs/341556135_202409_990EO_2025032723266748.pdf` p. 6;
    `irs/341556135_202509_990EO_2026032424029331.pdf` p. 6). So WAEDC itself reported Council's
    rep as a director. The FY2025 return covers 2024-11-18, the night he seconded Ord. 2024-46. It
    does not date his seat within that year.
  - WAEDC's board page (captured 2026-11-03) does **not** list him. The page carries no as-of
    date. Whether he left the board after 2025-09-30, despite the 2025-12-15 re-appointment, or
    the page is wrong is `[open]` until the FY2026 return or item 7 of the City request answers it.
- **Mayor Dan Lee: a WAEDC director, by a route not on Council's slate.**
  - WAEDC's returns list "Dan Lee / Director" for the years ending 2024-09-30 and 2025-09-30
    `[verified]` as to the returns (p. 6 of each). He is on no earlier return held. The board page
    lists "Dan Lee / Mayor of Wapakoneta, Ohio" `[reference]`
    (`reference/whywapakoneta.com-waedc-board.html`). The returns give his title as Director only.
  - His own reports to Council list WAEDC meetings: "Waedc 2.7" (2024-02-19, p. 3), "8.7 Waedc
    Board" (2024-08-19, p. 2), "Attended WAEDC board meeting" (2025-08-18, p. 2) and "Dec 3 Wedac
    Annual Meeting" (2025-12-15, p. 3) `[verified]` as the Mayor's own statements.
  - Council's appointment slates do not name the Mayor, so the seat is not a Council appointment
    `[inference]`. Whether WAEDC's code of regulations gives the Mayor an ex officio seat is
    `[open]`.
- **Council President Chad Doll: a WAEDC director for at least ten years, apparently in his own
  name.**
  - Every return held lists "Chad Doll / Director", from the year ending 2016-09-30 (p. 7) through
    the year ending 2025-09-30 (p. 6) `[verified]` as to the returns. Returns before FY2016 are not
    held, so whether his seat predates that is `[open]`. When he became Council President is not
    in the minutes read, so whether his seat predates the presidency, too, is `[open]`.
  - The board page lists him as a St. Marys Memorial High School teacher. Its bio names his
    Council committees but not the office of Council President `[reference]`.
  - He is on no Council appointment slate read so far `[inference]`.
  - Doll presides; the minutes record seven members voting and him among none of them
    `[verified]` for the minutes read. That he votes only to break a tie is `[inference]` from
    that pattern, not from the charter.
- **The tip (2026-11-02).** A resident reported that "the mayor and the council president" sit on
  WAEDC's board, which WAEDC's own returns bear out for both `[verified]` as to the returns, and
  that the Mayor did not acknowledge a speaker on data centers at the 2026-11-02 meeting. That
  second claim is `[open]`. The minutes, now read, record the speaker heard twice and answered, and
  no exchange with the Mayor either way (§Update 2026-12-20 (public checks)).

**Council's executive sessions with WAEDC.** Five more sessions inviting Bloomfield are in the
2024–2025 minutes, in addition to the 2024-10-21 session (§2) and the two 2026 sessions (§1.2a). None
minutes its subject, so whether any concerned CTS or data centers is `[open]`:

- **2024-02-19** (p. 4): 8:02–8:37 pm, "for the purposes of economic development", inviting City
  Administration and Bloomfield; 7–0 `[verified]`.
- **2024-07-15** (p. 3): from 8:16 pm, economic development (Bloomfield) and negotiations with
  public employees; 7–0, President Pro Tem Miller presiding `[verified]`.
- **2025-02-03** (p. 4): 8:03–9:00 pm, "confidential matters related to economic development";
  in 6–0, out 5–0 `[verified]`.
- **2025-05-05** (p. 4): 8:30–9:23 pm, "confidential items concerning economic development"; 7–0
  `[verified]`.
- **2025-11-17** (p. 2): 7:58–8:38 pm, "confidential information regarding economic development";
  7–0; Mayor Lee absent `[verified]`.

CTS's first contact came "about 9 months" before 2026-10-08 (§1.2), so the 2025 sessions predate it
on the press's account `[inference]`; the 2025-11-17 session is the nearest to it.

### 1.8 — Who funds WAEDC (status as of 2026-11-03)

WAEDC's returns do not answer whether it is mostly publicly funded. A 501(c)(6) filing Form 990-EZ
reports contributions as one line, with no split between government grants and private gifts. It
files no Schedule A, and Schedule B (contributor names) is not part of the public copy `[verified]`
as to the returns. The City's own minutes partly fill that gap.

**What WAEDC reported** (e-file XML, `data/documents/wapakoneta/irs/`) `[verified]` as to the returns:

| Fiscal year (Oct–Sep) | Contributions | Membership dues | Program service | Total revenue |
|---|---|---|---|---|
| ending 2023-09-30 | $91,750 | $60,475 | $2,270 | $154,654 |
| ending 2024-09-30 | $91,750 | $51,725 | $3,360 | $147,804 |
| ending 2025-09-30 | $91,750 | $51,725 | $3,180 | $154,195 |

**What the City committed.** All `[verified]` as to the minutes; each passage was checked against
the page image (`governance/`).

- **2018:** the Service Director's report refers to "the $80,000 granted to them" (2018-03-05, p. 3).
  The instrument behind it is not in hand.
- **2019:** "An additional $40,000 should be budgeted by the City" for WAEDC's director transition
  (2019-10-07, p. 1). Doll's summary of 2020 budget needs gives "up to $38,000" (2019-11-04, p. 2).
  Both are budget statements, not appropriations.
- **2022, Res. 2022-64.** The Finance Committee recommended "the WAEDC request for $85,000 per year
  for five years. (Beginning January 1, 2023)", 3–0 (2022-09-19, p. 2). At first reading of "A
  RESOLUTION AUTHORIZING AN AGREEMENT FOR ECONOMIC DEVELOPMENT SERVICES WITH WAPAKONETA AREA ECONOMIC
  DEVELOPMENT COUNCIL (W.A.E.D.C.)", Service Director Brillhart "stated the funding amount is $85,000
  per year for three years" (2022-10-17, p. 2). The resolution was adopted Lee / Dunlap, 7–0
  (2022-11-21, p. 2). Doll, already a WAEDC director (§1.7), presided at all three readings.
  - Whether the term is three years or five is `[open]` until the executed agreement is in hand.
  - No renewal is in the 2025–2026 minutes held. The 2026 minutes were searched by OCR, which is a
    lead, not a negative `[open]`.

**What follows, and what does not.** Program service revenue is only $2,270–$3,360, so a City payment
of $85,000 a year would have to be reported as contributions or as dues. If it went to contributions,
the City alone would be about 93% of that line ($85,000 of $91,750), and 55%, 58% and 55% of total
revenue in the three years `[inference]`. Three things keep this an inference:

- **Authorized is not paid.** No payment record ties $85,000 to any WAEDC fiscal year. The City's
  calendar year and WAEDC's October–September year do not line up either.
- **The split by funder is not shown.** Other public bodies (villages, townships) may pay dues. If
  they do, the public share is higher, but that is not in hand either.
- **The services agreement itself is not in hand.** Whether the $85,000 is a grant or a fee for
  services bears on how WAEDC books it.

So "the City is WAEDC's largest single funder" is well supported, and "majority publicly funded" is
likely, but neither is `[verified]`. Either would bear on the functional-equivalency question for
R.C. 149.43 (§1.7 and the request's scoping notes), which stays `[open]`.

**Auglaize County: no appropriation found.** All 239 commissioners' minutes the County posts for
2023–2026 were read by OCR. They show no appropriation to WAEDC. They do show two ad hoc
reimbursements, for travel to a meeting (2024-04-25, p. 3) and for conference registration fees
(2026-04-02, p. 1), with no amounts. They also show the County Administrator reporting on "the
monthly WAEDC meeting" (2026-04-02) and on the WAEDC director's 2023 resignation (2023-09-07, p. 3).
All `[verified]` as to the minutes (`auglaize-commissioners/`). The minutes list resolutions by title
only, so an appropriation inside the annual appropriation resolution or the Board's Journal would
not show there `[open]`. An "Erica Preston" is listed as a WAEDC director on the return for the year
ending 2016-09-30 only. That this is the County Administrator is `[inference]`, and what her current
attendance is (director, ex officio or guest) is `[open]`.

**Not yet searched:** the Auditor of State's audit reports for the City and the County, and Ohio
Checkbook. Either could put a paid figure on the record. Requests are drafted, **not sent**: City
items 7 and 9 (`governance/records-requests/2026-10-18-wapakoneta-clerk-of-council.md`) and a County
request (`governance/records-requests/2026-11-03-auglaize-county-commissioners.md`).

## 2 — The City's prior instrument: data centers as a conditional use (2024)

The source for the entries below is the City Council minutes, held since 2026-10-28 under
`data/documents/wapakoneta/governance/` (the 09-03 agenda and the 09-03 through 11-18 minutes,
from the City's own document library) and extracted, with page cites and a tag per entry, in
`governance/council-2024-data-center-ordinances.timeline.yaml`. What the minutes record is read
off them; the items marked `[open]` or `[inference]` below are not. Those minutes are
born-digital and were read from their text layer.

- **2024-09-03.** The agenda lists "WAEDC Josh Bloomfield – data processing centers". The minutes
  record that he did not present, "due to illness."
- **2024-09-16.** Bloomfield presented on "data processing centers". He urged Council "to be
  proactive in their discussion and consideration of city zoning, utilities and potential sites
  prior to being approached." No company is named.
- **2024-10-07.** President Doll asked whether the Planning Commission was examining the zoning
  code after the presentation, and SSD Price "spoke to John Courtney at the AMP conference on the
  matter." The Mayor's report lists a 09-23 meeting with Bloomfield, subject not stated.
- **2024-10-21: first readings.** Law Director Neal said "having them both clarifies a 'warehouse'
  versus 'data warehouse' and allows the City more discretion." SSD Price added: "should the City
  decide to allow a data warehouse in the future, Ord 2024-46 contains the language needed for
  this." The same meeting held an executive session on "confidential information regarding
  economic development", inviting Bloomfield. Its subject is not minuted `[open]`.
- **2024-11-04: second readings.** The Planning Commission had no comments, "utility rate
  conversations" had not occurred, and Courtney & Associates had "not yet" provided input, all per
  SSD Price. Councilor Dunlap "shared a text from a citizen concerned about water usage and the
  people needed for employment purposes." President Doll called Ord. 2024-46 "merely clarifying
  the zoning language."
- **2024-11-18: both adopted on third reading, 7–0, with no recorded discussion.** So neither the
  Planning Commission comment, the utility-rate conversation nor the consultant's input is recorded
  as having happened before adoption `[inference]`.
  - **Ord. 2024-46**, "AN ORDINANCE AMENDING SECTION 1250.10 (174) … SPECIFIC TO THE ZONING
    DEFINITION OF 'WAREHOUSE'" (Dunlap / Sheipline).
  - **Ord. 2024-48**, "AN ORDINANCE AMENDING SECTION 1282.04 … SPECIFIC TO THE CONDITIONAL PERMITTED
    USES OF THE M-3 INDUSTRIAL DISTRICT" (Dunlap / Muhlenkamp).
- **Two corrections to this section's 2026-10-12 text,** found by reading the minutes:
  - The Neal and Price answers were given at the 10-21 first reading only, not at "10-21 / 11-04".
  - The 11-04 water remark is a councilor relaying a citizen's text. It is not a citizen speaking,
    and the earlier quoted words "concern about water usage" are not in the minutes.

**The codified text (read 2026-10-18).** Neither ordinance title says "data center", but the
codification does. Read from American Legal's codification (supplement 2026 S-27, current through
2026-05-18), captured under `data/documents/wapakoneta/governance/` and extracted in
`governance/wapakoneta-zoning-code-data-centers.zoning.yaml`:

- **§1250.10(174)** now excludes from "Warehouse" a subcategory A, **"Data Warehouse (Center)"**:
  buildings "specifically designed or modified to house data and related infrastructure support
  equipment", naming "computer equipment colocation services". The definition sets no size
  threshold. Its history note cites Ord. 2024-46, passed 11-18-24 `[verified]`.
- **§1282.04** lists **"Data warehouses (centers)"** among the M-3 uses "permitted only if
  specifically authorized by the Planning Commission in accordance with Chapter 1252". Its history
  note cites Ord. 2024-48, passed 11-18-24 `[verified]`.
- **M-3 is the only industrial district** that admits a data center: the M-1, M-2 and M-3 use lists
  on file name it only as the M-3 conditional use `[verified]`. The rest of the 2026-10-18 sweep
  (every district chapter) found no other mention, but those pages are not committed `[inference]`.
- M-1 and M-2 permit "Wholesale and warehouse establishments" by right (§1278.02, §1280.02)
  `[verified]`. The carve-out therefore closes a by-right path, as the Law Director described
  `[inference]`.
- **The review is generic.** §1252.07 (2010, unamended) governs. The Planning Commission makes eight
  written findings `[verified]`. Water and power can be reached only through general ones:
  "adequate utility … facilities", the necessary permits, and public health and safety. None is
  specific to data centers `[inference]`.
  - "No public hearing need be held" unless the Commission deems one necessary `[verified]`.
  - The permit "shall run with the land and not the applicant/owner" `[verified]`.
  - No application item asks for water demand, load, cooling or generation `[verified]`.
- **§1252.07(b)(17)** points applicants to standards "listed in Section 1254.08(c)". §1254.08 has
  no subsection (c): it is a dangling cross-reference `[verified]`.

**The WCOIC parcels on the City's zoning layer (queried 2026-10-28).** The City's zoning web app
(the viewer in Instruments item 7) draws its districts from Auglaize County's ArcGIS server:
`gis.auglaizecounty.org/arcgis/rest/services/Wapakoneta/WapakonetaZoning/MapServer/1` (field
`ZONECLASS`; the layer carries no update date) and the county parcels at
`BasemapServices/Parcels_and_Addresses_2019/MapServer/0`. Despite the "2019" in its name, the
parcel layer is current: it records transfers as late as 2026-08-06. Intersecting the two:

- The parcels whose legal description reads "WEST CENTRAL OHIO INDUSTRIAL PARK" are **19 lots
  (I4504500100–I4504500600), 102.408 ac in all**, around 40.550, -84.186 `[reference]`.
- **Every one of them falls in M-1. Two (I4504500401, I4504500404) also touch R-3. None touches
  M-3** `[reference]`.
- No lot is 30 acres. The largest vacant one is I4504500400, 15.986 ac, held by Wapakoneta
  Industrial Development Inc. since 1991. The City holds I4504500200 (6.258 ac) and I4504500502
  (1.31 ac) `[reference]`.
- The M-3 polygons lie **south of the park**, on land that is mostly in private hands: Pratt Paper,
  farm parcels of 30–209 ac, and AEP Ohio Transmission's 4.27 ac at 570 Short Road `[reference]`.
- So **if CTS's site is a platted WCOIC lot, a data center there needs a rezoning to M-3 before any
  conditional use** `[inference]`. A rezoning is a Council ordinance, which a conditional use alone
  is not.
- The layer is a finding aid, not the zoning map of record. A rezoning since it was drawn would not
  show. WAEDC's "greenfield" WCOIC site may also reach beyond the platted lots. Both are `[open]`.

**Still open.** The codification is the publisher's, not the signed instruments: Ord. 2024-46 and
2024-48 as enacted are not in hand `[open]`. The official zoning map for WCOIC, and which land the
"30 acre" site is, are `[open]`.

## 2a — Adjacent, not a data center: Regensyn Energy at the WRF (Ord. 2026-20)

This is **not** a data-center entry. It is recorded because it concerns the same treatment plant
(§1.5), the same WAEDC intermediary, and the WRF's TDS problem.

- **2026-04-20.** The agenda lists "Chas Roemer – Regensyn Energy LLC" under guest petitions and
  **Ord. 2026-20**, "AN ORDINANCE AUTHORIZING A COOPERATION AGREEMENT BETWEEN THE CITY OF WAPAKONETA
  AND REGENSYN ENERGY LLC AND DECLARING AN EMERGENCY". The minutes (p. 2, image-checked) record:
  - Roemer, representing Regensyn, addressed Council about "the emerging technology regarding the
    removal of forever chemicals from wastewater streams while simultaneously creating energy". He
    said the work had moved "from lab level testing to a commercialized model in Corpus Christi, TX"
    `[reference]`.
  - He stated "there is no financial obligation on the City of Wapakoneta, nor any obligation on
    Regensyn Energy LLC to continue their investments and efforts indefinitely", and that Ord. 2026-20
    "is a cooperative agreement between the parties to show this technology can be used to clean the
    wastewater system and generate energy" `[reference]`.
  - Bloomfield (WAEDC) introduced Rick Johnson of Applied Environmental Solutions, "working closely
    with Wapakoneta's Wastewater Department for project development on said cooperative agreement."
  - Ord. 2026-20 was read once, the rules were suspended 6–0, and it was **adopted 6–0** on emergency
    `[verified]`.
- **The characterization diverges.** The minutes say "forever chemicals" (PFAS). The *Wapakoneta Daily
  News* (Bob Neelski, 2026-04-22) attributes the City's interest to Mayor Dan Lee "researching
  solutions for ways to improve total dissolved solids metrics" `[reference]`. TDS is the WRF's
  documented problem: the 2019 DFFO and the 2024 permit's tiered TFR limits (§1.5;
  `reference/owea-2019-tds-challenges.yaml`). Which constituent the agreement targets is `[open]`.
- **Not in hand `[open]`:** Ord. 2026-20 as signed, the cooperation agreement itself, its term, any
  site or discharge it touches, and whether a pilot unit at the WRF needs an Ohio EPA permit
  modification or PTI.

## 3 — Elsewhere in Auglaize County

- **St. Marys** (city, ~13 mi west) adopted a **12-month data-center moratorium**. It passed first
  reading on 2026-05-27 and was adopted around 2026-06-22. The ordinance number is `[open]`, and no
  specific proposal behind it was found. Sources: Lima News 2026-05-28 and 2026-06-23, and the
  *Daily Standard* 2026-05-28 `[reference]`.
- **Cridersville, Minster, New Bremen, New Knoxville:** no data-center activity found in the
  2026-10-12 web sweep `[reference]`. This is a press-and-web negative only. RSEI 518210, ECHO and
  PJM-queue checks have **not** been run for Auglaize.
- **Nov 2026 ballot:** no Auglaize data-center measure found. This is a weak negative: Ballotpedia's
  2026-09-21 roundup does not list jurisdictions.

## Instruments to pull (priority order)

1. **The City's Facebook post.** The wording is now archived through WLIO's 2026-10-14 reprint
   (§Update 2026-12-22). A dated capture of the post itself is still wanted, for its exact date and
   for any later edit.
2. **Ord. 2024-48 and Ord. 2024-46 as enacted.** The codified sections are now read (§2). American
   Legal (`codelibrary.amlegal.com/codes/wapakoneta`) answers 403 over HTTP/2 but 200 over HTTP/1.1.
   The signed ordinances still need the Clerk. Ask for the zoning map covering WCOIC at the same
   time.
3. **Ord. 2026-20 and the Regensyn cooperation agreement** (§2a), from the Clerk. The 2026 Council
   minutes are read for the Bloomfield briefing (2026-10-05, §1.2a); the June and September
   executive sessions are the remaining question, and minutes will not answer it.
4. **The Ohio SOS record** for Colocation Technology Services LLC: formation, statutory agent,
   principals, foreign or domestic. Pull it by hand in a browser at businesssearch.ohiosos.gov.
   If it is a foreign LLC, the home-state filing (South Carolina is the only state its site names)
   is the next record.
5. **The AEP feasibility study** the City requested, via an R.C. 149.43 request to the City. With it,
   the City's correspondence with AEP, AMP, WAEDC and CTS. Drafted, **not sent**:
   `governance/records-requests/2026-10-18-wapakoneta-clerk-of-council.md` (it also asks for items 2
   and 3, the WCOIC zoning, and the City's side of the WAEDC and CIC board seats, §1.7).
6. **The CTS informational meetings**: dates, venue and materials.
7. **The WCOIC parcel(s)**: which land the "30 acre" site is, and the official zoning map. The
   City's GIS zoning viewer
   (<https://augcogis.maps.arcgis.com/apps/webappviewer/index.html?id=8f3f1b5bcb734d3c8b52326346667be9>)
   shows the platted park as M-1, not M-3 (§2, queried 2026-10-28). It is a finding aid, not the
   zoning map of record. Any rezoning ordinance for the park would appear in the Council record
   first.
8. **The blowdown disposal path.** A hauled waste stream must land at a permitted receiver.
9. **The Wapakoneta WRF's DFFO after 2025-12-31.** The permit (OH0027952), the 2019-02-06 DFFO
   (eDoc 992359) and its 2024-11-20 modification (eDoc 3301212) are in the record. The
   modification extended the WWTP work and the interim limits to 2025-12-31, and its findings
   name wells piped near the outfall as the augmentation water. That date has passed. Ohio EPA's
   2025-07-29 inspection (eDoc 3793658) dates the new plant's start-up to 2024-08-21, though a form
   comment in the same report says 2025-08-01. The City's 2026-01-15 non-compliance notice
   (eDoc 3971298) says it "now" has flow augmentation online (`[verified]` as the City's statement only),
   and the same notice reports a TFR exceedance (1687 against 1561 mg/l). Whether Ohio EPA has
   acknowledged completion, or terminated or modified the order again, is open. The portal's other
   2PD00019 row (eDoc 3480641) is a mis-indexed ODOT rest-area order, not Wapakoneta's.
   - **Re-swept 2026-10-28; no later order.** The eDocument portal (`watermark oepa portal --county
     AUGLAIZE --program NPDES --entity WAPAKONETA`; output committed as
     `data/research/oepa-portal-wapakoneta-2026-10-28/manifest.yaml`) returned 268 rows over 7
     permits, the same set as the 2026-10-27 run. It lists no order on 2PD00019 dated after
     2024-11-20 `[verified]` as to the portal. Controls in the same run: both 3301212 (the 2024 DFFO)
     and 3971298 (the 2026-01-15 notice) came back, and the newest row is dated 2026-10-22
     `[verified]`. Because the silence runs 10 months past the deadline, well beyond the portal's
     1–28-day publication lag, it is not a lag artifact `[inference]`. An order served but never
     posted to the portal would not show.
   - **The City's later self-reports, read 2026-10-28** (eDocs 3944611, 4048413, 4089538, 4164444,
     4190722, 4267970 and 4267972, all on 2PD00019, filed 2025-12-18 to 2026-09-18; extracted under
     `data/extracted/oepa/wapakoneta/`). Each one is the City's own statement to Ohio EPA, not an agency finding.
     The 2025-12-18 notice reports a November TFR exceedance (1718 against 1561 mg/l), blames
     "industries" and dry conditions, and says augmentation "will" be implemented in December. That
     fits the 2026-01-15 notice saying it is "now" online `[verified]` as the City's statements. None
     of the six 2026 filings reports TFR. They cover a plant upset on 2026-03-11/12 (floc overflowed
     the clarifier weirs; the form's separate "Approximate Volume" for the upset is 9,000,000
     gallons, with no derivation, so it is not a measured overflow volume), a disputed March pH and TSS
     result, low-level mercury in May, chronic toxicity in June (P. promelas) and August (C. dubia,
     4.4 TUc, blamed on upstream toxicity), August TSS after heavy rain, and a 10,000-gallon manhole
     SSO on 2026-09-17. So TFR is absent from every filing the portal holds after January
     `[verified]` as to these forms. Not read: the SSO annual reports 4024930 (2026-03-02) and 4032419
     (2026-03-05), and the 2025-12-15 CSO/SSO post-construction monitoring plan (3940467/3940468).
   - **The DMRs, read 2026-10-28** (EPA ECHO, OH0027952, 2024-12 to 2026-09; generated pull
     `data/extracted/wapakoneta/wwtp-oh0027952.dmr.yaml`, per-tier reading
     `data/extracted/wapakoneta/watch/tfr-tier-record.watch.yaml`). ECHO flags TFR exceedances in
     2025-05, -06 and -07 (tiers 021/022) and 2025-12 (tier 020, 1687 against 1561), and none in
     2026: where 2026 carries values (March, April, June), every tier is under its limit `[verified]`.
     But 11 of the 22 months carry no TFR value at any tier, among them 2025-08 to 2025-11, the
     lowest-flow, highest-influent months of the window. The low-flow tiers there are coded
     "Administratively Resolved" by ECHO, with no violation listed `[verified]`. November 2025 is one
     of them, so the City's own self-reported 1718 mg/l is not on the ECHO record `[verified]`. A
     blank in those months does not show compliance `[inference]`. What was resolved, and whether it
     ties to the DFFO's interim conditions, is `[open]`; the signed DMR forms would show it. The
     other self-reports match ECHO (May mercury, June and August toxicity, August TSS). ECHO also
     flags September 2026 TSS, CBOD and phosphorus that no filing in the corpus covers yet `[open]`.
10. **The county-wide negative checks**: RSEI 518210, ECHO and the PJM queue for Auglaize.

## Sources

- City of Wapakoneta, City Administration statement, Facebook (undated; text pasted 2026-10-12):
  <https://www.facebook.com/cityofwapakoneta/posts/pfbid0uaLu5N75YRUZjhXZ1rGwkqYX7FL1fTTaB69UKmz2kZ8JJR1v3PoqZ4aNnuPaiyCCl>
- *Wapakoneta Daily News*, 2026-10-08:
  <https://www.wapakdailynews.com/news/a-data-center-in-wapakoneta/article_30fa606e-99e6-4ea4-83e1-f45c0beaf5d8.html>
- City Council agenda 2024-09-03 and minutes 2024-09-03, 09-16, 10-07, 10-21, 11-04 and 11-18, filed
  under `data/documents/wapakoneta/governance/` (source URLs and sha256 in that shelf's
  `filename-map.yaml`) and extracted in `governance/council-2024-data-center-ordinances.timeline.yaml`.
- City Council minutes 2024-01-02, 02-19, 07-15, 08-19 and 2025-02-03, 05-05, 08-18, 11-17 and
  12-15, filed under `data/documents/wapakoneta/governance/` (source URLs and sha256 in that
  shelf's `filename-map.yaml`).
- WAEDC, "WAEDC Board Members" (<https://www.whywapakoneta.com/waedc-board>), and ProPublica
  Nonprofit Explorer, EIN 34-1556135
  (<https://projects.propublica.org/nonprofits/organizations/341556135>), both captured 2026-11-03
  under `data/documents/wapakoneta/reference/`.
- WAEDC Form 990-EZ returns, tax years ending 2016-09-30 to 2025-09-30, IRS Tax Exempt
  Organization Search copies (<https://apps.irs.gov/app/eos/>), with the e-file XML for the last
  three, filed under `data/documents/wapakoneta/irs/` (DLNs, sha256 and each year's officer list
  in that shelf's `filename-map.yaml`).
- City Council minutes 2018-03-05, 2019-10-07, 2019-11-04, 2022-09-19, 2022-10-17 and 2022-11-21
  (the City's funding of WAEDC, §1.8), filed under `data/documents/wapakoneta/governance/` (source
  URLs and sha256 in that shelf's `filename-map.yaml`).
- Auglaize County Board of Commissioners minutes, 2023-09-05/07, 2024-04-23/25 and 2026-04-02
  (<https://www2.auglaizecounty.org/elected-officials/commissioners/minutes>), filed under
  `data/documents/wapakoneta/auglaize-commissioners/`.
- City Council agenda 2026-04-20 and minutes 2026-04-20, 06-15, 09-08 and 10-05, filed under
  `data/documents/wapakoneta/governance/` (source URLs and sha256 in that shelf's `filename-map.yaml`).
- *Wapakoneta Daily News*, Bob Neelski, "Council greenlights trial to address TDS issues", 2026-04-22
  (lede only; paywalled):
  <https://www.wapakdailynews.com/news/council-greenlights-trial-to-address-tds-issues/article_c3d032fd-4b9e-404e-b160-15a8ad64e9cf.html>
- Ohio EPA, Fact Sheet for NPDES Permit Renewal, Wapakoneta WRF, 2024 (2PD00019):
  <https://dam.assets.ohio.gov/image/upload/epa.ohio.gov/Portals/35/permits/doc/2PD00019.fs.pdf>
- City of Wapakoneta 2025 CCR:
  <https://files-backend.assets.thrillshare.com/documents/asset/uploaded_file/5500/Cow/9b742bf8-0c2b-4605-9be3-438522796072/Revised-FINAL-2025-CCR-Text---For-2026-Year.pdf>
- EIA-861 2024, Service_Territory: City of Wapakoneta #20077 and Ohio Power Co #14006, both in
  Auglaize County.
- U.S. Census 2024 Gazetteer, places, Ohio: Wapakoneta city, GEOID 3980766.
- USGS NWIS IV, 04186500 (checked 2026-10-12).
- WAEDC, WCOIC: <https://whywapakoneta.com/west-central-ohio-industrial-center>; JobsOhio listing:
  <https://jobsohio.com/available-sites/west-central-ohio-industrial-center>
- AMP, "Member Spotlight: Wapakoneta" (2019): <https://www.amppartners.org/news/member-spotlight/wapakoneta-ohio/>
- St. Marys moratorium: <https://www.limaohio.com/top-stories/2026/06/23/st-marys-council-adopts-temporary-data-center-ban/>

## Update 2026-11-17 — "Project Apollo" and CTS before Council

Press and a posted notice only; no instrument has been filed, so the finding at the top stands
unchanged: **a proposal with no instrument behind it**, `facilities=()`.

- `[reference]` **WAEDC annual meeting, 2026-11-04.** Developers outlined the proposed data center
  (Hometown Stations video); the page gives no figures or speakers.
- `[reference]` **Public notice, posted 2026-11-12** (Mercer County Outlook; the issuing office is
  not named on the page): CTS representatives would attend the **2026-11-16** Council meeting to
  introduce themselves; "CTS will not be giving a formal presentation about the project at this
  Council meeting"; and "No project approvals or development agreements have been made." Online
  sessions, information meetings and an open house are promised **without dates** — §1.1's
  "informational meetings" are still `[open]`.
- `[reference]` **WDTN, 2026-11-17** (Megan Southall, syndicated on Yahoo): "The concept is called
  **Project Apollo**, and the idea is for it to be a **30-acre site on Short Road**"; "Project
  Apollo would be 50 megawatts"; "**Duos Technologies Group** would operate the computers inside
  the facility." Mayor Dan Lee: "In Wapakoneta, we want transparency, we want accountability, and
  then we want trust." Next Council meeting **2026-12-07, 7:30 p.m.**
  - **New to this register:** the project name, Duos as operator, and Short Road. The 30 ac and
    50 MW match §1.2.
  - `[inference]` **Short Road narrows, but does not resolve, the parcel.** §2 already records AEP
    Ohio Transmission's 4.27 ac at **570 Short Road** among the WCOIC parcels; a 30-acre site "on
    Short Road" is consistent with WCOIC but does not identify the parcel(s). §1.2's `[open]`
    stands.
  - ⚠️ **Name collisions.** "Apollo" is also the Meta/Will-Power gas-plant thread at
    **bowling-green** (OPSB 25-0973-EL-BLN) — unrelated. CTS (Colocation Technology Services) is
    **not QTS** (van-wert).
  - Construction Review Online (2026-11-17) gives "$500 million-plus" from CTS concept materials
    `[reference]` — the same order as the $500 million figure in §1.2a; still CTS's self-report.

### What Duos has told the SEC (added 2026-11-17)

Duos Technologies Group's Form 10-Q for the quarter ended 2026-09-30 (accession
0001079973-26-001535, Commission file no. 001-39227), shelved at
`data/documents/wapakoneta/sec/0001079973-26-001535.pdf` and read in full. The tags below hold
**as to the filing**: they say what Duos reported, not what is true on the ground.

- `[verified]` **The 10-Q names no Ohio site.** Wapakoneta, Auglaize, Short Road and "Project Apollo"
  do not appear in it. The sites it does name are the Columbus, **Georgia** campus (acquired 2026-07-14)
  and "Project Atlas" (below).
  - `[inference]` **This silence does not show there is no arrangement.** A 10-Q need not list every
    site in development. The filing describes contracted capacity "across multiple U.S. locations"
    (Axe, up to 55 MW, August 2026) and a 20 MW cloud contract to deploy "at one of our planned
    campuses" in Q2 2027 (printed p.59), and places neither. So the WDTN report that Duos would
    operate Project Apollo is neither confirmed nor contradicted. It stays `[reference]`.
- `[verified]` **Duos is contracting with an entity named "CTS Infrastructure LLC"** (Note 14,
  printed p.43). On 2026-09-30 its subsidiary Duos Edge AI, Inc. entered a Membership Interest Purchase
  Agreement with "CTS Infrastructure LLC" to buy 100% of "CTS SC Holdings LLC":
  - $10.0 million paid into escrow, used at closing to pay "**Lee County**" for a site. The filing does
    not name the state.
  - Closing requires the County's approval and validated electric service of at least **19.9 MW** by
    2027-06-30.
  - Duos "intends to develop **Project Atlas** as a 20 MW colocation compute center."
  - **Project Atlas is not Project Apollo, and Lee County is not Auglaize.**
  - `[inference]` **"SC" may stand for South Carolina.** colotech.co's project map names only South
    Carolina (guardrail above), and a Lee County, SC exists. If so, Atlas would sit in a state the CTS
    website claims. That fits the two being one company, and it rests on initials and a map, nothing
    more. The requester's South Carolina search (2026-12-20) found no "CTS SC Holdings" there, which
    weakens the reading: the LLC may be formed elsewhere and not yet registered in South Carolina
    (§Update 2026-12-20 (public checks)).
  - `[open]` **The filing does not show whether "CTS Infrastructure LLC" is the "Colocation Technology
    Services" before Wapakoneta Council.** Settling it needs the SOS records (Ohio, and South Carolina
    for the seller) or the counterparty's own filing. **Never merge the two on the initials.**
- `[inference]` **The 10-Q's own size range sits below the reported Wapakoneta figure.** Duos describes
  its business as compute centers "generally ranging from 1 to 20 megawatts" (Note 1; MD&A). WDTN's
  "Project Apollo would be 50 megawatts" would be outside that range. That is a reason to check the
  50 MW figure, or what Duos's role in Apollo would be, not evidence that either is wrong.

### Instruments to pull (added 2026-11-17)

- The minutes of the **2026-11-16** Council meeting (what CTS said on the record).
- The City's own posting of the notice, and the dated schedule of CTS's information sessions.
- The Ohio SOS filing for "Colocation Technology Services LLC", and the South Carolina SOS filing for
  "CTS Infrastructure LLC" / "CTS SC Holdings LLC": organizers, agents, and any shared principal `[open]`.
- Any later Duos filing (8-K, or the FY2026 10-K) that names an Ohio site `[open]`. The Q3 2026 10-Q
  names none (above).

### Sources (added 2026-11-17)

- <https://www.yahoo.com/news/articles/wapakoneta-considers-50-megawatt-project-032037772.html> (WDTN)
- <https://mercercountyoutlook.net/2026/11/12/public-notice-data-center-developer-colocation-technology-services-cts-at-wapakoneta-city-council-meeting/>
- <https://constructionreviewonline.com/proposed-500m-project-apollo-data-center-in-wapakoneta-ohio-in-council-consideration/>
- <https://www.hometownstations.com/video/2026/11/04/developers-outline-plans-proposed-wapakoneta-data-center/>

## Update 2026-12-18 — CTS and Duos on the Council record (11-16 and 12-07/08)

Source: the 2026-11-16 and December Council minutes and agendas, filed under
`data/documents/wapakoneta/governance/` (as-received names, sha256 and two City mislabels in that
shelf's `filename-map.yaml`). *That each speaker said these things* is `[verified]` as to the
minutes, which summarize rather than transcribe. What CTS, Duos, WAEDC or a resident says about the
project is that speaker's account `[reference]`. **Still no instrument:** no conditional-use
application, annexation petition or development agreement appears in either meeting, so
`facilities=()` stands.

**The December meeting's date is in conflict.** The agenda and the City's file name say 2026-12-07;
the minutes' header and body say Council met "at 7:45pm on December 8, 2026 at Wapakoneta High
School". Cite it as "the December meeting (minutes dated 2026-12-08)". Which date is right is
`[open]`.

### 2026-11-16 (minutes p.1, p.3)

- **CTS's first appearance on the record.** "Mr. Ruslan Zinurov of Colocation Technology Services
  909 Corporate Drive, CA" presented the engagement plan for "Project Apollo": the website "is now
  available", three webinars on power, water and economic benefits, an open house in December, and
  an invitation to councilors to "tour an existing Colocation facility". The minutes give no
  location for that facility `[open]`. First CTS principal named anywhere in the record; the SOS
  record that would confirm his role is still `[open]`.
- **Residents.** Three spoke against. One asked for a two-year pause by moratorium, a public vote,
  "a decommissioning agreement, protections agreement and extensive community benefits", and
  raised "city leaders serving on WAEDC while also having a vote" (§1.7).
- **Councilor Greve** asked "why citizens can't vote on the data center proposal and why the city
  hasn't restricted the possible size of data center facilities". President Doll pointed him to a
  voter initiative through the Board of Elections. No motion.

### The December meeting (minutes pp.1–4)

- **CTS's offer: $50 million over 10 years, plus $1.6 million a year `[reference]`.** Zinurov
  "summarized that a community benefit plan of 50 million dollars over the next 10 years is being
  offered to the City of Wapakoneta, should the project move forward. Full property tax and full
  kilowatt hour tax will be paid for by the company, and 1.6 million additional dollars per year
  will be provided for city safety services, water & wastewater support above and beyond the
  project's actual use, as well as monies to be placed into the city's general fund."
  - The minutes do not say whether $1.6M a year is part of the $50M or on top of it, whether it
    scales with load, or what instrument would bind it `[open]`. No signed agreement exists.
  - A supporting resident cited "80 million dollars of income revenue to Wapakoneta over time";
    the minutes give no source for it.
- **Duos says it would operate the facility `[reference]`.** "Mr. Dipan Patel of Duos Tech" gave
  "Project Apollo's parameters, utility use, specific data center design and financial details",
  none of which the minutes record. "If Project Apollo moves forward, Duos Tech would be
  responsible for operating the facility, meeting contractual obligations, ensuring good
  communication as well as project accountability."
  - That is a Duos employee's statement to Council, which is more than WDN's 2026-11-17 report.
    Duos's Q3 2026 10-Q still names no Ohio site (§Update 2026-11-17).
  - Bloomfield and Burton both say "CTS / Duos" as one party. Their legal relation, and who would
    own the land and building, are `[open]`.
  - "Doug Recker" is on the agenda's guest list. The minutes record no remarks by him.
- **WAEDC's history, as Bloomfield told it `[reference]`.** In 2024 "city leaders expressed no
  interest in allowing any large-scale data center projects within city limits", and the zoning
  change followed (§2). "In March 2026, CTS / Duos contacted WAEDC to inquire about a 30-acre site
  in the city's industrial park." **March 2026 is later than WDN's "about 9 months ago"** (≈ January,
  §1.2). Both are WAEDC's own account.
- **The approvals, as CTS's local counsel put them `[reference]`.** Mike Burton of Jauert & Burton
  LLC, "representing Colocation Technology Services & Duos Technology Group", listed "a written
  development agreement, conditional use permit, and an annexation of the land in the industrial
  area", and urged Council to "vote in-favor of the development agreement". No development
  agreement is before Council in these minutes.
  - **Annexation is new to the register.** It means the site is, at least in part, outside city
    limits `[inference]`, so it may not be a platted WCOIC lot at all (§2 found every platted lot
    zoned M-1). Which land, and whether a rezoning to M-3 is also needed, stay `[open]`.
- **The City's own steps `[verified]` as to the minutes.**
  - Law Director: "Mr. Coil from Duncan & Allen has been retained to assist the city with reviewing
    any development agreement for the data center proposal." The engagement terms are `[open]`.
  - Councilor Dunlap "wants the public to see all contract language and suggested that any future
    data center expansion be voted on by the public."
  - SSD Price, asked by Muhlenkamp: the street levy brings "about two million dollars", the park
    levy "$508,000 per year"; water and wastewater carry "30 years" of debt service on loans "that
    can be paid off early"; electric-fund money must go to "electric operations or debt service".
- **Residents.** Five spoke in support and five against. Opponents raised electricity rates, water
  supply, enforcement capacity, a ballot or moratorium, and conflicts of interest. A Rockford
  resident said six wells the City drilled in 2025 dried up household wells near Canning Factory
  Road `[reference]`; that claim is unexamined here `[open]`.
- **No motion on the project** at either meeting.

### What this changes in the open list

- Duos's role is now a Duos employee's statement to Council, not only a press report. It remains
  `[reference]` until an instrument (development agreement, SEC filing) puts it on paper.
- Annexation is now a stated step, which reopens which land the 30 acres are.
- To pull: the Project Apollo website and webinar recordings; the community benefit plan as written;
  the Duncan & Allen engagement; the 2026-11-02 minutes (§1.7's tip); and the date of the December
  meeting.

## Update 2026-12-19 — the developer's own site, projectapollo.co

Source: the "Project Apollo" website that Zinurov told Council about on 2026-11-16, captured
2026-12-19 with its 11-page *Community Questions & Answers* and the four letters it posts. All of
it is shelved under `data/documents/wapakoneta/reference/`; the hashes, fetch times and PDF dates
are in that shelf's `filename-map.yaml`. The site names "Colocation Technology Services and Duos
Technologies Group" as proposers and gives `projectapollo@colotech.co` as its contact. **Everything
it says about the project is the developer's account `[reference]`**, written to persuade.
Every page of the Q&A is footed "Current planning estimates; subject to final design and applicable
approvals."

**Still no instrument.** The documents list gives "Conceptual site plan — Posted with the permit
application — **Pending**", and the Q&A speaks of "the Conditional Use Permit we will request". So
as of 2026-12-19 the developer itself says no application is filed `[reference]`, and
`facilities=()` stands.

The three webinars are on YouTube (channel "Project Apollo"): Webinar 1, "Introducing Project
Apollo" (`kprUcNnpNC0`, uploaded 2026-11-24, 33 min); Webinar 2, "Water, Sound, Electricity and
Cooling" (`XkEcMw6uhn4`, 2026-12-01, 65 min); Webinar 3, "Community Benefits" (`2KJ7WlmPKIM`,
2026-12-04, 39 min). They are transcribed from YouTube's automatic captions under `webinars/` and read in
§Update 2026-12-19 (webinars) below. The open house was
"December 8, 2026 · 3–7 PM", Wapakoneta High School.

- `[inference]` **This bears on the December meeting's date.** The open house was at the high
  school until 7 pm on 12-08. The minutes put Council "at 7:45pm on December 8, 2026 at Wapakoneta
  High School", so they place both on the same evening at the same venue. That supports the
  minutes' date over the agenda's 2026-12-07. It does not settle it: the site schedules the open
  house, not the Council meeting.

### Water: the account has changed since the City's post

- **The 5,000–10,000 gal/day figure excludes routine evaporative cooling.** The City relayed it as
  what the facility would require, with cooling water "periodically removed" (§1.1). Asked
  whether it includes "cooling, restrooms, maintenance, refilling, and extreme heat", the Q&A
  answers "Yes, for day-to-day operation" and calls it "a planning ceiling with a significant
  buffer": "restrooms and break-room use, cleaning and maintenance" (Water q.2). The cooling share
  inside it is the loop's top-ups, "only to replace the small amount lost during maintenance" (Water
  q.1). There is no routine evaporative draw. The 75,000-gal initial fill is the one stated
  exception and sits outside the ceiling (Water q.2–q.3). Its own table gives "Expected ~5,000
  gal/day" (Infrastructure q.6), and the home page says "comparable to 5–10 homes".
  - `[inference]` At 5,000 gal/day, 5–10 homes means 500–1,000 gal per home per day. The site gives
    no per-home figure, so its three ways of stating the same use cannot be reconciled from its own
    numbers.
- **The cooling design is now stated:** a sealed loop of "water and propylene-glycol mixture",
  "outdoor dry coolers", "no routine evaporative heat rejection", "no cooling towers", and
  "factory-sealed refrigerant" in the chillers (Water q.1; Environmental q.1). If that holds, the
  loop consumes no water day to day. That is a design claim, not a measured one.
- **Initial fill: "approximately 75,000 gallons"** from the municipal system, over several days at
  start-up (Water q.3). This is a figure new to the register.
- **What "hauled off-site" now means (lead `BLOWDOWN-DESTINATION`).** Not a periodic blowdown
  stream. The loop is replaced only "when testing calls for it, typically several years apart". The
  fluid is "pumped into tanker trucks by a licensed industrial waste contractor, documented on a
  manifest, and taken to a licensed facility for recycling or disposal" (Environmental q.2).
  - The question narrows from a recurring water stream to an occasional glycol change-out. The
    receiving facility is still unnamed `[open]`.
- **Groundwater.** "Municipal water only." The developer "will accept a permit condition
  prohibiting on-site water wells" (Water q.5). It says the project "will not withdraw groundwater"
  (Water q.6).
  - `[inference]` That is true only of on-site wells. The City's own supply **is** groundwater, the
    Teays Valley aquifer (§1.4), so every gallon the project buys is pumped from it.
- §1.4's "net consumption" stays `[open]`. The developer's figures now say the consumptive share of
  cooling is nil. Nothing outside its own materials supports that yet.

### Power

- **The service arrangement, as the developer puts it.** A "separate Delivery Service Customer"
  that "buys its own power under its own contract", served "from AEP's 138 kV transmission system
  at the site through its own dedicated, separately metered delivery point" (Electricity q.1–2).
  The diagram labels that connection "Metered and billed by the City". The home page says the power
  comes "from the wholesale PJM energy market"; the City's post said it would be bought through AMP
  (§1.1). Both may be true of one contract. Which it is is `[open]` until the Electric Service
  Agreement exists.
- **It also says it would pay for work on the City's system**, even though it would not connect
  to it.
  - The Q&A: the project pays for "any work on the City's system that its load requires".
  - The home page: it "would fund required improvements to the City's electric infrastructure" and
    "invest significant capital in improvements to the City's electric grid".
  - The diagram: the project "does not connect through the City's existing substation or
    distribution lines".
  - `[open]` What City-system work a load off the City's system would require is not said.
- **AEP feasibility.** "AEP's feasibility study found that the transmission system can serve the
  proposed 50 MW load, subject to final service and interconnection agreements." The study is still
  not in hand.
- **Backup generation.** "Standby diesel generators" on ultra-low-sulfur diesel in double-walled
  tanks, tested "30 minutes or less a month" per unit, that "require an Ohio EPA air permit before
  installation" (Electricity q.3). The number of units and their rating are `[open]`.
  - **An Ohio EPA air permit-to-install for the gensets would be the first state instrument this
    project files.** Watch for it in eDocs.
- **On-site generation.** None is proposed. The Q&A says, though: "We have had preliminary,
  non-binding discussions about whether locally produced power from City's wastewater could
  supplement grid supply" (Electricity q.4).
  - `[inference]` The only wastewater-to-energy arrangement on the City's record is Regensyn's
    cooperation agreement at the WRF (§2a, Ord. 2026-20). The Q&A does not name Regensyn, so the
    link rests on subject matter alone.
  - The developer also says it proposes no nuclear generation and "will accept a permit condition
    to that effect."
- **200 MW.** "The City's question references 200 MW. That figure describes what the site could
  eventually accommodate; it is not what the Project is applying for" (Electricity q.5). Elsewhere:
  "the most the site could theoretically reach".
  - `[inference]` The 200 MW figure first appears in this register as WAEDC's briefing to Council
    (§1.2), not as the City's. The Q&A attributes it to the City's question and not to its own
    materials.

### Land and approvals

- **Annexation, in the developer's own words.** The kWh tax is retained by the City "under current
  Ohio law, following annexation and municipal electric service" (Community Impact q.3). That agrees
  with Burton's list at the December meeting. Which land is outside city limits stays `[open]`.
- **One parcel, described.**
  - "This parcel has been marketed for industrial use for more than a decade" (Community Impact q.7).
  - On it: "a private access drive from Short Road", a substation and a stormwater detention basin.
  - Off it: "a short transmission connection to the adjacent AEP transmission line" (Infrastructure
    q.1).
  - `[inference]` So the parcel fronts Short Road and adjoins an AEP line. §2 records AEP Ohio
    Transmission's 4.27 ac at 570 Short Road. That narrows the search without identifying the
    parcel, so no geometry is committed and `places` stays locked.
- **The approvals it names:** a Conditional Use Permit before the Planning Commission; a
  Development Agreement; an Electric Service Agreement with minimum-charge provisions; water and
  sewer agreements; the Ohio EPA air permit; SPCC; and stormwater.
- **The studies it promises, and when:**
  - Before the Planning Commission hearing: an independent acoustic study, with baseline
    measurements and low-frequency sound (Noise and Lighting q.1, q.6), and a "detailed estimate" of
    tax and utility revenue (Community Impact q.3).
  - Filed with the application: traffic, stormwater and environmental studies, alongside the
    acoustic study (Public Information q.7).
  - Before construction and again after energization: independent EMF measurements at the property
    line and nearest residences (Environmental q.7).

  It also offers "a numeric property-line sound limit as a Conditional Use Permit condition". All of
  this is a promise `[reference]`. None of it exists yet.
- An "Ohio Department of Natural Resources review of the industrial center found no records of
  endangered or threatened species at the site or within one mile" (Environmental q.6). That review
  is not in hand `[open]`.

### Money, jobs, and who operates it

- **The December offer is not in the site's text.** Neither its pages nor the Q&A mentions the
  $50 million / 10-year community benefit plan or the $1.6 million a year Zinurov offered Council.
  The Q&A says only that the developer is "open to discussing appropriate community investments or
  partnerships" (Community Impact q.6). Webinar 3, which the site links, does state it: see
  §Update 2026-12-19 (webinars).
  - The home page gives one figure: the kWh tax "could provide more than $1 million annually to the
    City" at 50 MW.
  - No local incentive is requested, and the developer would accept a Development Agreement clause
    stating that "no local incentive has been or will be requested" (Community Impact q.4).
- **Jobs: "20–30"**, "about 25 staff plus occasional deliveries" (Community Impact q.1;
  Infrastructure q.6).
- **The operator is not settled in the developer's own document.**
  - "CTS is the developer. The facility may ultimately be operated by CTS or by an end-user tenant"
    (Public Information q.5).
  - "The engineering firm, general contractor, and operator will be identified to the City as the
    project advances" (Public Information q.1).
  - At the December meeting, Duos's Patel told Council that Duos "would be responsible for operating
    the facility".
  - In the webinars, Duos is "the project's capital partner and operator" (§Update 2026-12-19
    (webinars)).
  - So the operator is `[open]`, and the developer's written account is weaker than its spoken one.
- **The site's contact address is `@colotech.co`.** That ties the site to the colotech.co
  footprint (lead `CTS-IDENTITY`) by its own address. It is still a name, not the SOS record
  `[inference]`.

### The four "Voices of Support"

- **Telephone Service Company** (Lonnie D. Pedersen, COO), to Council, dated **2026-09-03**: "TSC has
  had discussions with the developer and sees this project as appropriately sized"; "this is not a
  Hyperscale data center, but a small business".
- **WAEDC** (Alan Davis, President), to Council, undated; the PDF was created **2026-09-04**.
  Support for "continued evaluation and advancement of a reasonably sized and appropriately entitled
  data center".
- **Dayton Development Coalition** (Julie Sullivan), to Council, dated **2026-09-08** (the PDF was
  created 2026-09-25): "cautious but optimistic support".
- **Wapakoneta City Schools** (Aaron Rex), dated **2026-12-04**. It has no addressee and names no
  project, developer or data center; it praises businesses that invest "without seeking tax
  abatements". The site files it as support for the project. The letter itself does not say so.

What the letters show:

- `[inference]` **Three of the four were written in early September 2026.** That is a month before
  the earliest press account in this register (WDN, 2026-10-08) and before Bloomfield's 2026-10-05
  briefing to Council (§1.2a). Those three are addressed to Council.
  - They are dated 09-03, 09-04 (by file metadata) and 09-08. Council's executive session on
    "confidential information regarding economic development", which invited Bloomfield, was on
    **2026-09-08** (§1.2a).
  - The timing fits a session about CTS. It does not show one: the session's subject is unminuted.
  - Whether Council received the letters then, and whether they are in its record, is `[open]`.
- **CTS's local counsel is a WAEDC director.**
  - Michael Burton (Jauert & Burton) spoke at the December meeting as counsel "representing
    Colocation Technology Services & Duos Technology Group" (§Update 2026-12-18).
  - "MIKE BURTON" is a director on WAEDC's e-filed returns for the years ending 2023-09-30,
    2024-09-30 and 2025-09-30 `[verified]` as to the returns
    (`irs/202430269349200203_public.xml`, `irs/202423209349200142_public.xml`,
    `irs/202513049349200236_public.xml`).
  - WAEDC's letter lists "Michael Burton, Jauert & Burton LLP" among its directors, and its board
    page lists him too (`reference/whywapakoneta.com-waedc-board.html`, 2026-11-03) `[reference]`.
  - So the developer's counsel sits on the board of the intermediary that wrote in support of his
    client's project. That is a fact about seats. When Burton's engagement by CTS began, and whether
    WAEDC's board acted on its letter with him present or recused, are `[open]`. This register says
    nothing about whether anyone acted improperly.
- **The other signers are WAEDC directors too.** Pedersen is a director on all three returns, and
  Rex is listed in WAEDC's letter. So two of the three local letters come from WAEDC's own board,
  and the third is WAEDC's.
- **The letter's list leaves out the City officials.** It names eleven directors: Burton, Farley,
  Thornbury, Rex, Young, Jarvis, Davis, Pedersen, Walters, Bice and Place. It names neither Mayor
  Lee nor Council President Doll, who are directors on the FY2025 return (§1.7). Whether they left
  the board, recused from the letter, or were left off it is `[open]`.

### What this changes in the open list

- `BLOWDOWN-DESTINATION` narrows to an occasional glycol change-out. The receiving facility is
  still `[open]`.
- §1.1's "informational meetings" are held: three webinars and the 12-08 open house. The webinars
  are transcribed (§Update 2026-12-19 (webinars)).
- **To pull:**
  - Council's September 2026 minutes, for receipt of the letters;
  - the start of Burton's engagement;
  - the Ohio EPA air PTI for the gensets, once one is filed;
  - the ODNR species review;
  - the City's 2026 posting of the CUP application, when one exists.

## Update 2026-12-19 (webinars) — what the developer said in its three webinars

Source: the three recordings the developer's site links (channel "Project Apollo"), read from
YouTube's automatic captions. The caption files are shelved under
`data/documents/wapakoneta/reference/` (`project-apollo-webinar-{1,2,3}.<id>.en-orig.vtt`), and the
readable transcripts are under `webinars/`. A citation such as "W3 00:14:36" names the webinar and
the transcript paragraph that holds the words.

**Everything below is the developer's spoken account `[reference]`, read from machine captions.**
The captions drop and mishear words, so a figure is given only where the captions state it whole,
and a figure they cut off is marked `[open]`. No quotation has been checked against the audio.
Names follow the moderator's introductions. "Greg Pattin" is the captions' commonest spelling
(also "Patin", "Patene", "Patena"); no document in hand spells it.

### Who spoke

- **CTS:** co-founders Greg Pattin and Ruslan Zinurov. Pattin, by the moderator's introduction,
  has "25 years in the data center industry", "co-founded Edge Micro" and "led business
  development at T5 Data Centers" (W3 00:02:15). He names "QTS, T5 and Schneider Electric" as
  past employers (W2 00:06:40).
- **Duos Technologies Group:** CEO Doug Recker and Bill Radford, introduced as senior vice president
  of infrastructure (W2 00:04:28).
- **Kimley-Horn, "the project's civil engineering firm"** (W2 00:05:02), with a noise specialist
  ("Jake") and Patrick Lynn, the site's project manager. This is the first engineering firm named
  for the project. The Q&A says the engineering firm "will be identified to the City as the project
  advances" (Public Information q.1).
- An air-permitting consultant introduced as "Mike". The captions garble his surname and firm.
- **WAEDC's Josh Bloomfield** in Webinar 3, introduced as "here for them and not for the city or
  council" (W3 00:02:50).
- The moderator, Alyssa Miller, introduces herself as founder of iMiller Public Relations (W1
  00:01:45).

### Who pays and who operates: the spoken account is firmer than the written one

- "Duos Technologies Group, the project's capital partner and operator" (W3 00:03:27). The project
  will be "developed by us, CTS, and operated long term by Duos" (Pattin, W2 00:03:57).
- Asked "who is the money behind the project", Zinurov answered: "the capital behind the project is
  Duos Technologies Group … the capital is coming from them" (W2 00:46:23–00:48:05).
- The written Q&A says the facility "may ultimately be operated by CTS or by an end-user tenant"
  (Public Information q.5). So the developer's own publications disagree about the operator, and
  the operator stays `[open]` until an instrument names it.
  - `[inference]` A capital commitment of this size by Duos is the kind of fact its SEC filings
    would carry once it is material. Its Q3 2026 10-Q names no Ohio site (§Update 2026-11-17), so
    the next 10-K or 8-K is the place to look.
- Total capital: "we expect the total capital expenditures to be over $1 billion" (W3 00:04:34).
- "This is certainly our highest priority as a project in the country" (Pattin, W3 00:37:45).
- Tenants: "Customers are typically signed after approvals and are often confidential", but "the
  city will always know who the long-term operator is" (W1 00:16:47–00:17:22).

### The money: what the $50 million is made of

Pattin read the figures in Webinar 3 as "estimates which have been shared with city leaders". He
called the fixed payments "proposed terms, not approved terms", binding "only in the development
agreement" (W3 00:19:34).

- **Proposed payments, about $1.65 million a year for 10 years** (W3 00:14:36–00:15:41):
  - "a public safety payment of a half a million dollars a year … for police and fire equipment";
  - "a community improvement payment of $700,000 a year to the city's general fund for streets,
    sidewalks and parks";
  - minimum water and wastewater billing of "at least $225,000 each for water and sewer under the
    proposed minimums, totaling $450,000" (W3 00:21:15). Expected actual charges are "under
    $30,000 a year" (W3 00:15:08).
  - "$16 $17 million in all", "on top of all the property income and kilowatt hour tax we owe".
- **The City's estimated receipts** (W3 00:20:40–00:22:21):
  - kWh tax "about $1.1 million a year, an 82% increase over what the city collected in 2024". It
    "stays local only after annexation and municipal electric service".
  - "about $2.1 million a year in electric delivery margin".
  - Water and sewer at the $450,000 minimum.
  - The two payments, $1.2 million.
  - In total "about $4.9 million a year" (W3 00:20:07). The bottom line is captioned "the city
    share of property tax is approximately $5 million a year, a 16% increase over the city's 2024
    revenue excluding purchased power and about 49 million … dollars over 10 years" (W3 00:22:21).
  - "The city and its schools … receive more than $50 million over 10 years" (W3 00:20:07).
- `[inference]` **The parts add up to the City figure.** $1.1M + $2.1M + $0.45M + $1.2M = $4.85M a
  year, close to the "about $4.9 million". Ten years of that is about $49 million, and the schools'
  share of property tax would take it past $50 million. On that reading, the "$50 million over 10
  years" Zinurov offered Council (§Update 2026-12-18) is the developer's estimate of everything the
  City and schools would collect, ordinary taxes and utility charges included, with the $1.6–1.65
  million a year inside it.
  - **The webinar does not settle it.** Right after the $50 million, the moderator says "that's in
    addition to the community benefits that we just talked about" (W3 00:20:07), and no one
    corrects her. Pattin's bottom line is captioned as "the city share of property tax", which read
    literally is a property-tax figure, not a total (W3 00:22:21). A Whisper reading of the audio
    (`webinars/project-apollo-webinar-3.audio-0019-0026.whisper.md`, §Update 2026-12-20) hears both the same way, "in addition to the community benefits" and
    "the city's share of property tax", so neither is a caption error. It also hears the list that
    leads to the bottom line: the kWh tax, utility revenue, the water and sewer minimums, and the
    payments. That is a total presented under a property-tax label `[inference]`. So whether the
    payments sit inside the $50 million or on top of it, the minutes' "part of or on top" question,
    stays `[open]` until the plan as written settles it.
  - If they are inside it, the money that exists only because of the plan is at most about $16.5
    million over 10 years. It is less by whatever the water and sewer minimums would have collected
    for actual use anyway. The developer expects that use to cost "under $30,000 a year", so the
    deduction is up to about $0.3 million over 10 years, on the developer's own expectation.
- **Checks the figures invite `[open]`.**
  - The City's 2024 kWh tax: an 82% increase to $1.1 million implies about $1.34 million collected
    in 2024 `[inference]`.
  - The City's 2024 revenue net of purchased power: 16% of it is about $5 million, which implies
    about $31 million `[inference]`.
  - Both can be checked against the City's 2024 financial report.
  - The "$2.1 million … delivery margin" is earned on a customer that, by the same account, uses
    none of the City's lines or substations (next section). What that margin pays for is the same
    `[open]` question as §Update 2026-12-19's City-system work.
- **What is not taxed.** "In Ohio only land and buildings are taxed"; the servers, storage and
  network equipment are not on the property-tax bill (W3 00:22:55). No school-district figure is
  given; the county auditor sets it.
- **The state sales-tax exemption.** "We have not applied for the state data center sales tax
  exemption", and Ohio "paused any new applications for that exemption on June 1st" (W3 00:18:29).
  The county figure that follows is read from the audio in §Update 2026-12-20: "about 17 million
  dollars" at "the county's 1.5 percent rate" on the IT equipment, "assuming that the state's
  exemption doesn't apply" (W3 00:24:02, `webinars/project-apollo-webinar-3.audio-0019-0026.whisper.md`).
- **No incentives.** "No property tax abatement", including a CRA abatement; no TIF, grants, fee
  waivers or City-funded roads, water lines or power. "We intend to put these commitments in the
  development agreement" (W3 00:14:02–00:14:36).

### Power

- The site is "adjacent to an existing AEP substation". AEP's feasibility study is said to confirm
  the transmission system "can handle the 50 megawatts", and "we do need to build a new substation"
  (W2 00:06:40–00:07:15). In Webinar 1, the study "identified no improvements required to … the transmission
  system" (W1 00:31:43). The study is still not in hand `[open]`.
- "We're connecting to AEP's 138 kV transmission system. We will be separately metered so we don't
  use any of the city's electric lines or the city's substation", and "we buy our own electricity
  on the wholesale market … as a delivery service customer" (W3 00:16:49–00:17:56). The electric
  service agreement would carry "minimum charge provisions".
- **Backup generation.** Diesel generators that "carry the entire load of the facility" in an outage
  (W2 00:09:27). They are tested "15 minutes every other week", half the fleet at a time, on
  weekday mornings and not at full load (W2 00:30:33–00:31:37). That squares with the Q&A's "30
  minutes or less a month" per unit. Ohio EPA's air permit is needed before they run, "that permit
  actually sets the emission limits" and the run hours (W2 00:32:43).
- **No on-site generation.** "We're not planning to develop any on-site or behind the meter
  generation to support the data center operations." Zinurov adds that "another … potential project in the area" has approached them
  about converting "the city's wastewater into electricity", in "very preliminary discussions" (W2
  00:34:20–00:34:52). This is the Q&A's Electricity q.4 in his own words, and it still names no
  one (`[inference]`, §2a).
- **Curtailment.** If the utility needs load reduced in hot weather, "we'll have it in our
  contract" (W2 01:00:38).

### Water and cooling

- The loop fluid is "mostly water, 70 or 80%", with propylene glycol and a corrosion inhibitor
  (W2 00:16:37). "There's no PFAS involved with it at all" (W2 00:59:33).
- **How often it is changed.** "the water stays in for … 10 years" (W2 00:13:50). When drained "once
  every 10 years or … as conditions warrant", it is "collected … in a vac truck or a tanker truck and
  it goes out under a waste manifest to an approved … disposal facility" (W2 00:17:46–00:18:18). The Q&A says
  "typically several years apart". Either way it is a rare event, and the receiving facility is
  still unnamed (lead `BLOWDOWN-DESTINATION`).
- **Free cooling.** In cold weather the equipment uses outside air, "probably as much as six months"
  of the year (W2 00:13:18).
- **The daily figure.** The moderator's summary is "a 5,000 gallon ceiling" for restrooms and break
  rooms (W2 00:19:57). The Q&A's own ceiling is 5,000–10,000 gal/day, so the summary is the lower
  end of it.

### Noise, light, and the neighbours

- **The proposed limit is 70 dBA at the property line, generators included.** "What we are going to
  include in our initial application is a noise limit of 70 dBA at the project property line" (W2
  00:23:59). "That includes the generators … that is including when the generators are running"
  (W2 01:02:16).
  - "The city … does not have … a noise limit associated with industrial zoning", so the 70 dBA is
    the developer's own proposal (Zinurov, W2 00:52:26).
  - `[inference]` The Q&A's preliminary estimate is "about 60 decibels at the property line" (Noise
    and Lighting q.1). The proposed limit therefore leaves 10 dB of headroom over the developer's
    own estimate. The Q&A's promised "numeric property-line sound limit" is 70 dBA, not 60.
- **The neighbours, as the engineers describe them.** "A paper mill site to the south" and "a major
  interstate to the east" (W2 00:26:40); residents "to the north" (W2 00:51:54); and a greenhouse
  "right next door" whose lights a resident said turn the sky red (W2 00:52:58).
- **Lighting.** Security lighting only. Fixtures are capped at 20 ft without a variance, held to
  1 foot-candle across the site and at the property line, and shielded along the line (W2
  00:41:27–00:42:00).
- **EMF.** "No new transmission lines are being built", and EMF measurements will be taken before
  construction and after energization (W2 00:44:11).

### Land and approvals

- **"Three approvals are required. Annexation with the city, M3 industrial zoning, and a conditional
  use permit"**, plus a development agreement (Pattin, W1 00:17:57).
  - That settles one `[open]` item from §Update 2026-12-18 in the developer's own words: a
    rezoning to M-3 is needed. Ord. 2024-48 admits a data center only as an M-3 conditional use
    (§2, lead `ORD-2024-48-TEXT`), so the 30 acres are not M-3 today.
  - The Q&A names only the CUP and Burton named annexation, a CUP and a development agreement; this
    is the first full list.
- **The land.** "The land is privately owned" (W1 00:14:01), and was "a beautiful 30 acre site …
  listed for sale" (Bloomfield, W3 00:06:17). The project is two single-story buildings of 36,000 sq
  ft each, 25 MW each (W1 00:07:22; W2 00:03:21).
- **Bloomfield on the 2024 zoning change.** The City "did update their industrial zoning to define
  data warehousing and make that a conditional use … for this exact process to play out" (W3
  00:10:44). That matches §2's reading of Ord. 2024-46 and 2024-48.
- **Expansion.** "Any future phases would need its own application and the same approval process"
  (W1 00:14:34). Recker: "You're not going to see me come back and ask for 100 acre[s] … that's not
  my model" (W1 00:25:35). Neither is a binding limit (lead `CTS-200MW-CEILING`).

### CTS is a WAEDC investor

- **"We recently joined the local economic development council as an investor"** (Pattin, W3
  00:32:45) `[reference]`.
  - So by the developer's account CTS funds WAEDC, as well as its counsel sitting on WAEDC's board
    (§Update 2026-12-19, lead `CTS-COUNSEL-ON-WAEDC`).
  - WAEDC is the intermediary that briefed Council on the project and wrote to Council in support.
  - When CTS joined, at what level, and whether before WAEDC's September letter, are `[open]`.
    WAEDC's FY2026 return (year ending 2026-09-30) would list contributions only in aggregate, so
    this may not surface there.
  - This register says nothing about whether anyone acted improperly.

### Jobs

- "20 to 30 full-time jobs" (Bloomfield, W3 00:11:51). Recker: "anywhere from 30 to 50 jobs just
  depending on how the facility grows" (W3 00:36:37).
- An average salary of "around $80,000 per year" (Zinurov, W3 00:33:51).
- About 12 months of construction, with bids favouring local and regional contractors and a
  contractor information session "early next year" (W3 00:26:12–00:26:46).
- Talks with Apollo Career Center on "a joint training program" (W3 00:30:03).

### What this changes in the open list

- **The $50 million is probably a 10-year total, not a separate fund.** The developer's arithmetic
  puts the proposed payments inside it; the moderator's gloss puts them on top (`[inference]` and
  `[open]` above). The plan as written, or the audio, would settle it.
- **M-3 rezoning is a stated step**, so the open list needs Council's or the Planning Commission's
  rezoning file when it exists.
- **The operator** is "Duos" in every spoken account and in none of the written ones.
- **CTS is a WAEDC investor by its own account.**
- **To pull:**
  - Duos's next 10-K or 8-K, for the capital commitment (the November 8-Ks are read in §Update
    2026-12-20);
  - the City's 2024 financial report, for the kWh-tax and revenue baselines;
  - the AEP feasibility study;
  - the electric service agreement, when it exists.

## Update 2026-12-20 — Duos's November SEC filings and the December press

Sources: two Duos exhibits fetched from EDGAR and shelved under `data/documents/wapakoneta/sec/`
(sha256 and EDGAR URLs in that shelf's `filename-map.yaml`), and three press reports linked at the
end of this section. What Duos's officers said in a filing is `[verified]` as to the filing. What
the press reports, and what anyone says about the project, is `[reference]`. **Still no
instrument:** no development agreement, benefit plan or annexation petition has been published, so
`facilities=()` stands.

### What Duos told the SEC in November

EDGAR's full-text search finds no Duos filing that names Wapakoneta, Auglaize, Short Road, "Project
Apollo" or Colotech. Duos filed three 8-Ks after its Q3 10-Q (2026-11-17, -18 and -24); two bear on
this site.

- **The earnings call (8-K 0001079973-26-001549, filed 2026-11-17, `0001079973-26-001549/ex99x2.htm`).**
  Recker says Duos sells "the community first before we actually engage in the land", and then
  "There is one site where we have a final buy-in; I believe that's mid-December in Ohio. And that's
  one of our larger sites." `[verified]` as to the filing.
  - `[inference]` **That is most likely Wapakoneta.** It is in Ohio, Duos was due before Council in
    December, and the webinars name Duos as the capital partner. The call names no town, so another
    Ohio site is not excluded `[open]`.
  - **No mid-December decision happened.** The December meeting took no motion (§Update 2026-12-18),
    and the Council president told the Lima News that an agreement needs three public readings. Asked
    whether Council would request one by its next meeting, he said probably not. Recker's timetable ran
    ahead of Council's.
- **The investor deck (8-K 0001400253-26-000032, filed 2026-11-18, `0001400253-26-000032/ex99x1.htm`).**
  - "Duos develops and operates modular AI colocation sites of 1 to 20 megawatts", and "We own the
    building. Our customers bring the compute."
  - A "1 – 20 MW TARGET SITE SIZE" in "Tier 3 and Tier 4 markets", and "100+ MW IDENTIFIED
    OPPORTUNITIES … No commitments assumed."
  - "Duos per MW Build $6.5M", against "$10 - 12M" for others.
  - `[inference]` Project Apollo as described (two 25 MW buildings, 50 MW) is above that target
    size, which fits Recker's "one of our larger sites".
- **What this does to the operator question.** Duos's own filed model is owner and operator. That
  agrees with the webinars and with Patel's statement to Council, and not with the written Q&A's
  "CTS or … an end-user tenant". The weight now falls on Duos `[inference]`. No filing names the
  Ohio site, so the operator of *this* facility stays `[reference]` until an instrument names it.
- **The capital figures do not reconcile `[open]`.** At $6.5 million per MW, 50 MW is about $325
  million `[inference]`. The press reports "$600 million" (Lima News, 2026-12-08 and 12-09), and the
  webinar says "over $1 billion". The deck's figure is for the building, power and cooling; its
  customers bring the computers. So the larger totals may include the tenant's equipment or later
  phases `[inference]`. The record does not say which.

### The December press

- **Lima News, 2026-12-08 (Deesarine Ballayan).** Council met "Monday night". Recker "was listed as
  a guest petitioner … but did not appear", and Patel spoke for him.
  - The text names "Chris Talowsky" as "lawyer for both companies"; the same article's photo caption
    and the minutes name Mike Burton. *Corrected 2026-12-22:* this line used to say Talowsky
    appears nowhere else in the record. The December minutes (p. 3) record "Ms. Chris Talowsky"
    speaking **against** the project (§Update 2026-12-22).
  - **She is not the companies' lawyer `[reference]`.** The requester reports learning this from
    her directly, at a community meeting on 2026-12-19. That is a first-hand account, not a
    document. With the photo caption and the minutes both naming Burton, the article's attribution
    is most likely an error `[inference]`. So the statement the article reports in her name, that
    "the next step is a written agreement", has no known speaker `[open]`. A correction from the
    Lima News would be the instrument.
  - Council President Doll: an agreement would be reviewed "three times publicly before taking steps
    toward annexation". He also says the companies "may choose to pass on building in Wapakoneta if
    a decision is not made by November". The article gives no year `[open]`.
  - An opposing residents' group reports an online petition with 904 signatures, by its own count.
- **Lima News, 2026-12-09 (Peter Bonasso).** The open house was "Tuesday at Wapakoneta High School".
  Patel is "Duos Tech's chief operating officer". He calls no tax abatement and no non-disclosure
  agreements two of Council's "conditions", and says of them, "I'm quite confident we meet it."
- **WLIO, 2026-12-08 (Todd Cummins).** "two 25-megawatt data center buildings on 30 acres in the
  industrial park on Short Road". Radford is "chief technology officer of Duos Technologies Group",
  where Webinar 2 introduces him as senior vice president. He says Duos will put "as much as $1.65
  million every year into funds for the city directly". That is the payments figure again, and it
  does not say whether the payments sit inside the $50 million.
- **The December meeting's date now leans to 2026-12-07.** The Lima News reported Council on "Monday
  night" (12-07) in a story dated 12-08, and placed the open house on Tuesday (12-08). That agrees
  with the agenda and the City's file name, and outweighs the inference in §Update 2026-12-19, which
  rested on the minutes' own header. A minutes header that borrowed the open house's date and venue
  would explain the conflict `[inference]`. The City's confirmation is still the instrument `[open]`.

### What this changes in the open list

- **The $50 million.** Still `[open]`. No benefit plan or development agreement has been published.
  The Lima News reports a written agreement as "the next step". Who said it is uncertain (above),
  and Council has not asked for one.
- **The operator.** Leans to Duos on Duos's own filed model. It stays `[reference]` for this site.
- **The county sales-tax passage** (W3 00:24:02). Read from the audio; see §Update 2026-12-20
  (audio) below.
- **To pull:**
  - the development agreement, when Council requests it, and its three readings;
  - the City's confirmation of the December meeting date;
  - Duos's FY2026 10-K, which should name its larger committed sites;
  - a Lima News correction of the Talowsky attribution, if one runs.

### Sources

- <https://www.sec.gov/Archives/edgar/data/1396536/000107997326001549/ex99x2.htm>
- <https://www.sec.gov/Archives/edgar/data/1396536/000140025326000032/ex99x1.htm>
- <https://www.limaohio.com/news/2026/12/08/wapak-residents-split-on-data-center/>
- <https://www.limaohio.com/top-stories/2026/12/09/wapak-data-center-developers-field-resident-concerns/>
- <https://www.hometownstations.com/2026/12/08/data-center-developers-discuss-project-apollo-with-wapakoneta-residents/>

## Update 2026-12-20 (audio) — the county sales tax, read from the recording

The captions for Webinar 3 garble the county sales-tax passage. The audio of 00:19:30–00:26:00 was
read by a local Whisper model and is filed as `webinars/project-apollo-webinar-3.audio-0019-0026.whisper.md`, with the audio's hash and the model settings. It
is still a machine reading, not checked by a person. Where it and the captions agree on a figure,
the figure is twice-read by machine, not verified. The speaker's account is `[reference]`.

- **What is said.** "during construction there is no sales tax on materials and equipment bought
  for the project and on the and its it equipment as we talked about at the county's 1.5 percent
  rate we estimate about 17 million dollars on all of the it equipment server equipment etc
  assuming that the state's exemption doesn't apply" (00:23:57–00:24:26). Then "a one-time permit
  tap and connection fees". The captions carry the same two figures, "1.5%" and "$17 million".
- `[inference]` **The $17 million is what the exemption would forgo, not a promised payment.** The
  sentence opens by saying there is no sales tax on the project's purchases, and the $17 million is
  conditioned on the exemption not applying. The developer has not applied, and Ohio paused new
  applications on June 1st (W3 00:18:29). So the $17 million is due only if the project buys its
  IT equipment without the exemption. Which way that falls is `[open]`.
- `[inference]` **It implies about $1.1 billion of IT equipment.** $17 million at 1.5% is about
  $1.13 billion. That is close to the "over $1 billion" capital figure (W3 00:04:34), and far above
  the $325 million that Duos's $6.5 million per MW build cost gives for 50 MW (§Update 2026-12-20).
  The two readings fit if the billion is mostly the tenant's computers, which Duos's model leaves to
  the customer. Whether the developer or its tenant would pay that tax is not said `[open]`.
- **It is not in the $50 million.** The $50 million comes before it, in the City's and schools'
  account (00:20:04). The county figure is a separate, conditional estimate `[inference]`.
- **What the audio confirms elsewhere.** The moderator's "in addition to the community benefits"
  (00:20:12) and "the city's share of property tax" in the bottom line (00:22:23) are spoken that
  way. They are not caption errors (§The money, above). The $50 million question stays `[open]`.

## Update 2026-12-20 (public checks) — what the public sources show without a records request

A pass over the online public sources that could name the operator, the land or the meeting date.
Two City Council meetings the shelf lacked are added to `governance/` (10-19 and 11-02, agenda and
minutes each; hashes and source URLs in that shelf's `filename-map.yaml`). They are image-only and
were read by OCR at 300 DPI. Residents' addresses in them are not repeated here.

### Nothing names the operator or the land yet

- **County parcels.** Auglaize County's parcel layer (`BasemapServices/Parcels_and_Addresses_2019`,
  queried 2026-12-20) records transfers through 2026-12-17. No parcel's owner or mailing name
  matches Duos, CTS, Colocation or Apollo, and no Short Road parcel has changed hands since 2025.
  So no land has passed to the developers on the county record `[reference]`. An option or a lease
  would not show on this layer `[open]`.
- **Ohio EPA.** Its eDocument search holds 64 Auglaize County air-permit documents dated 2026, every
  one for an existing facility. A statewide full-text search for "Duos" returns nothing dated after
  2025. **No air permit to install has been filed for the generators** `[reference]`.
- **Ohio Secretary of State.** The business search sits behind a bot check this pass could not, and
  did not try to, get past. The requester ran it by hand on 2026-12-20, for Duos Technologies, Duos
  Edge AI, Colocation Technology Services and CTS Infrastructure, and reports that **no entity has
  been registered** `[reference]`. That is the requester's search, not a captured record.
  - `[inference]` A company from another state normally registers in Ohio before it does business
    here, so neither developer has yet taken that step. That fits the City's "only information
    gathering", and the absence of any land transfer or permit.
  - A project company under another name (an "Apollo" LLC, say) would not show in a search by these
    names `[open]`. Re-run the search when a development agreement names its parties.
  - CTS's identity therefore cannot come from Ohio yet. Its home-state record (South Carolina is
    the only state its site names) was the next instrument.
- **South Carolina Secretary of State.** Its business search asks for a CAPTCHA, so the requester
  ran it by hand on 2026-12-20, for Colocation Technology, CTS Infrastructure and CTS SC Holdings,
  and reports that **no entity is registered there either** `[reference]`. Again the requester's
  search, not a captured record.
  - `[inference]` South Carolina is named on CTS's site, not shown to be where it was formed, so
    the absence there does not make CTS unregistered anywhere.
  - The one address on the record is the 11-16 minutes' "909 Corporate Drive, CA" (§2026-11-16).
    If "CA" means California, that state's business search was the next instrument; it may also
    be a transcription of something else `[open]`.
- **California Secretary of State.** Its bizfile search is behind bot protection, so the requester
  ran it by hand on 2026-12-20, for the same three names, and reports that **no entity is
  registered there either** `[reference]`. Again the requester's search, not a captured record.
  - `[inference]` So "CA" on the minutes does not lead to a California LLC under any of these
    names. What "909 Corporate Drive, CA" refers to stays `[open]`; the minutes are the only
    record of it, and a clerk's summary.
  - Three states have now come back empty (Ohio, South Carolina, California). Delaware, where many
    LLCs form, is the remaining candidate; its free search gives names only `[open]`.
  - Duos's agreement with "CTS Infrastructure LLC" to buy "CTS SC Holdings LLC" (§Note 14 above)
    would name each party's state of formation, if Duos ever files it as an exhibit `[open]`.
- **SEC EDGAR, 2026-12-20: the agreement is not filed.**
  - EDGAR full-text search over 2025-01-01 to 2026-12-20 finds "CTS SC Holdings" and "CTS
    Infrastructure" in one filing only, the Q3 10-Q (0001079973-26-001535) already read, and
    "Colocation Technology Services" in none `[verified]` as to the search.
  - That 10-Q's exhibits are the four officer certifications (31.1, 31.2, 32.1, 32.2); the agreement
    is not attached `[verified]`.
  - Duos's filings after the 10-Q are the 8-Ks of 11-17 and 11-18 (shelved) and of 11-24
    (0001079973-26-001557). The 11-24 one furnishes a press release on ringing the Nasdaq opening
    bell and an updated 2026 outlook; it does not mention CTS, the acquisition, Ohio or Apollo
    `[verified]`. No 8-K reports the agreement under Item 1.01.
  - `[inference]` Duos did not treat the $10.0 million agreement as a material definitive agreement
    to report on its own, so it may surface only at closing or as an exhibit to a later annual
    report.

### The Council record, October and November `[verified]` as to the minutes

- **2026-10-19.** Three residents spoke against the project; one asked for "a moratorium" and posed
  sixteen questions. SSD Price said "the six-week timeline noted at last council meeting was in
  reference to the company's informational campaign to the public, not to a decision-making
  timeline", and that "there have been no negotiations or approvals, only information gathering".
  He added that data centers "could potentially be placed in areas surrounding the city limits, but
  with no benefits to the city". Councilman Sheipline said councilors "will not move forward with a
  project if the citizens of Wapakoneta are in opposition."
- **2026-11-02.** A resident played an audio recording of a data center and asked for a decision
  timeline. President Doll answered that "a formal ordinance would need to be presented to Council
  for consideration and it would be read three times prior to a vote". That matches what he told
  the Lima News in December.
  - **§1.7's tip, checked.** The tip said the Mayor did not acknowledge a speaker on data centers at
    this meeting. The minutes record the speaker heard twice (as a guest petition and under
    miscellaneous business), and answered by Doll, Dunlap and Price. They record no exchange with
    the Mayor either way. Minutes summarize, so the claim is not disproved. It is unsupported by
    the record `[open]`.

### The December meeting's date

- The City's Council page says Council "holds its meetings on the first and third Mondays of every
  month". 2026-12-07 was the first Monday, and 12-08 a Tuesday.
- With the agenda ("DECEMBER 7, 2026 … at Wapak High School") and the Lima News ("Monday night"),
  three sources now put the meeting on 12-07 against the minutes' header alone `[inference]`.
- The minutes of the next meeting will approve the December minutes by date. The 12-21 agenda was
  not posted on 2026-12-20 `[open]`.
- The City's audio recordings, which its Council page links on archive.org, stop in 2015. They do
  not reach this meeting.

### What this changes in the open list

- The 11-02 minutes are pulled, and the tip is checked as far as minutes can check it.
- The operator, the land and the generators' air permit are each still unfiled, which is
  consistent with the City's account of "only information gathering".
- **To pull:** the 12-21 agenda and minutes (the December date, and any development agreement on
  first reading); CTS's state of formation (Delaware, now that Ohio, South Carolina and
  California are empty), and
  the Ohio SOS search again once an agreement names its parties; an Ohio EPA air permit, once one
  is filed.

## Update 2026-12-22 — the 12-21 agenda, and an archived copy of the City's statement

### Council's 2026-12-21 agenda: nothing on the project to vote on

The City's document library now holds the 12-21 agenda (`governance/12-21-2026-Agenda.pdf`,
image-only, read from the rendered page). No minutes were posted on 2026-12-22, and a web search
found no press on the meeting. An agenda shows what was scheduled, not what was said or done.

- **No data-center legislation was scheduled `[verified]` as to the agenda.** Its six items are
  temporary appropriations (Ord. 2026-61, third reading), a park trust fund closure (Ord. 2026-63,
  second), and four first readings: pay ranges (Ord. 2026-64), an additional half-percent income tax
  and its submission to the voters (Res. 2026-65 and Ord. 2026-66) and street-fund transfers
  (Res. 2026-67). None names a data center, a development agreement, a rezoning or an annexation.
  - That agrees with President Doll's "probably not", to the Lima News, on whether Council would
    request an agreement by this meeting. A motion from the floor would not show on an agenda
    `[open]`.
  - `[inference]` By Doll's account an agreement ordinance is read three times before a vote. None
    appears in the Council records read here through 12-21. So unless Council suspends the readings,
    the earliest vote is at the third meeting after this one.
- **Ten guest petitions are listed.** They include Mike Burton, who spoke in December as counsel for
  CTS and Duos, and Josh Bloomfield of WAEDC. Alan Davis is also listed; WAEDC's president has that
  name, and the agenda gives no affiliation `[inference]`. No one is listed under CTS's or Duos's
  name. The agenda does not give anyone's subject.
- **The income-tax items are not tied to the project.** Neither title mentions it, and nothing in
  hand links them. Do not present the tax as caused by, or an alternative to, the developer's offered
  payments.
- **The December meeting's date is still `[open]`.** The agenda says only "APPROVAL OF PRIOR MINUTES",
  with no date. The 12-21 minutes are the instrument.

### Chris Talowsky spoke against the project

The December minutes (p. 3) record: "Ms. Chris Talowsky … voiced her opposition to Project Apollo",
citing electricity rates, water supply and the City's means to enforce violations, and asking for a
public vote `[verified]` as to the minutes. So the City's own record contradicts the Lima News's
"lawyer for both companies", and no longer only the requester's account of 2026-12-19. The minutes
name Burton as the companies' counsel. The 12-21 agenda lists Talowsky again as a guest petitioner. Who
told the paper that "the next step is a written agreement" stays `[open]`.

### The City's statement has an archived, dated copy

- **WLIO, 2026-10-14 (Todd Cummins)** reprints the City Administration statement. The page's own
  `datePublished` is 2026-10-14T20:41:54Z, and the Wayback Machine captured it the same evening
  (2026-10-14T23:50:53Z). Compared word by word, the live page, the archived page and this
  register's paste agree; WLIO leaves out only the closing "Thank you, City Administration".
  - This settles that the paste is faithful, and that the wording was public by 10-14. The paste
    itself shows it was up by 10-12. The exact post date, and any later edit, stay `[open]`.
- **SSD Tyler Price to WLIO `[reference]`.** On the AEP result: "we have that information, which makes
  it somewhat possible from that standpoint." The City was still "in the process of gathering"
  information. That is the City's description of the study; the study is still not in hand.

### What this changes in the open list

- **Done:** the 12-21 agenda; an archived copy of the City's statement.
- **To pull:** the 12-21 minutes, for the December date and for anything said or moved on the
  project; Council's January agendas, for an agreement on first reading. The rest of the
  2026-12-20 list stands.

### Sources

- <https://files-backend.assets.thrillshare.com/documents/asset/uploaded_file/5500/Cow/f599e703-9b6e-4178-97cb-8280bd19c0aa/12-21-2026-Agenda.pdf>
- <https://www.hometownstations.com/2026/10/14/wapakoneta-shares-information-about-potential-data-center-development/>
- <http://web.archive.org/web/20261014235053/https://www.hometownstations.com/2026/10/14/wapakoneta-shares-information-about-potential-data-center-development/>

## Appendix — the City's statement, as pasted (2026-10-12)

This is a transcription supplied by the requester, **not a capture**. Facebook's obfuscated
timestamp header is omitted, the body is otherwise verbatim, and paragraph breaks are condensed. It
was kept here because no archived copy existed. WLIO's archived 2026-10-14 reprint now matches it word
for word, except the closing sign-off, which WLIO leaves out (§Update 2026-12-22). Cite the post or
that reprint, never this appendix.

> City Administration would like to provide an update about the potential development of a data
> center in our community and where it currently stands.
>
> To start, the City has not entered into negotiations with the developer, Colocation Technology
> Services (CTS), approved any part of the project, or made any commitments to the development. CTS
> has also not submitted requests for annexation, conditional use approval, or other
> project-related approvals. All of the known information comes from discussions with WAEDC and
> preliminary questions the city has asked WAEDC and CTS.
>
> For a little context, The Wapakoneta Area Economic Development Council (WAEDC), a separate entity
> from the city, works with businesses interested in locating or expanding in our community. Over
> the past few years, WAEDC has received several inquiries about potential data center projects.
> Recognizing this growing interest, City Council passed legislation in 2024 making data centers a
> "conditional use," requiring additional review and approval before one could locate here.
>
> City Administration also made it clear to WAEDC that any potential data center project should be
> discussed openly, allowing residents to learn about the proposal, ask questions, and share
> concerns before decisions are made. WAEDC agreed with this approach and with evaluating each
> project on its own merits.
>
> CTS approached WAEDC about the possibility of developing a smaller sized data center in the
> industrial park. During early conversations between WAEDC and CTS, they also agreed to open and
> transparent discussions with the public, as that was made clear to them when they submitted their
> request.
>
> The City has been aware of this potential project for a few months. However, much of that time
> was spent exploring preliminary questions and waiting for responses about electric service and
> whether existing infrastructure could support a facility requiring 50 megawatts of power. We
> believed it was important to determine whether the project was even feasible before considering a
> more detailed proposal.
>
> As part of that work, the City requested an initial feasibility study with American Electric
> Power (AEP). The results indicated that the facility could be served without improvements to
> AEP's existing infrastructure. The proposed arrangement would establish a new connection directly
> to an AEP electric line rather than supplying power through the City's existing electric
> distribution system.
>
> Based on our utility structure, CTS would also be considered a Delivery Service Customer, meaning
> it would purchase electricity through separate contracts with American Municipal Power (AMP),
> independent of the City's existing power supply contracts. This arrangement applies to large
> electric customers with demands exceeding 10 megawatts and would keep the facility's power
> purchasing separate from that of the City's other customers.
>
> Regarding water usage, CTS has indicated it would use a closed-loop cooling system requiring
> approximately 5,000 to 10,000 gallons per day. For comparison, the EPA estimates an average person
> uses about 80 gallons daily. While this may sound significant, the City's water treatment plant is
> designed to handle millions of gallons per day, currently treats more than a million gallons
> daily, and already serves customers with substantially higher water demands. Based on the
> estimates provided, this facility's water usage would be well within the capacity of our existing
> system and is not expected to present a concern.
>
> CTS has also indicated that wastewater would primarily come from normal restroom use. Water from
> its cooling system would not be discharged into the City's sewer system but would instead be
> periodically removed and properly disposed of off-site.
>
> The proposed location is within an existing industrial park, where CTS anticipates noise levels
> similar to other industrial operations. Their estimate is that the noise will be approximately 60
> decibels at their property edge, which is around the same sound level of a window air conditioner.
>
> Again, all of this information is preliminary. It reflects what is currently known or has been
> provided by CTS and does not mean every question has been answered or that all information has
> been independently verified. The most important factor with all of the utilities would be
> ensuring that they remain whole and that utility revenue generated by the facility would more
> than cover any service costs, so that no costs could ever be subsidized to other residents or
> businesses. That will require additional due diligence, if the project moves forward.
>
> We understand that data centers have raised concerns in communities across the country, including
> our surrounding area. Questions about electricity, water, infrastructure, noise, environmental
> impacts, and long-term community effects are reasonable and deserve consideration.
>
> Surrounding communities' experiences can help us identify important questions, but data centers
> can differ considerably in size, design, operations, and utility demands. We believe it is
> important to learn from those experiences while evaluating this particular proposal based on its
> own facts and circumstances, rather than assuming that what happened elsewhere will necessarily
> happen here.
>
> Our responsibility is to understand both the concerns and potential benefits, ask questions,
> verify information, and fairly evaluate the company, the proposed location, and what the
> development would mean for Wapakoneta. We recognize that residents may have different opinions,
> and those perspectives deserve to be heard.
>
> CTS has expressed a willingness to provide public presentations and answer questions as more
> information becomes available. City Council and Administration will be learning about much of the
> proposal alongside the community. The preliminary work completed over the past few months was
> intended to answer basic feasibility questions for our own infrastructure, not to evaluate the
> entire project or make decisions outside of public discussion.
>
> Administration's goal is not to approach this project with a predetermined outcome, either for or
> against it. We want to give it the same fair consideration we would any other industrial
> development, with additional attention to public input given the mixed information surrounding
> data centers.
>
> A fair review does not mean overlooking concerns or assuming benefits. It means understanding
> both, asking questions, and making decisions based on facts rather than assumptions. Our
> responsibility is to consider what is best for Wapakoneta and its residents, both today and in the
> future.
>
> In the coming weeks, CTS will be holding informational meetings, open to the public, prior to
> submitting any development requests to the City. We encourage all those interested to attend and
> get answers to the questions and concerns you have.
>
> Thank you,
> City Administration
