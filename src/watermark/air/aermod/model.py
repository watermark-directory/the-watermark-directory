"""Typed inputs for an EPA AERMOD dispersion deck (Tier-1, #1178).

AERMOD models the ground-level concentration of a pollutant downwind of one or more
point sources (here, the site's emergency diesel gensets). A run needs three physical
inputs, modeled below as provenance-tagged Pydantic values so the deck keeps its audit
trail:

- :class:`GensetStackParams` — the per-unit **stack geometry** (release height, inside
  diameter, exit velocity, exit temperature). **Critical provenance boundary:** the Lima
  air permit (P0138965) does *not* state these — engine make/model/size is redacted as
  Confidential Business Information (Comments 16/19, Response 16). So the defaults here are
  ``assumption``-tagged screening values for a large (~2.75 MW) stationary diesel genset,
  **never** presented as the permit's. A site that later obtains the manufacturer stack
  data passes them in as ``document`` values — the model holds the seam, not a fabricated
  fact.
- :class:`AermodSource` — one point source: a location + its stack params + the per-source
  emission rate (g/s). The rate *is* grounded (permit-certified lb/hr, converted).
- :class:`ReceptorGrid` — the Cartesian receptor grid the concentrations are computed on.
- :class:`AermodControl` — the modeled pollutant, averaging periods, and terrain flag.

Contractor/site-agnostic, exactly like the rest of :mod:`watermark.air`: the model holds
*values* threaded in from the active site's profile/permit, never a hardcoded site.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from watermark.air.model import Pollutant
from watermark.hydrology.model import ProvenancedValue

# g per lb and s per hr — the lb/hr (permit rate) -> g/s (AERMOD SRCPARAM) conversion.
_G_PER_LB = 453.59237
_S_PER_HR = 3600.0
LB_PER_HR_TO_G_PER_S = _G_PER_LB / _S_PER_HR  # ~0.125998


def lb_per_hr_to_g_per_s(lb_per_hr: float) -> float:
    """Convert a permit emission rate (lb/hr) to the AERMOD source rate (g/s)."""
    return lb_per_hr * LB_PER_HR_TO_G_PER_S


class GensetStackParams(BaseModel):
    """Per-unit exhaust-stack geometry for one genset — the AERMOD ``SRCPARAM`` physicals.

    Every field is a :class:`ProvenancedValue`. For Lima these are ``assumption``-tagged
    screening values (the permit redacts engine specs as CBI); a site with disclosed
    manufacturer data supplies ``document`` values instead. See
    :func:`watermark.air.aermod.inp.assumed_stack_params`.
    """

    model_config = ConfigDict(extra="forbid")

    height_m: ProvenancedValue  # release height above ground (m)
    diameter_m: ProvenancedValue  # inside stack diameter at exit (m)
    exit_velocity_ms: ProvenancedValue  # exhaust exit velocity (m/s)
    exit_temp_k: ProvenancedValue  # exhaust exit temperature (K)

    @property
    def all_assumption(self) -> bool:
        """True if every geometry field is an asserted modeling input (not documented)."""
        return all(
            v.source == "assumption"
            for v in (self.height_m, self.diameter_m, self.exit_velocity_ms, self.exit_temp_k)
        )


class AermodSource(BaseModel):
    """One AERMOD ``POINT`` source: a location, stack geometry, and emission rate.

    ``emission_g_s`` is ``derived`` — the permit-certified per-engine rate (lb/hr) converted
    to g/s. ``x_m``/``y_m`` are model-grid metres (a local origin is fine for a single-site
    screening run); ``base_elev_m`` is the stack-base ground elevation.
    """

    model_config = ConfigDict(extra="forbid")

    src_id: str = Field(min_length=1, max_length=8)  # AERMOD source id (<=8 chars)
    pollutant: Pollutant
    x_m: float
    y_m: float
    base_elev_m: float
    emission_g_s: ProvenancedValue
    stack: GensetStackParams


class FleetLayout(BaseModel):
    """Where the modeled units sit relative to each other — the multi-source array (#2099).

    A reliability dispatch fires the fleet *together*, so the deck carries one ``POINT`` per
    permitted unit. No record in the corpus places the stacks (the permit redacts engine specs
    as CBI and no site plan locates them), so the array is a uniform grid centred on the model
    origin and its ``spacing_m`` is an ``assumption`` — exactly as the stack geometry is. It
    moves *where* the near-field peak falls and how the plumes overlap; it never changes the
    source term, which is grounded per unit.
    """

    model_config = ConfigDict(extra="forbid")

    units: int = Field(ge=1)
    columns: int = Field(ge=1)
    rows: int = Field(ge=1)
    spacing_m: ProvenancedValue
    unit_ids: list[str]  # the AERMOD source ids, in placement order

    @property
    def extent_m(self) -> tuple[float, float]:
        """The array's (x, y) span, stack centre to stack centre (m)."""
        return (
            (self.columns - 1) * self.spacing_m.value,
            (self.rows - 1) * self.spacing_m.value,
        )


class ReceptorGrid(BaseModel):
    """A uniform Cartesian receptor grid (AERMOD ``GRIDCART`` / ``XYINC``).

    ``x0``/``y0`` are the SW corner (m), ``nx``/``ny`` the counts, ``dx``/``dy`` the spacing
    (m). A modest grid centred on the fleet array is enough for a screening run.
    """

    model_config = ConfigDict(extra="forbid")

    net_id: str = Field(default="GRID1", min_length=1, max_length=8)
    x0_m: float
    y0_m: float
    nx: int = Field(ge=1)
    ny: int = Field(ge=1)
    dx_m: float = Field(gt=0)
    dy_m: float = Field(gt=0)

    @classmethod
    def centered(
        cls, *, half_extent_m: float, spacing_m: float, net_id: str = "GRID1"
    ) -> ReceptorGrid:
        """A square grid centered on the origin, spanning ±``half_extent_m`` at ``spacing_m``."""
        n = round(2 * half_extent_m / spacing_m) + 1
        return cls(
            net_id=net_id,
            x0_m=-half_extent_m,
            y0_m=-half_extent_m,
            nx=n,
            ny=n,
            dx_m=spacing_m,
            dy_m=spacing_m,
        )


# AERMOD averaging periods: short-term hour counts, plus the special ANNUAL/PERIOD tokens.
AveragePeriod = Literal["1", "3", "8", "24", "MONTH", "PERIOD", "ANNUAL"]

# How the deck turns modeled NOx into the NO2 the standard names (AQ-09). Both run AERMOD with
# ``POLLUTID NO2``, which is what lets it rank the 1-hr values by DAILY MAXIMUM, the form of the
# 1-hr NO2 standard (User's Guide §3.2.17). ``full`` is Tier 1: no conversion option, every
# modeled NOx molecule counted as NO2. ``ARM2`` is Tier 2 (``MODELOPT ARM2``, a regulatory option
# usable with DFAULT): an empirical NO2/NOx ratio from the total modeled NOx, bounded by
# ``CO ARMRATIO`` (default 0.50-0.90). The Tier 3 methods (OLM / PVMRM / GRSM) need in-stack
# NO2/NOx ratios and hourly ozone that no record here supplies, so they are not offered.
No2Conversion = Literal["full", "ARM2"]

# The deck's emission/output units, stated on its ``SO EMISUNIT`` card rather than left to
# AERMOD's defaults (AQ-25; User's Guide §3.3.13): sources in g/s, concentrations x 1.0E6 in
# µg/m³. ``AermodResult.unit`` reads ``CONC_UNIT``, so the label and the card cannot drift apart.
EMISUNIT_FACTOR = "1.0E6"  # card text, as the User's Guide writes it (1 g = 1.0E6 µg)
EMISUNIT_EMISSION_LABEL = "GRAMS/SEC"
EMISUNIT_OUTPUT_LABEL = "MICROGRAMS/M**3"
CONC_UNIT = "ug/m3"


class AermodControl(BaseModel):
    """The AERMOD control pathway: pollutant, averaging periods, terrain, title.

    ``terrain="FLAT"`` is the minimal screening assumption (the acceptance case); ``"ELEV"``
    needs AERMAP-processed receptor elevations and hill-height scales for every receptor
    (:mod:`watermark.air.aermod.terrain`, AQ-17). ``regulatory_default``
    emits ``MODELOPT DFAULT`` (the EPA regulatory option set) — on an ``ELEV`` deck only:
    ``FLAT`` is a non-default option that ``DFAULT`` silently overrides, so a flat deck is
    written without it (``inp.control_pathway``).
    """

    model_config = ConfigDict(extra="forbid")

    title: str = "Watermark AERMOD screening run"
    pollutant: Pollutant = "NOx"
    averaging_periods: tuple[AveragePeriod, ...] = ("1", "ANNUAL")
    terrain: Literal["FLAT", "ELEV"] = "FLAT"
    regulatory_default: bool = True
    flagpole_height_m: float | None = None  # receptor height above ground; None = ground level
    # The receptor high value each short-term period reports (AQ-09): the rank its NAAQS form
    # calls for (``watermark.air.aermod.naaqs.naaqs_ranks``). A period absent here reports the
    # first-high. Annual / period averages are means and take no rank.
    ranks: dict[str, int] = Field(default_factory=dict)
    # NOx only: how modeled NOx becomes NO2 (see ``No2Conversion``). Ignored for other species.
    no2_conversion: No2Conversion = "ARM2"
