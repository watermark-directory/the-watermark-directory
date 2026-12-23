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
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from watermark.config import Settings
from watermark.site import study_modules
from watermark.site.impact_study import _CHAPTER_IDS, build_impact_study
from watermark.site.study_modules import (
    ENCLAVE_WATER,
    GROUNDWATER_DEPENDENT_ECOSYSTEM,
    MODULES,
    RESERVOIR_DRAWDOWN,
    WATERS_FILL,
    ModuleTrigger,
    build_study_modules,
    module_triggers,
)
from watermark.sites import SITES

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
        if d.gap is None:
            # Only a module screened from its own trigger record can never be a gap.
            assert d.feed is None, f"{d.id}: a feed-screened module needs an ask"
            continue
        assert d.gap.would_screen
        assert not d.gap.missing_record.lower().startswith("no ")


# --- the three states -----------------------------------------------------------------------


def test_no_trigger_means_no_module_at_all() -> None:
    """Absent, not `na`: a site with no reservoirs is not told its reservoirs are unscreened."""
    assert _modules({}, {}) == {}


def test_a_triggered_module_with_no_screen_is_a_gap_that_asks() -> None:
    (m,) = _modules({}, {"reservoir-drawdown": _TRIGGER})["water-supply"]
    ask = RESERVOIR_DRAWDOWN.gap
    assert ask is not None
    assert m.status == "gap"
    assert m.gaps == [ask]
    assert m.status_reasons == [ask.missing_record]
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


# --- modules screened from their own trigger record -----------------------------------------


def test_the_waters_fill_module_sums_what_the_certification_states() -> None:
    trigger = ModuleTrigger(
        basis="A certification states impacts.",
        sources=("approval.pdf",),
        record={
            "permit": "WQC-1",
            "status": "issued",
            "contested": True,
            "mitigation": ["2 acres of credits"],
            "impacts": {
                "ditch": {"permanent_relocation_lf": 3000, "fill_cubic_yards": 10},
                "wetland_a": {"fill_acres": 0.5},
                "wetland_b": {"fill_acres": 0.34},
            },
        },
    )
    (m,) = _modules({}, {"waters-fill": trigger})["stormwater"]
    assert m.status == "data"
    assert {s.label: (s.value, s.unit) for s in m.stats} == {
        "Wetland filled": ("0.84", "acres"),
        "Stream permanently relocated": ("3,000", "linear ft"),
        "Fill placed in regulated waters": ("10", "cubic yd"),
    }
    assert all(s.evidence == "verified" and "WQC-1" in (s.sub or "") for s in m.stats)
    assert "Mitigation the certification requires: 2 acres of credits." in m.caveats
    assert any("issued over organized public opposition" in c for c in m.caveats)


def test_an_enclave_with_no_disclosed_withdrawal_is_partial_and_asks_for_it() -> None:
    enclave = {
        "water": {
            "systems": [{"pwsid": "A"}, {"pwsid": "B"}],
            "population_served": 27585,
            "supply_wells": 17,
            "well_fields": 3,
            "aquifer": "Buried Valley Aquifer",
            "withdrawal_mgd": None,
        }
    }
    (m,) = _modules({"enclave": enclave}, {"enclave-water-supply": _TRIGGER})["water-supply"]
    assert m.status == "partial"
    assert m.gaps == [ENCLAVE_WATER.gap]
    assert [s.value for s in m.stats] == ["27,585", "17"]
    # The count is never turned into a quantity.
    assert all(s.unit != "MGD" for s in m.stats)
    enclave["water"]["withdrawal_mgd"] = 4.2
    enclave["water"]["withdrawal_citation"] = "state registration"
    (m,) = _modules({"enclave": enclave}, {"enclave-water-supply": _TRIGGER})["water-supply"]
    assert m.status == "data" and m.gaps == []
    assert m.stats[-1].value == "4.2" and m.stats[-1].unit == "MGD"


def _receptor(name: str, distance_m: int, *, standing: str = "reference") -> dict[str, Any]:
    return {
        "unit_name": name,
        "distance_m": distance_m,
        "groundwater_dependence": {
            "feature_type": "fen",
            "standing": standing,
            "basis": f"{name} is spring-fed.",
            "citations": ["agency page"],
            "caveat": "The polygon is not the whole preserve.",
        },
    }


