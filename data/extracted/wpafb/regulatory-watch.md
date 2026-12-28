# WPAFB — standing PFAS / CERCLA regulatory watch (#1399)

Watch pass **2026-12-21**. This register records where each live regulatory thread stood on that
date, from the primary instrument where one could be read. It is not a finding about the
contamination itself, which rests on the record ingested under #1397
(`cercla-ffa-1991.epa.yaml`, `ssa-53fr15876.epa.yaml`, `dayton-ccr-2025-pfas.md`).

Tags: `[verified]` means read in the captured primary instrument named beside it. `[reported]`
means press only. `[inference]` is a labelled reading. `[open]` means no instrument was read.
Every capture is under `data/documents/wpafb/watch/`, with URL, fetch time and sha256 in
`data/documents/wpafb/SOURCES.yaml` (`watch_sources`).

**Identifier.** EPA's site profile (Superfund site id 0504939) gives the EPA ID as
**OH7571724312**, NPL status Final `[verified]` (`epa-siteprofile-second.docdata-0504939.html`).

## 1 — Sixth CERCLA five-year review

- `[verified]` EPA's Cleanup Progress tab, which is built from SEMS, lists **"Most Recent
  Five-Year Review 10/08/2025"**. The sitewide series reads 04/20/2000, 12/09/2005, 12/09/2010,
  12/09/2015, 12/04/2020 and 10/08/2025 (`epa-siteprofile-second.schedule-0504939.html`).
- `[verified]` The base's Environmental Management page still carries the Notice of Initiation
  of the sixth review: 65 IRP sites and 2 FAA sites under 5 RODs, with the "final FYR Report …
  anticipated by December 2025" (`wpafb-cev1-environmental-management.html`).
- `[open]` **The report itself was not read.** It and EPA's concurrence letter sit on
  semspub.epa.gov (collection SC/70314) and the AFCEC Administrative Record. On 2026-12-21
  semspub reset every connection and both AFCEC hosts were down (timeout / HTTP 503). So the
  signature date, the protectiveness determinations and how the review treats PFAS are not
  attested. 10/08/2025 is EPA's milestone date, not a signature read on the document.
- ⚠️ Do not cite the site profile's Cleanup Activities narrative ("protective … in the short
  term") as this review's finding. That text narrates reviews only through 2011
  (`epa-siteprofile-cleanup-0504939.html`).

## 2 — EPA environmental indicators

- `[verified]` EPA's Health & Environment tab shows **Human Exposure Under Control: No**,
  **Groundwater Migration Under Control: No**, Construction Complete: Yes, Sitewide Ready for
  Anticipated Use: No (`epa-siteprofile-second.healthenv-0504939.html`).
- `[reported]` The page carries no date for the change. Dayton Daily News reports an EPA letter
  dated 2024-12-16 that attributes it to the 2024 PFAS drinking-water limits
  (<https://daytondailynews.com/local/epa-deems-wright-patt-groundwater-status-not-under-control/RWUKX6HALVH3TDUPIIJJF3ZVD4>).
  `[open]` The letter itself.

## 3 — City of Dayton v. United States

- `[verified]` Complaint filed **2026-02-19**, S.D. Ohio (Cincinnati), **1:26-cv-00178-SJD**.
  The United States is the only named defendant; the Department of Defense is not a party
  (`cl-recap-ohsd-309740-1.0.pdf`, Doc. 1, RECAP copy).
- `[verified]` Five claims: CERCLA §107 cost recovery; CERCLA §113 declaratory relief; CERCLA
  §§120/310 injunction and civil penalties for violating the 1991 Federal Facility Agreement; and
  two SDWA §§1447/1449 counts (Doc. 1, claim headings pp. 12–20; the FFA is described pp. 1–2).
- `[verified]` Figures the complaint states: response costs of "more than $14 million" as of
  the City's 2025-02-25 cost demand (¶28); "an estimated capital expense of more than $300
  million" for treatment; and Ottawa-plant finished water "three to four times above" EPA's
  PFAS standards (¶29). The City's own 2025 CCR figures are in `dayton-ccr-2025-pfas.md`.
- `[verified]` Reassigned the same day to the Dayton division as **3:26-cv-00056** (Judge
  Newman, Magistrate Judge Gentry). Transferred on **2026-06-04** (Doc. 3) to the District of
  South Carolina, "assigned to the Honorable Richard M. Gergel for coordinated or consolidated
  pretrial proceedings", and opened there as **2:26-cv-02217-RMG** with the docket text "MDL
  MEMBER CASE OPENED" on 2026-06-05 (`courtlistener-docket-72298125.html`, `-72301264.html`,
  `-73447904.html`).
- `[inference]` That the MDL is AFFF MDL 2873: the docket text does not print the number, and
  Judge Gergel presides over MDL 2873.
