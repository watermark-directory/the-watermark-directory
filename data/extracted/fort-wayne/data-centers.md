# Fort Wayne / Allen Co., IN — Data-Center Activity Register

Discover-and-pin register for the Fort Wayne watershed point (St. Joseph + St. Marys → **Maumee**
headwaters). Status **as of 2026-11-02** (#1262). Tags are BOSC evidentiary discipline:
`[verified]` = cited primary/government source, `[reference]` = secondary source or a party's own
self-report (leads only, never a finding), `[inference]` = arithmetic or pattern from cited inputs,
`[open]` = not found in any public source yet. This records the public record as of the date above
and the primary instruments to *pull*. Nothing here is fabricated; every figure is cited or marked
`[open]`.

This register is the **activity log**. The facility itself — operator, codename, phases, timeline,
utility — is documented in [`datacenter-facility.md`](datacenter-facility.md) and is not repeated
here. The corpus-held IDEM documents are under `data/documents/idem/fort-wayne/`, with extractions
under `data/extracted/idem/fort-wayne/`.

## Disambiguation guardrail — run first, always

- **Allen County, Indiana (FIPS 18003)** is the scope. **Allen County, Ohio** is Lima's county;
  nothing in Lima's land-assembly graph bridges to this site.
- **Hatchworks LLC** is the permittee on the Phase 3 §401 approval; Google is the operator by the
  facility file's sourcing. Do not merge the two as one entity without a document that does.
- **Wabash County, IN** (§3) is a neighbouring county's moratorium — context, not an entry.

## 1 — Google "Project Zodiac" (GCP), Phases 1–3

### 1.1 — Phase 3 water-quality certification `[verified]`

- IDEM **§401 WQC001454 — APPROVAL**, issued **2026-06-05**, authorized impacts to be completed by
  **2028-06-05**; permittee **Hatchworks LLC**, on the 858-acre parcel; **Adams Ditch** relocation
  of **3,415 lf / 0.78 ac**. Source: `data/documents/idem/fort-wayne/WQC001454-Section-401-WQC-Approval.pdf`;
  extraction `data/extracted/idem/fort-wayne/wqc001454.idem.yaml`. The public notice, the hearing
  record and IDEM's response to comments are filed alongside it.
- This closes the "final decision `[open]`" of the 2026-11-02 NW-Ohio sweep. An undated Inside
  Indiana Business "IDEM approves" headline was **not** used: it may describe Phase II.

### 1.2 — Emergency generation (air) `[verified]` + `[inference]`

- **Two final permits, now held** (#1450). IDEM approved **construction** of the expansion on
  2026-04-10 (SSM 003-48739-00530) and its **operation** on 2026-06-01 (SPM 003-48840-00530, the permit
  in force). Extractions: `data/extracted/idem/fort-wayne/48739f.idem.yaml` and `48840f.idem.yaml`.
- **174 diesel emergency generators:** Gen 1–34 (approved 2024) and Gen 35–174 (approved 2025), each a
  "rated maximum of 4,043 Bhp (3,015 kW)". That is engine output. The electrical rating is not stated
  `[open]`. The permit also covers 179 diesel tanks and 64 cooling towers. It does not say what is built.
- **Limits:** NOx, CO and VOC from the 174 generators, each at most **244 tons** in any twelve months. The
  2024 permit capped NOx alone, at 240 tons for 34 generators. Tons are now counted by hours run, not fuel
  burned.
- `[inference]` At ~2.9 MW electrical each, the 174 units are about **505 MW** of backup, and the profile
  estimates **~445 MW** of computing load (405–485) for the full permitted campus. The first 34
  generators account for about 87 MW of that. Neither figure is stated by any permit.
- ⚠️ The permit is not consistent on the count: condition D.1.6 names "Gen 1 through Gen 179".
- ⚠️ Both PDFs carry residents' personal details from the comment record. They are not cleared for
  public download.
- `[reference]` IDEM approval of the 140-generator modification reported 2026-04-14/15 (WBOI, IPM).
  A further application for **228 more generators** was reported in September 2026 (WANE, Journal
  Gazette, WBOI 2026-09-21, 21Alive). No IDEM permit number for it has been read `[open]`.

### 1.3 — Water / hydrology hook

- **Cooling is evaporative** `[verified]`: 64 towers, each recirculating up to 6,000 gallons per minute.
  The state's response to comments (48840f.pdf, 0-based p. 135) says the water comes from the City's
  Three Rivers Water Filtration Plant and that blowdown goes "back to the local water treatment
  facility".
- **No volume is stated** `[open]`: not the draw, the evaporation or the discharge. The same page calls
  6,000 gpm per tower "the maximum water usage". The permit uses that number for recirculation, so it is
  not read as a draw.
- The City's treatment plant is the P.L. Brunner WPCP (NPDES IN0032191) — see
  [`wwtp-receiving-water.md`](wwtp-receiving-water.md) and `wwtp-in0032191.dmr.yaml`. The permit does not
  name the receiving plant, so that this is the one is an `[inference]`.

- **An estimate exists, under seal** `[verified]`: the City filed one in its water rate case, and the
  state commission sealed it on 2026-06-17 (Cause No. 46311, pp. 22-25). The order says "a global
  technology company's data center" and does not name Google `[inference]`. See
  [`iurc-46311-water-rates.yaml`](iurc-46311-water-rates.yaml).

## 2 — City of Fort Wayne: proposed moratorium and review commission

- `[reference]` On **2026-09-08** Councilwoman **Rohli Booker** introduced a one-year moratorium on
  new data-center development (reported as not affecting the existing Google campus) and an
  ordinance creating a "Community Infrastructure and Environmental Review Commission".
  Councilman Jehl withdrew his June task-force proposal (WBOI 2026-09-09). **The vote outcome is
  `[open]`** — no Council journal has been read.

## 3 — Elsewhere in the region (context, not entries)

- **Wabash County, IN — Ord. 2026-85-08** `[verified]` (scanned PDF; page images read): a temporary
  moratorium on data centers adopted **2026-08-31**, signed by Commissioners Niccum, Ross and Dawes,
  attested by Auditor Shelly Baucco. It covers the unincorporated county, and LaFontaine, Lagro and
  Roann only on their own adoption; it runs until the zoning amendment or **18 months**, whichever
  is sooner. Not committed to the corpus.

## Instruments to pull (priority order)

1. ~~IDEM **final** air permits~~ — pulled and extracted 2026-12-25 (§1.2).
2. IDEM application for the reported 228-generator expansion (permit number, engine rating).
3. Fort Wayne Common Council journal for the Booker moratorium + commission ordinances.
4. Make-up water **volume** for the cooling towers (City Utilities agreement). The source is known, and an
   estimate is under seal (§1.3). Also the City's 46311 compliance filing of 2026-07-10.

## Sources

- `data/documents/idem/fort-wayne/WQC001454-Section-401-WQC-Approval.pdf` (and the notice, hearing
  and response-to-comments files beside it) `[verified]`
- `data/documents/idem/fort-wayne/48739f.pdf` and `48840f.pdf` (final permits) `[verified]`
- `data/documents/idem/fort-wayne/48739d.pdf` (the 2025 hearing draft they replaced) `[verified]`
- `data/documents/idem/fort-wayne/47378f.pdf` `[verified]`
- `data/documents/fort-wayne/iurc/ord_46311_061726.pdf` `[verified]`
- WBOI 2026-04-14: <https://www.wboi.org/business/2026-04-14/idem-grants-google-data-center-developers-permits-for-additional-emergency-generators> `[reference]`
- WBOI 2026-09-09: <https://www.wboi.org/government/2026-09-09/fort-wayne-city-councilwoman-introduces-ordinances-to-rein-in-future-data-center-development> `[reference]`
- Wabash Co. Ord. 2026-85-08: <https://secure.in.gov/counties/wabash/files/ordinances/2026-85-08-Ordinance-Imposing-a-Temporary-Moratorium-on-Data-Centers.pdf> `[verified]`
