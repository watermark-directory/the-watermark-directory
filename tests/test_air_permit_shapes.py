"""The permit-basis air model reads each permit's limits in the form that permit states them.

Five committed permits, two ways of counting tons against a synthetic-minor cap:

- hours at load — Lima P0138965 (the worked shape) and Portsmouth P0140356;
- fuel use — Sandusky P0137086, Springfield P0137676, Fort Wayne 003-47378-00530.

Every test below reads the COMMITTED extraction. Where a permit does not state a figure the model
needs, the test pins that the model says so and supplies nothing: no other site's rate, no AP-42
stand-in, no burn rate. Two tests exercise arithmetic no committed permit reaches (a fuel burn
rate stated on the record); they build an extraction under ``tmp_path`` with figures marked
SYNTHETIC, which are test inputs and not any permit's.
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
# The 2024 permit counts fuel; the 2026 modification that superseded it counts hours (#1450).
FORT_WAYNE = EXTRACTED / "idem" / "fort-wayne" / "47378f.idem.yaml"
FORT_WAYNE_2026 = EXTRACTED / "idem" / "fort-wayne" / "48840f.idem.yaml"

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


def _wire(
    monkeypatch: pytest.MonkeyPatch, slug: str, permit_path: Path, **campus_fields: Any
) -> Settings:
    """A copy of ``slug``'s profile with its campus pointed at ``permit_path``, for one test.

    ``campus_fields`` restate the fleet when the permit under test is not the one the profile
    describes: Fort Wayne's superseded 2024 permit covers 34 generators, its profile 174.

    The registered profile stays unwired; this is how a test asks what the model WOULD say.
    ``emissions._permit_path`` is redirected too, so a ``tmp_path`` extraction resolves.
    """
    profile = SITES[slug]
    campus = profile.campus
    assert campus is not None
    wired = campus.model_copy(update={"air_permit_relpath": "wired-for-test", **campus_fields})
    monkeypatch.setitem(
        SITES,
        slug,
        profile.model_copy(
            update={"facilities": tuple(wired if f is campus else f for f in profile.facilities)}
        ),
    )
    monkeypatch.setattr("watermark.air.emissions._permit_path", lambda _settings: permit_path)
    return _settings(slug)


def _copy_with(
    tmp_path: Path, source: Path, extra_limits: dict[str, Any], *, drop: tuple[str, ...] = ()
) -> Path:
    """Copy a committed extraction under ``tmp_path/extracted/``, its limits block edited.

    ``extra_limits`` adds fields; ``drop`` removes them (how a test asks what the model says of
    a permit whose table has not been transcribed).
    """
    data = safe_load(source.read_text(encoding="utf-8"))
    data["facility_wide_limits"].update(extra_limits)
    for key in drop:
        del data["facility_wide_limits"][key]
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


# --- Portsmouth: hours at load, three ratings (wired) ----------------------------------------


def test_portsmouth_reads_its_own_three_row_rate_table() -> None:
    # Tables 1 and 2 of term B.4.b)(1), printed p. 54, transcribed off the page image.
    limits = read_permit_limits(PORTSMOUTH)
    assert {p: c.value for p, c in limits.caps.items()} == {"NOx": 225.70, "CO": 126.20}
    assert limits.mechanism == "hours_at_load" and limits.gaps == []
    assert limits.citation == "OEPA Air PTI (data/extracted/oepa/portsmouth/P0140356.pti.yaml)"
    assert [(g.unit_ids, g.count) for g in limits.groups] == [
        ("P001-P186", 186),
        ("P187-P192", 6),
        ("P193-P197", 5),
    ]
    halls, mid, small = limits.groups
    nox, co = halls.lb_per_hr["NOx"], halls.lb_per_hr["CO"]
    # The permit's own figures: 76.22 lb/hr at load, where Lima's P001-P114 is 75.78.
    assert (nox.idle, nox.load, co.idle, co.load) == (12.15, 76.22, 7.08, 17.62)
    assert (mid.lb_per_hr["NOx"].idle, mid.lb_per_hr["NOx"].load) == (6.58, 37.30)
    assert (mid.lb_per_hr["CO"].idle, mid.lb_per_hr["CO"].load) == (3.88, 5.53)
    # P193-P197 print the same figure in both columns; both are kept, as a split, as printed.
    assert (small.lb_per_hr["NOx"].idle, small.lb_per_hr["NOx"].load) == (32.18, 32.18)
    assert (small.lb_per_hr["CO"].idle, small.lb_per_hr["CO"].load) == (7.38, 7.38)
    assert small.lb_per_hr["NOx"].single_point is False


def test_portsmouth_models_every_unit_the_cap_covers_at_its_own_rate() -> None:
    load = permit_factors(_mw(2.75), permit_path=PORTSMOUTH, load_regime="load", fleet_count=94)
    assert load.not_computable == {}
    assert load.factors["NOx"].per_engine_hour.value == 76.22
    assert load.factors["NOx"].per_engine_hour.source == "document"
    # The 92 units of the fleet's own rate row the profile does not count, then the two
    # smaller ratings — so the modeled scope is the cap's "P001 through P197 combined".
    assert [
        (a.unit_ids, a.count, a.per_engine_hour["NOx"].value, a.shares_fleet_rate)
        for a in load.auxiliary
    ] == [
        ("P095-P186", 92, 76.22, True),
        ("P187-P192", 6, 37.30, False),
        ("P193-P197", 5, 32.18, False),
    ]


def test_portsmouth_is_wired_and_its_scenarios_follow_from_the_permits_table() -> None:
    settings = _settings("portsmouth")
    campus = SITES["portsmouth"].campus
    assert campus is not None
    assert campus.air_permit_relpath == "oepa/portsmouth/P0140356.pti.yaml"

    base = evaluate(baseline_scenario(settings=settings), settings=settings)
    assert (base.fleet_size, base.auxiliary_units, base.modeled_units) == (94, 103, 197)
    # Testing hours are the permit's own 100 hr/yr (p. 63), not the generic fallback.
    assert base.scenario.runtime_hours.source == "derived"
    assert base.scenario.runtime_hours.value == 100.0
    # Idle NOx: 186 x 12.15 + 6 x 6.58 + 5 x 32.18 = 2,460.28 lb/hr x 100 hr / 2000 = 123.014 t.
    # Idle CO: 186 x 7.08 + 6 x 3.88 + 5 x 7.38 = 1,377.06 lb/hr -> 68.853 t.
    assert _rates(base)["NOx"].tpy.value == pytest.approx(123.014)
    assert _rates(base)["CO"].tpy.value == pytest.approx(68.853)
    assert base.any_cap_exceeded is False
    assert {e.pollutant for e in base.emissions} == {"NOx", "CO"}  # no PM standard is structured

    # Load NOx: 186 x 76.22 + 6 x 37.30 + 5 x 32.18 = 14,561.62 lb/hr. 10 hr -> 72.808 t; with
    # testing 195.822 t, under the 225.70 cap. 18 hr -> 131.055 + 123.014 = 254.069 t, over it.
    ten = _rates(evaluate(reliability_dispatch_scenario(10.0), settings=settings))["NOx"]
    assert ten.tpy.value == pytest.approx(72.808)
    assert ten.annual_tpy is not None and ten.annual_tpy.value == pytest.approx(195.822)
    assert ten.cap_status == "within"
    eighteen = evaluate(reliability_dispatch_scenario(18.0), settings=settings)
    nox = _rates(eighteen)["NOx"]
    assert nox.annual_tpy is not None and nox.annual_tpy.value == pytest.approx(254.069)
    assert nox.cap_status == "exceeded" and _rates(eighteen)["CO"].cap_status == "within"
    assert eighteen.breached_pollutants == ["NOx"]
    # (225.70 - 123.014) x 2000 / 14,561.62 = 14.1 hr of dispatch on top of testing.
    assert cap_breach_runtime("NOx", settings=settings) == pytest.approx(14.1, abs=0.05)


def test_portsmouth_note_says_the_tonnage_is_the_permitted_build_out() -> None:
    # The cap covers 197 units; the profile's fleet is the 94 in the two planned buildings. The
    # scope decides the 18-hour verdict on its own, so the note states it and puts the 94 beside
    # it: 94 x 12.15 x 100 / 2000 + 94 x 76.22 x 18 / 2000 = 57.105 + 64.482 = 121.6 t.
    settings = _settings("portsmouth")
    note = evaluate(reliability_dispatch_scenario(18.0), settings=settings).note
    assert "94 gensets in the site profile's fleet + 103 more the permit's cap covers" in note
    assert "92 x P095-P186 at the fleet's own rate" in note
    assert "6 x P187-P192, 5 x P193-P197 rated separately" in note
    assert "the permitted build-out at the stated hours, not what is installed" in note
    assert (
        "The profile's 94 units alone, with readiness testing: NOx 121.6 tpy (53.9% of cap)" in note
    )
    # Lima's fleet IS its permit's first row, so its note keeps its committed wording.
    lima = evaluate(reliability_dispatch_scenario(18.0), settings=_settings()).note
    assert lima.startswith(
        "Modeled units = 114 identical gensets + 1 rated separately by the permit"
    )


@pytest.mark.parametrize(
    "name", ["baseline", "reliability_dispatch_event_central", "reliability_dispatch_event_high"]
)
def test_portsmouth_committed_scenario_artifacts_read_as_the_report_says(name: str) -> None:
    doc = safe_load(
        (REPO_ROOT / "data" / "scenarios" / f"portsmouth.air-{name}.scenario.yaml").read_text(
            encoding="utf-8"
        )
    )
    status = {e["pollutant"]: e["cap_status"] for e in doc["emissions"]}
    expected = {
        "baseline": {"NOx": "within", "CO": "within"},
        "reliability_dispatch_event_central": {"NOx": "exceeded", "CO": "within"},
        "reliability_dispatch_event_high": {"NOx": "exceeded", "CO": "exceeded"},
    }[name]
    assert status == expected
    assert (doc["fleet_size"], doc["modeled_units"], doc["caps_known"]) == (94, 197, True)


def test_the_ledger_does_not_call_same_rate_units_rated_separately() -> None:
    from watermark import ledger

    item = ledger._burden_air(_settings("portsmouth"))
    assert item is not None
    assert item.headline.startswith(
        "197 diesel emergency gensets (94 in the site profile's fleet, + 103 more the permit's "
        "cap covers: P095-P186 at the same rate; P187-P192, P193-P197 rated separately)"
    )
    lima = ledger._burden_air(_settings())
    assert lima is not None and "+ 1 rated separately (P115)" in lima.headline


def test_a_cap_whose_rate_table_is_not_transcribed_is_undetermined_never_compliant(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Portsmouth as its extraction stood before the tables were transcribed: a cap, the
    # mechanism in prose, and nothing to count with. The model must say that, and pass nothing.
    permit = _copy_with(tmp_path, PORTSMOUTH, {}, drop=("per_engine_rates_lb_per_hr",))
    limits = read_permit_limits(permit)
    assert limits.mechanism is None and limits.groups == []
    assert len(limits.gaps) == 1 and "per_engine_rates_lb_per_hr" in limits.gaps[0]
    assert limits.mechanism_text.startswith("An hours-of-operation formula")
    for regime in ("idle", "load"):
        f = permit_factors(_mw(2.75), permit_path=permit, load_regime=regime, fleet_count=94)
        assert f.factors == {} and f.auxiliary == []
        assert set(f.not_computable) == {"NOx", "CO"}

    settings = _wire(monkeypatch, "portsmouth", permit)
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


def test_a_fleet_that_fits_no_single_rate_group_is_refused() -> None:
    with pytest.raises(ValueError, match="fits no single rate group"):
        permit_factors(_mw(2.75), permit_path=PORTSMOUTH, fleet_count=190)


# --- An incomplete table: every covered group and load bin must be accounted for ------------


def _portsmouth_edited(tmp_path: Path, edit: Any) -> Path:
    """Portsmouth's committed extraction under ``tmp_path`` with its rate table edited."""
    data = safe_load(PORTSMOUTH.read_text(encoding="utf-8"))
    edit(data["facility_wide_limits"]["per_engine_rates_lb_per_hr"])
    out = tmp_path / "extracted" / PORTSMOUTH.relative_to(EXTRACTED)
    out.parent.mkdir(parents=True)
    out.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    return out


