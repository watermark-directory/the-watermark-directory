# Violet Township energy data

The [Ohio series](consumer-energy.yaml) use cached [EIA](https://www.eia.gov/opendata/)
annual prices and sales through 2025. The [grid profile](grid-profile.yaml) uses
[EIA-861](https://www.eia.gov/electricity/data/eia861/) sales for South Central Power Company
and cached PJM demand from EIA-930 for 2024.

The [Ohio certified territory map](https://maps.puco.ohio.gov/arcgis/rest/services/electric/Electric_Certified_Territory/MapServer/2)
identifies the supplier at the community point. Individual customer service and
tariffs require separate evidence.

Regenerate with `uv run watermark onboard violet-township`.
