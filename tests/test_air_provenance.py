"""Provenance at the air package's published boundaries (#2095: AQ-10, AQ-11, AQ-14, AQ-23).

Hermetic: the committed captured event, the Lima/Fort Wayne profiles and the Lima permit; no
network. Each test pins a case where a value was carrying a firmer tag than its basis supports,
or where an absence was being read as a clean result.
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
import yaml

from watermark.air.calibration import (
    EventAnchoredAssumptions,
    _authorized_window,
    _facility_dispatch_tag,
    _parse_dt,
    calibrate_dispatch,
    event_anchored_runtime,
    load_captured_event,
)
from watermark.air.emissions import _engine_mw_from_profile, load_emission_factors, reconcile
from watermark.config import Settings
from watermark.hydrology.model import ProvenancedValue
from watermark.ledger import _air_cap_breach_headline

REPO_ROOT = Path(__file__).resolve().parents[1]


def _settings(site: str = "lima", data_dir: Path | None = None) -> Settings:
    return Settings(
        data_dir=data_dir or REPO_ROOT / "data",
        site=site,
        econ_offline=True,
        econ_fixtures_dir=REPO_ROOT / "tests" / "fixtures" / "economics",
    )


# --- AQ-14: the "verified ceiling" ------------------------------------------------------------


def test_high_point_is_derived_only_for_exactly_one_window() -> None:
    est = calibrate_dispatch(settings=_settings())
    assert est is not None
    # Defaults: full duty, one event -> the high point IS the captured window.
    assert est.runtime_hours_high.source == "derived"
    assert not any("verified authorized-window ceiling" in c for c in est.caveats)


def test_inferred_recurrence_makes_the_high_point_an_assumption() -> None:
    ev = load_captured_event(settings=_settings())
    assert ev is not None
    est = event_anchored_runtime(ev, assumptions=EventAnchoredAssumptions(events_per_year=3.0))
    # Tripling the recurrence triples the figure — it can no longer carry a verified tag.
    assert est.runtime_hours_high.value == pytest.approx(3 * ev.authorized_window_hours.value)
    assert est.runtime_hours_high.source == "assumption"
    assert any("[inference] recurrence" in c for c in est.caveats)


def test_ledger_headline_does_not_call_the_scenario_verified() -> None:
    got = _air_cap_breach_headline(_settings())
    assert got is not None
    headline, _ = got
    assert "verified" not in headline
    assert "ceiling" not in headline
    assert "authorized" in headline and "assumed" in headline
    # The runtime is stated as annual hours, not as the window's length (the artifact carries no
    # recurrence, so an N-event run must not read as an N x 72 h order).
    assert "hours a year" in headline
    assert "-hour window" not in headline


# --- AQ-11: the engine rating's tag follows its basis ------------------------------------------


def test_lima_draft_rating_stays_a_document_value() -> None:
    mw = _engine_mw_from_profile(_settings("lima"))
    assert mw is not None
    assert mw.source == "document"
    assert mw.confidence == "medium"


def test_fort_wayne_back_derived_rating_is_an_assumption() -> None:
    # The permit states engine output, not an electrical rating: the 2.9 MW is an [inference],
    # even though its citation is an air permit.
    mw = _engine_mw_from_profile(_settings("fort-wayne"))
    assert mw is not None
    assert mw.value == pytest.approx(2.9)
    assert mw.source == "assumption"
    assert "[inference]" in (mw.citation or "")


# --- AQ-10: reconcile compares like with like -------------------------------------------------


def test_reconcile_refuses_mismatched_load_points() -> None:
    s = _settings()
    ap = load_emission_factors(basis="ap42", load_regime="load", settings=s)
    idle = load_emission_factors(basis="permit", load_regime="idle", settings=s)
    assert ap is not None and idle is not None
    with pytest.raises(ValueError, match="different load points"):
        reconcile(ap, idle)


def test_reconcile_refuses_mismatched_engine_ratings() -> None:
    s = _settings()
    ap = load_emission_factors(basis="ap42", settings=s)
    pm = load_emission_factors(basis="permit", settings=s)
    assert ap is not None and pm is not None
    other = ap.model_copy(update={"engine_mw": ProvenancedValue.assume(1.0, "MW", why="test")})
    with pytest.raises(ValueError, match="different engine ratings"):
        reconcile(other, pm)


def test_reconcile_records_what_was_compared() -> None:
    s = _settings()
    ap = load_emission_factors(basis="ap42", settings=s)
    pm = load_emission_factors(basis="permit", settings=s)
    assert ap is not None and pm is not None
    rows = reconcile(ap, pm)
    assert rows and all(r.load_regime == "load" for r in rows)
    assert all(r.engine_mw == pm.engine_mw.value for r in rows)


# --- AQ-23: the calibration reader's seams ----------------------------------------------------


def test_parse_dt_keeps_the_zone() -> None:
    est, edt = _parse_dt("2026-01-15T12:00 EST"), _parse_dt("2026-07-15T12:00 EDT")
    assert est is not None and edt is not None
    assert est.utcoffset() == timedelta(hours=-5)
    assert edt.utcoffset() == timedelta(hours=-4)
    # The generic "ET" label resolves by date: EDT in July.
    et = _parse_dt("2026-06-30T23:59 ET")
    assert et is not None and et.utcoffset() == timedelta(hours=-4)
    assert _parse_dt("2026-06-30T23:59 XYZ") is None
    assert _parse_dt("2026-06-30").tzinfo is None  # type: ignore[union-attr]


def test_window_across_an_est_edt_boundary_measures_true_hours() -> None:
    doc = {
        "orders": [
            {"id": "x", "effective": "2026-03-07T12:00 EST", "expires": "2026-03-09T12:00 EDT"}
        ]
    }
    # 48 wall-clock hours, but the clocks sprang forward: 47 real hours.
    assert _authorized_window(doc).hours == pytest.approx(47.0)


@pytest.mark.parametrize(
    ("effective", "expires", "elapsed"),
    [
        ("2026-03-07T12:00 ET", "2026-03-09T12:00 ET", 47.0),  # spring forward
        ("2026-10-31T12:00 ET", "2026-11-02T12:00 ET", 49.0),  # fall back
        ("2026-06-30T23:59 ET", "2026-07-03T23:59 ET", 72.0),  # the captured order, no change
    ],
)
def test_same_zone_window_across_dst_measures_elapsed_hours(
    effective: str, expires: str, elapsed: float
) -> None:
    # Two "ET" bounds share one ZoneInfo, which Python would subtract as wall-clock time.
    doc = {"orders": [{"id": "x", "effective": effective, "expires": expires}]}
    assert _authorized_window(doc).hours == pytest.approx(elapsed)


def test_mixed_aware_and_naive_bounds_are_refused_not_raised() -> None:
    doc = {
        "orders": [{"id": "x", "effective": "2026-06-30T23:59 ET", "expires": "2026-07-03T23:59"}]
    }
    win = _authorized_window(doc)
    assert win.verified is False and win.hours == 0.0


def _write_event(tmp_path: Path, doc: dict[str, Any]) -> Settings:
    path = tmp_path / "data" / "extracted" / "grid" / "e.event.yaml"
    path.parent.mkdir(parents=True)
    path.write_text(yaml.safe_dump(doc), encoding="utf-8")
    return _settings(data_dir=tmp_path / "data")


def test_an_unbounded_window_is_an_absence_not_a_zero_hour_event(tmp_path: Path) -> None:
    s = _write_event(tmp_path, {"event": {"name": "no window"}, "orders": []})
    assert load_captured_event(event_relpath="grid/e.event.yaml", settings=s) is None
    assert calibrate_dispatch(event_relpath="grid/e.event.yaml", settings=s) is None


def test_runtime_refuses_an_unanchored_window() -> None:
    ev = load_captured_event(settings=_settings())
    assert ev is not None
    zero = ev.model_copy(
        update={"authorized_window_hours": ProvenancedValue.assume(0.0, "hr", why="none")}
    )
    with pytest.raises(ValueError, match="no bounded authorized window"):
        event_anchored_runtime(zero)


def test_an_unrelated_verified_facility_entry_does_not_confirm_dispatch() -> None:
    doc = {
        "corridor_linkage": {
            "facility_p0138965_permit_issued": {"tag": "[verified]"},
            "facility_p0138965_gensets_dispatched": {"tag": "[open]"},
        }
    }
    assert _facility_dispatch_tag(doc) == "[open]"
    # Without the dispatch key at all, the unrelated [verified] entry still confirms nothing.
    del doc["corridor_linkage"]["facility_p0138965_gensets_dispatched"]
    assert _facility_dispatch_tag(doc) is None


def test_two_facility_dispatch_entries_are_ambiguous() -> None:
    doc = {
        "corridor_linkage": {
            "facility_a1_gensets_dispatched": {"tag": "[verified]"},
            "facility_b2_gensets_dispatched": {"tag": "[verified]"},
        }
    }
    assert _facility_dispatch_tag(doc) is None
