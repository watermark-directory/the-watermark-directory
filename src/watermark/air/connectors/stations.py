"""NOAA station registers — where AERMET's surface and upper-air stations come from (AQ-16).

Two public lists, parsed into typed rows and cached through :mod:`._cache` (so offline runs
replay committed fixtures):

* ``{isd_base_url}/isd-history.csv`` — the ISD station history: USAF/WBAN ids, ICAO call sign,
  position, elevation and the period of record. Only US stations carrying a real WBAN are kept:
  AERMET identifies a surface station by its five-digit WBAN (User's Guide §3.3.4), so a
  ``99999`` station cannot be named in a runstream.
* ``{igra_base_url}/doc/igra2-station-list.txt`` — the IGRA v2 station list, fixed-width per the
  IGRA v2 readme (ID 1-11, LAT 13-20, LON 22-30, ELEV 32-37, STATE 39-40, NAME 42-71, FSTYEAR
  73-76, LSTYEAR 78-81). Only WMO-network (``??M``) stations are kept: their last five digits are
  the WMO index AERMET's upper-air ``LOCATION`` can carry. IGRA lists no WBAN, so that is the
  closest numeric id a runstream can give (AERMET may answer with W30/W41 — non-fatal).

Registers, not observations: a row says a station *exists* over a period, not that a given year
is complete. Selection (:mod:`watermark.air.met_stations`) checks recovery against the year.
"""

from __future__ import annotations

import csv
import io

import httpx
from pydantic import BaseModel, ConfigDict

from watermark.air.connectors._cache import cached_get
from watermark.config import Settings, get_settings

_ISD_CONNECTOR = "isd-history"
_IGRA_CONNECTOR = "igra-stations"


class IsdStation(BaseModel):
    """One ISD station-history row (a US station with a real WBAN)."""

    model_config = ConfigDict(extra="forbid")

    usaf: str
    wban: str
    name: str
    state: str
    icao: str
    latitude: float
    longitude: float
    elevation_m: float | None
    begin: str  # YYYYMMDD
    end: str  # YYYYMMDD

    @property
    def station_id(self) -> str:
        return f"{self.usaf}-{self.wban}"

    def active_through(self, year: int) -> bool:
        """The period of record spans the whole calendar year."""
        return self.begin <= f"{year}0101" and self.end >= f"{year}1231"


class IgraStation(BaseModel):
    """One IGRA v2 station-list row (a WMO-network station)."""

    model_config = ConfigDict(extra="forbid")

    station_id: str  # e.g. "USM00072426"
    latitude: float
    longitude: float
    elevation_m: float
    state: str
    name: str
    first_year: int
    last_year: int

    @property
    def wmo(self) -> str:
        """The WMO index — the last five digits of a WMO-network IGRA id."""
        return self.station_id[-5:]

    def active_in(self, year: int) -> bool:
        return self.first_year <= year <= self.last_year


def _float(text: str) -> float | None:
    text = text.strip()
    return float(text) if text else None


def parse_isd_history(text: str) -> list[IsdStation]:
    """US stations with a real WBAN and a position, from ``isd-history.csv``."""
    out: list[IsdStation] = []
    for row in csv.DictReader(io.StringIO(text)):
        lat, lon = _float(row["LAT"]), _float(row["LON"])
        if row["CTRY"] != "US" or row["WBAN"] == "99999" or lat is None or lon is None:
            continue
        out.append(
            IsdStation(
                usaf=row["USAF"],
                wban=row["WBAN"],
                name=row["STATION NAME"].strip(),
                state=row["STATE"].strip(),
                icao=row["ICAO"].strip(),
                latitude=lat,
                longitude=lon,
                elevation_m=_float(row["ELEV(M)"]),
                begin=row["BEGIN"],
                end=row["END"],
            )
        )
    return out


def parse_igra_station_list(text: str) -> list[IgraStation]:
    """WMO-network stations with a position, from ``igra2-station-list.txt`` (fixed width)."""
    out: list[IgraStation] = []
    for line in text.splitlines():
        sid = line[0:11]
        if len(sid) != 11 or sid[2] != "M":
            continue
        try:
            lat, lon, elev = float(line[12:20]), float(line[21:30]), float(line[31:37])
            first, last = int(line[72:76]), int(line[77:81])
        except ValueError:  # the list carries a few rows with no position
            continue
        out.append(
            IgraStation(
                station_id=sid,
                latitude=lat,
                longitude=lon,
                elevation_m=elev,
                state=line[38:40].strip(),
                name=line[41:71].strip(),
                first_year=first,
                last_year=last,
            )
        )
    return out


def isd_history_url(settings: Settings) -> str:
    return f"{settings.isd_base_url}/isd-history.csv"


def igra_station_list_url(settings: Settings) -> str:
    return f"{settings.igra_base_url}/doc/igra2-station-list.txt"


def _get_text(url: str, settings: Settings) -> str:
    resp = httpx.get(url, timeout=settings.air_request_timeout_s, follow_redirects=True)
    resp.raise_for_status()
    return resp.text


def fetch_isd_history(settings: Settings | None = None) -> list[IsdStation]:
    """The ISD station history (US, real WBAN), cached; offline replays the committed fixture."""
    settings = settings or get_settings()
    url = isd_history_url(settings)
    rows = cached_get(
        _ISD_CONNECTOR,
        {"url": url},
        lambda: [s.model_dump() for s in parse_isd_history(_get_text(url, settings))],
        settings=settings,
    )
    return [IsdStation.model_validate(r) for r in rows]


def fetch_igra_stations(settings: Settings | None = None) -> list[IgraStation]:
    """The IGRA v2 station list (WMO network), cached; offline replays the committed fixture."""
    settings = settings or get_settings()
    url = igra_station_list_url(settings)
    rows = cached_get(
        _IGRA_CONNECTOR,
        {"url": url},
        lambda: [s.model_dump() for s in parse_igra_station_list(_get_text(url, settings))],
        settings=settings,
    )
    return [IgraStation.model_validate(r) for r in rows]


def igra_station(station_id: str, settings: Settings | None = None) -> IgraStation | None:
    """The IGRA list row for ``station_id``, or ``None`` if the list does not carry it."""
    return next((s for s in fetch_igra_stations(settings) if s.station_id == station_id), None)
