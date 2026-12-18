"""Sandusky's places domain (#1375): the Aligned NEO-01 parcel, from Erie County's own CAMA layer."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

import pytest

from watermark.config import Settings
from watermark.hsg import normalize_hsg
from watermark.hydrology.connectors import allen_gis
from watermark.site.gismap import campus_from_parcels
from watermark.sites import ERIE_PARCEL_SCHEMA, SITES

REPO_ROOT = Path(__file__).resolve().parents[1]
ASSEMBLAGE = REPO_ROOT / "data" / "reference" / "sandusky" / "parcel-assemblage.geojson"
OWNER = "ALIGNED DATA CENTERS NEO PROPCO LLC"


def test_sandusky_parcel_schema_is_erie_county_cama_not_ogrip() -> None:
    """The OGRIP statewide view is owner-redacted and its Erie slice predates the 2023 transfer,
    so it could never name Aligned. The county's own layer replaces it, unscoped."""
    s = SITES["sandusky"]
    assert s.gis_parcel is ERIE_PARCEL_SCHEMA
    assert s.gis_parcel.connector == "erie_gis" and s.gis_parcel.reference_dir == "sandusky-gis"
    assert s.gis_parcel.owner_field == "Owner_Contact_Name"  # owner search is available
    assert s.gis_parcel.query_scope == ""  # single-county layer
    assert "arcgis.eriecounty.oh.gov" in s.parcels_url
    assert "OhioStatewidePacels" not in s.parcels_url


def test_erie_parcel_replays_from_fixture(hydro_settings: Settings) -> None:
    fs = hydro_settings.model_copy(update={"site": "sandusky"})
    p = allen_gis.fetch_parcel("32-01325.000", settings=fs)  # dashed auditor form -> dashless id
    assert p is not None
    assert p.parcel_no == "3201325000"
    assert p.owner == OWNER and p.deeded_owner == OWNER
    assert p.owner_address == "2800 SUMMIT AVE PLANO TX 75074-7444"
    assert p.acres == pytest.approx(128.6567)
    assert p.land_use_code == 741  # "741-COUNTY TAX INCREMENT FINANCING (5709.78)"
    assert p.tax_district == "32-PERKINS TOWNSHIP - PERKINS LSD"
    # The roll's LAST-SALE fields describe a 2008 conveyance, not the KBI -> Aligned transfer.
    assert p.last_sale_date == "2008-08-13" and p.last_sale_amount == 25500000
    assert p.market_total_value is None  # no total column; never summed


def test_owner_scan_returns_the_one_aligned_parcel(hydro_settings: Settings) -> None:
    fs = hydro_settings.model_copy(update={"site": "sandusky"})
    fc = allen_gis.parcels_geojson_by_owner("ALIGNED DATA CENTERS", settings=fs)
    assert [f["properties"]["parcel_id"] for f in fc["features"]] == ["3201325000"]
    assert fc["features"][0]["geometry"]["type"] == "Polygon"


def test_committed_holding_reproduces_129_acres_and_flags_the_sale() -> None:
    fc = json.loads(ASSEMBLAGE.read_text(encoding="utf-8"))
    assert len(fc["features"]) == 1
    props = fc["features"][0]["properties"]
    assert props["owner"] == OWNER and props["deeded_owner"] == OWNER
    assert props["acres"] == 128.6567
    prov = fc["bosc:provenance"]
    assert prov["owner_of_record"] == OWNER and prov["parcel_ids"] == ["32-01325.000"]
    assert round(prov["total_cama_acres"]) == 129 and round(prov["total_planar_acres"]) == 130
    # transfer_date is the roll's 2008 last sale; the provenance must keep saying so.
    assert props["transfer_date"] == "2008-08-13"
    assert any("do NOT describe the" in c and "[open]" in c for c in prov["caveats"])


def test_places_domain_reads_the_committed_geometry(
    hydro_settings_for: Callable[[str], Settings],
) -> None:
    from watermark.site.readiness import PLACES_GEOMETRY_FEED, _places_state

    campus = campus_from_parcels(hydro_settings_for("sandusky"))
    assert campus is not None and len(campus.features) == 1
    assert _places_state({PLACES_GEOMETRY_FEED: len(campus.features)}) == "live"


def test_sandusky_hsg_is_ssurgo_dual_recorded_verbatim() -> None:
    s = SITES["sandusky"]
    assert s.dominant_hsg == "C/D"
    assert normalize_hsg(s.dominant_hsg) != normalize_hsg("C")  # not the old flat inference
    assert "SSURGO" in s.hsg_citation and "Udorthents" in s.hsg_citation
    assert "10 carry a rated" in s.hsg_citation  # the thin rated sample is stated, not hidden
