"""Wire the Tier-0 emissions inventory into an AERMOD screening deck (#1178, #2099).

This is the seam between :mod:`watermark.air.emissions` (permit-certified per-engine rates)
and :mod:`watermark.air.aermod.inp` (the dispersion deck). :func:`build_screening_run` emits
**one ``POINT`` per permitted unit** (the identical fleet plus any unit the permit rates
separately, e.g. Lima's P115) on flat terrain with canned met. It used to emit a single
representative engine, which answered a different question: the Tier-0 premise is that a
reliability dispatch fires the fleet *together*, and one engine is 1/115th of that source term
(#2099, AQ-04).

Grounded vs assumed: every unit's emission rate is grounded (permit lb/hr → g/s); the stack
geometry and the array layout are ``assumption``s, because no record places or dimensions the
stacks (the permit redacts engine specs as CBI).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

from watermark.air.aermod.ambient import AmbientBoundary, ambient_boundary
from watermark.air.aermod.inp import (
    build_aermod_inp,
    genset_point_source,
    stack_params_from_profile,
)
from watermark.air.aermod.model import (
    AermodControl,
    AermodSource,
    AveragePeriod,
    FleetLayout,
    GensetStackParams,
    No2Conversion,
    ReceptorGrid,
)
from watermark.air.aermod.naaqs import naaqs_for, naaqs_ranks
from watermark.air.aermod.terrain import ScreeningTerrain, deck_receptors, load_screening_terrain
from watermark.air.emissions import expand_unit_ids, load_emission_factors
from watermark.air.met_stations import MetStationRecord, load_met_station_record
from watermark.air.model import AuxiliaryUnits, FactorBasis, LoadRegime, Pollutant
from watermark.air.scenario import auxiliary_units_for
from watermark.config import Settings, get_settings
from watermark.hydrology.model import ProvenancedValue
from watermark.logging import get_logger
from watermark.sites import active_profile

log = get_logger(__name__)

# The permit's id range for the identical fleet. When it names exactly the profile's
# ``genset_count`` units, the deck uses the permit's own unit labels as source ids.
_HALL_IDS = "P001-P114"

# Centre-to-centre spacing of the assumed array. Stated, not sourced: no document in the
# corpus places the stacks.
ARRAY_SPACING_M = 15.0
_LAYOUT_WHY = (
    "no record places the genset stacks (engine specs are redacted as CBI and no site plan "
    "locates them), so the fleet is modeled as a uniform square array centred on the model "
    "origin — a screening layout, not a site-plan reading"
)


@dataclass(frozen=True)
class DeckUnitGroup:
    """One group of permitted units the deck models beyond the profile's own fleet.

    ``shares_fleet_rate`` separates the two things such a group can be (AQ-15,
    :class:`watermark.air.model.AuxiliaryUnits`): units of the fleet's OWN permit row that the
    profile does not count (Portsmouth's P095-P186 — same rate, covered by the cap), and units
    the permit rates in a row of their own (Lima's P115). Only the second is "rated separately".
    """

    unit_ids: str  # the permit's own id range, e.g. "P095-P186"
    count: int
    shares_fleet_rate: bool


@dataclass(frozen=True)
class ScreeningDeck:
    """A built screening deck and what it models, for the callers that report on it."""

    inp_text: str
    plotfiles: dict[str, str]
    sources: list[AermodSource]
    layout: FleetLayout
    stack: GensetStackParams
    unit_rate_g_s: float  # one identical-fleet unit's rate (g/s)
    fleet_rate_g_s: float  # every modeled source summed (g/s)
    auxiliary_ids: list[str]  # source ids of every unit beyond the profile's own fleet
    # Those units by permit row — which share the fleet's rate and which are rated separately.
    auxiliary_groups: list[DeckUnitGroup] = field(default_factory=list)
    fleet_units: int = 0  # the profile's identical fleet (``genset_count``)
    # The met-profile base (``ME PROFBASE``) — the AERMET surface station's elevation, or None
    # when no station is wired and the deck carries a placeholder (AQ-18).
    profile_base_elev_m: float | None = None
    # The site's committed AERMET station derivation, when one is committed (AQ-16/17): the
    # source of SURFDATA / UAIRDATA / PROFBASE and of the met file names.
    met_stations: MetStationRecord | None = None
    surface_file: str = "canned.sfc"
    profile_file: str = "canned.pfl"
    # The receptor network (AQ-08): the uniform grid, the ambient-air boundary the NAAQS screen
    # respects (None = no committed parcels, every receptor compared), and its fenceline receptors.
    grid: ReceptorGrid | None = None
    boundary: AmbientBoundary | None = None
    fenceline: list[tuple[float, float]] = field(default_factory=list)
    discrete_only: tuple[tuple[float, float], ...] = ()
    # How modeled NOx becomes NO2 (AQ-09; ``None`` for any other pollutant) and the rank each
    # short-term period reports — the statistic the NAAQS form calls for.
    no2_conversion: No2Conversion | None = None
    ranks: dict[str, int] = field(default_factory=dict)
    # Per requested period with a standard: how many years its form averages over (3 for most,
    # 1 for CO and annual NO2) — what one modeled met year stands in for.
    years_averaged: dict[str, int] = field(default_factory=dict)
    # AERMAP's elevations for every receptor and source (AQ-17); ``None`` = flat terrain.
    terrain: ScreeningTerrain | None = None


def array_positions(n: int, spacing_m: float) -> tuple[int, int, list[tuple[float, float]]]:
    """``(columns, rows, [(x, y), ...])`` for ``n`` units on a near-square grid about the origin.

    Row-major, west→east then south→north, centred so the array's midpoint is ``(0, 0)`` — the
    point the receptor grid (and the field's ``geo_ref``) is anchored on.
    """
    if n < 1:
        raise ValueError("an array needs at least one unit")
    cols = math.ceil(math.sqrt(n))
    rows = math.ceil(n / cols)
    x0 = -(cols - 1) * spacing_m / 2
    y0 = -(rows - 1) * spacing_m / 2
    pts = [(x0 + (i % cols) * spacing_m, y0 + (i // cols) * spacing_m) for i in range(n)]
    return cols, rows, [(round(x, 3), round(y, 3)) for x, y in pts]


def _fleet_ids(count: int, *, basis: FactorBasis) -> list[str]:
    """Source ids for the identical fleet: the permit's own labels when they fit, else ``G###``."""
    if basis == "permit":
        ids = expand_unit_ids(_HALL_IDS)
        if len(ids) == count and all(len(i) <= 8 for i in ids):
            return ids
    return [f"G{i:03d}" for i in range(1, count + 1)]


def _auxiliary_ids(aux: AuxiliaryUnits, taken: set[str]) -> list[str]:
    """Source ids for one separately-rated group — its permit labels, else ``A###``."""
    ids = expand_unit_ids(aux.unit_ids)
    if len(ids) == aux.count and all(len(i) <= 8 and i not in taken for i in ids):
        return ids
    start = len([t for t in taken if t.startswith("A")]) + 1
    return [f"A{i:03d}" for i in range(start, start + aux.count)]


def build_screening_run(
    *,
    pollutant: Pollutant = "NOx",
    basis: FactorBasis = "permit",
    load_regime: LoadRegime = "load",
    averaging_periods: tuple[AveragePeriod, ...] = ("1", "ANNUAL"),
    grid_half_extent_m: float = 2500.0,
    grid_spacing_m: float = 100.0,
    surface_file: str | None = None,
    profile_file: str | None = None,
    spacing_m: float = ARRAY_SPACING_M,
    profile_base_elev_m: float | None = None,
    no2_conversion: No2Conversion = "ARM2",
    ambient: bool = True,
    terrain_dir: Path | None = None,
    settings: Settings | None = None,
) -> ScreeningDeck | None:
    """Build the fleet screening deck for the active site — one ``POINT`` per permitted unit.

    Receptors (AQ-08): the uniform grid, plus — when the site's facility parcels are committed
    and ``ambient`` is true — fenceline receptors along the ambient-air boundary
    (:mod:`watermark.air.aermod.ambient`). The deck models every receptor; the NAAQS screen is
    what leaves the in-property ones out.

    Statistic (AQ-09): each short-term period reports the rank its NAAQS form calls for
    (:func:`watermark.air.aermod.naaqs.naaqs_ranks`); NOx is modeled as NO2 with
    ``no2_conversion`` (``ARM2`` Tier 2 by default, ``full`` for Tier 1).

    Returns ``None`` if the site has no disclosed genset fleet or the pollutant isn't grounded
    on the chosen basis. The modeled scope matches the Tier-0 cap check
    (:mod:`watermark.air.scenario`): the profile's identical fleet plus every unit the permit
    rates separately, each at its own rate.

    Met (AQ-17): when the caller supplies **no** met file names and a station record is committed
    (:func:`watermark.air.met_stations.load_met_station_record`), the ``ME`` pathway names that
    record's stations (WBAN / WMO), year and surface-station elevation (``PROFBASE``), and the
    files AERMET's METPREP writes for the site (``<site>.sfc`` / ``<site>.pfl``). Caller-supplied
    files are not described by the record, so the deck claims nothing about their station:
    placeholder ids, and ``PROFBASE`` only from an explicit ``profile_base_elev_m``. With no
    record the deck keeps the canned-met placeholders.

    Terrain (AQ-17): ``terrain_dir`` names a directory staged by
    :func:`watermark.air.aermod.terrain.stage_screening_aermap` that the AERMAP binary has run
    in. Its elevations and hill-height scales set ``MODELOPT ELEV``, every receptor's
    ``zelev``/``zhill`` and every source's base elevation. Without it the deck is FLAT. A
    directory that does not cover this deck raises
    :class:`~watermark.air.aermod.terrain.TerrainMismatchError` rather than half-applying.
    """
    settings = settings or get_settings()
    campus = active_profile(settings).campus
    if campus is None or not campus.genset_count:
        log.info("aermod.screening.no_fleet", site=settings.site)
        return None
    factors = load_emission_factors(basis=basis, load_regime=load_regime, settings=settings)
    if factors is None:
        log.info("aermod.screening.no_facility", site=settings.site)
        return None
    ef = factors.factor(pollutant)
    if ef is None:
        log.info("aermod.screening.pollutant_ungrounded", site=settings.site, pollutant=pollutant)
        return None

    stack = stack_params_from_profile(settings)
    rate_cite = f"{factors.basis} per-engine {pollutant} at {factors.load_regime} load"
    fleet = campus.genset_count
    planned: list[tuple[str, float, str]] = [
        (sid, ef.per_engine_hour.value, rate_cite) for sid in _fleet_ids(fleet, basis=basis)
    ]
    aux_ids: list[str] = []
    aux_groups: list[DeckUnitGroup] = []
    caps_known = campus.air_permit_relpath is not None
    for aux in auxiliary_units_for(factors, settings, caps_known):
        rate = aux.per_engine_hour.get(pollutant)
        if rate is None:
            continue
        ids = _auxiliary_ids(aux, {p[0] for p in planned})
        aux_ids += ids
        aux_groups.append(
            DeckUnitGroup(
                unit_ids=aux.unit_ids, count=len(ids), shares_fleet_rate=aux.shares_fleet_rate
            )
        )
        how = "at the fleet's own rate" if aux.shares_fleet_rate else "rated separately"
        cite = f"permit {aux.unit_ids} {pollutant} ({how}; {rate.citation})"
        planned += [(sid, rate.value, cite) for sid in ids]

    cols, rows, positions = array_positions(len(planned), spacing_m)
    sources = [
        genset_point_source(
            src_id=sid,
            pollutant=pollutant,
            per_engine_lb_per_hr=lb_hr,
            rate_citation=cite,
            stack=stack,
            x_m=x,
            y_m=y,
        )
        for (sid, lb_hr, cite), (x, y) in zip(planned, positions, strict=True)
    ]
    layout = FleetLayout(
        units=len(sources),
        columns=cols,
        rows=rows,
        spacing_m=ProvenancedValue.assume(spacing_m, "m", why=_LAYOUT_WHY),
        unit_ids=[s.src_id for s in sources],
    )
    control = AermodControl(
        title=(
            f"Watermark AERMOD screening: {settings.site} {pollutant} ({factors.basis}), "
            f"{len(sources)} units"
        ),
        pollutant=pollutant,
        averaging_periods=averaging_periods,
        terrain="FLAT" if terrain_dir is None else "ELEV",
        # Only the requested periods: an ANNUAL-only deck asks for no 1-hr rank.
        ranks={
            a: r
            for a, r in naaqs_ranks(pollutant, settings=settings).items()
            if a in {str(p) for p in averaging_periods}
        },
        no2_conversion=no2_conversion,
    )
    grid = ReceptorGrid.centered(half_extent_m=grid_half_extent_m, spacing_m=grid_spacing_m)
    found = ambient_boundary(settings) if ambient else None
    boundary, fenceline = found if found is not None else (None, [])
    terrain: ScreeningTerrain | None = None
    elevated: list[tuple[float, float, float, float]] | None = None
    if terrain_dir is not None:
        receptors = deck_receptors(grid, fenceline)
        terrain = load_screening_terrain(terrain_dir, receptors=receptors, sources=sources)
        elevated = [(x, y, *terrain.receptors[(x, y)]) for x, y in receptors]
        sources = [s.model_copy(update={"base_elev_m": terrain.sources[s.src_id]}) for s in sources]
    plotfiles: dict[str, str] = {str(ave): f"{ave.lower()}.plt" for ave in averaging_periods}
    caller_files = surface_file is not None or profile_file is not None
    met = None if caller_files else load_met_station_record(settings)
    stem = settings.site if met is not None else "canned"
    surface_file = surface_file or f"{stem}.sfc"
    profile_file = profile_file or f"{stem}.pfl"
    if profile_base_elev_m is None and met is not None:
        profile_base_elev_m = met.surface.elevation_m
    inp_text = build_aermod_inp(
        control=control,
        sources=sources,
        grid=grid,
        surface_file=surface_file,
        profile_file=profile_file,
        profile_base_elev_m=profile_base_elev_m,
        plotfiles=plotfiles,
        # 00000 / 2020 are build_aermod_inp's placeholders for "no station record committed".
        surface_station_id=met.surface.wban if met is not None else "00000",
        upper_air_station_id=met.upperair.wmo if met is not None else "00000",
        data_year=met.year if met is not None else 2020,
        discrete_receptors=fenceline,
        elevated_receptors=elevated,
    )
    return ScreeningDeck(
        inp_text=inp_text,
        plotfiles=plotfiles,
        sources=sources,
        layout=layout,
        stack=stack,
        unit_rate_g_s=sources[0].emission_g_s.value,
        fleet_rate_g_s=round(sum(s.emission_g_s.value for s in sources), 6),
        auxiliary_ids=aux_ids,
        auxiliary_groups=aux_groups,
        fleet_units=fleet,
        profile_base_elev_m=profile_base_elev_m,
        met_stations=met,
        surface_file=surface_file,
        profile_file=profile_file,
        grid=grid,
        boundary=boundary,
        fenceline=fenceline,
        no2_conversion=no2_conversion if pollutant == "NOx" else None,
        ranks=dict(control.ranks),
        years_averaged={
            str(a): std.years_averaged
            for a in averaging_periods
            if (std := naaqs_for(pollutant, str(a), settings=settings)) is not None
        },
        terrain=terrain,
    )


def build_screening_deck(
    *,
    pollutant: Pollutant = "NOx",
    basis: FactorBasis = "permit",
    load_regime: LoadRegime = "load",
    averaging_periods: tuple[AveragePeriod, ...] = ("1", "ANNUAL"),
    grid_half_extent_m: float = 2500.0,
    grid_spacing_m: float = 100.0,
    surface_file: str | None = None,
    profile_file: str | None = None,
    profile_base_elev_m: float | None = None,
    settings: Settings | None = None,
) -> tuple[str, dict[str, str]] | None:
    """``(inp_text, plotfiles)`` from :func:`build_screening_run` — the deck text alone."""
    built = build_screening_run(
        pollutant=pollutant,
        basis=basis,
        load_regime=load_regime,
        averaging_periods=averaging_periods,
        grid_half_extent_m=grid_half_extent_m,
        grid_spacing_m=grid_spacing_m,
        surface_file=surface_file,
        profile_file=profile_file,
        profile_base_elev_m=profile_base_elev_m,
        settings=settings,
    )
    return (built.inp_text, built.plotfiles) if built is not None else None
