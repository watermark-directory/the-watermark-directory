# Jeffersonville · Fayette hydrology

The [2024 Census Ohio Gazetteer](https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_gaz_place_39.txt)
places Jeffersonville village (3938920) at 39.653439, −83.551562. The
[USGS WBD point query](https://hydro.nationalmap.gov/arcgis/rest/services/wbd/MapServer/6/query?geometry=-83.551562,39.653439&geometryType=esriGeometryPoint&inSR=4326&outFields=name,huc12&returnGeometry=false&f=json)
returned Headwaters Sugar Creek (050600030201), in Paint Creek (05060003),
Scioto subregion 0506. The map and climate query use the village point rounded
to four decimal places. Fayette County is [39047](https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_gaz_counties_39.txt).

The [district fact sheet, p. 7](https://dam.assets.ohio.gov/image/upload/epa.ohio.gov/Portals/35/permits/doc/4PH00007.fs.pdf#page=7)
places its discharge in Headwaters Rattlesnake Creek (050600030304).
See [#2620](https://github.com/watermark-directory/the-watermark-directory/issues/2620)
for the industrial connection. Neither the plant nor its outfall is located by
the village marker.

Regenerate the NASA POWER normals with
`uv run watermark --site jeffersonville nasa-power --write`.

## Design storms

[NOAA Atlas 14 depths](atlas14-corridor-ddf.yaml) use the same point as the
[USGS boundaries](../../jeffersonville/README.md). Regenerate with `uv run watermark onboard jeffersonville`.
