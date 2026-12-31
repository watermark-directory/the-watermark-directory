"""Rebuild the reviewed tax lots cited in the site registers."""

import json
from pathlib import Path

import httpx
from shapely.geometry import Point, shape


def fetch(site: str, url: str, fields: str, owners: dict[str, str], scope: str) -> None:
    key, holder, address = fields.split(",")
    ids = ", ".join(f"'{pid}'" for pid in owners)
    where = f"{key} IN ({ids})"
    data = (
        httpx.get(
            url + "/query",
            params={"where": where, "outFields": fields, "outSR": 4326, "f": "geojson"},
            timeout=60,
        )
        .raise_for_status()
        .json()
    )
    lots = {}
    for row in data["features"]:
        p = row["properties"]
        pid = p[key]
        geom = shape(row["geometry"])
        if (
            pid in lots
            or owners[pid] != p[holder].strip()
            or geom.is_empty
            or not geom.is_valid
            or geom.geom_type not in ("Polygon", "MultiPolygon")
        ):
            raise ValueError(f"Review parcel {pid}")
        if site == "new-albany" and " ".join(p[address].split()) != "1225 BEECH RD SW":
            raise ValueError("Recheck P0134868 permit address")
        if site == "newark" and not geom.contains(Point(-82.3647, 40.0527)):
            raise ValueError("Recheck 4PE00001*PD monitoring stations 002 and 034")
        lots[pid] = {
            "type": "Feature",
            "geometry": row["geometry"],
            "properties": {
                "parcel_id": pid,
                "owner": owners[pid],
                "situs_address": p[address].strip(),
            },
        }
    if lots.keys() != owners.keys() or data.get("exceededTransferLimit"):
        raise ValueError(f"Incomplete response for {site}")
    output = {
        "type": "FeatureCollection",
        "bosc:provenance": {
            "source_url": url,
            "where": where,
            "crs": "EPSG:4326",
            "regenerate": "uv run python scripts/project_parcels.py",
            "scope": scope,
        },
        "features": [lots[k] for k in owners],
    }
    path = Path("data/reference") / site / "parcel-assemblage.geojson"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    fetch(
        "new-albany",
        "https://gis.lickingcounty.gov/server/rest/services/Auditor/Parcels/MapServer/0",
        "Parcel,OwnerName,SiteAddress",
        {
            "094-106404-00.009": "QTS NEW ALBANY I LLC",
            "094-106404-00.010": "QTS NEW ALBANY I DC2 LLC",
        },
        "QTS tax lots at the 1225 Beech Rd SW permit address.",
    )
    fetch(
        "lordstown",
        "https://webgis.co.trumbull.oh.us/gisserver/rest/services/Maps/TaxParcels/MapServer/0",
        "PARCEL_ID,OwnName,mlocStrName",
        dict.fromkeys(["45-141130", "45-025651"], "CLEAN ENERGY FUTURE LLC"),
        "Parent lots in the Village Council minutes of December 15, 2025. Plant and subdivision boundaries remain open.",
    )
    fetch(
        "newark",
        "https://gis.lickingcounty.gov/server/rest/services/Auditor/Parcels/MapServer/0",
        "Parcel,OwnerName,SiteAddress",
        {"055-158602-00.000": "CITY OF NEWARK"},
        "4PE00001*PD PDF p. 25, stations 002 and 034 (40.0527 N, 82.3647 W). No plant boundary inferred.",
    )
