"""A site air permit's limits, in the form the permit states them (Tier-0).

A synthetic-minor permit caps a pollutant in tons a year and then says how the tons are
counted. The network's committed permits do that two ways:

- **Hours at load** (Lima P0138965, Portsmouth P0140356, Fort Wayne 003-48840-00530): tons = the
  sum over every permitted unit of ``lb/hr rate x hours``, with one rate at <=25% load and one
  above it. The rates are a table keyed by emission-unit range, so a mixed-rating fleet is
  several rows of that table.
- **Fuel use** (Sandusky P0137086, Springfield P0137676, and Fort Wayne's superseded
  003-47378-00530): tons = the sum of ``lb/gal factor x gallons burned``. The permit counts
  gallons, not hours, so a tonnage per engine-hour exists only where the record also states how
  much fuel a unit burns in an hour. Where it does not, the tonnage is **not computable** from the
  permit, and this module says so instead of supplying a burn rate.

:func:`read_permit_limits` reads one committed extraction into a :class:`PermitLimits`. It reads
structured fields only (never the extraction's prose), it reads nothing from any other site's
permit, and every figure it does not find is named in ``gaps``. The extraction fields it reads
are listed in ``src/watermark/air/CLAUDE.md`` ("The permit-limits contract").
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Literal, cast

from pydantic import BaseModel, ConfigDict

from watermark.air.model import LoadRegime, Pollutant
from watermark.hydrology.model import ProvenancedValue
from watermark.yamlio import safe_load

# How the permit counts tons against its cap. ``None`` on a :class:`PermitLimits` means the
# extraction carries a cap but no structured rate or factor table to count it with.
CapMechanism = Literal["hours_at_load", "fuel_use"]

LB_PER_TON = 2000.0

# The pollutants a synthetic-minor permit caps, with the extraction's key stem for each.
_CAP_KEYS: tuple[tuple[Pollutant, str], ...] = (
    ("NOx", "nox"),
    ("CO", "co"),
    ("VOC", "voc"),
)

# The extraction's suffix for each of the permit's two load bins.
_BIN: dict[LoadRegime, str] = {"idle": "le_25pct_load", "load": "gt_25pct_load"}
_BIN_LABEL: dict[LoadRegime, str] = {"idle": "≤25% load", "load": ">25% load"}
_REGIMES: tuple[LoadRegime, ...] = ("idle", "load")

_HOURLY_RATES = "per_engine_rates_lb_per_hr"
_FUEL_BURN = "fuel_use_gal_per_hr"


def unit_range_count(ids: str) -> int:
    """How many emission units a permit id range names: ``"P001-P114"`` -> 114, ``"P115"`` -> 1."""
    lo, _, hi = ids.partition("-")
    if not hi:
        return 1
    a, b = int("".join(c for c in lo if c.isdigit())), int("".join(c for c in hi if c.isdigit()))
    if b < a:
        raise ValueError(f"emission-unit range {ids!r} runs backwards")
    return b - a + 1


def expand_unit_ids(ids: str) -> list[str]:
    """Every emission-unit id a permit range names: ``"P001-P003"`` -> ``["P001","P002","P003"]``.

    Keeps the range's own prefix and zero-padding, so an expanded id is the permit's own label
    for that unit. A bare id (``"P115"``) expands to itself.
    """
    lo, _, hi = ids.partition("-")
    if not hi:
        return [lo]
    prefix = lo.rstrip("0123456789")
    width = len(lo) - len(prefix)
    start = int(lo[len(prefix) :])
    return [f"{prefix}{n:0{width}d}" for n in range(start, start + unit_range_count(ids))]


class LoadSplit(BaseModel):
    """One per-unit figure at the permit's two load bins (``idle`` <=25% load, ``load`` above).

    ``single_point`` marks a unit the permit rates with one figure and no load split (Lima's
    P115 HUBGEN): that figure stands for both bins, and the substitution is carried here so a
    reader can say so.
    """

    model_config = ConfigDict(extra="forbid")

    idle: float | None = None
    load: float | None = None
    single_point: bool = False

    def at(self, regime: LoadRegime) -> float | None:
        return self.idle if regime == "idle" else self.load


class FuelFactor(BaseModel):
    """A group's ``lb/gal`` factor at each load bin, by the engine model the permit names.

    A permit that fixes one engine model for a group states one factor per bin. A permit that
    licenses the group against alternate models (Sandusky's Groups 3-5) states one per model,
    and does not say which will be installed — so the group has a range, not a factor.
    """

    model_config = ConfigDict(extra="forbid")

    idle: dict[str, float] = {}
    load: dict[str, float] = {}

    def alternatives(self, regime: LoadRegime) -> dict[str, float]:
        return self.idle if regime == "idle" else self.load

    def fixed(self, regime: LoadRegime) -> float | None:
        """The one factor the permit states for this bin, or ``None`` if it states alternates."""
        alts = self.alternatives(regime)
        return next(iter(alts.values())) if len(alts) == 1 else None

    def bounds(self, regime: LoadRegime) -> tuple[float, float] | None:
        """``(lowest, highest)`` factor the permit licenses for this bin, or ``None`` if none."""
        alts = self.alternatives(regime)
        return (min(alts.values()), max(alts.values())) if alts else None


class RateGroup(BaseModel):
    """One row of the permit's rate (or factor) table: a set of units counted alike.

    ``key`` is the extraction's own label for the row. ``unit_ids`` is the permit's emission-unit
    id range where the extraction gives one, and ``count`` the number of units it names.
    ``lb_per_hr`` is populated under an hours-at-load formula, ``lb_per_gal`` under a fuel-use
    one; ``fuel_gal_per_hr`` only where the record states a unit's hourly fuel burn.
    """

    model_config = ConfigDict(extra="forbid")

    key: str
    unit_ids: str | None = None
    count: int | None = None
    rating_kw: float | None = None
    lb_per_hr: dict[Pollutant, LoadSplit] = {}
    lb_per_gal: dict[Pollutant, FuelFactor] = {}
    fuel_gal_per_hr: LoadSplit | None = None

    def hourly_rate(self, pollutant: Pollutant, regime: LoadRegime) -> tuple[float, str] | None:
        """This group's ``lb/hr`` per unit for one pollutant at one load bin, and how it is known.

        Under an hours-at-load formula it is the permit's own rate. Under a fuel-use formula it
        is ``gal/hr x lb/gal`` — computable only when the record states the burn rate and the
        permit fixes one factor. ``None`` when the permit does not support the figure;
        :meth:`why_not` gives the reason.
        """
        split = self.lb_per_hr.get(pollutant)
        if split is not None:
            rate = split.at(regime)
            if rate is None:
                return None
            if split.single_point:
                return rate, (
                    "the permit rates this unit at one point, with no load split, so the same "
                    "rate stands for idle testing and dispatch"
                )
            return rate, "at the requested load point"
        factor = self.lb_per_gal.get(pollutant)
        burn = self.fuel_gal_per_hr.at(regime) if self.fuel_gal_per_hr is not None else None
        fixed = factor.fixed(regime) if factor is not None else None
        if fixed is None or burn is None:
            return None
        return burn * fixed, (
            f"{burn:g} gal/hr x {fixed:g} lb/gal at {_BIN_LABEL[regime]} (fuel-use formula)"
        )

    def states(self, pollutant: Pollutant, regime: LoadRegime) -> bool:
        """Whether the extraction carries ANY figure for this pollutant at this load bin.

        A rate, or a factor (a range across alternate engine models counts: it is stated).
        Says nothing about whether hours convert to tons — that is :meth:`hourly_rate`.
        """
        split = self.lb_per_hr.get(pollutant)
        if split is not None and split.at(regime) is not None:
            return True
        factor = self.lb_per_gal.get(pollutant)
        return factor is not None and bool(factor.alternatives(regime))

    def why_not(self, pollutant: Pollutant, regime: LoadRegime) -> str:
        """Why :meth:`hourly_rate` is ``None`` for this group — the missing figure, named."""
        label = self.unit_ids or self.key
        split = self.lb_per_hr.get(pollutant)
        if split is not None:
            return f"{label}: no {pollutant} rate at {_BIN_LABEL[regime]} in the extraction"
        factor = self.lb_per_gal.get(pollutant)
        if factor is None:
            return f"{label}: the extraction carries no {pollutant} rate or factor for this group"
        alts = factor.alternatives(regime)
        if not alts:
            return (
                f"{label}: no {pollutant} lb/gal factor at {_BIN_LABEL[regime]} in the extraction"
            )
        if len(alts) > 1:
            lo, hi = min(alts.values()), max(alts.values())
            return (
                f"{label}: the permit licenses alternate engine models ({', '.join(alts)}) with "
                f"{pollutant} factors from {lo:g} to {hi:g} lb/gal and does not say which is "
                "installed"
            )
        return (
            f"{label}: the permit counts {pollutant} by gallons burned ({next(iter(alts.values())):g} "
            "lb/gal) and no hourly fuel burn for these units is on the record, so hours do not "
            "convert to tons"
        )


class PermitLimits(BaseModel):
    """What one air permit's extraction states about its caps and how they are counted."""

    model_config = ConfigDict(extra="forbid")

    citation: str  # "<agency label> (data/extracted/<relpath>)"
    caps: dict[Pollutant, ProvenancedValue]
    mechanism: CapMechanism | None
    # The extraction's own description of the compliance formula, verbatim — context for a
    # reader, never parsed for figures.
    mechanism_text: str = ""
    groups: list[RateGroup] = []
    # What stops a permit-basis tonnage being counted from this extraction, each line naming
    # the missing figure. Empty when the permit's formula can be evaluated as stated.
    gaps: list[str] = []

    def group_for_fleet(self, fleet_count: int | None) -> RateGroup | None:
        """The rate group the profile's identical fleet sits in.

        The first row of the permit's table when no fleet size is given; otherwise the first row
        naming at least ``fleet_count`` units. ``None`` when the table is empty. A fleet that
        fits no single row spans rate groups, which this model does not split: it raises rather
        than rate the whole fleet at one row's figure.
        """
        if not self.groups:
            return None
        if fleet_count is None:
            return self.groups[0]
        for g in self.groups:
            if g.count is not None and g.count >= fleet_count:
                return g
        rows = ", ".join(f"{g.unit_ids or g.key} ({g.count})" for g in self.groups)
        raise ValueError(
            f"the profile's fleet of {fleet_count} fits no single rate group of {self.citation} "
            f"[{rows}] — it spans groups the permit rates differently, and rating it at one "
            "group's figure would misstate the rest"
        )


def _mapping(value: Any) -> dict[str, Any]:
    """``value`` if it is a mapping, else an empty one — an absent block reads as no fields."""
    return cast("dict[str, Any]", value) if isinstance(value, dict) else {}


def extracted_relpath(permit_path: Path) -> str:
    """The extraction's path under ``data/extracted/``, for a citation.

    Falls back to ``permits/<name>`` for a path outside an ``extracted`` tree, which keeps an
    out-of-band permit's citation in the shape Lima's has always had.
    """
    parts = permit_path.parts
    if "extracted" in parts:
        i = len(parts) - 1 - parts[::-1].index("extracted")
        return "/".join(parts[i + 1 :])
    return f"permits/{permit_path.name}"


def _permit_label(data: dict[str, Any]) -> str:
    """A short label for the instrument, from the extraction's own agency and program fields."""
    action, meta = _mapping(data.get("action")), _mapping(data.get("meta"))
    agency = str(action.get("agency") or meta.get("issuing_agency") or "").strip()
    program = str(action.get("program") or meta.get("permit_level") or "")
    if "Ohio EPA" in agency:
        return "OEPA Air PTIO" if "Install and Operate" in program else "OEPA Air PTI"
    return f"{agency} air permit" if agency else "air permit"


def permit_citation(permit_path: Path, data: dict[str, Any] | None = None) -> str:
    """``"<label> (data/extracted/<relpath>)"`` for one permit extraction."""
    if data is None:
        data = load_permit(permit_path)
    return f"{_permit_label(data)} (data/extracted/{extracted_relpath(permit_path)})"


def load_permit(permit_path: Path) -> dict[str, Any]:
    return cast("dict[str, Any]", safe_load(permit_path.read_text(encoding="utf-8")) or {})


def limits_block(data: dict[str, Any]) -> dict[str, Any]:
    """The extraction's facility-wide limits mapping, wherever that extraction files it.

    Lima's hangs off the recorded ``action``; the later Ohio EPA transcriptions file
    ``facility_wide_limits`` at the top level; Springfield's and Fort Wayne's file ``limits``.
    """
    action = _mapping(data.get("action"))
    for holder, key in (
        (action, "facility_wide_limits"),
        (data, "facility_wide_limits"),
        (data, "limits"),
    ):
        block = holder.get(key)
        if isinstance(block, dict):
            return block
    return {}


def rates_term(block: dict[str, Any]) -> str:
    """The permit term the rate table sits under, e.g. ``"B.4.b"`` — from ``basis``, if named."""
    m = re.search(r"\((B\.\d+\.[a-z])\)", str(block.get("basis") or ""))
    return m.group(1) if m else ""


def _unit_groups(data: dict[str, Any]) -> dict[int, dict[str, Any]]:
    """The extraction's numbered emission-unit groups (``emission_unit_groups.groups``)."""
    rows = _mapping(data.get("emission_unit_groups")).get("groups")
    out: dict[int, dict[str, Any]] = {}
    for row in rows or []:
        if isinstance(row, dict) and isinstance(row.get("group"), int):
            out[row["group"]] = row
    return out


def _group_shell(key: str, numbered: dict[int, dict[str, Any]]) -> RateGroup:
    """A rate group's identity from its table key: a unit range, or a numbered group."""
    m = re.match(r"group_(\d+)", key)
    if m and int(m.group(1)) in numbered:
        row = numbered[int(m.group(1))]
        rating = row.get("rating_ekw")
        return RateGroup(
            key=key,
            unit_ids=str(row["units"]) if row.get("units") else None,
            count=int(row["count"]) if row.get("count") is not None else None,
            rating_kw=float(rating) if rating is not None else None,
        )
    try:
        return RateGroup(key=key, unit_ids=key, count=unit_range_count(key))
    except ValueError:
        return RateGroup(key=key)


def _hourly_groups(rates: dict[str, Any], numbered: dict[int, dict[str, Any]]) -> list[RateGroup]:
    out: list[RateGroup] = []
    for key, row in rates.items():
        if not isinstance(row, dict):
            continue
        group = _group_shell(str(key), numbered)
        for pol, stem in _CAP_KEYS:
            idle, load = row.get(f"{stem}_{_BIN['idle']}"), row.get(f"{stem}_{_BIN['load']}")
            if idle is not None or load is not None:
                group.lb_per_hr[pol] = LoadSplit(
                    idle=float(idle) if idle is not None else None,
                    load=float(load) if load is not None else None,
                )
            elif row.get(stem) is not None:
                flat = float(row[stem])
                group.lb_per_hr[pol] = LoadSplit(idle=flat, load=flat, single_point=True)
        out.append(group)
    return out


def _fuel_groups(block: dict[str, Any], numbered: dict[int, dict[str, Any]]) -> list[RateGroup]:
    groups: dict[str, RateGroup] = {}
    for pol, stem in _CAP_KEYS:
        table = block.get(f"{stem}_emission_factors_lb_per_gal")
        if not isinstance(table, dict):
            continue
        for regime, suffix in _BIN.items():
            for key, value in (table.get(suffix) or {}).items():
                group = groups.setdefault(str(key), _group_shell(str(key), numbered))
                factor = group.lb_per_gal.setdefault(pol, FuelFactor())
                alts = (
                    {str(m): float(f) for m, f in value.items()}
                    if isinstance(value, dict)
                    else {"": float(value)}
                )
                factor.alternatives(regime).update(alts)
    burn = block.get(_FUEL_BURN)
    for key, row in (burn if isinstance(burn, dict) else {}).items():
        if str(key) in groups and isinstance(row, dict):
            idle, load = row.get(_BIN["idle"]), row.get(_BIN["load"])
            groups[str(key)].fuel_gal_per_hr = LoadSplit(
                idle=float(idle) if idle is not None else None,
                load=float(load) if load is not None else None,
            )
    return list(groups.values())


def read_permit_limits(permit_path: Path) -> PermitLimits:
    """Read one committed air-permit extraction into the limits it states.

    Structured fields only. A cap the extraction states is ``document``-sourced; a rate or
    factor table it does not carry leaves ``mechanism`` ``None`` and a line in ``gaps`` — the
    permit PDF may well carry the table, and transcribing it is a reviewed extraction step.
    """
    data = load_permit(permit_path)
    block = limits_block(data)
    label = _permit_label(data)
    rel = extracted_relpath(permit_path)
    cite = f"{label} (data/extracted/{rel})"
    cap_cite = f"{label} facility-wide synthetic-minor cap (data/extracted/{rel})"
    basis = str(block.get("basis") or block.get("basis_nox_co") or "")

    caps: dict[Pollutant, ProvenancedValue] = {}
    for pol, stem in _CAP_KEYS:
        value = block.get(f"{stem}_tpy", block.get(f"{stem}_tpy_combined"))
        if value is not None:
            caps[pol] = ProvenancedValue.from_document(
                float(value), "tpy", citation=f"{cap_cite}: {basis}".rstrip(": ")
            )

    numbered = _unit_groups(data)
    rates = block.get(_HOURLY_RATES)
    mechanism: CapMechanism | None = None
    groups: list[RateGroup] = []
    if isinstance(rates, dict) and rates:
        mechanism, groups = "hours_at_load", _hourly_groups(rates, numbered)
    else:
        groups = _fuel_groups(block, numbered)
        if groups:
            mechanism = "fuel_use"
    if mechanism is not None:
        # The cap covers every unit group the extraction lists, tabled or not. A listed group
        # with no row in the table stays in ``groups`` with no figures, so the completeness
        # check in ``permit_factors`` sees it and the fleet tonnage is never summed without it.
        tabled = {g.unit_ids for g in groups if g.unit_ids}
        for number in sorted(numbered):
            shell = _group_shell(f"group_{number}", numbered)
            if shell.unit_ids and shell.unit_ids not in tabled:
                groups.append(shell)

    gaps: list[str] = []
    if caps and mechanism is None:
        gaps.append(
            f"{cite} states the cap ({', '.join(f'{p} {v.value:g} tpy' for p, v in caps.items())}) "
            "but carries no per-unit rate table (per_engine_rates_lb_per_hr) and no fuel factor "
            "table (<pollutant>_emission_factors_lb_per_gal), so no tonnage can be counted "
            "against it"
        )
    for pol in caps:
        if mechanism is None:
            continue
        if not any(pol in g.lb_per_hr or pol in g.lb_per_gal for g in groups):
            gaps.append(f"{cite} caps {pol} but carries no {pol} rate or factor for any unit group")
            continue
        # Otherwise name each covered group and load bin the table leaves out: one populated
        # group does not make the account complete.
        for g in groups:
            bins = [_BIN_LABEL[r] for r in _REGIMES if not g.states(pol, r)]
            if bins:
                gaps.append(
                    f"{cite} caps {pol} but carries no {pol} figure for {g.unit_ids or g.key} "
                    f"at {' or '.join(bins)}"
                )
    if mechanism == "fuel_use":
        unburned = [
            g
            for g in groups
            if g.fuel_gal_per_hr is None or any(g.fuel_gal_per_hr.at(r) is None for r in _REGIMES)
        ]
        if len(unburned) == len(groups) and all(g.fuel_gal_per_hr is None for g in groups):
            gaps.append(
                f"{cite} counts emissions by gallons burned and states no hourly fuel burn "
                f"({_FUEL_BURN}) for any unit group, so engine-hours do not convert to tons"
            )
        elif unburned:
            gaps.append(
                f"{cite} counts emissions by gallons burned and states no hourly fuel burn "
                f"({_FUEL_BURN}) at one or both load bins for "
                f"{', '.join(g.unit_ids or g.key for g in unburned)}, so those units' "
                "engine-hours do not convert to tons"
            )

    text = block.get("mechanism") or block.get("nox_compliance_method") or ""
    return PermitLimits(
        citation=cite,
        caps=caps,
        mechanism=mechanism,
        mechanism_text=" ".join(str(text).split()),
        groups=groups,
        gaps=gaps,
    )


def fuel_formula_tons(
    group: RateGroup, pollutant: Pollutant, *, gallons_idle: float = 0.0, gallons_load: float = 0.0
) -> tuple[float, float] | None:
    """The permit's fuel-use formula for one group, in the unit the permit counts: gallons.

    ``tons = (factor at <=25% load x gallons there + factor above 25% x gallons there) / 2000``.
    Returns ``(low, high)`` tons — equal where the permit fixes one engine model, a range where
    it licenses alternates. ``None`` when the group has no factor for a bin that burned fuel.
    """
    factor = group.lb_per_gal.get(pollutant)
    if factor is None:
        return None
    low = high = 0.0
    for regime, gallons in (("idle", gallons_idle), ("load", gallons_load)):
        if gallons == 0:
            continue
        bounds = factor.bounds(cast("LoadRegime", regime))
        if bounds is None:
            return None
        low += bounds[0] * gallons / LB_PER_TON
        high += bounds[1] * gallons / LB_PER_TON
    return low, high
