"""``watermark air`` — air-quality & backup-generation dispatch modeling (epic #1172).

Thin wrappers over :mod:`watermark.air` (Tier-0 emissions inventory + dispatch trigger +
event-anchored calibration), :mod:`watermark.air.aermod` (Tier-1 AERMOD dispersion + NAAQS
screen), and :mod:`watermark.air.connectors` (AERMET/AERMAP met + terrain staging, #1179):
parse args → ``get_settings()`` → call the library → render. Consistent with
``cli/grid.py`` / ``cli/hydrology.py``; all verbs are grouped under ``watermark air``.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import typer
from rich.markup import escape
from rich.table import Table

from watermark.cli._base import (
    Settings,
    air_app,
    console,
    get_settings,
    repo_fixtures_dir,
    wrote,
)

if TYPE_CHECKING:
    from watermark.air.aermod.dispersion import ConcentrationScreen


def _air_settings(offline: bool) -> Settings:
    """Live or fixture-backed air settings (station/year are passed to the connectors)."""
    if offline:
        return Settings(air_offline=True, air_fixtures_dir=repo_fixtures_dir("air"))
    return get_settings()


def _no_facility(site: str) -> None:
    console.print(
        f"[yellow]No documented data-center campus for site '{site}' (SiteProfile.campus is None) "
        "— air modeling needs an identified backup-generation fleet + air permit. A federal "
        "installation (#1664) has neither, so it takes this path too. The grid backdrop still "
        "applies; the air section locks per the readiness layer.[/]"
    )
    raise typer.Exit(0)


def _no_permit(site: str) -> None:
    """Exit cleanly for a campus whose air permit is not wired (``air_permit_relpath is None``).

    The permit-basis emission factors refuse such a site (``emissions._permit_path`` raises
    rather than resolve another site's permit), so a command that needs them stops here with the
    same "nothing to model" exit the export path takes, instead of an uncaught traceback. A
    disclosed fleet is not enough: Sandusky's PTI states 182 x 3000 ekW but counts emissions by
    gallons burned, and no hourly fuel burn is on its record, so engine-hours do not convert to
    tons (#1377; ``watermark.air.permit``).
    """
    console.print(f"[yellow]No wired air permit for '{site}' — nothing to model.[/]")
    raise typer.Exit(0)


def _g(value: float | None) -> str:
    """A rate for display — ``?`` when the deck's rate didn't parse (AQ-24), never a crash."""
    return f"{value:g}" if value is not None else "?"


def _screens_table(screens: list[ConcentrationScreen]) -> Table:
    """Each screened period against its standard. "under" is never a clearance: no background."""
    table = Table(
        "period", "statistic", "ambient peak (µg/m³)", "NAAQS", "% of NAAQS", "screen",
        "in-property peak",
    )  # fmt: skip
    for s in screens:
        naaqs = f"{s.naaqs_ug_m3:g} ({s.naaqs_species})" if s.naaqs_ug_m3 else "—"
        pct = f"{s.pct_of_naaqs:g}%" if s.pct_of_naaqs is not None else "—"
        if s.exceeds_naaqs is None:
            verdict = "[dim]no standard[/]"
        else:
            verdict = "[red]OVER[/]" if s.exceeds_naaqs else "[green]under (no background)[/]"
        if s.peak_at_domain_edge:
            verdict += " [yellow](grid edge)[/]"
        inside = f"{s.in_property_max_ug_m3:g}" if s.in_property_max_ug_m3 is not None else "—"
        table.add_row(
            s.averaging_period, s.statistic, f"{s.max_conc_ug_m3:g}", naaqs, pct, verdict, inside
        )
    return table


@air_app.command(name="stations")
def stations_cmd(
    year: int = typer.Option(
        None, "--year", help="Meteorological year (default: settings.air_met_year)."
    ),
    candidates: int = typer.Option(
        5, "--candidates", help="How many of the nearest stations of each kind to try."
    ),
    offline: bool = typer.Option(
        False, "--offline", help="Replay committed fixtures instead of NOAA (no network)."
    ),
) -> None:
    """Derive the site's AERMET surface + upper-air stations and write the committed record.

    Nearest to the facility anchor among stations active over the met year; a surface station
    must also meet AERMET's per-quarter recovery floor that year. Writes
    data/reference/air/<site>/met-stations.yaml, which the profile's air_*_station knobs cite.
    """
    from watermark.air.met_stations import select_met_stations, write_met_station_record

    settings = _air_settings(offline)
    try:
        record = select_met_stations(year=year, max_candidates=candidates, settings=settings)
    except LookupError as exc:
        console.print(f"[red]no station:[/] {escape(str(exc))}")
        raise typer.Exit(1) from exc
    sfc, ua = record.surface, record.upperair
    console.print(
        f"[bold]surface[/]  {sfc.station_id} ({sfc.icao or '-'} {escape(sfc.name)}) "
        f"{sfc.distance_km} km · {sfc.elevation_m:g} m · {sfc.coverage_fraction:.1%} recovery"
    )
    console.print(
        f"[bold]upper air[/] {ua.station_id} ({escape(ua.name)}) {ua.distance_km} km · "
        f"{ua.elevation_m:g} m · {ua.n_soundings} soundings"
    )
    for p in record.passed_over:
        console.print(f"  passed over {p.station_id} ({p.distance_km} km): {escape(p.reason)}")
    wrote(write_met_station_record(record, settings))


@air_app.command(name="aermet")
def aermet_cmd(
    surface_station: str = typer.Option(
        "", "--surface-station", help="ISD surface station 'USAF-WBAN' (default: settings/profile)."
    ),
    upperair_station: str = typer.Option(
        "", "--upperair-station", help="IGRA upper-air station id (default: settings/profile)."
    ),
    year: int = typer.Option(
        None,
        "--year",
        help="Meteorological year (default: the site's station record's, else settings.air_met_year).",
    ),
    utc_offset: int = typer.Option(
        None,
        "--utc-offset",
        help="AERMET GMT offset (hrs local standard time→UTC); default: the stations' zone.",
    ),
    timezone: str = typer.Option(
        "",
        "--timezone",
        help="IANA zone of the met stations (default: the site's; required with a station override).",
    ),
    out: str = typer.Option("", "--out", help="Output dir (default: <cache>/air/aermet)."),
    offline: bool = typer.Option(
        False, "--offline", help="Use committed fixtures only; never touch the network."
    ),
    allow_incomplete: bool = typer.Option(
        False,
        "--allow-incomplete",
        help="Stage a station-year below the 90%/quarter recovery floor (screening only).",
    ),
) -> None:
    """Stage the AERMET met inputs: pull ISD surface + IGRA upper-air, emit files + runstream.

    Fetches one meteorological year of NOAA ISD surface obs (ISHD) and IGRA v2 soundings for
    the site's representative stations and writes the AERMET-ready surface/upper-air files plus
    a control runstream. The SFC/PFL products come from the AERMET binary (#1178); this stages
    the run without fabricating meteorology.
    """
    from watermark.air.connectors import aermet, igra, isd
    from watermark.air.connectors.stations import igra_station
    from watermark.air.met_stations import load_met_station_record

    settings = _air_settings(offline)
    # One met year: the deck describes the station record's year, so stage that one too.
    record = load_met_station_record(settings)
    if year is None:
        year = record.year if record is not None else settings.air_met_year
    elif record is not None and year != record.year:
        console.print(
            f"[yellow]warning:[/] staging {year}, but the AERMOD deck describes {record.year} "
            f"(the station record's year). Re-run `watermark air stations --year {year}` "
            "before running this met through the deck."
        )
    zone: str | None = None
    if utc_offset is None:
        # The site's zone holds for the site's stations only; an override must name its own.
        try:
            zone = aermet.resolve_met_timezone(
                settings,
                surface_station=surface_station or None,
                upperair_station=upperair_station or None,
                timezone=timezone or None,
            )
        except aermet.MetZoneUnknownError as exc:
            console.print(f"[red]refused:[/] {exc}")
            raise typer.Exit(1) from exc
    surf = isd.fetch_surface(station=surface_station or None, year=year, settings=settings)
    ua = igra.fetch_upperair(station=upperair_station or None, year=year, settings=settings)
    ua_row = igra_station(ua.station_id, settings)  # AERMET 24142+ needs the sonde's elevation
    out_dir = Path(out) if out else settings.air_cache_dir / "aermet"
    try:
        inputs = aermet.write_aermet_inputs(
            surf,
            ua,
            out_dir=out_dir,
            site_label=settings.site,
            utc_offset=utc_offset,
            timezone=zone,
            allow_incomplete=allow_incomplete,
            upperair_elevation_m=ua_row.elevation_m if ua_row else None,
        )
    except (aermet.InsufficientMetCoverageError, ValueError) as exc:
        console.print(f"[red]refused:[/] {exc}")
        raise typer.Exit(1) from exc

    console.print(
        f"[bold]AERMET[/] {inputs.surface_station} (surface) + {inputs.upperair_station} "
        f"(upper air), {inputs.year}: {inputs.start_date} → {inputs.end_date}"
    )
    cov = inputs.surface_coverage
    quarters = " ".join(f"Q{q.quarter} {q.fraction:.1%}" for q in cov.quarters)
    console.print(
        f"surface recovery {cov.covered_hours}/{cov.hours} h ({cov.fraction:.1%}) · {quarters}"
        f" · {inputs.n_soundings} soundings · GMT offset {inputs.utc_offset} ({inputs.utc_offset_basis})"
    )
    if inputs.coverage_override:
        console.print(
            f"[yellow]below the {cov.floor:.0%} per-quarter floor — staged under "
            "--allow-incomplete; screening only, not a regulatory met set[/]"
        )
    for path in (inputs.surface_path, inputs.upperair_path, inputs.runstream_path):
        wrote(path)


@air_app.command(name="met")
def met_cmd(
    nlcd_dir: str = typer.Option(
        ..., "--nlcd-dir", help="Directory holding the unpacked NLCD GeoTIFFs for the tower."
    ),
    asos_dir: str = typer.Option(
        "", "--asos-dir", help="Directory holding the year's 12 monthly 1-minute ASOS files."
    ),
    work: str = typer.Option("", "--work", help="Scratch dir (default: <cache>/air/met/<site>)."),
) -> None:
    """Build this site's AERMET meteorology with the pinned toolchain (AERMINUTE, AERSURFACE,
    AERMET) and write it, with how it was made, to data/reference/air/<site>/met/.

    Every modelling input comes from the site's committed `met-inputs.yaml`; this verb takes
    none. Needs `mise run aermod-build` and the network (or a warm cache) for the NOAA pulls.
    """
    from watermark.air import metbuild
    from watermark.air.connectors.aermet import InsufficientMetCoverageError

    settings = _air_settings(False)
    work_dir = Path(work) if work else settings.air_cache_dir / "met" / settings.site
    try:
        built = metbuild.build_met(
            settings,
            work_dir=work_dir,
            asos_dir=Path(asos_dir) if asos_dir else None,
            nlcd_dir=Path(nlcd_dir),
        )
    except (metbuild.MetBuildError, InsufficientMetCoverageError, ValueError) as exc:
        console.print(f"[red]refused:[/] {exc}")
        raise typer.Exit(1) from exc
    console.print(
        f"[bold]AERMET {built.aermet_version}[/] {settings.site}: {built.hours} hours → "
        f"{built.directory.relative_to(settings.data_dir.parent)}"
    )
    console.print(built.sfc_header)
    if built.one_minute_hours is not None:
        console.print(f"AERMINUTE supplied {built.one_minute_hours} hourly wind records")
    console.print(f"AERMET messages: {built.warnings or 'none'}")


@air_app.command(name="aermap")
def aermap_cmd(
    center_lat: float = typer.Option(
        None,
        "--lat",
        help="Domain centre latitude, with --lon (default: the facility parcel centroid).",
    ),
    center_lon: float = typer.Option(
        None,
        "--lon",
        help="Domain centre longitude, with --lat (default: the facility parcel centroid).",
    ),
    utm_epsg: int = typer.Option(
        None, "--utm-epsg", help="UTM EPSG (default: settings.hydro_utm_epsg)."
    ),
    out: str = typer.Option("", "--out", help="Output dir (default: <cache>/air/aermap)."),
    offline: bool = typer.Option(
        False, "--offline", help="Use committed fixture DEM only; never touch the network."
    ),
    screening: bool = typer.Option(
        False,
        "--screening",
        help="Stage every receptor and source of the AERMOD screening deck (AQ-17), "
        "for `air dispersion --terrain-dir`.",
    ),
) -> None:
    """Stage the AERMAP terrain inputs: pull the NED DEM, sample elevations, emit control file.

    Fetches a USGS 3DEP/NED DEM over the terrain domain and writes an AERMAP control runstream.
    By default it stages the domain centre alone. With ``--screening`` it stages the screening
    deck's own receptors (grid and fenceline) and sources, each reprojected to UTM, plus the
    manifest that ``air dispersion --terrain-dir`` uses to read AERMAP's output back. The AERMAP
    binary computes the elevations and hill-height scales the deck then uses.
    """
    from watermark.air.connectors import aermap

    settings = _air_settings(offline)
    out_dir = Path(out) if out else settings.air_cache_dir / "aermap"
    if screening:
        from watermark.air.aermod.terrain import stage_screening_aermap

        if center_lat is not None or center_lon is not None or utm_epsg is not None:
            raise typer.BadParameter(
                "--screening stages the deck's own anchor and UTM zone; drop --lat/--lon/--utm-epsg"
            )
        try:
            staged = stage_screening_aermap(out_dir=out_dir, settings=settings)
        except ValueError as exc:
            console.print(f"[red]refused:[/] {escape(str(exc))}")
            raise typer.Exit(1) from exc
        console.print(
            f"[bold]AERMAP[/] screening stage · {staged['receptors']} receptors + "
            f"{staged['sources']} sources · {staged['dem_source']} · UTM EPSG:{staged['utm_epsg']}"
        )
        for key in ("control_path", "elevations_path", "manifest_path"):
            wrote(staged[key])
        console.print(
            f"[dim]Run the AERMAP binary in {escape(str(out_dir))}, then "
            f"`watermark air dispersion --terrain-dir {escape(str(out_dir))}`.[/]"
        )
        return
    try:
        outputs = aermap.build_aermap(
            out_dir=out_dir,
            site_label=settings.site,
            center_lat=center_lat,
            center_lon=center_lon,
            utm_epsg=utm_epsg,
            settings=settings,
        )
    except ValueError as exc:  # a half-given centre, or a DEM AERMAP cannot read
        console.print(f"[red]refused:[/] {escape(str(exc))}")
        raise typer.Exit(1) from exc

    console.print(
        f"[bold]AERMAP[/] terrain domain {outputs.bbox} · {outputs.dem_source} · "
        f"UTM EPSG:{outputs.utm_epsg}"
    )
    for pt in outputs.elevations:
        elev = f"{pt.elevation_m:.1f} m" if pt.elevation_m is not None else "outside domain"
        console.print(f"  {pt.id}: {elev}")
    for path in (outputs.control_path, outputs.elevations_path):
        wrote(path)


@air_app.command(name="scenarios")
def scenarios_cmd(
    write: bool = typer.Option(
        True, "--write/--no-write", help="Persist the evaluated scenarios to data/scenarios/."
    ),
) -> None:
    """Tier-0 emissions inventory: baseline + event-anchored dispatch vs the synthetic-minor caps.

    Evaluates the readiness-testing baseline (compliant by construction) and the event-anchored
    reliability dispatch band (#1174/#1182) against the facility's federally-enforceable NSR
    caps, and reports where forced runtime would breach them.
    """
    from watermark.air import calibration as cal
    from watermark.air.scenario import (
        PollutantTonnage,
        baseline_scenario,
        cap_breach_runtime,
        evaluate,
        write_scenario,
    )
    from watermark.sites import active_profile

    settings = get_settings()
    campus = active_profile(settings).campus
    if campus is None:
        _no_facility(settings.site)
    elif campus.air_permit_relpath is None:
        _no_permit(settings.site)

    results = []
    base = evaluate(baseline_scenario(settings=settings), settings=settings)
    results.append(base)

    runtime = cal.calibrate_dispatch(settings=settings)
    if runtime is not None:
        ev = runtime.event
        disp = "confirmed" if ev.facility_dispatch_confirmed else escape("[open]")
        console.print(
            f"[bold]Event-anchored dispatch[/] — {ev.name}"
            + (f" (DOE Order {ev.order_id})" if ev.order_id else "")
            + f"\n  authorized window [bold]{ev.authorized_window_hours.value:g} hr[/] "
            f"[dim]({escape('[verified]')} {ev.window_start}..{ev.window_end}; facility dispatch "
            f"{disp})[/]\n"
            f"  runtime band: central [bold]{runtime.runtime_hours_central.value:g}[/] / "
            f"high [bold]{runtime.runtime_hours_high.value:g}[/] hr/yr per engine "
            f"[dim](high = full authorized window x the recurrence "
            f"({runtime.events_per_year.value:g}/yr, {runtime.events_per_year.source}) — "
            f"{runtime.runtime_hours_high.source}, not an annual ceiling)[/]"
        )
        for band in ("central", "high"):
            results.append(
                evaluate(cal.event_anchored_scenario(runtime, band=band), settings=settings)
            )
    else:
        console.print("[yellow]No captured dispatch event — reporting the baseline only.[/]")

    table = Table("scenario", "runtime (hr/yr)", "NOx tpy", "CO tpy", "cap check (with testing)")
    for r in results:
        by = {e.pollutant: e for e in r.emissions}
        nox, co = by.get("NOx"), by.get("CO")

        def _cell(e: PollutantTonnage | None) -> str:
            if e is None:
                return "—"
            if e.cap_status == "unknown":
                return f"{e.tpy.value:g} [yellow](cap unknown)[/]"
            if e.annual_tpy is None or e.pct_of_cap is None:
                return f"{e.tpy.value:g}"
            colour = "red" if e.exceeds_cap else "green"
            # The scenario's own tons, then what the cap counts: testing + this dispatch (AQ-01).
            cum = (
                f" -> {e.annual_tpy.value:g} w/ testing"
                if e.annual_tpy.value != e.tpy.value
                else ""
            )
            return f"[{colour}]{e.tpy.value:g}{cum}[/] [dim]({e.pct_of_cap:g}% of cap)[/]"

        if r.any_cap_exceeded is None and r.caps_known:
            breach = (
                "[yellow]UNDETERMINED — the permit supports no tonnage for a capped pollutant[/]"
            )
        elif r.any_cap_exceeded is None:
            breach = "[yellow]UNKNOWN — no wired air permit[/]"
        elif r.any_cap_exceeded:
            breach = f"[red]BREACH: {', '.join(r.breached_pollutants)}[/]"
        else:
            breach = "[green]within caps[/]"
        table.add_row(
            r.scenario.name, f"{r.scenario.runtime_hours.value:g}", _cell(nox), _cell(co), breach
        )
    console.print(table)

    nox_thresh = cap_breach_runtime("NOx", settings=settings)
    if nox_thresh is not None:
        console.print(
            f"\n[bold]Cap-breach threshold[/]: the fleet crosses the NOx synthetic-minor cap at "
            f"[bold]~{nox_thresh:g} hr/yr[/] per engine of forced runtime at load, on top of "
            "readiness testing [dim](how much forced generation before this becomes a major NSR "
            "source)[/]"
        )
    console.print(
        "\n[dim]Caps are the facility-wide synthetic-minor NSR limits from the air permit "
        f"(document). The event window is {escape('[verified]')}; the intra-window duty is "
        f"{escape('[inference]')}, the recurrence is the record's count unless overridden, and no claim asserts the fleet actually ran "
        f"(facility dispatch {escape('[open]')}).[/]"
    )

    if write:
        for r in results:
            wrote(write_scenario(r, settings=settings))


@air_app.command(name="calibrate")
def calibrate_cmd() -> None:
    """Show the event-anchored dispatch runtime band (the captured PJM §202(c) order, #1174)."""
    from watermark.air import calibration as cal
    from watermark.sites import active_profile

    settings = get_settings()
    if active_profile(settings).campus is None:
        _no_facility(settings.site)
    runtime = cal.calibrate_dispatch(settings=settings)
    if runtime is None:
        console.print("[yellow]No captured dispatch event committed for this site.[/]")
        raise typer.Exit(0)
    ev = runtime.event
    open_tag = f"[dim]{escape('[open]')}[/]" if not ev.facility_dispatch_confirmed else ""
    console.print(
        f"[bold]{ev.name}[/]" + (f" — DOE Order {ev.order_id}" if ev.order_id else "") + "\n"
        f"  authorized backup-gen window [bold]{ev.authorized_window_hours.value:g} hr[/] "
        f"[dim]({escape('[verified]')}, {ev.window_start}..{ev.window_end})[/]\n"
        f"  backup generation authorized: {ev.backup_generation_authorized}; "
        f"this facility's dispatch confirmed: {ev.facility_dispatch_confirmed} "
        f"{open_tag}"
    )
    table = Table("band", "runtime (hr/yr/engine)", "provenance")
    for label, pv in (
        ("low", runtime.runtime_hours_low),
        ("central", runtime.runtime_hours_central),
        ("high (full window x recurrence)", runtime.runtime_hours_high),
    ):
        table.add_row(label, f"{pv.value:g}", pv.source)
    console.print(table)
    for c in ev.caveats + runtime.caveats:
        console.print(f"[dim]· {escape(c)}[/]")


@air_app.command(name="dispersion")
def dispersion_cmd(
    pollutant: str = typer.Option(
        "NOx", "--pollutant", help="Criteria pollutant (NOx/CO/PM10/PM2.5/SO2)."
    ),
    no2_conversion: str = typer.Option(
        "ARM2", "--no2-conversion", help="NOx -> NO2: ARM2 (Tier 2, default) or full (Tier 1)."
    ),
    terrain_dir: str = typer.Option(
        "",
        "--terrain-dir",
        help="A dir staged by `air aermap --screening` that AERMAP has run in: model ELEV terrain.",
    ),
) -> None:
    """Tier-1 AERMOD concentration screen vs NAAQS, event-anchored (#1178/#1182).

    Builds the site's fleet screening deck at the permit load-point rate and, when the AERMOD
    binary + met are present, runs it and screens each standard's own statistic over ambient
    receptors (AQ-08/09) against the NAAQS. Degrades cleanly (no fabricated concentration) when
    the engine is absent.
    """
    from watermark.air.aermod.dispersion import run_calibration_dispersion
    from watermark.air.aermod.terrain import TerrainMismatchError
    from watermark.air.model import POLLUTANTS
    from watermark.sites import active_profile

    settings = get_settings()
    campus = active_profile(settings).campus
    if campus is None:
        _no_facility(settings.site)
    if pollutant not in POLLUTANTS:
        raise typer.BadParameter(f"unknown pollutant {pollutant!r}; known: {list(POLLUTANTS)}")
    if no2_conversion not in ("ARM2", "full"):
        raise typer.BadParameter(f"--no2-conversion must be ARM2 or full, not {no2_conversion!r}")
    # After the option checks, so a bad flag is still an error on an unwired site (#2328 review).
    if campus is not None and campus.air_permit_relpath is None:
        _no_permit(settings.site)

    # The periods come from the NAAQS table itself (AQ-24); a pollutant with none (VOC) has
    # nothing to screen against, so it is refused rather than reported as "no exceedance".
    try:
        result = run_calibration_dispersion(
            pollutant=pollutant,
            no2_conversion="full" if no2_conversion == "full" else "ARM2",
            terrain_dir=Path(terrain_dir) if terrain_dir else None,
            settings=settings,
        )
    except TerrainMismatchError as exc:  # a terrain dir that does not cover this deck
        console.print(f"[red]refused:[/] {escape(str(exc))}")
        raise typer.Exit(1) from exc
    except ValueError as exc:
        console.print(f"[yellow]{escape(str(exc))}[/]")
        raise typer.Exit(0) from exc
    if result is None:
        console.print(f"[yellow]No wired air permit for '{settings.site}' — nothing to model.[/]")
        raise typer.Exit(0)

    console.print(
        f"[bold]AERMOD dispersion screen[/] — {settings.site} {pollutant} "
        f"[dim]({result.factors_basis} rate at {result.load_regime} load; "
        f"{result.modeled_sources} sources, {_g(result.fleet_emission_g_s)} g/s fleet; "
        f"stack {'assumed' if result.stack_is_assumption else 'documented'})[/]"
    )
    if result.event is not None:
        console.print(
            f"  anchored to [bold]{result.event.name}[/]"
            + (f" (Order {result.event.order_id})" if result.event.order_id else "")
        )
    if not result.available:
        console.print(
            f"\n[yellow]AERMOD engine/met unavailable[/] — deck + NAAQS basis resolved, no modeled "
            f"concentration. [dim]{escape(result.note)}[/]\n"
            "[dim]This verb is the exploratory live run. The published result is the committed "
            "run: `watermark air run` (docs/AERMOD.md).[/]"
        )
    else:
        console.print(_screens_table(result.screens))
    for c in result.caveats:
        console.print(f"[dim]· {escape(c)}[/]")


@air_app.command(name="run")
def run_cmd(
    pollutant: str = typer.Option(
        "",
        "--pollutant",
        help="One pollutant (NOx / CO); default: every pollutant the bundle publishes.",
    ),
    met: str = typer.Option(
        "",
        "--met-dir",
        help="Dir holding <site>.sfc, <site>.pfl and met.yaml "
        "(default: data/reference/air/<site>/met).",
    ),
    timeout: int = typer.Option(
        21600, "--timeout", help="Seconds to let one AERMOD execution run (default 6 h)."
    ),
    parts: int = typer.Option(
        0,
        "--parts",
        min=0,
        help="How many AERMOD executions to run side by side, each over a subset of the deck's "
        "receptors (default: 8, or the machine's core count if that is fewer). 1 runs the deck "
        "as one execution. An operator option, not a modelling one: the rows do not depend on it.",
    ),
    check: bool = typer.Option(
        False,
        "--check",
        help="Run nothing: report each committed run as current / stale / absent (exit 1 on stale).",
    ),
) -> None:
    """Run the published AERMOD deck and write the committed run the bundle export reads.

    Needs the engine (`mise run aermod-build`, or WATERMARK_AERMOD_BIN) and the site's AERMET
    output pair with a met.yaml stating how the surface characteristics were chosen. Writes
    data/scenarios/air-dispersion/<site>/<pollutant>/ — run.yaml, the deck, and AERMOD's own
    plotfiles — and refuses to write anything AERMOD did not report as a clean run. The export
    publishes that run only while its deck still matches the one the current permit, fleet and
    profile generate; `--check` says whether it does, without an engine.

    AERMOD is single-threaded, so by default the deck is run as several executions at once, each
    holding a subset of its receptors, and their plotfile rows are put back in the order one
    execution writes them (`--parts`; docs/AERMOD.md has what was measured). The artifact is the
    same either way; its manifest records the parts.
    """
    import time

    from watermark.air.aermod import runs
    from watermark.air.aermod.dispersion import committed_calibration_dispersion
    from watermark.air.aermod.engine import (
        RawRun,
        aermod_bin,
        execute,
        execute_parts,
        met_snapshot,
    )
    from watermark.air.aermod.split import SplitError, SplitRun, default_parts, plan_split
    from watermark.air.model import POLLUTANTS
    from watermark.sites import active_profile

    settings = get_settings()
    campus = active_profile(settings).campus
    if campus is None:
        _no_facility(settings.site)
    if pollutant and pollutant not in POLLUTANTS:
        raise typer.BadParameter(f"unknown pollutant {pollutant!r}; known: {list(POLLUTANTS)}")
    if campus is not None and campus.air_permit_relpath is None:
        _no_permit(settings.site)
    wanted = (
        [p for p in POLLUTANTS if p == pollutant] if pollutant else list(runs.PUBLISHED_POLLUTANTS)
    )

    if check:
        stale = False
        for pol in wanted:
            deck = runs.published_deck(pol, settings)
            if deck is None:
                console.print(f"{pol}: [yellow]no deck[/] (no rate or no NAAQS period)")
                continue
            record = runs.resolve_committed_run(deck, pol, settings).record
            if record is None:
                console.print(f"{pol}: [yellow]no committed run[/] — the feed row is unavailable")
            elif record.state == "current":
                console.print(
                    f"{pol}: [green]current[/] — run {record.run_date.isoformat()}, "
                    f"{escape(record.engine.version)}, deck {record.deck.sha256[:12]}"
                )
                drift = runs.engine_pin_drift(record)
                if drift:
                    console.print(f"  [yellow]· a different pinned build:[/] {escape(drift)}")
            else:
                stale = True
                console.print(f"{pol}: [red]STALE[/] — run {record.run_date.isoformat()}")
                for reason in record.reasons:
                    console.print(f"  [dim]· {escape(reason)}[/]")
        raise typer.Exit(1 if stale else 0)

    binary = aermod_bin(settings)
    if binary is None:
        console.print(
            "[red]refused:[/] no AERMOD engine. Build the pinned one with "
            "`mise run aermod-build`, or set WATERMARK_AERMOD_BIN (docs/AERMOD.md)."
        )
        raise typer.Exit(1)
    n_parts = parts or default_parts()
    met_home = Path(met) if met else runs.met_dir(settings)
    provenance = runs.load_met_provenance(met_home)
    if provenance is None:
        console.print(
            f"[red]refused:[/] {escape(str(met_home / runs.MET_MANIFEST_NAME))} is missing. A run "
            "is committed only with a stated account of its meteorology — at least how the "
            "surface characteristics were chosen (docs/AERMOD.md)."
        )
        raise typer.Exit(1)

    for pol in wanted:
        deck = runs.published_deck(pol, settings)
        if deck is None:
            console.print(f"[yellow]{pol}: no deck (no rate or no NAAQS period) — skipped[/]")
            continue
        sfc, pfl = met_home / deck.surface_file, met_home / deck.profile_file
        missing = [str(f) for f in (sfc, pfl) if not f.is_file()]
        if missing:
            console.print(f"[red]refused:[/] met file(s) not found: {escape(', '.join(missing))}")
            raise typer.Exit(1)
        plan = None
        if n_parts > 1:
            try:
                plan = plan_split(deck.inp_text, n_parts)
            except SplitError as exc:
                console.print(
                    f"[red]refused:[/] this deck cannot be run in {n_parts} parts: "
                    f"{escape(str(exc))}. Run it as one execution with `--parts 1`."
                )
                raise typer.Exit(1) from exc
        console.print(
            f"[bold]AERMOD[/] {settings.site} {pol}: {len(deck.sources)} sources, "
            f"{runs.expected_receptors(deck)} receptors, periods {list(deck.plotfiles)}, "
            + (
                f"{plan.parts} executions of {min(len(c) for c in plan.coords)}-"
                f"{max(len(c) for c in plan.coords)} receptors each"
                if plan is not None
                else "one execution"
            )
            + f" [dim]({escape(str(binary))})[/] …"
        )
        # One copy of the met pair serves the whole run: every execution reads it, and the
        # manifest's record of the pair is taken from it, so what is recorded is what was read
        # even if `air met` replaces the site's files while AERMOD runs.
        with met_snapshot({deck.surface_file: sfc, deck.profile_file: pfl}) as held:
            began = time.monotonic()
            executed: RawRun | SplitRun | None
            if plan is None:
                executed = execute(
                    deck.inp_text,
                    plotfiles=deck.plotfiles,
                    met_paths=held,
                    timeout_s=timeout,
                    settings=settings,
                )
            else:
                raws = execute_parts(
                    plan.inp_texts,
                    plotfiles=deck.plotfiles,
                    met_paths=held,
                    timeout_s=timeout,
                    settings=settings,
                )
                executed = None if raws is None else SplitRun(plan=plan, parts=tuple(raws))
            elapsed = time.monotonic() - began
            if executed is None:  # the binary vanished between the probe and the run
                console.print("[red]refused:[/] the AERMOD engine could not be located")
                raise typer.Exit(1)
            console.print(
                f"  AERMOD ran for {elapsed:.0f} s of wall clock ({elapsed / 60:.1f} min)"
            )
            try:
                run, out = runs.write_committed_run(
                    deck,
                    executed,
                    pollutant=pol,
                    surface_path=held[deck.surface_file],
                    profile_path=held[deck.profile_file],
                    met=provenance,
                    settings=settings,
                )
            except runs.RunRefusedError as exc:
                console.print(f"[red]refused:[/] {escape(str(exc))}")
                raise typer.Exit(1) from exc
        console.print(
            f"  {escape(run.engine.version)} · {run.warnings} warning(s) · "
            f"AERMET {escape(run.met.aermet_version)}"
        )
        wrote(out / runs.MANIFEST_NAME)
        result = committed_calibration_dispersion(pollutant=pol, settings=settings)
        if result is not None and result.screens:
            console.print(_screens_table(result.screens))
    console.print(
        "[dim]No monitored background is added: a peak under a standard is a lower bound on the "
        "ambient concentration, never a clearance.[/]"
    )


@air_app.command("residential")
def air_residential() -> None:
    """Refresh dwelling points within the modeled domain from USA Structures."""
    from watermark.air.residential import refresh

    console.print(str(refresh(get_settings())))
