# X-749 groundwater controls and the preliminary PORTS I grading edge

![Overview and detail of the 2025 Gallia TCE plume, extraction wells, wall and partial grading line](map.png)

**The closest approach is at X749-EW01G.** Its DOE inventory point plots about 15 ft
north of the partial C701 disturbance line, west of the wall's mapped west end.
The wall comes within about 25 ft of the line at its east end. The nearest part
of the 2025 Gallia trichloroethene (TCE) footprint lies about 115 ft north,
near EW04G and opposite WP-01G. These three minima occur at different places.

## What the distances mean

| Feature | Approximate shortest horizontal distance to the traced segment |
| --- | ---: |
| X749-EW01G | 15 ft north |
| South Barrier Wall | 25 ft north |
| 2025 Gallia TCE footprint, 5 µg/L and higher | 115 ft north |
| X749-EW02G | 117 ft north |
| X749-EW04G | 176 ft north |
| X749-EW03G | 230 ft north |
| WP-01G through WP-07G | 53–225 ft south, on the project side |

The polygons do not intersect this traced segment. The full revised disturbance
polygon is unavailable. The drawing alignment alone showed about 15 ft of local
mismatch at a nearby bend. Neither the EW01G nor wall distance establishes a
surveyed clearance. A 25 ft northward shift locally could reach EW01G and nearly
reach the mapped wall. This sensitivity example does not estimate a survey error.

The [DOE 2025 report, printed p. 4 and Figure 22](https://pegasis.ports.pppo.gov/pegasis/attachments/2025%20GW%20Report%20D1R0%2002232026%20FINAL.pdf#page=130)
identifies EW01G–EW04G as the South Barrier Wall extraction group. The map
also shows EW05G–EW09G for context. The TCE contours describe concentrations
in the Gallia unit. They cannot establish hydraulic capture, the extent of other
contaminants or the absence of lower concentrations. For example, the
[WP sampling history](../piketon-wp-history-2026-12-27/findings.md) includes an
estimated 0.827 µg/L TCE at WP-01G in 2020, below the map's lowest contour.

## How to reproduce the overlay

1. Query [DOE wells](https://pegasis.ports.pppo.gov/server/rest/services/Portal_Content/GIS_Viewer_EXT_Pro/MapServer/5)
   and [DOE plume polygons](https://pegasis.ports.pppo.gov/server/rest/services/Portal_Content/GIS_Viewer_EXT_Pro/MapServer/29)
   with the [manifest](manifest.yaml) parameters. Select the 16 named wells
   in [distances.csv](distances.csv) and all five 2025 X-749/X-120 polygons.
   Preserve interior rings. Dissolve all three bands for footprint distances.
2. Use the [prior C701 registration](../piketon-well-gis-2026-12-27/findings.md)
   for the northern segment only. The [fourth response](https://dis.puc.state.oh.us/ViewImage.aspx?CMID=A1001001A26L01B02405H02956)
   gives the ten-well statement in answer 10 and the drawing on PDF p. 5.
   The answer 13 project area may include land rights beyond disturbance.
3. In Figure 22 (PDF p. 130), take the black South Barrier Wall stroke from
   (231.248, 487.942) to (377.328, 497.367) in PDF points from upper left.
   Fit the centers of the nine red extraction symbols to their DOE coordinates
   by least squares. With i the imaginary unit, east + i north equals
   (7.40609768 − 0.01878609 i) × (x − i y) + 1822859.01008 + 366007.65773 i.
   Root mean square control residual is 5.0 ft, maximum 10.9 ft. Seven held-out
   WP symbols differ by 3.0–6.2 ft. These measure figure alignment only.
4. Compute minimum planar distances in EPSG:6551, Ohio South US survey feet.
   A zero to the plume means intersection with the filled area. Decimal
   precision supports reproduction. The GeoJSON uses longitude and latitude.
   The [shapefiles](gis-layers.zip) use the projected coordinates. Both
   exports include analyst-derived lines.

## Remaining evidence

Compare the survey and actual disturbance revisions with the well pads, buried
collection piping, wall alignment, access routes and any dewatering plans.
The current overlay cannot identify the applicant's ten wells or establish
construction effects on pumping or flow. The [request](../piketon-well-gis-2026-12-27/request.md)
remains an unsent draft.
