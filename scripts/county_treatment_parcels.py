"""Reproduce address matches for county layers outside the statewide parcel view."""

import json
from pathlib import Path

import httpx
from shapely.geometry import mapping, shape
from shapely.ops import unary_union

# Site, layer, ID / owner / situs fields, reviewed identifier and expected owner.
LOTS = [
    (
        "johnstown",
        "https://gis.lickingcounty.gov/server/rest/services/Auditor/Parcels/MapServer/0",
        "Parcel,OwnerName,SiteAddress",
        "053-177548-00.000",
        "VILLAGE OF JOHNSTOWN",
    ),
    (
        "akron",
        "https://services3.arcgis.com/3Ukh5HzAdI6WZ3KP/arcgis/rest/services/TaxParcels_Viewer/FeatureServer/0",
        "PARCELID,OWNERNME1,SITEADDRESS",
        "7000003",
        "CITY OF AKRON OHIO",
    ),
    (
        "cleveland",
        "https://gis.cuyahogacounty.gov/server/rest/services/CCFO/Parcel_Fabric_Taxparcels/FeatureServer/0",
        "parcel_id,parcel_owner,par_addr_all",
        "52214001",
        "CLEVE REGIONAL SEWER DIST",
    ),
    (
        "lancaster",
        "https://services2.arcgis.com/L7YSCDUQyC7Biss6/ArcGIS/rest/services/ParcelBoundaries/FeatureServer/0",
        "PARID,OWN1,PADDR1",
        "0535811000",
        "CITY OF LANCASTER",
    ),
    (
        "zanesville",
        "https://services5.arcgis.com/N1ybEAKiuuUIL8Mz/arcgis/rest/services/Parcel/FeatureServer/0",
        "ParcelNumb,ListedName,LocationAd",
        "81-21-01-05-000",
        "CITY OF ZANESVILLE",
    ),
]


def fetch(site: str, url: str, fields: str, pid: str, owner: str) -> None:
    key, holder, address = fields.split(",")
    where = f"{key}='{pid}'"
    result = (
        httpx.get(
            url + "/query",
            params={"where": where, "outFields": fields, "outSR": 4326, "f": "geojson"},
            timeout=60,
        )
        .raise_for_status()
        .json()
    )
    rows = result["features"]
    if not rows or result.get("exceededTransferLimit"):
        raise ValueError(f"Incomplete county response for {site}")
    addresses = set()
    for row in rows:
        p = row["properties"]
        if p[key] != pid or p[holder] != owner:
            raise ValueError(f"Review the {site} parcel and owner")
        addresses.add(" ".join(p[address].split()))
    (situs,) = addresses
    # Summit returns overlapping parts under the same parcel number.
    lot = unary_union([shape(row["geometry"]) for row in rows])
    if lot.is_empty or not lot.is_valid or lot.geom_type not in ("MultiPolygon", "Polygon"):
        raise ValueError(site)
    data = {
        "type": "FeatureCollection",
        "bosc:provenance": {
            "source_url": url,
            "where": where,
            "source_features": len(rows),
            "crs": "EPSG:4326",
            "regenerate": "uv run python scripts/county_treatment_parcels.py",
            "scope": "Union of records for one tax parcel. No plant area inferred.",
        },
        "features": [
            {
                "type": "Feature",
                "geometry": mapping(lot),
                "properties": {"parcel_id": pid, "owner": owner, "situs_address": situs},
            }
        ],
    }
    path = Path("data/reference") / site / "parcel-assemblage.geojson"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    for spec in LOTS:
        fetch(*spec)
