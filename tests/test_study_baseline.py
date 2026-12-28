"""The study's place baselines (#2419): what a chapter says about the place, project or not.

A baseline is the second answer a study chapter gives. These tests pin the three rules it is
held to: it never reads the facility, it never moves a verdict (so the ``inquiry`` readiness
domain cannot rise on it), and a thin record is a stated gap with no figures.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from watermark.hydrology.published_low_flow import GageLowFlow
from watermark.site import study_baseline
from watermark.site.feeds import (
    StudyBaseline,
    StudyBaselineColumn,
    StudyBaselineTable,
    StudyGap,
    StudyStat,
)
from watermark.site.impact_study import build_impact_study
from watermark.site.readiness import _inquiry_state
from watermark.site.study_baseline import (
    BASELINES,
    CountyIncentives,
    PlaceRecords,
    build_study_baselines,
    load_place_records,
)
from watermark.sites import SITES

_DATA = Path(__file__).resolve().parents[1] / "data"

_PROJECT_CHAPTERS = (
    "water-supply",
    "heat",
    "groundwater",
    "stormwater",
    "air",
    "fiscal",
    "balance",
)


def _reporter(name: str, air: float, *, city: str = "Testville", **extra: Any) -> dict[str, Any]:
    return {
        "name": name,
        "city": city,
        "pounds_by_media": {"air": air, "water": 5.0},
        "first_year": 1990,
        "last_year": 2020,
        **extra,
    }


def _rsei(*facilities: dict[str, Any]) -> dict[str, Any]:
    return {
        "meta": {"source": "EPA RSEI vTEST"},
        "county_name": "Test County, OH",
        "facilities": list(facilities),
    }


def _stat(label: str = "A figure") -> StudyStat:
    return StudyStat(label=label, value="1", evidence="verified", basis="grounded", source="S")


# --- the air baseline ----------------------------------------------------------------------


def test_air_baseline_reads_the_countys_reported_air_releases() -> None:
    rsei = _rsei(
        _reporter("SMALL", 10.4),
        _reporter("BIG", 2000.5, city="Elsewhere", first_year=1988, last_year=2022),
        _reporter("WATER ONLY", 0.0),
    )
    b = build_study_baselines({"rsei": rsei})["air"]

    assert b.status == "partial"  # toxics only: the scope is stated, never rounded up to data
    assert len(b.status_reasons) == 1 and "Toxics Release Inventory" in b.status_reasons[0]
    by = {s.label: s for s in b.stats}
    assert by["Facilities reporting air releases"].value == "2"
    assert by["Facilities reporting air releases"].unit == "of 3 TRI reporters"
    assert by["Reported air releases"].value == "2,011"  # 2010.9 lb, to the whole pound
    assert by["Reported air releases"].sub == "summed over reporting years 1988\u20132022"
    assert list(by) == ["Facilities reporting air releases", "Reported air releases"]
    assert b.table is not None and b.table.rows[0] == ["BIG", "Elsewhere", "2,001"]
    # Every figure is a reported one, tagged and cited to the inventory it came from.
    assert all(s.evidence == "verified" and s.basis == "grounded" for s in b.stats)
    assert all(s.source == "EPA RSEI vTEST" for s in b.stats)
    assert b.sources == ["EPA RSEI vTEST — Test County, OH"]
    assert b.gaps == []
    assert b.caveats  # reported pounds are not a concentration; the reader is told


def test_air_baseline_table_is_the_largest_reporters_and_says_how_many() -> None:
    rsei = _rsei(*(_reporter(f"PLANT {i}", float(i * 100)) for i in range(1, 8)))
    table = build_study_baselines({"rsei": rsei})["air"].table

    assert table is not None
    assert table.caption == "The 5 largest of 7 air reporters"
    assert [r[0] for r in table.rows] == [f"PLANT {i}" for i in (7, 6, 5, 4, 3)]
    assert table.rows[0] == ["PLANT 7", "Testville", "700"]
    assert [c.numeric for c in table.columns] == [False, False, True]


def test_air_baseline_with_no_air_reporters_states_the_count_and_invents_no_rows() -> None:
    b = build_study_baselines({"rsei": _rsei(_reporter("WATER ONLY", 0.0))})["air"]

    assert b.status == "partial"
    assert [s.label for s in b.stats] == ["Facilities reporting air releases"]
    assert b.stats[0].value == "0" and b.stats[0].unit == "of 1 TRI reporters"
    assert b.table is None


@pytest.mark.parametrize(
    "payloads",
    [{}, {"rsei": None}, {"rsei": _rsei()}, {"rsei": []}],
    ids=["absent", "null", "no-facilities", "wrong-shape"],
)
def test_air_baseline_without_the_inventory_is_a_stated_gap(payloads: dict[str, Any]) -> None:
    b = build_study_baselines(payloads)["air"]

    assert b.status == "gap"
    assert b.stats == [] and b.table is None and b.sources == []
    assert len(b.gaps) == 1
    gap = b.gaps[0]
    # The three-line grammar: "Computing it requires ___" takes a noun phrase.
    assert gap.would_screen and gap.producer
    assert not gap.missing_record.lower().startswith("no ")
    assert b.status_reasons == [gap.missing_record]


# --- the water-supply baseline -------------------------------------------------------------


def _series(**by_year: float | None) -> list[dict[str, Any]]:
    return [
        {"year": int(y[1:]), "total_mg": v, "count": 1, "monthly_mg": {}}
        for y, v in by_year.items()
    ]


def _withdrawer(
    name: str,
    *,
    use: str = "Industry",
    status: str = "Active",
    ground: list[dict[str, Any]] | None = None,
    surface: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "name": name,
        "primary_use_type": use,
        "status": status,
        "ground_water": ground or [],
        "surface_water": surface or [],
        "returns": [],
    }


def _register(*facilities: dict[str, Any]) -> dict[str, Any]:
    rows = facilities or (
        _withdrawer("CITY PWS", use="Public", surface=_series(y2023=900.0, y2024=1000.04)),
        _withdrawer("QUARRY", ground=_series(y2023=200.0, y2024=250.5)),
        _withdrawer("CLOSED PLANT", status="Inactive"),
    )
    return {"meta": {"county": "Test", "state": "OH"}, "facilities": list(rows)}


def _water(register: dict[str, Any] | None, *, state_fips: str = "39") -> StudyBaseline:
    place = PlaceRecords(county_name="Test County, OH", state_fips=state_fips, withdrawals=register)
    return build_study_baselines({}, place)["water-supply"]


def test_water_baseline_reads_the_countys_registered_withdrawals() -> None:
    b = _water(_register())

    assert b.status == "partial"  # what is taken, never what the source can yield
    assert len(b.status_reasons) == 1 and "withdrawals only" in b.status_reasons[0]
    by = {s.label: s for s in b.stats}
    assert list(by) == [
        "Facilities registered to withdraw water",
        "Reported withdrawal, 2024",
        "Public water systems, 2024",
    ]
    assert by["Facilities registered to withdraw water"].value == "2"
    assert by["Facilities registered to withdraw water"].unit == "active, of 3 registered"
    assert by["Reported withdrawal, 2024"].value == "1,250.5"
    assert by["Reported withdrawal, 2024"].sub == (
        "ground 250.5 · surface 1,000.0 · 2 facilities reporting"
    )
    assert by["Public water systems, 2024"].value == "1,000.0"
    assert by["Public water systems, 2024"].sub == "1 system · ground 0.0 · surface 1,000.0"
    assert all(s.evidence == "verified" and s.basis == "grounded" for s in b.stats)
    assert b.sources and "R.C. 1521.16" in b.sources[0] and "Test County, OH" in b.sources[0]
    assert b.table is not None
    assert b.table.caption == "Every withdrawal reported for 2024"
    assert b.table.rows == [
        ["CITY PWS", "Public", "surface", "1,000.0"],
        ["QUARRY", "Industry", "ground", "250.5"],
    ]
    assert b.gaps == [] and b.caveats


def test_water_baseline_does_not_total_a_year_still_being_filed() -> None:
    # Three registrants filed for 2023; one has filed for 2024 so far. 2024's total would
    # read as a two-thirds drop in the county's withdrawals, so the baseline stays on 2023.
    register = _register(
        _withdrawer("A", ground=_series(y2023=100.0, y2024=110.0)),
        _withdrawer("B", ground=_series(y2023=100.0)),
        _withdrawer("C", surface=_series(y2023=100.0)),
    )
    labels = [s.label for s in _water(register).stats]
    assert "Reported withdrawal, 2023" in labels
    assert not any("2024" in label for label in labels)


def test_water_baseline_treats_a_blank_report_as_no_report() -> None:
    register = _register(
        _withdrawer("FILED", ground=_series(y2024=40.0)),
        _withdrawer("BLANK", ground=_series(y2024=None)),
    )
    by = {s.label: s for s in _water(register).stats}
    assert by["Reported withdrawal, 2024"].sub.endswith("1 facility reporting")  # type: ignore[union-attr]


def test_water_baseline_with_registrations_and_no_reports_states_the_count_only() -> None:
    b = _water(_register(_withdrawer("NEVER FILED")))

    assert b.status == "partial"
    assert [s.label for s in b.stats] == ["Facilities registered to withdraw water"]
    assert b.table is None


def test_water_baseline_names_the_largest_withdrawers_and_says_how_many() -> None:
    register = _register(
        *(_withdrawer(f"W{i}", ground=_series(y2024=float(i * 10))) for i in range(1, 8)),
        _withdrawer("ZERO", ground=_series(y2024=0.0)),
    )
    table = _water(register).table

    assert table is not None
    assert table.caption == "The 5 largest of 7 withdrawals reported for 2024"  # ZERO took none
    assert [r[0] for r in table.rows] == ["W7", "W6", "W5", "W4", "W3"]


@pytest.mark.parametrize(
    "register", [None, {"meta": {}, "facilities": []}], ids=["absent", "empty"]
)
def test_water_baseline_for_an_ohio_county_not_yet_pulled_says_the_register_is_public(
    register: dict[str, Any] | None,
) -> None:
    b = _water(register)

    assert b.status == "gap" and b.stats == [] and b.table is None
    gap = b.gaps[0]
    assert "have not been pulled" in gap.missing_record
    assert not gap.missing_record.lower().startswith("no ")
    # The record exists and is public; the gap is this repository's, and the copy says so.
    assert gap.producer is not None
    assert "publishes the register" in gap.producer
    assert "watermark" not in gap.producer  # reader copy carries no command


def test_water_baseline_outside_ohio_does_not_promise_a_pull_that_cannot_run() -> None:
    b = _water(None, state_fips="18")

    assert b.status == "gap"
    assert "covers Ohio only" in b.gaps[0].missing_record
    assert "watermark" not in (b.gaps[0].producer or "")


def test_a_county_name_shared_across_states_never_reads_the_other_states_register() -> None:
    """Fort Wayne is in Allen County, Indiana. Its county name resolves to the same file as
    Allen County, Ohio, which is Lima's. Reading it would put Lima's water on Fort Wayne's page."""
    fort_wayne = load_place_records(SITES["fort-wayne"], _DATA)
    lima = load_place_records(SITES["lima"], _DATA)

    assert (_DATA / "reference" / "ohio-water-withdrawal" / "allen.yaml").is_file()
    assert fort_wayne.state_fips == "18" and fort_wayne.withdrawals is None
    assert lima.withdrawals is not None and lima.withdrawals["meta"]["county"] == "Allen"
    assert build_study_baselines({}, fort_wayne)["water-supply"].status == "gap"
    assert build_study_baselines({}, lima)["water-supply"].status == "partial"


