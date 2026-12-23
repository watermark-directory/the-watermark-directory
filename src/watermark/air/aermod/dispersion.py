"""Receptor-grid concentration run + NAAQS screen + event-anchored calibration (Tier-1, #1182).

The last mile of the AERMOD integration: take the Tier-0 emissions inventory into a modeled
ground-level **concentration** and compare it to the federal **NAAQS** (the criteria-pollutant
health standards). Two entry points:

- :func:`committed_dispersion` — what the bundle publishes: the site's **committed run**
  (:mod:`watermark.air.aermod.runs`) of the published deck, screened. It never calls the engine,
  so an export reads the same on a machine with AERMOD and one without. No committed run, or a
  stale one, is ``available=False`` with empty screens.
- :func:`run_dispersion` — the exploratory live run: build the site's fleet screening deck (one
  source per permitted unit, :mod:`watermark.air.aermod.screening`), run the located AERMOD
  binary against a supplied met pair, and screen the peak concentration per averaging period
  against the NAAQS. Degrades to ``available=False`` (empty screens) when the binary or the met
  is absent — exactly as the engine does — so nothing here fabricates a concentration.
- :func:`run_calibration_dispersion` — the same run, but **anchored to the captured dispatch
  event** (#1174, via :mod:`watermark.air.calibration`): it models the permit **load**-point
  rate (a real authorized dispatch carries load, so the short-term 1-hr / 8-hr standards are
  the operative ones) and cites the event. The window is `[verified]`; whether *this* facility
  ran stays `[open]` — so the result reports concentrations against the standards **without**
  asserting the fleet actually produced them.

Discipline: this is a **screening** comparison — the whole permitted fleet firing together, but
with no monitored background, so it is a *lower bound* on ambient concentration, not a
clearance (see :func:`screening_caveats` for which way each simplification points). A peak over
the NAAQS flags the need for a full demonstration, not an automatic violation. The NAAQS themselves are a committed `reference` dataset
(``data/reference/air/naaqs/naaqs.yaml``), tagged `reference`, never `verified`.
"""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, ConfigDict

from watermark.air.aermod import runs
from watermark.air.aermod.ambient import AmbientBoundary, ambient_flags
from watermark.air.aermod.engine import AermodResult, ReceptorConc
from watermark.air.aermod.engine import run as run_aermod
from watermark.air.aermod.model import (
    AveragePeriod,
    FleetLayout,
    GensetStackParams,
    No2Conversion,
    ReceptorGrid,
)
from watermark.air.aermod.naaqs import (
    NaaqsStandard,
    load_naaqs,
    naaqs_for,
    naaqs_periods,
)
from watermark.air.aermod.runs import (
    DispersionRun,
    published_deck,
    resolve_committed_run,
)
from watermark.air.aermod.screening import ScreeningDeck, build_screening_run
from watermark.air.calibration import CapturedDispatchEvent, load_captured_event
from watermark.air.model import FactorBasis, LoadRegime, Pollutant
from watermark.config import Settings, get_settings
from watermark.logging import get_logger

log = get_logger(__name__)

__all__ = [
    "ConcentrationScreen",
    "DispersionResult",
    "DispersionRun",
    "NaaqsStandard",
    "committed_calibration_dispersion",
    "committed_dispersion",
    "load_naaqs",
    "naaqs_for",
    "naaqs_periods",
    "run_calibration_dispersion",
    "run_dispersion",
    "screen_concentrations",
    "screen_receptors",
    "screening_caveats",
]


class ConcentrationScreen(BaseModel):
    """A modeled concentration for one averaging period, screened against the NAAQS.

    ``max_conc_ug_m3`` is the highest value of ``statistic`` over the **ambient** receptors
    (AQ-08) — the rank the standard's form calls for (AQ-09), not a first-high unless the form
    is one. ``in_property_max_ug_m3`` is the same statistic over the receptors the ambient-air
    boundary excludes, kept so the boundary's effect is on the record, not argued.
    """

    model_config = ConfigDict(extra="forbid")

    pollutant: str
    averaging_period: str
    max_conc_ug_m3: float  # peak of `statistic` over the ambient receptors
    statistic: str = "highest value at each receptor"
    rank: int | None = None  # the receptor high value reported (None = a period mean)
    naaqs_ug_m3: float | None = None  # the standard, when one exists for this period
    naaqs_species: str | None = None
    naaqs_basis: str | None = None
    pct_of_naaqs: float | None = None
    # Tri-state, like ``DispersionResult.any_naaqs_exceeded``: ``None`` when the period has no
    # standard to compare against. ``False`` only ever means "compared, and not over".
    exceeds_naaqs: bool | None = None
    # Where the ambient peak fell (deck metres about the facility anchor), and whether that is on
    # the outer row of the grid — where the true maximum may lie beyond the domain (AQ-08).
    peak_x_m: float | None = None
    peak_y_m: float | None = None
    peak_at_domain_edge: bool = False
    ambient_receptors: int | None = None
    in_property_receptors: int = 0
    in_property_max_ug_m3: float | None = None


