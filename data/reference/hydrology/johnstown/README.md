# Johnstown · Licking hydrology

The NASA POWER climatology in `nasa-power-climatology.yaml` was pulled on 2026-12-30
for [#2593](https://github.com/watermark-directory/the-watermark-directory/issues/2593).
The point is the [2024 Census place centroid](https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_gaz_place_39.txt)
(GEOID 3939340) in the Licking watershed (HUC-8 05040006).

The [municipal wastewater permit](https://dam.assets.ohio.gov/image/upload/epa.ohio.gov/Portals/35/permits/doc/4PC00001.pdf)
identifies Raccoon Creek as the receiving stream. The centroid does not locate the outfall.

Regenerate with `uv run watermark --site johnstown nasa-power --write`.

## Design storms

[NOAA Atlas 14 depths](atlas14-corridor-ddf.yaml) use the same point as the
[USGS boundaries](../../johnstown/README.md). Regenerate with `uv run watermark onboard johnstown`.