def test_a_covered_group_with_no_table_row_is_kept_and_blocks_the_tonnage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The extraction lists three unit groups; drop the third's row from the table. The cap
    # still covers P193-P197, so the fleet tonnage must not be summed without them.
    permit = _portsmouth_edited(tmp_path, lambda rates: rates.pop("P193-P197"))
    limits = read_permit_limits(permit)
    assert [g.unit_ids for g in limits.groups] == ["P001-P186", "P187-P192", "P193-P197"]
    assert limits.groups[2].lb_per_hr == {}
    assert any("no NOx figure for P193-P197 at ≤25% load or >25% load" in g for g in limits.gaps)
    assert any("no CO figure for P193-P197" in g for g in limits.gaps)
    f = permit_factors(_mw(2.75), permit_path=permit, load_regime="load", fleet_count=94)
    assert f.factors == {} and f.auxiliary == []
    assert "P193-P197" in f.not_computable["NOx"]
    settings = _wire(monkeypatch, "portsmouth", permit)
    result = evaluate(reliability_dispatch_scenario(18.0), settings=settings)
    assert result.emissions == [] and result.any_cap_exceeded is None


def test_a_row_missing_one_load_bin_is_named_in_the_gaps(tmp_path: Path) -> None:
    permit = _portsmouth_edited(tmp_path, lambda rates: rates["P187-P192"].pop("co_gt_25pct_load"))
    limits = read_permit_limits(permit)
    assert limits.gaps == [
        "OEPA Air PTI (data/extracted/oepa/portsmouth/P0140356.pti.yaml) caps CO but carries no "
        "CO figure for P187-P192 at >25% load"
    ]
    # Idle CO is whole; load CO is not; NOx is untouched.
    idle = permit_factors(_mw(2.75), permit_path=permit, load_regime="idle", fleet_count=94)
    load = permit_factors(_mw(2.75), permit_path=permit, load_regime="load", fleet_count=94)
    assert set(idle.factors) == {"NOx", "CO"} and idle.not_computable == {}
    assert set(load.factors) == {"NOx"} and set(load.not_computable) == {"CO"}


