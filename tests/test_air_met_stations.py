"""AERMET station selection + wiring (AQ-16 #2111, AQ-17 #2112 met half, AQ-18 #2113).

Hermetic: the NOAA station registers replay trimmed committed fixtures
(``tests/fixtures/air/{isd-history,igra-stations}/``, rows verbatim from the live lists); the
per-year ISD / IGRA pulls are injected stubs, so no station-year is fetched.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import cast

import httpx
import pytest
import yaml

from watermark.air.aermod import dispersion as d
from watermark.air.aermod.screening import build_screening_run
from watermark.air.connectors import aermet, igra, isd
from watermark.air.connectors.stations import (
    fetch_igra_stations,
    fetch_isd_history,
    parse_igra_station_list,
    parse_isd_history,
)
from watermark.air.met_stations import (
    load_met_station_record,
    select_met_stations,
    write_met_station_record,
)
from watermark.config import Settings
from watermark.sites import SITES

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = REPO_ROOT / "tests" / "fixtures" / "air"


def _settings(site: str = "lima", **kw: object) -> Settings:
    kw.setdefault("data_dir", REPO_ROOT / "data")
    return Settings(
        site=site,
        econ_offline=True,
        econ_fixtures_dir=REPO_ROOT / "tests" / "fixtures" / "economics",
        air_offline=True,
        air_fixtures_dir=FIXTURES,
        **kw,  # type: ignore[arg-type]
    )


# --- the registers -------------------------------------------------------------------------

_ISD_CSV = (
    '"USAF","WBAN","STATION NAME","CTRY","STATE","ICAO","LAT","LON","ELEV(M)","BEGIN","END"\n'
    '"724298","04850","LIMA ALLEN COUNTY AIRPORT","US","OH","KAOH","+40.708","-084.021",'
    '"+0293.0","20060101","20250827"\n'
    '"725330","99999","NO WBAN","US","IN","","+41.000","-085.200","+0250.0","20000101","20250827"\n'
    '"007018","99999","WXPOD 7018","","","","+00.000","+000.000","+7018.0","20110309","20130730"\n'
)
_IGRA_TXT = (
    "USM00072426  39.4214  -83.8217  322.7 OH WILMINGTON; OH.                1943 2026  23588\n"
    "USW00094846  41.9800  -87.9000  205.0 IL CHICAGO/O'HARE                 1946 1960   1234\n"
)


def test_isd_history_keeps_us_stations_with_a_wban() -> None:
    (row,) = parse_isd_history(_ISD_CSV)
    assert (row.station_id, row.wban, row.icao, row.elevation_m) == (
        "724298-04850",
        "04850",
        "KAOH",
        293.0,
    )
    assert row.active_through(2023) and not row.active_through(2026)


def test_igra_list_keeps_wmo_network_stations() -> None:
    (row,) = parse_igra_station_list(_IGRA_TXT)
    assert (row.station_id, row.wmo, row.elevation_m) == ("USM00072426", "72426", 322.7)
    assert row.name == "WILMINGTON; OH." and row.active_in(2023)


def test_registers_replay_their_fixtures_offline() -> None:
    s = _settings()
    assert {x.station_id for x in fetch_isd_history(s)} >= {"724298-04850", "725330-14827"}
    assert "USM00072426" in {x.station_id for x in fetch_igra_stations(s)}


# --- selection -----------------------------------------------------------------------------


@dataclass
class _Coverage:
    fraction: float
    meets_floor: bool


@dataclass
class _Surface:
    coverage_fraction: float
    meets: bool
    elevation_m: float | None = 297.0

    def coverage(self) -> _Coverage:
        return _Coverage(self.coverage_fraction, self.meets)


@dataclass
class _Upper:
    soundings: list[object]


def _sfc(table: dict[str, _Surface]):  # type: ignore[no-untyped-def]
    def fetch(sid: str, _year: int) -> isd.SurfaceSeries:
        if sid not in table:
            raise _http(404, sid)
        return cast(isd.SurfaceSeries, table[sid])

    return fetch


def _http(status: int, sid: str) -> httpx.HTTPStatusError:
    req = httpx.Request("GET", f"https://example.invalid/{sid}")
    return httpx.HTTPStatusError(
        str(status), request=req, response=httpx.Response(status, request=req)
    )


def _ua(n: int):  # type: ignore[no-untyped-def]
    return lambda _sid, _y: cast(igra.SoundingSeries, _Upper([object()] * n))


def test_selection_takes_the_nearest_station_meeting_the_floor() -> None:
    rec = select_met_stations(
        settings=_settings(),
        fetch_surface=_sfc({"724298-04850": _Surface(0.975, True)}),
        fetch_upperair=_ua(744),
    )
    assert rec.surface.station_id == "724298-04850" and rec.surface.wban == "04850"
    assert rec.surface.elevation_m == 297.0  # the ISD record's, not the history's 293
    assert rec.upperair.wmo == "72426" and rec.upperair.elevation_m == 322.7
    assert rec.anchor.basis == "facility_parcels"
    assert rec.passed_over == []
    assert rec.tags["representativeness"] == "[open]"


def test_a_nearer_station_below_the_floor_is_passed_over_with_its_reason() -> None:
    rec = select_met_stations(
        settings=_settings(),
        fetch_surface=_sfc(
            {"724298-04850": _Surface(0.70, False), "725366-14825": _Surface(0.997, True, 247.0)}
        ),
        fetch_upperair=_ua(744),
    )
    assert rec.surface.icao == "KFDY"
    (skipped,) = rec.passed_over
    assert skipped.station_id == "724298-04850" and "70.0%" in skipped.reason
    # The 1955-ended Findlay station in the fixture is never a candidate at all.
    assert all(p.station_id != "999999-14825" for p in rec.passed_over)


def test_a_404_passes_a_station_over_but_an_outage_propagates() -> None:
    # A confirmed absence is a reason; a 5xx or a timeout says nothing about the station, and
    # skipping past it would commit a farther station as "the nearest qualifying" one.
    good = {"725366-14825": _Surface(0.997, True, 247.0)}
    rec = select_met_stations(
        settings=_settings(), fetch_surface=_sfc(good), fetch_upperair=_ua(744)
    )
    assert rec.surface.icao == "KFDY"
    assert any(p.station_id == "724298-04850" and "HTTP 404" in p.reason for p in rec.passed_over)

    def outage(sid: str, year: int) -> isd.SurfaceSeries:
        if sid == "724298-04850":
            raise _http(503, sid)
        return _sfc(good)(sid, year)

    with pytest.raises(httpx.HTTPStatusError):
        select_met_stations(settings=_settings(), fetch_surface=outage, fetch_upperair=_ua(744))

    def timeout(sid: str, year: int) -> isd.SurfaceSeries:
        raise httpx.ReadTimeout("slow")

    with pytest.raises(httpx.ReadTimeout):
        select_met_stations(settings=_settings(), fetch_surface=timeout, fetch_upperair=_ua(744))


def test_no_qualifying_station_is_a_lookup_error_not_a_guess() -> None:
    with pytest.raises(LookupError, match="recovery floor"):
        select_met_stations(settings=_settings(), fetch_surface=_sfc({}), fetch_upperair=_ua(1))
    with pytest.raises(LookupError, match="IGRA"):
        select_met_stations(
            settings=_settings(),
            fetch_surface=_sfc({"724298-04850": _Surface(0.975, True)}),
            fetch_upperair=_ua(0),
        )


def test_the_record_round_trips_and_quotes_a_leading_zero_wban(tmp_path: Path) -> None:
    s = _settings(data_dir=tmp_path)
    rec = select_met_stations(
        settings=_settings(),
        fetch_surface=_sfc({"724298-04850": _Surface(0.975, True)}),
        fetch_upperair=_ua(744),
    )
    path = write_met_station_record(rec, s)
    assert "wban: '04850'" in path.read_text()
    assert load_met_station_record(s) == rec


# --- the committed records and the profiles that cite them ----------------------------------


def test_every_fleet_site_pins_both_stations_from_its_committed_record() -> None:
    fleet = [slug for slug, p in SITES.items() if p.campus is not None and p.campus.genset_count]
    assert fleet  # lima + fort-wayne today
    for slug in fleet:
        s = _settings(slug)
        rec = load_met_station_record(s)
        assert rec is not None, f"{slug}: no data/reference/air/{slug}/met-stations.yaml"
        assert s.air_surface_station == rec.surface.station_id, slug
        assert s.air_upperair_station == rec.upperair.station_id, slug


def test_committed_records_are_anchored_on_the_facility() -> None:
    for slug in ("lima", "fort-wayne"):
        rec = load_met_station_record(_settings(slug))
        assert rec is not None and rec.anchor.basis == "facility_parcels"
        assert rec.surface.distance_km < 25  # an on-site-scale airport, not a regional proxy


# --- AERMET runstream (User's Guide 3.3.4 / 3.4.4.1) ----------------------------------------


def _runstream(tmp_path: Path, **kw: object) -> str:
    s = _settings()
    surf = isd.fetch_surface(station="725330-14827", year=2023, settings=s)
    ua = igra.fetch_upperair(station="USM00072426", year=2023, settings=s)
    inputs = aermet.write_aermet_inputs(
        surf,
        ua,
        out_dir=tmp_path,
        site_label="fort-wayne",
        timezone="America/Indiana/Indianapolis",
        allow_incomplete=True,
        **kw,  # type: ignore[arg-type]
    )
    return Path(inputs.runstream_path).read_text()


def _locations(text: str) -> list[list[str]]:
    return [ln.split() for ln in text.splitlines() if ln.split()[:1] == ["LOCATION"]]


def test_aermet_location_uses_numeric_ids_and_hemisphere_suffixes(tmp_path: Path) -> None:
    ua_loc, sfc_loc = _locations(_runstream(tmp_path, upperair_elevation_m=322.7))
    assert ua_loc[1] == "72426" and sfc_loc[1] == "14827"
    for loc in (ua_loc, sfc_loc):
        lat, lon = loc[2], loc[3]
        assert lat.endswith("N") and lon.endswith("W")
        assert not lat.startswith(("-", "+")) and not lon.startswith(("-", "+"))
    assert ua_loc[5] == "322.7"  # AERMET 24142+ aborts without the sonde's elevation


def test_a_missing_upperair_elevation_is_flagged_verify(tmp_path: Path) -> None:
    text = _runstream(tmp_path)
    assert "VERIFY: upper-air station elevation unknown" in text
    ua_loc, _ = _locations(text)
    assert len(ua_loc) == 5  # id lat lon tadjust — no fabricated elevation


def test_a_non_wmo_upperair_id_is_refused_before_writing(tmp_path: Path) -> None:
    s = _settings()
    surf = isd.fetch_surface(station="725330-14827", year=2023, settings=s)
    ua = igra.fetch_upperair(station="USM00072426", year=2023, settings=s)
    bad = ua.model_copy(update={"station_id": "USW00094846"})
    with pytest.raises(ValueError, match="WMO-network"):
        aermet.write_aermet_inputs(
            surf, bad, out_dir=tmp_path / "o", site_label="x", utc_offset=5, allow_incomplete=True
        )
    assert not (tmp_path / "o").exists()


# --- AERMOD deck (AQ-17 met half, AQ-18) ------------------------------------------------------


def test_the_deck_names_the_sites_stations_year_and_profbase() -> None:
    deck = build_screening_run(pollutant="NOx", settings=_settings())
    assert deck is not None and deck.met_stations is not None
    me = deck.inp_text[deck.inp_text.index("ME STARTING") : deck.inp_text.index("ME FINISHED")]
    assert "ME SURFFILE  lima.sfc" in me and "ME PROFFILE  lima.pfl" in me
    assert "ME SURFDATA  04850 2023" in me
    assert "ME UAIRDATA  72426 2023" in me
    assert "ME PROFBASE  297 METERS" in me
    assert "placeholder" not in me
    # The deck's ids are the same ones the AERMET runstream writes (WBAN / WMO).
    rec = deck.met_stations
    assert rec.surface.station_id.endswith(rec.surface.wban)
    assert aermet.aermet_upperair_id(rec.upperair.station_id) == rec.upperair.wmo


def test_caller_named_met_files_do_not_inherit_the_sites_record() -> None:
    # A file the caller names may come from any station: the deck must not stamp it with
    # Lima's WBAN / WMO / year / PROFBASE.
    deck = build_screening_run(
        pollutant="NOx", surface_file="other.sfc", profile_file="other.pfl", settings=_settings()
    )
    assert deck is not None and deck.met_stations is None
    me = deck.inp_text[deck.inp_text.index("ME STARTING") : deck.inp_text.index("ME FINISHED")]
    assert "ME SURFFILE  other.sfc" in me and "ME PROFFILE  other.pfl" in me
    assert "04850" not in me and "72426" not in me and "297 METERS" not in me
    # ...unless the caller states the elevation of their own station.
    deck = build_screening_run(
        pollutant="NOx",
        surface_file="other.sfc",
        profile_file="other.pfl",
        profile_base_elev_m=250.0,
        settings=_settings(),
    )
    assert deck is not None and "ME PROFBASE  250 METERS" in deck.inp_text


def test_unrecorded_met_files_are_called_unknown_not_canned() -> None:
    res = d.run_dispersion(
        pollutant="NOx", surface_file="mine.sfc", profile_file="mine.pfl", settings=_settings()
    )
    assert res is not None
    (met,) = [c for c in res.caveats if c.startswith("Met station unknown")]
    assert "mine.sfc" in met and "canned" not in met


def test_the_met_caveat_names_the_stations_and_leaves_representativeness_open() -> None:
    res = d.run_dispersion(pollutant="NOx", settings=_settings())
    assert res is not None
    (met,) = [c for c in res.caveats if c.startswith("Met stations")]
    assert "KAOH" in met and "WBAN 04850" in met and "WMO 72426" in met and "[open]" in met
    assert not any("PROFBASE" in c and "placeholder" in c for c in res.caveats)


def test_committed_record_files_parse_as_yaml_with_string_ids() -> None:
    for slug in ("lima", "fort-wayne"):
        raw = yaml.safe_load(
            (REPO_ROOT / f"data/reference/air/{slug}/met-stations.yaml").read_text()
        )
        assert isinstance(raw["surface"]["wban"], str) and isinstance(raw["upperair"]["wmo"], str)
