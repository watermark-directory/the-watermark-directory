# Cincinnati energy and grid data

The [Ohio consumer series](consumer-energy.yaml) cover residential electricity
and natural gas prices and all-sector retail electricity sales through 2025.
The [EIA API](https://www.eia.gov/opendata/) series IDs and reporting units
appear with each observation. A statewide residential average cannot establish
a commercial customer's tariff.

## Electric service at the city point

The [PUCO certified territory map](https://maps.puco.ohio.gov/arcgis/rest/services/electric/Electric_Certified_Territory/MapServer/2)
places the Census point at 39.1402, −84.5058 in Duke Energy Ohio territory
(boundary 94, company 5, checked 2026-12-30). [EIA-861](https://www.eia.gov/electricity/data/eia861/)
identifies the utility as 3542. Duke Energy Corporation lists the operating
company in [Exhibit 21 of its 2025 Form 10-K](https://www.sec.gov/Archives/edgar/data/81020/000132616026000014/duk-20251231x10kxexx21.htm).
[PJM's DEOK filing](https://www.pjm.com/-/media/DotCom/markets-ops/trans-service/june-to-may/2025-2026/deok/attachment-h-22a-pdf.pdf#page=14)
uses Duke Energy Ohio's 2024 Form 1 data.

The [grid profile](grid-profile.yaml) compares 2024 utility retail sales with
PJM demand from [EIA-930](https://www.eia.gov/electricity/gridmonitor/).
Service, consumption and the specific tariff at CIN2 remain open. The profile
leaves the facility load share empty.

## Regenerate

```sh
uv run watermark --site cincinnati eia
uv run watermark --site cincinnati grid
```
