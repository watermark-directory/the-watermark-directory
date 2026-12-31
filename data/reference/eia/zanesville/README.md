# Zanesville electricity and energy prices

The [PUCO query at the city point](https://maps.puco.ohio.gov/arcgis/rest/services/electric/Electric_Certified_Territory/MapServer/2/query?geometry=-82.0135,39.956&geometryType=esriGeometryPoint&inSR=4326&spatialRel=esriSpatialRelIntersects&outFields=EL_CompanyID,EL_BoundaryID&returnGeometry=false&f=json)
returned boundary 372 and company 23 on December 31, 2026.
The [layer legend](https://maps.puco.ohio.gov/arcgis/rest/services/electric/Electric_Certified_Territory/MapServer/2)
identifies AEP Ohio. Service to any individual customer remains open.

The [grid profile](grid-profile.yaml) uses [EIA-861](https://www.eia.gov/electricity/data/eia861/)
utility 14006 (Ohio Power Co) and EIA-930 PJM demand for 2024.
The [consumer series](consumer-energy.yaml) cover Ohio through 2025.
The connectors replayed cached EIA responses.

Regenerate with `uv run watermark onboard zanesville`.