class ScreenStandard(BaseModel):
    """The standard one averaging period is screened against — the basis, not a result.

    Carried on every row whether or not a run is published, so a pollutant whose run is absent
    or stale keeps its place on the table (peak withheld) instead of dropping off it and leaving
    the other pollutant's verdict to stand for the site.
    """

    model_config = ConfigDict(extra="forbid")

    averaging_period: str
    statistic: str
    naaqs_ug_m3: float
    naaqs_species: str


class DispersionResult(BaseModel):
    """A screened AERMOD concentration run for one pollutant — the #1182 deliverable.

    ``available`` is False (with empty ``screens``) when there is no result to screen — no
    committed run, a stale one, or (for a live run) no binary or met: the deck + NAAQS table
    still resolve, but no concentration is fabricated. ``run`` is the committed run the row was
    read from, with where it stands (``current`` / ``stale``); ``None`` when none is committed.
    When ``event`` is set the run is the **event-anchored calibration** (the permit load-point
    rate, cited to the captured order); ``event`` is ``None`` for a plain screening run.
    """

    model_config = ConfigDict(extra="forbid")

    site: str
    pollutant: str
    factors_basis: FactorBasis
    load_regime: LoadRegime
    available: bool
    engine_version: str = ""
    run: DispersionRun | None = None
    source_emission_g_s: float | None = None  # ONE identical-fleet unit's rate (g/s)
    # The deck's scope (#2099): every permitted unit as its own POINT, firing together.
    modeled_sources: int = 0
    fleet_emission_g_s: float | None = None  # all modeled sources summed (g/s)
    layout: FleetLayout | None = None
    stack: GensetStackParams | None = None
    stack_is_assumption: bool = True
    receptor_grid: dict[str, float] = {}
    # The ambient-air boundary the screen respects (AQ-08); None = every receptor compared.
    ambient_boundary: AmbientBoundary | None = None
    # How modeled NOx became NO2 (AQ-09): "ARM2" (Tier 2) or "full" (Tier 1); None otherwise.
    no2_conversion: No2Conversion | None = None
    averaging_periods: list[str] = []
    # The standard for each of those periods that has one, run or no run (see ``ScreenStandard``).
    standards: list[ScreenStandard] = []
    screens: list[ConcentrationScreen] = []
    # Tri-state, like the cap check's ``any_cap_exceeded``: ``None`` when no screen was compared
    # against a standard (the engine did not run, or no modeled period has one). A ``False``
    # there would read as a pass for a question nothing answered.
    any_naaqs_exceeded: bool | None = None
    exceeded: list[str] = []
    event: CapturedDispatchEvent | None = None
    caveats: list[str] = []
    note: str = ""


def _any_exceeded(screens: list[ConcentrationScreen]) -> bool | None:
    """Whether any screened period is over its standard; ``None`` when nothing was compared.

    A period with no NAAQS (``naaqs_ug_m3 is None``) reports its peak and compares nothing, so
    it cannot make the answer ``False`` on its own.
    """
    compared = [s for s in screens if s.naaqs_ug_m3 is not None]
    if not compared:
        return None
    return any(s.exceeds_naaqs for s in compared)


def screen_concentrations(
    pollutant: Pollutant,
    max_conc: dict[str, float],
    *,
    settings: Settings | None = None,
) -> list[ConcentrationScreen]:
    """Screen modeled peak concentrations (per averaging period) against the NAAQS.

    ``max_conc`` maps an AERMOD averaging-period token to the peak-receptor concentration
    (µg/m³, e.g. :attr:`watermark.air.aermod.engine.AermodResult.max_conc`). A period with no
    matching NAAQS (e.g. a 1-hr run of a pollutant only capped annually) still reports its
    modeled peak, just with no comparison.
    """
    settings = settings or get_settings()
    # Key by plain str: ``max_conc`` keys are AERMOD's output tokens (str), not typed literals.
    table: dict[str, NaaqsStandard] = {
        str(s.averaging_period): s
        for s in load_naaqs(settings=settings)
        if s.pollutant == pollutant
    }
    out: list[ConcentrationScreen] = []
    for ave, conc in max_conc.items():
        std = table.get(ave)
        pct = round(conc / std.standard_ug_m3 * 100.0, 1) if std else None
        out.append(
            ConcentrationScreen(
                pollutant=pollutant,
                averaging_period=ave,
                max_conc_ug_m3=round(conc, 5),
                statistic=std.statistic if std else "highest value at each receptor",
                rank=std.rank if std else None,
                naaqs_ug_m3=std.standard_ug_m3 if std else None,
                naaqs_species=std.naaqs_species if std else None,
                naaqs_basis=std.basis if std else None,
                pct_of_naaqs=pct,
                exceeds_naaqs=conc > std.standard_ug_m3 if std else None,
            )
        )
    return out