def test_a_register_filed_under_the_wrong_county_is_treated_as_absent(tmp_path: Path) -> None:
    folder = tmp_path / "reference" / "ohio-water-withdrawal"
    folder.mkdir(parents=True)
    (folder / "allen.yaml").write_text(
        "meta:\n  county: Wood\n  state: OH\nfacilities:\n- name: X\n", encoding="utf-8"
    )
    assert load_place_records(SITES["lima"], tmp_path).withdrawals is None


# --- the groundwater baseline --------------------------------------------------------------


def _well(
    *,
    depth: str = "100",
    level: str = "30",
    aquifer: str = "LIMESTONE",
    use: str = "DOMESTIC",
    done: str = "1990-06-01",
    county: str = "TEST",
) -> dict[str, str]:
    return {
        "county": county,
        "well_use": use,
        "completion_date": done,
        "total_depth_ft": depth,
        "static_water_level_ft": level,
        "aquifer_type": aquifer,
    }


def _census(*wells: dict[str, str]) -> tuple[dict[str, str], ...]:
    return wells or (
        _well(depth="60", level="20", done="1950-01-01"),
        _well(depth="80", level="30"),
        _well(depth="100", level="40", aquifer="GRAVEL", use="MONITOR", done="2019-03-04"),
        _well(depth="0", level="", aquifer="", use=""),  # a non-standard log
    )


