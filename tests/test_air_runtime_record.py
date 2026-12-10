"""Runtime from the record: the permit's hour conditions and the event's windows (AQ-12, AQ-13).

Hermetic: the committed Lima permit extraction and captured PJM §202(c) event, plus synthetic
records staged under ``tmp_path``; no network.

- AQ-12 (#2107): the testing baseline is the permit's own non-emergency cap, not a generic
  federal allowance, and every scenario reports its per-engine hours against the permit's hour
  conditions.
- AQ-13 (#2108): the event's backup-generation windows are read as a set (not the first order
  with two bounds), the statutory window is kept beside them with an inclusive end date, and the
  recurrence defaults to what the record counts.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

from watermark.air import scenario as scenario_mod
from watermark.air.calibration import (
    _authorized_window,
    _statutory_window,
    calibrate_dispatch,
    event_anchored_scenario,
    load_captured_event,
)
from watermark.air.emissions import (
    EngineHourConditions,
    engine_hour_conditions,
    load_engine_hour_conditions,
)
from watermark.air.scenario import baseline_runtime, baseline_scenario, evaluate, hour_checks
from watermark.config import Settings

REPO_ROOT = Path(__file__).resolve().parents[1]
LIMA_PERMIT = REPO_ROOT / "data" / "extracted" / "permits" / "4132514.epa.yaml"


def _settings(data_dir: Path | None = None) -> Settings:
    return Settings(
        data_dir=data_dir or REPO_ROOT / "data",
        site="lima",
        econ_offline=True,
        econ_fixtures_dir=REPO_ROOT / "tests" / "fixtures" / "economics",
    )


# --- AQ-12: the permit's hour conditions -----------------------------------------------------


def test_lima_permit_hour_conditions_are_document_values() -> None:
    cond = engine_hour_conditions(LIMA_PERMIT)
    assert cond.non_emergency_hr_per_yr is not None
    assert cond.non_emergency_hr_per_yr.value == 100.0
    assert cond.non_emergency_hr_per_yr.source == "document"
    assert cond.pte_basis_hr_per_yr is not None and cond.pte_basis_hr_per_yr.value == 500.0
    assert cond.testing_required is False
    assert "4132514.epa.yaml" in cond.non_emergency_hr_per_yr.citation


def test_a_permit_without_hour_conditions_reads_as_absent(tmp_path: Path) -> None:
    doc = yaml.safe_load(LIMA_PERMIT.read_text(encoding="utf-8"))
    del doc["action"]["engine_hour_conditions"]
    path = tmp_path / "p.epa.yaml"
    path.write_text(yaml.safe_dump(doc), encoding="utf-8")
    assert engine_hour_conditions(path) == EngineHourConditions()


def test_baseline_is_the_permit_cap_not_the_federal_default() -> None:
    rt = baseline_runtime(_settings())
    assert rt.value == 100.0
    # Read from the permit, applied on the stated whole-allowance assumption: derived, and it
    # says the permit requires no testing so the figure is an upper bound.
    assert rt.source == "derived"
    assert "4132514.epa.yaml" in rt.citation
    assert "upper bound" in rt.citation
    assert baseline_scenario(settings=_settings()).runtime_hours == rt


def test_baseline_falls_back_to_the_federal_default_as_an_assumption(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        scenario_mod, "load_engine_hour_conditions", lambda **_: EngineHourConditions()
    )
    rt = baseline_runtime(_settings())
    assert rt.value == 100.0
    assert rt.source == "assumption"
    assert "no permit hour cap on record" in (rt.citation or "")


def test_no_permit_means_no_hour_checks() -> None:
    sc = baseline_scenario(settings=_settings())
    assert hour_checks(sc, None, 100.0) == []


def test_baseline_sits_at_the_non_emergency_cap_not_over_it() -> None:
    res = evaluate(baseline_scenario(settings=_settings()), settings=_settings())
    checks = {c.condition: c for c in res.hour_checks}
    assert set(checks) == {"non_emergency_cap", "pte_basis"}
    assert checks["non_emergency_cap"].engine_hours == 100.0
    assert not checks["non_emergency_cap"].exceeded
    assert not checks["pte_basis"].exceeded


def test_event_dispatch_hours_add_to_testing_and_the_crossing_stays_open() -> None:
    s = _settings()
    est = calibrate_dispatch(settings=s)
    assert est is not None
    res = evaluate(event_anchored_scenario(est, band="high"), settings=s)
    checks = {c.condition: c for c in res.hour_checks}
    ne = checks["non_emergency_cap"]
    # 72 h of dispatch on top of 100 h of testing, per engine, in the same year.
    assert ne.engine_hours == pytest.approx(172.0)
    assert ne.exceeded
    # A crossing is conditional on how emergency-order hours are classified, which no record
    # here settles — the meaning says so rather than asserting a lost emergency status.
    assert "[open]" in ne.meaning
    assert not checks["pte_basis"].exceeded


# --- AQ-13: the event's windows, read from the record ----------------------------------------


def test_lima_event_reads_the_backup_generation_order_only() -> None:
    ev = load_captured_event(settings=_settings())
    assert ev is not None
    assert ev.order_id == "202-26-33"
    assert [w.order_id for w in ev.authorization_windows] == ["202-26-33"]
    assert ev.authorization_windows[0].hours == pytest.approx(72.0)
    # 202-26-32 directs specified generating units: named, and visibly not counted.
    assert ev.other_orders == ["202-26-32"]
    assert any("202-26-32" in c and "do not authorize" in c for c in ev.caveats)


def test_statutory_window_is_kept_beside_the_order_window_and_inclusive() -> None:
    ev = load_captured_event(settings=_settings())
    assert ev is not None
    assert (ev.statutory_window_start, ev.statutory_window_end) == ("2026-06-29", "2026-07-03")
    # "June 29 through July 3" is five whole days, not the 96 h a midnight subtraction gives.
    assert ev.statutory_window_hours == pytest.approx(120.0)
    assert ev.authorized_window_hours.value == pytest.approx(72.0)


def test_uncaptured_extension_is_noted_and_not_used() -> None:
    ev = load_captured_event(settings=_settings())
    assert ev is not None
    assert ev.uncaptured_extensions == ["202-26-33A (through 2026-07-07)"]
    assert ev.authorized_window_hours.value == pytest.approx(72.0)


def test_recurrence_defaults_to_the_record_count() -> None:
    est = calibrate_dispatch(settings=_settings())
    assert est is not None
    assert est.events_per_year.value == 1.0
    assert est.events_per_year.source == "derived"
    assert "not a forecast" in (est.events_per_year.citation or "")
    assert "202-26-32" in (est.events_per_year.citation or "")
    assert est.runtime_hours_high.source == "derived"


def _order(oid: str, eff: str, exp: str, *, backup: bool | None = True) -> dict[str, Any]:
    o: dict[str, Any] = {"id": oid, "effective": eff, "expires": exp}
    if backup is not None:
        o["backup_generation"] = backup
    return o


def test_a_non_backup_order_listed_first_does_not_dimension_the_window() -> None:
    doc = {
        "orders": [
            _order("units", "2026-06-29T00:00 ET", "2026-07-09T00:00 ET", backup=False),
            _order("backup", "2026-06-30T23:59 ET", "2026-07-03T23:59 ET"),
        ]
    }
    win = _authorized_window(doc)
    assert win.order_id == "backup" and win.hours == pytest.approx(72.0)


def test_several_backup_windows_are_a_set_measured_by_their_union() -> None:
    doc = {
        "orders": [
            _order("a", "2026-07-01T00:00 ET", "2026-07-03T00:00 ET"),
            _order("b", "2026-07-02T00:00 ET", "2026-07-04T00:00 ET"),  # overlaps a by 24 h
            _order("c", "2026-08-01T00:00 ET", "2026-08-02T00:00 ET"),
        ]
    }
    win = _authorized_window(doc)
    assert [w.order_id for w in win.windows] == ["a", "b", "c"]
    # 48 + 48 + 24 = 120 h summed; the 24 h overlap counts once -> 96 h.
    assert win.hours == pytest.approx(96.0)
    assert "a" in win.citation and "c" in win.citation


def test_a_record_without_marks_reads_every_bounded_order() -> None:
    doc = {"orders": [_order("x", "2026-06-30T23:59 ET", "2026-07-03T23:59 ET", backup=None)]}
    assert _authorized_window(doc).hours == pytest.approx(72.0)


def test_statutory_fallback_counts_the_end_date_whole(tmp_path: Path) -> None:
    doc = {
        "event": {
            "name": "dates only",
            "statutory_emergency_window": {"start": "2026-06-29", "end": "2026-07-03"},
        },
        "orders": [],
    }
    assert _statutory_window(doc)[2] == pytest.approx(120.0)
    path = tmp_path / "data" / "extracted" / "grid" / "e.event.yaml"
    path.parent.mkdir(parents=True)
    path.write_text(yaml.safe_dump(doc), encoding="utf-8")
    ev = load_captured_event(
        event_relpath="grid/e.event.yaml", settings=_settings(tmp_path / "data")
    )
    assert ev is not None
    assert ev.authorized_window_hours.value == pytest.approx(120.0)
    assert ev.authorization_windows == []
    assert "inclusive" in ev.citations[0]


def test_lima_load_engine_hour_conditions_resolves_through_the_profile() -> None:
    cond = load_engine_hour_conditions(settings=_settings())
    assert cond is not None and cond.non_emergency_hr_per_yr is not None


# --- review regressions (#2234) ---------------------------------------------------------------


def test_windows_mixing_zoned_and_unzoned_bounds_are_refused_not_raised() -> None:
    doc = {
        "orders": [
            _order("naive", "2026-07-01T00:00", "2026-07-02T00:00"),
            _order("utc", "2026-07-03T00:00 UTC", "2026-07-04T00:00 UTC"),
        ]
    }
    win = _authorized_window(doc)
    assert win.verified is False and win.hours == 0.0


def test_bounds_span_the_windows_whatever_order_they_are_listed_in() -> None:
    doc = {
        "orders": [
            _order("later", "2026-07-03T00:00 UTC", "2026-07-04T00:00 UTC"),
            _order("outer", "2026-07-01T00:00 UTC", "2026-07-05T00:00 UTC"),
            _order("earlier", "2026-07-01T00:00 UTC", "2026-07-02T00:00 UTC"),
        ]
    }
    win = _authorized_window(doc)
    assert (win.start, win.end) == ("2026-07-01T00:00 UTC", "2026-07-05T00:00 UTC")
    assert win.hours == pytest.approx(96.0)


def test_statutory_caveat_states_the_relationship_it_measured(tmp_path: Path) -> None:
    doc = {
        "event": {
            "name": "short statute",
            "statutory_emergency_window": {"start": "2026-07-01", "end": "2026-07-01"},
        },
        "orders": [_order("b", "2026-07-01T00:00 UTC", "2026-07-03T00:00 UTC")],
    }
    path = tmp_path / "data" / "extracted" / "grid" / "e.event.yaml"
    path.parent.mkdir(parents=True)
    path.write_text(yaml.safe_dump(doc), encoding="utf-8")
    ev = load_captured_event(
        event_relpath="grid/e.event.yaml", settings=_settings(tmp_path / "data")
    )
    assert ev is not None
    statutory = [c for c in ev.caveats if c.startswith("The statutory emergency window")]
    assert len(statutory) == 1
    assert (
        "inclusive: 24 h) is narrower than the backup-generation authorization (48 h)"
        in (statutory[0])
    )
    assert "wider" not in statutory[0]


def test_hour_checks_compare_before_rounding() -> None:
    cond = engine_hour_conditions(LIMA_PERMIT)
    sc = baseline_scenario(settings=_settings())
    over = sc.model_copy(
        update={"runtime_hours": sc.runtime_hours.model_copy(update={"value": 100.004})}
    )
    checks = {c.condition: c for c in hour_checks(over, cond, 100.0)}
    assert checks["non_emergency_cap"].exceeded
    exact = {c.condition: c for c in hour_checks(sc, cond, 100.0)}
    assert not exact["non_emergency_cap"].exceeded
