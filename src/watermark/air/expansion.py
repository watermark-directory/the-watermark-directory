"""Location-based electricity inventory, independent of on-site engine dispatch."""

from pydantic import BaseModel

from watermark.hydrology.model import ProvenancedValue
from watermark.sites._model import GridAirFactors


class GridPollutant(BaseModel):
    annual_lb_mwh: ProvenancedValue
    baseline: ProvenancedValue
    initial: ProvenancedValue
    ultimate: ProvenancedValue


class ExpansionAir(BaseModel):
    subregion: str
    year: int
    baseline_gwh: ProvenancedValue
    co2e: GridPollutant
    nox: GridPollutant
    so2: GridPollutant


def expansion_air(
    factors: GridAirFactors,
    *,
    baseline_gwh: float,
    initial_gwh: float,
    ultimate_gwh: float,
    source: str,
) -> ExpansionAir:
    """Apply annual average generation rates once to each whole-campus demand."""

    def pollutant(name: str, rate: float, tons_per_lb: float, unit: str) -> GridPollutant:
        reference = ProvenancedValue.from_reference(
            rate, "lb/MWh", citation=f"{name}, {factors.citation}"
        )

        def inventory(gwh: float, basis: str) -> ProvenancedValue:
            return ProvenancedValue.derived(
                gwh * 1000 * rate * tons_per_lb,
                unit,
                citation=f"{basis}, {gwh:g} GWh x 1000 MWh/GWh x {rate:g} lb/MWh ({reference.citation})",
                confidence="low",
            )

        return GridPollutant(
            annual_lb_mwh=reference,
            baseline=inventory(baseline_gwh, "Current estimated facility draw"),
            initial=inventory(initial_gwh, f"Initial service [inference], {source}"),
            ultimate=inventory(ultimate_gwh, f"Ultimate service [inference], {source}"),
        )

    return ExpansionAir(
        subregion=factors.subregion,
        year=factors.year,
        baseline_gwh=ProvenancedValue.derived(
            baseline_gwh,
            "GWh/yr",
            citation="Current IT estimate x central PUE (rounded facility MW) x annual hours x load factor",
            confidence="low",
        ),
        co2e=pollutant("CO2e", factors.co2e_lb_mwh, 0.45359237 / 1000, "metric tonnes/yr"),
        nox=pollutant("NOx", factors.nox_lb_mwh, 1 / 2000, "short tons/yr"),
        so2=pollutant("SO2", factors.so2_lb_mwh, 1 / 2000, "short tons/yr"),
    )
