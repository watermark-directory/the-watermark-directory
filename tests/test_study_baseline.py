"""The study's place baselines (#2419): what a chapter says about the place, project or not.

A baseline is the second answer a study chapter gives. These tests pin the three rules it is
held to: it never reads the facility, it never moves a verdict (so the ``inquiry`` readiness
domain cannot rise on it), and a thin record is a stated gap with no figures.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import pytest
from pydantic import ValidationError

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
from watermark.site.study_baseline import BASELINES, build_study_baselines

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


# --- rule 1: a baseline never reads the facility -------------------------------------------


def test_a_baseline_is_the_same_with_a_project_without_one_and_with_one_that_ended() -> None:
    rsei = _rsei(_reporter("BIG", 2000.0))
    facility = {"key": "campus", "primary": True, "kind": "data_center", "status": "construction"}
    ended = {**facility, "status": "rejected", "status_reached": "investigation"}

    alone = build_study_baselines({"rsei": rsei})
    assert build_study_baselines({"rsei": rsei, "facility": [facility]}) == alone
    assert build_study_baselines({"rsei": rsei, "facility": [ended]}) == alone


def test_no_composer_is_handed_the_facility_feed(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[set[str]] = []

    def spy(payloads: Mapping[str, Any]) -> StudyBaseline:
        seen.append(set(payloads))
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

    def substantive(_: Mapping[str, Any]) -> StudyBaseline:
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
