"""Build EPA AERMOD ``aermod.inp`` control + source decks from our data.

AERMOD reads a fixed five-pathway control file (``CO`` control, ``SO`` sources, ``RE``
receptors, ``ME`` meteorology, ``OU`` output). :func:`build_aermod_inp` assembles the
full deck; the per-pathway helpers are exposed for unit-testing each section.

The source deck is built from two things: the site's per-engine emission rate (permit-
certified lb/hr → g/s, grounded) and the per-unit **stack geometry**. The geometry is an
``assumption`` for Lima — the permit redacts engine specs as CBI — so
:func:`assumed_stack_params` documents its screening basis explicitly. Nothing here is
hardcoded to a site: the caller threads in the rate and (optionally) real stack data.
"""

from __future__ import annotations

from watermark.air.aermod.model import (
    EMISUNIT_EMISSION_LABEL,
    EMISUNIT_FACTOR,
    EMISUNIT_OUTPUT_LABEL,
    AermodControl,
    AermodSource,
    GensetStackParams,
    ReceptorGrid,
    lb_per_hr_to_g_per_s,
)
from watermark.air.aermod.naaqs import ordinal
from watermark.air.model import Pollutant
from watermark.config import Settings, get_settings
from watermark.hydrology.model import ProvenancedValue
from watermark.sites import active_profile

# Our Pollutant labels -> the AERMOD POLLUTID token. AERMOD has no VOC species, so VOC
# maps to the generic OTHER (no built-in decay/chemistry assumptions apply either way).
# NOx is modeled as NO2 (AQ-09): the NO2 conversion options and the daily-maximum ranking of the
# 1-hr NO2 form both require ``POLLUTID NO2`` (User's Guide §3.2.2, §3.2.17); ``NOX`` gets
# neither. The emission rates stay NOx — the conversion acts on the modeled NOx.
_AERMOD_POLLUTID: dict[Pollutant, str] = {
    "NOx": "NO2",
    "CO": "CO",
    "PM10": "PM10",
    "PM2.5": "PM25",
    "SO2": "SO2",
    "VOC": "OTHER",
}


# Site-agnostic default rationale for the screening stack geometry. Callers with a
# site-specific reason (e.g. that site's permit redacts engine specs as CBI) pass their
# own ``why`` so the assumption is never misattributed to another site's permit.
_STACK_ASSUMPTION_WHY = (
    "typical large (~2.75 MW) stationary CI diesel genset exhaust — a screening assumption "
    "used where the engine make/model/size is not in the record (e.g. redacted as CBI); "
    "supersede with manufacturer stack data when disclosed (#1180)"
)


def assumed_stack_params(*, why: str | None = None) -> GensetStackParams:
    """Screening stack geometry for a ~2.75 MW stationary diesel genset — **all assumption**.

    Used where no certified stack dimensions exist in the record (for Lima, the permit
    redacts engine make/model/size as CBI). These are typical published values for a large
    stationary CI diesel engine exhaust, tagged ``assumption`` — a stated modeling input,
    **never** presented as a permit fact. ``why`` overrides the site-agnostic default
    rationale with a site-specific citation (so a non-Lima run isn't tagged with Lima's
    permit); a site with disclosed manufacturer data builds a ``document``-tagged
    :class:`GensetStackParams` instead (the #1180 seam).
    """
    why = why or _STACK_ASSUMPTION_WHY
    return GensetStackParams(
        height_m=ProvenancedValue.assume(10.0, "m", why=why),
        diameter_m=ProvenancedValue.assume(0.6, "m", why=why),
        exit_velocity_ms=ProvenancedValue.assume(40.0, "m/s", why=why),
        exit_temp_k=ProvenancedValue.assume(720.0, "K", why=why),
    )


