# Findlay mine · Which container design fits the photographs?

**[inference] Side-mounted exhaust fans opposite a hooded intake are the
best explanation of the 2025 rows examined.** RK Mission Critical’s
DISRUPTOR is the closest match for the gaps between housings among the
two seven-column examples measured. FTI’s Excellerate offers a plausible
explanation for the six sections on the other side. Neither manufacturer
has been linked to this site in the records reviewed. No public records
requests were sent.

## What is visible at Findlay

- [MARA’s Findlay card](https://www.mara.com/locations) shows the two
  rows beside the elongated pond. In the [tour photo](https://www.linkedin.com/posts/jaysonbrowder_bitcoin-activity-7359360626806116354-d-M6),
  look above the group at left. The upper wall has individual projecting
  metal boxes with horizontal louvers and spaces between them. Visitors
  obscure the lower wall. The image cannot be assigned to a particular
  enclosure in the overhead view.
- In [Ohio’s HAN_2025 image](https://maps.ohio.gov/image/rest/services/osip_most_current/ImageServer/exportImage?bbox=-83.63776%2C41.091125%2C-83.63740%2C41.091295&bboxSR=4326&imageSR=3857&size=790%2C500&format=jpg&compressionQuality=98&mosaicRule=%7B%22mosaicMethod%22%3A%22esriMosaicLockRaster%22%2C%22lockRasterIds%22%3A%5B236990%5D%7D&f=image),
  the two main roof decks extend about 320 pixels along their long axes,
  excluding the small end projections. At roughly 0.038 m per pixel
  (0.00036° of longitude at 41.09° N spans about 30.2 m across 790 pixels),
  that is about 12.2 m or 40 feet. The projection centers are about 44
  pixels apart along the outer edges and the inner covers repeat about
  every 51 pixels. The roof runs cannot be identified as plumbing.
- Three adjacent pairs (see [example](https://maps.ohio.gov/image/rest/services/osip_most_current/ImageServer/exportImage?bbox=-83.63776%2C41.090715%2C-83.63740%2C41.090885&bboxSR=4326&imageSR=3857&size=790%2C500&format=jpg&compressionQuality=98&mosaicRule=%7B%22mosaicMethod%22%3A%22esriMosaicLockRaster%22%2C%22lockRasterIds%22%3A%5B236990%5D%7D&f=image)) were checked in addition to
  the first pair. All eight enclosures show seven separated projections
  facing away from the aisle and six wider sections toward it. See the
  [manifest](manifest.yaml) for all four views in order. The mirror layout
  is consistent with drawing air from the shared aisle and blowing it
  outward. The images do not establish flow direction.

## Matching both sides

| Published design | What fits and what remains uncertain |
| --- | --- |
| [RK Mission Critical DISRUPTOR, 0:08](https://www.linkedin.com/posts/rk-mission-critical_the-disruptors-variable-speed-fans-stand-activity-7072226205717991424-o20I) | RK specifies 14 variable-speed fans. The video shows seven columns of two widely spaced louvered boxes. Their spacing is the closest of the two measured examples. This view does not resolve the opposite face. |
| [FTI Excellerate mining eHouse](https://www.faithtechinc.com/project/cryptocurrency-mining-e-house/) | FTI specifies a 40-foot unit with 14 exhaust fans, each 48 inches across, pulling air through miners. The [fan photo](https://www.faithtechinc.com/wp-content/uploads/2024/08/Crypto-Outside-Fans.jpg) shows seven stacked pairs with narrower gaps. FTI specifies 24 intake hoods. The [hood photo](https://www.faithtechinc.com/wp-content/uploads/2024/08/Crypto-Outside-hoods.jpg) shows four tiers, which would give six bays if divided evenly. The [filter detail](https://www.faithtechinc.com/wp-content/uploads/2024/08/Crypto-Outside-filters.jpg) shows the protected opening. The vertical counts remain unverified at Findlay. |
| [Giga Box Air L](https://www.gigaenergy.com/giga-box-air) and [EZ Smartbox SB2000](https://ezblockchain.net/smartbox/) | Both are 40-foot units. Giga lists 18 fans and EZ lists 18 exhaust motors. A uniform two-high layout would give nine columns. [Giga’s photo](https://img.gigaenergy.com/i/67e218fe05ad9e1f3b2cf2ab/6895a3ddd47aa4c04f3402fd_11.avif?w=1280) shows how louvers can cover stacked fans. The count alone cannot exclude custom layouts. |
| [Wattum 40-foot container](https://wattum.io/products/1-3mw-wattum-container-wc324-40) | The specification table lists 20 fans and a water curtain. A similar length can accommodate evaporative assistance. There is no identifiable water curtain in the site views. |

## How the spacing was compared

![Normalized housing widths for Findlay, RK and FTI](spacing.svg)

For each adjacent pair of equally sized boxes, estimate the fraction of
the repeat distance occupied by one box. For edges in order a, b, c, d,
use the square root of `(b-a)(d-c) / ((c-a)(d-b))`. This gives width
divided by center spacing on a straight row and cancels perspective for
coplanar edges measured on the same line. A larger fraction means less
open space. The overhead view measures box tops while the supplier views
show fronts. Different overhangs, shadows and mounting hardware can shift
the apparent edges.

| Image | Adjacent comparisons | Median fraction | Sensitivity of median |
| --- | ---: | ---: | ---: |
| Findlay, eight units | 40 | 0.68 | 0.67–0.70 |
| RK, one frame | 6 | 0.65 | 0.60–0.70 |
| FTI, one photo | 6 | 0.87 | 0.81–0.92 |

For each Ohio image, read grayscale values at x = 115 and 676 from
y = 95 through 437, starting at the upper left. Take the first six bright
runs 22–36 pixels wide above intensity 95 on a 0–255 scale. The last
housing can merge into bright ground, so it was omitted consistently.
Varying the cutoff to 80 and 110 tests the effect of shadow. For the
vendor frames, manually read the outer edges and move each edge two
pixels inward, then outward. These are sensitivity checks. Repeated
features on the same enclosures are correlated and provide no statistical
probability of supplier identity.

## Decision for the cooling model

[reference] [Rensa’s Cholla case study, pp. 1–2](https://www.rensafiltration.com/company/resources/crypto-mining-case-study-cholla-energy)
documents filtered air intakes and dry coolers at a Texas immersion site
with equipment built by RK. It illustrates why exhaust hardware alone
cannot identify the fluid in contact with the chips. It does not identify
the DISRUPTOR model in that case. [SCATE and RK](https://www.scateventures.com/the-disruptor-2000-immersion-cooling)
also describe a separate immersion product under the DISRUPTOR name.

[open] Keep the [existing dry scenario](../findlay-cooling-2027-01-01/findings.md)
at reference strength. There is no basis here for assigning a fan count,
diameter, vendor power rating or measured water use to Findlay. The
2025 views predate the [2026 expansion](../findlay-expansion-2027-01-01/findings.md).
A labeled end-door photo showing the same roof runs and both side
elevations would help identify the enclosure. A continuous view through
the racks or a site-specific equipment schedule would distinguish direct
air cooling from auxiliary ventilation around a liquid circuit.
