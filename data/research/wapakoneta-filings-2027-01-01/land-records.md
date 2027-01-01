# What the recorded Short Road option covers

**I2500400400 remains the leading candidate for Project Apollo.** The recorded survey identifies the 29.535 acres left after a sale to Wapakoneta. A local development corporation later obtained a purchase option on the remainder. Neither record identifies Project Apollo, CTS or Duos as the intended user. The [letter search](../wapakoneta-letter-of-intent-2027-01-01/findings.md) found no parcel exhibit tying the development to this land.

## The option

Search the [Auglaize County Recorder](https://countyfusion9.kofiletech.us/countyweb/login.do?countyname=AuglaizeOH) by instrument number. The numbers below identify the public scans viewed January 1, 2027. The index showed coverage through December 30, 2026.

**[verified]** Instrument **202400005594**, recorded December 30, 2024, Official Record (OR) 731 pp. 1129–1135, is a memorandum of option. The grantee is the Wapakoneta Area Job-Ready Sites Community Improvement Corporation (CIC). Page 1, §§1–3, gives July 22, 2024 as the effective date, describes a five-year term subject to earlier termination and cites OR 659 p. 960. The memorandum leaves the underlying agreement in control.

**[inference]** Exhibit A ties this option to the remaining tract. Page 4 describes the southwest quarter of the southwest quarter of Section 4 with a one-acre exception. Pages 5–6 exclude a 3.981-acre tract crossing Sections 4 and 9. Page 7 excludes the 7.055-acre sale from I2500400400. The one acre in the recorder's search description is an exception in the exhibit. The survey below supplies the remainder acreage. Subtracting all 3.981 acres from Section 4 would count land in Section 9.

**[open]** The nominal five-year anniversary is July 22, 2029. Exercise, termination, assignment and the current contractual position remain unverified. The party searches KNUEVE JOHN and WAPAKONETA AREA JOB from January 1, 2017 returned 26 and 11 entries respectively. Neither result set showed an Apollo transfer. The adjacent index entry 202400005593 cites a different title reference (OR 687 p. 1348). The [industrial center listing](https://properties.zoomprospector.com/ohiolocalx/property/I-75-at-US-33-Wapakoneta-Ohio/0BAE29B5-F1FA-4C6F-8E89-2011E2F17140) describes multiple owners under option. Park marketing alone cannot distinguish these sites.

## What the city annexed

| Recorder instrument | Evidence read | Implication |
| --- | --- | --- |
| 201100006485 | OR 611 p. 159 and Exhibit 2, p. 7, show two Short Road homesites of 1.000 and 1.095 acres. | The county overlay places them on I4500401501 and I4500401502. |
| 201700006409 | OR 683 pp. 2007–2009. The 115.858-acre annexation covers parts of Sections 4, 8 and 9. The legal description includes a 542.20-foot diagonal off Short Road. | The diagonal also appears on the 2018 survey. |
| 201800004709 | OR 692 pp. 1832–1833. The September 12 deed to the City conveys 7.055 acres by Exhibit A, citing OR 659 p. 960. | This is the piece sold to the City. |
| 201800005085 | OR 693 pp. 1014–1019. Resolution 18-372 grants annexation of the City’s 7.055 acres. The survey on p. 1018 shows the division lines and labels I2500400400 with 29.535 acres remaining, including 0.301 acre in existing right-of-way. | 36.590 minus 7.055 equals 29.535 acres. The survey gives 29.234 net acres after right-of-way. |

The [September 25, 2018 commissioners’ minutes, p. 2](https://www2.auglaizecounty.org/sites/default/files/documents/September%2025%20%26%20September%2027%2C%202018.pdf#page=2) separate 18-372 from the 1.550-acre resolution immediately above it. [City Table H](https://codelibrary.amlegal.com/codes/wapakoneta/latest/wapa_oh/0-0-0-67606) identifies Ordinance 2018-50 as the Short Road action. The GIS year field says 2019 for OR 693 p. 1014. The recorder dates it October 1, 2018. The survey heading reads R4E while the index and the 2024 option’s opening land description use R6E. Compare by parcel, recorded references and boundary calls before relying on a range label.

## Does the city boundary include the remainder?

**[inference]** Most evidence places the remainder outside Wapakoneta. The [area comparison](boundaries.csv) shows less than 0.01% of the parcel within the county’s city polygon and over 99.99% in the Pusheta precinct. The Census place polygon overlaps 1.61%. The combined annexation layer covers under one square metre of the tract. These layers can share source data and vary at the edges. The [2025 city easement](findings.md) still describes the land as in the city. No certified boundary determination or signed zoning map was obtained. Treat RRA as a township GIS reading.

Recorded AEP easements **201900004496** (OR 699 p. 4175) and **202000006366** (OR 706 p. 5156) each identify I2500400400 on page 1. They document pre-existing utility rights. They do not establish an Apollo service commitment, electrical capacity or usable building area.

To reproduce the comparison, use the first five [source queries](sources.yaml) in order for annexations, parcels, city boundary, precincts and Census place. Project the returned GeoJSON to EPSG:32616 with longitude first. For each PARID divide its intersection area with the union of annexations, the city polygon, the Census place and the PUSHETA precinct respectively by parcel geometry area and multiply by 100. The last column lists individual annexation book/page references overlapping by more than one square metre. Percentages describe map geometry only.
