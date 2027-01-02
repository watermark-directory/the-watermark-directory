# Crown 56 on Mine Road in Hopedale

January 2, 2027 · Green Township, Harrison County, Ohio

**[inference] Reopen the excluded lead as a probable match to MARA's historical
Hopedale mining facility.** The seller identifies Crown56 LLC and Hopedale
in the same transaction. Ohio EPA uses the spaced name Crown 56 and gives
a Wyoming mailing address. The filing predates MARA's acquisition and lacks
a legal entity number. Keep one historical facility in the [register](register.csv).
Leave its current operator, load and water use unknown.

## Who acquired the business?

- [verified] [Arkon Energy accounts, Note 5, PDF p. 50](https://find-and-update.company-information.service.gov.uk/company/15749408/filing-history/MzUwODU5ODI0M2FkaXF6a2N4/document#page=50)
  describe a December 21, 2023 purchase under an agreement with Crown56 LLC
  and Charlie55 LLC. Arkon reports an initial 50 MW at Hopedale.
- [verified] On October 31, 2024, Arkon Energy Hopedale LLC transferred
  substantially all its assets, including this facility, and related liabilities
  to Crown56 LLC. On November 5, Arkon Energy US Holdco LLC sold the Hopedale
  and Hannibal interests to MARA USA Corporation. The sale included leases,
  equipment and power rights. See also the [Crown56 disposal note, p. 59](https://find-and-update.company-information.service.gov.uk/company/15749408/filing-history/MzUwODU5ODI0M2FkaXF6a2N4/document#page=59).
- [verified] MARA's [2024 Form 10-K, internal controls](https://www.sec.gov/Archives/edgar/data/1507605/000150760525000003/mara-20241231.htm)
  identifies Crown56 among newly acquired subsidiaries.
  [2024 Exhibit 21.1](https://www.sec.gov/Archives/edgar/data/1507605/000150760525000003/exhibit211q4_2024.htm)
  and [2025 Exhibit 21.1](https://www.sec.gov/Archives/edgar/data/1507605/000150760526000007/exhibit211q4_2025.htm)
  both list Crown56 LLC as 100% owned, organized in Wyoming.
  The [2025 acquisition note](https://www.sec.gov/Archives/edgar/data/1507605/000150760526000007/mara-20251231.htm)
  reports two operating sites at acquisition. Its 222 MW interconnection
  figure combines Hopedale with [Hannibal](../hannibal-pit100-2027-01-02/findings.md).
  Do not assign that figure or PIT100 to Hopedale.

[open] Arkon's [Note 38, p. 88](https://find-and-update.company-information.service.gov.uk/company/15749408/filing-history/MzUwODU5ODI0M2FkaXF6a2N4/document#page=88)
still shows Crown56 at 100% in its 2024 column. This conflicts with its
dated disposal notes. The transaction notes and MARA's two successive
filings support the sale. The discrepancy remains unresolved.

## Which land does the permit identify?

[verified] The [January 1 Ohio EPA construction list, p. 348](https://dam.assets.ohio.gov/image/upload/epa.ohio.gov/Public/DSW/Construction.pdf#page=348)
confirms the [December sweep](../ohio-construction-sweep-2026-12-30/permits.csv)
row for `0GC04299*AG`, issued August 17, 2023 for 4.7 acres on Mine Road.
The [Ohio EPA construction layer](https://geo.epa.ohio.gov/arcgis/rest/services/SurfaceWater/NPDES/FeatureServer/3) reports ACTIVE
coverage for place 620816. Both its mapped point and rounded coordinate
fields fall inside [Harrison County parcel](https://services6.arcgis.com/uX3rjbsTMMqcLR6X/arcgis/rest/services/Harrison_Parcels/FeatureServer/0)
130000424000. The [geometry extract](site.geojson) shows the facility
point and tax boundary. The disturbed area has no polygon in these records.

[verified] The [notice of intent](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=2527392)
names Crown 56 and gives the receiving water as an unnamed tributary to
Cross Creek. Its more precise location (40.34278321, −80.9176897) also
falls inside the parcel. The [attached map](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=2527395)
identifies Mine Road as Township Road 176. The
[coverage letter](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=2527402)
gives April 22, 2028 as the expiration date. Coverage does not establish
that mining continues.

[verified] The [county sales layer](https://services6.arcgis.com/uX3rjbsTMMqcLR6X/arcgis/rest/services/Harrison_Sales/FeatureServer/0)
records Leesville Land LLC in 2024 and Remined Development Group as grantee
on March 13, 2026 (sale 199). The [sales extract](sales.csv) has no named
grantor. The parcel layer lists Remined Development Group LLC as owner and
25.004 acres in ACRES. LEGAL1 contains 89.910A. Retain both values pending
a deed or survey. Neither measures the permitted work.

[reference] [Baxtel](https://baxtel.com/data-center/mara-hopedale-ohio)
places MARA's containerized mining operation off Mine Road at the former
coal mine and reports the March sale. [inference] The location and sale
agree with the public records. Land ownership alone cannot identify the
operator or establish a mine closure, equipment sale or AI conversion.

## What water systems were proposed?

[verified] Ohio EPA's [October 3, 2023 approval](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=2570345)
for DSWPTI1581781 names Crown 56/Sabre 56 and describes a data-processing
facility under installation. The [engineering review, pp. 1–2](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=2569445)
specifies a private well and an on-site septic design for the office trailer.
Three employees at 20 gallons per day give **60 gallons per day of design
sewage flow**. The [plan, p. 2](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=2569443)
shows a proposed 4.50-acre lease limit. This differs from the 4.7 acres
of reported disturbance. No executed lease boundary, measured pumping or
cooling demand follows from these designs.

The [Ohio EPA index](epa-documents.csv) contains eight records under two
permit identifiers. The two map copies have identical bytes. The two notices
of intent have identical extracted text.

[open] The notice uses the short name Crown 56. Confirm the entity identifier
from a signed agreement or corporate record. See the [deeds and subsequent parcel split](../hopedale-remined-2027-01-02/findings.md). Check lease
assignments for sale 199 and seek a dated operator or utility record before
counting an active facility. The original sweep remains a historical snapshot.
