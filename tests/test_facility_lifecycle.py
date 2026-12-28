"""The facility lifecycle past ``live`` (#2418): the stages, and what an ended project loses.

The line used to end at ``live``, so a project that was refused, pulled or shut down had no
stage, and the only way to model it was to leave it out. These tests hold three things: the
vocabulary is one closed set that Python and TypeScript agree on; an ended facility must say how
far it got and cite its ending; and nothing that sizes a campus will size one that has ended.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from pydantic import ValidationError

from watermark.config import Settings
from watermark.hydrology import cooling_models
from watermark.hydrology.cooling import derive_cooling_basis
from watermark.network import _activity_summary
from watermark.site import facility as facility_feed
from watermark.sites import (
    FACILITY_ENDED,
    FACILITY_PROGRESS,
    SITES,
    CoolingModelType,
    FacilityLifecycle,
    SiteFacility,
    SiteProfile,
)

_WEB_CORE = Path(__file__).resolve().parents[1] / "web" / "packages" / "core" / "src"
_ENDING = "County commissioners, resolution 26-101, 2026-03-02 [reference]"


def _ended(
    status: FacilityLifecycle = FacilityLifecycle.REJECTED,
    reached: FacilityLifecycle = FacilityLifecycle.CONFIRMED,
) -> SiteFacility:
    """Lima's own permit-grounded campus, as it would read had the project ended."""
    base = SITES["lima"].facility
    assert base is not None
    data = base.model_dump()
    data.update(status=status, status_reached=reached, status_citation=_ENDING)
    return SiteFacility.model_validate(data)


def _site_with(fac: SiteFacility) -> SiteProfile:
    return SITES["lima"].model_copy(update={"facilities": (fac,)})


# --- the vocabulary ---------------------------------------------------------------------------
def test_every_stage_is_a_progress_stage_or_an_ended_one_and_never_both() -> None:
    progress, ended = set(FACILITY_PROGRESS), set(FACILITY_ENDED)
    assert progress | ended == set(FacilityLifecycle)
    assert not progress & ended
    assert [s.value for s in FACILITY_PROGRESS] == [
        "investigation",
        "confirmed",
        "construction",
        "live",
        "operating",
    ]


def test_a_project_ends_only_from_a_stage_it_could_have_been_at() -> None:
    """Nothing is decommissioned before it ran, and nothing ends from `investigation`."""
    never_ran = (FacilityLifecycle.CONFIRMED, FacilityLifecycle.CONSTRUCTION)
    assert FACILITY_ENDED[FacilityLifecycle.WITHDRAWN] == never_ran
    assert FACILITY_ENDED[FacilityLifecycle.REJECTED] == never_ran
    assert FACILITY_ENDED[FacilityLifecycle.DECOMMISSIONED] == (
        FacilityLifecycle.LIVE,
        FacilityLifecycle.OPERATING,
    )
    for allowed in FACILITY_ENDED.values():
        assert set(allowed) <= set(FACILITY_PROGRESS) - {FacilityLifecycle.INVESTIGATION}


def test_python_and_typescript_name_the_same_stages_in_the_same_order() -> None:
    """The acceptance criterion, as a test: the two enums cannot drift apart unnoticed."""
    feeds = (_WEB_CORE / "feeds.ts").read_text()
    union = re.search(r"export type FacilityStatus =([^;]+);", feeds)
    assert union is not None
    assert re.findall(r'"([a-z_]+)"', union.group(1)) == [s.value for s in FacilityLifecycle]

    facility = (_WEB_CORE / "facility.ts").read_text()

    def members(name: str) -> list[str]:
        block = re.search(rf"export const {name} = \[(.*?)\] as const", facility, re.S)
        assert block is not None, name
        return re.findall(r'"([a-z_]+)"', block.group(1))

    assert members("FACILITY_PROGRESS") == [s.value for s in FACILITY_PROGRESS]
    assert members("FACILITY_ENDED") == [s.value for s in FACILITY_ENDED]
    # The rail's captions follow the progress line, one per stage, in order.
    sites = (_WEB_CORE / "sites.ts").read_text()
    stages = re.search(r"export const FACILITY_STAGES[^=]*=\s*\[(.*?)\];", sites, re.S)
    assert stages is not None
    assert re.findall(r'status: "([a-z_]+)"', stages.group(1)) == [
        s.value for s in FACILITY_PROGRESS
    ]


# --- an ended facility says how far it got, and cites the ending --------------------------------
@pytest.mark.parametrize(
    ("status", "reached"),
    [
        (FacilityLifecycle.WITHDRAWN, FacilityLifecycle.CONFIRMED),
        (FacilityLifecycle.REJECTED, FacilityLifecycle.CONSTRUCTION),
        (FacilityLifecycle.DECOMMISSIONED, FacilityLifecycle.OPERATING),
    ],
)
def test_an_ended_facility_is_valid_with_its_stage_reached_and_citation(
    status: FacilityLifecycle, reached: FacilityLifecycle
) -> None:
    fac = _ended(status, reached)
    assert fac.is_ended and fac.status_reached is reached