def test_the_ap42_cross_check_never_passes_a_cap_with_units_left_out(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # P187-P192 keep their idle NOx rate and lose their load one. The testing baseline is then
    # computable (123.014 t) but an AP-42 dispatch can borrow no permit rate for the units the
    # profile does not count, so its tonnage is the 94 fleet units alone — a lower bound.
    permit = _portsmouth_edited(tmp_path, lambda rates: rates["P187-P192"].pop("nox_gt_25pct_load"))
    settings = _wire(monkeypatch, "portsmouth", permit)

    small = evaluate(reliability_dispatch_scenario(1.0, factors_basis="ap42"), settings=settings)
    nox = _rates(small)["NOx"]
    assert nox.cap_tpy == 225.70
    assert (nox.cap_status, nox.annual_tpy, nox.exceeds_cap) == ("unknown", None, False)
    assert small.any_cap_exceeded is None
    assert "leaves out permitted units" in small.note

    # A lower bound that is over the cap is over it, and says it is a lower bound.
    big = evaluate(reliability_dispatch_scenario(500.0, factors_basis="ap42"), settings=settings)
    nox = _rates(big)["NOx"]
    assert nox.cap_status == "exceeded" and big.any_cap_exceeded is True
    assert nox.annual_tpy is not None and "LOWER bound" in nox.annual_tpy.citation

    # And no hours-to-breach is worked from a rate that leaves units out.
    ap42 = load_emission_factors(basis="ap42", settings=settings)
    assert ap42 is not None
    assert cap_breach_runtime("NOx", settings=settings, factors=ap42) is None
    assert cap_breach_runtime("NOx", settings=settings) is None  # permit basis: not computable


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


def test_sandusky_co_factors_are_its_own_tables_3_and_4() -> None:
    # Tables 3-4 (lb CO/gal, printed pp. 28-29), transcribed off the page images. Unlike NOx,
    # the CO tables print one factor for Group 3 and one for Group 4, not one per engine model.
    scr, plain, alt_plain, alt_scr, house = read_permit_limits(SANDUSKY).groups
    assert (scr.lb_per_gal["CO"].fixed("idle"), scr.lb_per_gal["CO"].fixed("load")) == (
        0.091,
        0.047,
    )
    assert (plain.lb_per_gal["CO"].fixed("idle"), plain.lb_per_gal["CO"].fixed("load")) == (
        0.124,
        0.056,
    )
    for group in (alt_plain, alt_scr):
        assert (group.lb_per_gal["CO"].fixed("idle"), group.lb_per_gal["CO"].fixed("load")) == (
            0.311,
            0.056,
        )
    assert house.lb_per_gal["CO"].fixed("idle") is None  # still split by model (3512C / C32)
    assert house.lb_per_gal["CO"].bounds("idle") == (0.126, 0.222)
    assert house.lb_per_gal["CO"].bounds("load") == (0.011, 0.040)


def test_sandusky_gap_is_what_the_permit_itself_does_not_state() -> None:
    limits = read_permit_limits(SANDUSKY)
    # With Tables 3-4 transcribed, one gap is left and it is the permit's, not the extraction's:
    # the formula counts gallons and no term gives a gal/hr for any unit.
    assert len(limits.gaps) == 1 and "states no hourly fuel burn" in limits.gaps[0]
    assert all(g.fuel_gal_per_hr is None for g in limits.groups)
    for group in limits.groups:
        assert group.hourly_rate("NOx", "load") is None
        assert group.hourly_rate("CO", "load") is None
    assert "no hourly fuel burn" in limits.groups[0].why_not("NOx", "load")
    assert "alternate engine models" in limits.groups[2].why_not("NOx", "load")
    assert "no hourly fuel burn" in limits.groups[2].why_not("CO", "load")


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
    # CO through the same Group 2 gallons: 100,000 gal x 0.056 lb/gal / 2000 = 2.8 t.
    assert fuel_formula_tons(plain, "CO", gallons_load=100_000) == pytest.approx((2.8, 2.8))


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


# --- Fort Wayne: a fuel-use formula, and a burn rate the record gives only as a range --------


def test_fort_wayne_reads_as_condition_d13s_fuel_formula() -> None:
    limits = read_permit_limits(FORT_WAYNE)
    assert {p: c.value for p, c in limits.caps.items()} == {"NOx": 240.0}  # no CO limit
    assert limits.mechanism == "fuel_use"
    assert limits.mechanism_text.startswith("A fuel-use formula (D.1.3)")
    (gens,) = limits.groups
    assert (gens.unit_ids, gens.count) == ("Gen 1-Gen 34", 34)
    # D.1.3 as the CONDITION states it: 0.6 lb/gal at or below 25% electric load, 0.3 above.
    nox = gens.lb_per_gal["NOx"]
    assert (nox.fixed("idle"), nox.fixed("load")) == (0.6, 0.3)
    # 100,000 gal above 25% load x 0.3 / 2000 = 15 t; the same gallons at low load, 30 t.
    assert fuel_formula_tons(gens, "NOx", gallons_load=100_000) == pytest.approx((15.0, 15.0))
    assert fuel_formula_tons(gens, "NOx", gallons_idle=100_000) == pytest.approx((30.0, 30.0))


def test_fort_wayne_vendor_fuel_tables_are_recorded_and_not_used_as_a_burn_rate() -> None:
    data = safe_load(FORT_WAYNE.read_text(encoding="utf-8"))
    tsd = data["tsd_appendix_a"]
    # The TSD's vendor tables are on the record as printed: two candidate engines, five loads.
    assert tsd["fuel_consumption_gal_per_hr_by_load_pct"] == {
        "vendor_1": {100: 192.9, 75: 147.3, 50: 107.5, 25: 62.9, 10: 36.1},
        "vendor_2": {100: 186, 75: 146, 50: 104, 25: 51.4, 10: 20.5},
    }
    # The TSD prints the compliance factors under the opposite headings from Condition D.1.3;
    # the extraction keeps both and follows the condition.
    assert tsd["compliance_factor_table_as_printed"]["values"] == [0.6, 0.3]
    assert "[open]" in tsd["compliance_factor_discrepancy"]
    # Which engine is installed, and which load row stands for a whole bin, is not stated — so
    # no burn rate is in the field the model reads, and the tonnage stays not computable.
    assert "fuel_use_gal_per_hr" not in data["limits"]
    limits = read_permit_limits(FORT_WAYNE)
    assert len(limits.gaps) == 1 and "states no hourly fuel burn" in limits.gaps[0]
    for regime in ("idle", "load"):
        f = permit_factors(_mw(3.0), permit_path=FORT_WAYNE, load_regime=regime, fleet_count=34)
        assert f.factors == {} and f.auxiliary == []
        assert "no hourly fuel burn" in f.not_computable["NOx"]
        dumped = yaml.safe_dump(f.model_dump(mode="json"))
        assert not any(f"{r:g}" in dumped for r in _LIMA_NOX_RATES)
        # Nor any vendor row: 192.9 x 0.3, 62.9 x 0.6, the TSD's 55.0 lb/hr ceiling.
        assert not any(v in dumped for v in ("57.87", "37.74", "55 lb/hr"))


def test_fort_wayne_2026_permit_reads_as_an_hours_formula_with_no_gap() -> None:
    limits = read_permit_limits(FORT_WAYNE_2026)
    assert limits.mechanism == "hours_at_load" and limits.gaps == []
    assert {p: c.value for p, c in limits.caps.items()} == {
        "NOx": 244,
        "CO": 244,
        "VOC": 244,
    }
    (gens,) = limits.groups
    assert (gens.unit_ids, gens.count) == ("Gen 1-Gen 174", 174)
    # The permit states engine output, so no electrical rating is carried into the table.
    assert gens.rating_kw is None
    assert (gens.lb_per_hr["NOx"].idle, gens.lb_per_hr["NOx"].load) == (9.83, 34.08)
    assert (gens.lb_per_hr["CO"].idle, gens.lb_per_hr["CO"].load) == (6.72, 23.30)
    assert (gens.lb_per_hr["VOC"].idle, gens.lb_per_hr["VOC"].load) == (2.46, 8.52)
    # The VOC cap carries through to the factor set, so a check against it can be run.
    for regime, voc in (("idle", 2.46), ("load", 8.52)):
        f = permit_factors(
            _mw(2.9), permit_path=FORT_WAYNE_2026, load_regime=regime, fleet_count=174
        )
        assert set(f.factors) == {"NOx", "CO", "VOC"} and f.not_computable == {}
        assert f.factors["VOC"].per_engine_hour.value == voc


def test_a_stated_voc_cap_with_no_voc_rate_is_a_named_gap(tmp_path: Path) -> None:
    data = safe_load(FORT_WAYNE_2026.read_text(encoding="utf-8"))
    row = data["limits"]["per_engine_rates_lb_per_hr"]["group_1"]
    del row["voc_gt_25pct_load"], row["voc_le_25pct_load"]
    permit = tmp_path / "no-voc-rate.idem.yaml"
    permit.write_text(yaml.safe_dump(data), encoding="utf-8")
    limits = read_permit_limits(permit)
    assert limits.caps["VOC"].value == 244
    assert len(limits.gaps) == 1 and "caps VOC but carries no VOC rate" in limits.gaps[0]


# --- Springfield: a cap, and no per-unit figure in the permit ---------------------------------


def test_a_cap_with_no_rate_table_is_read_and_nothing_is_borrowed() -> None:
    permit = SPRINGFIELD
    limits = read_permit_limits(permit)
    assert {p: c.value for p, c in limits.caps.items()} == {"NOx": 99.1}  # the permit caps no CO
    assert limits.caps["NOx"].source == "document"
    assert limits.citation.startswith("OEPA Air PTIO (data/extracted/")
    assert limits.mechanism is None and limits.groups == []
    assert nsr_caps(permit).keys() == {"NOx"}

    for regime in ("idle", "load"):
        f = permit_factors(_mw(2.0), permit_path=permit, load_regime=regime)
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
    ("slug", "permit", "campus_fields"),
    [
        ("springfield", SPRINGFIELD, {}),
        ("fort-wayne", FORT_WAYNE, {"genset_count": 34, "genset_mw": 3.0}),
    ],
)
def test_ap42_stays_a_labelled_cross_check_and_passes_no_cap(
    slug: str, permit: Path, campus_fields: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = _wire(monkeypatch, slug, permit, **campus_fields)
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


def test_the_wired_fleets_are_lima_and_portsmouth_and_each_unwired_permit_states_why() -> None:
    wired = {
        slug
        for slug, p in SITES.items()
        if p.campus is not None and p.campus.air_permit_relpath is not None
    }
    assert wired == {"lima", "portsmouth"}
    for permit in (LIMA, PORTSMOUTH):
        assert read_permit_limits(permit).gaps == []  # a wired permit's formula evaluates
    for permit in (SANDUSKY, SPRINGFIELD, FORT_WAYNE):
        limits = read_permit_limits(permit)
        assert isinstance(limits, PermitLimits)
        assert limits.caps and limits.gaps  # a cap on the record, and a stated reason
    # Fort Wayne's permit in force would evaluate. It is unwired because publishing its air feeds
    # is a separate review, which its profile says; the formula is not what holds it back.
    assert read_permit_limits(FORT_WAYNE_2026).gaps == []


@pytest.mark.parametrize("slug", ["sandusky", "springfield", "fort-wayne"])
def test_an_unwired_peer_still_reports_unknown_not_within(slug: str) -> None:
    settings = _settings(slug)
    with pytest.raises(NotImplementedError, match="air_permit_relpath"):
        load_emission_factors(basis="permit", settings=settings)
    result = evaluate(reliability_dispatch_scenario(72.0, factors_basis="ap42"), settings=settings)
    assert result.caps_known is False and result.any_cap_exceeded is None
    assert {e.cap_status for e in result.emissions} == {"unknown"}