def _ground(wells: tuple[dict[str, str], ...] | None, *, state_fips: str = "39") -> StudyBaseline:
    place = PlaceRecords(county_name="Test County, OH", state_fips=state_fips, wells=wells)
    return build_study_baselines({}, place)["groundwater"]


def test_groundwater_baseline_reads_the_countys_well_logs() -> None:
    b = _ground(_census())

    assert b.status == "partial"  # what drillers recorded, never today's water table
    assert len(b.status_reasons) == 1 and "well logs only" in b.status_reasons[0]
    by = {s.label: s for s in b.stats}
    assert list(by) == [
        "Water wells on file",
        "Depth to water when the well was finished",
        "Depth of the well",
    ]
    on_file = by["Water wells on file"]
    assert on_file.value == "4" and on_file.unit == "well logs"
    assert on_file.sub == "2 domestic · Test County, OH · logs dated 1950\u20132019"
    assert on_file.evidence == "verified" and on_file.basis == "grounded"
    assert b.sources and "R.C. 1521.05" in b.sources[0] and "Test County, OH" in b.sources[0]
    assert b.gaps == [] and b.caveats


def _dated(*days: str, body: int = 12) -> tuple[dict[str, str], ...]:
    """A census with a steady body of logs through the 1990s, plus the given dates."""
    steady = tuple(_well(done=f"{1990 + i % 10}-06-01") for i in range(body))
    return (*steady, *(_well(done=d) for d in days))


def _span(wells: tuple[dict[str, str], ...]) -> str:
    sub = _ground(wells).stats[0].sub
    assert sub is not None
    return sub.split(" · ")[-1]


@pytest.mark.parametrize(
    ("days", "span"),
    [
        # Defiance: a log dated 1199 is not the census's first year.
        (("1199-01-20",), "logs dated 1990\u20131999 (1 dated 1199 left out)"),
        # Montgomery and Stark: a completion date in the future.
        (("2098-01-19",), "logs dated 1990\u20131999 (1 dated 2098 left out)"),
        # Auglaize: one log, fourteen months after every other.
        (("2000-05-01", "2001-07-21"), "logs dated 1990\u20132000 (1 dated 2001 left out)"),
        (
            ("1199-01-20", "2099-12-13"),
            "logs dated 1990\u20131999 (2 dated 1199, 2099 left out)",
        ),
    ],
    ids=["early", "future", "lone-late", "both-ends"],
)
def test_a_lone_log_outside_every_other_does_not_set_the_date_span(
    days: tuple[str, ...], span: str
) -> None:
    wells = _dated(*days)

    assert _span(wells) == span
    # It is still a well. Only the span leaves it out.
    assert _ground(wells).stats[0].value == str(len(wells))


@pytest.mark.parametrize(
    ("days", "span"),
    [
        # Clinton: 21 years between the first log and the second. Early logs are scattered.
        (("1969-03-01",), "logs dated 1969\u20131999"),
        # Adams: the newest log seven months after the one before it.
        (("2000-01-10",), "logs dated 1990\u20132000"),
    ],
    ids=["early-scattered", "late-within-a-year"],
)
def test_a_sparse_end_of_the_census_stays_in_the_date_span(
    days: tuple[str, ...], span: str
) -> None:
    assert _span(_dated(*days)) == span


def test_a_census_too_small_to_have_a_body_keeps_every_date() -> None:
    wells = (_well(done="1199-01-20"), _well(done="1990-06-01"), _well(done="2098-01-19"))

    assert _span(wells) == "logs dated 1199\u20132098"


def test_an_unreadable_completion_date_is_left_out_like_a_blank_one() -> None:
    wells = (_well(done=""), _well(done="not a date"), _well(done="1990-06-01"))
    b = _ground(wells)

    assert _span(wells) == "logs dated 1990\u20131990"
    assert b.stats[0].value == "3"
    assert _ground((_well(done=""),)).stats[0].sub == "1 domestic · Test County, OH"


def test_groundwater_medians_are_inference_and_leave_blank_and_zero_logs_out() -> None:
    by = {s.label: s for s in _ground(_census()).stats}

    level = by["Depth to water when the well was finished"]
    assert level.value == "30" and level.unit == "ft, median"
    assert level.sub == "middle half 25\u201335 ft · 3 logs"  # the blank level is not a zero
    depth = by["Depth of the well"]
    assert depth.value == "80"
    assert depth.sub == "middle half 70\u201390 ft · 3 logs"  # the zero-depth log is left out
    # A count restates the logs; a median across them is a characterization no log states.
    assert level.evidence == depth.evidence == "inference"
    assert level.basis is None and depth.basis is None


def test_groundwater_percentiles_use_the_aquifer_modules_method() -> None:
    from watermark.hydrology.aquifer import _pctl
    from watermark.site.study_baseline import _middle

    values = [3.0, 9.0, 20.0, 41.0, 77.5, 80.0, 81.0]
    assert _middle(values) == pytest.approx(tuple(_pctl(values, p) for p in (0.25, 0.5, 0.75)))
    assert _middle([12.0]) == (12.0, 12.0, 12.0)


