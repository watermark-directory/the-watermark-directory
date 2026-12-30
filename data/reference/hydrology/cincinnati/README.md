# Cincinnati · Hamilton hydrology

The NASA POWER climatology in `nasa-power-climatology.yaml` was pulled on 2026-12-30
for [#2597](https://github.com/watermark-directory/the-watermark-directory/issues/2597).
The [2024 Census place point](https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_gaz_place_39.txt)
(GEOID 3915000, 39.1402, −84.5058) lies in West Fork Mill Creek–Mill Creek
(050902030105), within Middle Ohio–Laughery (05090203).

The [West Seventh Street complex](https://www.sec.gov/Archives/edgar/data/1575811/000119312513253346/d490878d424b3.htm)
is downtown. The [Census address match](https://geocoding.geo.census.gov/geocoder/geographies/onelineaddress?address=229+West+Seventh+Street%2C+Cincinnati+OH+45202&benchmark=4&vintage=4&layers=all&format=json)
for 229 West Seventh (39.10308, −84.51732) falls in Dry Creek–Ohio River
(050902030202) per [USGS WBD](https://hydro.nationalmap.gov/arcgis/rest/services/wbd/MapServer/6).
Neither point establishes a sewer connection, water use or an outfall for
[CIN2](https://www.cyrusone.com/data-centers/north-america/cincinnati-ohio).

## Design rainfall and basin coverage

The [NOAA Atlas 14 point query](https://hdsc.nws.noaa.gov/pfds/) returned
[design rainfall depths](atlas14-corridor-ddf.yaml) for the same city point.
The 24-hour depths range from 2.84 inches for a 2-year event to 5.59 inches
for a 100-year event. Estimating parcel runoff still requires a verified
footprint and soil group.

The [Middle Ohio–Laughery inventory](../../echo/middle-ohio-laughery-wwtp.potw.yaml)
contains 32 publicly owned treatment works. On 2026-12-30, 31 lacked an applicable
seven-day, ten-year low flow (7Q10) and one lacked a receiving water.
The screen could assess none of them. Check each permit and its receiving reach
before drawing a conclusion about dilution.

## Regenerate

```sh
uv run watermark onboard cincinnati
uv run watermark --site cincinnati basin-screen
```

The [city watershed boundaries](../../cincinnati/README.md) have a separate
point-specific regeneration command.
