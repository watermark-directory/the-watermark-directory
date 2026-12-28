"""Which AERMET stations a site's air model uses, and why (AQ-16, #2111).

The ``air_surface_station`` / ``air_upperair_station`` profile knobs were a documented seam that no
profile set, so ``watermark air aermet`` failed for every site. This module derives the stations
mechanically from the facility anchor (:func:`watermark.air.domain.air_domain_center`) and writes
the derivation as a committed record, ``data/reference/air/<site>/met-stations.yaml``, which the
profile values cite and a test holds them to.

* **Surface** — the nearest US ISD station with a real WBAN whose period of record spans the met
  year **and** whose hourly recovery for that year meets AERMET's per-quarter floor
  (:meth:`watermark.air.connectors.isd.SurfaceSeries.coverage`). Nearer stations that fail the
  floor are recorded as passed over, with the reason. The station elevation is the one the **ISD
  record itself** reports — AERMET checks a user-entered elevation against the data file (W43),
  and the station history disagrees with it by several metres (KAOH: 293 m listed, 297 m in data).
* **Upper air** — the nearest WMO-network IGRA station active in the met year with at least one
  sounding that year. Its elevation comes from the IGRA list (AERMET 24142 requires it).

Tagging: the picks are ``derived`` (a deterministic rule over NOAA registers); whether the nearest
station is **representative** of the facility — the question EPA's met guidance actually asks — is
``[open]`` and stays so until someone compares land use and exposure.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from pathlib import Path

import httpx
import yaml
from pydantic import BaseModel, ConfigDict

from watermark.air.connectors import igra, isd
from watermark.air.connectors.stations import (
    IgraStation,
    IsdStation,
    fetch_igra_stations,
    fetch_isd_history,
    igra_station_list_url,
    isd_history_url,
)
from watermark.air.domain import AirDomainCenter, air_domain_center
from watermark.config import Settings, get_settings
from watermark.logging import get_logger
from watermark.yamlio import safe_load

log = get_logger(__name__)

RECORD_RELDIR = Path("reference/air")
RECORD_NAME = "met-stations.yaml"
_EARTH_RADIUS_KM = 6371.0088


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * _EARTH_RADIUS_KM * math.asin(math.sqrt(a))


class SurfaceStationPick(BaseModel):
    model_config = ConfigDict(extra="forbid")

    station_id: str  # USAF-WBAN — the ISD connector's key
    wban: str  # what AERMET's SURFACE LOCATION and AERMOD's SURFDATA carry
    icao: str
    name: str
    latitude: float
    longitude: float
    elevation_m: float  # from the ISD record for the met year (AERMET W43 checks it)
    distance_km: float
    coverage_fraction: float


class UpperAirStationPick(BaseModel):
    model_config = ConfigDict(extra="forbid")

    station_id: str  # IGRA id — the IGRA connector's key
    wmo: str  # what AERMET's UPPERAIR LOCATION and AERMOD's UAIRDATA carry
    name: str
    latitude: float
    longitude: float
    elevation_m: float  # from the IGRA station list
    distance_km: float
    n_soundings: int


class PassedOver(BaseModel):
    model_config = ConfigDict(extra="forbid")

    station_id: str
    distance_km: float
    reason: str


class MetStationRecord(BaseModel):
    """The committed derivation of a site's AERMET stations."""

    model_config = ConfigDict(extra="forbid")

    site: str
    year: int
    anchor: AirDomainCenter
    surface: SurfaceStationPick
    upperair: UpperAirStationPick
    passed_over: list[PassedOver]
    method: str
    sources: list[str]
    tags: dict[str, str]


def _surface_candidates(
    stations: list[IsdStation], lat: float, lon: float, year: int
) -> list[tuple[float, IsdStation]]:
    ranked = [
        (haversine_km(lat, lon, s.latitude, s.longitude), s)
        for s in stations
        if s.active_through(year)
    ]
    return sorted(ranked, key=lambda t: (t[0], t[1].station_id))


def _upperair_candidates(
    stations: list[IgraStation], lat: float, lon: float, year: int
) -> list[tuple[float, IgraStation]]:
    ranked = [
        (haversine_km(lat, lon, s.latitude, s.longitude), s) for s in stations if s.active_in(year)
    ]
    return sorted(ranked, key=lambda t: (t[0], t[1].station_id))


def _confirmed_absent(exc: httpx.HTTPStatusError) -> bool:
    """Only a 404 says the station has no file. A timeout, a 5xx or an offline fixture miss says
    nothing about the station, so it propagates — a selection that skipped past it would commit
    a farther station as "the nearest qualifying" one without ever evaluating the nearer."""
    return exc.response.status_code == 404


SurfaceFetch = Callable[[str, int], "isd.SurfaceSeries"]
UpperAirFetch = Callable[[str, int], "igra.SoundingSeries"]