- `[open]` Any ruling after 2026-06-05. RECAP's last known entry is that date; PACER was not
  used.
- `[reported]` WYSU (2026-03-03) puts the filtration build at $384M plus ~$70M O&M. The
  complaint says only "more than $300 million"; cite the complaint.

## 4 — DoD PFAS cleanup schedule for WPAFB

The Department's installation status charts, WPAFB row (dollar figures in $ thousands):

| Chart as of | Phase | Est. RI/FS end | Spent through FY25 | FY26 | After FY26 | Capture, PDF page |
|---|---|---|---|---|---|---|
| 2025-03-31 | PA/SI complete, RI underway | 2032-06 | 58,849 | 0 | 90,042 | `dod-DoD-PFAS-Progress-31MAR25.wayback.pdf`, p. 39 |
| 2025-09-30 | PA/SI complete, RI underway | 2032-06 | 60,035 | 8,635 | 82,241 | `dod-DoW-PFAS-ProgressSept3025.pdf`, p. 48 |
| 2026-06-30 | PA/SI complete, RI underway | **2042-06** | 60,035 | 8,635 | 82,241 | `dod-727-status-chart-2026-06-30.pdf`, p. 49 |

- `[verified]` The RI/FS end date **held** between the March and September 2025 charts and
  **moved ten years, 2032-06 → 2042-06,** in the 2026-06-30 chart. WPAFB carries footnote 6
  there: additional testing and fieldwork "to characterize the full extent of PFAS impacts in
  all media" before selecting a remedy or interim action.
- `[verified]` The March 2025 chart is now 404 at its live URL; the capture is the Wayback
  Machine's 2025-12-16 copy of it, so its provenance is that archive.
- `[verified]` The interim-actions list as of 2026-06-30 credits WPAFB with three PFAS interim
  actions complete or underway (`dod-PFAS-Interim-Actions-List.pdf`). The issue's operating
  figures for those systems (13.5M gal treated, 291 wells, $61.9M) stay `[reported]`.

## 5 — EPA PFAS drinking-water rules

- `[verified]` **Compliance extension** — proposed rule, 91 FR 29425 (2026-05-20), FR Doc.
  2026-10086, docket EPA-HQ-OW-2025-1742: PFOA/PFOS MCL compliance from 2029-04-26 to 2031-04-26
  for systems that qualify for an exemption (`fr-2026-10086.pdf`).
- `[verified]` **Rescission** — proposed rule, 91 FR 29413 (2026-05-20), FR Doc. 2026-10085,
  docket EPA-HQ-OW-2025-0654: rescind the determinations and MCLs for PFHxS, PFNA, HFPO-DA and
  the Hazard Index mixture (`fr-2026-10085.pdf`).
- `[verified]` **Neither is final as of 2026-12-21.** The Federal Register API returns only the
  proposed rule for each docket (`fr-api-docket-*.json`).
- `[inference]` What finalization would change for Dayton: its Ottawa plant's 2025 PFHxS
  average (13.536 vs 10 ppt) stops being a compliance exceedance, while the PFOS exceedance
  (8.816 vs 4.0 ppt) stands, on a later deadline if the extension applies to it.

## 6 — WPAFB's own NPDES permits

- `[verified]` ECHO Detailed Facility Report (FRS 110001987958, ICIS-NPDES extract 2026-12-18):
  **OH0010243** Effective, expires 2030-11-30; **OH0105422** Effective, expires 2030-09-30;
  both non-major individual permits (`echo-dfr-OH0010243.json`).
- `[verified]` OH0010243 was in Significant / Category I noncompliance for two quarters
  (Oct–Dec 2024, Jan–Mar 2025). Every quarter from Apr 2025 through Sep 2026 reads "No
  Violation Identified" for both permits; current SNC is No. Last CWA inspection 2025-05-01; no
  formal enforcement, $0 penalties.
- `[open]` The current permits' issue and effective dates, and Ohio EPA's final-action
  documents. The ECHO endpoints that carry the dates returned HTTP 429 all session.

## 7 — Buried Valley Aquifer sustainability study (MCD / OWDA)

- `[verified]` The Miami Conservancy District announced a $200,000 study, "Assessing Groundwater
  Vulnerability to Export in the Buried Valley Aquifer System", half funded by an OWDA research
  grant the OWDA board approved 2024-10-31. It was "set to begin in 2025" and "will take several
  years" (`mcd-news-aquiferproject2024.html`, release dated 2024-12-05).
- `[reported]` WYSO (2025-01-17) gives five years to a final report, about 2029. The issue's
  "early 2027" date has no source behind it.
- `[open]` Any 2026 progress or findings.

## Not re-checked on this pass

USGS gauge funding stability (the three gauges ran live through the 2026-12-21 low-flow
re-derivation) and the 3M/DuPont water-system settlement deadlines (Dayton's participation is
`[open]`).
