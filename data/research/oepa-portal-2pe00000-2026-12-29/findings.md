# Lima WWTP and municipal stormwater filings, December 29, 2026

[verified] The [Ohio EPA eDocument portal](https://h14221.hylandcloudgov.com/publicportal/edochome.aspx)
returned 263 documents under secondary ID 2PE00000 across all programs. All 261 IDs in
[the August 22 sweep](../oepa-portal-2pe00000-2026-08-22/manifest.yaml) remain in
[the new inventory](manifest.yaml). Both new IDs are Monitoring or Sampling.
No new permit modification, inspection, or enforcement notice appeared in that difference.
The compliance backfill below resolves 15 of the 168 earlier deferrals, leaving 153.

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
