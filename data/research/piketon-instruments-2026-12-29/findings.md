# Piketon instruments pull, 2026-12-29

The pull worked the eight items of the Piketon register's "Instruments to pull" list (#1282).
The [manifest](manifest.yaml) records each route, what it returned and what blocked it. The
register, `data/extracted/piketon/data-centers.md`, carries the findings with their tags.

## What the pull established

Each line names the record it rests on, where in that record, the record's date, and what kind
of record it is. Paths are under `data/extracted/`. A page is the PDF page of the source the
extraction names.

- **Agency decision.** Ohio EPA issued a Section 401 Water Quality Certification (262779A2) and a
  Level Two Isolated Wetland Permit (263075W) for the PORTS Technology Campus on 2026-12-18. Both
  are held and read. Certification: `oepa/piketon/edoc-4450469.epa.yaml`, p. 1 for the issuance and
  pp. 2-4 for the authorized fill. Permit: `oepa/piketon/edoc-4450514.epa.yaml`, pp. 1-2.
- **Applicant statement.** The applicant told Ohio EPA that the campus's planned water supply is
  potable water bought from DOE's water treatment plant, whose source is the Scioto Well Field. No
  quantity is stated. Letter of 2026-11-23: `oepa/piketon/edoc-4368522.epa.yaml`, p. 1. The
  certification repeats it in Response 4 (p. 17).
- **Applicant statement.** The May application called the project water dependent and said
  proximity to the Scioto River was imperative for cooling. The October revision withdrew that.
  May 2026 analysis: `oepa/piketon/edoc-4132723.epa.yaml`, p. 7. October 2026 revision, filed
  2026-10-08: `oepa/piketon/edoc-4285179.epa.yaml`, p. 9 (Item 5.2).
- **Applicant statement.** The campus application shrank from 1,016.4 acres to 547.74 acres
  between May and October. Response of 2026-10-06 to Ohio EPA's comment 5.iii:
  `oepa/piketon/edoc-4283029.epa.yaml`, p. 4.
- **Docket-index observation.** The Power Siting Board issued the Baku-Gavin 765 kV certificate on
  2026-12-17, and the application's cost section is under a motion for protective order filed
  2026-07-24. Both rest on the docket system's own summaries, DocIDs `af7ee5fe` (Opinion & Order,
  54 pp.) and `5ce92958` (motion, 11 pp.): `grid/piketon/opsb-26-0426-el-btx.docket.yaml`,
  `decision` and `cost_basis`. Neither filing is held, so no page is cited.
- **Agency report.** The "November 17 response" in the gas plant's Staff Report is an email to
  Staff, not a filing. Staff Report of Investigation dated 2026-12-04, p. 27 note 40, held as
  `data/documents/piketon/opsb/A1001001A26L04B35557J04224.pdf`. The docket index lists no filing
  of that date: `grid/piketon/opsb-26-0746-el-bgn.docket.yaml`, `data_request_responses`.
- **Agency decision.** DOE's categorical exclusion for the Batch 1 lease itself is CX-270875,
  signed 2025-11-17. One-page form: `piketon/doe/nepa/CX-270875.epa.yaml`, p. 1.
- **Agency decision.** The FAST-41 target for the Corps permit decision is 2027-01-29, moved from
  2026-12-23. Executive Director's determination, dated 2026-09-28 and signed 2026-09-29:
  `piketon/fast41/PORTS Technology Campus Executive Director Determination 9-28-2026.epa.yaml`,
  `action.milestones`. The milestone table with both dates is on p. 2, and the grant is on pp. 1
  and 3.

## What is still owed

- Docket PDFs in 26-0746-EL-BGN and 26-0426-EL-BTX. The docket serves them behind a CAPTCHA.
- About 470 Ohio EPA rows on the campus permit ids, most of them large application attachments.
- The Corps' notices, impact maps and the second jurisdictional determination (2026-308-SCR).
- The County's term sheet and any PILOT resolution, the Recorder's instruments, and the DOE lease.

## Limits of this read

- The Ohio EPA documents were read from their text layers. The certification's stream and wetland
  tables were checked against page images. Plan sheets and maps were viewed, not transcribed.
- Several long documents were read in part. Each extraction's `pages_read` and warnings say which.
- The personal-information screen is the tool's pass plus a reading of the pages named above. No
  person has reviewed the 43 documents for publication.