def _on_edge(grid: ReceptorGrid | None, x_m: float, y_m: float) -> bool:
    """Whether ``(x, y)`` is on the grid's outermost ring of nodes."""
    if grid is None:
        return False
    x1 = grid.x0_m + (grid.nx - 1) * grid.dx_m
    y1 = grid.y0_m + (grid.ny - 1) * grid.dy_m
    tol_x, tol_y = grid.dx_m / 2, grid.dy_m / 2
    return (
        abs(x_m - grid.x0_m) < tol_x
        or abs(x_m - x1) < tol_x
        or abs(y_m - grid.y0_m) < tol_y
        or abs(y_m - y1) < tol_y
    )


def screen_receptors(
    pollutant: Pollutant,
    receptors: list[ReceptorConc] | tuple[ReceptorConc, ...],
    *,
    boundary: AmbientBoundary | None,
    grid: ReceptorGrid | None,
    settings: Settings | None = None,
) -> list[ConcentrationScreen]:
    """Screen per-receptor results against the NAAQS over **ambient** receptors only (AQ-08).

    Each period's screened value is the peak over receptors outside the ambient-air boundary;
    the in-property peak is recorded beside it, and a peak on the grid's outer ring is flagged
    (the true maximum may lie past the domain, so the reported one is a lower bound).
    """
    by_period: dict[str, list[ReceptorConc]] = {}
    for r in receptors:
        by_period.setdefault(r.ave_period, []).append(r)
    out: list[ConcentrationScreen] = []
    for ave, recs in by_period.items():
        flags = ambient_flags(boundary, [(r.x_m, r.y_m) for r in recs])
        amb = [r for r, f in zip(recs, flags, strict=True) if f]
        inside = [r for r, f in zip(recs, flags, strict=True) if not f]
        if not amb:
            continue
        peak = max(amb, key=lambda r: r.conc)
        # Any receptor tied at the maximum on the outer ring makes the peak a lower bound, even
        # when max() happened to pick an interior one; the reported location stays the first.
        at_edge = any(_on_edge(grid, r.x_m, r.y_m) for r in amb if r.conc == peak.conc)
        (scr,) = screen_concentrations(pollutant, {ave: peak.conc}, settings=settings)
        out.append(
            scr.model_copy(
                update={
                    "peak_x_m": peak.x_m,
                    "peak_y_m": peak.y_m,
                    "peak_at_domain_edge": at_edge,
                    "ambient_receptors": len(amb),
                    "in_property_receptors": len(inside),
                    "in_property_max_ug_m3": (
                        round(max(r.conc for r in inside), 5) if inside else None
                    ),
                }
            )
        )
    return out


def _published(run: DispersionRun | None) -> DispersionRun | None:
    """``run`` when it is what the row publishes — a committed run that is still current."""
    return run if run is not None and run.state == "current" else None


def _met_caveat(deck: ScreeningDeck, *, ran: bool = True, run: DispersionRun | None = None) -> str:
    met = deck.met_stations
    used = _published(run)
    if met is None:
        return (
            f"Met station unknown: no station record describes {deck.surface_file} / "
            f"{deck.profile_file}, so SURFDATA/UAIRDATA carry 00000 and nothing here ties that "
            "met to the facility or says where it was observed."
        )
    s, u = met.surface, met.upperair
    stations = (
        f"surface {s.icao or s.station_id} (WBAN {s.wban}, {s.distance_km:g} km) and upper air "
        f"{u.name.rstrip('.')} (WMO {u.wmo}, {u.distance_km:g} km), {met.year} — the nearest "
        f"with a full record (data/reference/air/{met.site}/met-stations.yaml). Whether they "
        "are representative of the facility is [open]."
    )
    if used is not None:
        m, sc = used.met, used.met.surface_characteristics
        return (
            f"Met stations are derived, not reviewed: {stations} The run read AERMET "
            f"{m.aermet_version} output {m.surface_file.name} (sha256 {m.surface_file.sha256[:12]}) "
            f"/ {m.profile_file.name} (sha256 {m.profile_file.sha256[:12]}). Surface "
            f"characteristics (albedo, Bowen ratio, roughness) are a modelling choice: {sc.method} "
            f"— {sc.standing}; {sc.citation}."
        )
    tail = (
        f"{deck.surface_file} / {deck.profile_file} are AERMET output the modeller produces; the "
        "land-use surface characteristics METPREP needs are not modeled here."
        if ran
        else f"No AERMET output for them is committed: {deck.surface_file} / {deck.profile_file} "
        "are what a run reads, and the land-use surface characteristics METPREP needs are a "
        "modelling choice nobody has made for this site."
    )
    return f"Met stations are derived, not reviewed: {stations} {tail}"


