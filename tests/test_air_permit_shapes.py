"""The permit-basis air model reads each permit's limits in the form that permit states them.

Five committed permits, two ways of counting tons against a synthetic-minor cap:

- hours at load — Lima P0138965 (the worked shape) and Portsmouth P0140356;
- fuel use — Sandusky P0137086, Springfield P0137676, Fort Wayne 003-47378-00530.

Every test below reads the COMMITTED extraction. Where an extraction does not carry a figure the
model needs, the test pins that the model says so and supplies nothing: no other site's rate, no
AP-42 stand-in, no burn rate. Two tests exercise arithmetic the committed data cannot reach yet
(a three-group rate table, a fuel burn rate); they copy the committed extraction to ``tmp_path``
and add figures marked SYNTHETIC, which are test inputs and not the permit's.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

from watermark.air.emissions import (
    load_emission_factors,
    nsr_caps,
    permit_factors,
    permit_rate_groups,
)
from watermark.air.permit import (
    PermitLimits,
    fuel_formula_tons,
    read_permit_limits,
)
from watermark.air.scenario import (
    AirScenarioResult,
    baseline_scenario,
    cap_breach_runtime,
    evaluate,
    reliability_dispatch_scenario,
)
from watermark.config import Settings
from watermark.hydrology.model import ProvenancedValue
from watermark.sites import SITES
from watermark.yamlio import safe_load

REPO_ROOT = Path(__file__).resolve().parents[1]
EXTRACTED = REPO_ROOT / "data" / "extracted"

LIMA = EXTRACTED / "permits" / "4132514.epa.yaml"
PORTSMOUTH = EXTRACTED / "oepa" / "portsmouth" / "P0140356.pti.yaml"
SANDUSKY = EXTRACTED / "oepa" / "sandusky" / "P0137086.pti.yaml"
SPRINGFIELD = EXTRACTED / "oepa" / "springfield" / "P0137676.ptio.yaml"
FORT_WAYNE = EXTRACTED / "idem" / "fort-wayne" / "47378f.idem.yaml"

# Lima's certified per-engine NOx rates. No other site's factor set may ever carry them.
_LIMA_NOX_RATES = {12.15, 75.78, 13.71}


def _settings(site: str = "lima") -> Settings:
    return Settings(
        site=site,
        data_dir=REPO_ROOT / "data",
        econ_offline=True,
        econ_fixtures_dir=REPO_ROOT / "tests" / "fixtures" / "economics",
    )


def _mw(value: float) -> ProvenancedValue:
    return ProvenancedValue.from_document(value, "MW", citation="test rating")


def _wire(monkeypatch: pytest.MonkeyPatch, slug: str, permit_path: Path) -> Settings:
    """A copy of ``slug``'s profile with its campus pointed at ``permit_path``, for one test.

    The registered profile stays unwired; this is how a test asks what the model WOULD say.
    ``emissions._permit_path`` is redirected too, so a ``tmp_path`` extraction resolves.
    """
    profile = SITES[slug]
    campus = profile.campus
    assert campus is not None
    wired = campus.model_copy(update={"air_permit_relpath": "wired-for-test"})
    monkeypatch.setitem(
        SITES,
        slug,
        profile.model_copy(
            update={"facilities": tuple(wired if f is campus else f for f in profile.facilities)}
        ),
    )
    monkeypatch.setattr("watermark.air.emissions._permit_path", lambda _settings: permit_path)
    return _settings(slug)


def _copy_with(tmp_path: Path, source: Path, extra_limits: dict[str, Any]) -> Path:
    """Copy a committed extraction under ``tmp_path/extracted/`` with fields added to its limits."""
    data = safe_load(source.read_text(encoding="utf-8"))
    data["facility_wide_limits"].update(extra_limits)
    out = tmp_path / "extracted" / source.relative_to(EXTRACTED)
    out.parent.mkdir(parents=True)
    out.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    return out


def _rates(result: AirScenarioResult) -> dict[str, Any]:
    return {e.pollutant: e for e in result.emissions}


# --- Lima: the worked shape must not move -------------------------------------------------


def test_lima_reads_as_an_hours_at_load_table_of_two_rate_groups() -> None:
    limits = read_permit_limits(LIMA)
    assert limits.mechanism == "hours_at_load"
    assert limits.gaps == []
    assert {p: c.value for p, c in limits.caps.items()} == {"NOx": 235.62, "CO": 96.06}
    hall, hub = limits.groups
    assert (hall.unit_ids, hall.count) == ("P001-P114", 114)
    assert (hall.lb_per_hr["NOx"].idle, hall.lb_per_hr["NOx"].load) == (12.15, 75.78)
    assert (hub.unit_ids, hub.count, hub.lb_per_hr["NOx"].single_point) == ("P115", 1, True)
    assert limits.group_for_fleet(114) is hall
    # The ledger's reader of the same table is unchanged.
    assert permit_rate_groups(safe_load(LIMA.read_text(encoding="utf-8"))) == (
        "P001-P114",
        ["P115"],
    )


@pytest.mark.parametrize("name", ["baseline"])
def test_lima_scenarios_reproduce_the_committed_artifacts(name: str) -> None:
    # The artifact is what the bundle publishes; the generalized reader must regenerate it
    # exactly — values, citations and all.
    settings = _settings()
    committed = safe_load(
        (REPO_ROOT / "data" / "scenarios" / f"lima.air-{name}.scenario.yaml").read_text(
            encoding="utf-8"
        )
    )
    result = evaluate(baseline_scenario(settings=settings), settings=settings)
    assert result.model_dump(mode="json") == committed


def test_lima_factor_citations_keep_their_committed_wording() -> None:
    load = load_emission_factors(basis="permit", load_regime="load", settings=_settings())
    assert load is not None and load.not_computable == {}
    nox = load.factors["NOx"].per_engine_hour
    assert nox.source == "document"
    assert nox.citation == (
        "OEPA Air PTI (data/extracted/permits/4132514.epa.yaml): per-engine NOx at >25% load (B.4.b)"
    )
    (hub,) = load.auxiliary
    assert (hub.unit_ids, hub.count) == ("P115", 1)
    assert hub.per_engine_hour["NOx"].citation.endswith(
        "P115 NOx (B.4.b) — the permit rates this unit at one point, with no load split, so the "
        "same rate stands for idle testing and dispatch"
    )


# --- Portsmouth: hours at load, three ratings ----------------------------------------------


def test_portsmouth_extraction_states_the_caps_and_no_rate_table() -> None:
    # The permit's Tables 1 and 2 (lb/hr per unit group, printed p. 54) are in the PDF and not
    # in the committed extraction. Until a reviewed re-extraction adds them the model has a cap
    # and nothing to count against it — and must say that, not rate the fleet some other way.
    limits = read_permit_limits(PORTSMOUTH)
    assert {p: c.value for p, c in limits.caps.items()} == {"NOx": 225.70, "CO": 126.20}
    assert limits.mechanism is None and limits.groups == []
    assert len(limits.gaps) == 1 and "per_engine_rates_lb_per_hr" in limits.gaps[0]
    assert limits.mechanism_text.startswith("An hours-of-operation formula")

    for regime in ("idle", "load"):
        f = permit_factors(_mw(2.75), permit_path=PORTSMOUTH, load_regime=regime, fleet_count=94)
        assert f.factors == {} and f.auxiliary == []
        assert set(f.not_computable) == {"NOx", "CO"}


def test_portsmouth_wired_as_it_stands_is_undetermined_never_compliant(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = _wire(monkeypatch, "portsmouth", PORTSMOUTH)
    for scenario in (
        baseline_scenario(settings=settings),
        reliability_dispatch_scenario(72.0),
    ):
        result = evaluate(scenario, settings=settings)
        assert result.caps_known is True
        assert result.emissions == []  # no tonnage was invented
        assert result.any_cap_exceeded is None  # and none was passed
        assert result.breached_pollutants == []
        assert "UNDETERMINED, not passed" in result.note
    assert cap_breach_runtime("NOx", settings=settings) is None


# SYNTHETIC rates — round numbers chosen for hand arithmetic. NOT the permit's Table 1 / 2.
_SYNTHETIC_HOURLY = {
    "P001-P186": {
        "nox_le_25pct_load": 10.0,
        "nox_gt_25pct_load": 80.0,
        "co_le_25pct_load": 5.0,
        "co_gt_25pct_load": 20.0,
    },
    "P187-P192": {
        "nox_le_25pct_load": 6.0,
        "nox_gt_25pct_load": 40.0,
        "co_le_25pct_load": 3.0,
        "co_gt_25pct_load": 10.0,
    },
    "P193-P197": {"nox": 30.0, "co": 7.0},
}


def test_a_three_group_rate_table_models_every_unit_the_cap_covers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Portsmouth's unit structure (186 + 6 + 5, the profile's fleet being 94 of the first group)
    # with SYNTHETIC rates in the shape Lima's extraction already uses.
    permit = _copy_with(tmp_path, PORTSMOUTH, {"per_engine_rates_lb_per_hr": _SYNTHETIC_HOURLY})
    limits = read_permit_limits(permit)
    assert limits.mechanism == "hours_at_load" and limits.gaps == []
    assert [(g.unit_ids, g.count) for g in limits.groups] == [
        ("P001-P186", 186),
        ("P187-P192", 6),
        ("P193-P197", 5),
    ]
    assert limits.citation == "OEPA Air PTI (data/extracted/oepa/portsmouth/P0140356.pti.yaml)"

    load = permit_factors(_mw(2.75), permit_path=permit, load_regime="load", fleet_count=94)
    assert load.factors["NOx"].per_engine_hour.value == 80.0
    # The 92 units of the fleet's own rate group the profile does not count, then the two
    # smaller ratings — each at its own rate, so the modeled scope is the cap's P001-P197.
    assert [(a.unit_ids, a.count, a.per_engine_hour["NOx"].value) for a in load.auxiliary] == [
        ("P095-P186", 92, 80.0),
        ("P187-P192", 6, 40.0),
        ("P193-P197", 5, 30.0),
    ]
    assert "single-point" in load.auxiliary[2].note

    settings = _wire(monkeypatch, "portsmouth", permit)
    base = evaluate(baseline_scenario(settings=settings), settings=settings)
    assert (base.fleet_size, base.auxiliary_units, base.modeled_units) == (94, 103, 197)
    # No hour condition is structured in this extraction, so testing is the labelled 100 hr
    # federal fallback. Idle NOx: 186 x 10 + 6 x 6 + 5 x 30 = 2,046 lb/hr -> 102.3 tpy.
    assert base.scenario.runtime_hours.source == "assumption"
    assert _rates(base)["NOx"].tpy.value == pytest.approx(102.3)

    # Load NOx: 186 x 80 + 6 x 40 + 5 x 30 = 15,270 lb/hr. 10 hr -> 76.35 tpy; with testing
    # 178.65 tpy, under the 225.70 cap. 20 hr -> 152.7 + 102.3 = 255.0 tpy, over it.
    ten = _rates(evaluate(reliability_dispatch_scenario(10.0), settings=settings))["NOx"]
    assert ten.tpy.value == pytest.approx(76.35)
    assert ten.annual_tpy is not None and ten.annual_tpy.value == pytest.approx(178.65)
    assert ten.cap_status == "within"
    twenty = evaluate(reliability_dispatch_scenario(20.0), settings=settings)
    assert _rates(twenty)["NOx"].cap_status == "exceeded"
    assert twenty.any_cap_exceeded is True
    # (225.70 - 102.3) x 2000 / 15,270 = 16.2 hr of dispatch on top of testing.
    assert cap_breach_runtime("NOx", settings=settings) == pytest.approx(16.2)


def test_a_fleet_that_fits_no_single_rate_group_is_refused(tmp_path: Path) -> None:
    permit = _copy_with(tmp_path, PORTSMOUTH, {"per_engine_rates_lb_per_hr": _SYNTHETIC_HOURLY})
    with pytest.raises(ValueError, match="fits no single rate group"):
        permit_factors(_mw(2.75), permit_path=permit, fleet_count=190)


# --- Sandusky: a fuel-use formula ------------------------------------------------------------


def test_sandusky_reads_as_a_fuel_use_formula_with_its_committed_nox_factors() -> None:
    limits = read_permit_limits(SANDUSKY)
    assert limits.mechanism == "fuel_use"
    assert {p: c.value for p, c in limits.caps.items()} == {"NOx": 215.0, "CO": 207.9}
    assert [(g.unit_ids, g.count, g.rating_kw) for g in limits.groups] == [
        ("P001-P014", 14, 3000.0),
        ("P015-P042", 28, 3000.0),
        ("P043-P105", 63, 3000.0),
        ("P106-P182", 77, 3000.0),
        ("P183-P186", 4, None),  # the house units: the permit states heat input only
    ]
    scr, plain, alt_plain, alt_scr, _house = limits.groups
    # Groups 1-2 name one engine model: one factor per load bin (Tables 1-2).
    assert (scr.lb_per_gal["NOx"].fixed("idle"), scr.lb_per_gal["NOx"].fixed("load")) == (
        0.011,
        0.034,
    )
    assert plain.lb_per_gal["NOx"].fixed("load") == 0.314
    # Groups 3-4 are licensed against three alternate models: a range, not a factor.
    assert alt_plain.lb_per_gal["NOx"].fixed("load") is None
    assert alt_plain.lb_per_gal["NOx"].bounds("idle") == (0.105, 0.474)
    assert alt_scr.lb_per_gal["NOx"].bounds("load") == (0.030, 0.034)


def test_sandusky_gaps_name_what_the_extraction_and_the_permit_do_not_state() -> None:
    limits = read_permit_limits(SANDUSKY)
    # Tables 3-4 (CO lb/gal, printed pp. 28-29) are in the PDF and not in the extraction.
    assert any("caps CO but carries no CO rate or factor" in g for g in limits.gaps)
    # The permit counts gallons; it states no gal/hr for any unit.
    assert any("states no hourly fuel burn" in g for g in limits.gaps)
    assert all(g.fuel_gal_per_hr is None for g in limits.groups)
    for group in limits.groups:
        assert group.hourly_rate("NOx", "load") is None
    assert "no hourly fuel burn" in limits.groups[0].why_not("NOx", "load")
    assert "alternate engine models" in limits.groups[2].why_not("NOx", "load")
    assert "no CO rate or factor" in limits.groups[0].why_not("CO", "load")


def test_the_fuel_formula_is_evaluated_in_gallons_as_the_permit_counts_it() -> None:
    scr, plain, alt_plain, *_ = read_permit_limits(SANDUSKY).groups
    # Group 2 (CAT 3516E, no SCR): 100,000 gal above 25% load x 0.314 lb/gal / 2000 = 15.7 t.
    assert fuel_formula_tons(plain, "NOx", gallons_load=100_000) == pytest.approx((15.7, 15.7))
    # Both bins: 10,000 gal x 0.348 + 100,000 gal x 0.314 = 34,880 lb = 17.44 t.
    assert fuel_formula_tons(
        plain, "NOx", gallons_idle=10_000, gallons_load=100_000
    ) == pytest.approx((17.44, 17.44))
    # The same gallons through an SCR unit (Group 1): 0.034 lb/gal -> 1.7 t.
    assert fuel_formula_tons(scr, "NOx", gallons_load=100_000) == pytest.approx((1.7, 1.7))
    # Group 3's alternates bound the answer; the permit does not pick one.
    assert fuel_formula_tons(alt_plain, "NOx", gallons_load=100_000) == pytest.approx((14.9, 16.8))
    assert fuel_formula_tons(plain, "CO", gallons_load=100_000) is None  # no CO factor extracted


def test_sandusky_profile_fleet_spans_rate_groups_and_is_not_rated_at_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The profile's 182 hall units are Groups 1-4, whose NOx factors run from 0.011 to 0.474
    # lb/gal at low load (SCR vs none). No one row holds them, and the model will not pick one.
    with pytest.raises(ValueError, match="fits no single rate group"):
        permit_factors(_mw(3.0), permit_path=SANDUSKY, fleet_count=182)
    settings = _wire(monkeypatch, "sandusky", SANDUSKY)
    with pytest.raises(ValueError, match="fits no single rate group"):
        evaluate(baseline_scenario(settings=settings), settings=settings)


def test_a_fuel_use_rate_needs_a_burn_rate_and_a_fixed_factor(tmp_path: Path) -> None:
    # SYNTHETIC gal/hr for Groups 1-2 only — NOT on Sandusky's record. Where a record does state
    # a burn rate, the per-engine figure is gal/hr x lb/gal and is `derived`, not `document`.
    permit = _copy_with(
        tmp_path,
        SANDUSKY,
        {
            "fuel_use_gal_per_hr": {
                "group_1_cat_c175_scr": {"le_25pct_load": 50.0, "gt_25pct_load": 200.0},
                "group_2_cat_3516e": {"le_25pct_load": 50.0, "gt_25pct_load": 200.0},
            }
        },
    )
    scr, plain, alt_plain, *_ = read_permit_limits(permit).groups
    rate = scr.hourly_rate("NOx", "load")
    assert rate is not None and rate[0] == pytest.approx(200.0 * 0.034)
    assert plain.hourly_rate("NOx", "idle") == (
        pytest.approx(50.0 * 0.348),
        rate[1].replace(
            "200 gal/hr x 0.034 lb/gal at >25% load", "50 gal/hr x 0.348 lb/gal at ≤25% load"
        ),
    )
    assert alt_plain.hourly_rate("NOx", "load") is None

    # A fleet of Group 1's 14 units: its own rate is computable, but the cap covers P001-P186
    # and Groups 3-5 have none — so NOx is not computable fleet-wide and no partial fleet is
    # summed (that would read low against the cap).
    f = permit_factors(_mw(3.0), permit_path=permit, load_regime="load", fleet_count=14)
    assert "NOx" not in f.factors and f.auxiliary == []
    assert "alternate engine models" in f.not_computable["NOx"]


def test_a_fully_stated_fuel_use_permit_is_computable_and_derived(tmp_path: Path) -> None:
    # Fort Wayne's unit structure (one group of 34) in the fuel-use shape, every figure
    # SYNTHETIC: what the model does once a reviewed extraction carries factor AND burn rate.
    data = {
        "meta": {"issuing_agency": "Test Agency"},
        "limits": {
            "nox_tpy_combined": 240,
            "nox_emission_factors_lb_per_gal": {
                "le_25pct_load": {"G01-G34": 0.5},
                "gt_25pct_load": {"G01-G34": 0.25},
            },
            "fuel_use_gal_per_hr": {"G01-G34": {"le_25pct_load": 40.0, "gt_25pct_load": 200.0}},
        },
    }
    permit = tmp_path / "extracted" / "test" / "fuel.yaml"
    permit.parent.mkdir(parents=True)
    permit.write_text(yaml.safe_dump(data), encoding="utf-8")
    limits = read_permit_limits(permit)
    assert limits.mechanism == "fuel_use" and limits.gaps == []
    f = permit_factors(_mw(3.0), permit_path=permit, load_regime="load", fleet_count=34)
    nox = f.factors["NOx"].per_engine_hour
    assert nox.value == pytest.approx(50.0) and nox.source == "derived"
    assert "200 gal/hr x 0.25 lb/gal" in nox.citation
    assert f.citation == "Test Agency air permit (data/extracted/test/fuel.yaml)"
    assert f.not_computable == {} and f.auxiliary == []


# --- Springfield and Fort Wayne: a cap, and no per-unit figure in the extraction -------------


@pytest.mark.parametrize(
    ("permit", "cap", "label", "rating"),
    [
        (SPRINGFIELD, 99.1, "OEPA Air PTIO", 2.0),
        (FORT_WAYNE, 240.0, "Indiana DEM, Office of Air Quality air permit", 3.0),
    ],
)
def test_a_cap_with_no_rate_table_is_read_and_nothing_is_borrowed(
    permit: Path, cap: float, label: str, rating: float
) -> None:
    limits = read_permit_limits(permit)
    assert {p: c.value for p, c in limits.caps.items()} == {"NOx": cap}  # neither permit caps CO
    assert limits.caps["NOx"].source == "document"
    assert limits.citation.startswith(f"{label} (data/extracted/")
    assert limits.mechanism is None and limits.groups == []
    assert nsr_caps(permit).keys() == {"NOx"}

    for regime in ("idle", "load"):
        f = permit_factors(_mw(rating), permit_path=permit, load_regime=regime)
        assert f.basis == "permit"
        assert f.factors == {} and f.auxiliary == []
        assert set(f.not_computable) == {"NOx"}
        assert "Not computable from the permit" in f.note
        dumped = yaml.safe_dump(f.model_dump(mode="json"))
        assert not any(f"{r:g}" in dumped for r in _LIMA_NOX_RATES)


def test_springfield_mechanism_text_is_the_extractions_own_and_is_not_parsed() -> None:
    limits = read_permit_limits(SPRINGFIELD)
    # The fuel factor (155.47 lb/1,000 gal) is in the extraction's prose. The reader carries
    # that prose for a human and takes no figure from it.
    assert "155.47 lb/1,000 gal" in limits.mechanism_text
    assert limits.groups == []


@pytest.mark.parametrize(
    ("slug", "permit"), [("springfield", SPRINGFIELD), ("fort-wayne", FORT_WAYNE)]
)
def test_ap42_stays_a_labelled_cross_check_and_passes_no_cap(
    slug: str, permit: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = _wire(monkeypatch, slug, permit)
    # Permit basis: a known cap, no tonnage, no verdict.
    permit_run = evaluate(reliability_dispatch_scenario(72.0), settings=settings)
    assert permit_run.emissions == [] and permit_run.any_cap_exceeded is None

    # AP-42 basis, small dispatch: a tonnage exists and is `reference`-grounded, but the cap
    # also counts testing, which the permit supports no figure for. The cap stays on the row;
    # the standing is unknown, not "within".
    small = evaluate(reliability_dispatch_scenario(1.0, factors_basis="ap42"), settings=settings)
    nox = _rates(small)["NOx"]
    assert "ap42 factors" in nox.tpy.citation
    assert nox.cap_tpy == read_permit_limits(permit).caps["NOx"].value
    assert (nox.cap_status, nox.annual_tpy, nox.exceeds_cap) == ("unknown", None, False)
    assert small.any_cap_exceeded is None
    assert "UNDETERMINED, not passed" in small.note

    # AP-42 basis, long dispatch: the dispatch alone is over the cap, and a lower bound over a
    # cap is over it. Still labelled for what it is.
    big = evaluate(reliability_dispatch_scenario(500.0, factors_basis="ap42"), settings=settings)
    nox = _rates(big)["NOx"]
    assert nox.cap_status == "exceeded" and big.any_cap_exceeded is True
    assert nox.annual_tpy is not None and "LOWER bound" in nox.annual_tpy.citation


# --- The registry: which fleets are wired, and that the rest refuse ---------------------------


def test_only_lima_is_wired_and_every_peer_permit_reads_without_error() -> None:
    wired = {
        slug
        for slug, p in SITES.items()
        if p.campus is not None and p.campus.air_permit_relpath is not None
    }
    assert wired == {"lima"}
    for permit in (PORTSMOUTH, SANDUSKY, SPRINGFIELD, FORT_WAYNE):
        limits = read_permit_limits(permit)
        assert isinstance(limits, PermitLimits)
        assert limits.caps and limits.gaps  # a cap on the record, and a stated reason


@pytest.mark.parametrize("slug", ["portsmouth", "sandusky", "springfield", "fort-wayne"])
def test_an_unwired_peer_still_reports_unknown_not_within(slug: str) -> None:
    settings = _settings(slug)
    with pytest.raises(NotImplementedError, match="air_permit_relpath"):
        load_emission_factors(basis="permit", settings=settings)
    result = evaluate(reliability_dispatch_scenario(72.0, factors_basis="ap42"), settings=settings)
    assert result.caps_known is False and result.any_cap_exceeded is None
    assert {e.cap_status for e in result.emissions} == {"unknown"}