def test_the_groundwater_habitat_module_measures_nearness_and_asks_for_the_rest() -> None:
    """Distance is the only figure; the dependence is tagged context; influence is the ask."""
    trigger = ModuleTrigger(
        basis="b",
        sources=("PAD-US", "agency page"),
        record={"radius_m": 5000, "receptors": [_receptor("Cedar Bog", 2489)]},
    )
    (m,) = _modules({}, {"groundwater-dependent-ecosystem": trigger})["groundwater"]
    assert m.status == "partial" and len(m.status_reasons) == 1
    assert m.gaps == [GROUNDWATER_DEPENDENT_ECOSYSTEM.gap]
    (stat,) = m.stats
    assert (stat.label, stat.value, stat.unit) == ("Distance to Cedar Bog", "2,489", "m")
    assert stat.evidence == "inference" and stat.sub is not None and "1.55 mi" in stat.sub
    assert m.caveats[0] == "Groundwater dependence [reference]: Cedar Bog is spring-fed."
    assert m.caveats[1] == "The polygon is not the whole preserve."
    assert "screening assumption" in m.caveats[-1] and "5,000 m" in m.caveats[-1]
    # Nothing in the module asserts an effect on the habitat.
    assert not any(s.warn for s in m.stats)


def test_a_protected_area_with_no_reviewed_dependence_triggers_nothing(tmp_path: Path) -> None:
    """PAD-US carries no hydrology: nearness alone is not the subject."""
    from watermark.hydrology.connectors.padus import reference_path

    settings = Settings(site="urbana", data_dir=tmp_path)
    path = reference_path(settings)
    path.parent.mkdir(parents=True)
    head = (
        "site: urbana\nfootprint: f.geojson\nradius_m: 5000\nutm_epsg: 32617\n"
        "source_url: https://example.test/padus\nsource_citation: PAD-US 4.1\nareas:\n"
    )
    area = (
        "- {{unit_name: {name}, local_name: null, state: OH, feat_class: Fee, category: Fee, "
        "owner_type: null, owner_name: null, local_owner: null, manager_type: null, "
        "manager_name: null, local_manager: null, designation_type: null, "
        "local_designation: null, gis_acres: 10.0, gap_status: null, iucn_category: null, "
        "public_access: null, date_established: null, source_date: null, "
        "aggregator_source: null, gis_source: null, comments: null, distance_m: {d}, "
        "bearing_deg: 10, groundwater_dependence: {dep}}}\n"
    )
    path.write_text(head + area.format(name="A Park", d=900, dep="null"), encoding="utf-8")
    assert "groundwater-dependent-ecosystem" not in module_triggers(settings)

    dep = (
        "{feature_type: fen, standing: reference, basis: Spring-fed., citations: [agency page], "
        "caveat: null, overlay: o.yaml}"
    )
    path.write_text(
        head
        + area.format(name="A Park", d=900, dep="null")
        + area.format(name="Far Fen", d=4000, dep=dep)
        + area.format(name="Near Fen", d=1200, dep=dep),
        encoding="utf-8",
    )
    trigger = module_triggers(settings)["groundwater-dependent-ecosystem"]
    # The nearest classed unit leads, the unclassed park is not a receptor, the dataset is cited.
    assert trigger.basis.startswith("Near Fen") and "1 more such area is" in trigger.basis
    assert trigger.sources == ("PAD-US 4.1", "agency page")
    assert [r["unit_name"] for r in trigger.record["receptors"]] == ["Near Fen", "Far Fen"]
    # Another site's inventory is never read as this one's.
    other = (head + area.format(name="Near Fen", d=1, dep=dep)).replace(
        "site: urbana", "site: lima"
    )
    path.write_text(other, encoding="utf-8")
    assert "groundwater-dependent-ecosystem" not in module_triggers(settings)


def test_the_enclave_feed_alone_does_not_demand_the_module() -> None:
    """The `enclave` feed is the whole installation profile: an enclave with no water systems
    of its own still publishes it, has no trigger, and must export without the module."""
    assert _modules({"enclave": {"water": {"systems": []}}}, {}) == {}


