# Lebanon · Warren hydrology

For [#2596](https://github.com/watermark-directory/the-watermark-directory/issues/2596),
the NASA POWER query on 2026-12-30 used the [2024 Census place point](https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_gaz_place_39.txt)
for Lebanon city (3942364), rounded to 39.4242, −84.2180. The [USGS Watershed Boundary Dataset](https://hydro.nationalmap.gov/arcgis/rest/services/wbd/MapServer/6/query?geometry=-84.217998,39.424229&geometryType=esriGeometryPoint&inSR=4326&outFields=name,huc12&returnGeometry=false&f=json)
places it in Dry Run–Turtle Creek (050902020803), Little Miami (05090202).

[Ohio EPA permit 1PC00003*JD](https://dam.assets.ohio.gov/image/upload/epa.ohio.gov/Portals/35/permits/doc/1PC00003.pdf)
identifies Turtle Creek and the Little Miami River as regional wastewater plant
receiving waters. The city point establishes no campus location or discharge path.

NOAA Atlas 14 supplies point rainfall depths for four durations and five return
periods at the rounded city coordinates. See the [parcel survey](../../lebanon/README.md)
for the SSURGO sample and its limits. The USGS polygons in [the site directory](../../lebanon/hydrology/wbd/)
use the full Census coordinates.

Regenerate the climate and rainfall files with `uv run watermark onboard lebanon`.
The watershed command is in the [site README](../../lebanon/README.md).
