"""Hourly point emissions for illustrative testing and utility interruptions."""

import math
import re
from calendar import monthrange
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
from typing import TypeAlias

from pydantic import BaseModel, ConfigDict

from watermark.air.aermod.model import LB_PER_HR_TO_G_PER_S
from watermark.air.aermod.runs import met_dir, sha256_bytes
from watermark.air.aermod.screening import ScreeningDeck
from watermark.air.emissions import load_emission_factors
from watermark.config import Settings
from watermark.sites import active_profile

Schedule: TypeAlias = str


class OutageWeather(BaseModel):
    """AERMET surface observations over one noon-to-06:00 window in standard time."""

    model_config = ConfigDict(extra="forbid")
    day: str
    season: str
    mean_speed_ms: float
    mean_from_deg: float
    direction_consistency: float
    hourly: list[tuple[float, float]]


def outage_weather(surface: Path, day: str) -> OutageWeather:
    start = datetime.fromisoformat(day).replace(hour=12)
    expected = [start + timedelta(hours=h) for h in range(18)]
    rows: list[tuple[float, float]] = []
    # AERMET .sfc, fields 16 and 17. Preserve the original hour order.
    with surface.open() as file:
        next(file)
        for line in file:
            parts = line.split()
            year, month, date = map(int, parts[:3])
            hour = datetime(year, month, date, int(parts[4]) - 1)
            if hour in expected:
                if len(rows) >= 18 or hour != expected[len(rows)]:
                    raise ValueError("Duplicate or unordered outage weather")
                speed, bearing = map(float, parts[15:17])
                if not (0 < speed < 999 and 0 <= bearing <= 360):
                    raise ValueError("Invalid or calm outage weather")
                rows.append((speed, bearing))
    if len(rows) != 18:
        raise ValueError("Incomplete outage weather")
    # Circular mean, one vote per hour. Resultant length near zero means shifting winds.
    east = sum(math.sin(math.radians(d)) for _, d in rows)
    north = sum(math.cos(math.radians(d)) for _, d in rows)
    return OutageWeather(
        day=day,
        season=("Winter", "Spring", "Summer", "Fall")[start.month % 12 // 3],
        mean_speed_ms=round(sum(v for v, _ in rows) / 18, 2),
        mean_from_deg=round(math.degrees(math.atan2(east, north)) % 360, 1) % 360,
        direction_consistency=round(math.hypot(east, north) / 18, 3),
        hourly=rows,
    )


def weather_for(
    settings: Settings, deck: ScreeningDeck, schedule: Schedule
) -> OutageWeather | None:
    day = schedule_dates(settings)[schedule]
    surface = met_dir(settings) / deck.surface_file
    return outage_weather(surface, day) if day and surface.is_file() else None


def schedule_dates(settings: Settings) -> dict[Schedule, str | None]:
    dates = active_profile(settings).air_outage_dates
    return {
        "testing": None,
        **{("outage" if i == 0 else "outage-" + day): day for i, day in enumerate(dates)},
        **{"event-" + day: day for day in dates},
    }


HOURLY = "hourly.dat"


def schedule_root(settings: Settings, schedule: Schedule, halls: int, homes: bool) -> Path:
    root = settings.air_runs_dir or settings.data_dir / "scenarios"
    return (
        root
        / "air-schedules"
        / schedule
        / ("homes" if homes else "grid")
        / (f"{halls}-hall" if halls else "uniform")
    )


def calendar_slots(
    year: int, units: int, schedule: Schedule, *, day: str | None = None
) -> dict[datetime, int]:
    """Hour starts in local standard time. -1 means a fleet-wide power interruption."""
    slots: dict[datetime, int] = {}
    for month in range(1, 13):
        weekdays = [
            datetime(year, month, d)
            for d in range(1, monthrange(year, month)[1] + 1)
            if datetime(year, month, d).weekday() < 5
        ]
        for i in range(units):
            slots[weekdays[i // 8] + timedelta(hours=8 + i % 8)] = i
    if schedule != "testing":
        if not day:
            raise ValueError("Missing outage date")
        noon = datetime.fromisoformat(day).replace(hour=12)
        if noon.year != year or noon.weekday() != 5:
            raise ValueError("Outage must start on a Saturday in the modeled year")
        for h in range(18):
            start = noon + timedelta(hours=h)
            if start in slots:
                raise ValueError("Outage overlaps scheduled testing")
            slots[start] = -1
    return slots


def event_deck(deck: ScreeningDeck, day: str) -> ScreeningDeck:
    """First-high only over 18 hours of constant load, no tests or annual statistic."""
    start = datetime.fromisoformat(day)
    if not deck.met_stations or start.year != deck.met_stations.year or start.weekday() != 5:
        raise ValueError("Expected an outage Saturday in the met year")
    end = start + timedelta(days=1)
    # AERMOD uses hours ending 1..24, inclusive. H1H requests the actual hourly
    # high without the NO2 full-calendar-year daily-maximum procedure.
    dates = (
        f"ME STARTEND  {start.year} {start.month} {start.day} 13 {end.year} {end.month} {end.day} 6"
    )
    text = re.sub(r"CO AVERTIME .*", "CO AVERTIME  1", deck.inp_text)
    text = text.replace("CO POLLUTID  NO2\n", "CO POLLUTID  NO2 H1H\n")
    text = text.replace("ME FINISHED", dates + "\nME FINISHED").split("OU STARTING")[0]
    text += (
        "OU STARTING\nOU RECTABLE  ALLAVE  1ST\nOU PLOTFILE  1 ALL 1ST  event.plt\nOU FINISHED\n"
    )
    return replace(
        deck, inp_text=text, plotfiles={"EVENT": "event.plt"}, ranks={"EVENT": 1}, years_averaged={}
    )


def scheduled_deck(
    settings: Settings, base: ScreeningDeck, deck: ScreeningDeck, schedule: Schedule
) -> tuple[ScreeningDeck, bytes]:
    """Bind the exact HOUREMIS file to the committed deck, including idle hours."""
    if (
        not base.met_stations
        or len(base.auxiliary_ids) != 1
        or schedule not in schedule_dates(settings)
    ):
        raise ValueError("Expected one met year and a single separately rated hub")
    day = schedule_dates(settings)[schedule]
    if schedule.startswith("event-"):
        if day is None:
            raise ValueError("Missing event date")
        return event_deck(deck, day), b""
    pol = base.sources[0].pollutant
    factors = load_emission_factors(basis="permit", load_regime="idle", settings=settings)
    factor = factors.factor(pol) if factors else None
    if not factor:
        raise ValueError("Missing low-load rate")
    low = factor.per_engine_hour.value * LB_PER_HR_TO_G_PER_S
    year = base.met_stations.year
    slots = calendar_slots(year, len(base.sources), schedule, day=day)
    # Keep identical unit IDs on identical hours across build-outs, including the hub.
    positions = {s.src_id: i for i, s in enumerate(base.sources)}
    indices = [positions[s.src_id] for s in deck.sources]
    records = []
    for s in deck.sources:
        high = s.emission_g_s.value
        test = high if s.src_id in base.auxiliary_ids else low
        stack = s.stack
        records.append(
            tuple(
                f"{s.src_id} {q:g} {stack.exit_temp_k.value:g} {stack.exit_velocity_ms.value:g}\n".encode()
                for q in (0.0, test, high)
            )
        )
    data = bytearray()
    hour = datetime(year, 1, 1)
    while hour.year == year:
        prefix = f"SO HOUREMIS {year} {hour.month} {hour.day} {hour.hour + 1} ".encode()
        active = slots.get(hour)
        lines = [row[0] for row in records]
        if active == -1:
            lines = [row[2] for row in records]
        elif active is not None and active in indices:
            i = indices.index(active)
            lines[i] = records[i][1]
        data.extend(prefix)
        data.extend(prefix.join(lines))
        hour += timedelta(hours=1)
    hourly = bytes(data)
    cards = f"** {schedule} HOUREMIS SHA256 {sha256_bytes(hourly)}\n"
    cards += "".join(f"SO HOUREMIS {HOURLY} {s.src_id}\n" for s in deck.sources)
    text = deck.inp_text.replace("SO SRCGROUP", cards + "SO SRCGROUP")
    text = text.replace("OU FINISHED", "OU PLOTFILE  1 ALL 1ST  peak.plt\nOU FINISHED")
    return replace(
        deck,
        inp_text=text,
        plotfiles={**deck.plotfiles, "1MAX": "peak.plt"},
        ranks={**deck.ranks, "1MAX": 1},
    ), hourly
