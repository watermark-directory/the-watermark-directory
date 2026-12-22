"""Local assessments — the study's site-specific modules (`watermark.site.study_modules`).

A module is a class of screen only some sites can carry, attached to a host chapter. These
tests pin the three states and what separates them: **absent** (no committed record puts the
subject at the site — nothing is emitted, and that silence is the claim), ``gap`` (the
subject is on the record, the screen is not), and ``data`` / ``partial``. They also pin the
writes the build refuses, because each one is a way to publish a question — or an answer —
the record does not support.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from watermark.config import Settings
from watermark.site import study_modules
from watermark.site.impact_study import _CHAPTER_IDS, build_impact_study
from watermark.site.study_modules import (
    MODULES,
    RESERVOIR_DRAWDOWN,
    ModuleTrigger,
    build_study_modules,
    module_triggers,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
_TRIGGER = ModuleTrigger(basis="Two reservoirs hold 1,000 MG.", sources=("utility page",))


def _water_budget(*, refill: bool = True) -> dict[str, Any]:
    """A serialized `water-budget` payload, minimal for the composer's reads."""
    payload: dict[str, Any] = {
        "site": "x",
        "supply": {"caveats": ["Storage is off-stream."]},
        "budget": {
            "municipal_production": {"value": 10.0},
            "campus_makeup": {"value": 2.5},
            "gross_production_mgd": 12.5,
            "campus_share_pct": 20.0,
            "drought_reserve_days_baseline": 100.0,
            "drought_reserve_days_buildout": 80.0,
            "annual_refill_burden_mg": 912.5,
            "warnings": ["upper bound is 1.3x higher"],
        },
        "refill": None,
    }
    if refill:
        payload["refill"] = {
            "period_start": "1990-01-01",
            "period_end": "2020-12-31",
            "scenarios": [
                {"demand_mgd": 10.0, "pct_of_capacity": 30.0, "survives": True},
                {
                    "demand_mgd": 12.5,
                    "pct_of_capacity": 41.0,
                    "worst_spell_start": "1999-06-22",
                    "worst_spell_days": 300,
                    "survives": True,
                },
            ],
        }
    return payload


def _modules(payloads: dict[str, Any], triggers: dict[str, ModuleTrigger]) -> dict[str, Any]:
    return build_study_modules(payloads, site="x", triggers=triggers)


# --- the registry ---------------------------------------------------------------------------


def test_every_module_hangs_off_a_real_chapter_under_a_unique_id() -> None:
    ids = [d.id for d in MODULES]
    assert len(ids) == len(set(ids))
    for d in MODULES:
        assert d.host in _CHAPTER_IDS, f"{d.id} is hosted by unknown chapter {d.host!r}"
        assert d.id not in _CHAPTER_IDS, "a module id must not shadow a chapter id"


def test_module_gap_copy_keeps_the_panel_grammar() -> None:
    """The ask completes "Computing it requires ___" — a noun phrase, like every chapter gap."""
    for d in MODULES:
        assert d.gap.would_screen
        assert not d.gap.missing_record.lower().startswith("no ")


# --- the three states -----------------------------------------------------------------------


def test_no_trigger_means_no_module_at_all() -> None:
    """Absent, not `na`: a site with no reservoirs is not told its reservoirs are unscreened."""
    assert _modules({}, {}) == {}


def test_a_triggered_module_with_no_screen_is_a_gap_that_asks() -> None:
    (m,) = _modules({}, {"reservoir-drawdown": _TRIGGER})["water-supply"]
    assert m.status == "gap"
    assert m.gaps == [RESERVOIR_DRAWDOWN.gap]
    assert m.status_reasons == [RESERVOIR_DRAWDOWN.gap.missing_record]
    assert m.stats == [] and m.caveats == []
    assert m.trigger.basis == _TRIGGER.basis and m.trigger.sources == ["utility page"]


def test_a_screened_module_reads_data_and_tags_every_figure_inference() -> None:
    (m,) = _modules({"water-budget": _water_budget()}, {"reservoir-drawdown": _TRIGGER})[
        "water-supply"
    ]
    assert m.status == "data" and m.status_reasons == [] and m.gaps == []
    by_label = {s.label: s for s in m.stats}
    assert by_label["Campus share of water production"].value == "20"
    assert by_label["Stored reserve at buildout"].value == "80"
    assert "down from 100 days" in (by_label["Stored reserve at buildout"].sub or "")
    drought = by_label["Storage the worst gauged drought calls on"]
    # The scenario is matched on the budget's own gross demand, never picked by position.
    assert drought.value == "41" and drought.warn is False
    assert "the city alone calls on 30%" in (drought.sub or "")
    # A modelled draw against published storage: nothing here is a verified figure.
    assert {s.evidence for s in m.stats} == {"inference"}
    # Carried caveats and warnings are data — the composer drops none of them.
    assert "Storage is off-stream." in m.caveats
    assert "upper bound is 1.3x higher" in m.caveats


def test_a_dropped_refill_analysis_makes_the_module_partial_and_says_so() -> None:
    (m,) = _modules(
        {"water-budget": _water_budget(refill=False)}, {"reservoir-drawdown": _TRIGGER}
    )["water-supply"]
    assert m.status == "partial"
    assert len(m.status_reasons) == 1 and "withheld" in m.status_reasons[0]
    assert all("drought" not in s.label for s in m.stats)