def _ambient_caveat(deck: ScreeningDeck, *, ran: bool = True) -> str:
    b = deck.boundary
    if b is None:
        return (
            "No ambient-air boundary: no facility parcels are committed for this site, so "
            + (
                "the screen compares EVERY receptor, including those on the facility's own land "
                "and at the stacks. That biases it HIGH"
                if ran
                else "a screen of this deck compares EVERY receptor, including those on the "
                "facility's own land and at the stacks. That would bias it HIGH"
            )
            + " against a standard that applies only where the public has access "
            "(40 CFR 50.1(e))."
        )
    line = (
        f"Ambient air starts at the facility parcel line ({b.citation}; "
        f"{b.area_m2 / 1e4:,.1f} ha): "
    )
    why = (
        "Treating the parcel line as where public access ends is an assumption — no record "
        "documents a fence, and owned land the public can reach is ambient air"
    )
    if ran:
        return (
            line + "receptors inside it are modeled but not screened, and the screen adds "
            f"{b.fenceline_receptors} receptors along it at {b.fenceline_spacing_m:g} m. {why} — "
            "so each screen also reports the in-property peak."
        )
    return (
        line + f"the deck places {b.fenceline_receptors} receptors along it at "
        f"{b.fenceline_spacing_m:g} m, and a screen of a run leaves the receptors inside it out. "
        f"{why} — so a screen reports the in-property peak beside the ambient one."
    )


def _statistic_caveat(deck: ScreeningDeck, pollutant: Pollutant, *, ran: bool = True) -> str:
    ranked = ", ".join(
        f"{a}-hr: rank {r}" for a, r in sorted(deck.ranks.items(), key=lambda kv: kv[0])
    )
    multi = {a: n for a, n in deck.years_averaged.items() if n > 1}
    labels = [a if a in ("ANNUAL", "PERIOD") else f"{a}-hr" for a in multi]
    forms = f"{', '.join(labels)} {'forms average' if len(multi) > 1 else 'form averages'}"
    if ran:
        lead = (
            "Each screened value is the statistic its standard's form names, not a first-high "
            f"({ranked or 'annual means only'}; see each screen's `statistic`). "
        )
        years = (
            f"One met year is modeled; the {forms} over {max(multi.values())} years, so there "
            "one year's value stands in for that average and one unusual year moves it. "
            if multi
            else "One met year is modeled, which is the period each requested form covers. "
        )
        fleet = (
            "The fleet is modeled firing every hour of that year — the sustained-dispatch "
            "premise, not a duty cycle — so the ranks are conditional on the fleet running on "
            "the worst-dispersion days."
        )
    else:
        lead = (
            "The deck asks for the statistic each standard's form names, not a first-high "
            f"({ranked or 'annual means only'}). "
        )
        years = (
            f"It covers one met year; the {forms} over {max(multi.values())} years, so there a "
            "run's one-year value would stand in for that average and one unusual year would "
            "move it. "
            if multi
            else "It covers one met year, which is the period each requested form covers. "
        )
        fleet = (
            "The fleet is written firing every hour of that year — the sustained-dispatch "
            "premise, not a duty cycle — so a run's ranks are conditional on the fleet running "
            "on the worst-dispersion days."
        )
    annual = ""
    if any(a in ("ANNUAL", "PERIOD") for a in deck.plotfiles):
        # An annual mean of a fleet that never stops is not a dispatch scenario: the permit's
        # own hour limits make it unreachable. It is published, so it says what it is.
        annual = (
            " The annual mean is therefore the mean of a fleet that never stops, all 8,760 "
            "hours: an upper bound no emergency fleet reaches, biased HIGH by about the ratio "
            "of 8,760 to the hours the fleet runs in a year (if those hours disperse like the "
            "year's average). "
            + ("It exceeding" if ran else "A run's annual value exceeding")
            + " the annual standard says continuous operation would, not that a dispatch does."
        )
    return (
        lead
        + years
        + fleet
        + annual
        + (
            " EPA's 2011 1-hr NO2 guidance lets a reviewing authority leave intermittent emergency "
            "units out of a compliance demonstration (memo of 1 March 2011, 'Additional "
            "Clarification Regarding Applicability of Appendix W Modeling Guidance for the 1-hour "
            "NO2 NAAQS'). This screen deliberately does not: its question is what a forced "
            "dispatch would do, not whether a permit demonstration would pass."
            if pollutant == "NOx"
            else ""
        )
    )


