"""Springfield's places domain (#1411): the CMH01 HOLDINGS LP holding, from Clark County's CAMA."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

import pytest

from watermark.config import Settings
from watermark.hsg import normalize_hsg
from watermark.hydrology.connectors import allen_gis, lima_gis
from watermark.site.gismap import campus_from_parcels
from watermark.sites import CLARK_PARCEL_SCHEMA, SITES, SPRINGFIELD_ZONING_SCHEMA
from watermark.yamlio import safe_load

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


def test_springfield_zoning_is_the_city_layer_catalog_only() -> None:
    """The City's own districts are wired (#1270): polygon-only, city limits only. The six
    township holding parcels are zoned on the county layer, which a profile's single
    ``gis_zoning`` does not reach, so the schema says so rather than implying full coverage."""
    s = SITES["springfield"]
    z = s.gis_zoning
    assert z is SPRINGFIELD_ZONING_SCHEMA
    assert z.connector == "springfield_gis" and z.reference_dir == "springfield-gis"
    assert z.parcel_field is None and z.cited_meta is None  # no parcel join
    assert z.out_fields == ("OBJECTID", "Zone")
    assert s.zoning_url == z.meta.source_url
    assert z.meta.source_url.endswith("WMAS/City_Zoning/MapServer/0")
    assert any("CITY LIMITS ONLY" in c and "FS/Zoning" in c for c in z.meta.caveats)
    assert any("2025-07-23" in c and "25-184" in c for c in z.meta.caveats)


def test_springfield_zoning_catalog_replays_and_matches_the_committed_file(
    hydro_settings: Settings,
) -> None:
    fs = hydro_settings.model_copy(update={"site": "springfield"})
    cat = lima_gis.zoning_districts(settings=fs)
    committed = safe_load(
        (REPO_ROOT / "data/reference/springfield-gis/zoning-districts.yaml").read_text()
    )
    assert [d.model_dump() for d in cat] == committed["districts"]
    assert committed["meta"]["polygon_total"] == 16268 == sum(d.polygon_count for d in cat)
    assert {d.code for d in cat} >= {"CITY I-LI", "TWP A"}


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
    # The layer returns the campus parcel twice with identical geometry; the connector drops the
    # exact repeat, so a regenerated file cannot double-count its planar area.
    assert ids.count(CAMPUS) == 1
    assert sorted(ids) == sorted(FARM | {CAMPUS})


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
    # Only the campus carries a last-sale buyer, so a buyer scan cannot vouch for the holding.
    assert {k for k, p in feats.items() if p["last_sale_buyer"]} == {CAMPUS}
    assert "returns only the campus" in caveats


def test_committed_geometry_is_one_contiguous_block_of_154_planar_acres() -> None:
    """Contiguity and area are measured from the committed polygons, not read off the caveats."""
    from pyproj import Transformer
    from shapely.geometry import shape
    from shapely.ops import transform, unary_union

    fc = json.loads(ASSEMBLAGE.read_text(encoding="utf-8"))
    to_utm = Transformer.from_crs(4326, 32617, always_xy=True).transform
    polys = {
        f["properties"]["parcel_id"]: transform(to_utm, shape(f["geometry"]))
        for f in fc["features"]
    }
    sqm_per_acre = 4046.8564224
    farm = unary_union([polys[k] for k in FARM])
    assert farm.geom_type == "Polygon"  # the six agricultural parcels are one piece
    assert polys[CAMPUS].distance(farm) == pytest.approx(0.0, abs=0.5)  # and it touches the campus
    assert unary_union(list(polys.values())).geom_type == "Polygon"
    planar = sum(p.area for p in polys.values()) / sqm_per_acre
    assert planar == pytest.approx(fc["bosc:provenance"]["total_planar_acres"], abs=0.01)
    for pid, poly in polys.items():
        feat = next(f for f in fc["features"] if f["properties"]["parcel_id"] == pid)
        assert poly.area / sqm_per_acre == pytest.approx(
            feat["properties"]["planar_acres"], abs=0.01
        )


def test_clark_pin_pattern_keeps_a_letter_suffix() -> None:
    import re

    rx = re.compile(CLARK_PARCEL_SCHEMA.deed_id_regex)
    assert rx.findall("parcel 3300700004000071.") == ["3300700004000071"]
    assert rx.findall("PIN 3050700016207034T on the roll") == ["3050700016207034T"]


def test_poi_parcel_ids_keep_the_active_sites_identity(
    hydro_settings_for: Callable[[str], Settings],
) -> None:
    """A verbatim-id site's PIN is not stripped to digits before the POI lookup/merge (#1411)."""
    from watermark.poi.resolve import resolve_value

    spr = hydro_settings_for("springfield")
    assert (
        allen_gis.normalize_site_parcel_id("3050700016207034T", settings=spr) == "3050700016207034T"
    )
    # Lima's rule is dashless, so its keys are what they were before the site-aware normalizer.
    lima = hydro_settings_for("lima")
    assert (
        allen_gis.normalize_site_parcel_id("36-0100-03-002.000", settings=lima) == "36010003002000"
    )
    r = resolve_value("parcel-id", CAMPUS, settings=spr)
    assert r.parcel_no == CAMPUS and r.confidence == "high"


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
    counts = {d.hsg: d.points for d in survey.distribution}
    assert counts == {"B": 14, "B/D": 8, "C/D": 6, "C": 3}
    fractions = {d.hsg: d.fraction for d in survey.distribution}
    assert fractions == pytest.approx(
        {"B": 0.452, "B/D": 0.258, "C/D": 0.194, "C": 0.097}, abs=0.001
    )
    # The cited qualification, recomputed: drained B + B/D = 22 (71%); undrained B 14 vs D 14.
    drained_b = counts["B"] + counts["B/D"]
    assert drained_b == 22 and round(100 * drained_b / survey.n_points) == 71
    undrained_b = counts["B"]
    undrained_d = counts["B/D"] + counts["C/D"]
    assert undrained_b == undrained_d == 14
    for cited in ("45%", "26%", "19%", "10%", "71%", "B 14 / D 14"):
        assert cited in s.hsg_citation


def test_a_quoted_parcel_id_cannot_widen_the_query(
    hydro_settings_for: Callable[[str], Settings], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A verbatim-id site passes the caller's string through, so the literal is escaped."""
    seen: list[str] = []

    def capture(where: str, **_: object) -> list[allen_gis.Parcel]:
        seen.append(where)
        return []

    monkeypatch.setattr(allen_gis, "query_parcels", capture)
    spr = hydro_settings_for("springfield")
    assert allen_gis.fetch_parcel("x' OR '1'='1", settings=spr) is None
    assert seen == ["PIN='x'' OR ''1''=''1'"]


def test_discover_finds_clark_pins_under_springfield(
    tmp_path: Path, hydro_settings_for: Callable[[str], Settings]
) -> None:
    from watermark.poi.discover import discover_candidates

    (tmp_path / "note.md").write_text(
        f"The campus is parcel {CAMPUS}; a suffixed PIN reads 3050700016207034T.", encoding="utf-8"
    )
    cands = discover_candidates(
        roots=[tmp_path], settings=hydro_settings_for("springfield"), names=False
    )
    found = {c.normalized for c in cands if c.kind == "parcel-id"}
    assert found == {CAMPUS, "3050700016207034T"}
