"""Facility locations must resolve against that site's own records."""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from watermark.config import Settings
from watermark.site.facility import build_facility_feed
from watermark.sites._model import FacilityBoundary, ProjectPoint


def test_citations_and_valid_geography_required() -> None:
    with pytest.raises(ValidationError):
        ProjectPoint(latitude=41, longitude=-84, citation=" ")
    with pytest.raises(ValidationError):
        ProjectPoint(latitude=91, longitude=-84, citation="source")
    with pytest.raises(ValidationError):
        FacilityBoundary(basis="holding", identifiers=("",), citation="source")


def test_points_match_their_instruments() -> None:
    sources = {
        "fort-wayne": ["extracted/idem/fort-wayne/wqc001454.idem.yaml"],
        "sidney": [
            "extracted/oepa/sidney/1GC10596.noi.npdes.yaml",
            "extracted/oepa/sidney/DSW401251911W.epa.yaml",
        ],
        "van-wert": ["extracted/oepa/van-wert/2GC08872.noi.npdes.yaml"],
        "portsmouth": [
            "extracted/permits/dazzler-permits/4081910.epa.yaml",
            "extracted/permits/dazzler-permits/4081903.epa.yaml",
        ],
    }
    for slug, paths in sources.items():
        settings = Settings(site=slug)
        rows = build_facility_feed(settings)
        assert rows
        for point, path in zip(rows[0].project_points, paths, strict=True):
            record = (settings.data_dir / path).read_text()
            assert str(point.latitude) in record and str(point.longitude) in record
            assert point.citation.startswith("[verified]")


def test_buck_canyon_points_preserve_instrument_attribution() -> None:
    """Replay the two separately catalogued transcriptions without reading source documents."""
    fixture = Path(__file__).parent / "fixtures/gis/buck-canyon-points.json"
    rows = build_facility_feed(Settings(site="west-union"))
    assert rows
    points = rows[0].project_points
    for record in json.loads(fixture.read_text()):
        (point,) = [p for p in points if record["instrument"] in p.citation]
        assert point.citation.startswith("[verified]")
        assert (point.latitude, point.longitude) == (record["latitude"], record["longitude"])
    assert len(points) == 2


def test_no_boundary_inheritance_between_facilities() -> None:
    west = build_facility_feed(Settings(site="west-union"))
    assert west and west[0].map_boundary
    assert west[0].map_boundary.identifiers == ("1830000079000",)
    assert all(not f.project_points and not f.map_boundary for f in west[1:3])
    assert west[3].project_points and not west[3].map_boundary
    wilmington = build_facility_feed(Settings(site="wilmington"))
    assert wilmington
    campus, corridor, plant = (f.map_boundary for f in wilmington)
    assert plant is None
    assert campus and corridor
    assert campus.basis == "holding" and corridor.basis == "rezoning"
    assert set(campus.identifiers).isdisjoint(corridor.identifiers)
    mill = build_facility_feed(Settings(site="defiance"))
    assert mill and mill[0].map_boundary
    assert mill[0].map_boundary.identifiers == ("C170036000401",)
    assert not mill[0].project_points  # the permit's point is the outfall


def test_campus_filing_points_resolve_to_the_recorded_holdings() -> None:
    from shapely.geometry import Point, shape

    from watermark.yamlio import safe_load

    data = Settings().data_dir
    manifest = safe_load((data / "research/campus-filings-2026-12-31/manifest.yaml").read_text())
    for slug in ("bowling-green", "troy-piqua", "urbana"):
        rows = build_facility_feed(Settings(site=slug))
        assert rows and rows[0].map_boundary
        (point,) = rows[0].project_points
        record = manifest["sites"][slug]["point"]
        assert (point.longitude, point.latitude) == (record["longitude"], record["latitude"])
        assert str(record["document"]) in point.citation
        assert record["parcel"] in rows[0].map_boundary.identifiers
        geo = json.loads((data / f"reference/{slug}/parcel-assemblage.geojson").read_text())
        assert any(
            f["properties"]["parcel_id"] == record["parcel"]
            and shape(f["geometry"]).contains(Point(point.longitude, point.latitude))
            for f in geo["features"]
        ), slug