def _no2_caveat(deck: ScreeningDeck, *, ran: bool = True) -> str:
    if deck.no2_conversion == "full":
        return (
            "NO2 conversion is Tier 1: every modeled NOx molecule is counted as NO2, which "
            + ("biases" if ran else "would bias")
            + " the comparison HIGH; the background omission "
            + ("biases" if ran else "would bias")
            + " it LOW. The two do not cancel by any known amount."
        )
    return (
        "NO2 conversion is ARM2 (EPA Tier 2, MODELOPT ARM2 at the default 0.50-0.90 NO2/NOx "
        "bounds): an empirical ratio applied to the total modeled NOx, lower than Tier 1's full "
        "conversion. Its direction against the true ratio is not known here: the Tier 3 methods "
        "(OLM / PVMRM) that would test it need in-stack NO2/NOx ratios and hourly ozone, which no "
        "record supplies."
    )


def _terrain_caveat(
    deck: ScreeningDeck, *, ran: bool = True, run: DispersionRun | None = None
) -> str:
    """Which terrain the run modeled, and what that does to the answer (AQ-17).

    For a published run the options are AERMOD's own (the ``MODELING OPTIONS USED`` line of its
    plotfiles, carried on the run record), not the deck's request: the two differed once, when a
    deck asked for FLAT under DFAULT and the engine ran ELEV.
    """
    t = deck.terrain
    stated = (
        f" AERMOD states the options it ran as: {' '.join(run.model_options)}."
        if ran and run is not None and run.model_options
        else ""
    )
    if t is None:
        return (
            "Terrain is FLAT: no AERMAP-processed elevations feed the deck. Rising ground near "
            "the stacks brings receptors closer to the plume, so flat terrain can bias "
            + ("the screen" if ran else "a screen")
            + " LOW there; stage AERMAP with `watermark air aermap --screening` to model it. "
            "FLAT is not one of AERMOD's regulatory default options, so the deck does not ask "
            "for DFAULT (which overrides it) and AERMOD labels the run NonDFAULT; no other "
            "option departs from the regulatory default." + stated
        )
    return (
        f"Terrain is ELEV: every receptor's elevation and hill-height scale, and every source's "
        f"base elevation, come from an AERMAP run over {t.dem_source or 'the staged DEM'} "
        f"(UTM EPSG:{t.utm_epsg}; {Path(t.aermap_dir).name}). The values are [derived] from "
        "the DEM by the AERMAP binary, not sampled or assumed here." + stated
    )


def _fleet_scope(deck: ScreeningDeck) -> str:
    """The units the deck models, by permit row — which share the fleet's rate, which do not.

    ``AuxiliaryUnits.shares_fleet_rate`` separates units of the fleet's own row the profile does
    not count (Portsmouth's P095-P186: same rate, covered by the cap) from units the permit rates
    in a row of their own (Lima's P115). Only the second is "rated separately".
    """
    total = f"all {deck.layout.units} permitted units"
    groups = deck.auxiliary_groups
    if not groups:
        return total
    shared = [g for g in groups if g.shares_fleet_rate]
    apart = [g for g in groups if not g.shares_fleet_rate]
    parts = []
    if shared:
        parts.append(
            f"{sum(g.count for g in shared)} more at the fleet's own permit rate "
            f"({', '.join(g.unit_ids for g in shared)})"
        )
    if apart:
        parts.append(
            f"{sum(g.count for g in apart)} rated separately "
            f"({', '.join(g.unit_ids for g in apart)})"
        )
    return f"{total} (the profile's {deck.fleet_units}, plus {' and '.join(parts)})"


def _not_run_caveat(run: DispersionRun | None) -> str:
    """The caveat that leads a row with no published result: what the rest then describes."""
    rest = (
        "What follows describes the deck that is on the record and how a run of it would be "
        "screened; none of it is a result."
    )
    if run is not None and run.state == "stale":
        return (
            f"The dispersion run committed on {run.run_date.isoformat()} is stale — its inputs "
            f"changed after it was computed — so nothing from it is published. {rest}"
        )
    return f"No dispersion run is published for this site and pollutant. {rest}"


