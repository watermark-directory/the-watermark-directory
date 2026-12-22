"""The bulk-download path for an ECHO basin inventory (:mod:`echo_bulk`).

Hermetic: each test writes tiny stand-ins for EPA's two national zips (plus the sidecar a
real download records) into ``tmp_path`` and points ``data_dir`` there, so nothing touches
the network or the ~810 MB cache.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import zipfile
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
import yaml

from watermark.config import Settings
from watermark.hydrology.connectors import echo, echo_bulk
from watermark.hydrology.connectors._cache import HydroOfflineError

_EXPORTER_COLS = [
    "REGISTRY_ID",
    "NPDES_FLAG",
    "FAC_DERIVED_HUC",
    "FAC_COUNTY",
    "FAC_LAT",
    "FAC_LONG",
    "FAC_FEDERAL_AGENCY",
    "CWA_COMPLIANCE_STATUS",
    "CWA_INFORMAL_COUNT",
    "CWA_FORMAL_ACTION_COUNT",
]
_FAC_COLS = ["NPDES_ID", "FACILITY_UIN", "FACILITY_NAME", "FACILITY_TYPE_CODE"]
_PERMIT_COLS = [
    "EXTERNAL_PERMIT_NMBR",
    "VERSION_NMBR",
    "PERMIT_STATUS_CODE",
    "FACILITY_TYPE_INDICATOR",
    "PERMIT_TYPE_CODE",
    "TOTAL_DESIGN_FLOW_NMBR",
    "STATE_WATER_BODY_NAME",
    "RAD_WBD_HUC12S",
]


def _csv(cols: list[str], rows: list[dict[str, str]]) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols)
    w.writeheader()
    for r in rows:
        w.writerow({c: r.get(c, "") for c in cols})
    return buf.getvalue()


def _exp(frs: str, huc: str, ids: str, *, flag: str = "Y", **kw: str) -> dict[str, str]:
    return {
        "REGISTRY_ID": frs,
        "NPDES_FLAG": flag,
        "FAC_DERIVED_HUC": huc,
        "FAC_COUNTY": "MERCER",
        "FAC_LAT": "40.41",
        "FAC_LONG": "-84.77",
        **kw,
    }


def _permit(nid: str, version: str, status: str, **kw: str) -> dict[str, str]:
    return {
        "EXTERNAL_PERMIT_NMBR": nid,
        "VERSION_NMBR": version,
        "PERMIT_STATUS_CODE": status,
        "FACILITY_TYPE_INDICATOR": "NON-POTW",
        "PERMIT_TYPE_CODE": "NPD",
        **kw,
    }


def _settings(
    tmp_path: Path,
    exporter: list[dict[str, str]],
    facilities: list[dict[str, str]],
    permits: list[dict[str, str]],
    *,
    exporter_cols: list[str] = _EXPORTER_COLS,
    permit_cols: list[str] = _PERMIT_COLS,
) -> Settings:
    settings = Settings(data_dir=tmp_path, hydro_offline=True)
    d = echo_bulk.cache_dir(settings)
    d.mkdir(parents=True)
    members = {
        echo_bulk.EXPORTER: {"ECHO_EXPORTER.csv": _csv(exporter_cols, exporter)},
        echo_bulk.NPDES: {
            "ICIS_FACILITIES.csv": _csv(_FAC_COLS, facilities),
            "ICIS_PERMITS.csv": _csv(permit_cols, permits),
        },
    }
    for name, files in members.items():
        with zipfile.ZipFile(d / name, "w") as zf:
            for member, text in files.items():
                zf.writestr(member, text)
        (d / f"{name}.json").write_text(
            json.dumps(
                {
                    "url": f"{echo_bulk.BASE_URL}/{name}",
                    "last_modified": "Sun, 13 Dec 2026 05:36:13 GMT",
                    "retrieved_at": "2026-12-16T20:50:39+00:00",
                    "sha256": hashlib.sha256((d / name).read_bytes()).hexdigest(),
                    "bytes": 1,
                }
            ),
            encoding="utf-8",
        )
    return settings


# Within the hydro cache window of the sidecars' retrieved_at, so a reuse is not a replay.
_NOW = datetime(2026, 12, 16, 21, 0, tzinfo=UTC)


def _fac(nid: str, frs: str, name: str = "PLANT") -> dict[str, str]:
    return {"NPDES_ID": nid, "FACILITY_UIN": frs, "FACILITY_NAME": name}


def test_membership_reads_the_latest_version_and_the_basin_huc(tmp_path: Path) -> None:
    settings = _settings(
        tmp_path,
        exporter=[
            _exp("1", "05120101", "OH0000001 OH0000002"),
            _exp("2", "05120101", "OH0000003"),
            _exp("3", "05080001", "OH0000004"),  # another basin
            _exp("4", "05120101", "OH0000005", flag="N"),  # no NPDES program
        ],
        facilities=[
            _fac("OH0000001", "1"),
            _fac("OH0000002", "1"),
            _fac("OH0000003", "2"),
            _fac("OH0000004", "3"),
            _fac("OH0000005", "4"),
        ],
        permits=[
            # effective once, terminated since: the latest version decides -> dropped
            _permit("OH0000001", "1", "EFF"),
            _permit("OH0000001", "2", "TRM"),
            # terminated once, expired now -> kept, with its status
            _permit("OH0000002", "1", "TRM"),
            _permit("OH0000002", "3", "EXP"),
            _permit("OH0000003", "1", "ADC"),
            _permit("OH0000004", "1", "EFF"),
            _permit("OH0000005", "1", "EFF"),
        ],
    )
    [res] = echo_bulk.fetch_basin_bulk("wabash", settings=settings, now=_NOW).results
    assert res.huc8 == "05120101"
    assert res.reported_count is None
    assert {(f.npdes_id, f.permit_status) for f in res.facilities} == {
        ("OH0000002", "EXP"),
        ("OH0000003", "ADC"),
    }
    assert res.fetched_at == ["2026-12-16T20:50:39+00:00"] * 2


def test_fields_map_by_name_and_unmapped_codes_stay_verbatim(tmp_path: Path) -> None:
    settings = _settings(
        tmp_path,
        exporter=[_exp("1", "05120101", "OH0025160", CWA_FORMAL_ACTION_COUNT="")],
        facilities=[_fac("OH0025160", "1", "VILLAGE OF FORT RECOVERY")],
        permits=[
            _permit(
                "OH0025160",
                "1",
                "EFF",
                FACILITY_TYPE_INDICATOR="POTW",
                PERMIT_TYPE_CODE="SIN",
                TOTAL_DESIGN_FLOW_NMBR="0.25",
                STATE_WATER_BODY_NAME="Wabash River",
                RAD_WBD_HUC12S="051201010102:Stoney Creek-Wabash River",
            )
        ],
    )
    [res] = echo_bulk.fetch_basin_bulk("wabash", settings=settings, now=_NOW).results
    [fac] = res.facilities
    assert fac.is_potw
    assert fac.name == "VILLAGE OF FORT RECOVERY"
    assert fac.frs_registry_id == "1"
    assert fac.permit_type == "SIN"  # no observed live description: kept as the code
    assert fac.design_flow_mgd == 0.25
    assert fac.receiving_water == "WABASH RIVER"
    assert fac.huc12 == "051201010102"
    assert fac.informal_enf_count is None  # a blank count stays null, never read as 0
    assert fac.formal_enf_count is None
    assert fac.npdes_ids_all is None  # the Exporter's association list is not used


def test_npd_maps_to_the_individual_permit_description_dedup_ranks_on() -> None:
    assert echo_bulk.PERMIT_TYPE_DESC["NPD"] == echo._INDIVIDUAL_PERMIT


def test_written_inventory_names_the_bulk_source(tmp_path: Path) -> None:
    settings = _settings(
        tmp_path,
        exporter=[_exp("1", "05120101", "OH0025160")],
        facilities=[_fac("OH0025160", "1")],
        permits=[_permit("OH0025160", "1", "EXP", FACILITY_TYPE_INDICATOR="POTW")],
    )
    pull = echo_bulk.fetch_basin_bulk("wabash", settings=settings, now=_NOW)
    paths = echo.write_inventory(
        pull.results,
        tmp_path / "out",
        basin=echo.WABASH,
        settings=settings,
        source=echo_bulk.SOURCE,
        extra_caveats=echo_bulk.CAVEATS,
        pull_extra=pull.pull_extra,
        scopes=(echo_bulk.SCOPE_ALL, echo_bulk.SCOPE_POTW),
        generic_caveats=echo_bulk.GENERIC_CAVEATS,
    )
    doc = yaml.safe_load(paths["potw"].read_text(encoding="utf-8"))
    assert doc["meta"]["source"] == echo_bulk.SOURCE
    assert doc["meta"]["pull"] == {
        "retrieved": "2026-12-16",
        "replayed": False,
        "published": {echo_bulk.EXPORTER: "2026-12-13", echo_bulk.NPDES: "2026-12-13"},
    }
    assert set(echo_bulk.CAVEATS) <= set(doc["meta"]["caveats"])
    assert doc["meta"]["scope"] == echo_bulk.SCOPE_POTW
    assert not any("CWPFacilityTypeIndicator" in c for c in doc["meta"]["caveats"])
    assert doc["facilities"][0]["permit_status"] == "EXP"
    counts = yaml.safe_load(paths["counts"].read_text(encoding="utf-8"))
    assert counts["huc_counts"][0]["reported_count"] is None


def test_a_live_row_carries_no_permit_status_key() -> None:
    fac = echo.Facility.from_row({"CWPName": "X", "SourceID": "OH1"}, queried_huc8="05120101")
    assert "permit_status" not in echo.facility_record(fac, basin=echo.WABASH)


def test_offline_with_no_cached_file_refuses(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path, hydro_offline=True)
    with pytest.raises(HydroOfflineError, match=r"echo_exporter\.zip"):
        echo_bulk.fetch_basin_bulk("wabash", settings=settings, now=_NOW)


def test_a_missing_column_is_named_not_read_as_blank(tmp_path: Path) -> None:
    cols = [c for c in _EXPORTER_COLS if c != "FAC_DERIVED_HUC"]
    settings = _settings(tmp_path, [], [], [], exporter_cols=cols)
    with pytest.raises(echo_bulk.EchoBulkError, match="FAC_DERIVED_HUC"):
        echo_bulk.fetch_basin_bulk("wabash", settings=settings, now=_NOW)


def test_every_consumed_permit_column_is_required(tmp_path: Path) -> None:
    """An absent POTW indicator must refuse, not emit an empty POTW inventory."""
    cols = [c for c in _PERMIT_COLS if c != "FACILITY_TYPE_INDICATOR"]
    settings = _settings(tmp_path, [], [], [], permit_cols=cols)
    with pytest.raises(echo_bulk.EchoBulkError, match="FACILITY_TYPE_INDICATOR"):
        echo_bulk.fetch_basin_bulk("wabash", settings=settings, now=_NOW)


def test_secondaries_are_only_selected_permits(tmp_path: Path) -> None:
    settings = _settings(
        tmp_path,
        exporter=[_exp("1", "05120101", "OH1 OH2 OH3")],
        facilities=[_fac("OH1", "1"), _fac("OH2", "1"), _fac("OH3", "1")],
        permits=[
            _permit("OH1", "1", "EFF"),
            _permit("OH2", "1", "EFF", PERMIT_TYPE_CODE="GPC"),
            _permit("OH3", "1", "TRM"),
        ],
    )
    pull = echo_bulk.fetch_basin_bulk("wabash", settings=settings, now=_NOW)
    [fac] = echo.deduplicate(pull.results)
    rec = echo.facility_record(fac, basin=echo.WABASH)
    assert rec["npdes_id"] == "OH1"
    assert rec["npdes_ids_secondary"] == ["OH2"]  # OH3 was terminated: never listed


def test_a_tampered_archive_is_refused(tmp_path: Path) -> None:
    settings = _settings(tmp_path, [], [], [])
    with (echo_bulk.cache_dir(settings) / echo_bulk.NPDES).open("ab") as fh:
        fh.write(b"x")
    with pytest.raises(echo_bulk.EchoBulkError, match="sha256"):
        echo_bulk.fetch_basin_bulk("wabash", settings=settings, now=_NOW)


def test_a_reused_archive_past_the_cache_window_reads_as_replayed(tmp_path: Path) -> None:
    settings = _settings(tmp_path, [], [], [])
    fresh = echo_bulk.fetch_basin_bulk("wabash", settings=settings, now=_NOW)
    later = datetime(2027, 3, 1, tzinfo=UTC)
    old = echo_bulk.fetch_basin_bulk("wabash", settings=settings, now=later)
    assert not fresh.results[0].replayed
    assert old.results[0].replayed
    assert echo.pull_provenance(old.results)["replayed"] is True


def test_refresh_is_refused_offline(tmp_path: Path) -> None:
    settings = _settings(tmp_path, [], [], [])
    with pytest.raises(HydroOfflineError, match="refresh"):
        echo_bulk.fetch_basin_bulk("wabash", settings=settings, refresh=True, now=_NOW)


def test_many_basins_in_one_pass_equal_each_basin_alone(tmp_path: Path) -> None:
    # One pass over each member for many basins must change the cost, never a row. The data
    # carries the cases a union could get wrong: a basin that overlaps both others (each gets
    # the shared HUC-8), an ICIS permit filed twice under FRS ids in DIFFERENT basins (each
    # basin keeps its own last row, as a lone pull would), a permit whose latest version is
    # terminated, and a permit with no ICIS_PERMITS row at all.
    wabash, lst = "05120101", "05090103"
    settings = _settings(
        tmp_path,
        exporter=[
            _exp("1", wabash, ""),
            _exp("2", lst, ""),
            _exp("3", lst, "", FAC_COUNTY="SCIOTO"),
            _exp("9", "05080001", ""),  # in no basin asked for
        ],
        facilities=[
            _fac("OH0000001", "1", "WABASH PLANT"),
            _fac("OH0000002", "2", "LST PLANT"),
            _fac("OH0000003", "1", "FILED IN WABASH"),
            _fac("OH0000003", "3", "FILED AGAIN IN LST"),
            _fac("OH0000004", "2", "NO PERMIT ROW"),
            _fac("OH0000009", "9", "ELSEWHERE"),
        ],
        permits=[
            _permit("OH0000001", "1", "EFF", FACILITY_TYPE_INDICATOR="POTW"),
            _permit("OH0000002", "2", "TRM"),
            _permit("OH0000002", "1", "EFF"),  # an older version listed after the latest
            _permit("OH0000003", "1", "ADC", TOTAL_DESIGN_FLOW_NMBR="1.5"),
            _permit("OH0000009", "1", "EFF"),
        ],
    )
    both = echo.Basin(
        slug="both",
        huc8s={wabash: "Upper Wabash", lst: "Little Scioto-Tygarts"},
        watershed="test",
        subject="test",
        file_stem="both-wwtp",
    )
    basins: list[echo.Basin | str] = ["wabash", "little-scioto-tygarts", both]

    together = echo_bulk.fetch_basins_bulk(basins, settings=settings, now=_NOW)
    alone = [echo_bulk.fetch_basin_bulk(b, settings=settings, now=_NOW) for b in basins]

    assert [p.results for p in together] == [p.results for p in alone]
    assert [p.pull_extra for p in together] == [p.pull_extra for p in alone]
    # ...and the cases above did what they say, so the equality is not vacuous.
    rows = {
        p.results[0].huc8 if len(p.results) == 1 else "both": {
            (f.npdes_id, f.name) for r in p.results for f in r.facilities
        }
        for p in together
    }
    assert rows[wabash] == {("OH0000001", "WABASH PLANT"), ("OH0000003", "FILED IN WABASH")}
    assert rows[lst] == {("OH0000003", "FILED AGAIN IN LST")}
    assert rows["both"] == {
        ("OH0000001", "WABASH PLANT"),
        ("OH0000003", "FILED AGAIN IN LST"),
    }


def test_many_basins_read_each_member_once(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings = _settings(
        tmp_path,
        exporter=[_exp("1", "05120101", "")],
        facilities=[_fac("OH0000001", "1")],
        permits=[_permit("OH0000001", "1", "EFF")],
    )
    reads: list[str] = []
    real = echo_bulk._rows

    def counting(
        archive: echo_bulk.Archive, member: str, needed: tuple[str, ...]
    ) -> Iterator[dict[str, str]]:
        reads.append(member)
        return real(archive, member, needed)

    monkeypatch.setattr(echo_bulk, "_rows", counting)
    echo_bulk.fetch_basins_bulk(["wabash", "little-scioto-tygarts"], settings=settings, now=_NOW)
    assert sorted(reads) == ["ECHO_EXPORTER.csv", "ICIS_FACILITIES.csv", "ICIS_PERMITS.csv"]