def test_a_module_that_says_nothing_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    mute = replace(WATERS_FILL, compose=lambda _p, _t: None)
    monkeypatch.setattr(study_modules, "MODULES", (mute,))
    with pytest.raises(ValueError, match="must say something or be absent"):
        _modules({}, {"waters-fill": _TRIGGER})


def test_a_screen_with_no_figure_and_no_ask_is_refused() -> None:
    """A triggered module never publishes as `data` on caveats alone."""
    empty = ModuleTrigger(basis="b", sources=("s",), record={"impacts": {"w": {"note": "x"}}})
    with pytest.raises(ValueError, match="no figure and no ask"):
        _modules({}, {"waters-fill": empty})


def test_a_certification_stating_no_reported_measure_does_not_trigger(tmp_path: Path) -> None:
    permit = tmp_path / "extracted" / "idem" / "urbana"
    permit.mkdir(parents=True)
    body = (
        "meta:\n  permit_number: W-1\n  source_documents: [approval.pdf]\n"
        "project:\n  jurisdictional_impacts:\n    ditch:\n      {measure}\n"
    )
    settings = Settings(site="urbana", data_dir=tmp_path)
    (permit / "w.idem.yaml").write_text(body.format(measure="reason: culvert"), encoding="utf-8")
    assert "waters-fill" not in module_triggers(settings)
    (permit / "w.idem.yaml").write_text(body.format(measure="fill_acres: 0.5"), encoding="utf-8")
    assert "waters-fill" in module_triggers(settings)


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


def test_triggers_fire_only_where_the_committed_record_puts_the_subject() -> None:
    def fired(slug: str) -> set[str]:
        return set(module_triggers(Settings(site=slug)))

    assert fired("lima") == {"reservoir-drawdown"}
    assert "5 reservoirs" in module_triggers(Settings(site="lima"))["reservoir-drawdown"].basis
    assert fired("wpafb") == {"enclave-water-supply"}
    assert fired("fort-wayne") == {"waters-fill"}
    assert fired("sidney") == set()
    assert fired("urbana") == {"groundwater-dependent-ecosystem"}
    assert fired("findlay") == set()


def test_every_fired_trigger_cites_its_record() -> None:
    for slug in ("lima", "wpafb", "fort-wayne", "urbana"):
        for module_id, trigger in module_triggers(Settings(site=slug)).items():
            assert trigger.sources, f"{slug}/{module_id}"


def _hosted(bundle: Path) -> dict[str, list[str]]:
    rows = json.loads((bundle / "feeds" / "impact-study.json").read_text(encoding="utf-8"))
    return {r["chapter"]: [m["id"] for m in r["modules"]] for r in rows if "modules" in r}


def test_lima_ships_the_reservoir_drawdown_module(lima_bundle: Path) -> None:
    assert _hosted(lima_bundle) == {"water-supply": ["reservoir-drawdown"]}


def test_a_peer_with_no_triggering_record_ships_no_module(
    site_bundle: Callable[[str], Path],
) -> None:
    assert _hosted(site_bundle("findlay")) == {}


@pytest.mark.parametrize("slug", sorted(SITES))
def test_an_exported_bundle_carries_only_registered_modules_on_their_declared_hosts(
    slug: str, site_bundle: Callable[[str], Path]
) -> None:
    """The fleet-wide statement of the registry, over what every registered site exports."""
    by_id = {d.id: d for d in MODULES}
    path = site_bundle(slug) / "feeds" / "impact-study.json"
    fired = set(module_triggers(Settings(site=slug)))
    hosted: set[str] = set()
    for row in json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []:
        for module in row.get("modules", []):
            where = f"{slug}/{module['id']}"
            d = by_id.get(module["id"])
            assert d is not None, f"{where}: unregistered module"
            assert row["chapter"] == d.host, where
            assert row["model"]["status"] != "na", f"{where}: hosted by a watch state"
            if d.feed is not None:
                screened = (path.parent / f"{d.feed}.json").is_file()
                assert screened == (module["status"] != "gap"), where
            hosted.add(module["id"])
    # What ships is exactly what the record triggers — no module dropped, none conjured.
    assert hosted == fired, slug


def test_every_registered_module_class_is_triggered_by_some_site() -> None:
    """A class no site's record triggers is untested code with a registry entry."""
    fired = {m for slug in SITES for m in module_triggers(Settings(site=slug))}
    assert fired == {d.id for d in MODULES}