def screening_caveats(
    deck: ScreeningDeck,
    pollutant: Pollutant,
    *,
    ran: bool = True,
    run: DispersionRun | None = None,
) -> list[str]:
    """What the screen leaves out, each stated with the direction it moves the answer (#2099).

    A caveat that only says "screening" reads as a conservatism disclaimer, which is wrong for
    most of these: omitting background biases the screen LOW. Shared by the ``air-dispersion``
    screen and the ``air-dispersion-field`` viz so the two never describe one deck differently.

    ``ran`` says whether the row publishes a result. When it does not, the same facts are stated
    about the DECK — what a run of it would be — and the list opens by saying so: a caveat
    reading "each screened value is…" beside zero screens describes a screen that never happened.
    ``run`` is the committed run the row was read from, which names the meteorology actually used.
    """
    lay = deck.layout
    scope = _fleet_scope(deck)
    x_m, y_m = lay.extent_m
    if ran:
        fleet = (
            f"Fleet screen: {scope} modeled as separate sources firing together — the "
            "reliability-dispatch premise of the Tier-0 cap check. NO monitored background and "
            "no other nearby sources are added, which biases the screen LOW: a peak below the "
            "NAAQS is a lower bound on the ambient concentration, not a clearance. A peak above "
            "it flags the need for a full demonstration, not an automatic violation."
        )
        where = "so where the peak falls is [inference]."
    else:
        fleet = (
            f"Fleet deck: {scope} written as separate sources firing together — the "
            "reliability-dispatch premise of the Tier-0 cap check. The deck adds NO monitored "
            "background and no other nearby sources, which would bias a screen of it LOW: a "
            "peak below the NAAQS would be a lower bound on the ambient concentration, not a "
            "clearance, and a peak above it would flag the need for a full demonstration, not "
            "an automatic violation."
        )
        where = "so where a modeled peak would fall is [inference]."
    out = [] if ran else [_not_run_caveat(run)]
    out += [
        fleet,
        f"Array layout is a screening assumption: a {lay.columns} x {lay.rows} grid at "
        f"{lay.spacing_m.value:g} m spacing (~{x_m:g} x {y_m:g} m). No record places the stacks; "
        f"a real layout moves the near-field peak and its location, {where}",
        _terrain_caveat(deck, ran=ran, run=run),
        _met_caveat(deck, ran=ran, run=run),
    ]
    out.append(_ambient_caveat(deck, ran=ran))
    out.append(_statistic_caveat(deck, pollutant, ran=ran))
    if pollutant == "NOx":
        out.append(_no2_caveat(deck, ran=ran))
    if deck.profile_base_elev_m is None:
        out.append(
            "No AERMET surface station is wired, so the met-profile base elevation (ME PROFBASE) "
            "is a 0 m placeholder, not the station's — supply real AERMET met before reading "
            "these as more than a deck check."
        )
    if deck.stack.all_assumption:
        out.append(
            "Stack geometry is a screening assumption (engine specs not in the record), applied "
            "to every unit including any rated separately — "
            + ("the" if ran else "any")
            + " modeled concentration inherits that uncertainty; supersede with manufacturer "
            "stack data (SiteFacility.genset_stack_*)."
        )
    return out


def _event_caveat(event: CapturedDispatchEvent, *, ran: bool) -> str:
    order = f" (Order {event.order_id})" if event.order_id else ""
    lead = (
        "Event-anchored: modeled at the permit LOAD-point rate a real authorized dispatch "
        if ran
        else "Event-anchored: the deck carries the permit LOAD-point rate a real authorized "
        "dispatch "
    )
    tail = (
        "the concentrations are what such a dispatch would model, not a record that it occurred."
        if ran
        else "a run's concentrations would be what such a dispatch models, not a record that it "
        "occurred."
    )
    return (
        f"{lead}carries, cited to {event.name}{order}. The authorization window is [verified]; "
        "whether this facility ran is [open] (facility_dispatch_confirmed="
        f"{event.facility_dispatch_confirmed}) — {tail}"
    )


