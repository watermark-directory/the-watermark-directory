# Piketon construction dewatering and X-749

**The main unresolved question is how deep temporary works will go, and when.**
The 665 ft plant surface is approximately 15 ft above the highest Gallia head
in the seven WP records reviewed. Some existing ground in the northern pad
sample is only about 651 ft. Stripping or trenching before fill placement could
therefore encounter wet ground well before a calculation from finished grade
would suggest. Local water levels and geology under that low ground are unknown.

![Cut and fill screening map for the north side of Area 7](terrain.svg)

## Which elevations apply

- [Revised grading, PDF p. 5, C701](https://dis.puc.state.oh.us/ViewImage.aspx?CMID=A1001001A26L01B02405H02956#page=5)
  labels Area 7 plant finish grade 665.00 ft and grading area 113.95 acres.
  The sheet is preliminary. Its limit, the edge of a pad and the excavation
  bottom are three different features.
- [Exhibit I, sheet 1](https://dis.puc.state.oh.us/ViewImage.aspx?CMID=A1001001A26H31B55644F02876#page=1)
  shows 665 and 740 ft pads and an eastern pond bottom at 650.5 ft. Its flooded
  drainage assumption concerns a submerged pipe crown. It does not establish
  a groundwater inflow rate. The pond is east of this screening window and
  predates revised grading. Verify its current bottom, liner, underdrains
  and local piezometric levels before comparing them. Sheet 2's 620 and 640 ft
  pads and 605.5 ft bottom belong to a different layout.
- [Exhibit K, §2.2.2, PDF p. 14](https://dis.puc.state.oh.us/ViewImage.aspx?CMID=A1001001A26H31B55844D02882#page=14)
  and Exhibit I use NAVD88. DOE Table 7 and the lithologic log say feet above
  mean sea level. Confirm the common surveyed benchmark for C701 and DOE
  before using small cross-source differences for design.

## Cut and fill screen

I applied 665 ft uniformly to a roughly 13-acre rectangle inside the northern
plant layout. It covers only part of C701. Elevations are from [USGS 3DEP](https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer),
sampled on a 10 ft output grid. The closest cells to the seven WP wells were
0.1–0.5 ft below DOE inventory ground elevations. This is a local check only.

| Sample, west to east | Terrain range, ft | Median terrain, ft | Shift to 665 ft at median |
| --- | ---: | ---: | ---: |
| West of easting 1824900 | 651–668 | 656.5 | 8.5 ft fill |
| 1824900 to below 1825350 | 656–678 | 665.5 | 0.5 ft cut |
| 1825350 and east | 658–679 | 668.7 | 3.7 ft cut |

Of 5,637 [grid centers](terrain.csv), 3,211 fall below grade. The extremes
imply about 14 ft of fill and 14 ft of cut. A 14 ft cut from 679 ends at 665.
It does not reach as low as a 3 ft trench from 651. Final slopes, transitions,
stripping, undercut, compaction and actual foundation geometry remain unknown.
No earthwork quantities are inferred.

## Head, geology and possible inflow

The [DOE water-level extract](water-levels.csv) includes 330 first- and
third-quarter observations at seven WP and four nearby X749 wells over 15 years.
The downloadable 2014 text lacked the table. All seven WP maxima occurred
in [Q1 2019, PDF p. 152](https://pegasis.ports.pppo.gov/pegasis/attachments/2019%20GW%20Report.pdf#page=152).
WP levels ranged from 643.35 to 650.00 ft across the record and 645.08 to
647.43 ft in [2025, PDF p. 156](https://pegasis.ports.pppo.gov/pegasis/attachments/2025%20GW%20Report%20D1R0%2002232026%20FINAL.pdf#page=156).
These snapshots may miss seasonal peaks. [Well-specific screen](depth-screen.csv)
uses the service ground field and measured heads. WP-07G had only about 5 ft
between existing ground and its highest head. It lies outside the pad sample.

[DOE, PDF pp. 44–46](https://pegasis.ports.pppo.gov/pegasis/attachments/2025%20GW%20Report%20D1R0%2002232026%20FINAL.pdf#page=44)
identifies the Gallia as the main transport pathway and the Minford clay as
semi-confining. The Gallia is discontinuous, including near Big Run Creek.
A G suffix alone cannot establish sand beneath every well. The pairs below
use inventory G codes and require local stratigraphic confirmation.

The [WP-01G log](https://pegasis.ports.pppo.gov/Documents/WellLogs/WP-01G.pdf)
shows 22 ft of Minford over Gallia Sand from 641.4 to 633.4 ft. The 2025
Gallia head here stood roughly 5.5 ft above the top of the sand. A cut below
head could still be in Minford. If the remaining cover transmits pressure,
check upward seepage and base stability. Penetrating the sand or connecting
through a borehole could increase inflow. One log cannot establish the contact
beneath the pad.

| Illustrative work level | Elevation | Interpretation against WP observations |
| --- | ---: | --- |
| 10 ft below completed pad | 655 ft | 5 ft above highest WP head. Perched seepage still possible. |
| 15 ft below completed pad | 650 ft | At the highest observed WP head. |
| 3 ft below 651 ft ground before fill | 648 ft | Within historical range. Local measurements needed. |
| 20 ft below completed pad | 645 ft | Below all seven 2025 WP readings in both rounds. |

These are sensitivity cases, not filed excavation depths. Neither head nor
screen depth alone locates the water table or establishes dewatering demand.

## Could pumping change extraction capture?

The [2025 report, PDF pp. 90 and 157–159](https://pegasis.ports.pppo.gov/pegasis/attachments/2025%20GW%20Report%20D1R0%2002232026%20FINAL.pdf#page=90)
connects EW01G–EW04G to X-622. Its 8,957,020 gallons in 2025 include other
wells, sumps and collection systems. That total cannot supply a pumping rate
for any single extraction well or indicate spare capacity.

[Four selected pairs](boundary-pairs.csv) compare G-coded wells across the
preliminary line. Positive values mean higher head on the project side.

| Project well / DOE-side well | Spacing | Q1 2025 | Q3 2025 |
| --- | ---: | ---: | ---: |
| WP-01G / X749-97G | 61 ft | +0.10 ft | +0.63 ft |
| WP-02G / X749-98G | 85 ft | −0.27 ft | +0.36 ft |
| WP-03G / X749-102G | 124 ft | +0.48 ft | +0.51 ft |
| WP-04G / X749-96G | 71 ft | −0.05 ft | −0.04 ft |

All four differences changed sign historically. For the first pair, 0.25 ft
more drawdown at WP-01G than X749-97G would change the Q1 difference to
−0.15 ft and leave Q3 at +0.38 ft. Equal drawdown would leave both unchanged.
This is a sensitivity calculation. Same-quarter measurements may differ in
timing and small differences may be within measurement uncertainty.

[DOE’s 2025 southern zone calculation, PDF p. 48](https://pegasis.ports.pppo.gov/pegasis/attachments/2025%20GW%20Report%20D1R0%2002232026%20FINAL.pdf#page=48)
uses horizontal hydraulic conductivity of 6 ft/day and effective porosity
of 0.30 for the X749/X-120 and PKL Gallia. Gradients of 0.007 and 0.005 ft/ft
amount to 0.7 and 0.5 ft of head change over 100 ft along the gradient.
A differential drawdown of that order could materially change the local
gradient. The direction, drawdown on both sides and hydraulic connections
matter. DOE’s rounded 0.1 ft/day water velocity cannot be used to time
either drawdown arrival or contaminant breakthrough.

Pumping hydraulically connected to the Gallia could compete with the extraction
wells or redirect flow toward an excavation. Isolated perched-water removal may
have little Gallia response. Fill, compaction, ditches and permanent drains
could also change recharge or create preferential paths. A pairwise difference
does not establish plume movement or loss of capture. Compare transient cases
with and without pumping, including recovery, wall geometry and operating
well rates. See the [USGS explanation of pumping scenarios](https://pubs.usgs.gov/publication/sir20235110/full)
for the method. No Nevada parameters were transferred.

## Construction record and next evidence

The [application, PDF p. 50](https://dis.puc.state.oh.us/ViewImage.aspx?CMID=A1001001A26H31B54552D02852#page=50)
says two of five borings encountered water at 46 inches and 9.5 ft.
[Staff, PDF pp. 32–33 and 54](https://dis.puc.state.oh.us/ViewImage.aspx?CMID=A1001001A26L04B35557J04224#page=33)
reports none, anticipates perched water and discusses monitoring near deep cuts
and stormwater works. Recommended conditions 19 and 21 address final geotechnical
work and setbacks. The original Exhibit J logs were unavailable for verification.
Neither account establishes conditions at the boundary.

I found no quantified dewatering design in the supplied materials reviewed.
Priority items to resolve before judging interference are:

1. Obtain Exhibit J, final borings, paired shallow and Gallia pressure records,
   a common datum, existing and proposed surfaces and staged bottom elevations
   including temporary sumps, utility crossings, pond subgrades and undercuts.
2. Survey the [EW01G and wall corridor](../piketon-x749-overlay-2026-12-27/findings.md),
   including buried piping. Obtain individual pumping histories and the current
   capture evaluation. Preserve baseline WP monitoring through grading.
3. Compare planned rates, drawdown targets and durations against synchronized
   levels on both sides. Establish review and stop criteria with DOE before
   pumping. Check recovery and distinguish rainfall and pump cycling.
4. Separate runoff from excavation water. Define sampling, containment,
   treatment, approved discharge route and response to detections using the
   [WP history](../piketon-wp-history-2026-12-27/findings.md). Do not assume
   a stormwater pond or X-622 will accept construction water.
