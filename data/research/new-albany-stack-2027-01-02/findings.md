# STACK NAL01B at 7340 Souder Road

January 2, 2027 · [#2609](https://github.com/watermark-directory/the-watermark-directory/issues/2609) · [New Albany register](../../extracted/new-albany/data-centers.md)

[inference] Treat NAL01B as one new building in the construction permitting phase.
The approved site, the disturbance reported to Ohio EPA and the adjacent NAL01A property
measure different things. No operating load or water demand follows from these records.

## Which plan applies?

- [verified] New Albany’s [January packet, pp. 7, 9 and 14](https://newalbanyohio.org/wp-content/uploads/2026/01/Amended-Packet-26-0121-PC-Meeting-Reduced-1.pdf#page=7)
  describes about 330,000 square feet on 16.81 acres. The record of action dates
  conditional approval of FDP-96-2025 to December 15, 2025 (5–0).
- [verified] The [March 6 revision, sheet 1 of 7](https://newalbanyohio.org/wp-content/uploads/2026/03/26-0406-PC-Meeting-Packet-reduced.pdf#page=155)
  labels the project STACK – NAL01B, with approximately 333,000 square feet on two
  floors, an equipment yard and a 16.79-acre site. Stormwater controls include a
  western basin and underground detention beneath the south parking lot.
- [verified] [April 6 draft minutes, pp. 4–5](https://newalbanyohio.org/wp-content/uploads/2026/04/26-0420-PC-Meeting-Packet.pdf#page=4)
  record a 4–0 vote approving FDM-16-2026 with staff conditions. The
  [staff report and engineer’s memo, pp. 17–19](https://newalbanyohio.org/wp-content/uploads/2026/04/26-0420-PC-Meeting-Packet.pdf#page=17)
  explain the northwest basin and entrance shift for a 100-foot private utility
  easement. The engineer requested an emergency overflow detail and deferred
  drainage, water and sewer review until detailed construction plans were available.
- [verified] The [city project list](https://newalbanyohio.org/community-development/project-updates/)
  names Brasfield & Gorrie LLC and lists 332,089 square feet at 7340 Souder.
  [inference] Use the April layout over the original for the changed features.
  [open] No subsequent signed drainage plan or further amendment surfaced in the
  indexed city records searched by case number, project code and street address.

## What accounts for 45.28 acres?

[verified] The [Franklin County Auditor](https://gis.franklincountyohio.gov/hosting/rest/services/ParcelFeatures/Parcel_Features/MapServer/0)
reports both legal descriptions and mapped areas in the [parcel extract](parcels.json).
The [treasurer](https://treapropsearch.franklincountyohio.gov/Details.aspx?district=222&ext=00&parcel=005106)
also links the B parcel to STACK. The polygons share three vertices.

| Souder Road | Parcel | Owner | Legal acres | GIS acres |
| --- | --- | --- | ---: | ---: |
| 7340 | 222-005106 | SI NAL01B LLC | 16.790 | 16.81170618 |
| 7300 | 222-004355 | SI NAL01A ABS LLC | 28.466 | 28.49315641 |
| Both | | | 45.256 | 45.30486259 |

[verified] [Ohio EPA’s January 1, 2027 list, p. 275](https://dam.assets.ohio.gov/image/upload/epa.ohio.gov/Public/DSW/Construction.pdf#page=275)
agrees with the [December inventory](../ohio-construction-sweep-2026-12-30/permits.csv).
The April 29 row for STACK – NAL01B at Souder and New Albany Road East
reports 45.2800 acres under total land disturbance, 28.49 above B’s legal area.

[inference] The two city figures for B agree with its legal and rounded GIS areas.
Either mixed calculation (16.79 + 28.49 or 16.81 + 28.47) yields 45.28.
Neither consistent pair rounds to 45.28. A combined footprint is plausible.
[open] Only the filed notice of intent and stormwater pollution prevention plan
with limits of disturbance can establish which ground the filing covers. Keep
A out of B’s approved building site and avoid counting the disturbance twice.

## Water and sewer

[verified] The outward-rounded bounding box of B intersects only
[Rocky Fork Creek, HUC12 050600011501](watershed.json) in the
[USGS Watershed Boundary Dataset](https://hydro.nationalmap.gov/arcgis/rest/services/wbd/MapServer/6).
[open] The basin and detention system do not identify the first receiving ditch,
pipe or stream. Trace the approved outlet and overflow before naming a direct discharge.

[verified] The county places B in New Albany corporation limits. Both service
fields are null. [New Albany](https://newalbanyohio.org/public-service/water-sewers/)
contracts with Columbus for water and sends municipal sanitary flows to Columbus.
[inference] Use this as municipal service context for #1279. [open] Confirm
building taps, downstream treatment plant and any process flow independently.