def _assemble(
    *,
    deck: ScreeningDeck,
    result: AermodResult,
    record: DispersionRun | None,
    pollutant: Pollutant,
    basis: FactorBasis,
    load_regime: LoadRegime,
    averaging_periods: tuple[AveragePeriod, ...],
    unscreenable: list[str],
    grid_half_extent_m: float,
    grid_spacing_m: float,
    event: CapturedDispatchEvent | None,
    settings: Settings,
) -> DispersionResult:
    """Screen one result of ``deck`` and describe it — shared by the committed and live paths."""
    ran = result.available and bool(result.receptors)
    caveats = screening_caveats(deck, pollutant, ran=ran, run=record)
    if unscreenable:
        caveats.append(
            f"Averaging period(s) {unscreenable} have no {pollutant} NAAQS — modeled but NOT "
            "screened; they cannot show compliance or exceedance."
        )
    if event is not None:
        caveats.append(_event_caveat(event, ran=ran))
    screens = (
        screen_receptors(
            pollutant,
            result.receptors,
            boundary=deck.boundary,
            grid=deck.grid,
            settings=settings,
        )
        if ran
        else []
    )
    exceeded = [s.averaging_period for s in screens if s.exceeds_naaqs]
    edge = [s.averaging_period for s in screens if s.peak_at_domain_edge]
    if edge:
        caveats.append(
            f"The ambient peak for {edge} lies on the grid's outer ring (±{grid_half_extent_m:g} m): "
            "the true maximum may be beyond the modeled domain, so that value is a lower bound. "
            "Re-run with a wider grid before reading it as the peak."
        )
    if ran and record is not None and record.synthetic:
        caveats.insert(
            0,
            "SYNTHETIC TEST FIXTURE: these values were not produced by AERMOD and are not a result.",
        )

    note = result.note or (
        "AERMOD concentrations screened against the NAAQS."
        if screens
        else "Deck + NAAQS table resolved; AERMOD engine/met unavailable, so no modeled "
        "concentration (degraded, not fabricated)."
    )
    dr = DispersionResult(
        site=settings.site,
        pollutant=pollutant,
        factors_basis=basis,
        load_regime=load_regime,
        available=ran,
        engine_version=result.engine_version,
        run=record,
        source_emission_g_s=deck.unit_rate_g_s,
        modeled_sources=len(deck.sources),
        fleet_emission_g_s=deck.fleet_rate_g_s,
        layout=deck.layout,
        stack=deck.stack,
        stack_is_assumption=deck.stack.all_assumption,
        receptor_grid={"half_extent_m": grid_half_extent_m, "spacing_m": grid_spacing_m},
        ambient_boundary=deck.boundary,
        no2_conversion=deck.no2_conversion,
        averaging_periods=[str(a) for a in averaging_periods],
        standards=[
            ScreenStandard(
                averaging_period=str(std.averaging_period),
                statistic=std.statistic,
                naaqs_ug_m3=std.standard_ug_m3,
                naaqs_species=std.naaqs_species,
            )
            for a in averaging_periods
            if (std := naaqs_for(pollutant, str(a), settings=settings)) is not None
        ],
        screens=screens,
        any_naaqs_exceeded=_any_exceeded(screens),
        exceeded=exceeded,
        event=event,
        caveats=caveats,
        note=note,
    )
    log.info(
        "aermod.dispersion.run",
        site=settings.site,
        pollutant=pollutant,
        available=dr.available,
        exceeded=exceeded,
        anchored=event is not None,
        sources=len(deck.sources),
        committed=record.state if record is not None else None,
    )
    return dr


def committed_dispersion(
    *,
    pollutant: Pollutant = "NOx",
    event: CapturedDispatchEvent | None = None,
    settings: Settings | None = None,
) -> DispersionResult | None:
    """The site's committed run of the published deck, screened — what the bundle publishes.

    Never calls the engine (:mod:`watermark.air.aermod.runs`), so the answer does not depend on
    the machine. ``None`` when the site has no fleet or the pollutant has no rate or no NAAQS
    period. With no committed run, or a stale one, the row is ``available=False`` with no
    screens and says which.
    """
    settings = settings or get_settings()
    deck = published_deck(pollutant, settings)
    if deck is None:
        log.info("aermod.dispersion.no_deck", site=settings.site, pollutant=pollutant)
        return None
    resolved = resolve_committed_run(deck, pollutant, settings)
    return _assemble(
        deck=deck,
        result=resolved.result,
        record=resolved.record,
        pollutant=pollutant,
        basis=runs.PUBLISHED_BASIS,
        load_regime=runs.PUBLISHED_LOAD_REGIME,
        averaging_periods=naaqs_periods(pollutant, settings=settings),
        unscreenable=[],
        grid_half_extent_m=runs.PUBLISHED_GRID_HALF_EXTENT_M,
        grid_spacing_m=runs.PUBLISHED_GRID_SPACING_M,
        event=event,
        settings=settings,
    )


def committed_calibration_dispersion(
    *,
    pollutant: Pollutant = "NOx",
    event_relpath: str | None = None,
    settings: Settings | None = None,
) -> DispersionResult | None:
    """:func:`committed_dispersion`, cited to the captured dispatch event (#1174) when one exists."""
    settings = settings or get_settings()
    kwargs = {"event_relpath": event_relpath} if event_relpath is not None else {}
    event = load_captured_event(settings=settings, **kwargs)
    if event is None:
        log.info("aermod.dispersion.calibration.no_event", site=settings.site)
    return committed_dispersion(pollutant=pollutant, event=event, settings=settings)


