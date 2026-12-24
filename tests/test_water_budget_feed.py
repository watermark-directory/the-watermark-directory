"""The `water-budget` content-bundle feed (#1363) — the reservoir-drawdown budget reaching the
frontend.

`watermark supply` has modelled the off-stream system since the supply layer landed, but the
site only ever showed the volume axis as "N x the Ottawa 7Q10" — the worst-case bound, not the
governing frame. This asserts the publication: the budget lands in the bundle intact, its parts
agree with each other, and a peer site does **not** inherit the reference site's reservoirs.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from watermark.config import Settings
from watermark.hydrology import supply as supply_stage
from watermark.hydrology.model import (
    PumpStation,
    RefillAdequacy,
    Reservoir,
    WaterBudget,
    WaterSupplySystem,
)
from watermark.pipeline.hydrology import load_supply_budget
from watermark.site.feeds import CONTRACT_VERSION

_CV = "2.26.0"


def _manifest(bundle: Path) -> dict[str, Any]:
    return json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))


def _budget(bundle: Path) -> dict[str, Any] | None:
    """The bundle's water-budget feed payload, or ``None`` when the site emits none."""
    ref = next((f for f in _manifest(bundle)["feeds"] if f["name"] == "water-budget"), None)
    if ref is None:
        return None
    assert ref["kind"] == "object"
    assert ref["count"] == 1
    return json.loads((bundle / ref["path"]).read_text(encoding="utf-8"))


def test_contract_version_bumped_for_the_water_budget_feed() -> None:
    """One new feed → MINOR (2.13.0 → 2.13.0), back-compatible: a reader that doesn't know
    `water-budget` is unaffected, and a pre-2.12 bundle simply has no budget to render."""
    assert CONTRACT_VERSION == _CV


def test_reference_export_emits_the_drawdown_budget(lima_bundle: Path) -> None:
    feed = _budget(lima_bundle)
    assert feed is not None, "the reference build must publish the drawdown budget"
    assert feed["site"] == "lima"
    assert feed["supply"]["site"] == "lima"
    assert feed["supply"]["reservoirs"], "a budget with no reservoirs is not publishable"
    budget = feed["budget"]
    # The frame the issue exists to publish: the campus draw read against stored water.
    assert budget["drought_reserve_days_buildout"] < budget["drought_reserve_days_baseline"]
    assert budget["drought_reserve_lost_days"] > 0
    assert budget["annual_refill_burden_mg"] > 0
    assert 0 < budget["campus_share_pct"] < 100


def test_the_storage_split_is_the_supply_systems_own_sum(lima_bundle: Path) -> None:
    """`storage_by_river` adds nothing the reservoirs do not already state: each river's figure is
    the sum of the reservoirs it lists, every reservoir is assigned to exactly one river, and the
    shares close. A split that could drift from its own reservoir table would be a second,
    unsourced capacity claim."""
    feed = _budget(lima_bundle)
    assert feed is not None
    capacity = {r["id"]: r["capacity_mg"] for r in feed["supply"]["reservoirs"]}
    listed: list[str] = []
    for row in feed["storage_by_river"]:
        assert row["capacity_mg"] == pytest.approx(sum(capacity[i] for i in row["reservoirs"]))
        listed.extend(row["reservoirs"])
    assert sorted(listed) == sorted(capacity), "every reservoir sits under exactly one river"
    total = feed["total_storage_mg"]
    assert total == pytest.approx(sum(capacity.values()))
    assert total == pytest.approx(feed["budget"]["total_storage_mg"])
    assert sum(r["share_pct"] for r in feed["storage_by_river"]) == pytest.approx(100.0, abs=0.2)


def test_the_budget_keeps_its_evidence_registers_apart(lima_bundle: Path) -> None:
    """Reservoir capacities are the utility's published figures; the campus draw is derived from
    the cooling basis. The page can only tag them differently if provenance survives the export."""
    feed = _budget(lima_bundle)
    assert feed is not None
    assert feed["budget"]["municipal_production"]["source"] == "document"
    assert feed["budget"]["campus_makeup"]["source"] == "derived"
    assert feed["budget"]["campus_consumptive"]["source"] == "derived"
    assert feed["supply"]["sources"], "the supply system names where its capacities come from"


def test_refill_adequacy_rides_only_against_the_same_storage(lima_bundle: Path) -> None:
    feed = _budget(lima_bundle)
    assert feed is not None
    refill = feed["refill"]
    assert refill is not None, "the committed sequent-peak analysis is part of the budget"
    assert refill["storage_capacity_mg"] == pytest.approx(feed["total_storage_mg"], abs=1.0)
    assert refill["scenarios"]


def test_a_peer_site_does_not_inherit_the_reference_reservoirs(
    site_bundle: Callable[[str], Path],
) -> None:
    """The supply file lives in the basin-shared `reference/hydrology/` tree under one un-slugged
    name, so an ungated export would hand Fort Wayne Lima's five reservoirs as its own. The feed
    is gated on the file's own `meta.site`."""
    assert _budget(site_bundle("fort-wayne")) is None


def test_the_loader_gates_on_the_declared_site() -> None:
    assert load_supply_budget(settings=Settings(site="lima")) is not None
    assert load_supply_budget(settings=Settings(site="fort-wayne")) is None


