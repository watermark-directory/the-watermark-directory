"""Ohio's CRA / enterprise zone / TIF registers: the connector, the scope, the site matches.

The connector's traps all return a full, well-formed, wrong table, so most of these tests hand it
one and check that it refuses. Real rows come from recorded pulls of three counties.
"""

from __future__ import annotations

import csv
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import ValidationError
from typer.testing import CliRunner

from watermark.cli import app
from watermark.config import Settings
from watermark.connectors import CacheTrace, OfflineError
from watermark.economics import local_incentives as li
from watermark.economics.connectors import odod_local_incentives as odod
from watermark.sites import SITES
from watermark.yamlio import safe_load

REPO_ROOT = Path(__file__).resolve().parents[1]
DATASET = REPO_ROOT / "data" / "reference" / li.DATASET_DIR
COUNTIES = ("Clark", "Clinton", "Erie")
CMH01 = "046-24-001"


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    """Fixtures only: an empty data dir, so a developer's warm cache cannot stand in for them."""
    return Settings(
        data_dir=tmp_path,
        econ_offline=True,
        econ_fixtures_dir=REPO_ROOT / "tests" / "fixtures" / "economics",
    )


def _serve(monkeypatch: pytest.MonkeyPatch, sheets: Any) -> None:
    """Make every pull return ``sheets`` (a dict, or a function of the filters)."""

    def fake(
        view: odod.View, filters: Mapping[str, str], names: Sequence[str], settings: Settings
    ) -> tuple[dict[str, list[list[str]]], CacheTrace]:
        found = sheets(filters) if callable(sheets) else sheets
        return found, CacheTrace(origin="live", fetched_at="2026-12-23T00:00:00+00:00", ttl_hours=1)

    monkeypatch.setattr(odod, "_pull", fake)


