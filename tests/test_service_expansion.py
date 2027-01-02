"""Keep conditional grid requests outside today's modeled demand."""

from pathlib import Path

import pytest

from watermark.config import Settings
from watermark.facility.consumption import annual_consumption_gwh
from watermark.facility.power import derive_power_basis, service_expansion
from watermark.hydrology.cooling import derive_cooling_basis
from watermark.hydrology.expansion import expansion_water
from watermark.site.facility import build_facility_feed
from watermark.sites import CoolingModelType, active_profile


def test_bosc_service_cases_are_whole_campus_alternatives() -> None:
    settings = Settings(site="lima")
    rows = build_facility_feed(settings)
    assert rows
    campus = rows[0]
    expansion = campus.service_expansion
    assert expansion and expansion.need == "AEP-2025-OH016"
    assert expansion.attribution == "[inference]"
    assert "2026-12-01 p.26" in expansion.source
    assert "high-confidence [inference]" in expansion.source
    assert (expansion.pue_low, expansion.pue, expansion.pue_high) == (1.1, 1.265, 1.43)
    assert expansion.load_factor == 0.9
    for case, mw, band, energy in (
        (expansion.initial, 500, (349.7, 395.3, 454.5), 3942.0),
        (expansion.ultimate, 900, (629.4, 711.5, 818.2), 7095.6),
    ):
        assert case.service_mw == mw
        assert (case.it_low_mw, case.it_mw, case.it_high_mw) == band
        assert case.annual_gwh == pytest.approx(energy)
    assert campus.design_capacity is None
    assert (campus.it_load_low_mw, campus.it_load_mw, campus.it_load_high_mw) == (250, 275, 300)
    basis = derive_power_basis(settings=settings)
    assert basis and basis.it_load.value == 275 and basis.facility_draw.value == 347.9
    assert "permitted configuration" in (basis.it_load.citation or "")
    assert "working hypothesis" in (basis.it_load.citation or "")
    assert "permitted configuration" in (basis.facility_draw.citation or "")
    assert basis.it_load.source == "derived"
    assert campus.it_load_high_mw and expansion.initial.it_low_mw > campus.it_load_high_mw
    assert round(annual_consumption_gwh(basis.facility_draw.value)) == 2743


def test_no_expansion_without_a_linked_record(tmp_path: Path) -> None:
    peers = build_facility_feed(Settings(site="fort-wayne"))
    assert peers and all(row.service_expansion is None for row in peers)
    settings = Settings(site="lima", data_dir=tmp_path)
    fac = active_profile(settings).facility
    assert fac and service_expansion(fac, settings) is None


def test_tower_balance_and_independent_municipal_budgets() -> None:
    settings = Settings(site="lima")
    rows = build_facility_feed(settings)
    assert rows and rows[0].service_expansion
    request = rows[0].service_expansion
    assert request.attribution == "[inference]"
    water = request.water
    assert water and water.pump_capacity and water.pump_capacity.value == 2.5
    assert water.wue.source == water.cycles.source == "assumption"
    assert water.wue.value == 1.8 and water.cycles.value == 5
    for row, it, makeup, blowdown, days in (
        (water.baseline, 275, 3.92, 0.78, 761.8),
        (water.initial, 395.3, 5.64, 1.13, 698.3),
        (water.ultimate, 711.5, 10.15, 2.03, 573.1),
    ):
        assert row.evaporation.value == pytest.approx(it * 24_000 * 1.8 / 3_785_411.784)
        assert row.makeup.value == pytest.approx(row.evaporation.value + row.blowdown.value)
        assert row.blowdown.source == "derived"
        assert row.blowdown.value == pytest.approx(row.makeup.value / 5)
        assert round(row.blowdown.value, 2) == blowdown
        assert round(row.makeup.value, 2) == makeup
        assert row.supply and row.supply.gross_production_mgd == pytest.approx(15 + makeup)
        assert row.supply.drought_reserve_days_buildout == days
    assert water.initial.makeup.low == pytest.approx(4.989, abs=0.001)
    assert water.ultimate.blowdown.high == pytest.approx(2.334, abs=0.001)
    assert water.ultimate.blowdown.value < water.pump_capacity.value
    assert water.ultimate.four_cycle_blowdown.value == pytest.approx(2.707, abs=0.001)
    assert water.ultimate.four_cycle_blowdown.value > water.pump_capacity.value
    current = derive_cooling_basis(settings=settings)
    assert current and current.makeup_demand and current.makeup_demand.value == 3.92


def test_tower_scenarios_need_wet_cooling_and_local_evidence() -> None:
    settings = Settings(site="lima")
    fac = active_profile(settings).facility
    assert fac
    expansion = service_expansion(fac, settings)
    assert expansion
    stages = expansion.initial, expansion.ultimate
    dry = fac.model_copy(update={"cooling_model": CoolingModelType.DRY_AIR})
    assert expansion_water(dry, settings, *stages) is None
    invalid = fac.model_copy(update={"cycles_of_concentration": 1})
    with pytest.raises(ValueError, match="cycle"):
        expansion_water(invalid, settings, *stages)
    no_ceiling = fac.model_copy(update={"blowdown_is_ceiling": False})
    other = expansion_water(no_ceiling, Settings(site="fort-wayne"), *stages)
    assert other and other.pump_capacity is None and other.initial.supply is None


def test_grid_inventory_uses_whole_campus_energy_once() -> None:
    settings = Settings(site="lima")
    rows = build_facility_feed(settings)
    assert rows and rows[0].service_expansion
    request = rows[0].service_expansion
    air = request.air
    assert air and (air.subregion, air.year) == ("RFCW", 2023)
    assert air.baseline_gwh.value == pytest.approx(2742.8436)
    for pollutant, rate, unit, expected in (
        (air.co2e, 916.054, "metric tonnes/yr", (1139692.946, 1637960.544, 2948328.978)),
        (air.nox, 0.422, "short tons/yr", (578.740, 831.762, 1497.172)),
        (air.so2, 0.412, "short tons/yr", (565.026, 812.052, 1461.694)),
    ):
        assert pollutant.annual_lb_mwh.value == rate
        values = (pollutant.baseline, pollutant.initial, pollutant.ultimate)
        assert all(v.unit == unit and v.source == "derived" for v in values)
        assert [v.value for v in values] == pytest.approx(expected, abs=0.001)
    fac = active_profile(settings).campus
    assert fac
    bare = service_expansion(fac, settings, include_impacts=False)
    assert bare and bare.air is None and bare.water is None