def test_groundwater_table_ranks_the_aquifer_materials_as_the_logs_name_them() -> None:
    wells = (
        *(_well(aquifer="LIMESTONE", level="10") for _ in range(3)),
        *(_well(aquifer="SAND & GRAVEL", level="21") for _ in range(2)),
        _well(aquifer="GRAVEL & SAND", level=""),  # a different name on the logs: not merged
        _well(aquifer=""),
    )
    table = _ground(wells).table

    assert table is not None
    assert table.caption == "Every aquifer material named on the logs"
    assert table.rows == [
        ["Limestone", "3", "10"],
        ["Sand & gravel", "2", "21"],
        ["Gravel & sand", "1", "—"],
    ]


def test_groundwater_table_says_how_many_materials_it_leaves_out() -> None:
    wells = tuple(_well(aquifer=f"M{i}") for i in range(7) for _ in range(i + 1))
    table = _ground(wells).table

    assert table is not None
    assert table.caption == "The 5 most-tapped of 7 aquifer materials named on the logs"
    assert [r[0] for r in table.rows] == ["M6", "M5", "M4", "M3", "M2"]


@pytest.mark.parametrize("wells", [None, ()], ids=["absent", "empty"])
def test_groundwater_baseline_for_an_ohio_county_not_yet_pulled_is_a_stated_gap(
    wells: tuple[dict[str, str], ...] | None,
) -> None:
    b = _ground(wells)

    assert b.status == "gap" and b.stats == [] and b.table is None
    gap = b.gaps[0]
    assert "have not been pulled" in gap.missing_record
    assert not gap.missing_record.lower().startswith("no ")
    assert gap.producer is not None and "watermark" not in gap.producer


def test_groundwater_baseline_outside_ohio_says_the_census_is_ohios() -> None:
    b = _ground(None, state_fips="18")

    assert b.status == "gap" and "covers Ohio only" in b.gaps[0].missing_record


def test_fort_wayne_never_reads_ohios_allen_county_wells() -> None:
    """The same shared county name as the withdrawal register, and the same refusal."""
    fort_wayne = load_place_records(SITES["fort-wayne"], _DATA)
    lima = load_place_records(SITES["lima"], _DATA)

    assert (_DATA / "reference" / "ohio-waterwells" / "allen.csv").is_file()
    assert fort_wayne.wells is None
    assert lima.wells is not None and {w["county"] for w in lima.wells} == {"ALLEN"}
    assert build_study_baselines({}, fort_wayne)["groundwater"].status == "gap"
    assert build_study_baselines({}, lima)["groundwater"].status == "partial"


@pytest.mark.parametrize(
    "rows",
    ["object_id,county\n1,WOOD\n", "object_id,county\n1,ALLEN\n2,WOOD\n", "object_id,county\n"],
    ids=["another-county", "mixed", "empty"],
)
def test_a_census_that_is_not_wholly_this_countys_is_treated_as_absent(
    tmp_path: Path, rows: str
) -> None:
    folder = tmp_path / "reference" / "ohio-waterwells"
    folder.mkdir(parents=True)
    (folder / "allen.csv").write_text(rows, encoding="utf-8")
    assert load_place_records(SITES["lima"], tmp_path).wells is None


# --- the stormwater baseline ---------------------------------------------------------------

_POINT = {"latitude": 41.2868, "longitude": -84.3621}


def _storms(**rows: dict[str, float]) -> dict[str, Any]:
    depths = rows or {
        "60-min": {"2": 1.26, "100": 2.73},
        "24-hr": {"2": 2.48, "100": 5.4},
    }
    return {
        "meta": {"point": dict(_POINT)},
        "ddf": {
            "durations": ["60-min", "24-hr"],
            "return_periods": [2, 100],
            "depths_in": {k.replace("_", "-"): v for k, v in depths.items()},
        },
    }


def _climate(annual: float = 2.5, units: str = "mm/day") -> dict[str, Any]:
    return {
        "meta": {"point": dict(_POINT)},
        "climatology": {
            "parameters": [
                {"parameter": "T2M", "units": "C", "annual": 9.94},
                {"parameter": "PRECTOTCORR", "units": units, "annual": annual},
            ]
        },
    }


def _rain(
    storms: dict[str, Any] | None, climate: dict[str, Any] | None, *, state_fips: str = "39"
) -> StudyBaseline:
    place = PlaceRecords(
        county_name="Test County, OH", state_fips=state_fips, design_storms=storms, climate=climate
    )
    return build_study_baselines({}, place)["stormwater"]


def test_stormwater_baseline_reads_the_sites_design_storms_and_its_average_year() -> None:
    b = _rain(_storms(), _climate())

    assert b.status == "partial"  # rainfall, never where it runs
    assert len(b.status_reasons) == 1 and b.status_reasons[0].startswith("rainfall only")
    assert [(s.label, s.value, s.unit) for s in b.stats] == [
        ("24-hour storm, once in 2 years", "2.48", "in"),
        ("24-hour storm, once in 100 years", "5.40", "in"),
        ("Precipitation in an average year", "36", "in"),  # 2.5 mm a day
    ]
    assert b.stats[0].sub == "NOAA's estimate at 41.287, -84.362"
    assert b.stats[2].sub == "from 2.5 mm a day · NASA's estimate at 41.287, -84.362"
    assert all(s.evidence == "verified" and s.basis == "grounded" for s in b.stats)
    assert [s.split(" — ")[0] for s in b.sources] == ["NOAA Atlas 14", "NASA POWER"]
    assert b.gaps == [] and len(b.caveats) == 4


def test_stormwater_table_carries_every_duration_and_period_on_file() -> None:
    table = _rain(_storms(), None).table

    assert table is not None
    assert [c.label for c in table.columns] == [
        "Storm lasts",
        "Once in 2 years",
        "Once in 100 years",
    ]
    assert [c.numeric for c in table.columns] == [False, True, True]
    assert table.rows == [["1 hour", "1.26", "2.73"], ["24 hours", "2.48", "5.40"]]