def stack_params_from_profile(settings: Settings | None = None) -> GensetStackParams:
    """The active site's genset stack geometry — ``document`` if disclosed, else assumed (#1180).

    A site whose ``SiteFacility`` discloses the four stack dimensions (with a citation) gets a
    ``document``-tagged :class:`GensetStackParams`; otherwise this returns
    :func:`assumed_stack_params` with a site-specific ``why`` (so a non-Lima run is never
    tagged with Lima's CBI rationale). Lima leaves the dimensions ``None`` — the permit
    redacts engine specs as CBI — so it screens on the assumption.
    """
    settings = settings or get_settings()
    fac = active_profile(settings).campus
    if fac is not None and fac.has_disclosed_stack:
        cite = fac.genset_stack_citation
        assert (  # the model validator guarantees these are set together; narrow for mypy
            fac.genset_stack_height_m is not None
            and fac.genset_stack_diameter_m is not None
            and fac.genset_stack_exit_velocity_ms is not None
            and fac.genset_stack_exit_temp_k is not None
            and cite is not None
        )
        return GensetStackParams(
            height_m=ProvenancedValue.from_document(fac.genset_stack_height_m, "m", citation=cite),
            diameter_m=ProvenancedValue.from_document(
                fac.genset_stack_diameter_m, "m", citation=cite
            ),
            exit_velocity_ms=ProvenancedValue.from_document(
                fac.genset_stack_exit_velocity_ms, "m/s", citation=cite
            ),
            exit_temp_k=ProvenancedValue.from_document(
                fac.genset_stack_exit_temp_k, "K", citation=cite
            ),
        )
    why = (
        f"no disclosed genset stack geometry for site {settings.site!r} — " + _STACK_ASSUMPTION_WHY
    )
    return assumed_stack_params(why=why)


def genset_point_source(
    *,
    src_id: str,
    pollutant: Pollutant,
    per_engine_lb_per_hr: float,
    rate_citation: str,
    stack: GensetStackParams | None = None,
    x_m: float = 0.0,
    y_m: float = 0.0,
    base_elev_m: float = 0.0,
) -> AermodSource:
    """One genset as an AERMOD point source: certified rate (lb/hr→g/s) + stack geometry.

    ``per_engine_lb_per_hr`` is the permit-certified per-engine rate (see
    :func:`watermark.air.emissions.permit_factors`); it is converted to g/s and tagged
    ``derived`` (from a documented rate). ``stack`` defaults to :func:`assumed_stack_params`.
    """
    stack = stack or assumed_stack_params()
    g_s = lb_per_hr_to_g_per_s(per_engine_lb_per_hr)
    return AermodSource(
        src_id=src_id,
        pollutant=pollutant,
        x_m=x_m,
        y_m=y_m,
        base_elev_m=base_elev_m,
        emission_g_s=ProvenancedValue.derived(
            round(g_s, 6),
            "g/s",
            citation=f"{per_engine_lb_per_hr:g} lb/hr x {round(lb_per_hr_to_g_per_s(1.0), 6)} "
            f"g/s-per-lb/hr ({rate_citation})",
        ),
        stack=stack,
    )


def _pollutid(pollutant: Pollutant) -> str:
    return _AERMOD_POLLUTID[pollutant]


def control_pathway(control: AermodControl) -> str:
    """The ``CO`` (control) pathway: model options, averaging, pollutant, run flag.

    The averaging periods are validated at the model boundary (:class:`AermodControl`'s
    ``AveragePeriod`` literal), so no re-check is needed here.
    """
    # FLAT is a non-regulatory option, and DFAULT overrides it: asked for both, AERMOD warns
    # (W206), runs ELEV, and says so only in its own output. A flat deck therefore never asks
    # for DFAULT — every other option stays at its regulatory default, and AERMOD labels the run
    # NonDFAULT, which is what a flat-terrain run is.
    dfault = control.regulatory_default and control.terrain != "FLAT"
    modelopt = "DFAULT CONC" if dfault else "CONC"
    if control.pollutant == "NOx" and control.no2_conversion == "ARM2":
        modelopt += " ARM2"  # regulatory Tier 2; default ARMRATIO bounds 0.50-0.90
    lines = [
        "CO STARTING",
        f"CO TITLEONE  {control.title}",
        f"CO MODELOPT  {modelopt} {control.terrain}",
        f"CO AVERTIME  {' '.join(control.averaging_periods)}",
        f"CO POLLUTID  {_pollutid(control.pollutant)}",
    ]
    if control.flagpole_height_m is not None:
        lines.append(f"CO FLAGPOLE  {control.flagpole_height_m:g}")
    lines += ["CO RUNORNOT  RUN", "CO FINISHED"]
    return "\n".join(lines)


