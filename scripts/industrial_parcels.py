# /// script
# requires-python = ">=3.11"
# dependencies = ["pyshp>=3,<4", "pyproj>=3.6", "shapely>=2", "httpx"]
# ///
"""Regenerate two county address-to-parcel joins with uv run scripts/industrial_parcels.py."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
import shapefile
from pyproj import Transformer
from shapely.geometry import Point, mapping, shape
from shapely.ops import transform

DEFIANCE = "https://www.defiance-county.com/engineer/GIS/"
FAYETTE = (
    "https://services8.arcgis.com/CJpiu5T88EYxY793/arcgis/rest/services/Fayette_County_Ohio_GIS_"
)


def write(site, sources, address, point, polygon, fields):
    if not polygon.is_valid or not polygon.contains(point):
        raise ValueError(f"Recheck {site} address and parcel before refreshing")
    feature = {
        "type": "Feature",
        "geometry": mapping(polygon),
        "properties": {**fields, "label": address},
    }
    data = {
        "type": "FeatureCollection",
        "bosc:provenance": {
            "sources": sources,
            "crs": "EPSG:4326",
            "regenerate": "uv run scripts/industrial_parcels.py",
            "address": address,
            "address_point": [point.x, point.y],
            "scope": "Tax parcel containing the county address point. Plant extent and disturbed area remain open.",
        },
        "features": [feature],
    }
    path = Path("data/reference") / site / "parcel-assemblage.geojson"
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def defiance(client):
    # County engineer specifies Ohio North NAD83 feet on /engineer/GIS.htm.
    project = Transformer.from_crs(3734, 4326, always_xy=True).transform
    sources = [DEFIANCE + name for name in ("Addresses_ft.zip", "all.zip")]
    with TemporaryDirectory() as tmp:
        paths = []
        for url in sources:
            path = Path(tmp) / url.split("/")[-1]
            path.write_bytes(client.get(url).raise_for_status().content)
            paths.append(str(path))
        with shapefile.Reader(paths[0]) as addresses:
            (point,) = (
                shape(row.shape)
                for row in addresses.iterShapeRecords()
                if row.record.LSN == "12050 ASHWOOD RD"
            )
        with shapefile.Reader(paths[1]) as parcels:
            (parcel,) = (
                row
                for row in parcels.iterShapeRecords(bbox=point.bounds)
                if shape(row.shape).contains(point)
            )
            if parcel.record.DXF_TEXT != "C170036000401":
                raise ValueError("Reconcile the mill parcel number")
            write(
                "defiance",
                sources,
                "12050 ASHWOOD RD",
                transform(project, point),
                transform(project, shape(parcel.shape)),
                {"parcel_id": parcel.record.DXF_TEXT},
            )


def jeffersonville(client):
    sources = [FAYETTE + name + "/FeatureServer/0" for name in ("Addresses", "Tax_Parcels")]

    def query(url, fields, **params):
        response = (
            client.get(
                url + "/query",
                params={"f": "geojson", "outSR": 4326, "outFields": fields, **params},
            )
            .raise_for_status()
            .json()
        )
        (feature,) = response["features"]
        return feature

    address = query(sources[0], "LSN", where="LSN='1 INNOVATION WAY NW'")
    point = Point(address["geometry"]["coordinates"])
    parcel = query(
        sources[1],
        "Parcel_ID,Listed_Nam,Location_A,Tax_Year",
        geometry=f"{point.x},{point.y}",
        geometryType="esriGeometryPoint",
        inSR=4326,
        spatialRel="esriSpatialRelIntersects",
    )
    props = parcel["properties"]
    if props["Parcel_ID"] != "06001600001700":
        raise ValueError("Reconcile the battery plant parcel number")
    write(
        "jeffersonville",
        sources,
        address["properties"]["LSN"],
        point,
        shape(parcel["geometry"]),
        {
            "parcel_id": props["Parcel_ID"],
            "owner": props["Listed_Nam"],
            "situs_address": props["Location_A"],
            "tax_year": props["Tax_Year"],
        },
    )


if __name__ == "__main__":
    with httpx.Client(timeout=90, follow_redirects=True) as client:
        defiance(client)
        jeffersonville(client)