def test_a_missing_cell_is_a_dash_and_a_missing_headline_storm_is_no_figure() -> None:
    b = _rain(_storms(**{"60_min": {"2": 1.26}, "24_hr": {"2": 2.48}}), None)

    assert [s.label for s in b.stats] == ["24-hour storm, once in 2 years"]
    assert b.table is not None
    assert b.table.rows == [["1 hour", "1.26", "—"], ["24 hours", "2.48", "—"]]


def test_a_site_with_the_average_and_no_storm_table_says_so_beside_its_figure() -> None:
    b = _rain(None, _climate())

    assert b.status == "partial" and b.table is None
    assert [s.label for s in b.stats] == ["Precipitation in an average year"]
    assert len(b.status_reasons) == 2 and "has not been pulled" in b.status_reasons[1]
    assert len(b.gaps) == 1 and "design-storm table" in b.gaps[0].missing_record
    assert b.gaps[0].producer is not None and "watermark" not in b.gaps[0].producer
    assert all("NOAA" not in s for s in b.sources)


@pytest.mark.parametrize(
    "storms",
    [None, {"meta": {"point": dict(_POINT)}}, _storms(**{"60_min": {"2": 1.26}})],
    ids=["absent", "no-table", "no-24-hour-storm"],
)
def test_a_storm_table_that_cannot_carry_the_headline_storm_is_treated_as_absent(
    storms: dict[str, Any] | None,
) -> None:
    b = _rain(storms, _climate())

    assert b.table is None and len(b.gaps) == 1


@pytest.mark.parametrize(
    "climate",
    [None, _climate(units="in/day"), _climate(annual=0.0)],
    ids=["absent", "other-units", "zero"],
)
def test_an_average_it_cannot_read_is_no_figure(climate: dict[str, Any] | None) -> None:
    b = _rain(_storms(), climate)

    assert [s.source for s in b.stats] == ["NOAA Atlas 14", "NOAA Atlas 14"]
    assert all("NASA" not in s for s in b.sources) and all("NASA" not in c for c in b.caveats)


def test_stormwater_baseline_with_neither_record_is_a_stated_gap() -> None:
    b = _rain(None, None)

    assert b.status == "gap" and b.stats == [] and b.table is None
    assert len(b.gaps) == 2 and len(b.status_reasons) == 2


def test_rainfall_is_read_at_the_sites_own_point_in_any_state() -> None:
    """Both sources are federal and keyed by coordinate: Indiana is covered like Ohio."""
    fort_wayne = load_place_records(SITES["fort-wayne"], _DATA)
    lima = load_place_records(SITES["lima"], _DATA)

    assert fort_wayne.design_storms is not None and fort_wayne.climate is not None
    assert fort_wayne.design_storms["meta"]["point"]["longitude"] == pytest.approx(-85.14, abs=0.01)
    assert lima.design_storms is not None
    assert lima.design_storms["meta"]["point"]["longitude"] == pytest.approx(-84.12, abs=0.01)
    assert build_study_baselines({}, fort_wayne)["stormwater"].status == "partial"


@pytest.mark.parametrize(
    "point",
    [{"latitude": 41.09, "longitude": -85.14}, {"latitude": "40.797"}, None],
    ids=["another-point", "unreadable", "none"],
)
def test_a_rainfall_file_recorded_for_another_point_is_treated_as_absent(
    tmp_path: Path, point: dict[str, Any] | None
) -> None:
    import yaml

    lima = SITES["lima"]
    assert lima.corridor_ddf_relpath is not None
    path = tmp_path / lima.corridor_ddf_relpath
    path.parent.mkdir(parents=True)
    doc = _storms()
    doc["meta"] = {"point": point} if point is not None else {}
    path.write_text(yaml.safe_dump(doc), encoding="utf-8")

    assert load_place_records(lima, tmp_path).design_storms is None


# --- the heat baseline ---------------------------------------------------------------------


def _gage(number: str, name: str = "Test Creek at Testville OH", **flows: str) -> GageLowFlow:
    ten_year = {"1": "0", "7": "0.24", "30": "2.33", **{k.lstrip("d"): v for k, v in flows.items()}}
    return GageLowFlow(
        gage=number,
        name=name,
        water_years="1989\u20132020",
        harmonic_mean_cfs="5.07",
        average_cfs="1,280",
        minimum_daily_cfs="0.00",
        low_flow_cfs={days: {10: value} for days, value in ten_year.items()},
    )


def _flow(
    gages: tuple[str, ...],
    low_flows: tuple[GageLowFlow, ...] | None,
    *,
    state_fips: str = "39",
) -> StudyBaseline:
    place = PlaceRecords(
        county_name="Test County, OH", state_fips=state_fips, gages=gages, low_flows=low_flows
    )
    return build_study_baselines({}, place)["heat"]


def test_heat_baseline_reads_the_published_low_flow_at_the_sites_first_gage() -> None:
    b = _flow(("01", "02"), (_gage("01"), _gage("02", "Other Run near Elsewhere OH")))

    assert b.status == "partial"  # how little water, never how warm
    assert len(b.status_reasons) == 1 and b.status_reasons[0].startswith("low flow only")
    assert [(s.label, s.value, s.unit) for s in b.stats] == [
        ("Lowest 7-day flow, once in 10 years", "0.24", "cfs"),
        ("Lowest 1-day flow, once in 10 years", "0", "cfs"),  # a dry day is a figure
        ("Average flow", "1,280", "cfs"),  # the publisher's string
    ]
    assert all(s.sub == "Test Creek at Testville OH · water years 1989\u20132020" for s in b.stats)
    assert all(s.evidence == "verified" and s.basis == "grounded" for s in b.stats)
    assert b.sources and "2024-5075" in b.sources[0]
    assert b.gaps == [] and len(b.caveats) == 4


