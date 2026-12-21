# Wright-Patterson AFB / Dayton (Greene + Montgomery Co.), OH — Data-Center Activity Register

Discover-and-pin register for the WPAFB watershed point — the **Mad River / Great Miami**
corridor and the Dayton defense metro. Status **as of 2026-07-02**; §3 (the posture layer, #1400)
added **2026-12-21**, and it changes §2: a sited proposal now exists in Montgomery County. Tags are BOSC evidentiary
discipline: `[verified]` = on-record in a government/primary source (often two+), `[reported]` =
credible secondary / investigative journalism, not officially confirmed, `[reference]` =
published-record assertion carried in the corpus, `[inference]`, `[open]`.

**This is a scaffold, not a completed sweep (#467).** Unlike the greenfield Miami sites, WPAFB is
the **one Miami node that already carries a corpus thread** — but that thread is *published-record
DoD-cloud context, not a sited facility*. This register (a) records the corpus-grounded DoD-cloud
thread and (b) frames the sited-facility scan whose expected outcome is a **flat no-primary-record
finding**. The web-research pass (parcel / SOS / OEPA permit) is still **to-run**; every
open item below names the primary instrument to pull. **Nothing here is fabricated.**

## Register discipline — two distinct registers, kept separate

1. **The DoD-cloud *customer* register** (below, §1) — legitimately WPAFB's relevance: the
   regulated/air-gapped defense-cloud thread. It is **entity-level published record**, not a sited
   facility, and is **not** the Lima Bistrozzi land-assembly graph — do **not** bridge them.
2. **The sited-facility scan** (§2) — a parcel/SOS/permit search for any *sited* data-center land
   assembly in the Dayton/WPAFB corridor. Handle the **WPAFB federal enclave** (military land
   absent from county CAMA) as its own register (cf. Lima's `UNITED STATES` parcel-owner entity).

## 1 — The DoD-cloud thread (published record, in-corpus) `[reference]`

The distinctive data-center variant here is **regulated/air-gapped DoD cloud (IL5/IL6)**, not
hyperscale. It is already in the BOSC corpus as published record:

- **Written testimony §8 "Ohio defense footprint"** — Google Distributed Cloud air-gapped
  appliance holds DoD **IL5**, MIL-STD-810H; the Air Force **Rapid Sustainment Office (RSO)** a
  named early customer; **GDIT + Google Public Sector** demoed at **Exercise Mobility Guardian
  2025**. `[reference]` Source (in-corpus):
  `data/extracted/legal/select-committee-2026/relator-testimony/bosc-written-testimony-2026-06-01.md`
  (cited to Google Cloud blog, Breaking Defense, Defense One, GDIT). This is a **secondary /
  published-record** assertion inside a relator's own testimony — defensible as published record,
  **not** a primary land or permit instrument.
- **Cloud-consumer profile** — Tier-3 entry "Wright-Patterson AFB-adjacent suppliers (corridor)",
  `confirmed_cloud_relationship: GDIT (WPAFB Rapid Sustainment Office hub, per published record)`,
  location "corridor (Greene County hub)". `[reference]` Source (in-corpus):
  `data/entities/profiles/cloud-consumer-candidates.yaml` (the WPAFB-adjacent-suppliers entry).
- **IL5/IL6 is entity-level, explicitly not tied to a sited facility.** `docs/legal/mandamus-analysis.md`
  records Google Distributed Cloud + air-gapped appliance reaching IL6 / Top Secret as an
  *entity-level* capability, "not tied to the Lima site" — the same caution applies at WPAFB.
  `[reference]`

**Analytical frame (keep, don't overclaim):** the "government-cloud premium" (≈20–30% above
commercial) and the **structurally-barred-local-tenants** argument — an IL5/IL6 enclave cannot
host a local hospital, bank, or county. This is the corpus's own framing (written testimony
§ government-cloud premium), carried as `[reference]`. `[inference]` on the exact premium band.

### To confirm / expand (§1 instruments)

- **RSO / GDIT cloud hub** — pull the primary sources behind the testimony (Google Cloud public-
  sector blog; Breaking Defense; Defense One; GDIT press) and pin whether any **sited** RSO cloud
  facility exists vs. an entity-level authorization only. `[open]`
- **Google Distributed Cloud IL5/IL6 authorization record** — DISA Provisional Authorization / the
  Google Cloud IL6 announcement (already linked in `mandamus-analysis.md:495`). `[open]`
- **Exercise Mobility Guardian 2025** — GDIT/Google Public Sector role, primary press. `[open]`

## 2 — Sited-facility scan (expected: flat no-primary-record) `[open]`

> **Superseded for Montgomery County on 2026-12-21**: see §3.5, Project Flyer in the City of
> Union. The statements below are the 2026-07-02 state and are kept as written.

`[verified]` **The BOSC corpus holds zero primary records** — no Montgomery/Greene County deed,
NPDES permit, SOS shell filing, or meeting record — of a *sited* data-center facility in the
Dayton/WPAFB corridor (the corpus is entirely Lima/Allen County; see the onboarding findings pass,
`data/research/onboard-wpafb-*/findings.md`). The county employment mix is consistent with **no
existing IT-hosting cluster**: Montgomery Information (NAICS 51) LQ **0.90**, Prof/Sci/Tech (NAICS
54) LQ **0.81** — neither elevated (BLS QCEW 2023, `data/reference/economics/wpafb/baseline.yaml`).

This scan is **to-run**; commit a **dated, sourced flat no-activity finding** if the web pass
confirms nothing sited. Do **not** infer a facility from the DoD-cloud thread in §1.

### Instruments to pull (priority order)

1. **Montgomery County Auditor / GIS + Greene County Auditor / GIS** — parcel sweep for large
   contiguous industrial assembly near the base / I-675 / Dayton corridor; owner of record,
   transfer dates. (GIS endpoints are `[open]` on the profile — `parcels_url="TODO"`.)
2. **Ohio SOS business search** — new LLC/shell formations tied to any assembly (the Lima/Piqua
   pattern: a single-purpose shell holding the entitlements). Keep any find a **separate register**.
3. **Ohio EPA / EPA ECHO** — **re-aimed (#1883):** not OHD000001, which Ohio EPA withdrew on
   2026-07-21 and which will never issue. Look instead for **construction-stormwater** coverage
   under the ordinary construction general permit (master `OHC000000`), an **individual** NPDES
   permit or application, and any new industrial NPDES near the corridor. A campus on a municipal
   sewer holds no NPDES permit at all — the host city's **industrial-user / pretreatment permit**
   is what would disclose cooling discharge there (#1688). (ECHO Great-Miami inventory is
   already committed: `data/reference/echo/great-miami-wwtp.potw.yaml`.)
4. **AES Ohio (DP&L) large-load / PJM interconnection queue** — a >100 MW tap in the DAY zone is
   the earliest hard signal of a sited campus. `[open]`
5. **City/County zoning & rezoning dockets** — Dayton, Riverside, Beavercreek, Fairborn, Huber
   Heights; heavy-industrial rezonings 2023–2026. `[open]`
6. **WPAFB federal enclave** — treat separately; federal/military land won't appear in county CAMA.
   The base's own IT/cloud footprint is a DoD real-property question, not a county parcel. `[open]`

## 3 — Posture layer and the first sited proposal (#1400) — 2026-12-21

Captures are under `data/documents/wpafb/posture/`, with URL, fetch time and sha256 in
`data/documents/wpafb/SOURCES.yaml` (`posture_sources`). The Dayton, Fairborn and Union scans have
no text layer; they were read by OCR, so cite them by page and check the image, never the OCR.

**These are corridor record, not this site's facility.** WPAFB's `facility` domain is the
enclave itself (#1664). A ban is not a facility, and a campus in another municipality is not
bridged into the profile (#1400's own discipline).

### 3.1 City of Dayton — data centers prohibited in all districts `[verified]`

- **Emergency Resolution No. 6927-26**, adopted **5-0 on 2026-04-22**: a moratorium "not to
  exceed one hundred eighty (180) days" on accepting and processing zoning, occupancy and
  building approvals for data centers, effective immediately, exempting projects already
  permitted or with an application pending (`dayton/commission-minutes_2026-04-22.pdf`, book
  p. 2516; text at `commission-agenda-packet_2026-04-22.pdf` PDF pp. 111–112).
- **Ordinance No. 32194-26** (Plan Board case PLN2026-00037; Plan Board recommended approval 7-0
  on 2026-04-14): first reading and public hearing 2026-06-17, **passed 4-0 on second reading on
  2026-06-24**, the Mayor absent and excused (`commission-minutes_2026-06-24.pdf` p. 4, book
  p. 2593; `planboard-minutes_2026-04-14.pdf`). The text (packet of 2026-06-24, PDF pp. 282–286)
  defines "Data Center" as "a physical room, building, or facility that primarily houses
  infrastructure …", and enacts §150.417 Prohibited Uses: the listed uses "are prohibited in all
  Districts", item (4) "Data centers". The packet copy is stamped DRAFT.
- `[open]` The effective date (the ordinance carries no effective-date section) and the signed
  or codified text.
- Press frames the ban as part of the AdaptDayton rewrite and reports a 100,000 sq ft threshold
  `[reported]`. The record shows a standalone text amendment bundled with gas-station and
  car-wash rules, and the ordinance text states no size threshold.

### 3.2 Washington Township (Montgomery Co.) — 360-day moratorium `[verified, not captured]`

Limited Home Rule **Resolution HR2026-002**, a 360-day moratorium on zoning permits and approvals
for new data-center uses, adopted as an emergency **3-0 on 2026-04-20** (motion M2026-076),
trustees' regular-session minutes p. 4. Read on the township's Laserfiche portal on 2026-12-21;
the bytes were not captured (Cloudflare challenge) and the resolution is not posted on the
township's resolutions page. A Zoning Commission workshop (2026-10-20) took up making data centers
conditional rather than by-right; `[open]` whether anything was adopted.

### 3.3 City of Fairborn (Greene Co., the base's front door) — 12-month moratorium `[verified]`

**Resolution 38-26** sets twelve-month moratoriums on approving data centers, self-storage, and gas
stations / convenience stores / car washes, extendable by up to six months. Adopted **6-0 on
2026-08-17** (`fairborn/council-minutes_2026-08-17.pdf` pp. 1–3; text and the city planner's memo
in `res38-26_packet_council-2026-08-17.pdf`). It takes effect "at the earliest time permitted by
law"; the exact date is `[open]`.
⚠️ #1400's "Fairborn restrictions passed by ~2026-04" is **not supported**: no data-center item
appears on any Fairborn council, work-session or planning-board agenda from January through July
2026. The undated press report of a six-month crypto-mining ban matches no 2026 instrument.

### 3.4 PUCO 25-0958-EL-AIR — the AES Ohio rate plan `[verified in part]`

The docket consolidates 25-0958-EL-AIR, -0959-EL-AAM, -0960-EL-ATA and -0961-EL-RDR. On
**2026-12-16** the Commission filed a 39-page Opinion & Order that "adopts the stipulation
resolving all issues" in AES Ohio's three-year rate plan (`puco/DocumentRecord_OpinionOrder_2026-12-16.html`,
`CaseRecord_25-0958-EL-AIR.html`).

- `[open]` **The data-center tariff's terms.** The Order PDF, the Staff Report and the
  Stipulation all sit behind a reCAPTCHA on DIS and were not captured (Order CMID
  A1001001A26L16B45804H00666). A reading of the Order's first pages on screen puts the Staff
  Report's filing at 2026-05-19 (not the reported 05-21) and the Stipulation at 2026-07-21, with
  the City of Dayton among its signatories. Those are `[reported]` here until the PDF is captured.
- `[reported]` AES Ohio's 2026-07-21 release says the settlement includes "a new Data Center
  Tariff as recommended by the PUCO"
  (<https://www.aes-ohio.com/press-release/aes-ohio-files-unopposed-settlement-its-three-year-rate-plan>).

### 3.5 City of Union (northern Montgomery Co.) — "Project Flyer", a sited proposal `[verified]`

The §2 negative no longer holds for Montgomery County. At the Union council meeting of
**2026-11-23** (`union/council-minutes_2026-11-23.pdf`, read by OCR):

- Panattoni presented **Project Flyer**, a proposed cloud-computing campus on approximately 201
  acres along North Montgomery County Line Road and Peters Pike: four data-center buildings, an
  administration building and a substation yard, with "300 megawatts of capacity from AES Ohio"
  estimated and initial operations anticipated in 2028. These are the developer's own figures.
- The city manager said the property is zoned L-1 Light Industrial, that a data center is a
  permitted use there ("you do not" have a role, Council was told), that a height variance is
  expected and would go to the BZA, and that he had signed a nondisclosure agreement at the
  prospective client's request. He described annexation steps with a county hearing on
  2026-12-15, without stating that this site needs one.
- Proposed payments to the City of $12 million a year for 15 years ($180 million) and about
  $28.3 million of infrastructure, including $11.8 million for "a potential nonpotable water
  system" with a force main from the wastewater plant; use of treated wastewater "remained under
  evaluation". A 327-signature petition for a special election was delivered the same day.
- The special meeting of **2026-12-17** listed **Ordinance 1813** (a 180-day data-center
  moratorium) and **Ordinance 1814** (submitting a citizen-initiated charter section 9.05,
  "Prohibition of Construction of a Data Center", to a special election)
  (`union/special-council-agenda_2026-12-17.pdf`). `[open]` The outcome of both.
- `[open]` The tenant; which county the parcels lie in (the road is the Montgomery–Miami line);
  any annexation; and any Ohio EPA air PTI or construction-stormwater coverage, which was not
  searched, so no negative is asserted.
- `[inference]` Not this site's facility. Union lies on the far (northwest) side of Dayton from
  the base, off the Mad River reach this site screens. Whether it belongs to a watershed point of
  its own is a registry question for the user, not something this register settles.

## Hydrology hook (for any sited find)

The WPAFB receiving-water story is **groundwater**, not surface 7Q10 — see the groundwater screen
(`data/extracted/wpafb/groundwater-screen.md`, #463): the Great Miami / Mad River **Buried Valley
sole-source aquifer** + the TCE/PFAS plume. Any sited campus's consumptive draw must be screened
against the **buried-valley supply**, not just in-stream low flow. Surface dischargers of record
(committed ECHO): Fairborn WRC (OH0025062, 6.0 MGD → Mad River); Western Regional WRF (OH0026638,
20.0 MGD → Great Miami River). `[connector]`

## Sources

- Written testimony §8 (in-corpus, published record):
  `data/extracted/legal/select-committee-2026/relator-testimony/bosc-written-testimony-2026-06-01.md`
- Cloud-consumer profile (in-corpus): `data/entities/profiles/cloud-consumer-candidates.yaml`
- Mandamus analysis (IL5/IL6 entity-level caution): `docs/legal/mandamus-analysis.md:495`
- Google Cloud (GDC air-gapped appliance IL6): [google-distributed-cloud … IL6 authorization](https://cloud.google.com/blog/topics/public-sector/google-distributed-cloud-gdc-gdc-air-gapped-appliance-achieve-dod-impact-level-6-il6-authorization)
- Onboarding self-research pass: `data/research/onboard-wpafb-wright-patterson-afb-data-center-a-2026-06-22/findings.md`
- Ohio EPA (data-center general permit OHD000001): [wastewater-discharges-from-data-centers--general-permit](https://epa.ohio.gov/divisions-and-offices/surface-water/permitting/wastewater-discharges-from-data-centers--general-permit)