def test_a_failing_drought_screen_is_flagged() -> None:
    wb = _water_budget()
    wb["refill"]["scenarios"][1]["survives"] = False
    (m,) = _modules({"water-budget": wb}, {"reservoir-drawdown": _TRIGGER})["water-supply"]
    assert next(s for s in m.stats if "drought" in s.label).warn is True


# --- the writes it refuses ------------------------------------------------------------------


def test_a_screen_never_ships_without_its_trigger() -> None:
    with pytest.raises(ValueError, match="never ships without its trigger"):
        _modules({"water-budget": _water_budget()}, {})


def test_a_trigger_with_no_source_is_refused() -> None:
    bare = ModuleTrigger(basis="Reservoirs, allegedly.", sources=())
    with pytest.raises(ValueError, match="no cited source"):
        _modules({}, {"reservoir-drawdown": bare})


def test_a_curated_module_lead_must_be_on_the_board(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        study_modules, "MODULE_GAP_LEADS", {"x": {"reservoir-drawdown": ("RAW-WATER",)}}
    )
    with pytest.raises(ValueError, match="not on the site's leads board"):
        _modules({"leads": []}, {"reservoir-drawdown": _TRIGGER})
    (m,) = _modules({"leads": [{"id": "RAW-WATER"}]}, {"reservoir-drawdown": _TRIGGER})[
        "water-supply"
    ]
    assert m.gaps[0].lead_ids == ["RAW-WATER"]


# --- riding the impact-study rows -----------------------------------------------------------


def _study(modules: dict[str, Any], *, facility: bool = True) -> list[dict[str, Any]]:
    payloads: dict[str, Any] = {}
    counts: dict[str, int] = {}
    if facility:
        payloads["facility"] = [{"key": "campus-x", "is_primary": True}]
        counts["facility"] = 1
    rows = build_impact_study(
        payloads,
        site="x",
        feed_counts=counts,
        facility_domain="live" if facility else "absent",
        modules=modules,
    )
    return [r.model_dump(mode="json", by_alias=True) for r in rows]


def test_a_module_rides_its_host_row_and_every_other_row_is_untouched() -> None:
    built = _modules({}, {"reservoir-drawdown": _TRIGGER})
    with_modules = {r["chapter"]: r for r in _study(built)}
    plain = {r["chapter"]: r for r in _study({})}
    assert [m["id"] for m in with_modules["water-supply"]["modules"]] == ["reservoir-drawdown"]
    # It never moves its host's verdict …
    assert with_modules["water-supply"]["model"] == plain["water-supply"]["model"]
    # … and a row with no module omits the key, so a site that carries none ships the same
    # bytes it shipped before modules existed.
    for chapter, row in plain.items():
        assert "modules" not in row
        if chapter != "water-supply":
            assert with_modules[chapter] == row


def test_a_watching_host_carries_no_module() -> None:
    """No disclosed project ⇒ the host is a watch state, and a module's ask would scold."""
    built = _modules({}, {"reservoir-drawdown": _TRIGGER})
    rows = {r["chapter"]: r for r in _study(built, facility=False)}
    assert rows["water-supply"]["model"]["status"] == "na"
    assert "modules" not in rows["water-supply"]


def test_a_module_on_an_unknown_chapter_fails_the_export() -> None:
    with pytest.raises(ValueError, match="unknown chapter"):
        _study({"reservoirs": []})


# --- the committed record -------------------------------------------------------------------


def test_the_reservoir_trigger_fires_only_where_the_supply_file_names_the_site() -> None:
    lima = module_triggers(Settings(site="lima"))
    assert "5 reservoirs" in lima["reservoir-drawdown"].basis
    assert lima["reservoir-drawdown"].sources
    assert module_triggers(Settings(site="urbana")) == {}


def test_lima_ships_the_reservoir_drawdown_module(lima_bundle: Path) -> None:
    rows = json.loads((lima_bundle / "feeds" / "impact-study.json").read_text(encoding="utf-8"))
    hosted = {r["chapter"]: [m["id"] for m in r["modules"]] for r in rows if "modules" in r}
    assert hosted == {"water-supply": ["reservoir-drawdown"]}
    module = next(r for r in rows if r["chapter"] == "water-supply")["modules"][0]
    assert module["status"] == "data"
    assert module["trigger"]["sources"]


def test_a_peer_ships_no_module(site_bundle: Callable[[str], Path]) -> None:
    rows = json.loads(
        (site_bundle("urbana") / "feeds" / "impact-study.json").read_text(encoding="utf-8")
    )
    assert all("modules" not in r for r in rows)


def test_committed_bundles_carry_a_module_only_where_its_feed_is_committed() -> None:
    """The fleet-wide statement of the trigger rule, over what is actually committed."""
    feed_of = {d.id: d.feed for d in MODULES}
    for path in sorted((REPO_ROOT / "web" / "sites").glob("*/feeds/impact-study.json")):
        slug = path.parents[1].name
        rows = json.loads(path.read_text(encoding="utf-8"))
        for row in rows:
            for module in row.get("modules", []):
                assert module["id"] in feed_of, f"{slug}: unregistered module {module['id']}"
                screened = (path.parent / f"{feed_of[module['id']]}.json").is_file()
                assert screened == (module["status"] != "gap"), f"{slug}/{module['id']}"
