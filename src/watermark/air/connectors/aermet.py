"""AERMET input emitter — surface + upper-air met → AERMET-ready files.

Composes the ISD surface (:mod:`.isd`) and IGRA upper-air (:mod:`.igra`) pulls into the file
set AERMET reads: the raw ISHD surface file, the raw IGRA upper-air file, and a control
runstream (``aermet.inp``) in the **two-stage** layout of AERMET 21112 and later — Stage 1 is
the ``UPPERAIR`` and ``SURFACE`` pathways (extract + QA), Stage 2 is ``METPREP``. The old third
stage (``MERGE``) no longer exists and the binary rejects it.

**No fabricated meteorology.** ``METPREP`` needs surface characteristics (albedo, Bowen ratio,
roughness by sector and month) that no NOAA record holds. Staged on its own, the runstream
carries Stage 1 and leaves ``METPREP`` as a commented template. It is written for real only
when the caller passes a :class:`MetPrep` naming a surface-characteristics file somebody
produced and can account for (:mod:`watermark.air.metbuild`). The ``.sfc`` / ``.pfl`` pair is
always the AERMET **binary's** output; this emitter stages that run, it does not stand in for it.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict

from watermark.air.connectors.igra import SoundingSeries
from watermark.air.connectors.isd import SurfaceCoverage, SurfaceSeries
from watermark.config import Settings
from watermark.logging import get_logger

log = get_logger(__name__)

# A state's civil zone, for states that keep ONE standard time statewide (AQ-05). A split state
# (Indiana, Kentucky, …) is deliberately absent: its sites pin ``SiteProfile.air_met_timezone``
# rather than inherit a guess. Keyed by the site's ``eia_state`` (the profile's state knob).
_STATE_TIMEZONES = {"OH": "America/New_York"}


class InsufficientMetCoverageError(ValueError):
    """The surface station-year recovers fewer hours than the regulatory floor in some quarter.

    A met set that cannot demonstrate ~90% quarterly recovery is one an opposing expert
    discards before reaching the chemistry, so the emitter refuses to stage it by default.
    Pass ``allow_incomplete=True`` (``--allow-incomplete``) to stage it anyway for a
    screening run; the shortfall is then written into the runstream header.
    """


class MetPrep(BaseModel):
    """What AERMET's Stage 2 (``METPREP``) is told, beyond the Stage-1 extracts.

    Every field is a modelling input a published concentration inherits, so none has a default
    that would let a run happen without somebody having stated it.
    """

    model_config = ConfigDict(extra="forbid")

    aersurf_file: str  # AERSURFACE's output: FREQ_SECT / SECTOR / SITE_CHAR, included verbatim
    nws_wind_height_m: float  # the ASOS anemometer's height (AERMET warns W71 if it disagrees)
    adj_ustar: bool  # METHOD STABLEBL ADJ_U* (regulatory since AERMET 16216)
    asos1min_file: str | None = None  # AERMINUTE's hourly winds, read on the SURFACE pathway
    thresh_1min_m_s: float | None = None  # winds below this in the 1-minute data are calm
    sfc_name: str
    pfl_name: str


class AermetInputs(BaseModel):
    """The staged AERMET input file set + the provenance/QA to run it."""

    model_config = ConfigDict(extra="forbid")

    site_label: str
    surface_station: str
    upperair_station: str
    year: int
    start_date: str | None  # YYYY-MM-DD
    end_date: str | None
    utc_offset: int  # AERMET GMT field: hours added to local standard time to obtain UTC
    utc_offset_basis: str  # where the offset came from: an explicit override, a zone, or solar
    surface_coverage_fraction: (
        float  # annual recovered-hour fraction (== surface_coverage.fraction)
    )
    surface_coverage: SurfaceCoverage
    coverage_override: bool  # True = staged below the floor under allow_incomplete
    n_soundings: int
    surface_path: str
    upperair_path: str
    runstream_path: str


def _date_range(times: list[str]) -> tuple[str | None, str | None]:
    dates = sorted({t[:10] for t in times})
    return (dates[0], dates[-1]) if dates else (None, None)


def _nominal_utc_offset(longitude: float | None) -> int:
    """Solar-nominal UTC offset (hours) from longitude — a last-resort fallback only.

    Civil zones do not follow 15° meridians: every Ohio site west of ~-82.5° comes out 6
    (Central) here while keeping EST (5). Use :func:`standard_utc_offset` on the station's zone.
    """
    return round(-longitude / 15.0) if longitude is not None else 0


def standard_utc_offset(timezone: str, year: int) -> int:
    """AERMET's GMT field for an IANA zone: hours added to local **standard** time to get UTC.

    Standard, not daylight: AERMET works in local standard time year-round, so the DST shift is
    removed. Raises ``ValueError`` for an unknown zone or a non-whole-hour offset (AERMET's GMT
    field is an integer).
    """
    try:
        zone = ZoneInfo(timezone)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError(f"unknown IANA time zone {timezone!r}") from exc
    probe = datetime(year, 1, 15, 12, tzinfo=zone)
    utcoff, dst = probe.utcoffset(), probe.dst()
    assert utcoff is not None and dst is not None  # a ZoneInfo-aware datetime always has both
    std_hours = (utcoff - dst).total_seconds() / 3600.0
    if std_hours != int(std_hours):
        raise ValueError(f"{timezone} standard offset {std_hours:g} h is not a whole hour")
    return -int(std_hours)


def met_timezone(settings: Settings) -> str | None:
    """The civil zone of the active site's met stations, or ``None`` if it can't be resolved.

    ``Settings.air_met_timezone`` (the ``SiteProfile`` knob, env/kwarg still win) first, then the
    site's state where the whole state keeps one standard time. A split state with no pinned
    zone resolves to ``None`` — the caller falls back to the solar value and says so.
    """
    if settings.air_met_timezone:
        return settings.air_met_timezone
    return _STATE_TIMEZONES.get(settings.eia_state)


class MetZoneUnknownError(ValueError):
    """The met stations were overridden away from the site's, so the site's zone no longer applies.

    The profile's ``air_met_timezone`` (or its state's zone) describes the site's representative
    stations. A run against other stations — say, a Central-time station for an Ohio site — must
    name its own zone or offset rather than silently inherit the site's.
    """


def resolve_met_timezone(
    settings: Settings,
    *,
    surface_station: str | None = None,
    upperair_station: str | None = None,
    timezone: str | None = None,
) -> str | None:
    """The zone for a staged run: explicit ``timezone``, else the site's — if its stations are used.

    Raises :class:`MetZoneUnknownError` when a station is overridden to one other than the site's
    and no ``timezone`` is given; the site's zone is only known to hold for the site's stations.
    """
    if timezone:
        return timezone
    overridden = [
        f"{kind} {given}"
        for kind, given, own in (
            ("surface", surface_station, settings.air_surface_station),
            ("upper-air", upperair_station, settings.air_upperair_station),
        )
        if given and given != own
    ]
    if overridden:
        raise MetZoneUnknownError(
            f"station override ({', '.join(overridden)}) is not the site's representative "
            "station, so the site's time zone may not apply — pass --timezone <IANA zone> or "
            "--utc-offset <hours> for these stations"
        )
    return met_timezone(settings)


def _resolve_offset(
    surface: SurfaceSeries, utc_offset: int | None, timezone: str | None
) -> tuple[int, str]:
    """(GMT offset, basis) — override > zone standard time > solar fallback (logged loudly)."""
    solar = _nominal_utc_offset(surface.longitude)
    if utc_offset is not None:
        return utc_offset, "explicit override"
    if timezone:
        offset = standard_utc_offset(timezone, surface.year)
        if offset != solar:
            log.info(
                "aermet.utc_offset.solar_disagrees",
                timezone=timezone,
                standard=offset,
                solar=solar,
                longitude=surface.longitude,
            )
        return offset, f"{timezone} standard time"
    log.warning(
        "aermet.utc_offset.solar_fallback",
        station=surface.station_id,
        longitude=surface.longitude,
        offset=solar,
    )
    return solar, "solar-nominal from longitude (no zone pinned) - VERIFY"


def _xdates(start: str | None, end: str | None) -> str:
    if start is None or end is None:
        return "**   XDATES  <set the extraction date range>"
    return f"   XDATES  {start.replace('-', '/')}  TO  {end.replace('-', '/')}"


def write_aermet_inputs(
    surface: SurfaceSeries,
    upperair: SoundingSeries,
    *,
    out_dir: Path,
    site_label: str,
    utc_offset: int | None = None,
    timezone: str | None = None,
    allow_incomplete: bool = False,
    upperair_elevation_m: float | None = None,
    metprep: MetPrep | None = None,
) -> AermetInputs:
    """Write the ISHD surface file, IGRA upper-air file, and the AERMET runstream.

    ``utc_offset`` is AERMET's GMT field (hours added to local standard time to get UTC). An
    explicit value wins; otherwise it is the **standard-time** offset of ``timezone`` (the
    stations' IANA zone — :func:`met_timezone` resolves the site's). Only with neither does it
    fall back to a solar-nominal value from longitude, which is wrong by an hour across most of
    Ohio (AQ-05) — logged as a warning and flagged VERIFY in the runstream.

    ``upperair_elevation_m`` is the radiosonde station's elevation, which AERMET 24142+ requires
    on the ``UPPERAIR LOCATION`` (it aborts without one; User's Guide §3.4.4.1). The IGRA data
    carry none, so the caller supplies it from the station list. Absent, it is logged and the
    runstream flags it VERIFY.

    Raises :class:`InsufficientMetCoverageError` — before writing anything — when any calendar
    quarter of the surface year recovers less than the floor, unless ``allow_incomplete``.
    """
    coverage = surface.coverage()
    short = coverage.short_quarters
    if short and not allow_incomplete:
        raise InsufficientMetCoverageError(
            f"surface station {surface.station_id} {surface.year} recovers "
            f"{_describe_short(coverage)}, below the {coverage.floor:.0%} per-quarter floor; "
            "choose a better-recovered station-year, or pass allow_incomplete=True "
            "(--allow-incomplete) to stage a screening run that records the shortfall"
        )
    aermet_upperair_id(upperair.station_id)  # refuse a non-WMO id before writing anything
    out_dir.mkdir(parents=True, exist_ok=True)
    offset, offset_basis = _resolve_offset(surface, utc_offset, timezone)

    sfc_path = out_dir / f"{surface.station_id}.ishd"
    ua_path = out_dir / f"{upperair.station_id}.igra"
    inp_path = out_dir / "aermet.inp"
    sfc_path.write_text(surface.raw_ishd, encoding="latin-1")
    ua_path.write_text(upperair.raw_igra, encoding="latin-1")

    start, end = _date_range([o.time for o in surface.observations])
    ua_start, ua_end = _date_range([s.date for s in upperair.soundings])
    runstream = _runstream(
        surface=surface,
        upperair=upperair,
        sfc_name=sfc_path.name,
        ua_name=ua_path.name,
        site_label=site_label,
        offset=offset,
        offset_basis=offset_basis,
        sfc_dates=(start, end),
        ua_dates=(ua_start, ua_end),
        coverage=coverage,
        upperair_elevation_m=upperair_elevation_m,
        metprep=metprep,
    )
    if upperair_elevation_m is None:
        log.warning("aermet.upperair_elevation_missing", station=upperair.station_id)
    inp_path.write_text(runstream, encoding="ascii")

    return AermetInputs(
        site_label=site_label,
        surface_station=surface.station_id,
        upperair_station=upperair.station_id,
        year=surface.year,
        start_date=start,
        end_date=end,
        utc_offset=offset,
        utc_offset_basis=offset_basis,
        surface_coverage_fraction=coverage.fraction,
        surface_coverage=coverage,
        coverage_override=bool(short),
        n_soundings=len(upperair.soundings),
        surface_path=str(sfc_path),
        upperair_path=str(ua_path),
        runstream_path=str(inp_path),
    )


def _describe_short(coverage: SurfaceCoverage) -> str:
    return ", ".join(
        f"Q{q.quarter} {q.covered_hours}/{q.hours} h ({q.fraction:.1%})"
        for q in coverage.short_quarters
    )


def _coverage_lines(coverage: SurfaceCoverage) -> list[str]:
    quarters = "  ".join(f"Q{q.quarter} {q.fraction:.1%}" for q in coverage.quarters)
    lines = [
        f"** Surface recovery: {coverage.covered_hours}/{coverage.hours} h "
        f"({coverage.fraction:.1%})  {quarters}"
    ]
    if not coverage.meets_floor:
        lines.append(
            f"** WARNING: BELOW the {coverage.floor:.0%} per-quarter recovery floor "
            f"({_describe_short(coverage)}) - staged under --allow-incomplete; SCREENING ONLY,"
            " not a regulatory met set."
        )
    return lines


def aermet_surface_id(surface: SurfaceSeries) -> str:
    """AERMET's surface ``site_id``: the five-digit WBAN (User's Guide §3.3.4: "five-to-eight-
    character", numeric so it matches AERMOD's ``SURFDATA``) — never the 12-char USAF-WBAN key."""
    return surface.wban


def aermet_upperair_id(igra_id: str) -> str:
    """AERMET's upper-air ``site_id``: the WMO index of a WMO-network IGRA station (``??M`` +
    zero-padded WMO number). IGRA lists no WBAN, so AERMET may warn W30/W41 (non-fatal)."""
    if len(igra_id) == 11 and igra_id[2] == "M":
        return igra_id[-5:]
    raise ValueError(f"{igra_id!r} is not a WMO-network IGRA id; it has no numeric AERMET id")


def _latlon(lat: float | None, lon: float | None) -> str:
    # AERMET reads hemispheres from N/S/E/W suffixes and "cannot use, nor does it recognize, '+'
    # or '-'" (User's Guide §3.3.4) — so both values are positive with a suffix.
    lat_s = f"{abs(lat):.4f}{'N' if lat >= 0 else 'S'}" if lat is not None else "<lat>"
    lon_s = f"{abs(lon):.4f}{'E' if lon >= 0 else 'W'}" if lon is not None else "<lon>"
    return f"{lat_s}  {lon_s}"


def _loc(sid: str, lat: float | None, lon: float | None, offset: int, elev: float | None) -> str:
    # LOCATION  site_id  lat  long  [tadjust]  [elevation] — tadjust is positive west of
    # Greenwich; elevation needs tadjust before it, which is always written here.
    tail = f"  {elev:.1f}" if elev is not None else ""
    return f"   LOCATION  {sid}  {_latlon(lat, lon)}  {offset}{tail}"


def _runstream(
    *,
    surface: SurfaceSeries,
    upperair: SoundingSeries,
    sfc_name: str,
    ua_name: str,
    site_label: str,
    offset: int,
    offset_basis: str,
    sfc_dates: tuple[str | None, str | None],
    ua_dates: tuple[str | None, str | None],
    coverage: SurfaceCoverage,
    upperair_elevation_m: float | None = None,
    metprep: MetPrep | None = None,
) -> str:
    """Assemble the two-stage AERMET control file; ``METPREP`` is live only with ``metprep``."""
    # AERMET matches the 1-minute file to the SURFACE station by comparing the two ids as TEXT,
    # and AERMINUTE prints the WBAN as a bare integer. A five-digit id with a leading zero
    # (KAOH 04850) therefore never matches: AERMET warns W40, then W56, and silently processes
    # no 1-minute winds. The id is written without the zero whenever a 1-minute file is named.
    # AERMOD and the ISHD check both compare station ids as integers, so nothing else changes.
    asos1min = metprep.asos1min_file if metprep else None
    sfc_id = aermet_surface_id(surface)
    if asos1min:
        sfc_id = sfc_id.lstrip("0") or "0"
    ua_elev_note = (
        []
        if upperair_elevation_m is not None
        else ["** VERIFY: upper-air station elevation unknown - AERMET 24142+ aborts without it."]
    )
    lines = [
        "** AERMET control file - generated by `watermark aermet` (#1179)",
        f"** Site: {site_label}   Year: {surface.year}",
        f"** Surface (ISHD): {surface.station_id}   Upper air (IGRA): {upperair.station_id}",
        *_coverage_lines(coverage),
        "** LOCATION is  site_id  lat  long  tadjust  [elev]: numeric WBAN/WMO ids, positive",
        "** coordinates with N/S/E/W suffixes (User's Guide 3.3.4). tadjust = hours added to",
        "** local standard time to obtain UTC.",
        *ua_elev_note,
        f"** GMT offset {offset}: {offset_basis}.",
        "**",
        "JOB",
        "   REPORT    aermet_report.txt",
        "   MESSAGES  aermet_messages.txt",
        "",
        "UPPERAIR",
        f"   DATA      {ua_name}  IGRA",
        "   EXTRACT   upperair.extract",
        "   QAOUT     upperair.qaout",
        _xdates(*ua_dates),
        _loc(
            aermet_upperair_id(upperair.station_id),
            upperair.latitude,
            upperair.longitude,
            offset,
            upperair_elevation_m,
        ),
        "",
        "SURFACE",
        f"   DATA      {sfc_name}  ISHD",
        "   EXTRACT   surface.extract",
        "   QAOUT     surface.qaout",
        _xdates(*sfc_dates),
        _loc(
            sfc_id,
            surface.latitude,
            surface.longitude,
            offset,
            surface.elevation_m,
        ),
        *([f"   ASOS1MIN  {asos1min}"] if asos1min else []),
        "",
        *(_metprep_lines(metprep, sfc_dates) if metprep else _metprep_template(site_label)),
        "",
    ]
    return "\n".join(lines)


def _metprep_lines(metprep: MetPrep, dates: tuple[str | None, str | None]) -> list[str]:
    """Stage 2. NWS data only, so ``REFLEVEL SUBNWS`` is required (AERMET E87 without it)."""
    lines = [
        "METPREP",
        _xdates(*dates),
        "   METHOD    REFLEVEL  SUBNWS",
        "   METHOD    WIND_DIR  RANDOM",
        f"   NWS_HGT   WIND  {metprep.nws_wind_height_m:.2f}",
    ]
    if metprep.adj_ustar:
        lines.append("   METHOD    STABLEBL  ADJ_U*")
    if metprep.asos1min_file and metprep.thresh_1min_m_s is not None:
        lines.append(f"   THRESH_1MIN  {metprep.thresh_1min_m_s:g}")
    lines += [
        f"   AERSURF   {metprep.aersurf_file}",
        f"   OUTPUT    {metprep.sfc_name}",
        f"   PROFILE   {metprep.pfl_name}",
    ]
    return lines


def _metprep_template(site_label: str) -> list[str]:
    return [
        "** ---------------------------------------------------------------------------",
        "** METPREP (SFC/PFL generation) needs surface characteristics - albedo, Bowen",
        "** ratio and roughness by sector and month for the land around the met tower.",
        "** No NOAA record holds them and they are NOT emitted here: that would be",
        "** fabricating meteorology. `watermark air met` writes this stage from an",
        "** AERSURFACE run it can account for. Template:",
        "** METPREP",
        "**    XDATES     <as SURFACE>",
        "**    METHOD     REFLEVEL  SUBNWS",
        "**    NWS_HGT    WIND  <anemometer height, m>",
        "**    AERSURF    <AERSURFACE output: FREQ_SECT / SECTOR / SITE_CHAR>",
        "**    OUTPUT     " + f"{site_label}.sfc",
        "**    PROFILE    " + f"{site_label}.pfl",
    ]
