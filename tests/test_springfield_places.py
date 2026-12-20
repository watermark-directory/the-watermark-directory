"""Springfield's places domain (#1411): the CMH01 HOLDINGS LP holding, from Clark County's CAMA."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

import pytest

from watermark.config import Settings
from watermark.hsg import normalize_hsg
from watermark.hydrology.connectors import allen_gis
from watermark.site.gismap import campus_from_parcels
from watermark.sites import CLARK_PARCEL_SCHEMA, SITES

REPO_ROOT = Path(__file__).resolve().parents[1]
ASSEMBLAGE = REPO_ROOT / "data" / "reference" / "springfield" / "parcel-assemblage.geojson"
OWNER = "CMH01 HOLDINGS LP"
CAMPUS = "3300700004000071"
FARM = {
    "3000700010102008",
    "3000700010200001",
    "3000700010300002",
    "3000700010400001",
    "3000700010400002",
    "3000700010400013",
}


def test_springfield_parcel_schema_is_clark_county_cama() -> None:
    s = SITES["springfield"]
    assert s.gis_parcel is CLARK_PARCEL_SCHEMA
    assert s.gis_parcel.connector == "clark_gis" and s.gis_parcel.reference_dir == "springfield-gis"
    assert s.gis_parcel.owner_field == "PPOwner"  # owner search is available
    assert s.gis_parcel.query_scope == ""  # single-county layer
    assert s.gis_parcel.id_normalize == "verbatim"  # a trailing-letter PIN must not collapse
    assert "VYdZ1CPI3COqRVej" in s.parcels_url and s.parcels_url.endswith("/FeatureServer/0")


def test_clark_parcel_replays_from_fixture(hydro_settings: Settings) -> None:
    fs = hydro_settings.model_copy(update={"site": "springfield"})
    p = allen_gis.fetch_parcel(CAMPUS, settings=fs)
    assert p is not None
    assert p.parcel_no == CAMPUS
    assert p.owner == OWNER
    assert p.situs_address == "601 BENJAMIN DR SPRINGFIELD OH 45502"
    assert p.land_use_code == 399 and p.tax_district == "330"
    # The City parcel's CAMA acreage is "not carried" — the layer says 0, and the decode keeps it.
    assert p.acres == 0.0
    assert p.last_sale_date == "2024-06-06" and p.last_sale_amount == 3400000
    assert p.market_total_value == 3363500
    assert p.cauv_value is None  # PPHasCAUV is a flag, never mapped as a value


def test_owner_scan_returns_seven_distinct_parcels(hydro_settings: Settings) -> None:
    fs = hydro_settings.model_copy(update={"site": "springfield"})
    fc = allen_gis.parcels_geojson_by_owner("CMH01 HOLDINGS", settings=fs)
    ids = [f["properties"]["parcel_id"] for f in fc["features"]]
    # The layer returns the campus parcel twice; the committed file de-duplicates it.
    assert ids.count(CAMPUS) == 2
    assert set(ids) == FARM | {CAMPUS}


def test_committed_holding_is_contiguous_and_keeps_the_gaps_open() -> None:
    fc = json.loads(ASSEMBLAGE.read_text(encoding="utf-8"))
    feats = {f["properties"]["parcel_id"]: f["properties"] for f in fc["features"]}
    assert set(feats) == FARM | {CAMPUS} and len(fc["features"]) == 7
    assert {p["owner"] for p in feats.values()} == {OWNER}
    # The campus acreage is planar only: a CAMA 0 never enters a sum.
    assert feats[CAMPUS]["acres"] is None and feats[CAMPUS]["cama_acres_reported"] == 0
    assert all(feats[k]["has_cauv"] for k in FARM) and not feats[CAMPUS]["has_cauv"]
    prov = fc["bosc:provenance"]
    assert prov["owner_of_record"] == OWNER and prov["distinct_parcels"] == 7
    assert prov["total_cama_acres_farm"] == pytest.approx(115.65)
    assert round(prov["total_planar_acres"]) == 154
    caveats = " ".join(prov["caveats"])
    assert "contiguous" in caveats and "use is [open]" in caveats
    assert "NO last-sale record" in caveats and "CMH01 Holdings Inc." in caveats


def test_places_domain_reads_the_committed_geometry(
    hydro_settings_for: Callable[[str], Settings],
) -> None:
    from watermark.site.readiness import PLACES_GEOMETRY_FEED, _places_state

    campus = campus_from_parcels(hydro_settings_for("springfield"))
    assert campus is not None and len(campus.features) == 7
    assert _places_state({PLACES_GEOMETRY_FEED: len(campus.features)}) == "live"


def test_springfield_hsg_is_ssurgo_with_the_undrained_tie_stated(
    hydro_settings_for: Callable[[str], Settings],
) -> None:
    from watermark.hydrology.connectors import ssurgo

    s = SITES["springfield"]
    assert normalize_hsg(s.dominant_hsg) == normalize_hsg("B")
    assert "SSURGO" in s.hsg_citation and "tie" in s.hsg_citation
    survey = ssurgo.dominant_hsg(ASSEMBLAGE, grid_n=8, settings=hydro_settings_for("springfield"))
    assert survey.dominant_hsg == "B" and survey.n_points == 31
