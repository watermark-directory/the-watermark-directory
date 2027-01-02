# What Remined retained at Hopedale

January 2, 2027 · Mine Road, Green Township, Harrison County, Ohio

**[verified] Remined Development Group LLC bought 89.910 acres from
Leesville Land LLC and later conveyed 64.906 acres back, keeping 25.004
acres.** [inference] The retained tract appears to include the location of
the [Crown 56 data-processing facility](../hopedale-crown56-2027-01-02/findings.md).
[open] The records reviewed do not establish a new project, a change of
operator or whether mining continues. Keep one historical facility with
current use, power and water demand unknown.

## Two deeds explain the acreage

| Recorded | Instrument and parcel | What changed | County sale amount |
| --- | --- | --- | ---: |
| March 13, 2026 | [202600000901, OR 296/1470](https://harrison.oh.publicsearch.us/doc/297926244), pp. 1, 4 · 13-0000424.000 | Leesville conveyed the original 89.910 acres to Remined. | $500,000 |
| November 9, 2026 | [202600003420, OR 299/235](https://harrison.oh.publicsearch.us/doc/332291876), pp. 1–3 · 13-0000424.001 | Remined conveyed 64.906 acres to Leesville. The deed excepts 25.004 acres of the original parcel. | $360,950 |

[verified] The October 29 deed recorded in November cites the March deed.
The [county sales table](https://services6.arcgis.com/uX3rjbsTMMqcLR6X/arcgis/rest/services/Harrison_Sales/FeatureServer/0)
supplies amounts for sales 199 and 544. The deeds identify the grantors
missing from those rows. The [transfer register](transfers.csv) keeps each
transaction separate. Neither amount establishes a facility valuation.

[verified] The [open-end mortgage](https://harrison.oh.publicsearch.us/doc/297926246)
and [assignment of rents and lease](https://harrison.oh.publicsearch.us/doc/297926245)
were recorded March 13 against the original tract. Their first pages describe
the same financing with a $1 million maximum principal. [inference] These
security documents do not demonstrate an operating lease with MARA, a
transfer of computing equipment or a construction budget. No conclusion
about current loan status is drawn.

[verified] The [county-linked survey GRE-630](https://harrison-oh-repository.s3.amazonaws.com/content/GRE-630.pdf)
maps the original tract on page 1. The March 9, 2022 description on pages
2–3 combines 9.003 and 80.907 acres and identifies the Section 16 center
monument. The November 2026 deed supplies the later exception.

## Where the permit falls

![Approximate split and three EPA readings for one facility](split.svg)

[verified] The [county parcel layer](https://services6.arcgis.com/uX3rjbsTMMqcLR6X/arcgis/rest/services/Harrison_Parcels/FeatureServer/0)
returned only 130000424000 for the two parcel IDs. Its owner and acreage
fields show Remined and 25.004 acres, while the legal text still refers
to 89.910 acres. The polygon spans about 91.3 acres in Ohio North, so using
that outline alone would overstate Remined's current footprint.

[inference] The [November deed, pp. 2–3](https://harrison.oh.publicsearch.us/doc/332291876)
provides the bearings and distances of the exception. I reconstructed them
from the section-center tie using the northwest corner of the county outline
as an approximate control point. The [survey calls](deed-courses.csv) close
within 0.01 foot and reproduce 25.004 acres to three decimals. Closure checks
the transcription. It cannot establish the monument's absolute position.

The [notice of intent](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=2527392)
and the [Ohio EPA map and coordinate fields](https://geo.epa.ohio.gov/arcgis/rest/services/SurfaceWater/NPDES/FeatureServer/3)
place the same facility approximately 119, 79 and 232 feet inside the
[estimated tract](retained.geojson), respectively. The closest point is
sensitive to an offset of about 79 feet. The records do not locate every
structure or establish that the entire 4.7-acre disturbance falls inside.

## What Remined has disclosed

[reference] Remined describes [redevelopment for digital infrastructure
and crypto mining](https://rdgroupllc.com/) and [AI and cloud sites](https://rdgroupllc.com/about/).
Its public pages reviewed here do not name Hopedale, a customer, proposed
load, cooling design or construction schedule. The retained land overlaps
the likely location of an existing facility, which makes reuse plausible.
There is insufficient evidence to classify the purchase as an AI conversion
or an expansion.

[verified] A search of [Ohio EPA's document portal](https://h14221.hylandcloudgov.com/publicportal/edochome.aspx)
for Remined in Harrison County returned no rows. A spatial check of seven
[water permit layers](https://geo.epa.ohio.gov/arcgis/rest/services/SurfaceWater/NPDES/FeatureServer)
over the larger tract's bounding box returned only the 2023 Crown 56
construction record, 0GC04299*AG. The [search record](manifest.yaml)
documents scope and limitations. Other applicant names and unmapped filings
remain possible.

[open] Look for a site plan or utility agreement tied to 13-0000424.000,
a dated operator statement or lease identifying the tenant, and any revised
cooling or wastewater design. The 2023 office septic design cannot establish
water demand for a later use.
