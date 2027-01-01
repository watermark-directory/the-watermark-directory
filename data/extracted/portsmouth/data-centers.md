# Portsmouth / Scioto Co., OH — Data-Center Activity Register

Discover-and-pin register for the Portsmouth watershed point (the Ohio River mainstem in Scioto
County, above the Scioto confluence — HUC8 05090103). Status **as of 2026-12-31** (#484, #2256, #2369). Tags
are BOSC evidentiary discipline: `[verified]` = cited primary/government source, `[reference]` = secondary source or a party's own
self-report (leads only, never a finding), `[inference]` = arithmetic or pattern from cited inputs,
`[open]` = not found in any public source yet. Unlike most tracking-site registers, **this one rests
partly on instruments the corpus already holds**: the Project Dazzler permit file under
`data/documents/permits/dazzler-permits/` (extracted to `data/extracted/permits/dazzler-permits/`),
the Tilted Gate LLC SOS registration, and Ohio EPA's final air permit-to-install P0140356
(`data/extracted/oepa/portsmouth/P0140356.pti.yaml`). Everything else is cited by URL. Nothing here is
fabricated; every figure is cited or marked `[open]`.

**The finding is a campus under construction whose filings name Google as construction manager.**
The applicant on every permit document is Tilted Gate LLC. Its stormwater applications give its own
address as 1600 Amphitheatre Parkway, Mountain View, and its December 2026 wetland reports list
"Construction Manager: Google" `[verified]`. No instrument the corpus holds names Google as owner,
tenant or party. See "Update 2026-12-28", which is current where it differs from the text below it.

**Open questions live on the leads board** (`data/site/portsmouth/leads.yaml`, #2256): the end
user, the permit addressee, the deeds' contents, expansion cooling, water commitments, interconnection, the
wetland sediment and fence reports, the Corps permit, which parcels carry which halls, why the roll and the recorder disagree, and the
abatement terms. Each is a question, not a finding.

## Disambiguation guardrail — run first, always

- **"Portsmouth" in "PORTS" is not this site.** The DOE Portsmouth Gaseous Diffusion Plant
  ("PORTS"), and the SB Energy "PORTS Technology Campus" and its FAST-41 entry (whose dashboard
  slug is `portsmouth-data-center`), are in **Pike County**, at Piketon. They belong in
  `data/extracted/piketon/data-centers.md`, not here. `[verified]` — the Permitting Council release
  places that project in Pike County.
- **Project Dazzler is in Green Township, Scioto County**: "West of U.S. Route 52, east of the Ohio
  River, south of County Road 7 (Jr. Furnace Powellsville Road), Green Township, Scioto County,
  Ohio" (`data/extracted/permits/dazzler-permits/4071697.epa.yaml`), at about 38.6067, −82.8392 in
  the USACE public notice (`4081910.epa.yaml`). Its mailing address is Franklin Furnace (45629),
  not the City of Portsmouth. `[verified]`
- **"Green Township" is ambiguous statewide.** Clark County has one (the Springfield register's
  Peacock Rd rezoning). Scioto's is the only one in this register.
- **Tilted Gate is a sibling shell of the Lima Bistrozzi cluster, not evidence about Lima.** It
  shares the registered agent (CSC), the organizer (Michael Montfort) and the engineer (EMH&T) with
  the Lima-side entities (`docs/DOSSIER.md` §8). A shared fingerprint is an `[inference]` about the
  network; it does not move any Lima claim, and no Lima claim moves it.
- **Not every Google–AEP Ohio filing is Dazzler.** RTO Insider (2026-11-24) reports a Google /
  Ohio Power filing for 24 MW and ~$10M of transmission upgrades; it concerns a Google "CLB"
  expansion and never mentions Franklin Furnace. It does not attach here.
- **The site is above the Scioto confluence, not below it.** HUC8 05090103 (Little
  Scioto–Tygarts) drains straight to the Ohio mainstem upstream of Portsmouth `[verified]`
  (`4081890.epa.yaml`, `4081896.epa.yaml`). Scioto River gages and the Scioto basin screen say
  nothing about this reach, so the site screens its own unit's inventory
  (`little-scioto-tygarts`, #2256). No gage is registered for it. The Ohio River's design low flow
  (7Q10) between the Big Sandy River and Greenup Dam, the reach the campus lies along, is 10,000 cfs as
  Ohio EPA cites it from ORSANCO `[verified]` (`0IB00032.fs.npdes.yaml`, #2369).

## Update 2026-12-28

Twenty-nine Ohio EPA documents dated 2026-05-28 to 2026-12-18 are now held and read
([custody map](../../documents/permits/dazzler-permits/filename-map.yaml)). File names below are under
`data/extracted/permits/dazzler-permits/`.

**Who is behind it.** `[verified]`, each as the filing's own words:

| Filing | What it says | Source |
|---|---|---|
| Stormwater applications, parts 1–3 | Tilted Gate's mailing address is 1600 Amphitheatre Parkway, Mountain View; contact Timothy Chadwick, at google.com | `4150832`, `4174481`, `4326324` |
| Parts 2 and 3 | Chadwick submits as "Facility Manager" | `4174481`, `4326324` |
| Wetland annual reports, 2026-12-18 | "Construction Manager: Google" | `4450898`, `4450951` |

That Google is the end user is still an `[inference]`, now from several filings and not one e-mail
address. Its legal interest in the company or the land is `[open]`.

**Permits.** `[verified]` unless marked.

| Permit | Status | Terms |
|---|---|---|
| Isolated wetland 262431W | granted 2026-06-10 (`4151012`) | fill 23.91 of 32.25 acres; 25.3 bank and 28.1 in-lieu fee credits; five years |
| 401 certification 252253A1 | granted 2026-06-10 (`4151018`) | fill 3.12 acres of Wetland P; 7.4 credits; no stream impact |
| Corps 404, LRH-2025-00939-OHR | issued 2026-12-18, as the consultant reported it to Ohio EPA (`4450898`) | permit not held; terms `[open]` |
| Section 10, barge and 150-ft jetty | coordination form 2026-07-31 (`4210998`) | decision `[open]` |

Both state permits say the project "may affect the drinking water wells for the City of Portsmouth"
and require notice to the City before work starts. The isolated-wetland mitigation cost $3,906,680
`[inference]` (receipts of $1,939,680 and $1,967,000: `4151739`, `4151818`), which confirms the press
figure. The 401 credits took a final payment of $440,300 on top of a deposit whose amount is not
stated (`4207783`).

**Water.** The applicant told Ohio EPA that water "will be provided via municipal water. No wells or
surface water intakes are planned" (`4143041`). It named no supplier and no volume. Ohio EPA wrote
that "the current plan" is for Scioto County to treat the wastewater "at a future wastewater
treatment plant" (`4151018`, Response 10). Both are `[verified]` as statements. Neither is a permit
condition. This points away from Lawson Run but does not rule it out.

**Construction and compliance.**

- Construction began 2026-07-06, and all isolated wetland fill was complete by 2026-11-09, by the
  permit holder's report (`4450951`) `[verified]`.
- Ohio EPA cited **one violation** on 2026-08-26, after a complaint of sediment reaching Ginat Creek:
  the site had been cleared and graded without its sediment basins (`4244402`). The inspector saw no
  active discharge that day. Ohio EPA found it **resolved** on 2026-11-09 and reserved penalties
  (`4330894`) `[verified]`.
- On 2026-12-18 the permit holder reported sediment-laden water in Stream 7 and Wetland AO, and a
  security fence inside Wetlands I and K (`4450951`) `[verified]` as its own report. Neither AO nor I
  may be filled under the permits. Ohio EPA's response is `[open]`.

**Layout.** The June 2026 exhibit draws two halls, DC01 and DC02, both east of Gallia Pike, with a
substation and switching yard, an "AEP Medium Voltage Substation" and AEP line corridors (`4143041`)
`[verified]`. It prints no megawatt figure. The PJM requests are under "The load request" below.

**Two acreages for one coverage.** The Part 1 application gives 157.018 acres of disturbance
(`4150832`). The Notice of Violation gives 411.9 for the same coverage (`4244402`). Part 2 gives
453.356 and Part 3 gives 12.81. The forms do not say whether the parts overlap, so **do not add them**.

**Leads from the public comments** `[reference]`. An anonymous commenter gives the Open Meetings Act
case number as **26CIH00167**, says each commissioner signed a non-disclosure agreement with Tilted
Gate, and ties an "Althea-Sweetgum" line corridor to the project (`4132441`). None of those
instruments is held.

**The load request** (PJM slides, read 2026-12-29;
`data/extracted/grid/portsmouth/razzler-customer-delivery.interconnection.yaml`).

| PJM need | Request | Voltage | Asked for by | First shown |
|---|---|---|---|---|
| AEP-2025-OH014 | 1,000 MW peak | 345 kV | 2029-05-01 | 2025-08-05 |
| AEP-2026-OH043 | 20 MW | 69 kV | 2028-03-31 | 2026-10-16 |

- **What AEP proposes** `[verified]`: a new 765/345 kV station, Razzler, with two double-circuit 345 kV
  extensions of about 1.25 miles to "the Customer site (Dazzler)", and a 69 kV station for
  "approximately 18 MW of campus load". The total is $416.94 million, the projected in-service date is 2028-11-07, and
  the status is "Scoping".
- **What ties it to this campus** `[inference]`: the Dazzler name, Scioto County and Franklin Furnace. The
  slides name no company.
- **What it is not:** a signed contract, measured use or an IT load. The slides do not say whether the
  20 MW is part of the 1,000 MW, so **do not add them**.
- **It is far above the backup generation.** The permitted engines total 258.5 MW for DC1/DC2 and 527.0 MW
  in all `[inference, arithmetic]`. Why the request is larger is `[open]`.
- **Timing:** the 1,000 MW request was public on 2025-08-05, before Tilted Gate LLC registered in Ohio on
  2025-09-29 `[verified]`.
- **Siting Board:** AEP's public notice gives case 26-0960-EL-BLN for the station and 26-0959-EL-BLN for a
  138 kV line from Hanging Rock, both to serve "a customer facility" `[reference]`. The station's 666-page
  letter has not been read, and the Board's decisions are `[open]`.

**AEP's Althea and Sweetgum projects** (13 Ohio EPA documents, read 2026-12-28; `oepa/portsmouth/edoc-*`).
They do not state the campus's load, and they do not mention the campus.

- **What they are.** AEP Ohio Transmission Company has filed for a new Althea substation at 6965 Gallia
  Pike (`edoc-3808971`) and to rebuild an existing 69 kV line at 138 kV between Althea and a new
  Sweetgum substation near Wheelersburg (`edoc-4258164`, `edoc-4243187`) `[verified]`. Ohio EPA
  approved stormwater coverage for the station on 2025-08-29 and for the line on 2026-08-25.
- **They were planned first.** Stantec's field forms for the "Althea-Sweetgum 138kV Line Rebuild" are
  dated November 2021, and the State Historic Preservation Office wrote about the Althea Station on
  2022-01-03 (`edoc-3824264`, `edoc-4258165`) `[verified]`. Tilted Gate LLC registered in Ohio on
  2025-09-29, nearly four years after the first survey. Whether AEP later resized or hurried the
  projects for the campus is `[open]`.
- **Where they are.** Althea is about 3.8 miles north of the campus point, and the proposed work stops
  there `[inference, from coordinates]`. An existing line, drawn on the map, continues south (`edoc-4243187`).
- **Why AEP is building them.** PJM lists both stations and the line between them under baseline project
  b2604, with a required in-service date of 2019-06-01 `[verified]` (2021 Ohio report, p. 18). That is an
  older grid project, separate from the campus requests.
- **The commenter's claim** that the line corridor is part of the campus project is not supported: b2604
  predates both requests. The two do touch, because the Razzler package rebuilds about 0.5 miles of line between
  Franklin Furnace Switch and Althea `[verified]` (2026-12-01 slides, slide 20).
- **Not held:** the Corps' decisions on either project, Sweetgum Station (0GC04837) and the Sadiq –
  Sweetgum 138kV line (0GC04378).

## 1 — Tilted Gate LLC / "Project Dazzler" (Green Twp, Scioto Co.)

- **Applicant:** Tilted Gate LLC, a Delaware LLC registered in Ohio as a foreign LLC on 2025-09-29
  (filing 202527204518; agent Corporation Service Company; organizer and manager Michael
  Montfort). `[verified]` — `data/extracted/permits/sos-tilted-gate-llc-2025-09-29.sos.yaml`.
- **Scale (as the applicant describes it):** "~792-acre data center campus (two buildings, ~1.7M
  sq ft)"; construction start 2026-07-01, end 2031-06-30 on the Ohio EPA form. `[verified]` as the
  applicant's own statement in its filings (`4081897.epa.yaml`, `4081890.epa.yaml`); the
  delineation study area is ~914 acres (`4071697.epa.yaml`, `4081903.epa.yaml`).
  - Press reports "about 500k sq ft" and $1B (WSAZ, 2026-01-22) `[reference]`. **The square
    footage conflicts with the application's 1.7M sq ft.** Prefer the filing.
- **Google link:** the Ohio EPA 401 application lists the applicant contact as "Randy Barrera
  (`randybarrera@google.com`), DC Project Lead" `[verified]` (`4081890.epa.yaml`). That Google is
  the end user is an `[inference]` from that address. Press names Google outright `[reference]`.
- **Construction under way:** Green Township Fire Department says night operations began
  2026-12-13, with Holder Construction as general contractor `[reference]` (Scioto Valley
  Guardian relaying the department's post). Residents raised dust, truck traffic, noise and
  lighting at an early-November commissioners' meeting `[reference]` (Herald-Dispatch).
- **Power:** the footprint lies in **AEP Ohio** territory (Ohio Power Co, EIA-861 #14006, PJM AEP
  zone) — the PUCO Electric Service Areas layer returns AEP Ohio and no co-op at
  38.6067,−82.8392 `[verified]` (queried 2026-12-17). The developer says AEP is building a
  substation alongside the campus `[reference]` (projectdazzler.com). **Requested
  load: 1,000 MW at 345 kV and 20 MW at 69 kV** `[verified]` as PJM's slides state it (see "The load
  request"). The signed service terms are `[open]`. Tracker estimates of 100–450 MW carry no source and
  are not used.
- **Backup generation (the sizing evidence):** Ohio EPA final air PTI **P0140356** (facility
  0773000253), issued 2026-11-17 to Tilted Gate LLC, permits **197 emergency diesel generators** —
  186 × 2,750 eKW, 6 × 1,750 eKW, 5 × 1,000 eKW — and **32 cooling towers** `[verified]`
  (`P0140356.pti.yaml`, read off the page images). Ohio EPA's Response to Comments says the
  application covers "a potential full buildout of the campus, including all four data center
  buildings": DC1 and DC2 are "the first two planned data center halls", east of Gallia Pike and
  "expected to be air-cooled"; DC3 and DC4, west of Gallia Pike, are "entirely speculative at this
  time and may be water-cooled if constructed" `[verified]` as the regulator's account. The 94
  generators carrying DC1/DC2 equipment IDs total 258.5 MW and all 197 total 527.0 MW
  `[inference]` (arithmetic; no total is stated). The profile's IT load, **~228 MW (207–248)**, is
  an `[inference]` at the network's N+1 ratios over the DC1/DC2 basis; the redundancy
  configuration is not on the record, and a 2N fleet would roughly halve it. Diesel storage is
  1,156,000 gal `[verified]` (Response 20).

### Land and ownership

- **The holding:** 26 parcels stand in Tilted Gate LLC's name on the Scioto County auditor's roll,
  712.9 ac planar, all in Green Township `[verified]`
  (`data/reference/portsmouth/parcel-assemblage.geojson`). The Dazzler stormwater application's
  own site coordinate lies inside it.
- **The grantors:** the Recorder's index names Virginia Holding Corporation (deed 956/51, 25 pp)
  and Norfolk Railway Company (956/75, 23 pp). Both deeds are dated 2025-12-30, were recorded
  2026-01-29, and recite $1.00 consideration on the index `[verified]` as index entries
  (`data/extracted/portsmouth/land-assembly.yaml`). The roll carries $99,430,875 on conveyance 71
  and $8,899,000 on conveyance 72. Conveyance 72 prints no deed reference, so its match to the
  Norfolk deed is provisional `[inference]`. **The index's $1.00 recited consideration is not
  comparable to either roll amount**, and none of the three is the price until the deeds and
  conveyance-fee statements are read. Seven other deeds, from individuals and New Steel International, bring smaller parcels
  in.
- **The roll and the index disagree:** on 2026-12-21 the Recorder's index showed deeds to Tilted
  Gate for seven parcel IDs that the roll did not carry in its name `[verified]`. Why (a roll
  lag, a later conveyance out, or a renumbering) is `[open]`, so the committed geometry is not
  shown to be either a floor or the whole holding.
- **Contractor of record:** a Notice of Commencement (2026R-4783, recorded 2026-08-03) names Holder
  Construction Group LLC `[verified]` as an index entry. That corroborates the fire department's
  account below.
- **Whose campus:** the Recorder's index returned no entries for Google, Dazzler or Mikhail
  Yakhnitskiy on a party-name search on 2026-12-21. No other county record was searched for
  them. Whether Virginia Holding Corporation is a Norfolk Southern affiliate is `[open]`.

### Financial / tax instruments

- **Abatement:** Scioto County commissioners approved a CRA abatement on 2026-01-22 `[reference]`.
  The terms conflict between secondary sources, so neither is preferred until the resolution is
  read:

  | source | terms | tag |
  |---|---|---|
  | WSAZ, 2026-01-22; Portsmouth Daily Times, 2026-08-29 | 75% on new improvements, 15 years, PILOT starting at $500k/yr | `[reference]` |
  | Scioto County Daily News (commissioners quoted) | Google's flat-75% request **not** approved; PILOT "closer to a 50% effective rate"; land fully taxable; 3–0 vote; Google named as counterparty | `[reference]` |

  The CRA agreement, the resolution number and whether Tilted Gate LLC is the signatory are
  `[open]`.
- **Litigation:** an Open Meetings Act suit, Patrick McDavid (Green Township resident) v. Scioto
  County Board of Commissioners, Scioto County Common Pleas (Judge Mark Kuhn), e-filed
  2026-02-18, alleges the CRA was created in improper executive sessions; a commissioner said a
  loss could vacate the CRA `[reference]` (Portsmouth Daily Times, 2026-02-20 and 2026-02-23;
  plaintiff's counsel spelled both "Curt" and "Kurt" Hartman). Case number, ruling and status
  are `[open]` — the Common Pleas docket has not been searched.

### Water / hydrology hook

- **Max withdrawal / consumption:** `[open]`. No figure is disclosed in the filings held.
- **Planned pair, December 31, 2026.** [reference] Two [Project Dazzler FAQ](https://www.projectdazzler.com/)
  answers on water supply and Ginat Creek state that this phase uses no cooling water.
  [verified] Ohio EPA's [P0140356 responses 15 and 18](../oepa/portsmouth/P0140356.pti.yaml)
  describe DC1 and DC2 as the planned air-cooled halls. [inference] Model dry air
  rejection for that pair, matching the IT estimate. The 32 authorized towers concern
  possible DC3/DC4. Neither a sealed internal circuit nor installation is established.
  Keep any expansion outside the current water and power estimates.
- **Water supply.** [reference] The project names Portsmouth Water for staff and
  offices and rules out direct withdrawals from the creek and Ohio River. [open]
  Signed commitments, peak demand and actual use. The zero cooling allowance
  excludes domestic and construction needs.
- **Source-water proximity:** the Ohio EPA Isolated Wetland Permit is reported to note possible
  effects on Portsmouth drinking-water wells and to lie ~0.4 mi from the Scioto Water Inc. Sugar
  Camp source-protection area `[reference]` (Free Press, quoting the permit).
- **Wastewater.** [reference] The same FAQ names the Scioto County Sewer District's
  Wheelersburg plant for this phase and rules out direct wastewater discharge to
  Ginat Creek and the Ohio River. [open] Connection, treatment capacity and volumes.
  Portsmouth's Lawson Run permit describes a different plant.
- **Stormwater:** an NPDES construction general permit was "to be submitted 04/03/2026" per the
  401 form `[verified]` (`4081890.epa.yaml`). Ohio EPA's air permit states the Division of Surface
  Water issued "a construction stormwater general permit (0GC04936*AG, issued June 10, 2026)"
  `[verified]` as Ohio EPA's statement (P0140356, Responses 25–26). The eDocument portal indexes
  three construction-stormwater coverages, "PROJECT DAZZLER MASS EXCAVATION PART 1 / 2 / 3"
  (0GC04936, 0GC05003, 0GC05133), and a **Notice of Violation dated 2026-08-26** under Part 1 with
  a response ("ROV or RTC") dated 2026-11-09 `[reference]` — portal index rows only; none of
  those documents is read here.
- **Aquatic resources:** USACE Huntington District's JD letter (2026-02-05, LRH-2025-00939-OHR)
  found 23.18 ac of 6 wetlands, 14,306 lf of 8 streams and a 6.52-ac open-water marina potentially
  jurisdictional `[verified]` (`4081903.epa.yaml`). The individual 404 public notice proposes fill
  of 3.12 ac of Wetland P, comment period to 2026-05-14, mitigated by in-lieu-fee credits (5.2 ac
  forested, 2.2 ac non-forested) `[verified]` (`4081910.epa.yaml`, `4081908.epa.yaml`). HUCs
  050901030106 (Ginat Creek) and 050901030107 (Grays Branch–Ohio River).

### Hydrology screen

`[open]`. With no disclosed draw, no screen against the Ohio River mainstem is run.

### Regulatory record (status as of 2026-12-17; see "Update 2026-12-28" for the later permits)

- USACE §404 individual permit (LRH-2025-00939-OHR): public notice issued, comments closed
  2026-05-14 `[verified]` (`4081910.epa.yaml`; that extraction covers the original notice only).
  A **revised** notice, LRH-2025-00939-OHR-rev, dated 2026-09-02 with comments to 2026-09-17,
  names Timothy Chadwick of Tilted Gate LLC as applicant and adds a barge spudded at about
  38.602451, −82.849234 on the right descending bank to offload construction materials
  (limestone), with a jetty, ramp and conveyor, to the Wetland P fill `[reference]` — from a
  third-party-hosted copy (Circle of Blue,
  <https://www.circleofblue.org/wp-content/uploads/2026/09/MOD-Public-Notice_LRH-2025-00939-OHR-rev.pdf>),
  not yet read in full or matched against the Corps' own publication. **Decision `[open]`.**
- Ohio EPA applications filed (pre-application 2025-12-05; IWP 2026-02-13; 401 2026-04-14)
  `[verified]`.
  - **Isolated Wetland Permit No. 262431W**, reported issued 2026-06-10, authorizing 23.91 ac of
    wetland impact with $3,906,680 in mitigation payments `[reference]` (Free Press, quoting the
    permit — URL under Sources). It is a state permit for non-federal wetlands, so its acreage is
    not comparable to the 3.12 ac in the federal notice.
  - **§401 certification:** Ohio EPA states that the isolated wetland permit (262431W) and the
    "Section 401 Water Quality Certification (252253A1)" were "both issued June 10, 2026"
    `[verified]` as Ohio EPA's statement in the air permit (P0140356, Responses 25–26). The
    certification's conditions are `[open]` until the instrument itself is read; the portal
    indexes 401 records under DSW401252253A1 dated 2026-06-10 and later. Whether the barge
    revision needed further state action is `[open]` (aggregator summary only).
  - The public hearing is dated 2026-05-06 at Green Local Schools by the Free Press and around
    2026-05-07 elsewhere `[reference]`; the hearing notice is `[open]`.
- **Air PTI P0140356 — FINAL, issued 2026-11-17** `[verified]` (`P0140356.pti.yaml`). Draft
  noticed 2026-08-14, hearing 2026-09-16, comments closed 2026-09-18. Synthetic minor for NSR:
  NOx 225.70 / CO 126.20 tpy (federally enforceable) and PM10/PM2.5 7.60 tpy (state-only), by an
  hours formula over all 197 engines; Title V major per Ohio EPA's write-up. Administered by the
  Portsmouth Local Air Agency. The final cover letter is addressed to "Mikhail Yakhnitskiy,
  Tilted Gate LLC, intersection of Morse Rd and Beech Rd SW, New Albany" — who that is and whose
  site is at that address are `[open]`. The application's named contact and trade-secret
  correspondent is Michael Montfort, at a Washington DC address with a `wsgr.com` email `[verified]`
  (`data/documents/oepa/portsmouth/air/edoc-4087153.pdf`). Appeal
  to ERAC `[open]`.

## Instruments to pull (priority order)

1. ~~**Ohio EPA eDocs: IWP 262431W and the §401 certification**~~ — read 2026-12-28. Next: the
   **USACE 404 permit** on LRH-2025-00939-OHR(-rev), reported issued 2026-12-18, any Section 10
   authorization, and Ohio EPA's answer to the 2026-12-18 wetland notices.
2. **Scioto County CRA agreement and the 2026-01-22 resolution** — settles the 75% vs ~50%
   conflict and names the signatory.
3. **Scioto County Common Pleas docket, McDavid v. Board of Commissioners** — status and
   rulings, under reported No. 26CIH00167 `[reference]`.
4. ~~**Air PTI**~~ — pulled 2026-12-21: P0140356, final 2026-11-17 (see Regulatory record).
   The 2026-08-26 NOV and its resolution were read 2026-12-28.
5. ~~**Recorder / auditor**~~ — index read 2026-12-21 (see Land and ownership). Next: the deed
   **images** for 956/51 and 956/75 (a paid download), and the Notice of Commencement's plat
   (2026R-4783).
6. **AEP / PJM** — ~~the Althea and Sweetgum files~~ (read 2026-12-28) and ~~the PJM need~~ (read 2026-12-29:
   1,000 MW and 20 MW). Next: AEP's Letters of Notification in **26-0960-EL-BLN** and **26-0959-EL-BLN**,
   linked from <https://www.aeptransmission.com/ohio/filings.php>, and any AEP service agreement.

## Sources

- `data/extracted/oepa/portsmouth/P0140356.pti.yaml` — Ohio EPA final air PTI P0140356 (sources
  under `data/documents/oepa/portsmouth/air/`) `[verified]`.
- `data/extracted/permits/dazzler-permits/` — 39 extractions of the Project Dazzler 404 / 401 /
  isolated wetland / JD / mitigation / construction stormwater file (sources under `data/documents/permits/dazzler-permits/`).
- `data/extracted/oepa/portsmouth/edoc-*.epa.yaml` — 13 extractions of AEP Ohio Transmission's Althea
  Station and Althea – Sweetgum 138kV files (sources under `data/documents/oepa/portsmouth/`).
- `data/extracted/grid/portsmouth/razzler-customer-delivery.interconnection.yaml` — PJM needs AEP-2025-OH014 and
  AEP-2026-OH043 (sources under `data/documents/grid/portsmouth/`) `[verified]`.
- `data/extracted/portsmouth/land-assembly.yaml` — the Recorder's index against the auditor's
  roll `[verified]` as index entries; no deed image read.
- `data/reference/portsmouth/parcel-assemblage.geojson` — the 26-parcel holding from Scioto
  County's CAMA layer `[verified]`.
- `data/extracted/permits/sos-tilted-gate-llc-2025-09-29.sos.yaml` — Ohio SOS foreign-LLC
  registration.
- `docs/DOSSIER.md` §8 — the Tilted Gate thread.
- <https://www.wsaz.com/2026/01/22/googles-request-tax-abatement-proposed-data-center-approved> —
  abatement approval `[reference]`.
- <https://tims.dot.state.oh.us/ags/rest/services/Boundaries/PUCO_Electric_Service_Areas/MapServer/0>
  — PUCO electric service areas (queried at the footprint, 2026-12-17) `[verified]`.
- <https://sciotocountydailynews.com/scioto-county-commissioners-vote-yes-and-google-is-behind-the-franklin-furnace-data-center-campus>
  — abatement terms as the commissioners describe them `[reference]`.
- <https://sciotocountydailynews.com/big-changes-in-googles-data-center-water-plans> — air-cooling
  and the Wheelersburg sewer study `[reference]`.
- <https://www.portsmouth-dailytimes.com/news/scioto-county-resident-sues-commissioners/article_dc29bbe4-22d3-41d8-90f3-4e1f2a7349c0.html>
  and
  <https://www.portsmouth-dailytimes.com/news/attorney-for-plaintiff-comments-on-open-meetings-act-lawsuit/article_a7ac5dd7-b09a-46b1-8ff7-e3b83d9f1ef8.html>
  — the Open Meetings Act suit `[reference]`.
- <https://www.yahoo.com/news/us/articles/public-meeting-set-tilted-gate-184700270.html> —
  Portsmouth Daily Times on the air PTI and abatement terms `[reference]`.
- <https://freepress.org/article/ohio-epa-approved-google-s-wetland-destruction-permit-over-community-never-stopped-saying>
  — IWP 262431W, as quoted `[reference]`.
- <https://www.circleofblue.org/wp-content/uploads/2026/09/MOD-Public-Notice_LRH-2025-00939-OHR-rev.pdf>
  — the revised USACE notice, third-party-hosted copy `[reference]`.
- <https://sciotovalleyguardian.com/2026/12/13/green-township-fire-warns-of-night-construction-traffic-at-google-data-center-site/>
  — night construction, Holder Construction `[reference]`.
- <https://www.herald-dispatch.com/news/ohio_news/franklin-furnace-residents-raise-google-data-center-concerns-at-scioto-commission-meeting/article_42436ee4-3502-41c2-a699-fcab7e26d67e.html>
  — residents' concerns `[reference]`.
- <https://www.rtoinsider.com/152230-google-proposes-to-pay-100m-for-atts-in-aep-ohio-project/> —
  the Google "CLB" filing, **not** this site.
- <https://www.projectdazzler.com/> — the developer's own site `[reference]`.