def test_heat_table_lists_every_gage_the_report_has_in_profile_order() -> None:
    table = _flow(("02", "01"), (_gage("02", "Other Run"), _gage("01", d30=""))).table

    assert table is not None
    assert [c.label for c in table.columns] == [
        "Stream gage",
        "Water years",
        "1-day low",
        "7-day low",
        "30-day low",
        "Average",
    ]
    assert table.rows == [
        ["Other Run (02)", "1989\u20132020", "0", "0.24", "2.33", "1,280"],
        ["Test Creek at Testville OH (01)", "1989\u20132020", "0", "0.24", "—", "1,280"],
    ]


def test_a_gage_the_report_leaves_out_is_named_and_not_read_as_a_dry_stream() -> None:
    b = _flow(("01", "02", "03"), (_gage("02"),))

    assert b.status == "partial" and len(b.caveats) == 5
    assert b.caveats[0].startswith("2 of the 3 gages tied to this site are not in the report: ")
    assert "01, 03" in b.caveats[0] and "says nothing about the stream" in b.caveats[0]
    assert _flow(("01", "02"), (_gage("02"),)).caveats[0].startswith("1 of the 2 gages")


@pytest.mark.parametrize(
    ("gages", "low_flows", "state_fips", "says"),
    [
        ((), None, "39", "a stream gage tied to this site"),
        ((), (), "18", "a stream gage tied to this site"),
        (("01",), None, "18", "covers Ohio only"),
        (("01",), None, "39", "has not been pulled"),
        (("01", "02"), (), "39", "(01, 02); the USGS report this baseline reads lists none"),
    ],
    ids=["no-gage", "no-gage-elsewhere", "outside-ohio", "report-absent", "none-listed"],
)
def test_heat_baseline_without_a_published_figure_is_a_stated_gap(
    gages: tuple[str, ...],
    low_flows: tuple[GageLowFlow, ...] | None,
    state_fips: str,
    says: str,
) -> None:
    b = _flow(gages, low_flows, state_fips=state_fips)

    assert b.status == "gap" and b.stats == [] and b.table is None
    assert says in b.gaps[0].missing_record
    assert b.gaps[0].producer is not None and b.gaps[0].producer.startswith("USGS")


def test_low_flows_are_joined_on_the_gage_number_the_profile_registers() -> None:
    lima = load_place_records(SITES["lima"], _DATA)
    fort_wayne = load_place_records(SITES["fort-wayne"], _DATA)
    athens = load_place_records(SITES["athens"], _DATA)

    assert lima.gages == ("04187100", "04186500")
    assert lima.low_flows is not None and [g.gage for g in lima.low_flows] == ["04187100"]
    assert lima.low_flows[0].name == "Ottawa River at Lima OH"
    # Indiana gages: registered, and outside the Ohio report.
    assert fort_wayne.gages and fort_wayne.low_flows is None
    assert build_study_baselines({}, fort_wayne)["heat"].status == "gap"
    # A placeholder is not a gage.
    assert athens.gages == () and athens.low_flows == ()


# --- the fiscal baseline -------------------------------------------------------------------


def _deals(
    cra: tuple[dict[str, str], ...] | None = None,
    ez: tuple[dict[str, str], ...] | None = None,
    tif: tuple[dict[str, str], ...] | None = None,
    **extra: int,
) -> CountyIncentives:
    return CountyIncentives(
        county="Test",
        cra=(
            (
                {"status": "Active", "agreement_date": "2011-12-28"},
                {"status": "Active", "agreement_date": "2025-12-15"},
            )
            if cra is None
            else cra
        ),
        ez=(
            (
                {"agreement_number": "003-17-01", "agreement_date": "2017-08-17"},
                {"agreement_number": "003-22-01", "agreement_date": ""},
            )
            if ez is None
            else ez
        ),
        tif=(
            (
                {"status": "Active", "date": "2000-10-23"},
                {"status": "Expired", "date": "1998-01-05"},
                {"status": "Terminate", "date": ""},
            )
            if tif is None
            else tif
        ),
        data_dates={"cra": "2026-12-17", "ez": "2026-12-23", "tif": "2026-12-23"},
        **extra,
    )


def _fiscal(deals: CountyIncentives | None, *, state_fips: str = "39") -> StudyBaseline:
    place = PlaceRecords(county_name="Test County, OH", state_fips=state_fips, incentives=deals)
    return build_study_baselines({}, place)["fiscal"]


def test_fiscal_baseline_counts_the_deals_each_register_holds_for_the_county() -> None:
    b = _fiscal(_deals())

    assert b.status == "partial"  # how many deals, never what they cost
    assert len(b.status_reasons) == 1 and b.status_reasons[0].startswith("counts only")
    assert [(s.label, s.value, s.unit, s.sub) for s in b.stats] == [
        (
            "Community reinvestment area agreements",
            "2",
            "on the register",
            "2 marked active · Test County, OH",
        ),
        # The enterprise zone list carries no status, so none is claimed.
        ("Enterprise zone agreements", "2", "on the register", "Test County, OH"),
        (
            "Tax increment financing projects",
            "3",
            "on the register",
            "1 marked active · Test County, OH",
        ),
    ]
    assert all(s.evidence == "verified" and s.basis == "grounded" for s in b.stats)
    assert b.sources and "Test County, OH" in b.sources[0]
    assert b.gaps == [] and len(b.caveats) == 3


def test_fiscal_baseline_prints_no_dollar_figure() -> None:
    rich = (
        {"status": "Active", "agreement_date": "2024-01-16", "investment_acquisition": "35188224"},
    )
    b = _fiscal(_deals(cra=rich))

    assert "$" not in b.model_dump_json() and "35188224" not in b.model_dump_json()
    assert any("not the tax forgone" in c for c in b.caveats)


