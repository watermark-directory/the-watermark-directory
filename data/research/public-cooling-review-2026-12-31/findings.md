# One IT question and four cooling questions

December 31, 2026. This review follows the [campus gap audit](../campus-gaps-2026-12-31/findings.md).
No public records requests were sent. One current-phase cooling method can now be
modeled. One IT estimate and three cooling methods remain open. A separate
correction removes double counting from the Findlay power estimate.

## Portsmouth · planned DC1 and DC2

[reference] The [Project Dazzler FAQ](https://www.projectdazzler.com/) provides
two answers about water supply and Ginat Creek. Both exclude cooling water
in the current phase. The project names Portsmouth Water for staff use and
the Scioto County Sewer District at Wheelersburg for wastewater.

[verified] Ohio EPA's [P0140356 responses 15 and 18](../../extracted/oepa/portsmouth/P0140356.pti.yaml)
describe expected air cooling for the first two halls and potential tower
cooling for DC3 and DC4. The air permit covers 32 towers across the authorized
buildout. Their listing alone cannot contradict the first phase's dry design.

[inference] Match the FAQ phase to the same planned pair used for the 227.5 MW
IT estimate. The dry-air model assumes zero operational cooling makeup and
uses the existing dry fan overhead range. It makes no assumption about the
internal coolant circuit. [open] Installed equipment, measured use, contracted
utility volumes and later phases. No whole-campus zero-water claim follows.

## Findlay · One Power and MARA

[verified] The [host's Form S-1](https://www.sec.gov/Archives/edgar/data/2039139/000162828025002278/onepowercompany-sx1a.htm)
describes a 30 MW transformer bay and 150 MW of contracted capacity.
[reference] [MARA's Findlay listing](https://www.mara.com/locations)
specifically labels the 150 MW figure as gross site capacity. Charging
cooling overhead again had turned that into a 195 MW grid scenario.

[inference] At full capacity, dividing 150 MW by assumed PUE of 1.10–1.50
gives 100–136.4 MW IT, with 115.4 MW at 1.30. Gross power stays at 150 MW
in that scenario. Actual utilization and current energization remain open.
[MARA's water discussion](https://www.mara.com/posts/the-digital-gold-rush-how-much-water-does-bitcoin-mining-actually-use)
describes several technologies and reports usage at another mine. Container
rows do not identify the Findlay heat rejection equipment.

## Troy–Piqua · Project Klondike

[reference] [Meta](https://datacenters.atmeta.com/investing-in-piqua/) describes
dry coolers. [Piqua](https://piquaoh.gov/1673/Data-Center-Project) describes a
sealed glycol circuit up to a heat exchanger. [verified] The [signed agreement](../../extracted/troy-piqua/city-commission/2026-01-23-water-wastewater-agreement.parties.yaml)
anticipates evaporation and non-contact cooling discharge in sections 6(f)
and 2(d). A reservation sets a ceiling. The internal loop alone does not tell
us how the heat exchanger rejects heat outside. [open] An equipment schedule
or revised water balance resolving those differences.

## Wilmington · Ardent/TAC

[verified] The city's [December agenda](https://storage.googleapis.com/proudcity/wilmingtonoh/2025/12/planning-commission-agenda-2026-12-01-1-45689da4.pdf)
and [January meeting materials](https://wilmingtonohio.gov/meetings/planning-commission-meeting-january-5-2027/)
cover rezoning. The January agenda lists the SR 730 and US 68 S tracts
under items 4 and 5 and carries a conflicting header year. The [county FAQ](https://www.chooseclintoncountyoh.org/news/data-center-faqs)
attributes its cooling description to AWS. It covers the separate Cosler Farm
project. [open] No campus-specific building area, electrical allocation or
cooling design was identified for Ardent/TAC. Acreage alone cannot size servers.
