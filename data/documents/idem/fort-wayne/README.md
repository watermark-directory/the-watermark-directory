# IDEM — Fort Wayne source documents

Indiana Department of Environmental Management (IDEM) source documents for the Fort Wayne
(Allen County) watershed point. The first non-Ohio jurisdiction in the corpus; `idem/` is
the Indiana peer of `oepa/`, scoped per site (`idem/<site>/`). Three subjects live here:

1. **Hatchworks LLC / Project Zodiac** — Google's data-center campus air permits (Office of
   Air Quality) and the Phase 3 §401 Water Quality Certification (Office of Water Quality),
   7510 Zodiac Way, Fort Wayne, IN 46816.
2. **City of Fort Wayne P.L. Brunner Water Pollution Control Plant** — the municipal WWTP's
   NPDES discharge permit (IN0032191), the receiving-water record (#1453).
3. **City of Fort Wayne Three Rivers Filtration Plant** — the drinking-water construction permit for the
   Adams Center Road water tank (WS-13024, #1454).

This is **raw, immutable, LFS-tracked source evidence** (chain of custody). Files keep
their AS-RECEIVED IDEM portal names (permit/document number + a stage suffix — `f` final,
`d` draft); canonical names + content-verified dates are recorded non-destructively in
[`filename-map.yaml`](filename-map.yaml). Do not rename or alter a source byte in place.

## Source

Indiana DEM Permit Status Search — <https://apps.idem.in.gov/PermitStatusSearch/>
(facility: Hatchworks LLC; IDEM **AI ID 133680**; OAQ Stationary Source ID **1800300530**).

## Contents

| File | Permit | Level | Date | Pages |
|---|---|---|---|---|
| `47378f.pdf` | `003-47378-00530` | Title V New Source Construction (Minor PSD/EO) | 2024-09-06 | 226 |
| `47378PN-JS.pdf` | `003-47378-00530` | NSC/Part 70 — public-comment notice (procedural) | 2024 | 2 |
| `caats-confidentiality.pdf` | `003-47378C-00530` | **Confidentiality Claim** (CBI on the engine rating) | 2023-12-27 | 1 |
| `48739d.pdf` | `003-48739-00530` (+ `003-48840-00530`) | Part 70 Significant Modification — public-hearing draft | 2025-11-13 | 187 |
| `48739f.pdf` | `003-48739-00530` | Significant Source Modification — **final**, approval to construct | 2026-04-10 | 1,440 |
| `48840f.pdf` | `003-48840-00530` | Significant Permit Modification — **final**, the operating permit in force | 2026-06-01 | 1,438 |

⚠️ **`48739f.pdf` and `48840f.pdf` are not cleared for public download.** About a thousand pages of each
are the public-comment record: residents' names, home and e-mail addresses, petition signatures, health
details and mailing labels. Clearing either needs a redacted copy, not a review of the permit pages.

The **confidentiality claim** (`caats-confidentiality.pdf`) is why the 2024 air permit discloses only heat
input (26.4 MMBTU/hr) and not the engine electrical rating — the genset nameplate was claimed as CBI
(received 2023-12-27, contact Robin Fried), so `SiteProfile.facility.genset_mw` was worked back from it (#360).
The 2026 permits state the engine output, 4,043 Bhp (3,015 kW), for all 174 generators. They still state no
electrical rating, so `genset_mw` stays *derived*, now from engine output.

The facility is a **Title V (major) air source** — for a data center, the permitted units
are the standby/backup engine fleet. The 2024 NSC permit is the construction authorization;
the 2026 permits are its significant modification: one approves construction of the expansion, the other its
operation. Ties to `watermark.sites` `_FORT_WAYNE` (#360/#362) and the Hatchworks parcel assemblage
(`data/reference/fort-wayne/bosc-parcels.geojson`).

### §401 Water Quality Certification WQC001454 (Phase 3 — the contested-permit record)

IDEM Office of Water Quality, Waterways Section. The complete administrative record of the
**Section 401 Water Quality Certification** for **Project Zodiac Phase 3** — the campus
expansion (USACE `LRE-2023-00646-102`). The documents name the applicant verbatim as
**"Google Data Center"** (applicant Marc Stern / Hatchworks LLC; agent EMH&T). Phase 3 relocates
**Adams Ditch** (3,415 lf / 0.78 ac) and fills **0.84 ac of forested wetland** to build DC06/DC07,
with mitigation via the Maumee Service Area + Openings stream/wetland banks. The cert was **issued
2026-06-05 over organized public opposition** (Hoosier Environmental Council et al.).

| File | Stage | Date | Pages |
|---|---|---|---|
| `notice_20260403_401_wqc001454.pdf` | public notice (application summary) | 2026-03-13 | 9 |
| `043026-IDEM-Hearing-ORIGINAL.pdf` | public hearing transcript | 2026-04-30 | 90 |
| `public-comments-compiled.pdf` | compiled public comments | 2026-04 | 295 |
| `Response-to-Public-Comments-WQC001454-...pdf` | IDEM response to comments | 2026-06-05 | 11 |
| `WQC001454-Section-401-WQC-Approval.pdf` | **APPROVAL (final, issued)** | 2026-06-05 | 14 |

The campus stormwater receiving water is **Adams Ditch** (an unnamed tributary of Doctor Ditch;
**Maumee watershed, HUC 04100005**) — distinct from the Fort Wayne WWTP's Maumee-mainstem receptor.

### NPDES IN0032191 major renewal + Streamlined Mercury Variance (the WWTP receiving-water record)

IDEM Office of Water Quality. The **draft NPDES renewal** for the **City of Fort Wayne P.L.
Brunner Water Pollution Control Plant** (NPDES **IN0032191**, 2601 Dwenger Avenue) — the basin's
largest POTW, discharging to the **Maumee River** via Outfalls 001/002 (average design flow **74
MGD**, peak **100 MGD**). This is the municipal WWTP's own discharge permit, distinct from the
Google/Hatchworks campus §401 record above. Public-noticed **2026-05-29** (comments closed
2026-06-29); the **final permit + responsiveness summary are not yet issued** (imminent pulls).

| File | Stage | Date | Pages |
|---|---|---|---|
| `notice_20260629_npdes_in0032191.pdf` | **DRAFT** package — public notice + cover letter + draft permit + Fact Sheet | 2026-05-29 | 87 |

The single as-received file is the full draft package. Its Fact Sheet is the permit-grounded source
for [`../../../extracted/fort-wayne/wwtp-receiving-water.md`](../../../extracted/fort-wayne/wwtp-receiving-water.md):
the **cited Q7,10 = 40 cfs (26 MGD)** at the outfall → **0.35:1 dilution** (Bullerman Ditch-Maumee
River watershed, HUC-12 041000050102, AU_ID INA0512-02); new cadmium/cyanide/lead WQBELs on 60-month
compliance schedules; the mercury SMV renewal (interim 1.8 ng/l); TP 1.0 mg/l; TN monitor-only; and
the Federal Consent Decree **2:07-cv-00445** / Agreed Order 2008-178333-W CSO endgame (LTCP fully
implemented 2025; Final Post-Construction Monitoring Report still owed).

## Known gaps & caveats

- The IDEM table also lists a Hazardous Waste ID (`INR000158436`, 2025-03-11), not captured here.
- The press reports a further application for 228 generators (September 2026). No permit number for it
  has been read, and nothing from it is held.
- The air permits are extracted by hand under `data/extracted/idem/fort-wayne/`; the extract pipeline's
  profiles do not cover them.
- A stray file in the source drop (`23665f.pdf` = Keller Crescent Company, Indianapolis) was
  **not** ingested; it is an unrelated facility. The exclusion is recorded in `filename-map.yaml`.

### Drinking-water construction permit WS-13024 (the Adams Center Road tank, #1454)

IDEM Office of Water Quality, Drinking Water Branch, from the state's
[Virtual File Cabinet](https://vfc.idem.in.gov/DocumentSearch.aspx) (water system 5202020, AI ID 110083).
The permittee is the City's filtration plant. None of the four files names Google, Hatchworks, a cost or a
payer. The application and plans are not in the state's file under this permit.

| File | Stage | Date | Pages |
|---|---|---|---|
| `83931679.pdf` | **Permit, issued** | 2026-01-28 | 6 |
| `83948603.pdf` | The City's start-up e-mail | 2026-01-29 | 1 |
| `83905683.pdf` | IDEM letter to the Mayor: application received | 2025-12-16 | 1 |
| `83931684.pdf` | Public notice | 2025-12-16 | 1 |
