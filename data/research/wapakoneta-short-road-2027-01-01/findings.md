# Project Apollo on Short Road · 1 January 2027

**Follow-up.** The [recorded survey and purchase option](../wapakoneta-filings-2027-01-01/land-records.md) identify the 29.535-acre remainder. No project-specific parcel exhibit was found.

**[inference] Start with 14128 Short Road, I2500400400.** The county lists 29.535 acres in private ownership. The parcel shares about 110 metres of boundary with AEP Ohio Transmission's 4.27-acre lot at 570 Short Road (I4500401801). Of the five mapped tax lots sharing an edge with that lot, only this one has its interior point outside Wapakoneta. **[open]** No project document reviewed here identifies a tax ID or a legal description.

![Short Road candidates and GIS districts](comparison.png)

## Why this parcel leads

The developer describes [30 acres on Short Road, private ownership and annexation followed by M-3 zoning and conditional use](../../extracted/wapakoneta/webinars/project-apollo-webinar-1.transcript.md) (13:28, 14:01, 17:57). [Webinar 2 at 06:40](../../extracted/wapakoneta/webinars/project-apollo-webinar-2.transcript.md) adds proximity to an existing AEP substation. We used the AEP tax lot as a proxy. “Adjacent” could also mean nearby, and the proposed site could be part of a larger tract. AEP ownership alone cannot establish which installation the speaker meant.

[Webinar 3 at 05:42–06:17](../../extracted/wapakoneta/webinars/project-apollo-webinar-3.transcript.md) mentions passing the property on I-75 and a 30-acre sale listing. Those clues keep the eastern alternative in play. We have no sale listing tying 14128 to Apollo.

| Other lead | Evidence and conflict |
| --- | --- |
| I4500401000 | The [WAEDC conceptual plan](https://irp.cdn-website.com/dba326cb/files/uploaded/WCOIC-AerialMap-ConceptualSites-2019.pdf) labels 30 acres north of Short Road near I-75. The position and southwest cutout match this 30.121-acre lot by visual comparison. City GIS shows A-1 inside the city, inconsistent with the stated need for annexation. |
| I2500400500 | The [inactive 14268 Short Road listing](https://properties.zoomprospector.com/ohiolocalx/property/14268-Short-Road-Wapakoneta-Ohio/91A64D8E-9470-445A-A26D-30F9F3B3F4D8) names this parcel and markets 20–40 acres. County GIS gives 38.3 acres outside the city, one tract east of 14128. A partial sale could fit. |
| I4500401900 | The 36.693-acre lot across Short Road shares a tax boundary with AEP along the road. It already lies inside the city in mapped M-1. |

## Which zoning map controls the next check?

**[reference]** The county's Pusheta layer shows **RRA (Rural Residential and Agricultural)** over about 99.99% of I2500400400. The city boundary excludes its interior. Tiny edge overlaps between layers do not establish split zoning. AEP's own interior point falls in city M-3. The township layer also extends across that lot, which is why the [comparison](comparison.csv) checks city limits first.

**[open]** Obtain the signed, attested and sealed township map sheet and amendments for Section 4 under [Pusheta §§5.01–5.04 and 6.02](https://www2.auglaizecounty.org/sites/default/files/documents/Pusheta%20Township1.pdf#page=31). Compare any annexation plat or project exhibit with the legal description before assigning a campus footprint. For the city alternatives, request the corresponding official city map sheet. The [city codification §1282.04](../../extracted/wapakoneta/governance/wapakoneta-zoning-code-data-centers.zoning.yaml) lists data centers as an M-3 conditional use. It establishes neither a rezoning nor a project approval.

## Reproduction

Use the [manifest](manifest.yaml) to query each county layer. Select the AEP parcel and all tax polygons touching it along a line, then add the two marketing leads. Repair polygons with Shapely buffer(0), intersect boundaries and measure line lengths on WGS84 with pyproj.Geod. The blank length marks AEP itself. Test each polygon's representative point against CityBoundary, then select the city or township district containing that point. The RRA coverage check divides intersection area by parcel area in the same small longitude/latitude window. The map uses approximate local scaling and shows tax boundaries, including road areas. No survey or project footprint is implied.
