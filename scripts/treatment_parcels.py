"""Fetch selected municipal tax parcels from the Ohio statewide public view.

Run with uv run python scripts/treatment_parcels.py [site ...]. IDs identify
the reviewed public lots, not every holding of the permittee.
"""

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import httpx
from shapely.geometry import shape

URL = "https://services2.arcgis.com/MlJ0G8iWUyC7jAmu/arcgis/rest/services/OhioStatewidePacels_full_view/FeatureServer/0"
PARCELS = {
    "piketon": ("Pike", ["210000196000", "210050020000"]),
    "shalersville": ("Portage", ["33-095-00-00-017-000"]),
    "canton": ("Stark", ["1380089", "10007278", "1380085", "1380086"]),
    "youngstown": ("Mahoning", ["53-031-0-175.00-0"]),
    "mansfield": ("Richland", ["028-90-500-84-000"]),
    "fort-recovery": ("Mercer", ["1020276002"]),
    "ashville": ("Pickaway", ["D13-0-010-00-072-00"]),
    "bryan": ("Williams", ["063-210-02-034.000"]),
    "bucyrus": (
        "Crawford",
        [
            "080050016000",
            "080050050000",
            "080016197002",
            "080050015000",
            "080050014000",
            "080050017000",
        ],
    ),
    "chillicothe": ("Ross", ["305652026600"]),
    "cincinnati": ("Hamilton", ["1480010000190"]),
    "columbus": ("Franklin", ["010-095230"]),
    "coshocton": ("Coshocton", ["0351530000900"]),
    "fremont": ("Sandusky", ["346000002410"]),
    "greenville": ("Darke", ["F27221236040312600"]),
    "hamilton-middletown": ("Butler", ["C1710018000053"]),
    "tiffin": ("Seneca", ["Q53025370100000"]),
    "violet-township": ("Fairfield", ["0360820500"]),
    "wapakoneta": ("Auglaize", ["B0707601500"]),
    "xenia": ("Greene", ["M36000100150003000"]),
}


def fetch(site: str, client: httpx.Client) -> None:
    county, ids = PARCELS[site]
    quoted = ", ".join(f"'{pid}'" for pid in ids)
    where = f"County='{county}' AND LocalParcelID IN ({quoted})"
    response = (
        client.get(
            URL + "/query",
            params={
                "where": where,
                "outFields": "LocalParcelID,SitusAddressAll,StateLUC,CurrentTo,MailAddressAll",
                "outSR": 4326,
                "f": "geojson",
            },
        )
        .raise_for_status()
        .json()
    )
    if response.get("exceededTransferLimit"):
        raise ValueError(f"{site}: incomplete result")
    features = []
    for row in response["features"]:
        props = row["properties"]
        pid = props["LocalParcelID"]
        land_use = props["StateLUC"]
        geometry = row["geometry"]
        poly = shape(geometry)
        # The replacement lot carries a custom exemption. Verify the mailing
        # name as well as the class for both lots in the state assessment.
        public = land_use.startswith(("640:", "620:"))
        if site == "piketon":
            category, name = {
                "210000196000": ("620:", "PIKETON VILLAGE CORP."),
                "210050020000": ("699:", "VILLAGE OF PIKETON | VILLAGE OF PIKETON"),
            }[pid]
            public = land_use.startswith(category) and props["MailAddressAll"].strip() == name
        if (
            not public
            or poly.is_empty
            or not poly.is_valid
            or poly.geom_type not in ("Polygon", "MultiPolygon")
        ):
            raise ValueError(f"{site}: review parcel {pid}")
        features.append(
            {
                "type": "Feature",
                "geometry": geometry,
                "properties": {
                    "parcel_id": pid,
                    "situs_address": " ".join(props["SitusAddressAll"].split()),
                    "land_use": land_use,
                    "current_to": datetime.fromtimestamp(props["CurrentTo"] / 1000, UTC)
                    .date()
                    .isoformat(),
                },
            }
        )
    if {f["properties"]["parcel_id"] for f in features} != set(ids):
        raise ValueError(f"{site}: review parcel set")
    data = {
        "type": "FeatureCollection",
        "bosc:provenance": {
            "source": "OGRIP Ohio Statewide Parcels Public View",
            "source_url": URL,
            "where": where,
            "crs": "EPSG:4326",
            "regenerate": f"uv run python scripts/treatment_parcels.py {site}",
            "scope": "Historic public tax lots. See docs/treatment-works.md for permit evidence and address limitations.",
        },
        "features": sorted(features, key=lambda f: json.dumps(f, sort_keys=True)),
    }
    file = "treatment-parcels.geojson" if site == "mansfield" else "parcel-assemblage.geojson"
    path = Path("data/reference") / site / file
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    with httpx.Client(timeout=90) as client:
        for slug in sys.argv[1:] or list(PARCELS):
            fetch(slug, client)
