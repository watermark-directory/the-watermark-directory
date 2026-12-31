# Cleveland electricity and energy prices

The [grid profile](grid-profile.yaml) uses The Illuminating Company at the registered
point (41.4993, -81.6944). The [PUCO territory query](https://maps.puco.ohio.gov/arcgis/rest/services/electric/Electric_Certified_Territory/MapServer/2/query?geometry=-81.6944,41.4993&geometryType=esriGeometryPoint&inSR=4326&spatialRel=esriSpatialRelIntersects&outFields=EL_CompanyID,EL_BoundaryID&returnGeometry=false&f=json)
returned boundary 603, company 4, on December 31, 2026. The
[layer legend](https://maps.puco.ohio.gov/arcgis/rest/services/electric/Electric_Certified_Territory/MapServer/2)
identifies the company. Customer connections and tariffs remain open.

[Cleveland Public Power](https://www.clevelandohio.gov/city-hall/departments/public-utilities/cleveland-public-power)
also serves the city. EIA lists that municipal system separately as 3762.
The [FirstEnergy filing](https://www.firstenergycorp.com/content/dam/customer/OpCoHome/files/ohio-esp-v/ESP-V-Application.PDF#page=18)
identifies The Cleveland Electric Illuminating Company as a subsidiary.
[PJM’s ATSI overview](https://www.pjm.com/-/media/DotCom/committees-groups/subcommittees/las/2024/20241025/20241025-item-03g---first-energy-large-load-request.pdf#page=5)
places it in the ATSI zone.

## Data sources

In the [2024 EIA-861 archive](https://www.eia.gov/electricity/data/eia861/zip/f8612024.zip),
`Service_Territory_2024.xlsx` row 1670 lists Cleveland Electric Illum Co (3755) in
Cuyahoga County. The county row alone cannot resolve service at the point.
`Sales_Ult_Cust_2024.xlsx` rows 223–224 provide utility-wide Ohio retail data
and identify PJM as balancing authority. The grid connector combines bundled
and delivery sales and uses cached [EIA-930](https://www.eia.gov/electricity/gridmonitor/)
demand for PJM. These figures do not measure a particular facility’s load.

The [consumer series](consumer-energy.yaml) cover Ohio through 2025.

## Regenerate

```sh
uv run watermark --site cleveland eia --write
uv run watermark --site cleveland grid --write
```