def test_fiscal_table_gives_each_registers_dates_and_the_states_data_date() -> None:
    table = _fiscal(_deals()).table

    assert table is not None
    assert [c.label for c in table.columns] == [
        "Register",
        "On file",
        "Marked active",
        "Earliest",
        "Latest",
        "State's data date",
    ]
    assert table.rows == [
        ["Community reinvestment area", "2", "2", "2011", "2025", "2026-12-17"],
        ["Enterprise zone", "2", "—", "2017", "2017", "2026-12-23"],  # a blank date is skipped
        ["Tax increment financing", "3", "1", "1998", "2000", "2026-12-23"],
    ]


def test_a_county_with_nothing_filed_reads_zero_and_not_a_gap() -> None:
    """The pull covers the county and found no row: a finding about what was filed."""
    b = _fiscal(_deals(cra=(), ez=(), tif=()))

    assert b.status == "partial" and [s.value for s in b.stats] == ["0", "0", "0"]
    assert all(s.sub == "Test County, OH" for s in b.stats)
    assert b.table is not None
    assert b.table.rows[0] == ["Community reinvestment area", "0", "—", "—", "—", "2026-12-17"]
    assert any("never filed is not here" in c for c in b.caveats)


def test_fiscal_caveats_say_what_this_countys_registers_cannot_be_trusted_for() -> None:
    twice = (
        {"agreement_number": "233-22-01", "agreement_date": "2022-03-01"},
        {"agreement_number": "233-22-01", "agreement_date": "2022-03-01"},
        {"agreement_number": "233-23-04", "agreement_date": "2023-06-01"},
    )
    caveats = _fiscal(_deals(ez=twice, tif_shortfall=1, tif_unplaced=16)).caveats

    assert len(caveats) == 6
    assert caveats[3].startswith("The enterprise zone list repeats 1 agreement number here.")
    assert caveats[4].startswith("The State's own map counts 1 more TIF project in this county")
    assert caveats[5].startswith("16 TIF projects on the register name no county.")
    plural = _fiscal(_deals(ez=(*twice, twice[2]), tif_shortfall=2)).caveats
    assert "repeats 2 agreement numbers" in plural[3] and "2 more TIF projects" in plural[4]


def test_fiscal_baseline_for_a_county_outside_the_pull_is_a_stated_gap() -> None:
    ohio = _fiscal(None)
    elsewhere = _fiscal(None, state_fips="18")

    assert ohio.status == "gap" and ohio.stats == [] and ohio.table is None
    assert "have not been pulled" in ohio.gaps[0].missing_record
    assert ohio.gaps[0].producer is not None and "watermark" not in ohio.gaps[0].producer
    assert "cover Ohio only" in elsewhere.gaps[0].missing_record


def test_the_registers_are_keyed_by_county_fips_so_fort_wayne_reads_no_ohio_county() -> None:
    """Allen County, Indiana and Allen County, Ohio share a name and nothing else."""
    lima = load_place_records(SITES["lima"], _DATA).incentives
    fort_wayne = load_place_records(SITES["fort-wayne"], _DATA)
    west_union = load_place_records(SITES["west-union"], _DATA).incentives

    assert lima is not None and lima.county == "Allen"
    assert {r["network_county"] for r in (*lima.cra, *lima.ez, *lima.tif)} == {"Allen"}
    assert fort_wayne.incentives is None
    assert build_study_baselines({}, fort_wayne)["fiscal"].status == "gap"
    # Adams County is in the pull with no row in any register.
    assert west_union is not None
    assert (west_union.cra, west_union.ez, west_union.tif) == ((), (), ())


def _register_folder(tmp_path: Path, *, fips: str = "39003", cra_count: int = 1) -> Path:
    import yaml

    folder = tmp_path / "reference" / "odd-local-incentives"
    folder.mkdir(parents=True)
    (folder / "pull.yaml").write_text(
        yaml.safe_dump(
            {
                "registers": {
                    "cra": {"source_data_date": "2026-12-17"},
                    "tif": {"shortfall_by_county": {"Allen": 2}, "rows_without_a_county": 16},
                },
                "counties": {"Allen": {"fips": fips, "cra": cra_count, "ez": 0, "tif": 1}},
            }
        ),
        encoding="utf-8",
    )
    (folder / "cra.csv").write_text(
        "network_county,status\nAllen,Active\nWood,Active\n", encoding="utf-8"
    )
    (folder / "ez.csv").write_text("network_county,agreement_number\n", encoding="utf-8")
    (folder / "tif.csv").write_text(
        "network_county,status\nAllen,Active\n,Active\n", encoding="utf-8"
    )
    return tmp_path


def test_the_loader_reads_one_countys_rows_and_the_pull_records_own_notes(tmp_path: Path) -> None:
    deals = load_place_records(SITES["lima"], _register_folder(tmp_path)).incentives

    assert deals is not None and deals.county == "Allen"
    assert (len(deals.cra), len(deals.ez), len(deals.tif)) == (1, 0, 1)  # Wood's row is not ours
    assert deals.data_dates == {"cra": "2026-12-17"}
    assert (deals.tif_shortfall, deals.tif_unplaced) == (2, 16)


@pytest.mark.parametrize(
    "kwargs",
    [{"fips": "18003"}, {"cra_count": 5}],
    ids=["another-countys-fips", "rows-do-not-add-up"],
)
def test_a_register_that_is_not_this_countys_or_out_of_step_is_treated_as_absent(
    tmp_path: Path, kwargs: dict[str, Any]
) -> None:
    assert (
        load_place_records(SITES["lima"], _register_folder(tmp_path, **kwargs)).incentives is None
    )


def test_a_register_file_missing_from_the_folder_is_treated_as_absent(tmp_path: Path) -> None:
    data_dir = _register_folder(tmp_path)
    (data_dir / "reference" / "odd-local-incentives" / "ez.csv").unlink()

    assert load_place_records(SITES["lima"], data_dir).incentives is None


# --- rule 1: a baseline never reads the facility -------------------------------------------


