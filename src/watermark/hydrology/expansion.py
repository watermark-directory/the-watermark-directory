"""Conditional wet-tower demand at fixed IT loads. No flow enters the routed network."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel

from watermark.config import Settings
from watermark.hydrology.cooling_models import _consumptive_mgd_from_power
from watermark.hydrology.model import ProvenancedValue, WaterBudget
from watermark.hydrology.supply import compute_water_budget, load_supply
from watermark.sites import CoolingModelType, SiteFacility

if TYPE_CHECKING:
    from watermark.facility.power import ExpansionCase


class TowerCase(BaseModel):
    """Continuous operation at each IT estimate, with bounds from the IT range alone."""

    makeup: ProvenancedValue
    evaporation: ProvenancedValue
    blowdown: ProvenancedValue
    four_cycle_blowdown: ProvenancedValue
    supply: WaterBudget | None


class ExpansionWater(BaseModel):
    """Compare separate campus totals with the same cooling assumptions."""

    wue: ProvenancedValue
    cycles: ProvenancedValue
    pump_capacity: ProvenancedValue | None
    baseline: TowerCase
    initial: TowerCase
    ultimate: TowerCase


def expansion_water(
    fac: SiteFacility, settings: Settings, initial: ExpansionCase, ultimate: ExpansionCase
) -> ExpansionWater | None:
    """Keep each full-load day independent of annual utilization and the pump ceiling."""
    if (
        fac.cooling_model != CoolingModelType.EVAPORATIVE_TOWER
        or fac.it_load_mw is None
        or fac.wue_l_per_kwh is None
        or fac.cycles_of_concentration is None
    ):
        return None
    wue, cycles = fac.wue_l_per_kwh, fac.cycles_of_concentration
    if cycles <= 1 or wue <= 0:
        raise ValueError("Wet towers require positive WUE and more than one cycle")
    supply = load_supply(settings=settings)
    if supply and (supply.site != settings.site or not supply.reservoirs):
        supply = None

    def screen(stage: str, mw: float, low: float, high: float) -> TowerCase:
        def flow(factor: float, label: str) -> ProvenancedValue:
            def at(load: float) -> float:
                return _consumptive_mgd_from_power(load, wue) * factor

            return ProvenancedValue.derived(
                at(mw),
                "MGD",
                citation=f"{stage}: {mw:g} MW IT x 24 h at {wue:g} L/kWh evaporated. {label}",
                low=at(low),
                high=at(high),
            )

        evap = flow(1, "Evaporative loss")
        makeup = flow(cycles / (cycles - 1), f"Makeup = evaporation x {cycles:g} / {cycles - 1:g}")
        # Match the existing water-budget input precision. Never assign a return destination.
        budget = (
            compute_water_budget(
                supply,
                campus_makeup_mgd=round(makeup.value, 2),
                campus_consumptive_mgd=round(evap.value, 2),
                scenario_name=stage,
                makeup_citation=makeup.citation or stage,
                consumptive_citation=evap.citation or stage,
            )
            if supply
            else None
        )
        return TowerCase(
            makeup=makeup,
            evaporation=evap,
            blowdown=flow(
                1 / (cycles - 1), f"Blowdown = evaporation / {cycles - 1:g} at {cycles:g} cycles"
            ),
            four_cycle_blowdown=flow(1 / 3, "Sensitivity at four cycles: evaporation / 3"),
            supply=budget,
        )

    return ExpansionWater(
        wue=ProvenancedValue.assume(wue, "L/kWh", why=fac.wue_citation or "Wet tower assumption"),
        cycles=ProvenancedValue.assume(cycles, "ratio", why=fac.cycles_citation or "Tower cycles"),
        pump_capacity=(
            ProvenancedValue.from_document(fac.blowdown_mgd, "MGD", citation=fac.blowdown_citation)
            if fac.blowdown_is_ceiling and fac.blowdown_mgd is not None and fac.blowdown_citation
            else None
        ),
        baseline=screen(
            "Current estimate",
            fac.it_load_mw,
            fac.it_load_low_mw or fac.it_load_mw,
            fac.it_load_high_mw or fac.it_load_mw,
        ),
        initial=screen("Initial request", initial.it_mw, initial.it_low_mw, initial.it_high_mw),
        ultimate=screen(
            "Ultimate request", ultimate.it_mw, ultimate.it_low_mw, ultimate.it_high_mw
        ),
    )
