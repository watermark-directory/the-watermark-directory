"""Guard the site-specific address joins, including the operator/landowner distinction."""

import json

import pytest
from shapely.geometry import Point, shape

from watermark.config import Settings
from watermark.sites import get_profile


@pytest.mark.parametrize(
    ("site", "parcel", "address", "owner"),
    [
        ("defiance", "C170036000401", "12050 ASHWOOD RD", None),
        (
            "jeffersonville",
            "06001600001700",
            "1 INNOVATION WAY NW",
            "HONDA DEVELOPMENT & MANUFACTURING OF AMERICA LLC",
        ),
    ],
)
def test_county_address_inside_industrial_parcel(
    site: str, parcel: str, address: str, owner: str | None
) -> None:
    profile = get_profile(site)
    path = Settings(site=site).data_dir / profile.parcels_relpath
    collection = json.loads(path.read_text())
    source = collection["bosc:provenance"]
    assert source["address"] == address
    (feature,) = collection["features"]
    assert feature["properties"]["parcel_id"] == parcel
    assert feature["properties"].get("owner") == owner
    polygon = shape(feature["geometry"])
    assert polygon.is_valid and polygon.contains(Point(source["address_point"]))
    assert profile.facility and profile.facility.operator != owner
