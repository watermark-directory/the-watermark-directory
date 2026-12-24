"""The reader for USGS's published Ohio low-flow table (SIR 2024-5075, table 1.1)."""

from __future__ import annotations

from pathlib import Path

import pytest

from watermark.hydrology.published_low_flow import (
    ANNUAL_PERIOD,
    read_published_low_flow,
    table_path,
)

_DATA = Path(__file__).resolve().parents[1] / "data"
_EM = "\u2014"
_EN = "\u2013"


def _header(gage: str = "01234567", sep: str = _EM) -> str:
    cell = (
        f"{gage}{sep}Test Creek at Testville OH{_EM}Statistics based on water years: "
        f"1975{_EN}2020\nHarmonic mean flow: 5.07 ft3/s{_EM}Average streamflow: 1,280 ft3/s"
        f"{_EM}Minimum daily streamflow: 0.00 ft3/s"
    )
    return f'"{cell}"' + "," * 19


def _rows(period: str, base: int) -> list[str]:
    first = f"{period}," + ",".join(["1"] * 13) + f",1,{base},{base + 1},{base + 2},0,0"
    rest = [
        "," * 14 + f"{days},{base + i},{base + i + 1},{base + i + 2},0,0"
        for i, days in enumerate((7, 30, 90), start=10)
    ]
    return [first, *rest]


def _table(tmp_path: Path, *lines: str) -> Path:
    preamble = ["Table 1.1. Title" + "," * 19, "[headnote]" + "," * 19, "," * 19, "," * 19]
    path = tmp_path / "table.csv"
    path.write_bytes("\r\n".join([*preamble, *lines, ""]).encode("cp1252"))
    return path


def test_the_committed_table_reads_whole() -> None:
    gages = read_published_low_flow(table_path(_DATA))

    assert len(gages) == 108
    assert all(set(g.low_flow_cfs) == {"1", "7", "30", "90"} for g in gages.values())
    # One gage is printed with a spaced en dash after its number; two carry 15-digit numbers.
    assert gages["04208502"].name == "Big Creek at Cleveland OH"
    assert sorted(len(g) for g in gages)[-2:] == [15, 15]


def test_the_committed_table_gives_limas_gage_as_printed() -> None:
    ottawa = read_published_low_flow(table_path(_DATA))["04187100"]

    assert ottawa.name == "Ottawa River at Lima OH"
    assert ottawa.water_years == f"1989{_EN}1999, 2010{_EN}2020"
    assert (ottawa.harmonic_mean_cfs, ottawa.average_cfs) == ("5.07", "128")
    assert ottawa.minimum_daily_cfs == "0.00"  # the publisher's string, not a float
    assert ottawa.low_flow(7, 10) == "0.24" and ottawa.low_flow(1, 10) == "0"
    assert ottawa.low_flow(7, 3) is None and ottawa.low_flow(14, 10) is None


def test_only_the_april_to_march_year_is_kept(tmp_path: Path) -> None:
    path = _table(
        tmp_path,
        _header(),
        *_rows(ANNUAL_PERIOD, 100),
        *_rows(f"May{_EN}November", 500),
    )
    gage = read_published_low_flow(path)["01234567"]

    assert gage.low_flow(1, 2) == "100" and gage.low_flow(7, 10) == "112"
    assert gage.average_cfs == "1,280"
    assert "500" not in {v for row in gage.low_flow_cfs.values() for v in row.values()}


@pytest.mark.parametrize(
    ("lines", "message"),
    [
        (["a,b,c"], "3 cells, expected 20"),
        (["April\u2013March," + "," * 18], "before any gage header"),
        ([_header().replace("Harmonic mean flow", "Mean flow")], "unreadable gage header"),
        ([_header(), _header()], "appears twice"),
        ([_header(), "Notes," + "," * 18], "unexpected row label"),
        ([_header(), "," * 14 + "7,1,1,1,1,1"], "no period or days"),
        ([_header(), *_rows(ANNUAL_PERIOD, 1), "," * 14 + "14,1,1,1,1,1"], "no period or days"),
        ([], "no gage found"),
    ],
    ids=[
        "width",
        "headless",
        "header",
        "duplicate",
        "label",
        "orphan-row",
        "unknown-days",
        "empty",
    ],
)
def test_a_row_the_reader_cannot_place_raises(
    tmp_path: Path, lines: list[str], message: str
) -> None:
    """The bytes are pinned by sha256, so an unplaceable row is a change to the source."""
    with pytest.raises(ValueError, match=message):
        read_published_low_flow(_table(tmp_path, *lines))