def _system() -> WaterSupplySystem:
    """A small two-river system — the committed one's plant figures, synthetic reservoirs."""
    real = supply_stage.load_supply(settings=Settings(site="lima"))
    assert real is not None
    return real.model_copy(
        update={
            "site": "x",
            "reservoirs": [
                Reservoir(id="a", name="A", built=1950, capacity_mg=300.0, source_river="North"),
                Reservoir(id="b", name="B", built=1950, capacity_mg=600.0, source_river="South"),
                Reservoir(id="c", name="C", built=1950, capacity_mg=100.0, source_river="North"),
            ],
            "pump_stations": [PumpStation(river="South", count=3, gage="00000001")],
        }
    )


def test_profile_orders_rivers_by_storage_and_attaches_their_stations() -> None:
    supply = _system()
    budget = supply_stage.compute_water_budget(
        supply, campus_makeup_mgd=1.0, campus_consumptive_mgd=0.8, municipal_production_mgd=10.0
    )
    profile = supply_stage.build_supply_budget_profile(supply, budget, site="x")
    assert [r.river for r in profile.storage_by_river] == ["South", "North"]
    south, north = profile.storage_by_river
    assert (south.capacity_mg, south.share_pct, south.pump_stations) == (600.0, 60.0, 3)
    assert north.reservoirs == ["a", "c"]
    # No station is on file for the North river: an absence, not a zero.
    assert north.pump_stations is None and north.gage is None


def _matched_refill(supply: WaterSupplySystem, budget: WaterBudget) -> RefillAdequacy:
    """The committed analysis re-labelled as if it had been run for ``supply`` and ``budget``."""
    real = load_supply_budget(settings=Settings(site="lima"))
    assert real is not None and real.refill is not None
    base, central = real.refill.scenarios[:2]
    return real.refill.model_copy(
        update={
            "storage_capacity_mg": supply.total_storage_mg,
            "scenarios": [
                base.model_copy(update={"demand_mgd": budget.municipal_production.value}),
                central.model_copy(update={"demand_mgd": budget.gross_production_mgd}),
            ],
        }
    )


def _synthetic() -> tuple[WaterSupplySystem, WaterBudget]:
    supply = _system()
    budget = supply_stage.compute_water_budget(
        supply, campus_makeup_mgd=1.0, campus_consumptive_mgd=0.8, municipal_production_mgd=10.0
    )
    return supply, budget


def test_profile_drops_a_refill_analysis_run_against_other_storage() -> None:
    """A drought requirement stated as a share of some OTHER storage total would read as this
    system's headroom. It is dropped whole, never rescaled."""
    supply, budget = _synthetic()
    matched = _matched_refill(supply, budget)
    kept = supply_stage.build_supply_budget_profile(supply, budget, site="x", refill=matched)
    assert kept.refill is not None
    stale = matched.model_copy(update={"storage_capacity_mg": 14413.0})
    profile = supply_stage.build_supply_budget_profile(supply, budget, site="x", refill=stale)
    assert profile.refill is None


def test_profile_drops_a_refill_analysis_run_on_another_sites_gauges() -> None:
    """The artifact is one shared path: a peer's `watermark refill --write` runs that peer's
    rivers against the same storage file, so the storage total still agrees. Only the gauges
    say whose rivers were tested."""
    supply, budget = _synthetic()
    matched = _matched_refill(supply, budget)
    own = [r.site_no for r in matched.rivers]
    kept = supply_stage.build_supply_budget_profile(
        supply, budget, site="x", refill=matched, refill_gages=own
    )
    assert kept.refill is not None
    peer = supply_stage.build_supply_budget_profile(
        supply, budget, site="x", refill=matched, refill_gages=[own[0], "09999999"]
    )
    assert peer.refill is None


def test_profile_drops_a_refill_analysis_run_for_other_demands() -> None:
    """The page presents the screen as the budget's own draws run against the gauge record. A
    cooling-basis edit moves the budget; until the analysis is re-run it tested another draw."""
    supply, budget = _synthetic()
    matched = _matched_refill(supply, budget)
    moved = supply_stage.compute_water_budget(
        supply, campus_makeup_mgd=2.5, campus_consumptive_mgd=2.0, municipal_production_mgd=10.0
    )
    profile = supply_stage.build_supply_budget_profile(supply, moved, site="x", refill=matched)
    assert profile.refill is None


def test_the_committed_refill_analysis_is_this_budgets_own() -> None:
    """The regeneration ratchet: if the committed budget and the committed analysis drift apart
    the screen silently leaves the page — so that drift fails here, naming the remedy."""
    profile = load_supply_budget(settings=Settings(site="lima"))
    assert profile is not None
    assert profile.refill is not None, (
        "the committed refill-adequacy analysis no longer matches the supply budget "
        "(storage, supply gauges or demands) — re-run `watermark refill --write`"
    )
    ran = [s.demand_mgd for s in profile.refill.scenarios]
    assert profile.budget.municipal_production.value in ran
    assert any(d == pytest.approx(profile.budget.gross_production_mgd, abs=0.011) for d in ran)