def test_a_baseline_is_the_same_with_a_project_without_one_and_with_one_that_ended() -> None:
    rsei = _rsei(_reporter("BIG", 2000.0))
    facility = {"key": "campus", "primary": True, "kind": "data_center", "status": "construction"}
    ended = {**facility, "status": "rejected", "status_reached": "investigation"}

    place = PlaceRecords(
        county_name="Test County, OH",
        state_fips="39",
        withdrawals=_register(),
        wells=_census(),
        design_storms=_storms(),
        climate=_climate(),
        gages=("01", "02"),
        low_flows=(_gage("01"),),
        incentives=_deals(),
    )
    alone = build_study_baselines({"rsei": rsei}, place)
    assert all(b.status == "partial" for b in alone.values())
    assert build_study_baselines({"rsei": rsei, "facility": [facility]}, place) == alone
    assert build_study_baselines({"rsei": rsei, "facility": [ended]}, place) == alone


def test_no_composer_is_handed_the_facility_feed(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[set[str]] = []

    def spy(payloads: Mapping[str, Any], records: PlaceRecords) -> StudyBaseline:
        seen.append(set(payloads))
        # The place records have no field a facility could ride in on.
        assert set(vars(records)) == {
            "county_name",
            "state_fips",
            "withdrawals",
            "wells",
            "design_storms",
            "climate",
            "gages",
            "low_flows",
            "incentives",
        }
        return StudyBaseline(title="T", dek="D", status="partial", stats=[_stat()], sources=["S"])

    monkeypatch.setattr(study_baseline, "BASELINES", {"air": spy})
    build_study_baselines({"rsei": {}, "facility": [{"key": "x"}], "grid": {}})

    assert seen == [{"rsei", "grid"}]


# --- rule 2: a baseline never moves a verdict ----------------------------------------------


def _rows(payloads: dict[str, Any], counts: dict[str, int]) -> dict[str, Any]:
    rows = build_impact_study(
        payloads, site="testsite", feed_counts=counts, facility_domain="absent"
    )
    return {r.chapter: r for r in rows}


def test_a_watching_chapter_carries_its_baseline_and_stays_a_watch() -> None:
    rsei = _rsei(_reporter("BIG", 2000.0))
    by = _rows({"rsei": rsei}, {"rsei": 1})

    # A defined baseline rides the row even as a stated gap: no place records were handed in.
    assert by["water-supply"].model.status == "na"
    assert by["water-supply"].baseline is not None and by["water-supply"].baseline.status == "gap"
    air = by["air"]
    assert air.model.status == "na"
    assert air.model.stats == [] and air.model.gaps == []  # the screen still says nothing
    assert air.baseline is not None and air.baseline.status == "partial"
    # Chapters with no baseline defined ship no block, and the key is absent from the row.
    for chapter, row in by.items():
        if chapter not in BASELINES:
            assert row.baseline is None
            assert "baseline" not in row.model_dump(mode="json", by_alias=True)
    assert "baseline" in air.model_dump(mode="json", by_alias=True)


def test_inquiry_does_not_rise_on_baseline_content(monkeypatch: pytest.MonkeyPatch) -> None:
    """The acceptance test of #2419: give EVERY chapter a substantive baseline at a site with
    no project and no records, and the study's verdicts — all `inquiry` reads — do not move."""

    def statuses() -> dict[str, str]:
        return {c: r.model.status for c, r in _rows({}, {}).items()}

    monkeypatch.setattr(study_baseline, "BASELINES", {})
    before = statuses()

    def substantive(_: Mapping[str, Any], __: PlaceRecords) -> StudyBaseline:
        return StudyBaseline(title="T", dek="D", status="data", stats=[_stat()], sources=["S"])

    monkeypatch.setattr(study_baseline, "BASELINES", dict.fromkeys(before, substantive))
    by = _rows({}, {})

    assert all(r.baseline is not None and r.baseline.status == "data" for r in by.values())
    after = {c: r.model.status for c, r in by.items()}
    assert after == before
    assert all(after[c] == "na" for c in _PROJECT_CHAPTERS)
    assert _inquiry_state(after) == _inquiry_state(before) == "absent"


def test_a_baseline_for_a_chapter_the_study_does_not_have_fails_the_export(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(study_baseline, "BASELINES", {"not-a-chapter": BASELINES["air"]})
    with pytest.raises(ValueError, match="not-a-chapter"):
        _rows({}, {})


def test_every_defined_baseline_belongs_to_a_project_screen() -> None:
    # A baseline exists to answer for a chapter that goes silent without a project. One on a
    # chapter that already answers for the place would be a second copy of its content.
    assert set(BASELINES) <= set(_PROJECT_CHAPTERS)
    assert "balance" not in BASELINES  # a synthesis of screens has no state of its own


# --- rule 3: no fabricated baseline (the model refuses the shapes that would be one) -------


def _gap() -> StudyGap:
    return StudyGap(would_screen="what is there.", missing_record="the record")


def test_a_gap_baseline_cannot_carry_figures() -> None:
    with pytest.raises(ValidationError, match="carries no figures"):
        StudyBaseline(title="T", dek="D", status="gap", stats=[_stat()], gaps=[_gap()])


def test_a_gap_baseline_must_name_the_missing_record() -> None:
    with pytest.raises(ValidationError, match="must name the missing record"):
        StudyBaseline(title="T", dek="D", status="gap")


@pytest.mark.parametrize("status", ["data", "partial"])
def test_a_substantive_baseline_needs_a_figure_and_a_source(status: Any) -> None:
    with pytest.raises(ValidationError, match="at least one figure"):
        StudyBaseline(title="T", dek="D", status=status, sources=["S"])
    with pytest.raises(ValidationError, match="must cite the record"):
        StudyBaseline(title="T", dek="D", status=status, stats=[_stat()])


def test_a_baseline_table_row_must_match_its_columns() -> None:
    with pytest.raises(ValidationError, match="must have 2 cells"):
        StudyBaselineTable(
            caption="C",
            columns=[StudyBaselineColumn(label="A"), StudyBaselineColumn(label="B")],
            rows=[["only one"]],
        )


def test_a_baseline_has_no_not_applicable_state() -> None:
    with pytest.raises(ValidationError):
        StudyBaseline(title="T", dek="D", status="na")  # type: ignore[arg-type]
