"""Terrain + AERMOD wiring fixes from the #2095 air review (AQ-18, AQ-19, AQ-20, AQ-24).

Hermetic: committed profiles, parcel geometry, the NAAQS table and the NED fixture DEM; the
AERMOD "binary" is a throwaway shell script that writes a canned ``aermod.out``. No network.
"""

from __future__ import annotations

import stat
from pathlib import Path

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin

from watermark.air.aermod import dispersion as d
from watermark.air.aermod import engine
from watermark.air.aermod.screening import build_screening_deck
from watermark.air.connectors import aermap, ned
from watermark.air.domain import air_domain_center
from watermark.config import Settings

REPO_ROOT = Path(__file__).resolve().parents[1]


def _settings(site: str = "lima") -> Settings:
    return Settings(
        data_dir=REPO_ROOT / "data",
        site=site,
        econ_offline=True,
        econ_fixtures_dir=REPO_ROOT / "tests" / "fixtures" / "economics",
        air_offline=True,
        air_fixtures_dir=REPO_ROOT / "tests" / "fixtures" / "air",
    )


# --- AQ-24: trust AERMOD's message summary ------------------------------------------------

_SUMMARY = """ *** Message Summary : AERMOD Model Execution ***

 --------- Summary of Total Messages --------

 A Total of          {fatal} Fatal Error Message(s)
 A Total of          {warn} Warning Message(s)
 A Total of        123 Informational Message(s)
"""

_PLOT = """* AERMOD ( 24142):  test
*         X             Y      AVERAGE CONC    ZELEV    ZHILL    ZFLAG    AVE     GRP       NUM HRS   NET ID
* ____________  ____________  ____________   ______   ______   ______  ______  ________  ________  ________
      0.00000       0.00000       1.50000      0.00      0.00      0.00  ANNUAL  ALL       00008760  GRID1
    100.00000       0.00000       2.25000      0.00      0.00      0.00  ANNUAL  ALL       00008760  GRID1
"""


def _fake_aermod(tmp_path: Path, out_text: str | None, *, exit_code: int = 0) -> Path:
    """A script standing in for the binary: writes ``aermod.out`` (if given) + a plotfile."""
    (tmp_path / "canned.out").write_text(out_text or "", encoding="utf-8")
    (tmp_path / "canned.plt").write_text(_PLOT, encoding="utf-8")
    copy_out = f"cp '{tmp_path / 'canned.out'}' aermod.out\n" if out_text is not None else ""
    script = tmp_path / "aermod"
    script.write_text(
        f"#!/bin/sh\n{copy_out}cp '{tmp_path / 'canned.plt'}' annual.plt\nexit {exit_code}\n",
        encoding="utf-8",
    )
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    return script


def _run(monkeypatch: pytest.MonkeyPatch, binary: Path) -> engine.AermodResult:
    monkeypatch.setattr(engine, "aermod_bin", lambda *_a, **_k: binary)
    monkeypatch.setattr(engine, "engine_version", lambda *_a, **_k: "test")
    return engine.run(
        "CO STARTING\nCO FINISHED\n",
        met_files={},
        plotfiles={"ANNUAL": "annual.plt"},
        pollutant="NOx",
        settings=_settings(),
    )


def test_parse_message_summary() -> None:
    assert engine.parse_message_summary(_SUMMARY.format(fatal=2, warn=7)) == (2, 7)
    assert engine.parse_message_summary("no summary here") is None


