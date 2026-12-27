# PORTS I well comparison, December 27, 2026

**[inference] Eleven active DOE inventory records occupy ten mapped positions on the project
side of a preliminary line.** No IDs have been confirmed by Portsmouth Gas DevCo. The
applicant could be counting wells differently, using a different layout or referring to other
wells. Neither a relocation nor an impact on sampling follows from this comparison.

## What the applicant supplied

[verified] [Fourth response](https://dis.puc.state.oh.us/ViewImage.aspx?CMID=A1001001A26L01B02405H02956),
answer 10 (p. 2), places ten monitoring wells on private property within the then-current
disturbance limits, mostly toward the northwest. Answers 12–13 (p. 3) reference preliminary
grading sheets and separate shapefiles covering the updated project area and one laydown area.
The project area definition includes land rights. Answer 13(b) refers back to the transmission
layer supplied with the second response. The ten-page filing has zero embedded files
(checked with pdfdetach). The [prior investigation](../piketon-monitoring-wells-2026-12-27/findings.md)
records the filing history.

[open] No native project shapefile was located in the available docket materials, case-page
search or public ArcGIS catalog searches for PORTS Energy Center and Portsmouth Gas DevCo.
The state overview map cannot substitute for site linework. The [draft request](request.md)
asks the custodian for the original files and the separate answer 10 limits. No request was sent.

## Inventory results

[verified] The [DOE well layer](https://pegasis.ports.pppo.gov/server/rest/services/Portal_Content/GIS_Viewer_EXT_Pro/MapServer/5)
supplies the IDs, point locations, purpose, status and screens in [wells.csv](wells.csv).
The [reservation layer](https://pegasis.ports.pppo.gov/server/rest/services/Portal_Content/GIS_Viewer_EXT_Pro/MapServer/149)
provides the mapped boundary. A mapped reservation edge does not establish land title.

| DOE IDs | Records / positions | Evidence and interpretation |
|---|---:|---|
| WP-01G through WP-07G | 7 / 7 | [verified] Active, PORTS-OFF, X749 S. Barrier Wall, integrated plan flag YES. [inference] About 53–225 ft south of the approximate northern limit. |
| BSIA1-06B and BSIA1-06G | 2 / 1 | [verified] Active background records with identical coordinates but different screens. [B log](https://pegasis.ports.pppo.gov/Documents/WellLogs/BSIA1-06B.pdf) and [G log](https://pegasis.ports.pppo.gov/Documents/WellLogs/BSIA1-06G.pdf) show April 27 and May 2, 1994 drilling starts respectively. Keep both records. |
| BSIA1-07B and BSIA1-07G | 2 / 2 | [verified] Active background records, separate coordinates. [inference] Roughly 20 ft apart. |
| X749 records near the edge | 10 / 10 | [inference] Separate sensitivity group, including extraction and piezometer records. X749-96G and X749-99M carry PORTS-OFF codes yet fall within one foot of the mapped boundary. Do not assign ownership from that difference. |

[verified] The [DOE 2025 Groundwater Monitoring Report](https://pegasis.ports.pppo.gov/pegasis/attachments/2025%20GW%20Report%20D1R0%2002232026%20FINAL.pdf#page=57)
(DOE/PPPO/03-1370&D1, printed p. 37) reports quarterly sampling at WP-03G and WP-07G and
semiannual sampling at WP-01G, WP-02G, WP-04G, WP-05G and WP-06G. DOE reports no VOC
detections in those off-site wells in 2025. Table 7 (PDF p. 165) lists separate groundwater
elevations for all four background IDs. Their sampling purpose differs from the WP group.

## Reproducing the preliminary overlay

[reference] Retrieve layers 5 and 149 from the service in the manifest using the recorded
envelope. Work in EPSG:6551, NAD83(2011) Ohio South, US survey feet. The service returned
185 well records and two boundary features without a transfer-limit warning. Use the
Reservation Boundary polygon, excluding the separately labeled Property Transfer.

[inference] Only the northern part of Kiewit Area 7 sheet C701 (PDF p. 5) was screened.
The sheet lacks geographic control coordinates. In rotated 3024 × 2160 PDF points from
the upper left, match the property bends (613,584.2) and (2098.3,654.5) to DOE vertices
(1824234.861,362352.271) and (1827309.624,362219.682). A two-point similarity transform
after reversing the vertical axis gives 2.070 ft per point versus 2.083 at the printed scale.
The nearby upper step (614,533.5) lands about 15 ft from the corresponding DOE bend.
The two lines share controls, so their agreement is not independent validation.

[inference] Trace the magenta limit through (400,525.3), (614,533.5), (613,584.2),
(1690,635). Close the study window at (1690,1200) and (400,1200) solely for screening.
Only the northern trace represents proposed linework. Keep records inside or within 50 ft
of the window. Flag those within 50 ft of the trace for edge review. This analyst-selected
band is neither a setback nor a statistical error bound. At 100 ft, five WP points move
into edge review, leaving WP-06G, WP-07G and four background records farther inside.
The CSV preserves computed precision for reproduction only. Positive lod_ft means inside
the window and positive res_ft means outside the reservation. A blank igwmp value means
the service returned null. Coordinates alone cannot identify individual boreholes.

[open] Repeat with native disturbance polygons by revision and the surveyed well roster.
Check ID aliases, formations and screen intervals, including the colocated pair, before
counting replacements or assessing continuity against the 2025 schedule.
