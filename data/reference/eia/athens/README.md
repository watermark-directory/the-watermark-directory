# Athens electricity and energy prices

The [grid profile](grid-profile.yaml) uses AEP Ohio at the registered
point (39.3292, -82.1013). The [PUCO territory query](https://maps.puco.ohio.gov/arcgis/rest/services/electric/Electric_Certified_Territory/MapServer/2/query?geometry=-82.1013,39.3292&geometryType=esriGeometryPoint&inSR=4326&spatialRel=esriSpatialRelIntersects&outFields=EL_CompanyID,EL_BoundaryID&returnGeometry=false&f=json)
returned boundary 52, company 23, on December 31, 2026. The
[layer legend](https://maps.puco.ohio.gov/arcgis/rest/services/electric/Electric_Certified_Territory/MapServer/2)
identifies the company. Customer connections and tariffs remain open.

The territory identifies the distribution utility at the point. A supply
aggregation agreement would answer a different question about electricity purchases.

## Data sources

In the [2024 EIA-861 archive](https://www.eia.gov/electricity/data/eia861/zip/f8612024.zip),
`Service_Territory_2024.xlsx` row 6688 lists Ohio Power Co (14006) in
Athens County. The county row alone cannot resolve service at the point.
`Sales_Ult_Cust_2024.xlsx` rows 940–941 provide utility-wide Ohio retail data
and identify PJM as balancing authority. The grid connector combines bundled
and delivery sales and uses cached [EIA-930](https://www.eia.gov/electricity/gridmonitor/)
demand for PJM. These figures do not measure a particular facility’s load.

The [consumer series](consumer-energy.yaml) cover Ohio through 2025.

## Regenerate

```sh
uv run watermark --site athens eia --write
uv run watermark --site athens grid --write
```
