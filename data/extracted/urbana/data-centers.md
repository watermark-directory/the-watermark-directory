# Urbana / Champaign County, OH — Data-Center Activity Register

Discover-and-pin register for the Urbana watershed point (readiness epic #1263). Status **as of
2026-09-28; updated 2026-11-02, 2026-11-17 and 2026-12-18**. Tags are BOSC evidentiary discipline: `[verified]` = cited primary instrument or
official public record, `[inference]`, `[open]`, `[reference]` = secondary source, contributing
leads and never findings.

Unlike most registers, this one sits on top of an **already-ingested record**: the Urbana
Technology Hub has a land-assembly register, a facility record, a federal complaint and a water
account in corpus (all as of ~2026-07-10). This register therefore **pins** that record by
pointer rather than restating it, and adds what the 2026-09-28 sweep found **after** the corpus
freeze: the county-court appeal's schedule, the November ballot measures, the township ban, and
the county-wide negative. Nothing below the "Since the corpus freeze" heading is in the corpus
yet. Every figure is cited; none is fabricated. Do not bridge the Lima/Allen County graph onto
Champaign County — there is no evidentiary link.

## Disambiguation guardrail (critical)

- **Champaign County, ILLINOIS is the live trap.** A sweep for `"data center" "Champaign County"`
  returns CU-CitizenAccess coverage (2026-04, 2026-07) of an Illinois county moratorium, a
  ~300-ac proposal "near southwest Champaign" and a 313-ac proposal in **Mahomet** — all Champaign
  County, **IL** (Champaign–Urbana, IL). `[verified]` by place names. **No Illinois project enters
  this register**, and "Urbana" in an Illinois story is Urbana, IL, not this site.
- **Urbana city ≠ Urbana Township.** The campus is on land **annexed into the City** (Ord. 4619-25);
  the County has stated the parcels are "wholly within the corporation limits of the City of
  Urbana" `[reference]`. The township's own zoning action (below) is a separate jurisdiction and does
  not govern the campus.
- **Conflation guard (carried from [`highland55-findings.md`](highland55-findings.md)):** the
  100 MW → 1.3 GW AES Ohio ramp is **Adams County (Stuart)**, and ~500 MW is Thor's **Van Wert**
  campus. Neither figure is Urbana's.
- **The same developer is at two network sites.** Thor Equities also develops at Van Wert
  ([`../van-wert/data-centers.md`](../van-wert/data-centers.md)). That is a shared *party*, not a
  shared record. Neither site's figures cross.

## 1 — Thor Equities / "Urbana Technology Hub" (Highland55)

- **Developer:** Thor Equities LLC (New York), acting through single-purpose entities Urbana Owner I
  LLC, Urbana Owner II LLC, Highland55 Investments LLC and contract purchaser Urbana Owner LLC.
  `[verified]`: auditor CAMA + federal complaint Doc #1 ¶¶10–13.
- **Location:** SR-55 & US-68, south of Rittal, in the City of Urbana (annexed), Champaign County,
  OH. The parcel IDs carry the K48 prefix. `[verified]`: [`land-assembly.yaml`](land-assembly.yaml),
  `data/reference/urbana/parcel-assemblage.geojson`.
- **Land:** **230.35 ac** owned across 4 parcels / 3 SPEs; deeds OR601/4948, OR603/1927 and
  OR606/3352. `[verified]` (CAMA). A further contract-purchase by Urbana Owner LLC
  (K48-25-11-01-36-001-00 plus part of -37-001-00) is not yet conveyed; its acreage is `[open]`.
- **End-use:** data-center campus. `[reference]`: public disclosure at the Feb-2026 City meeting
  (Urbana Daily Citizen 2026-02-18) and Thor's own pleading. A facility-naming primary instrument
  (air PTI, building permit, interconnection) has **not surfaced** (#1353). The end-use stays
  `[reference]`.
- **Scale as disclosed:** ~$1B, 460,000 sq ft, single-story, 40-ft profile; 80 permanent and 1,000
  construction jobs; ≥$3M/yr to the City and ≥$2.8M/yr to Urbana schools. `[reference]`: Thor's own
  figures, repeated in its July 2026 direct-mail and ad campaign (Springfield News-Sun,
  2026-07-30). These are a developer's claims, not findings.
- **Power:** serving utility AES Ohio (Dayton Power & Light), PJM **DAY** zone. `[verified]` The
  **IT demand remains [open].** [verified] NV5’s [October 2 proposal to Thor](https://www.urbanaohio.com/uploads/1/2/4/6/124631710/2026-11-03_regular_meeting_packet.pdf#page=140)
  describes 150 MW without specifying IT demand or phase. Council recorded withdrawal of the
  settlement offer on November 17. [reference] The [project site](https://www.urbanaohiodatacenter.com/sustainability)
  specifies air heat rejection without evaporative cooling. The profile carries only an `[inference]` floor-area screening
  bracket. A PJM large-load request near AES Ohio's Urbana Substation, 300 MW by 6/2030, is
  probably this campus `[inference]` but names no customer (corrected 2026-12-26). Full record:
  [`datacenter-facility.md`](datacenter-facility.md) §4 and
  [`facility-power-instrument-search.md`](facility-power-instrument-search.md).
- **Status: NOT BUILT, and not permitted.** The site plan was rejected as "incomplete"
  (2026-02-20). Res. 2727-26 imposed a 12-month moratorium (2026-03-03). Ord. 4635-26 removed
  data centers from M-1, passing **6-0 on 2026-06-16** `[verified]` (minutes). The 401 WQC's
  06/01/2026 construction start was a *scheduled* date, not an event.

### Financial / tax instruments

- **No CRA agreement and no PILOT.** `[verified]` (#1354). Ord. 4631-25 designates a CRA *area*
  only, passing 5-2. It names no project and excludes Thor's first two parcels. The City's one
  contract with the developer is the **Pre-Annexation Agreement**, Ord. 4612-24 (Urbana0624C, LLC),
  passed 5-0 on 2024-12-17. `[verified]` See [`incentive-instruments.md`](incentive-instruments.md).
- **County land option.** In June 2024 the County Commissioners unanimously granted the Champaign
  Economic Partnership a multi-year option to sell county land on S. US-68 to the developer. They
  state a data center was never represented to them. `[reference]`: Commissioners' statement via
  Peak of Ohio (2026-02-13). A September-2024 purchase agreement for **94.11 ac** at 2500 and 2200
  S. US-68 is reported `[reference]` (Springfield News-Sun 2026-07-30), and a commissioner reports the
  final county parcel is "locked under a contract" `[reference]`. Whether those 94.11 ac are the
  Urbana Owner LLC contract parcels is `[inference]`/`[open]`. The purchase agreement itself is the
  pull.

### Water / hydrology hook

- **Max withdrawal:** not disclosed. `[open]`
- **Projected cooling-water consumption:** not disclosed as a number. The disclosure is a
  *comparison*: "closed-loop," "comparable to a standard office building." `[reference]`
- **Water source:** City of Urbana municipal supply. The City is obliged to provide water and sewer
  under Ord. 4612-24, and Ord. 4613-24 is the statement of services. `[verified]`
- **Wastewater:** City sanitary sewer → Urbana WPCF (OH0027880 / 1PD00011) → Mad River. `[verified]`
  for the plant and permit. Any blowdown would sit in a City **industrial-user / pretreatment
  permit**, which ECHO never carries. `[open]`
- **Stormwater:** construction stormwater general-permit coverage was scheduled for 2026-03-31 in
  the §401 WQC. No NOI has been found. `[open]`

### Hydrology screen

- **Receiving water:** Mad River at the Urbana WPCF outfall. Regulatory **7Q10 = 35 cfs** (OEPA
  1PD00011 fact sheet). `[verified]`
- **Abstraction vs. 7Q10:** not computable, because no draw is disclosed. `[open]` The only
  measurable denominator is the supplier's: the City withdrew **644.99 MG in 2024 (1.76 MGD)**.
  `[verified]` An evaporative reading of the campus at its screening bracket would be 28–93% of
  that total, while the "office building" reading is below the screen's floor. `[inference]`
  Route-blind — see [`cooling-water-account.md`](cooling-water-account.md) (B4, #1684).
- **Effluent path:** City WPCF, design 4.5 MGD. `[verified]` The campus contribution is `[open]`.

### Regulatory record (status as of 2026-09-28)

| Instrument | Status | Tag |
|---|---|---|
| USACE JDs + OEPA §401 WQC ("Urbana Brand I": substation, "industrial warehouse") | in corpus (`permits/highland55/`) | `[verified]` |
| OEPA air PTI (emergency gensets) | none found in ECHO ICIS-AIR at the site (#1353) | `[verified]` negative |
| NPDES construction stormwater NOI | not found | `[open]` |
| PJM / AES Ohio large-load or interconnection | `Dayton-2025-006`, near Urbana Substation: 150 MW by 10/2026, 300 MW by 6/2030; customer unnamed (corrects #1353) | `[verified]`; the campus link is `[inference]` |
| Ohio SOS: Thor SPEs + registered agents | not pulled (403 from this environment) | `[open]` |
| Ohio water-withdrawal registry | campus absent (a searched absence); City plants present | `[verified]` |

## 2 — Since the corpus freeze (2026-07-10 → 2026-09-28)

None of this is in the corpus. All of it is `[reference]` until the named instrument is pulled.

### Litigation

- **Federal:** *Thor Equities, LLC v. City of Urbana*, **3:26-cv-00196**, S.D. Ohio (Judge Michael
  J. Newman), filed 2026-06-19. `[verified]` (Doc #1 in corpus; the CourtListener docket index
  lists the same caption and number.) A docket snippet surfaced in search reads "motions directed
  to pleadings due by 9/5/2026" `[reference]`. Whether the City moved to dismiss or answered, and
  whether any PI motion was filed, is **`[open]`**. CourtListener refused automated access, so the
  docket needs to be pulled directly.
  *Note 2026-11-02:* the parties have since reached a mediated **settlement MOU**, which Council
  has tabled twice — see "Update 2026-11-02".
- **Champaign County Common Pleas (R.C. 2506 appeal of the BZA denial):** the court found the
  City's filed record **incomplete** and ordered the full transcript of the 2026-04-13 BZA hearing
  added, due **2026-08-03**. Briefing then runs: Thor's brief due **2026-09-02**, the City's response
  **2026-10-02**, and Thor's reply later in October. The project is on hold meanwhile. `[reference]`:
  Peak of Ohio 2026-07-20 and WDTN. The **case number is still `[open]`**. WDTN headlined this
  "County judge rules against Urbana," but it is a **record-completeness order, not a merits
  ruling**. Do not report it as a win on the merits.

### Ballot measures (Nov 3, 2026)

- **Charter amendment — data-center ban.** It adds Charter **Art. VIII § 8.07**, prohibiting data
  centers, with an exemption for a single organization's facility under **7.5 MW** aggregate
  monthly demand or peak load. The citizen petition was started 2026-07-07 by Nicole Nawman
  (Conserve Ohio) and filed 2026-07-14 with 400+ signatures against 169 required. The Champaign
  County BOE verified sufficiency. Council sent it to the ballot by **emergency Ord. 4640-26**
  (2026-08-04). The Ohio SOS had to rule on a typographical error before inclusion. `[reference]`:
  Peak of Ohio 2026-08-04, Urbana Daily Citizen 2026-08-31, WYSO 2026-07-15. The threshold is
  **7.5 MW**, not the 25 MW used elsewhere — do not normalize it. **A measure is not an outcome**,
  and it does not move `readiness`.
- **Recall — Mayor Bill Bean.** The petition was started 2026-07-07 by James Cropper; 326
  signatures were certified against 253 required. The grounds allege a lack of transparency about
  the project. If the recall carries, the replacement contest is Eugene E. Fields Jr. vs. Nicole L.
  Nawman. `[reference]`: WDTN, Urbana Daily Citizen 2026-07-20 and 2026-08-07.
- **Interaction worth tracking:** the charter ban would bind prospectively, while Thor's
  vested-rights count (Count 7) argues the 2026-02-13 application froze the pre-moratorium rules.
  How a charter prohibition meets a vested-rights claim is a question for the courts. `[open]`

### Urbana Township zoning ban (separate jurisdiction)

The Urbana Township Zoning Commission proposes to **add a "Data Center" definition and eliminate new
data centers and energy-storage systems as permitted or conditional uses**. The steps so far are a
public meeting on 2026-07-29 and a Commission hearing on 2026-08-18; on 2026-09-09 the Commission
referred the amendment to LUC Regional Planning. The **Trustees' hearing is 2026-10-05**.
`[verified]`: official township public notices (urbanatownship.com/public-notices). It does not
reach the annexed campus. It closes the unincorporated land around it. LUC Regional Planning has
reviewed **28** near-identical township bans across Logan, Union and Champaign counties from April
to September. `[reference]`: Ohio Capital Journal 2026-09-18.

## 3 — Pending confirmation

- **Honda "own Ohio data center," "Marysville / Clark / Champaign area."** A demand-fit candidate
  in `cloud-consumer-candidates.yaml`, **downgraded 2026-06-28** (`corridor_context: true`). No
  instrument pins it to Champaign County, and this sweep found none. `[open]`
- **Mad River Township (Champaign Co.) data-center zoning.** A search snippet indicates its Zoning
  Commission is considering data-center regulation. The township site failed TLS from this
  environment. No project is named. `[open]`: a lead only.

## 4 — No other activity found (county-wide)

- **RSEI (v2.3.12), Champaign County 39021:** 12 TRI facilities (Rittal, Honeywell Aerospace,
  Siemens, KTH, and others). **None in NAICS 518210.** `[verified]`:
  `data/reference/rsei/urbana/inventory.yaml`.
- **ECHO CWA, Champaign County:** 21 facilities, none at SR-55/US-68 and none of data-center type.
  `[verified]` (B4 pull, #1684; query with `p_co=Champaign&p_st=OH`, since a FIPS returns 0 rows).
- **Ohio water-withdrawal registry, Champaign:** 31 registrations, no data-center registrant.
  `[verified]` (`data/reference/ohio-water-withdrawal/champaign.yaml`).
- **Web sweep (2026-09-28):** no second Champaign County, OH data-center project in council, county
  or trade-press coverage. Mechanicsburg, St. Paris, North Lewisburg and Mad River Twp were searched,
  with only the zoning-regulation lead above. `[verified]` negative for the queries run, not
  proof of absence. The stopohiodatacenters.org county index **does not list Champaign County at
  all**, including the Thor project. That is an omission in a watchdog index, not a negative.
  `[reference]`

## Instruments to pull (priority order)

1. **S.D. Ohio 3:26-cv-00196 docket** (PACER): the City's answer or motion to dismiss, any PI
   motion and ruling, the scheduling order, and **Exhibits 1–9 to Doc #1**. The exhibits take the
   ordinance record from `[reference]` to `[verified]` (#1359).
2. **Champaign County Common Pleas R.C. 2506 appeal:** the case number, the record-completeness
   order, the **BZA transcript of 2026-04-13**, and the Sept–Oct briefs.
3. **City of Urbana: Ord. 4640-26** and the certified charter-amendment text (§ 8.07). Also the
   **Champaign County BOE** certifications for the charter amendment and the Bean recall
   (R.C. 149.43 to the BOE, the route van-wert already uses).
4. **City of Urbana utility records:** the capacity / supply-adequacy analysis for the campus, and
   any industrial-user or pretreatment permit application. These are the only instruments that would
   put a number on the "office building" claim (lead `URB-WATER-METER`).
5. **County ↔ Highland purchase agreement** (Sept 2024, 94.11 ac, via CEP), plus the Commissioners'
   June-2024 option resolution: this pins or rules out the Urbana Owner LLC contract parcels.
6. **Ohio SOS:** Thor SPE registrations and registered agents, including Urbana0624C, LLC.
7. **OEPA:** construction-stormwater NOI and any air PTI for the site. These are expected only if
   the litigation reopens the entitlement. Keep as a standing watch, not an active pull.
8. **Urbana Township:** the adopted amendment text after the 2026-10-05 Trustees' hearing.

## Sources

- Corpus: [`highland55-findings.md`](highland55-findings.md), [`land-assembly.yaml`](land-assembly.yaml),
  [`litigation-thor-v-urbana.md`](litigation-thor-v-urbana.md),
  [`incentive-instruments.md`](incentive-instruments.md),
  [`datacenter-facility.md`](datacenter-facility.md),
  [`facility-power-instrument-search.md`](facility-power-instrument-search.md),
  [`cooling-water-account.md`](cooling-water-account.md), `../oepa/urbana/1PD00011.npdes.yaml`.
- CourtListener docket index, 3:26-cv-00196 —
  <https://www.courtlistener.com/docket/73509496/thor-equities-llc-v-city-of-urbana-ohio/>
- Peak of Ohio, "Court grants Thor Equities' request in Urbana data center case" (2026-07-20) —
  <https://www.peakofohio.com/local-news/court-grants-thor-equities-request-in-urbana-data-center-case/>
- WDTN, "County judge rules against Urbana in data center lawsuit" —
  <https://www.wdtn.com/news/miami-valley-data-centers/county-judge-rules-against-urbana-in-data-center-lawsuit/>
- Peak of Ohio, "Urbana Council sends proposed data center ban to November ballot" (2026-08-04) —
  <https://www.peakofohio.com/featured-news/urbana-council-sends-proposed-data-center-ban-to-november-ballot/>
- Urbana Daily Citizen, "Data center ban will be on Urbana ballot" (2026-08-31) —
  <https://www.urbanacitizen.com/2026/08/31/data-center-ban-will-be-on-urbana-ballot/>
- WYSO, "Two Urbana residents start petitions…" (2026-07-15) —
  <https://www.wyso.org/news/2026-07-15/two-urbana-residents-start-petitions-in-response-to-data-center-dispute>
- WDTN, "Urbana mayor recall, data center ban headed to Nov. ballot" —
  <https://www.wdtn.com/news/local-news/urbana-mayor-recall-data-center-ban-headed-to-nov-ballot/>
- Urbana Daily Citizen, "Mayoral recall, charter amendment on Nov. ballot" (2026-07-20) and
  "Candidates file to replace Mayor Bean" (2026-08-07) — <https://www.urbanacitizen.com/>
- Springfield News-Sun, "Urbana data center saga continues…" (2026-07-30) —
  <https://www.springfieldnewssun.com/local/urbana-data-center-saga-continues-with-charter-amendment-mayor-recall-developer-campaign/article_3615a5d3-c607-524d-8b52-4f2a12435996.html>
- Peak of Ohio, Champaign County Commissioners' statement (2026-02-13) —
  <https://www.peakofohio.com/local-news/champaign-county-commissioners-release-statement-for-clarity-on-proposed-data-center-project/>
- Urbana Township public notices — <https://urbanatownship.com/public-notices>
- Ohio Capital Journal, "Ohio now has over 125 active moratoriums…" (2026-09-18) —
  <https://ohiocapitaljournal.com/2026/09/18/ohio-now-has-over-125-active-moratoriums-on-data-centers-see-where-they-are/>
- CU-CitizenAccess (Champaign County, **IL**; disambiguation only) —
  <https://cu-citizenaccess.org/2026/07/while-officials-debate-data-center-regulations-residents-want-to-know-where-theyll-be-built/>

## Update 2026-11-02

A re-sweep on 2026-11-02 of what has happened since the 2026-09-28 as-of. None of it is in the
corpus and no new primary instrument was read, so all of it is `[reference]`. Nothing above is
deleted.

### The settlement MOU (federal mediation)

- `[reference — Urbana Daily Citizen 2026-10-08; Springfield News-Sun]` Two mediation sessions in
  the federal case (§2, 3:26-cv-00196) in September produced a **settlement MOU**. As reported:
  - Thor **dismisses its suit** (which claims more than $115M) and **waives CRA abatements**.
  - Thor pays **up to $50M**: $5M within 30 days of the Phase 1 building permit, then $20M, $15M
    and $10M at each phase's certificate of occupancy.
  - The campus is capped at about **2M net interior sq ft** over three phases. The cooling plant,
    substations, generators and fuel storage are **excluded** from that figure.
  - Before construction Thor must fund an environmental study covering **Cedar Bog**, subsidize
    water and wastewater upgrades, and file decommissioning plans.
  - Thor must enter a **Community Betterment Agreement** by the later of the Phase 1 permit or
    2026-12-31.
- ⚠️ **The cap is a scale increase, not a limit on the disclosed project.** §1 records 460,000 sq ft
  as disclosed; 2M net interior sq ft, with plant and generators outside it, is more than four
  times that `[inference]`. Do not report the MOU as shrinking the campus.
- ⚠️ "Waives CRA abatements" sits against §1's `[verified]` **no CRA agreement and no PILOT**:
  what is waived is an entitlement Thor might seek, not an agreement that exists. Read the MOU
  before characterizing it.

### Council action

- `[reference]` Council has **tabled** the MOU twice: no vote on **2026-10-06**, and tabled
  **4–2 on 2026-10-20** (yes: Jumper, Truelove, Scott, Thackery; no: Bean, Collier). Peak of Ohio
  reports **4–3**; the two accounts are not reconciled. The next meeting is **2026-11-03**, election
  night. The resolution number is `[open]`.

### Unchanged since 2026-09-28

- The Common Pleas R.C. 2506 appeal is still active; its case number is still `[open]`.
- The **7.5 MW** charter ban and the Bean recall are both on the 2026-11-03 ballot.
- The Urbana Township Trustees' 2026-10-05 hearing outcome (instrument 8) was not found.

### Instruments to pull (added 2026-11-02)

- The **MOU itself** and the Council resolution that would adopt it. Add to instrument 1 (S.D.
  Ohio docket: any notice of settlement or stay) and instrument 3 (City of Urbana).

### Sources (added 2026-11-02)

- <https://www.urbanacitizen.com/2026/10/08/opposition-wants-no-deal-on-proposed-data-center-settlement/>
- <https://www.springfieldnewssun.com/local/urbana-council-tables-data-center-settlement-proposal-for-second-time/article_79d7634c-e12e-5aa4-9731-81436857bfd5.html>

## Update 2026-11-17 — the 2026-11-03 returns

The Champaign County Board of Elections' own **unofficial** summary report (2026-11-03 22:12:08,
8 of 8 precincts) was read at <https://www.boe.ohio.gov/champaign/c/elecres/20261103results.pdf>.
It is not captured into the corpus, so every row is `[reference]`, and none is an outcome until
the official canvass (reported for **2026-11-19**, Springfield News-Sun quoting the BOE director).

| Contest | Yes | No | Board report |
|---|---|---|---|
| Urbana City Charter Amendment — Data Centers (Art. VIII § 8.07, 7.5 MW) | **2,978 (77.25%)** | 877 (22.75%) | unofficial |
| Mayor Bill Bean Recall Question | **2,707 (73.32%)** | 985 (26.68%) | unofficial |
| Mayor of the City of Urbana | Eugene E. Fields, Jr. **2,184**, the only name | — | unofficial |

- ⚠️ **Two questions, one subject in the press, two instruments.** The charter amendment is a
  data-center measure; the recall is a recall. Do not write "Urbana voted against data centers
  twice". The recall's grounds alleged a lack of transparency about this project `[reference]`;
  that is a motive, not the question on the ballot.
- ⚠️ The report lists **Fields alone** in the successor contest; the 2026-07-20 register line
  naming a Fields vs. Nawman contest (§2) is superseded by the board's own ballot. Why Nawman
  does not appear is `[open]`.
- **The interaction §2 flagged is now live** `[open]`: if certified, the 7.5 MW prohibition binds
  prospectively while Thor's vested-rights count argues the 2026-02-13 application froze the
  pre-moratorium rules — and the settlement MOU would resolve the suit on terms that assume
  construction. Which governs is for the courts and the Council, not this register.
- **The MOU** `[reference]`: had a second reading on 2026-11-03 with no action; its **third
  reading was set for 2026-11-17**. The outcome had not been published when this was written —
  `[open]`. The resolution number is still `[open]`.

### Instruments to pull (added 2026-11-17)

- The Champaign County BOE **official certification** (due ~2026-11-19) — capture it; that converts
  the three rows above.
- The Council's 2026-11-17 action on the MOU, with roll call.

### Sources (added 2026-11-17)

- <https://www.boe.ohio.gov/champaign/c/elecres/20261103results.pdf> — board's unofficial report
  `[reference]` (read, not captured).
- <https://www.peakofohio.com/local-news/bean-out-as-mayor-data-centers-banned-in-urbana-2026-midterm-election-results/>
  `[reference]`.

## Update 2026-12-18 — the settlement is withdrawn, and the county court rules for the City

A re-sweep on 2026-12-18. Unlike the two November updates, part of this one **is in the corpus**:
the City's approved minutes for 2026-10-06, 10-20, 11-03, 11-17 and 12-01 were ingested under
`data/documents/urbana/council/` (see its `filename-map.yaml`). Those rows are `[verified]` as
records of what Council did and what was said to it. A statement made *to* Council (a resident, a
committee member, the City's own lawyer) is `[verified]` only as having been said. Nothing above
is deleted.

### The settlement MOU — withdrawn, never voted

- `[verified]` **Resolution 2740-26** is the instrument, titled in the 10-20 minutes "approving the
  terms of the Memorandum of Understanding with Thor and authorizing execution of settlement
  agreement, consent decree, and related documents". This fills the resolution number that the
  11-02 and 11-17 updates left `[open]`.
- `[verified]` **The 10-20 tabling vote was 4-3**, and the approved minutes name all seven: yes
  Truelove, Thackery, Jumper, Scott; no Collier, Bean, Davis. This settles the 11-02 conflict
  between the Springfield News-Sun's 4-2 and Peak of Ohio's 4-3: the press count that omitted Davis
  was wrong. The same minutes carry an **Editor's Note**: under Council Rule 3.3 (Cod. Ord.
  §111.02) tabling needs five of seven votes, so the resolution was "improperly tabled".
- `[verified]` **11-03:** second reading, no action.
- `[verified]` **11-17:** "Thor withdrew the settlement offer earlier today, making this Resolution
  moot." Council removed Res. 2740-26 from the agenda **6-0**, with Thackery absent. Council never
  voted on the MOU's merits. Do not report it as rejected: it was withdrawn.
- `[reference]` Thor's statement (Melissa Gliatta, Thor Global COO, Springfield News-Sun
  2026-11-19): withdrawal "is not walking away from Urbana", and the offer stands with the
  mayor-elect, Council and the school district. The 11-17 minutes record that Thor approached the
  City through its federal-case counsel, and that an informal poll of Council found it "too late"
  `[verified]`. The law director clarified that no vote was taken `[verified]`.
- ⚠️ **The MOU text never entered the record.** It is in none of the 10-20, 11-17 or 12-01 packets,
  which carry only the agenda title. The terms in the 11-02 update therefore remain the press's
  account `[reference]`, and so does the 2M sq ft figure (also reported by Peak of Ohio 11-04,
  "under city regulations in place on February 13, 2026"). City counsel Dawn Frick told Council on
  10-20 that the agreement "contemplates a subsequent development agreement", and that its Exhibit C
  is only a *potential* scope for an environmental study the parties would agree later `[verified]`
  as said.
- `[verified]` as said, `[open]` as fact: residents told Council on 11-03 that **two County parcels
  in the MOU are not Thor's**. On 10-20 a resident cited a prosecutor's-office letter saying Thor
  "does not have all the land secured". On 12-01 a resident said the County still wants a
  **$30,000** earnest-money payment on a failed sale to Thor. This bears directly on §1's 94.11-ac
  County purchase agreement and the unconveyed Urbana Owner LLC contract parcels. The County's
  instruments are the pull, not these statements.

### Champaign County Common Pleas — judgment for the City

- `[reference]` On **2026-12-09**, Judge **Nick A. Selvaggio** issued a 47-page ruling **affirming**
  the BZA. It upholds the City's determination that Thor's 2026-02-13 application was incomplete:
  no preliminary plat, no traffic-impact study, no pre-application meeting, no completed site plan.
  The court also held the proposed road and parcel divisions required major-subdivision review.
  Sources: Peak of Ohio 2026-12-09, WDTN, Every Settlement tracker.
- `[reference]` The reported findings were that Thor filed in part to set a placeholder before the
  moratorium, and that Thor's witness (Brian Hughes-Cromwick) testified the company knew of the
  proposed moratorium. The court rejected Thor's claim that City officials stopped communicating.
  These are the court's findings as *reported*. Read the decision before quoting them.
- `[reference]` The case number is **2026 CV 112** (Peak of Ohio 2026-12-10, quoting the City's
  statement). That makes it the first printed number for the companion case (#1360). It stays
  `[reference]` until a Clerk of Courts record is read.
- `[reference]` The ruling is reported as a **final appealable order**. It does not decide Thor's
  vested-rights argument or its federal claims, and it does not bar every future development path.
  `[inference]` An Ohio appeal would go to the **Second District Court of Appeals**, and App.R. 4(A)
  gives 30 days from entry of judgment, which would be **about 2027-01-08** if the entry is dated
  12-09. The entry date is unverified, so watch for a notice of appeal; do not assert the deadline.
- `[verified]` as the City's own account (law director, 12-01 minutes): Judge Selvaggio found the
  transcript insufficient and held an **evidentiary hearing to supplement the record on 2026-11-30**.
  The record was "formally complete" after it. A resident said at the same meeting that the hearing
  established the site plan was "originally preliminary and not permit ready" `[verified]` as said.
  On 10-06 a resident told Council that the City and Thor had jointly moved to **stay** the appeal
  and the judge declined. Citizen **interveners** are parties (Summer Woodburn is quoted as one,
  WDTN) `[reference]`.
- ⚠️ **This is a merits ruling. July's was not.** The 2026-07-20 order (§2) was a record-completeness
  order. This one decides the R.C. 2506 appeal. Do not merge the two.
- **The clerk's docket was read on 2026-12-18.** It was read from the Clerk of Courts' public
  CourtView portal and not captured, so the court's register is now the source rather than the press.
  It confirms **2026 CV 00112**, Judge Selvaggio, the JE affirming the BZA and the notice of final
  appealable order, both dated **2026-12-09**, and the status **Closed**. **No notice of appeal**
  appears through the last entry (12-11). It corrects the filing date to **2026-05-06**. The 2026-03-20
  hand delivery was the BZA appeal, not this one. It adds what the press did not report: seven
  intervenors (the Crists, the Woodburns and Woodburn Farms Inc., Connie Flanly, and Patton Property
  LLC), joined 09-03; a joint City/Thor motion to stay, denied the day it was filed (10-01); an
  **amicus brief by the Champaign County Prosecuting Attorney** (10-02); oral argument denied (11-05);
  and the R.C. 2506.03(B) evidentiary hearing, ordered on 11-16. The full register is in
  `litigation-thor-v-urbana.yaml` → `companion_case.docket`. **The decision itself is still unread.**
  The portal returned HTTP 502 while serving the entry image, so the reported 47-page reasoning stays
  `[reference]`.

### Federal case 3:26-cv-00196 — pending, no settlement

- `[verified]` as the City's account: "no movement since the withdrawal of the settlement", with
  discovery expected to "ramp up soon" (law director, 12-01). `[verified]` as said: the discovery
  deadline is **2027-02-26** (a resident, 10-20 minutes; a search-result summary of the CourtListener
  index gives the same date). `[reference]`: a motion to intervene (Doc. 30) with responses from both
  parties. CourtListener refuses automated fetches (HTTP 403), so the docket itself is still unread.
- The Common Pleas judgment does not dispose of the federal counts. It **does** bear on Count VIII
  (the site-plan denial violated Ch. 1110), which turns on the same incompleteness question a state
  court has now decided for the City. `[inference]` How preclusion runs is for the federal court.

### A third case: *Crist* (April 2025 zoning, notice)

- `[verified]` as the City's account (12-01): a suit by **Crist** challenges the City's **April
  2025** zoning (`[inference]`: the Ord. 4619-25 to 4625-25 package that admitted data centers to M-1) for lack of
  notice. A temporary-injunction hearing was unsuccessful, and the case is proceeding in the regular
  course. The 10-06 minutes record Megan and Andy Crist of 111 Campground Rd., whose family horse
  farm is "right across the street from the proposed location" `[verified]` as said. That they are
  the plaintiffs is `[inference]`: the minutes give only the surname. The court, case number and
  filing date are `[open]`. A resident at the 11-03 meeting refers to an "emergency injunction case"
  heard that day in Common Pleas `[verified]` as said, which may be this case.
- The 11-03 minutes also record that "a new lawsuit was served over the weekend" and that a motion to
  enter executive session on it failed 4-3 (yes Bean, Thackery, Collier) `[verified]`. Whether that
  suit is *Crist*, or what it is, is `[open]`.

### The mayoralty and the ballot

- `[verified]` Eugene "Gene" Fields is mayor. He was to be sworn in on Thursday 2026-11-19 in the
  Municipal Courtroom (11-17 minutes), and the 12-01 minutes record his first meeting as mayor. The
  City site lists "Mayor Gene Fields, 2026-2027". He told Council on 11-17 that he will meet Thor
  "only … if all counsel is there" `[verified]` as said. This also explains the 11-17 note that the
  board's ballot listed Fields alone: he was the only successor on the ballot.
- `[open]` **Official certification.** The 11-17 update's three unofficial rows have not been
  re-read against the board's certified canvass. That Fields was seated is consistent with
  certification of the recall, but it is not the canvass. The **charter amendment's** certified
  result is still unread. Capture the Champaign County BOE's certified abstract.

### Moratorium committee and water

- `[verified]` as said (11-17): moratorium-committee member Carafa told Council that the City water
  supply is "built to handle 4.8 million gallons per day" against current use of 1.8 MGD, that the
  aquifer is rated "highly susceptible" by Ohio EPA, and that the WPCF runs "well under
  half-capacity" except in wet weather. The 1.8 MGD figure agrees with the `[verified]` 1.76 MGD
  2024 withdrawal (§1, Hydrology screen). The **4.8 MGD supply capacity is new** and is the first
  denominator for lead `URB-WATER-METER`. It stays `[verified]` only as said until the water
  system's own capacity figure is read. On the register's own bracket, 0.49–1.64 MGD is 10–34% of
  that capacity `[inference]`.
- `[verified]` The committee is delivering its "Urbana Data Center Standards Report" in sections.
  Decommissioning, air quality & EMF, and benefits were ready on 12-01. The **2026-12-15 packet
  part 2** carries the subcommittee recommendations (not ingested; see the council README). The
  packet notes that "since Ord. 4635-26, data centers are not a listed use" and that the charter's
  coverage turns on **7.5 MW** whether or not a facility is a data center. Both are the committee's
  reading.

### Unchanged since 2026-11-17

- The Urbana Township Trustees' 2026-10-05 hearing outcome is still not published on
  urbanatownship.com/public-notices. The page now headlines a **2026-12-21 5:00 p.m.** meeting
  with no stated subject.
- No construction-stormwater NOI, air PTI or interconnection instrument for the campus. (Corrected
  2026-12-26: a PJM request that is probably the campus's dates from 2025-07-08.)

### Instruments to pull (added 2026-12-18)

1. **2026 CV 00112** — the 2026-12-09 decision and entry (the docket is read; the image is not
   captured), the merit briefs and the County Prosecuting Attorney's amicus. Watch for a notice of
   appeal to the Second District by about 2027-01-08 (#1360).
2. **Res. 2740-26 and the MOU with Exhibits A–C** — R.C. 149.43 to the Clerk of Council. The offer
   was withdrawn, but it remains a record.
3. ***Crist v. City of Urbana*** — court, number, complaint and the injunction ruling.
4. **Champaign County BOE certified abstract**, 2026-11-03 (charter amendment and recall).
5. **County ↔ Thor earnest-money dispute** ($30,000) and the prosecutor's land letter cited on 10-20.
   These close or revise the 94.11-ac County contract question (§1).
6. **2026-12-15 council packet, part 2** — the moratorium committee's standards report.

### Sources (added 2026-12-18)

- Corpus: `data/documents/urbana/council/2026-{10-06,10-20,11-03,11-17,12-01}_approved_city_council_meeting_minutes.pdf`.
- <https://www.peakofohio.com/featured-news/judge-upholds-urbanas-rejection-of-thor-data-center-application/> (2026-12-09)
- <https://www.peakofohio.com/local-news/city-of-urbana-issues-statement-after-ruling-in-thor-equities-case/> (2026-12-10)
- <https://www.wdtn.com/news/miami-valley-data-centers/court-upholds-urbana-decision-to-reject-data-center-plan/>
- <https://www.springfieldnewssun.com/local/urbana-data-center-project-in-limbo-after-developer-withdraws-mou/article_5e9997eb-c68f-5a1a-9dc6-73a20ffc352a.html> (2026-11-19)
- <https://www.peakofohio.com/local-news/46917/> (2026-11-04)
- <https://everysettlement.com/data-center-lawsuit-tracker/> (tertiary; a pointer, never a source)
- <https://urbanaohio.com/mayors--directors.html>

## Update 2026-12-26 — PJM did carry an Urbana request

The #1353 search recorded, as `[verified]`, that no AES Ohio request at PJM named Urbana. **That was
wrong.** PJM's [2025-07-08 deck](https://www.pjm.com/-/media/DotCom/committees-groups/committees/teac/2025/20250708/20250708-item-05---dayton-supplemental-projects.pdf), slide 6, carries need `Dayton-2025-006`: a customer near AES
Ohio's Urbana Substation asking for **150 MW by 10/2026 and 300 MW by 6/2030** `[verified]`.

- It is probably this campus `[inference]`: the star on PJM's map falls about 0.1 mile from the Thor
  parcels. The filing names no customer.
- It is a request. No later Dayton deck read carries it, so whether it is still live is `[open]`.
- The floor-area bracket (34.5 to 115 MW) is unchanged. It is a computing load, and the request is a
  grid total for an unnamed customer.

The deck is held in `data/documents/grid/urbana/`. The evidence and its limits are in
[`facility-power-instrument-search.md`](facility-power-instrument-search.md) §1a. New lead:
`URB-PJM-NEED`.

## December 31, 2026 · What Ohio EPA approved under 251995W

[verified] [Ohio EPA's December 22, 2025 deficiency letter, p. 2](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=3948090)
asked for labels for the structures in the western portion of the plan.
[CEC Figure 2, dated December 29](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=3962107)
labels an electrical substation southwest of a detention basin, a commercial
or industrial building to the east, and offices near US 68. Its title block
names JDS Equities II LLC. The [application](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=3962086)
and [January 8, 2026 authorization, pp. 1–2](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=3963850)
name Urbana Owner I LLC. The project point (40.0887, -83.7611) refers to the
development as a whole. Do not use it to locate the substation.

[verified] The authorization allows 0.07 acre of Category 1 wetland fill
through January 8, 2028. The [January 16 receipt](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=3973368)
records $11,050 for 0.2 acre of mitigation credits. [Ohio EPA confirmed compliance](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=3975695)
on January 20 for that purchase. The separate city site-plan dispute remains
outside this authorization. [open] The map gives no substation rating,
cooling schedule or tenant for the industrial building.

## Power estimate scope, January 1, 2027

[reference] The city-hosted [Urbana Technology Hub overview](https://www.urbanaohio.com/uploads/1/2/4/6/124631710/project_overview_-_urbana_technolody_hub.pdf#page=3)
pairs a single story with an approximate 460,000 sq ft footprint. [inference]
Use that footprint as gross area for the proposed building only. The density
band remains assumed.