def test_an_ended_facility_must_state_how_far_it_got() -> None:
    """Without it, "rejected" erases whether ground was ever broken."""
    with pytest.raises(ValidationError, match="must state status_reached"):
        SiteFacility(name="X", status=FacilityLifecycle.REJECTED, status_citation=_ENDING)
    with pytest.raises(ValidationError, match="must state status_reached"):
        _ended(FacilityLifecycle.DECOMMISSIONED, FacilityLifecycle.CONSTRUCTION)
    with pytest.raises(ValidationError, match="must state status_reached"):
        _ended(FacilityLifecycle.WITHDRAWN, FacilityLifecycle.LIVE)


def test_an_ended_facility_must_cite_the_ending() -> None:
    """A refusal by a public body is a claim about a public act. It does not ride on a comment."""
    for blank in (None, "", "   "):
        with pytest.raises(ValidationError, match="must cite the ending"):
            SiteFacility(
                name="X",
                status=FacilityLifecycle.REJECTED,
                status_reached=FacilityLifecycle.CONFIRMED,
                status_citation=blank,
            )


@pytest.mark.parametrize("field", ["status_reached", "status_citation"])
def test_a_progress_stage_carries_neither_ended_field(field: str) -> None:
    value = FacilityLifecycle.CONFIRMED if field == "status_reached" else _ENDING
    with pytest.raises(ValidationError, match="qualify an ended stage"):
        SiteFacility(name="X", status=FacilityLifecycle.CONSTRUCTION, **{field: value})  # type: ignore[arg-type]


def test_operating_is_a_progress_stage_and_not_an_ending() -> None:
    fac = SiteFacility(name="X", status=FacilityLifecycle.OPERATING)
    assert not fac.is_ended
    assert _site_with(fac).campus is fac


# --- an ended project stays on the record and is never sized ------------------------------------
@pytest.mark.parametrize("status", list(FACILITY_ENDED))
def test_an_ended_data_center_is_a_facility_but_not_a_campus(status: FacilityLifecycle) -> None:
    """The #1664 refusal, for a second reason: there is no load coming."""
    fac = _ended(status, FACILITY_ENDED[status][0])
    site = _site_with(fac)
    assert site.facility is fac  # on the record, with everything its instruments said
    assert fac.it_load_mw is not None  # the disclosed figure is kept, as what was proposed
    assert site.campus is None
    assert site.has_facility_power_basis is False


def test_an_ended_project_resolves_to_no_cooling_load() -> None:
    fac = _ended()
    assert fac.cooling_model is not CoolingModelType.OFF  # the record's claim is kept
    assert cooling_models.resolve_cooling_model(fac) is CoolingModelType.OFF
    assert cooling_models.reject_heat_load(fac) is None
    # A sensitivity run that asks "what if it had been built" is still answerable.
    assert (
        cooling_models.resolve_cooling_model(fac, override=CoolingModelType.EVAPORATIVE_TOWER)
        is CoolingModelType.EVAPORATIVE_TOWER
    )


def test_the_cooling_basis_of_an_ended_project_is_an_explicit_zero(
    monkeypatch: pytest.MonkeyPatch, hydro_settings: Settings
) -> None:
    live = derive_cooling_basis(settings=hydro_settings)
    monkeypatch.setitem(SITES, "lima", _site_with(_ended()))
    ended = derive_cooling_basis(settings=hydro_settings)
    assert live.cooling_model is not CoolingModelType.OFF
    assert ended.cooling_model is CoolingModelType.OFF
    assert ended.it_load.value == 0 and ended.makeup_demand.value == 0


# --- the bundle and the basin card -------------------------------------------------------------
def test_the_facility_feed_and_manifest_carry_the_ending(monkeypatch: pytest.MonkeyPatch) -> None:
    fac = _ended(FacilityLifecycle.WITHDRAWN, FacilityLifecycle.CONSTRUCTION)
    monkeypatch.setitem(SITES, "lima", _site_with(fac))
    settings = Settings(site="lima")
    rows = facility_feed.build_facility_feed(settings)
    assert rows is not None
    row = rows[0].model_dump(mode="json")
    assert row["status"] == "withdrawn"
    assert row["status_reached"] == "construction"
    assert row["status_citation"] == _ENDING
    assert row["it_load_mw"] is not None  # what was proposed stays readable
    summary = facility_feed.build_facility_summary(settings)
    assert summary is not None
    assert summary.model_dump(mode="json")["status_reached"] == "construction"


def test_a_progress_stage_exports_no_ended_fields() -> None:
    rows = facility_feed.build_facility_feed(Settings(site="lima"))
    assert rows is not None
    assert rows[0].status_reached is None and rows[0].status_citation is None


def test_the_basin_card_names_an_ended_project_and_prints_no_load() -> None:
    line = _activity_summary(_ended(), 1)
    assert line == "data-center project rejected — no load to model"
    assert "MW" not in line
    assert "MW" in _activity_summary(SITES["lima"].facility, 1)


def test_the_basin_card_prints_a_scoped_load_with_its_scope() -> None:
    facility = SITES["fort-wayne"].facility
    assert facility is not None and facility.load_scope
    line = _activity_summary(facility, 1)
    # "live" describes the facility; the load is the permitted campus, not what runs today.
    assert line.startswith("disclosed facility (live) — IT load modeled at ~445 MW [inference]")
    assert facility.load_scope in line and "not current demand" in line