def test_a_fatal_error_is_a_failed_run_despite_exit_zero(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    res = _run(monkeypatch, _fake_aermod(tmp_path, _SUMMARY.format(fatal=1, warn=0)))
    assert res.available is True
    assert res.fatal_errors == 1
    assert res.receptors == () and res.max_conc == {}  # the plotfile is NOT trusted
    assert "fatal" in res.note


def test_a_missing_message_summary_is_unconfirmed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    res = _run(monkeypatch, _fake_aermod(tmp_path, None))
    assert res.max_conc == {}
    assert res.fatal_errors is None
    assert "no message summary" in res.note


def test_a_clean_summary_parses_the_plotfile_and_reports_warnings(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    res = _run(monkeypatch, _fake_aermod(tmp_path, _SUMMARY.format(fatal=0, warn=3)))
    assert res.fatal_errors == 0 and res.warnings == 3
    assert res.max_conc == {"ANNUAL": pytest.approx(2.25)}
    assert "3 warning" in res.note


def test_warnings_survive_a_run_with_no_receptors(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    binary = _fake_aermod(tmp_path, _SUMMARY.format(fatal=0, warn=2))
    (tmp_path / "canned.plt").write_text("* header only\n", encoding="utf-8")
    res = _run(monkeypatch, binary)
    assert res.receptors == ()
    assert "no plotfile receptors" in res.note and "2 warning" in res.note


def test_naaqs_periods_come_from_the_reference_table() -> None:
    s = _settings()
    assert d.naaqs_periods("NOx", settings=s) == ("1", "ANNUAL")
    assert d.naaqs_periods("CO", settings=s) == ("1", "8")
    assert d.naaqs_periods("PM10", settings=s) == ("24",)
    assert d.naaqs_periods("VOC", settings=s) == ()


def test_default_periods_screen_pm10_at_its_own_standard() -> None:
    # The old ("1", "ANNUAL") default had no PM10 row at all — two "no comparison" screens.
    res = d.run_dispersion(pollutant="PM10", settings=_settings())
    assert res is not None
    assert res.averaging_periods == ["24"]


def test_a_request_with_no_standard_is_refused_not_cleared() -> None:
    with pytest.raises(ValueError, match="no NAAQS"):
        d.run_dispersion(pollutant="PM10", averaging_periods=("1", "ANNUAL"), settings=_settings())
    with pytest.raises(ValueError, match="no NAAQS"):
        d.run_dispersion(pollutant="VOC", settings=_settings())


def test_an_unscreenable_period_is_named_in_the_caveats() -> None:
    res = d.run_dispersion(pollutant="NOx", averaging_periods=("1", "24"), settings=_settings())
    assert res is not None
    assert any("['24']" in c and "NOT screened" in c for c in res.caveats)


# --- AQ-18: PROFBASE is the met station's, not a stack base -------------------------------


def test_profbase_comes_from_the_met_station_elevation() -> None:
    built = build_screening_deck(pollutant="NOx", profile_base_elev_m=263.0, settings=_settings())
    assert built is not None
    inp, _ = built
    assert "ME PROFBASE  263 METERS" in inp
    assert "PROFBASE placeholder" not in inp


def test_an_unwired_met_station_gets_a_labelled_placeholder(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Both fleet sites now commit a station record (AQ-16); simulate a site that has none.
    from watermark.air.aermod import screening

    monkeypatch.setattr(screening, "load_met_station_record", lambda *_a, **_k: None)
    built = build_screening_deck(pollutant="NOx", settings=_settings())
    assert built is not None
    inp, _ = built
    me = inp[inp.index("ME STARTING") : inp.index("ME FINISHED")]
    assert "** PROFBASE placeholder" in me
    assert "ME PROFBASE  0 METERS" in me
    res = d.run_dispersion(pollutant="NOx", settings=_settings())
    assert res is not None
    assert any("PROFBASE" in c and "placeholder" in c for c in res.caveats)


# --- AQ-20: the air domain is anchored on the facility -----------------------------------


@pytest.mark.parametrize(
    ("site", "lat", "lon"),
    [("lima", 40.7965, -84.1230), ("fort-wayne", 41.0293, -85.0478)],
)
def test_air_domain_centres_on_the_facility_parcels(site: str, lat: float, lon: float) -> None:
    s = _settings(site)
    c = air_domain_center(s)
    assert c.basis == "facility_parcels" and c.source == "derived"
    assert (c.lat, c.lon) == (pytest.approx(lat, abs=1e-3), pytest.approx(lon, abs=1e-3))
    # ...and is not the hydrology loop centroid it used to inherit.
    assert (c.lat, c.lon) != (pytest.approx(s.nasa_power_lat), pytest.approx(s.nasa_power_lon))


def test_a_site_without_a_campus_substitutes_the_loop_centroid_and_says_so() -> None:
    s = _settings("xenia")
    c = air_domain_center(s)
    assert c.basis == "loop_centroid" and c.source == "assumption"
    assert (c.lat, c.lon) == (s.nasa_power_lat, s.nasa_power_lon)
    assert "SUBSTITUTED" in c.citation


def test_terrain_records_how_its_centre_was_chosen() -> None:
    s = _settings()
    dom = ned.fetch_terrain(center_lat=s.nasa_power_lat, center_lon=s.nasa_power_lon, settings=s)
    assert dom.center_basis == "explicit"


def test_the_default_offline_terrain_is_the_facility_domain(tmp_path: Path) -> None:
    # tests/fixtures/air/ned/b9eeeb3ed3cf3858.tif is a real USGS 3DEP exportImage response for
    # Lima's facility-centred domain, recorded at 64x64 (the live pull is ~2160 px).
    s = _settings()
    out = aermap.build_aermap(out_dir=tmp_path, site_label="lima", settings=s)
    assert out.center_basis == "facility_parcels"
    assert "11-parcel facility assemblage" in out.center_citation
    assert (out.bbox[0] + out.bbox[2]) / 2 == pytest.approx(-84.123, abs=1e-3)
    (pt,) = out.elevations
    assert pt.elevation_m is not None and 230 < pt.elevation_m < 300
    control = Path(out.control_path).read_text()
    assert "** Domain centre (facility_parcels): centroid of the 11-parcel" in control
    assert "basis: facility_parcels" in Path(out.elevations_path).read_text()


def test_half_a_centre_is_refused() -> None:
    with pytest.raises(ValueError, match="both center_lat and center_lon"):
        ned.fetch_terrain(center_lat=41.0, settings=_settings())


# --- AQ-19: AERMAP reads geographic NED itself; refuse what it can't read ----------------


def _fixture_domain() -> ned.TerrainDomain:
    s = _settings()
    return ned.fetch_terrain(center_lat=s.nasa_power_lat, center_lon=s.nasa_power_lon, settings=s)


def _tif(path: Path, *, crs: str, compress: str | None) -> Path:
    profile = {
        "driver": "GTiff",
        "height": 4,
        "width": 4,
        "count": 1,
        "dtype": "float32",
        "crs": crs,
        "transform": from_origin(-84.2, 40.8, 0.01, 0.01),
    }
    if compress:
        profile["compress"] = compress
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(np.full((1, 4, 4), 250.0, dtype="float32"))
    return path


def test_geographic_dem_stages_with_an_identity_anchor(tmp_path: Path) -> None:
    dom = _fixture_domain()
    pts = ned.sample_points(dom, [("REC1", dom.center_lat, dom.center_lon)])
    out = aermap.write_aermap_inputs(dom, pts, out_dir=tmp_path, site_label="lima", utm_epsg=32617)
    text = Path(out.control_path).read_text()
    assert "reprojected" not in text  # the old comment claimed a step AERMAP doesn't need
    assert "geographic (EPSG:4326)" in text
    anchor = next(ln.split() for ln in text.splitlines() if ln.startswith("CO ANCHORXY"))
    assert anchor[2:4] == anchor[4:6]  # user coords are UTM: the documented identity


def test_a_compressed_dem_is_refused(tmp_path: Path) -> None:
    dem = _tif(tmp_path / "lzw.tif", crs="EPSG:4326", compress="lzw")
    dom = _fixture_domain().model_copy(update={"dem_path": str(dem)})
    with pytest.raises(aermap.AermapDemUnsupportedError, match="compressed"):
        aermap.write_aermap_inputs(dom, [], out_dir=tmp_path / "o", site_label="x", utm_epsg=32617)
    assert not (tmp_path / "o").exists()  # nothing written


def test_a_non_utm_projected_dem_is_refused(tmp_path: Path) -> None:
    dom = _fixture_domain().model_copy(update={"epsg": 5070})  # CONUS Albers
    with pytest.raises(aermap.AermapDemUnsupportedError, match="EPSG:5070"):
        aermap.write_aermap_inputs(dom, [], out_dir=tmp_path, site_label="x", utm_epsg=32617)


def test_the_field_records_a_loop_centroid_substitution(monkeypatch: pytest.MonkeyPatch) -> None:
    from watermark.air.domain import AirDomainCenter
    from watermark.site import export

    s = _settings()
    fallback = AirDomainCenter(
        lat=s.nasa_power_lat,
        lon=s.nasa_power_lon,
        basis="loop_centroid",
        source="assumption",
        citation="SUBSTITUTED: the site's hydrology loop centroid",
    )
    monkeypatch.setattr(export, "air_domain_center", lambda *_a, **_k: fallback)
    fields = export._dispersion_field(s)
    assert fields
    for f in fields:
        assert fallback.citation in f.caveats
        assert f.geo_ref is not None and f.geo_ref.source_lat == pytest.approx(s.nasa_power_lat)
    # ...and the facility-anchored default publishes no substitution caveat.
    monkeypatch.undo()
    assert not any("SUBSTITUTED" in c for f in export._dispersion_field(s) or [] for c in f.caveats)