def select_met_stations(
    *,
    year: int | None = None,
    max_candidates: int = 5,
    settings: Settings | None = None,
    fetch_surface: SurfaceFetch | None = None,
    fetch_upperair: UpperAirFetch | None = None,
) -> MetStationRecord:
    """Derive the active site's surface + upper-air stations for ``year`` (default the met year).

    Tries up to ``max_candidates`` stations of each kind, nearest first; raises ``LookupError``
    when none qualifies, naming what was tried. A station is passed over only for a measured
    shortfall or a confirmed (HTTP 404) absence; any other fetch failure propagates. ``fetch_surface`` / ``fetch_upperair`` default to
    the ISD / IGRA connectors (injectable for tests).
    """
    settings = settings or get_settings()
    year = settings.air_met_year if year is None else year
    anchor = air_domain_center(settings)

    def _sfc(sid: str, y: int) -> isd.SurfaceSeries:
        return isd.fetch_surface(station=sid, year=y, settings=settings)

    def _ua(sid: str, y: int) -> igra.SoundingSeries:
        return igra.fetch_upperair(station=sid, year=y, settings=settings)

    get_sfc = fetch_surface or _sfc
    get_ua = fetch_upperair or _ua

    passed: list[PassedOver] = []
    surface: SurfaceStationPick | None = None
    for dist, st in _surface_candidates(fetch_isd_history(settings), anchor.lat, anchor.lon, year)[
        :max_candidates
    ]:
        try:
            series = get_sfc(st.station_id, year)
        except httpx.HTTPStatusError as exc:
            if not _confirmed_absent(exc):
                raise  # a 5xx is not evidence about the station: keep the committed record
            passed.append(
                PassedOver(
                    station_id=st.station_id,
                    distance_km=round(dist, 1),
                    reason=f"no {year} ISD record (HTTP 404)",
                )
            )
            continue
        cov = series.coverage()
        elev = series.elevation_m if series.elevation_m is not None else st.elevation_m
        if not cov.meets_floor or elev is None:
            why = (
                f"{year} recovery {cov.fraction:.1%} is below the per-quarter floor"
                if not cov.meets_floor
                else "no station elevation"
            )
            passed.append(
                PassedOver(station_id=st.station_id, distance_km=round(dist, 1), reason=why)
            )
            continue
        surface = SurfaceStationPick(
            station_id=st.station_id,
            wban=st.wban,
            icao=st.icao,
            name=st.name,
            latitude=st.latitude,
            longitude=st.longitude,
            elevation_m=elev,
            distance_km=round(dist, 1),
            coverage_fraction=round(cov.fraction, 4),
        )
        break
    if surface is None:
        raise LookupError(
            f"no ISD surface station within the {max_candidates} nearest meets the {year} "
            f"recovery floor: {[p.station_id for p in passed]}"
        )

    upperair: UpperAirStationPick | None = None
    for dist, ua in _upperair_candidates(
        fetch_igra_stations(settings), anchor.lat, anchor.lon, year
    )[:max_candidates]:
        try:
            n = len(get_ua(ua.station_id, year).soundings)
        except httpx.HTTPStatusError as exc:
            if not _confirmed_absent(exc):
                raise
            passed.append(
                PassedOver(
                    station_id=ua.station_id,
                    distance_km=round(dist, 1),
                    reason="no IGRA record (HTTP 404)",
                )
            )
            continue
        if n == 0:
            passed.append(
                PassedOver(
                    station_id=ua.station_id,
                    distance_km=round(dist, 1),
                    reason=f"no {year} soundings",
                )
            )
            continue
        upperair = UpperAirStationPick(
            station_id=ua.station_id,
            wmo=ua.wmo,
            name=ua.name,
            latitude=ua.latitude,
            longitude=ua.longitude,
            elevation_m=ua.elevation_m,
            distance_km=round(dist, 1),
            n_soundings=n,
        )
        break
    if upperair is None:
        raise LookupError(f"no IGRA station within the {max_candidates} nearest has {year} data")

    return MetStationRecord(
        site=settings.site,
        year=year,
        anchor=anchor,
        surface=surface,
        upperair=upperair,
        passed_over=passed,
        method=(
            "nearest to the facility anchor, great-circle: surface = US ISD station with a WBAN, "
            f"period of record spanning {year}, and {year} hourly recovery meeting AERMET's "
            "per-quarter floor; upper air = WMO-network IGRA station active in "
            f"{year} with soundings that year"
        ),
        sources=[
            isd_history_url(settings),
            igra_station_list_url(settings),
            f"{settings.isd_base_url}/{year}/",
            f"{settings.igra_base_url}/access/data-por/",
        ],
        tags={
            "stations": "[derived]",
            "elevations": "[reference]",
            "representativeness": "[open]",
        },
    )


class _RecordDumper(yaml.SafeDumper):
    """Quotes digit-only strings: a WBAN like ``04850`` must not read back as the integer 4850
    in a YAML 1.2 parser (PyYAML happens to keep it a string; the web tier's parser would not)."""


def _str_presenter(dumper: yaml.SafeDumper, value: str) -> yaml.ScalarNode:
    style = "'" if value.isdigit() else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style=style)


_RecordDumper.add_representer(str, _str_presenter)


def record_path(site: str, settings: Settings) -> Path:
    return settings.data_dir / RECORD_RELDIR / site / RECORD_NAME


def write_met_station_record(record: MetStationRecord, settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    path = record_path(record.site, settings)
    path.parent.mkdir(parents=True, exist_ok=True)
    header = (
        f"# AERMET stations for {record.site} — generated by `watermark --site {record.site} "
        "air stations`.\n# Regenerate; never hand-edit. Station representativeness is [open].\n"
    )
    body = yaml.dump(
        record.model_dump(mode="json"), Dumper=_RecordDumper, sort_keys=False, allow_unicode=True
    )
    path.write_text(header + body, encoding="utf-8")
    return path


def load_met_station_record(settings: Settings | None = None) -> MetStationRecord | None:
    """The active site's committed station record, or ``None`` if none is committed."""
    settings = settings or get_settings()
    path = record_path(settings.site, settings)
    if not path.is_file():
        return None
    return MetStationRecord.model_validate(safe_load(path.read_text(encoding="utf-8")))
