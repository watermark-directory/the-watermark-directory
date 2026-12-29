# Lima WWTP and municipal stormwater filings, December 29, 2026

[verified] The [Ohio EPA eDocument portal](https://h14221.hylandcloudgov.com/publicportal/edochome.aspx)
returned 263 documents under secondary ID 2PE00000 across all programs. All 261 IDs in
[the August 22 sweep](../oepa-portal-2pe00000-2026-08-22/manifest.yaml) remain in
[the new inventory](manifest.yaml). Both new IDs are Monitoring or Sampling.
No new permit modification, inspection, or enforcement notice appeared in that difference.
The two backfills below account for all 168 earlier deferrals.

- [verified] [4252326](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=4252326)
  pp. 1–5. August outfall 001 tests under 2PE00000*PD report both species below detection
  for acute and chronic effluent toxicity. The lab discusses an anomalous fish result on p. 4.
- [verified] [4277021](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=4277021)
  pp. 1, 3, 5. The City reported foam reaching the Ottawa River on September 28 and said it
  submitted a STREAMS report. [open] The source, filing receipt and regulatory disposition
  remain unresolved. No surfactant samples were taken.

## Companion search

[verified] An Allen County NPDES search for the entity pattern `*LIMA*` returned 1,150 rows
on two pages. [Selected rows](facility-check.yaml) retain the search totals and document URLs.

- [verified] 2620071 p. 1 links the Fort Amanda Road facility to 2GP00024*AG under OHP000001.
  Reports 3860886 and 4250768 p. 1 give March–July loads of 2,839.190 kg in 2025 and
  4,022.320 kg in 2026. [open] The 2026 individual overage alone cannot resolve compliance
  under Part IV.C.3. The group result is missing.
- [verified] The City's separate MS4 annual report 4300897 pp. 1, 10–11 covers 2025.
  The October 2026 portal date differs from the March 2026 electronic submission.
  The associated map, contract and inspection schedules are 4300898–4300900.
- [verified] The November industrial approval 4331052 p. 1 names Bass Environmental,
  2395 St. John's Road. [inference] Excluded that filing and its NOI 4331016 from the
  municipal plant record despite the shared Lima WWTP name.

The initial nine retained PDFs are indexed by hash in the [source map](../../documents/oepa/lima/filename-map.yaml).
The privacy screen flagged the municipal contact block on 4300897 p. 1 as a possible roster.
Visual review shows agency and business contacts. The unreadable pages on 4252326
(pp. 11 and 67) are appendix dividers. The automated findings are preserved.

## Earlier compliance filings

[verified] Among the 168 deferred rows, the portal labels ten NONCOMPLIANCE and five
5-DAY FOLLOW-UP REPORT. The [download comparison](deferred-compliance.yaml) found no
byte-identical document in the pre-ingestion vault for those 15. The
[filing register](../../extracted/oepa/lima/2PE00000.compliance-filings.yaml) covers all 15.
Fourteen were added to the vault. Both pages of 4183993 match the existing City copy
in extracted text and rendered pixels. The two automated reading gaps in this batch
were maps on page 3 of 2710559 and 4173553. Both were visually reviewed. Different bytes can describe the
same event. The four with 2026 portal dates illustrate why filing dates need care.

| Ohio EPA document, PDF page 1 | Portal date | What the City reported |
| --- | --- | --- |
| [4183993](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=4183993) | July 9 | February 20 form for January 2026 ammonia, application 23595882. The [City production](../../extracted/legal/prr-mandamus/prr-production-2026-08-lima/lima-wwtp-noncompliance-notifications-2026.notification.yaml) records the same application and measurements. Count once. |
| [4184003](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=4184003) | July 9 | December 3, 2025 form for an October 31 E. coli sample left beyond the incubation window. The form marks “No” for a limit exceedance. |
| [4173553](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=4173553) | May 29 | June 1 form for a May 29, 2026 sanitary overflow, approximately 7 a.m. to noon. |
| [4173552](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=4173552) | June 9 | June 9 form for a June 7, 2026 sanitary overflow, approximately 5 to 8 p.m. |

[verified] The two overflow forms each estimate 0.010 million gallons at 951 N. Cable Road.
Both mark a pipe crack, line deterioration, ground and storm sewer to receiving water,
and name Dug Run Ditch. The estimate covers the overflow at the location. The forms
do not apportion volume between ground and receiving water.

## Remaining 153 portal records

[verified] The [register](../../extracted/oepa/lima/2PE00000.backfill.yaml) links each
download to the retained PDF. The 153 downloads cover 8,947 pages. We retained 148
PDFs (1,340,928,267 bytes). Across the full 263-row inventory, 257 have their own
Lima WWTP shelf file, five resolve to another portal ID and one to the City production.

[verified] No download matched another or a prior vault address by SHA-256.
We compared normalized extracted text against available local PDFs and checked
rendered pages for prospective duplicates. The following decisions concern whole
filings. A shared attachment or an overlapping reporting period can still occur
in separate packages.

| Alternate ID | Retained ID | Comparison |
| --- | --- | --- |
| 2934863 | 2408536 | N-Viro worksheet, 16 pages. Text and rendered pages match. SHA-256 of the 120 dpi pdftoppm stream is cc349019f95f07a2b17e29ae51001580ef015f952db1f6295917c19303ddeab1. |
| 3296409 | 3170398 | 86-page operational plan. Page images correspond after allowing for rotation, including drawings on pp. 28, 40 and 67. Kept the searchable scan. |
| 2956100 | 2955961 | Same signed November 2014 industrial user report, pp. 1–2. |
| 2956101 and 2955965 | 2955963 | Same signed August 2014 industrial user report and copper follow-up, pp. 1–3. |

[verified] The separate 2024 spreadsheets 3860617–3860619 contain different log
dates. The similar E. coli forms 3170403 and 3170413 concern different September
2014 dates. Both sets were kept.

### Selected findings

- [verified] 4175534 pp. 1, 46–47 contains the August 13, 2025 final draft
  transmittal and Ohio EPA's October 22 conditional approval of industrial limits.
  The five prior numeric values match 3927923 p. 1. Copper drops from 12 to 2.6,
  nickel from 8.55 to 2.4 and zinc from 19.2 to 2.5 lb/day. The letter cites *OD.
  [open] The initial submission date relative to the [*PD deadline](../../extracted/oepa/lima/edoc-2479810.modification.yaml)
  remains unknown.
- [verified] 4105323, 4105324, 4105327, 4105329, 4105332 and 4105515 p. 1 each
  report a separate interval between March 27 and April 4, 2026. Their estimates
  total 0.070 million gallons. All six indicate ground and storm sewer pathways.
  The amount reaching surface water is unknown.
- [verified] 2809634 p. 1 reports 113 events in 2023. The 2024 filing 3860615 p. 1
  explains the 0.001 upload placeholder for unmeasured events. Exclude placeholder
  values from volume totals. Annual logs may include events reported separately.
- [verified] 2548815 pp. 1–2 reports both an E. coli exceedance and chronic toxicity
  of 1.2 TUc against 1.0 TUc, alongside a lost CBOD data sheet. The register
  distinguishes measured results from reporting problems.

The privacy screen flagged a form number on 4112362 p. 24 and an incident reference
on 3863649 p. 199. We retained the automated findings, including 135 pages across
39 retained files with reading gaps. Thumbnail review showed dividers, blank or
sparse tables, maps, charts and a drawing. The two passage flags refer to the same
two numbers as the PDF flags. The register covers every filing at document
level. Selected tables and events are transcribed. The large mixed permit files
and annual logs have not been fully transcribed or reconciled event by event.

## Inside the historical packages

The [permit and compliance history](../../extracted/oepa/lima/2PE00000.historical.yaml)
and [station 604 lab series](../../extracted/oepa/lima/2PE00000.historical-biomonitoring.yaml)
cite 27 PDFs by vault digest. Page references below count from the first PDF page.
The dates on the instruments often precede the dates of the packages containing them.

### Permit actions and follow-up

[verified] Ohio EPA identifies both MD and ND as renewals on the invoices in
3485470 pp. 337 and 2. The MD invoice resolves the earlier classification of
MD as a new permit. The January 2013 change concerns the existing MD permit.

| Record | What the evidence supports |
| --- | --- |
| 3927926 pp. 328, 331, 334 | Ohio EPA proposed a mercury variance in 2007. The fact sheet alone does not establish a final action date. |
| 3485470 pp. 318–332, 351, 362 and 3187290 pp. 1–10 | The City signed on January 30, 2013. The replacement sludge note changes the reporting statistic from highest result to geometric mean. The signed letter, error notice and revised letter cite different schedule items. |
| 3927923 pp. 1, 5, 7–8 | Ohio EPA approved the ordinance streamlining changes on May 20, 2014 after the March notice. The September 29 industrial limits approval was a separate action. |
| 3485470 pp. 4–11, 14, 31–33 and 1288856 pp. 1–5 | ND puts toxicity and chromium rows in the 001 tables while the schedules reference 604. Lima reported a December 2019 result of 1.6 TUc and four nondetects on retesting at 001. The first retest used a secondary control. |

[inference] Comparing the original and replacement schedules places the changed
deadlines under item 1.b, covering six lift stations. The plans, contract award
and construction start move from months 6, 9 and 14 to months 10, 13 and 18.
The month 24 completion milestone remains. [open] The signed copies carry several
receipt marks. The effective date depends on agency receipt and remains unresolved.

### Compliance and monitoring

- [verified] The July 23, 2010 notice in 3863649 pp. 193–194 lists two CBOD
  and two chlorine violations. The May chlorine forms on pp. 201–202 describe
  the same two chlorine events. The May 19 gate failure on pp. 199–200 is
  separate. The City calculated 3.16 million gallons over 10.08 hours.
- [verified] 3485470 p. 237 reports 2013–2016 occurrence counts at 20 combined
  sewer outfalls and volumes at five. A storm can affect more than one outfall.
  The second-half reports in 1288857 pp. 4–5, 7 and 1678077 pp. 3–5 give
  88 sanitary and 17 combined overflows in 2019 and 48 sanitary and seven
  combined overflows in 2020. These are six-month counts.
- [verified] 3884586 and 3884587 contain 28 distinct lab reports dated
  December 2008 through September 2016. The 13 matching reports in 2001280
  and the March 2010 report in 3863649 add no independent tests. In the
  December 2012 copies (3884586 p. 173 and 2001280 p. 331) the lab number
  and date agree despite different permit suffixes.
- [verified] Of 112 effluent results across two species and two endpoints,
  106 are coded AA (below detectable). Five chronic and one acute result
  for Ceriodaphnia have numeric or qualified values. The December 2013
  result on 3884586 p. 938 is greater than 5.0 TUc. The numeric ND limits
  appear later and cannot be used to classify these older tests.

### Engineering appendices and laboratory records

[verified] The [engineering tables](../../extracted/oepa/lima/2PE00000.engineering.yaml)
separate simulated overflows, estimated costs, stress tests and tower measurements.
All four storm volumes and both sets of four costs sum to the printed totals
in 3894274 pp. 184 and 243–244. The 100-year scenario has 12.44 million gallons
of modeled overflow, $31.362 million in project costs and $34.581 million in
present worth including operation and maintenance. Page 246 illustrates a
potential schedule. It supplies no evidence of actual completion.

[verified] The five stress tests in 3911111 pp. 95–126 also appear in 3863649.
The separate pilot study in 3911111 pp. 64–68 includes wet and dry days.
Table 2 reports monthly averages of grab samples, generally collected three
times a week. The concentrations below are in mg/L. The last month covers
only two weeks. Negative solids removal in July 2007 is printed in the table.

| Month | Tower CBOD₅ in | Out | Removal % | Tower TSS in | Out | Removal % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2007-06 | 65.2 | 9.8 | 85 | 43 | 17 | 60 |
| 2007-07 | 63 | 12 | 81 | 17 | 20 | -18 |
| 2007-08 | 22 | 5.1 | 77 | 43 | 7.4 | 83 |
| 2007-09 | 27.3 | 9.2 | 66 | 22.6 | 9.4 | 58 |
| 2007-10 | 33 | 10.5 | 68 | 20 | 9.5 | 53 |
| 2007-11 | 12.23 | 0.75 | 94 | 14.7 | 7 | 52 |
| 2007-12 | 4.5 | 2.6 | 42 | 6.8 | 1.5 | 78 |
| 2008-01 | 9.9 | 7.7 | 22 | 30 | 17 | 43 |
| 2008-02 | 10.6 | 9.7 | 8 | 36.7 | 15.2 | 59 |
| 2008-03 | 16.3 | 7.5 | 54 | 56.6 | 25 | 56 |
| 2008-04 | 11 | 4.3 | 61 | 17.9 | 4.9 | 73 |
| 2008-05 | 26.1 | 5.4 | 79 | 59.5 | 13.3 | 78 |
| 2008-06 | 15.3 | 4.4 | 71 | 24.1 | 16.3 | 32 |
| 2008-07 | 48.1 | 8.1 | 83 | 22 | 12.8 | 42 |

[verified] The later tower report (1678056) has 193 calibration rows on
pp. 16–20 and 343 influent and 343 effluent grabs on pp. 36–50.
The rolling maxima on p. 34 agree with the concentrations on p. 11.
[open] The percentage calculations differ. For example, the seven-day
TSS maximum of 21.18 mg/L is about 67% below 65 mg/L. Page 11 prints
a variance of −53%. Keep the reported concentrations for comparison.

[verified] The [replicate tables](../../extracted/oepa/lima/2PE00000.worksheets.yaml)
link to all 28 lab IDs. The growth and reproduction matrices contain 2,340
numeric observations and six blanks. The December 2008 laboratory control
is separate. Preserve the conflicting species headings in 3884587 pp. 79 and
128 when reviewing those reproduction values.

### Monthly reporting and conflicting references

The [comparison by permit and reporting month](../../extracted/oepa/lima/2PE00000.reconciliation.yaml)
cites the [EPA ECHO snapshot](../../reference/echo/lima/README.md) by digest
and line. The 58,778 rows include 217 month ends from October 2008 through
October 2026. Separate statistics can refer to the same event.

- [inference] Use LD for the December 2012 test. MD took effect January 1,
  2013 (3485470 p. 338). Line 15992 reports 5.4 TUc against 1.7 at 604.
  Use item 1.b for the MD replacement schedule as explained above.
- [verified] Lines 36067–36068 corroborate the 1.1 TUc result in
  3485470 p. 99 for December 2016. The underlying worksheet is still missing.
  December 2013 and June 2014 lab results have no numeric counterpart in
  the corresponding ECHO series. Retain the B codes.
- [inference] Use 001 for ND chromium and Ceriodaphnia reporting from
  August 2018. ECHO first shows numeric limits in August 2021 and August
  2022 respectively. This resolves the reporting choice while leaving
  the month 36 versus 37 language open.
- [verified] The OD cover and [PD modification](../../extracted/oepa/lima/edoc-2479810.modification.yaml)
  establish July 1 and August 1, 2023 effective dates. Neither the MD
  reference in 2437899 p. 1 nor the OD citation in the 2025 industrial
  limits approval (4175534 p. 46) changes that sequence.
- [verified] The annual grids in 1677636 pp. 4–12 contain 145 dated
  station occurrences across 19 listed stations. The second-half satellite
  total of seven in 1678077 p. 4 is reproducible. [open] Eleven station-months
  differ from the ECHO 74062 monthly series. Six have dated occurrences
  against C. The comparison retains both versions.

[open] The chart export does not supply signed monthly forms. The extractions
cover response matrices, selected engineering tables and monthly tower
comparisons. Daily bench chemistry, the full daily plant log, drawings and
calibration plots remain in the source packages. The September 2019 tower
TSS digit on 1678056 p. 27 needs a clearer copy.
