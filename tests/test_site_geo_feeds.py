"""The geo feeds assembled outside gis-findings: WBD watershed + imagery AOIs (#61).

Unit-level checks of the exporters (the full-bundle integrity is in
``tests/test_site_bundle.py``). Hermetic: reads committed reference data + the POI store.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from shapely.geometry import Point, shape

from watermark.config import Settings
from watermark.site import gismap
from watermark.sites import SITES

REPO_ROOT = Path(__file__).resolve().parents[1]


def _settings() -> Settings:
    return Settings(data_dir=REPO_ROOT / "data")


def test_export_watershed_geo_is_coarse_to_fine() -> None:
    fc = gismap.export_watershed_geo(_settings())
    assert fc is not None
    assert fc.feed == "watershed"
    levels = [(f.properties.model_extra or {}).get("level") for f in fc.features]
    assert levels == sorted(levels), "features must run coarsest → finest (finer draws on top)"
    names = {(f.properties.model_extra or {}).get("name") for f in fc.features}
    assert names == {"Pike Run", "Middle Ottawa River"}
    for f in fc.features:
        assert f.properties.layer == "watershed"
        assert f.properties.role == "area"
        assert f.properties.color
        assert f.geometry["type"] in ("Polygon", "MultiPolygon")
    assert fc.meta["crs"].startswith("WGS84")
    assert fc.meta["levels"] == [10, 12]


def test_cincinnati_watershed_frames_the_city_point() -> None:
    fc = gismap.export_watershed_geo(Settings(data_dir=REPO_ROOT / "data", site="cincinnati"))
    assert fc is not None
    assert "campus" not in fc.meta["subject"].lower()
    assert [(f.properties.model_extra or {})["huc"] for f in fc.features] == [
        "0509020301",
        "050902030105",
    ]


def test_lebanon_watershed_uses_the_city_point() -> None:
    fc = gismap.export_watershed_geo(Settings(site="lebanon", data_dir=REPO_ROOT / "data"))
    assert fc is not None
    assert [(f.properties.model_extra or {}).get("huc") for f in fc.features] == [
        "0509020208",
        "050902020803",
    ]
    assert "campus" not in fc.meta["subject"].lower()


def test_export_imagery_geo_has_aoi_and_wayback_ladder() -> None:
    fc = gismap.export_imagery_geo(_settings())
    assert fc is not None
    assert fc.feed == "imagery"
    assert fc.features, "expected at least one tracked AOI footprint"
    aoi = fc.features[0]
    assert aoi.properties.layer == "imagery"
    assert aoi.properties.role == "area"
    assert aoi.geometry["type"] == "Polygon"
    # A footprint ring is closed (first == last vertex).
    ring = aoi.geometry["coordinates"][0]
    assert ring[0] == ring[-1]

    wayback = fc.meta["wayback"]
    assert wayback["releases"], "the dated Wayback ladder must be present for the slider"
    assert all("date" in r and "release" in r for r in wayback["releases"])
    assert "{release}" in wayback["tile_url_template"]


@pytest.mark.parametrize(
    ("slug", "watershed", "subwatershed"),
    [
        ("bucyrus", "0410001104", "041000110403"),
        ("logan", "0503020406", "050302040605"),
        ("newark", "0504000602", "050400060205"),
        ("zanesville", "0504000403", "050400040305"),
        ("violet-township", "0506000117", "050600011704"),
        ("johnstown", "0504000603", "050400060301"),
        ("chillicothe", "0506000205", "050600020503"),
        ("jeffersonville", "0506000302", "050600030201"),
    ],
)
def test_watershed_boundaries_cover_community_point(
    slug: str, watershed: str, subwatershed: str
) -> None:
    profile = SITES[slug]
    point = Point(profile.nasa_power_lon, profile.nasa_power_lat)
    fc = gismap.export_watershed_geo(Settings(site=slug, data_dir=REPO_ROOT / "data"))
    assert fc is not None
    assert [(f.properties.model_extra or {})["huc"] for f in fc.features] == [
        watershed,
        subwatershed,
    ]
    for feature in fc.features:
        assert shape(feature.model_dump(mode="json")["geometry"]).covers(point)