def run_dispersion(
    *,
    pollutant: Pollutant = "NOx",
    basis: FactorBasis = "permit",
    load_regime: LoadRegime = "load",
    averaging_periods: tuple[AveragePeriod, ...] | None = None,
    met_files: dict[str, str] | None = None,
    surface_file: str | None = None,
    profile_file: str | None = None,
    profile_base_elev_m: float | None = None,
    grid_half_extent_m: float = 2500.0,
    grid_spacing_m: float = 100.0,
    no2_conversion: No2Conversion = "ARM2",
    event: CapturedDispatchEvent | None = None,
    terrain_dir: Path | None = None,
    settings: Settings | None = None,
) -> DispersionResult | None:
    """Run the site's screening deck and screen the peak concentrations against the NAAQS.

    Returns ``None`` when the site has no documented facility or the pollutant isn't grounded
    on the chosen basis (nothing to model). When the AERMOD binary or the canned met is absent
    the result carries ``available=False`` and empty ``screens`` — the deck is real, the run
    isn't fabricated. ``met_files`` overrides the ``{surface_file, profile_file}`` contents; if
    omitted, the run is attempted with no met payload (which the absent binary short-circuits).

    Met file names default to the site's committed station record (``<site>.sfc``/``.pfl``,
    with its station ids, year and ``PROFBASE``). Naming your own files opts out of the record:
    pass ``profile_base_elev_m`` for their station, or the deck carries a labelled placeholder.

    ``averaging_periods`` defaults to the pollutant's NAAQS periods (:func:`naaqs_periods`). A
    requested period with no standard for the pollutant is not a screen — it is recorded in the
    caveats, and a request in which *no* period has a standard raises ``ValueError`` rather than
    returning an "exceeds nothing" result (AQ-24: absence is not a negative).
    """
    settings = settings or get_settings()
    standard_periods = naaqs_periods(pollutant, settings=settings)
    if averaging_periods is None:
        averaging_periods = standard_periods
    unscreenable = [str(a) for a in averaging_periods if a not in standard_periods]
    if not averaging_periods or len(unscreenable) == len(averaging_periods):
        raise ValueError(
            f"no NAAQS is defined for {pollutant} at {list(averaging_periods) or 'any period'} "
            f"(standards: {list(standard_periods) or 'none'}) — nothing to screen against"
        )
    deck = build_screening_run(
        pollutant=pollutant,
        basis=basis,
        load_regime=load_regime,
        averaging_periods=averaging_periods,
        grid_half_extent_m=grid_half_extent_m,
        grid_spacing_m=grid_spacing_m,
        surface_file=surface_file,
        profile_file=profile_file,
        profile_base_elev_m=profile_base_elev_m,
        no2_conversion=no2_conversion,
        terrain_dir=terrain_dir,
        settings=settings,
    )
    if deck is None:
        log.info("aermod.dispersion.no_deck", site=settings.site, pollutant=pollutant)
        return None
    result: AermodResult = run_aermod(
        deck.inp_text,
        met_files=met_files or {},
        plotfiles=deck.plotfiles,
        pollutant=pollutant,
        settings=settings,
    )
    return _assemble(
        deck=deck,
        result=result,
        record=None,
        pollutant=pollutant,
        basis=basis,
        load_regime=load_regime,
        averaging_periods=averaging_periods,
        unscreenable=unscreenable,
        grid_half_extent_m=grid_half_extent_m,
        grid_spacing_m=grid_spacing_m,
        event=event,
        settings=settings,
    )


def run_calibration_dispersion(
    *,
    pollutant: Pollutant = "NOx",
    averaging_periods: tuple[AveragePeriod, ...] | None = None,
    event_relpath: str | None = None,
    met_files: dict[str, str] | None = None,
    no2_conversion: No2Conversion = "ARM2",
    terrain_dir: Path | None = None,
    settings: Settings | None = None,
) -> DispersionResult | None:
    """The event-anchored calibration dispersion run (#1182).

    Loads the captured dispatch event (#1174) and runs the permit **load**-point dispersion,
    cited to that event. Falls back to a plain (unanchored) load-point screening run when no
    captured event is present, so a checkout without the event still produces a result. Returns
    ``None`` only when there's no facility / ungrounded pollutant.
    """
    settings = settings or get_settings()
    kwargs = {"event_relpath": event_relpath} if event_relpath is not None else {}
    event = load_captured_event(settings=settings, **kwargs)
    if event is None:
        log.info("aermod.dispersion.calibration.no_event", site=settings.site)
    return run_dispersion(
        pollutant=pollutant,
        basis="permit",
        load_regime="load",
        averaging_periods=averaging_periods,
        met_files=met_files,
        no2_conversion=no2_conversion,
        event=event,
        terrain_dir=terrain_dir,
        settings=settings,
    )