def source_pathway(sources: list[AermodSource]) -> str:
    """The ``SO`` (source) pathway: one ``POINT`` per genset + a single ``SRCGROUP ALL``."""
    if not sources:
        raise ValueError("AERMOD source pathway needs at least one source")
    lines = ["SO STARTING"]
    for s in sources:
        lines.append(f"SO LOCATION  {s.src_id}  POINT  {s.x_m:g} {s.y_m:g} {s.base_elev_m:g}")
    for s in sources:
        st = s.stack
        # SRCPARAM: emission rate (g/s), release height (m), exit temp (K), exit velocity
        # (m/s), inside diameter (m) — the AERMOD point-source parameter order.
        lines.append(
            f"SO SRCPARAM  {s.src_id}  {s.emission_g_s.value:g} "
            f"{st.height_m.value:g} {st.exit_temp_k.value:g} "
            f"{st.exit_velocity_ms.value:g} {st.diameter_m.value:g}"
        )
    # Units stated, not defaulted (AQ-25): EMISUNIT must follow every LOCATION card.
    lines.append(
        f"SO EMISUNIT  {EMISUNIT_FACTOR} {EMISUNIT_EMISSION_LABEL} {EMISUNIT_OUTPUT_LABEL}"
    )
    lines.append("SO SRCGROUP  ALL")
    lines.append("SO FINISHED")
    return "\n".join(lines)


def receptor_pathway(
    grid: ReceptorGrid,
    *,
    discrete: list[tuple[float, float]] | None = None,
    elevated: list[tuple[float, float, float, float]] | None = None,
) -> str:
    """The ``RE`` (receptor) pathway: a uniform ``GRIDCART`` network plus discrete receptors.

    ``discrete`` adds one ``RE DISCCART x y`` per point — the fenceline receptors (AQ-08), which
    sit between grid nodes where a low-release-height peak usually falls.

    ``elevated`` replaces both with AERMAP's own receptor records, ``(x, y, zelev, zhill)`` in the
    deck frame (AQ-17): every grid node and fenceline point as ``RE DISCCART x y zelev zhill``,
    after ``RE ELEVUNIT METERS`` (AERMAP's unit, which must open the pathway). The grid's nodes are
    the same points either way, so the plotfiles and the published field line up unchanged.
    """
    if elevated is not None:
        return "\n".join(
            [
                "RE STARTING",
                "RE ELEVUNIT METERS",
                *(f"RE DISCCART  {x:g} {y:g} {z:g} {h:g}" for x, y, z, h in elevated),
                "RE FINISHED",
            ]
        )
    lines = [
        "RE STARTING",
        f"RE GRIDCART {grid.net_id} STA",
        f"RE GRIDCART {grid.net_id} XYINC "
        f"{grid.x0_m:g} {grid.nx} {grid.dx_m:g} {grid.y0_m:g} {grid.ny} {grid.dy_m:g}",
        f"RE GRIDCART {grid.net_id} END",
    ]
    lines += [f"RE DISCCART  {x:g} {y:g}" for x, y in discrete or []]
    lines.append("RE FINISHED")
    return "\n".join(lines)


def meteorology_pathway(
    *,
    surface_file: str,
    profile_file: str,
    surface_station_id: str,
    upper_air_station_id: str,
    data_year: int,
    profile_base_elev_m: float | None,
) -> str:
    """The ``ME`` (meteorology) pathway pointing at AERMET-processed surface/profile files.

    The files themselves come from AERMET (#1179, deferred); a committed **canned** pair
    drives the minimal acceptance run. ``SURFDATA``/``UAIRDATA`` echo the station ids/year
    the AERMET run declared (AERMOD cross-checks them against the file headers).

    ``PROFBASE`` is the base elevation of the **meteorological profile** — the AERMET surface
    station's elevation (``SurfaceSeries.elevation_m``), not a stack base (AQ-18). ``None`` means
    no met station is wired: the keyword is mandatory, so ``0`` is emitted under a ``**`` comment
    that says it is a placeholder, never as if it were the station's.
    """
    if profile_base_elev_m is None:
        profbase = [
            "** PROFBASE placeholder: no AERMET surface station is wired, so the met-profile base",
            "** elevation is unknown. Set it from the surface station's elevation before a real run.",
            "ME PROFBASE  0 METERS",
        ]
    else:
        profbase = [f"ME PROFBASE  {profile_base_elev_m:g} METERS"]
    return "\n".join(
        [
            "ME STARTING",
            f"ME SURFFILE  {surface_file}",
            f"ME PROFFILE  {profile_file}",
            f"ME SURFDATA  {surface_station_id} {data_year}",
            f"ME UAIRDATA  {upper_air_station_id} {data_year}",
            *profbase,
            "ME FINISHED",
        ]
    )


