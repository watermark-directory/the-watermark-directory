"""ECHO NPDES connector — fixture-backed (hermetic, no network).

Replays a committed Blanchard (HUC-8 04100008) ECHO response (recaptured 2026-11-02,
with the column metadata the IDs are resolved from): 41 active-permit facilities. Asserts the column-by-name mapping, POTW classification, dedup, and
the inventory-row shaping — none of which may fabricate values ECHO didn't send.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

from watermark.config import Settings
from watermark.connectors import _echo_http
from watermark.hydrology.connectors import echo
from watermark.hydrology.connectors._cache import CacheTrace, HydroOfflineError


def test_maumee_is_seven_subbasins() -> None:
    assert list(echo.MAUMEE_HUC8S) == [
        "04100003",
        "04100004",
        "04100005",
        "04100006",
        "04100007",
        "04100008",
        "04100009",
    ]
    # Adjacent Western Lake Erie subbasins must NOT be present.
    for excluded in ("04100001", "04100002", "04100010"):
        assert excluded not in echo.MAUMEE_HUC8S


def test_basin_registry_and_resolve() -> None:
    assert echo.resolve_basin("maumee") is echo.MAUMEE
    assert echo.resolve_basin("great-miami") is echo.GREAT_MIAMI
    assert echo.resolve_basin("little-miami") is echo.LITTLE_MIAMI
    assert echo.resolve_basin("scioto") is echo.SCIOTO
    assert echo.resolve_basin(echo.GREAT_MIAMI) is echo.GREAT_MIAMI  # idempotent
    # The Great Miami is the two Ohio HUC-8s; Whitewater (mostly IN) is excluded.
    assert list(echo.GREAT_MIAMI_HUC8S) == ["05080001", "05080002"]
    assert "05080003" not in echo.GREAT_MIAMI_HUC8S
    # The Little Miami is a single HUC-8 (Xenia + Wilmington/Todd Fork); Mill Creek excluded.
    assert list(echo.LITTLE_MIAMI_HUC8S) == ["05090202"]
    assert "05090203" not in echo.LITTLE_MIAMI_HUC8S
    cincinnati = echo.resolve_basin("middle-ohio-laughery")
    assert cincinnati.huc8s == {"05090203": "Middle Ohio-Laughery"}
    assert cincinnati.file_stem == "middle-ohio-laughery-wwtp"
    assert echo.LITTLE_MIAMI.file_stem == "little-miami-wwtp"
    # The Scioto is its three HUC-8s (Upper/Lower Scioto + Paint).
    assert list(echo.SCIOTO_HUC8S) == ["05060001", "05060002", "05060003"]
    assert echo.SCIOTO.file_stem == "scioto-wwtp"
    # Ohio Brush Creek (#1120) is the single direct-to-Ohio HUC-8. Pinned here because nothing
    # else fails on a typo: `basin._inventory_path` falls back to `<basin>-wwtp.potw.yaml` and a
    # missing file screens an empty set, so a wrong slug/HUC-8/file_stem would silently revert
    # west-union's basin screen to 0/0 rather than raise.
    assert echo.resolve_basin("ohio-brush-creek") is echo.OHIO_BRUSH_CREEK
    assert list(echo.OHIO_BRUSH_CREEK_HUC8S) == ["05090201"]
    assert echo.OHIO_BRUSH_CREEK.file_stem == "ohio-brush-creek-wwtp"
    # Little Scioto-Tygarts (#2256): the second direct-to-Ohio unit, above the Scioto confluence,
    # where portsmouth's Dazzler footprint drains. Pinned for the same silent-0/0 reason.
    assert echo.resolve_basin("little-scioto-tygarts") is echo.LITTLE_SCIOTO_TYGARTS
    assert list(echo.LITTLE_SCIOTO_TYGARTS_HUC8S) == ["05090103"]
    assert echo.LITTLE_SCIOTO_TYGARTS.file_stem == "little-scioto-tygarts-wwtp"
    # The Muskingum is all six HUC-8s of subregion 0504, enumerated from the USGS WBD service.
    # Pinned for the same reason as Ohio Brush Creek above — a typo reverts mansfield's and
    # coshocton's screen to 0/0 silently.
    assert echo.resolve_basin("muskingum") is echo.MUSKINGUM
    assert list(echo.MUSKINGUM_HUC8S) == [
        "05040001",
        "05040002",
        "05040003",
        "05040004",
        "05040005",
        "05040006",
    ]
    assert echo.MUSKINGUM.file_stem == "muskingum-wwtp"
    # The Sandusky is the single WLE HUC-8 that is neither Maumee nor Portage drainage.
    assert echo.resolve_basin("sandusky") is echo.SANDUSKY
    assert list(echo.SANDUSKY_HUC8S) == ["04100011"]
    assert echo.SANDUSKY.file_stem == "sandusky-wwtp"
    assert "04100011" not in echo.MAUMEE_HUC8S and "04100011" not in echo.PORTAGE_HUC8S
    # An unregistered basin must RAISE rather than fall through to an empty screen.
    # ⚠️ Use a synthetic slug, never a real Ohio basin: this assertion previously named
    # "muskingum", which quietly became wrong the moment that basin was registered. Any real
    # name here is a landmine armed for whoever onboards a site in it next.
    with pytest.raises(echo.EchoError, match="unknown basin"):
        echo.resolve_basin("not-a-registered-basin")


def test_huc8_names_cover_every_registered_basin() -> None:
    # The per-HUC display label is DERIVED from the registry, not a second hand-kept copy: an
    # omitted subbasin would not raise, it would write the raw HUC code into the committed
    # huc-counts.yaml `name:` field (`_HUC8_NAMES.get(huc8, huc8)`).
    for basin in echo.BASINS.values():
        for huc8, name in basin.huc8s.items():
            assert echo._HUC8_NAMES[huc8] == name


def test_basin_caveats_carry_no_pull_specific_counts() -> None:
    # Caveats are re-stamped verbatim into every regenerated file, so a count typed into one is
    # republished as current by the next quarterly pull. Dated headline counts belong in
    # data/reference/echo/README.md, under the pull date that produced them.
    for basin in echo.BASINS.values():
        for caveat in basin.caveats:
            assert not re.search(r"\d+\s+of\s+\d+", caveat), (basin.slug, caveat)


def test_fetch_blanchard_from_fixture(hydro_settings: Settings) -> None:
    result = echo.fetch_huc_facilities("04100008", settings=hydro_settings)
    assert result.huc8 == "04100008"
    assert result.name == "Blanchard"
    assert result.reported_count == 41
    # Every reported facility was actually pulled (no pagination loss).
    assert len(result.facilities) == 41

    by_name = {f.name: f for f in result.facilities}
    bluffton = by_name["BLUFFTON WWTP"]
    assert bluffton.is_potw
    assert bluffton.npdes_id == "OH0020851"
    assert bluffton.design_flow_mgd == pytest.approx(1.9)
    assert bluffton.huc8 == "04100008"  # FacDerivedHuc, not the null RadWBDHu8

    # A non-POTW industrial user must not be misclassified as a POTW.
    blue_beacon = by_name["BLUE BEACON INTL"]
    assert not blue_beacon.is_potw
    assert blue_beacon.facility_type == "NON-POTW"


def test_stale_low_reported_does_not_truncate(
    hydro_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    # ECHO's QueryRows (`reported`) is a summary stat that can be stale-low. It must
    # never terminate pagination early: only a short/empty page ends the pull (#1157).
    page_size = 2
    rows_by_page = {1: 2, 2: 2, 3: 1}  # two full pages then a short page: 5 rows total

    trace = CacheTrace("live", "2026-12-11T12:00:00+00:00", 168)

    def fake_get(
        settings: Settings, service: str, params: dict[str, object]
    ) -> tuple[dict[str, object], CacheTrace]:
        if service == "metadata":
            return {
                "ResultColumns": [
                    {"ObjectName": name, "ColumnID": str(i)} for i, name in enumerate(echo._COLUMNS)
                ]
            }, trace
        if service == "get_facilities":
            return {"QueryID": "QID-STALE", "QueryRows": 2}, trace  # stale-low: claims only 2
        n = rows_by_page.get(int(params["pageno"]), 0)  # type: ignore[call-overload]
        return {
            "Facilities": [
                {"CWPName": f"F{params['pageno']}-{i}", "RegistryID": f"{params['pageno']}{i}"}
                for i in range(n)
            ]
        }, trace

    monkeypatch.setattr(echo, "_get_traced", fake_get)
    result = echo.fetch_huc_facilities("04100008", page_size=page_size, settings=hydro_settings)

    assert result.reported_count == 2  # the stale stat is recorded verbatim...
    assert len(result.facilities) == 5  # ...but every row is pulled, not truncated at 2


def test_offline_cache_miss_raises(hydro_settings: Settings) -> None:
    # A HUC with no committed fixture (and never queried) -> offline miss must be
    # loud, not silent. 00000000 is deliberately not a real Maumee subbasin.
    with pytest.raises(HydroOfflineError):
        echo.fetch_huc_facilities("00000000", settings=hydro_settings)


def test_deduplicate_keys_on_frs_and_keeps_distinct_names() -> None:
    a = echo.Facility(
        name="PLANT A",
        frs_registry_id="111",
        npdes_id="OH0000001",
        npdes_ids_all="OH0000001",
        facility_type="POTW",
        facility_type_code=None,
        permit_type=None,
        design_flow_mgd=2.0,
        receiving_water=None,
        huc8="04100008",
        huc12=None,
        latitude=None,
        longitude=None,
        county=None,
        federal_agency=None,
        compliance_status=None,
        informal_enf_count=None,
        formal_enf_count=None,
        queried_huc8="04100008",
    )
    # Same FRS, a second outfall permit -> collapses, secondary permit retained.
    a2 = a.model_copy(update={"npdes_id": "OH0000002", "npdes_ids_all": "OH0000002"})
    # Different FRS, same name -> must stay distinct.
    b = a.model_copy(update={"frs_registry_id": "222"})

    deduped = echo.deduplicate(
        [
            echo.HucResult(
                huc8="04100008",
                name="Blanchard",
                query_id="1",
                reported_count=3,
                stats={},
                facilities=[a, a2, b],
            )
        ]
    )
    assert len(deduped) == 2
    primary = next(f for f in deduped if f.frs_registry_id == "111")
    assert "OH0000002" in echo._secondary_npdes(primary)


def test_facility_record_null_is_none() -> None:
    fac = echo.Facility(
        name="NO FLOW PLANT",
        frs_registry_id="999",
        npdes_id="MIG000001",
        npdes_ids_all="MIG000001",
        facility_type="POTW",
        facility_type_code=None,
        permit_type="General Permit Covered Facility",
        design_flow_mgd=None,
        receiving_water=None,
        huc8="04100008",
        huc12=None,
        latitude=None,
        longitude=None,
        county=None,
        federal_agency=None,
        compliance_status=None,
        informal_enf_count=None,
        formal_enf_count=None,
        queried_huc8="04100008",
    )
    rec = echo.facility_record(fac)
    assert rec["design_flow_mgd"] is None  # genuine ECHO null, never 0/estimated
    assert rec["design_flow_missing"] is True
    assert rec["in_lima_subbasin"] is True  # Blanchard is a Lima-area subbasin


def test_facility_record_basin_aware() -> None:
    # A Great Miami record carries the basin's HUC-8 names and omits the Maumee/Lima flags.
    fac = echo.Facility(
        name="CITY OF SPRINGFIELD WWTP",
        frs_registry_id="100",
        npdes_id="OH0027481",
        npdes_ids_all="OH0027481",
        facility_type="POTW",
        facility_type_code=None,
        permit_type="NPDES Individual Permit",
        design_flow_mgd=25.0,
        receiving_water=None,
        huc8="05080001",
        huc12=None,
        latitude=None,
        longitude=None,
        county="CLARK",
        federal_agency=None,
        compliance_status=None,
        informal_enf_count=None,
        formal_enf_count=None,
        queried_huc8="05080001",
    )
    rec = echo.facility_record(fac, basin=echo.GREAT_MIAMI)
    assert rec["huc8_name"] == "Upper Great Miami"
    assert "in_lima_subbasin" not in rec  # a Maumee/Lima concept; absent for other basins
    assert "ottawa_discharge" not in rec


def test_write_inventory_yaml_round_trips(hydro_settings: Settings, tmp_path: Path) -> None:
    result = echo.fetch_huc_facilities("04100008", settings=hydro_settings)
    # A Blanchard-only pull: the Maumee's curated corrections all sit in the Auglaize
    # (04100007), so they're out of scope here and the write proceeds untouched (#1698).
    paths = echo.write_inventory([result], tmp_path, settings=hydro_settings)
    assert {p.suffix for p in paths.values()} == {".yaml"}

    all_doc = yaml.safe_load(paths["all"].read_text())
    assert all_doc["meta"]["dedup_key"] == "FRS RegistryID"
    assert all_doc["meta"]["count"] == len(all_doc["facilities"]) == 40  # 41 raw, one FRS duplicate
    # Keyed by permit, not name: since 2026 ECHO also lists a general permit (OHGP00006)
    # under Bluffton's FRS ID, and whichever row comes first names the deduped facility.
    bluffton = next(
        f
        for f in all_doc["facilities"]
        if "OH0020851" in [f["npdes_id"], *f["npdes_ids_secondary"]]
    )
    assert bluffton["ownership"] == "POTW"
    assert bluffton["design_flow_mgd"] == pytest.approx(1.9)

    potw_doc = yaml.safe_load(paths["potw"].read_text())
    assert potw_doc["facilities"]  # non-empty
    assert all(f["facility_type"] == "POTW" for f in potw_doc["facilities"])

    counts = yaml.safe_load(paths["counts"].read_text())
    assert counts["totals"]["raw"] == 41


def test_pull_date_is_the_recorded_retrieval_not_the_replay(
    hydro_settings: Settings, tmp_path: Path
) -> None:
    # #2070: every emitted file says when its rows came off ECHO. The Blanchard fixture was
    # recorded 2026-11-02; replaying it today must report that date and say it is a replay,
    # never stamp the day the replay ran. The fetch gets an empty data dir so a local live
    # pull's fresh cache under data/cache/ cannot stand in for the committed recording.
    isolated = hydro_settings.model_copy(update={"data_dir": tmp_path / "data"})
    result = echo.fetch_huc_facilities("04100008", settings=isolated)
    assert result.replayed
    assert all(ts and ts.startswith("2026-11-02") for ts in result.fetched_at)

    paths = echo.write_inventory([result], tmp_path / "out", settings=hydro_settings)
    for path in paths.values():
        meta = yaml.safe_load(path.read_text())["meta"]
        assert meta["pull"] == {"retrieved": "2026-11-02", "replayed": True}, path.name


def _huc(fetched_at: list[str | None], *, replayed: bool = False) -> echo.HucResult:
    return echo.HucResult(
        huc8="04100008",
        name="Blanchard",
        query_id=None,
        reported_count=0,
        stats={},
        facilities=[],
        fetched_at=fetched_at,
        replayed=replayed,
    )


def test_pull_provenance_spans_days_in_utc_and_counts_undated_requests() -> None:
    # A pull stitched from requests on two UTC days reads as an ISO-8601 interval; a local
    # evening timestamp is normalised to its UTC date rather than read off its wall clock.
    block = echo.pull_provenance(
        [
            _huc(["2026-12-10T23:50:00+00:00"]),
            _huc(["2026-12-10T19:30:00-05:00", None], replayed=True),  # = 2026-12-11 00:30 UTC
        ]
    )
    assert block == {
        "retrieved": "2026-12-10/2026-12-11",
        "replayed": True,
        "undated_requests": 1,
    }


def test_pull_provenance_never_invents_a_date() -> None:
    # A pull whose every request predates the retrieval-time convention has no date to give;
    # it says null, not today.
    assert echo.pull_provenance([_huc([None])]) == {
        "retrieved": None,
        "replayed": False,
        "undated_requests": 1,
    }


def _coverage_and_permit() -> tuple[echo.Facility, echo.Facility]:
    permit = echo.Facility(
        name="DEFIANCE WWTP",
        frs_registry_id="110000000001",
        npdes_id="OH0024899",
        npdes_ids_all="OH0024899",
        facility_type="POTW",
        facility_type_code=None,
        permit_type="NPDES Individual Permit",
        design_flow_mgd=None,
        receiving_water="MAUMEE RIVER",
        huc8="04100009",
        huc12=None,
        latitude=None,
        longitude=None,
        county=None,
        federal_agency=None,
        compliance_status=None,
        informal_enf_count=None,
        formal_enf_count=None,
        queried_huc8="04100009",
    )
    coverage = permit.model_copy(
        update={
            "npdes_id": "OHGP00013",
            "npdes_ids_all": "OHGP00013",
            "facility_type": "NON-POTW",
            "permit_type": "General Permit Covered Facility",
            "design_flow_mgd": 6.5,
            "receiving_water": None,
        }
    )
    return coverage, permit


def test_dedup_prefers_the_individual_permit_whatever_echo_returns_first() -> None:
    # #2243: ECHO returned Defiance's general-permit coverage before its individual permit, and
    # keeping the first row stripped the plant's receiving water. Both orders must agree.
    coverage, permit = _coverage_and_permit()
    for rows in ([coverage, permit], [permit, coverage]):
        (fac,) = echo.deduplicate([_huc([]).model_copy(update={"facilities": rows})])
        assert fac.npdes_id == "OH0024899"
        assert fac.receiving_water == "MAUMEE RIVER"
        assert echo._secondary_npdes(fac) == ["OHGP00013"]
        assert fac.is_potw
        assert fac.design_flow_mgd == 6.5  # a missing design flow is still filled in


def test_dedup_never_borrows_a_coverage_receiving_water() -> None:
    # Each permit names its own outfall's water: a coverage's receiving water is not the plant's.
    coverage, permit = _coverage_and_permit()
    coverage = coverage.model_copy(update={"receiving_water": "UNNAMED DITCH"})
    permit = permit.model_copy(update={"receiving_water": None})
    (fac,) = echo.deduplicate([_huc([]).model_copy(update={"facilities": [coverage, permit]})])
    assert fac.npdes_id == "OH0024899"
    assert fac.receiving_water is None


class _Resp:
    def __init__(self, body: dict[str, object], status: int = 200) -> None:
        self.status_code = status
        self._body = body

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict[str, object]:
        return self._body


_WORKING = {"Results": {"Message": "Working", "QueryRows": "0", "QueryID": "9", "Facilities": []}}
_DONE = {"Results": {"Message": "Success", "QueryID": "9", "Facilities": [{"x": "1"}]}}


def _live_settings(tmp_path: Path) -> Settings:
    return Settings(
        data_dir=tmp_path,
        hydro_offline=False,
        hydro_fixtures_dir=tmp_path / "fixtures",
        echo_max_retries=3,
        echo_retry_base_s=0.0,
    )


def test_a_still_building_qid_is_retried_not_cached_as_empty(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # ECHO answers a QID it is still building with HTTP 200 and an empty page. Read as data, that
    # wrote the first Upper Wabash pull as 0 of 461 facilities (2026-12-15).
    replies = iter([_Resp(_WORKING), _Resp(_DONE)])
    monkeypatch.setattr(_echo_http.httpx, "get", lambda *a, **k: next(replies))
    res = echo._get(_live_settings(tmp_path), "get_qid", {"qid": "9", "pageno": 1})
    assert res["Facilities"] == [{"x": "1"}]


def test_a_qid_that_never_finishes_raises_and_caches_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(_echo_http.httpx, "get", lambda *a, **k: _Resp(_WORKING))
    settings = _live_settings(tmp_path)
    with pytest.raises(echo.EchoError, match="still building"):
        echo._get(settings, "get_qid", {"qid": "9", "pageno": 1})
    cache = tmp_path / "cache"
    assert not cache.exists() or not any(cache.rglob("*.json"))
