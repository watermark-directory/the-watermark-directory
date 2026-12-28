"""Genset emission-factor loaders + AP-42/permit reconciliation (Tier-0, #1175).

Two grounded sources feed the emissions inventory, each returning a
:class:`~watermark.air.model.GensetEmissionFactors`:

- :func:`ap42_factors` — the generic EPA **AP-42 §3.4** prior, read from the committed
  reference dataset (``data/reference/air/emission-factors/ap42-3.4.yaml``). The full
  criteria-pollutant set, on a per-MWh and per-engine-hour basis.
- :func:`permit_factors` — the site air permit's **certified** per-engine rates and
  Tier-2 standards, read from the committed permit extraction. Partial (the pollutants
  the permit isolates) but higher confidence.

:func:`reconcile` puts them side by side per pollutant. AP-42 is the modeling default;
the permit is the cross-check (and it typically comes in *lower* — a modern Tier-2 engine
beats AP-42 "uncontrolled"). :func:`load_emission_factors` is the profile-driven entry
point: it resolves the engine rating and permit path from the active site, never a
hardcoded Lima/Bistrozzi value.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, cast

from pydantic import BaseModel, ConfigDict

from watermark.air.model import (
    CAPPED_POLLUTANTS,
    PERMIT_LIMIT_POLLUTANTS,
    POLLUTANTS,
    AuxiliaryUnits,
    EmissionFactor,
    FactorBasis,
    FactorReconciliation,
    GensetEmissionFactors,
    LoadRegime,
    Pollutant,
)
from watermark.air.permit import (
    PermitLimits,
    RateGroup,
    limits_block,
    load_permit,
    permit_citation,
    rates_term,
    read_permit_limits,
)
from watermark.air.permit import expand_unit_ids as expand_unit_ids
from watermark.air.permit import unit_range_count as unit_range_count
from watermark.config import Settings, get_settings
from watermark.hydrology.model import ProvenancedValue
from watermark.logging import get_logger
from watermark.sites import GensetRatingBasis, active_profile
from watermark.yamlio import safe_load

log = get_logger(__name__)

# The committed AP-42 §3.4 reference dataset, relative to ``settings.reference_dir``.
_AP42_RELPATH = "air/emission-factors/ap42-3.4.yaml"

# Ultra-low-sulfur diesel cap (40 CFR 1090.305): 15 ppm S = 0.0015 wt-%. The AP-42 SOx
# factor scales with fuel sulfur; evaluated here at the permit fuel spec.
_ULSD_SULFUR_WT_PCT = 0.0015


def permit_rate_groups(permit: dict[str, Any]) -> tuple[str, list[str]]:
    """The permit's (identical-fleet rate key, [separately-rated id ranges]) from its extraction.

    The first row of the permit's hourly rate table is the fleet's; every other row is a unit
    group the permit rates separately (#2110). Raises ``KeyError`` when the extraction carries
    no such table.
    """
    keys = [str(k) for k in (limits_block(permit).get("per_engine_rates_lb_per_hr") or {})]
    if not keys:
        raise KeyError("per_engine_rates_lb_per_hr")
    return keys[0], keys[1:]


def _surplus_ids(group: RateGroup, fleet_count: int) -> str:
    """The id range of a rate group's units beyond the profile's fleet, e.g. ``"P095-P186"``."""
    if group.unit_ids is None:
        return group.key
    ids = expand_unit_ids(group.unit_ids)[fleet_count:]
    return ids[0] if len(ids) == 1 else f"{ids[0]}-{ids[-1]}"


def _auxiliary_units(
    limits: PermitLimits,
    fleet_group: RateGroup | None,
    *,
    fleet_count: int | None,
    load_regime: LoadRegime,
    term: str,
    skip: set[Pollutant],
) -> list[AuxiliaryUnits]:
    """Every permitted unit the cap covers beyond the profile's identical fleet (#2110).

    Two kinds, each at the rate the permit gives it. First, the units of the fleet's own rate
    group that the profile does not count (Portsmouth's permit rates 186 units alike and the
    profile models the 94 of them tied to the two planned buildings). Second, every other row
    of the rate table. A group rated with a single figure (Lima's P115 HUBGEN) has no load split
    in the permit, so that one rate stands for both regimes — a substitution recorded in the
    citation, not hidden. ``skip`` names the pollutants that are not computable fleet-wide: no
    group carries a rate for one of those, so a partial fleet is never summed.
    """
    out: list[AuxiliaryUnits] = []
    for group in limits.groups:
        ids, count, note = group.unit_ids or group.key, group.count, ""
        surplus = group is fleet_group
        if surplus:
            if fleet_count is None or count is None or count <= fleet_count:
                continue
            ids, count = _surplus_ids(group, fleet_count), count - fleet_count
            note = (
                f"units of rate group {group.unit_ids or group.key} beyond the profile's fleet of "
                f"{fleet_count}, at that group's own rate; the id range assumes the profile's "
                "fleet is the group's first units, which changes no tonnage (the rate is shared)"
            )
        if count is None:
            continue
        per_hr: dict[Pollutant, ProvenancedValue] = {}
        for pol in PERMIT_LIMIT_POLLUTANTS:
            rate = group.hourly_rate(pol, load_regime) if pol not in skip else None
            if rate is None:
                continue
            value, why = rate
            flat = pol in group.lb_per_hr and group.lb_per_hr[pol].single_point
            if flat:
                note = note or "single-point rate (no load split in the permit)"
            where = f" ({term})" if term else ""
            why_text = f"{ids} {pol}{where} — {why}" if flat else f"{ids} {pol} {why}{where}"
            make = (
                ProvenancedValue.from_document
                if pol in group.lb_per_hr
                else ProvenancedValue.derived
            )
            per_hr[pol] = make(round(value, 4), "lb/hr", citation=f"{limits.citation}: {why_text}")
        if per_hr:
            out.append(
                AuxiliaryUnits(
                    unit_ids=ids,
                    count=count,
                    per_engine_hour=per_hr,
                    note=note,
                    shares_fleet_rate=surplus,
                )
            )
    return out


def _load_ap42(settings: Settings) -> dict[str, Any]:
    path = settings.reference_dir / _AP42_RELPATH
    if not path.is_file():
        raise FileNotFoundError(f"AP-42 §3.4 reference dataset missing: {path}")
    return cast("dict[str, Any]", safe_load(path.read_text(encoding="utf-8")))


def _engine_mw_from_profile(settings: Settings) -> ProvenancedValue | None:
    """The site's per-engine rated output, tagged by how the rating is grounded (or ``None``).

    The provenance follows ``SiteFacility.genset_rating_basis`` (#1771), not the citation's
    source document (AQ-11): a rating the record states is ``document``; one back-derived from
    engine output at an assumed generator efficiency (Fort Wayne) is an ``assumption`` — an
    ``[inference]`` — even though the citation is an air permit. The rating needs *a* citation,
    not specifically an air permit: AP-42 needs only the rating, so a fleet cited by a site-plan
    / filing disclosure (``disclosure_citation``) still grounds a Tier-0 inventory. (The permit
    basis separately refuses without a wired ``air_permit_relpath``.)
    """
    fac = active_profile(settings).campus
    if fac is None or fac.genset_mw is None or fac.genset_rating_basis is None:
        # No facility, or a site-plan-grounded facility with no disclosed gensets.
        return None
    citation = fac.air_permit_citation or fac.disclosure_citation
    if citation is None:
        # A rating with no record behind it at all — never model an uncited fleet.
        return None
    basis = fac.genset_rating_basis
    if basis is GensetRatingBasis.DERIVED:
        return ProvenancedValue.assume(
            fac.genset_mw,
            "MW",
            why=(
                "[inference] per-engine rating back-derived (no electrical rating on the record; "
                f"genset_rating_basis=derived) — basis: {citation}"
            ),
        )
    # ``disclosed`` (the issued permit states it), or one of the two draft grades — ``draft_only``
    # (stated on the draft notice, CBI-redacted in the issued permit) and ``draft_pending``
    # (stated on a draft whose final has not issued). Either draft is still a record figure, at
    # medium confidence; the profile's citation already names the draft.
    return ProvenancedValue.from_document(
        fac.genset_mw,
        "MW",
        citation=citation,
        confidence="high" if basis is GensetRatingBasis.DISCLOSED else "medium",
    )


def ap42_factors(
    engine_mw: ProvenancedValue,
    *,
    fuel: str = "diesel",
    fuel_sulfur_wt_pct: float = _ULSD_SULFUR_WT_PCT,
    settings: Settings | None = None,
) -> GensetEmissionFactors:
    """Build the generic AP-42 §3.4 factor set for one engine rating.

    Per-MWh factors are the AP-42 ``lb/hp-hr`` (power-output) values scaled to MWh; the
    per-engine-hour factors are those times ``engine_mw`` (rated-load output). SO2 is evaluated
    at the fuel sulfur. Every factor is tagged ``reference`` (a published prior, not a fact
    about this facility). Three bases are stated rather than corrected (AQ-25):

    - **Shaft vs electrical output.** AP-42's ``hp-hr`` is the engine's brake (shaft) output;
      ``engine_mw`` is the genset's *electrical* rating. Brake output runs a few percent above
      it (generator losses), so applying the factor to the electrical rating puts the per-engine
      ``lb/hr`` a few percent LOW. No record gives this fleet's generator efficiency, so none is
      invented; the per-engine citation says so.
    - **PM size split.** The PM10 / PM2.5 fractions come from Table 3.4-2 (filterable +
      condensable, a fuel-input ``lb/MMBtu`` basis, a different vintage) and are applied as
      *ratios* to the Table 3.4-1 PM factor (a power-output basis) — never added to it. PM2.5
      takes the ``<1 µm`` filterable cut plus condensables, because Table 3.4-2 has no 2.5 µm
      cut; the ``<3 µm`` cut differs by 0.2%, so the choice is immaterial.
    - **TOC to VOC.** "TOC as CH4" is a methane-equivalent (FID) mass, and its non-methane share
      (x 0.91) is not the same thing as regulatory VOC. It stands in for VOC, unadjusted; VOC is
      uncapped here and sub-1-tpy facility-wide, so the stand-in moves nothing the screen checks.
    """
    settings = settings or get_settings()
    data = _load_ap42(settings)
    g = data["table_3_4_1_gaseous"]
    p = data["table_3_4_2_particulate"]
    conv = data["conversions"]
    cite = f"{data['source']['document']} ({data['source']['edition']})"

    # hp-hr per MWh: 1 MWh = 1000 kWh, 1 kWh = hp_per_kw hp-hr.
    hp_hr_per_mwh = float(conv["hp_per_kw"]) * 1000.0

    # PM size split from Table 3.4-2 (different vintage — used only as fractions, never added).
    total_pm = float(p["total_particulate_lb_per_mmbtu"])
    pm10_frac = float(p["total_pm10_lb_per_mmbtu"]) / total_pm
    pm25_frac = (
        float(p["filterable_lt_1um_lb_per_mmbtu"]) + float(p["condensable_lb_per_mmbtu"])
    ) / total_pm

    pm_out = float(g["pm"]["power_output_lb_per_hp_hr"])
    sox_out = float(g["sox"]["power_output_lb_per_hp_hr_per_pct_s"]) * fuel_sulfur_wt_pct
    voc_out = float(g["toc_as_ch4"]["power_output_lb_per_hp_hr"]) * float(
        g["toc_nonmethane_weight_fraction"]
    )

    # (pollutant -> lb/hp-hr output factor, provenance note)
    out_factors: dict[Pollutant, tuple[float, str]] = {
        "NOx": (
            float(g["nox_uncontrolled"]["power_output_lb_per_hp_hr"]),
            "Table 3.4-1 NOx uncontrolled",
        ),
        "CO": (float(g["co"]["power_output_lb_per_hp_hr"]), "Table 3.4-1 CO"),
        "PM10": (pm_out * pm10_frac, "Table 3.4-1 PM x Table 3.4-2 PM10 fraction"),
        "PM2.5": (
            pm_out * pm25_frac,
            "Table 3.4-1 PM x Table 3.4-2 (filterable <1µm + condensable) fraction",
        ),
        "SO2": (sox_out, f"Table 3.4-1 SOx at {fuel_sulfur_wt_pct:g} wt-% fuel S (ULSD)"),
        "VOC": (
            voc_out,
            "Table 3.4-1 TOC (as CH4) x 0.91 non-methane fraction — a stand-in for regulatory "
            "VOC, not the same quantity",
        ),
    }

    factors: dict[Pollutant, EmissionFactor] = {}
    for pol in POLLUTANTS:
        lb_per_hp_hr, why = out_factors[pol]
        per_mwh = lb_per_hp_hr * hp_hr_per_mwh
        per_hr = per_mwh * engine_mw.value
        factors[pol] = EmissionFactor(
            pollutant=pol,
            per_mwh=ProvenancedValue.from_reference(
                round(per_mwh, 5), "lb/MWh", citation=f"{cite}: {why}"
            ),
            per_engine_hour=ProvenancedValue.derived(
                round(per_hr, 4),
                "lb/hr",
                citation=f"{round(per_mwh, 5):g} lb/MWh x {engine_mw.value:g} MW rated "
                "(electrical rating applied to a shaft-output factor: a few percent low, "
                "generator efficiency unrecorded)",
            ),
        )

    return GensetEmissionFactors(
        basis="ap42",
        load_regime="load",  # AP-42 §3.4 gives a single rated/full-load factor set
        engine_mw=engine_mw,
        fuel=fuel,
        factors=factors,
        citation=f"{cite}, data/reference/{_AP42_RELPATH}",
        note=(
            "Generic AP-42 §3.4 uncontrolled prior (ratings B-E) for a large stationary "
            "diesel engine at rated load — a modeling default, not the site's certified "
            "rates. Expected to run high vs a Tier-2 engine; reconcile against the permit. "
            "AP-42 §3.4 does not resolve a low/idle-load point (use the permit basis for "
            "readiness-testing scenarios)."
        ),
    )


def permit_factors(
    engine_mw: ProvenancedValue,
    *,
    permit_path: Path,
    load_regime: LoadRegime = "load",
    fleet_count: int | None = None,
) -> GensetEmissionFactors:
    """Build the certified factor set from a site air-permit extraction.

    Reads the permit's limits in the form the permit states them
    (:func:`watermark.air.permit.read_permit_limits`) and rates the profile's identical fleet
    from the row of the permit's table it sits in — the first row naming at least
    ``fleet_count`` units (the first row when no count is given). ``"load"`` uses the ``>25%
    load`` figure (a reliability dispatch carrying real load, the worst case the synthetic-minor
    demonstration turns on), ``"idle"`` the ``≤25% load`` one (readiness/maintenance testing).

    - **Hours at load** (Lima, Portsmouth; Fort Wayne's 2026 permit): the per-engine ``lb/hr`` is the permit's own rate,
      ``document`` provenance.
    - **Fuel use** (Sandusky, Springfield): the per-engine ``lb/hr`` is ``gal/hr x
      lb/gal``, ``derived`` from two record figures. It exists only where the record states the
      unit's hourly fuel burn and the permit fixes one factor.

    A capped pollutant the permit does not support a per-engine figure for is left out of
    ``factors`` and named in ``not_computable`` with the reason. Nothing stands in for it: not
    another site's rate, and not AP-42, which is a separate ``basis``. The Tier-2 PM standard is
    added where the extraction states it. Every other permitted unit rides along as
    ``auxiliary`` (#2110).
    """
    data = load_permit(permit_path)
    limits = read_permit_limits(permit_path)
    air = cast("dict[str, Any]", data.get("action") or {})
    std = air.get("engine_emission_standards") or {}
    fuel_spec = air.get("fuel_spec") or {}
    fuel = str(fuel_spec.get("fuels", "diesel"))
    load_label = ">25% load" if load_regime == "load" else "≤25% load"
    cite = limits.citation
    term = rates_term(limits_block(data))
    where = f" ({term})" if term else ""

    def _factor(
        pol: Pollutant, per_hr: float, per_mwh: float, why: str, *, derived: bool = False
    ) -> EmissionFactor:
        make = ProvenancedValue.derived if derived else ProvenancedValue.from_document
        return EmissionFactor(
            pollutant=pol,
            per_mwh=make(round(per_mwh, 5), "lb/MWh", citation=f"{cite}: {why}"),
            per_engine_hour=make(round(per_hr, 4), "lb/hr", citation=f"{cite}: {why}"),
        )

    factors: dict[Pollutant, EmissionFactor] = {}
    not_computable: dict[Pollutant, str] = {}
    fleet_group = limits.group_for_fleet(fleet_count)
    for pol in PERMIT_LIMIT_POLLUTANTS:
        tabled = any(pol in g.lb_per_hr or pol in g.lb_per_gal for g in limits.groups)
        if pol not in limits.caps and not tabled:
            continue  # the permit neither caps nor rates it
        # The cap covers every unit in the permit's table, so a pollutant is computable only if
        # EVERY group has a figure: a fleet tonnage that left a group out would read low against
        # the cap, which is the P115 error (#2110) in a new place.
        missing = [
            g.why_not(pol, load_regime)
            for g in limits.groups
            if g.hourly_rate(pol, load_regime) is None
        ]
        rate = fleet_group.hourly_rate(pol, load_regime) if fleet_group is not None else None
        if rate is None or missing:
            not_computable[pol] = "; ".join(missing or limits.gaps) or (
                f"{cite} carries no {pol} rate table"
            )
            continue
        per_hr, how = rate
        hourly = limits.mechanism == "hours_at_load"
        why = f"per-engine {pol} at {load_label}{where}" if hourly else f"per-engine {pol}: {how}"
        factors[pol] = _factor(pol, per_hr, per_hr / engine_mw.value, why, derived=not hourly)

    # Tier-2 PM standard (g/kWh -> lb/MWh): diesel PM is predominantly fine, so PM10≈PM2.5.
    pm_note = ""
    if std.get("pm_g_per_kwh") is not None:
        pm_g_per_kwh = float(std["pm_g_per_kwh"])
        pm_lb_per_mwh = pm_g_per_kwh * 1000.0 / 453.592  # g/kWh * 1000 kWh/MWh / g-per-lb
        factors["PM10"] = _factor(
            "PM10",
            pm_lb_per_mwh * engine_mw.value,
            pm_lb_per_mwh,
            f"Tier-2 PM standard {pm_g_per_kwh:g} g/kWh (40 CFR 60 IIII)",
        )
        factors["PM2.5"] = _factor(
            "PM2.5",
            pm_lb_per_mwh * engine_mw.value,
            pm_lb_per_mwh,
            f"Tier-2 PM standard {pm_g_per_kwh:g} g/kWh (diesel PM ~ all PM2.5)",
        )
        pm_note = (
            " + the Tier-2 PM standard. The PM standard is load-independent (g/kWh certification)"
        )

    rated = "/".join(p for p in PERMIT_LIMIT_POLLUTANTS if p in factors)
    note = (
        f"Site permit certified rates: per-engine {rated} at the {load_label} point{pm_note}."
        if rated
        else f"The site permit supports no per-engine rate at the {load_label} point{pm_note}."
    )
    if not_computable:
        note += " Not computable from the permit: " + "; ".join(
            f"{pol} — {why}" for pol, why in not_computable.items()
        )
    return GensetEmissionFactors(
        basis="permit",
        load_regime=load_regime,
        engine_mw=engine_mw,
        fuel=fuel,
        factors=factors,
        citation=cite,
        note=note,
        auxiliary=_auxiliary_units(
            limits,
            fleet_group,
            fleet_count=fleet_count,
            load_regime=load_regime,
            term=term,
            skip=set(not_computable),
        ),
        not_computable=not_computable,
    )


def reconcile(
    ap42: GensetEmissionFactors, permit: GensetEmissionFactors
) -> list[FactorReconciliation]:
    """Put AP-42 and permit factors side by side per pollutant (the #1175 reconciliation).

    For each pollutant present in either source, report the per-engine-hour rates and the
    AP-42/permit ratio. Where only one source grounds a pollutant, the ratio is ``None``.

    The two sets must describe the **same engine at the same load point** (AQ-10): a ratio of
    AP-42's rated-load factor over the permit's ≤25%-load rate is noise wearing a cross-check's
    label. Mismatched ``load_regime`` or ``engine_mw`` raises; both are recorded on every row so
    the artifact says what was compared.
    """
    if ap42.load_regime != permit.load_regime:
        raise ValueError(
            f"cannot reconcile factor sets at different load points: AP-42 at "
            f"{ap42.load_regime!r} vs permit at {permit.load_regime!r} — request both at the "
            f"same load_regime (AP-42 has only 'load')"
        )
    if ap42.engine_mw.value != permit.engine_mw.value:
        raise ValueError(
            f"cannot reconcile factor sets for different engine ratings: AP-42 at "
            f"{ap42.engine_mw.value:g} MW vs permit at {permit.engine_mw.value:g} MW"
        )
    out: list[FactorReconciliation] = []
    for pol in POLLUTANTS:
        a = ap42.factor(pol)
        p = permit.factor(pol)
        a_hr = a.per_engine_hour.value if a is not None else None
        p_hr = p.per_engine_hour.value if p is not None else None
        if a_hr is None and p_hr is None:
            continue
        # Explicit None checks — a valid 0.0 rate is "present", not absent, so it must not
        # be misread as ungrounded. Division still guards against a zero denominator.
        if a_hr is None or p_hr is None:
            ratio = None
            note = (
                "only AP-42 grounds this pollutant"
                if p_hr is None
                else "only the permit grounds this"
            )
        elif p_hr == 0:
            ratio = None
            note = "permit rate is zero — ratio undefined"
        else:
            ratio = round(a_hr / p_hr, 3)
            if pol in CAPPED_POLLUTANTS:
                hot = "over" if ratio >= 1 else "under"
                note = f"AP-42 uncontrolled {hot}-predicts the certified Tier-2 rate by {abs(ratio - 1) * 100:.0f}%"
            else:
                note = "AP-42 generic vs permit Tier-2 standard"
        out.append(
            FactorReconciliation(
                pollutant=pol,
                ap42_per_engine_hour_lb=a_hr,
                permit_per_engine_hour_lb=p_hr,
                ratio_ap42_over_permit=ratio,
                load_regime=permit.load_regime,
                engine_mw=permit.engine_mw.value,
                note=note,
            )
        )
    return out


def _permit_path(settings: Settings) -> Path:
    """The active site's air-permit extraction path from its profile (#1180).

    Resolved from ``SiteFacility.air_permit_relpath`` — per-site, never a hardcoded Lima
    default. ``settings.extracted_dir`` is a *shared* tree, so a facility-bearing site that
    hasn't wired its own permit (``air_permit_relpath is None``) must refuse rather than
    silently resolve another site's relpath: it raises ``NotImplementedError`` (a caller with
    an out-of-band permit can still pass an explicit ``permit_path`` to ``permit_factors``).
    """
    fac = active_profile(settings).campus
    relpath = fac.air_permit_relpath if fac is not None else None
    if relpath is None:
        raise NotImplementedError(
            f"site {settings.site!r} has no wired air-permit path — set "
            "SiteFacility.air_permit_relpath in its profile (#1180) to ground permit-based "
            "factors + NSR caps, or pass an explicit permit_path to permit_factors()."
        )
    return settings.extracted_dir / relpath


def nsr_caps(permit_path: Path) -> dict[str, ProvenancedValue]:
    """The synthetic-minor facility-wide caps (tpy) from a permit extraction.

    The federally-enforceable annual limits the permit was engineered to stay under —
    for Lima's P0138965, NOx 235.62 / CO 96.06 tpy (rolling 12-month, P001-P115 combined).
    ``document`` provenance (read from the issued permit), wherever the extraction files its
    limits (:func:`watermark.air.permit.limits_block`).
    """
    return {str(pol): cap for pol, cap in read_permit_limits(permit_path).caps.items()}


class EngineHourConditions(BaseModel):
    """A permit's per-engine annual hour conditions (AQ-12), each ``document``-sourced.

    ``non_emergency_hr_per_yr`` caps operation outside emergencies — maintenance and readiness
    testing; ``pte_basis_hr_per_yr`` is the per-engine runtime the permit's potential-to-emit was
    computed on; ``testing_required`` says whether the permit requires readiness testing at all.
    Any of them is ``None`` where the extraction does not state it.
    """

    model_config = ConfigDict(extra="forbid")

    non_emergency_hr_per_yr: ProvenancedValue | None = None
    pte_basis_hr_per_yr: ProvenancedValue | None = None
    testing_required: bool | None = None


def engine_hour_conditions(permit_path: Path) -> EngineHourConditions:
    """The per-engine hour conditions from a permit extraction's ``engine_hour_conditions``."""
    data = load_permit(permit_path)
    raw = (data.get("action") or {}).get("engine_hour_conditions") or {}
    cite = f"{permit_citation(permit_path, data)}: {raw.get('source', '')}"

    def hours(key: str, what: str) -> ProvenancedValue | None:
        v = raw.get(key)
        if v is None:
            return None
        return ProvenancedValue.from_document(float(v), "hr/yr", citation=f"{cite} — {what}")

    testing = raw.get("testing_required")
    return EngineHourConditions(
        non_emergency_hr_per_yr=hours("non_emergency_hr_per_yr", "non-emergency cap per engine"),
        pte_basis_hr_per_yr=hours("pte_basis_hr_per_yr", "per-engine PTE basis"),
        testing_required=bool(testing) if testing is not None else None,
    )


def load_engine_hour_conditions(*, settings: Settings | None = None) -> EngineHourConditions | None:
    """The active site's permit hour conditions, or ``None`` with no wired air permit."""
    settings = settings or get_settings()
    fac = active_profile(settings).campus
    if fac is None or fac.air_permit_relpath is None:
        return None
    return engine_hour_conditions(_permit_path(settings))


def load_nsr_caps(*, settings: Settings | None = None) -> dict[str, ProvenancedValue]:
    """Profile-driven NSR caps for the active site.

    Empty when the site has no disclosed facility, or no wired air permit yet
    (``SiteFacility.air_permit_relpath is None``): honestly "no caps known" rather than
    silently inheriting another site's caps. An AP-42 tonnage run on such a site simply
    skips the cap check; a permit-basis run raises via :func:`_permit_path`.
    """
    settings = settings or get_settings()
    fac = active_profile(settings).campus
    if fac is None or fac.air_permit_relpath is None:
        return {}
    return nsr_caps(_permit_path(settings))


def load_emission_factors(
    *,
    basis: FactorBasis = "ap42",
    load_regime: LoadRegime = "load",
    settings: Settings | None = None,
) -> GensetEmissionFactors | None:
    """Profile-driven factor set for the active site, or ``None`` if it has no campus.

    Resolves the per-engine rating from the site's data-center ``SiteFacility``; a site with no
    disclosed campus (``SiteProfile.campus is None`` — no facility at all, or a
    ``federal_installation``, which has no genset fleet by construction, #1664) returns ``None``
    (grid-backdrop only, per the readiness layer). AP-42 has no idle-load point — request
    ``load_regime="idle"`` only on the permit basis.
    """
    settings = settings or get_settings()
    engine_mw = _engine_mw_from_profile(settings)
    if engine_mw is None:
        log.info("air.factors.no_facility", site=settings.site)
        return None
    if basis == "permit":
        fac = active_profile(settings).campus
        return permit_factors(
            engine_mw,
            permit_path=_permit_path(settings),
            load_regime=load_regime,
            fleet_count=fac.genset_count if fac is not None else None,
        )
    if load_regime == "idle":
        raise ValueError(
            "AP-42 §3.4 has no idle/low-load factor — use basis='permit' for a "
            "readiness-testing (idle) scenario, or load_regime='load' for AP-42."
        )
    return ap42_factors(engine_mw, settings=settings)