_MEAN_PERIODS = frozenset({"ANNUAL", "PERIOD"})


def output_pathway(control: AermodControl, *, plotfiles: dict[str, str] | None = None) -> str:
    """The ``OU`` (output) pathway: max-value tables + one machine-readable ``PLOTFILE``/ave.

    ``plotfiles`` maps an averaging-period token to an output filename — the stable, columnar
    format :func:`watermark.air.aermod.engine.parse_plotfile` reads. Defaults to one plotfile per
    averaging period, named ``<ave>.plt``.

    A short-term plotfile reports the rank ``control.ranks`` gives its period (AQ-09: the NAAQS
    form, e.g. ``8TH`` for 1-hr NO2), else the first-high; that rank must also be on
    ``RECTABLE``, so the table spans first-high through the deepest rank asked for. An annual or
    period plotfile takes **no** rank — its syntax is ``Aveper GrpID Filnam`` (AERMOD Quick
    Reference, OU PLOTFILE).
    """
    if plotfiles is None:
        plotfiles = {ave: f"{ave.lower()}.plt" for ave in control.averaging_periods}
    deepest = max([1, *(control.ranks.get(a, 1) for a in plotfiles if a not in _MEAN_PERIODS)])
    lines = [
        "OU STARTING",
        f"OU RECTABLE  ALLAVE  {'FIRST' if deepest == 1 else f'1ST-{ordinal(deepest)}'}",
        "OU MAXTABLE  ALLAVE  10",
    ]
    for ave, path in plotfiles.items():
        if ave in _MEAN_PERIODS:
            lines.append(f"OU PLOTFILE  {ave} ALL  {path}")
        else:
            rank = control.ranks.get(ave, 1)
            lines.append(
                f"OU PLOTFILE  {ave} ALL {'FIRST' if rank == 1 else ordinal(rank)}  {path}"
            )
    lines.append("OU FINISHED")
    return "\n".join(lines)


def build_aermod_inp(
    *,
    control: AermodControl,
    sources: list[AermodSource],
    grid: ReceptorGrid,
    surface_file: str,
    profile_file: str,
    surface_station_id: str = "00000",
    upper_air_station_id: str = "00000",
    data_year: int = 2020,
    profile_base_elev_m: float | None = None,
    plotfiles: dict[str, str] | None = None,
    discrete_receptors: list[tuple[float, float]] | None = None,
    elevated_receptors: list[tuple[float, float, float, float]] | None = None,
) -> str:
    """Assemble a complete ``aermod.inp`` deck from typed inputs.

    ``profile_base_elev_m`` is the AERMET surface station's elevation (``ME PROFBASE``) — the
    met profile's base, deliberately **not** a source's stack base (AQ-18). ``None`` (no station
    wired) emits a commented placeholder.
    """
    return (
        "\n".join(
            [
                control_pathway(control),
                "",
                source_pathway(sources),
                "",
                receptor_pathway(grid, discrete=discrete_receptors, elevated=elevated_receptors),
                "",
                meteorology_pathway(
                    surface_file=surface_file,
                    profile_file=profile_file,
                    surface_station_id=surface_station_id,
                    upper_air_station_id=upper_air_station_id,
                    data_year=data_year,
                    profile_base_elev_m=profile_base_elev_m,
                ),
                "",
                output_pathway(control, plotfiles=plotfiles),
            ]
        )
        + "\n"
    )