def _rows(name: str) -> list[dict[str, str]]:
    with (DATASET / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


# --- the recorded pulls ----------------------------------------------------------------------
def test_cra_rows_and_count(settings: Settings) -> None:
    rows, pull = odod.fetch_cra(counties=COUNTIES, settings=settings)
    assert pull.data_date == "2026-12-17"
    assert pull.rows_returned == len(rows) == 16
    assert pull.shortfall == 0
    # Clinton County files nothing: the filter asked for it and the answer is an absence.
    assert {row.county for row in rows} == {"Clark", "Erie"}


def test_blank_and_zero_stay_distinct(settings: Settings) -> None:
    (report,) = odod.fetch_ez_annual_reports(CMH01, [2024, 2025], settings=settings)
    assert report.report_year == 2025  # 2024 has no report, and none is invented
    assert report.tax_paid_cy_real_property == 90671
    assert report.tax_forgone_cy_real_property == 0
    assert report.tax_forgone_cy_personal_property is None


def test_cra_report_year_is_recovered_per_row(settings: Settings) -> None:
    rows, _ = odod.fetch_cra(counties=COUNTIES, settings=settings)
    years = odod.fetch_cra_report_years([2021, 2022], counties=COUNTIES, settings=settings)
    assert set(years.values()) == {2022}
    assert set(years) < {row.key for row in rows}  # some rows carry no year at all


def test_ez_lists_every_report_year_and_drops_the_total_line(settings: Settings) -> None:
    rows, pull = odod.fetch_ez(counties=COUNTIES, settings=settings)
    assert CMH01 in {row.agreement_number for row in rows}  # invisible in the default 2021 view
    assert "Grand Total" not in {row.zone_number for row in rows}
    assert len(rows) == 44
    assert (pull.workbook_count, pull.comparable_count) == (43, 43)


def test_ez_terms_come_from_one_report_year(settings: Settings) -> None:
    terms = odod.fetch_ez_terms([CMH01, "407-26-01"], [2025, 2026], settings=settings)
    by_number = {row.agreement_number: (year, row) for year, row in terms}
    year, row = by_number[CMH01]
    assert year == 2026
    assert (row.rate_real_property, row.term_real_property) == (100, 15)
    assert row.investment_new_construction == 413_292_000
    assert row.exemptions_new_construction is None


def test_tif_rows_carry_no_money(settings: Settings) -> None:
    rows, pull = odod.fetch_tif(counties=COUNTIES, settings=settings)
    assert pull.shortfall == 0
    aligned = [row for row in rows if "Aligned" in (row.project_name or "")]
    assert [(r.date, r.tif_incentive_rate, r.tif_incentive_term) for r in aligned] == [
        ("2023-12-19", 100, 30)
    ]


def test_an_unrecorded_pull_is_an_offline_error(settings: Settings) -> None:
    with pytest.raises(OfflineError):
        odod.fetch_cra(counties=["Allen"], settings=settings)


# --- the traps -------------------------------------------------------------------------------
def test_an_ignored_county_filter_is_refused(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    sheets, _ = odod._pull(
        odod.TIF_VIEW,
        {"County": ",".join(COUNTIES)},
        (odod._TIF_ROWS, odod._TIF_DATE, odod._TIF_MAP),
        settings,
    )
    _serve(monkeypatch, sheets)
    with pytest.raises(odod.OdodIncentivesError, match="ignored the county filter"):
        odod.fetch_tif(counties=["Clark"], settings=settings)


def test_an_ignored_report_year_filter_is_refused(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    sheets, _ = odod._pull(
        odod.CRA_VIEW,
        {"County": ",".join(COUNTIES)},
        (odod._CRA_ROWS, odod._CRA_DATE, odod._CRA_COUNT),
        settings,
    )
    _serve(monkeypatch, sheets)
    with pytest.raises(odod.OdodIncentivesError, match="ignored the report-year filter"):
        odod.fetch_cra_report_years([2021, 2022], settings=settings)


@pytest.mark.parametrize("shown", [["", "2024", "2025"], ["", "2021"], []])
def test_ez_terms_refuse_a_year_they_did_not_ask_for(
    settings: Settings, monkeypatch: pytest.MonkeyPatch, shown: list[str]
) -> None:
    _serve(monkeypatch, {odod._EZ_TERMS: [], odod._EZ_YEAR: [["", "STR Latest Year"], shown]})
    with pytest.raises(odod.OdodIncentivesError, match="summed over years"):
        odod.fetch_ez_terms([CMH01], [2025], settings=settings)


def test_a_dropped_column_is_named(settings: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    _serve(monkeypatch, {odod._TIF_ROWS: [["Project Name"], ["x"]], odod._TIF_DATE: [["1/1/2026"]]})
    with pytest.raises(odod.OdodIncentivesError, match="TIF Incentive Rate"):
        odod.fetch_tif(settings=settings)


def test_columns_are_read_by_name_not_position() -> None:
    header = [str(f.validation_alias) for f in odod.TifRow.model_fields.values()]
    values = ["" for _ in header]
    values[header.index("Project Name")] = "A TIF"
    forward = odod._records(odod.TifRow, [header, values])
    backward = odod._records(odod.TifRow, [header[::-1], values[::-1]])
    assert forward == backward
    assert forward[0].project_name == "A TIF"


@pytest.mark.parametrize(
    ("raw", "value"),
    [("", None), (" ", None), ("0", 0), ("$0.00", 0), ("$1,234", 1234), ("37.5", 37.5)],
)
def test_figures_as_published(raw: str, value: float | None) -> None:
    assert odod.TifRow(tif_incentive_rate=raw).tif_incentive_rate == value


@pytest.mark.parametrize("raw", ["~5", "N/A", "1 to 5"])
def test_an_unreadable_figure_is_an_error_not_a_blank(raw: str) -> None:
    with pytest.raises(ValidationError, match="not a number"):
        odod.TifRow(tif_incentive_rate=raw)


# --- scope -----------------------------------------------------------------------------------
def test_scope_is_the_registry(monkeypatch: pytest.MonkeyPatch) -> None:
    counties = odod.network_counties()
    assert counties["Allen"]["sites"] == ["lima"]  # Ohio's Allen County, never Fort Wayne's
    assert "Richland" in counties  # Mansfield's profile omits the state
    assert "Delaware" not in counties
    new = SimpleNamespace(rsei_fips="39041", county_name="Delaware County, OH")
    monkeypatch.setitem(SITES, "a-new-site", new)
    assert odod.network_counties()["Delaware"]["sites"] == ["a-new-site"]


def test_a_blank_county_is_placed_by_area_number_or_left_unplaced() -> None:
    counties = odod.network_counties()
    cra = odod.CraRow(area_number="099-17036-204")
    assert odod.place_row(cra, counties) == ("Mahoning", "area-number-prefix")
    elsewhere = odod.CraRow(area_number="159-39032-287")  # Union County
    assert odod.place_row(elsewhere, counties) == (None, "area-number-prefix")
    assert odod.place_row(odod.TifRow(project_name="use next"), counties) == (None, "none")


# --- the reviewed matches --------------------------------------------------------------------
@pytest.fixture
def registers(settings: Settings) -> li.Registers:
    cra, cra_pull = odod.fetch_cra(counties=COUNTIES, settings=settings)
    ez, ez_pull = odod.fetch_ez(counties=COUNTIES, settings=settings)
    tif, tif_pull = odod.fetch_tif(counties=COUNTIES, settings=settings)
    return li.Registers(
        cra=cra,
        cra_years=[None] * len(cra),
        ez=ez,
        ez_terms=[],
        ez_reports=[],
        tif=tif,
        pulls={"cra": cra_pull, "ez": ez_pull, "tif": tif_pull},
    )


def _miss(**fields: Any) -> li.InstrumentMatch:
    return li.InstrumentMatch.model_validate(
        {
            "site": "s",
            "instrument": "I",
            "instrument_file": "f",
            "register": "ez",
            "status": "not_found",
            "basis": "b",
            **fields,
        }
    )


def test_the_three_matches_hold_against_the_recorded_registers(registers: li.Registers) -> None:
    matched = [m for m in li.load_matches(DATASET / li.MATCH_FILE) if m.status == "matched"]
    assert sorted(m.site for m in matched) == ["sandusky", "springfield", "wilmington"]
    assert li.check_matches(registers, matched) == []


def test_a_match_whose_row_moved_refuses(registers: li.Registers) -> None:
    springfield = next(
        m for m in li.load_matches(DATASET / li.MATCH_FILE) if m.site == "springfield"
    )
    moved = springfield.model_copy(update={"row": {**springfield.row, "company_name": "Other"}})
    with pytest.raises(li.MatchError, match="this pull has 0"):
        li.check_matches(registers, [moved])


def test_a_miss_the_state_has_since_filed_is_news(registers: li.Registers) -> None:
    here = _miss(search_text=["cmh01"], county="Clark")
    assert "CMH01 Holdings Inc." in li.check_matches(registers, [here])[0]
    elsewhere = _miss(search_text=["cmh01"], county="Erie", search_scope="county")
    assert li.check_matches(registers, [elsewhere]) == []


def test_an_area_that_gains_a_row_is_news(registers: li.Registers) -> None:
    area = registers.cra[0].area_number
    now = len(li.area_rows(registers, str(area)))
    fields: dict[str, Any] = {"register": "cra", "county": "Clark", "search_area": area}
    assert li.check_matches(registers, [_miss(area_rows_at_review=now, **fields)]) == []
    assert li.check_matches(registers, [_miss(area_rows_at_review=now + 1, **fields)])


def test_a_miss_in_a_county_that_stopped_reporting_is_news(registers: li.Registers) -> None:
    silent = _miss(search_text=["nobody"], county="Allen")
    assert "no row for Allen County" in li.check_matches(registers, [silent])[0]


@pytest.mark.parametrize("text", [None, "", "meta: {}", "matches: []"])
def test_a_match_file_that_checks_nothing_is_refused(tmp_path: Path, text: str | None) -> None:
    path = tmp_path / li.MATCH_FILE
    if text is not None:
        path.write_text(text, encoding="utf-8")
    with pytest.raises(li.MatchError):
        li.load_matches(path)


def test_a_verdict_must_say_what_it_rests_on() -> None:
    with pytest.raises(ValidationError, match="names what was searched"):
        _miss()
    with pytest.raises(ValidationError, match="names its row"):
        _miss(status="matched")


def test_the_command_does_not_write_past_a_lost_match(
    registers: li.Registers, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    empty = registers.model_copy(update={"tif": []})
    monkeypatch.setattr(li, "pull_registers", lambda *a, **k: empty)
    result = CliRunner().invoke(app, ["local-incentives", "--out", str(tmp_path / "out")])
    assert result.exit_code == 1
    assert "Not written" in result.output
    assert not (tmp_path / "out").exists()


# --- the committed dataset ---------------------------------------------------------------------
def test_writing_is_deterministic_and_keeps_unplaced_rows(
    registers: li.Registers, tmp_path: Path
) -> None:
    stray = odod.TifRow(project_name="no county")
    zero = odod.TifRow(project_name="no county", tif_incentive_rate=0)  # differs only in 0 / blank
    registers = registers.model_copy(update={"tif": [*registers.tif, stray, zero]})
    first = li.write_dataset(registers, tmp_path / "a")
    reordered = registers.model_copy(update={"tif": registers.tif[::-1]})
    second = li.write_dataset(reordered, tmp_path / "b")
    assert [p.read_bytes() for p in first] == [p.read_bytes() for p in second]
    assert ",none,no county," in (tmp_path / "a" / "tif.csv").read_text(encoding="utf-8")


def test_committed_counts_reconcile_with_the_pull_record() -> None:
    record = safe_load((DATASET / "pull.yaml").read_text(encoding="utf-8"))
    for name in ("cra", "ez", "tif"):
        rows = _rows(f"{name}.csv")
        assert len(rows) == record["registers"][name]["rows_committed"]
        per_county = Counter(row["network_county"] for row in rows)
        for county, entry in record["counties"].items():
            assert entry[name] == per_county[county], (name, county)
    assert record["registers"]["cra"]["shortfall"] == 0
    assert record["registers"]["ez"]["shortfall"] == 0


def test_committed_matches_agree_with_the_committed_rows() -> None:
    """The match file's claims, re-read off the CSVs a reader would open."""
    names = {"cra": "company_name", "ez": "company_name", "tif": "project_name"}
    for match in li.load_matches(DATASET / li.MATCH_FILE):
        assert (REPO_ROOT / "data" / match.instrument_file).is_file()
        if match.register_name is None:
            continue
        rows = _rows(f"{match.register_name}.csv")
        if match.status == "matched":
            hits = [r for r in rows if all(r[k] == str(v) for k, v in match.row.items())]
            assert len(hits) == 1, match.site
        elif match.status == "not_found":
            in_county = [r for r in rows if r["network_county"] == match.county]
            assert in_county, f"{match.site}: a miss needs a county that reports"
            named = [
                r
                for r in (in_county if match.search_scope == "county" else rows)
                if any(t in r[names[match.register_name]].lower() for t in match.search_text)
            ]
            assert named == []


def test_every_verdict_site_is_covered() -> None:
    sites = {m.site for m in li.load_matches(DATASET / li.MATCH_FILE)}
    registers = REPO_ROOT.glob("data/extracted/*/incentive-instruments.yaml")
    assert sites == {path.parent.name for path in registers}
