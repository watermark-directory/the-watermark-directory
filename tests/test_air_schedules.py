"""Hour-ending records, matched unit IDs, and actual scheduled AERMOD artifacts."""

from collections import Counter
from datetime import datetime
from io import BytesIO
from pathlib import Path

import pytest

from watermark.air.aermod.layouts import hall_scenarios
from watermark.air.aermod.model import LB_PER_HR_TO_G_PER_S
from watermark.air.aermod.runs import published_deck, sha256_bytes
from watermark.air.aermod.schedules import calendar_slots, scheduled_deck
from watermark.config import Settings
from watermark.site.export import _dispersion_field

DATA = Path(__file__).resolve().parents[1] / "data"


def test_matched_slots() -> None:
    tests = calendar_slots(2023, 115, "testing")
    outage = calendar_slots(2023, 115, "outage", day="2023-07-01")
    assert all(d.weekday() < 5 and 8 <= d.hour < 16 for d in tests)
    assert Counter((d.month, i) for d, i in tests.items()) == {
        (m, i): 1 for m in range(1, 13) for i in range(115)
    }
    assert {d: i for d, i in outage.items() if i != -1} == tests
    hours = sorted(outage.keys() - tests.keys())
    assert len(hours) == 18
    assert (hours[0], hours[-1]) == (datetime(2023, 7, 1, 12), datetime(2023, 7, 2, 5))


@pytest.mark.parametrize(
    ("pol", "low", "high", "hub"), [("NOx", 12.15, 75.78, 13.71), ("CO", 7.08, 17.62, 7.72)]
)
def test_hourly_deck(pol: str, low: float, high: float, hub: float) -> None:
    settings = Settings(site="lima", data_dir=DATA)
    base = published_deck(pol, settings)
    assert base
    variant = hall_scenarios(settings)[0].deck(base)
    deck, data = scheduled_deck(settings, base, variant, "outage")
    assert sha256_bytes(data) in deck.inp_text
    assert deck.inp_text.count("SO HOUREMIS") == 39
    assert deck.ranks["1MAX"] == 1
    count = Counter()
    for row in BytesIO(data):
        _, _, _, month, day, _hour, unit, rate, _, _ = row.split()
        if float(rate):
            event = month == b"7" and day in (b"1", b"2")
            expected = hub if unit == b"P115" else high if event else low
            assert float(rate) == pytest.approx(expected * LB_PER_HR_TO_G_PER_S, rel=5e-6)
            count[unit, event] += 1
    assert data.count(b"\n") == 8760 * 39
    assert b"2023 1 2 9 P001 0 " not in data and b"2023 1 2 9 P001 " in data
    assert b"2023 1 20 11 P115 0 " not in data and b"2023 1 20 11 P115 " in data
    assert count == {
        (s.src_id.encode(), event): 18 if event else 12
        for s in variant.sources
        for event in (False, True)
    }


def test_scheduled_publication() -> None:
    fields = _dispersion_field(Settings(site="lima", data_dir=DATA))
    assert fields
    for field in fields:
        for item in field.schedules:
            for case in [item, *item.layouts]:
                event = item.schedule.startswith("event-")
                peak = next(
                    p for p in case.periods if p.averaging_period == ("EVENT" if event else "1MAX")
                )
                assert peak.naaqs_ug_m3 is None
                assert bool(peak.values) == bool(case.run and case.run.state == "current")
                if case.residential_run and case.residential_run.state == "current":
                    if item.schedule.startswith("event-"):
                        assert case.residential_run.load_regime == "load"
                    else:
                        assert case.residential_run.load_regime == "hourly"
                    assert peak.residential_values and field.residential
                    assert len(peak.residential_values) == len(field.residential.points)
                    if event:
                        continue
                    one = next(p for p in case.periods if p.averaging_period == "1")
                    assert one.residential_values
                    assert all(
                        a >= b
                        for a, b in zip(
                            peak.residential_values, one.residential_values, strict=True
                        )
                    )
                else:
                    assert not peak.residential_values


def test_weather_windows_and_event_decks() -> None:
    from watermark.air.aermod.schedules import schedule_dates, weather_for

    settings = Settings(site="lima", data_dir=DATA)
    base = published_deck("NOx", settings)
    assert base
    seasons = Counter()
    for schedule, day in schedule_dates(settings).items():
        if not schedule.startswith("event-"):
            continue
        weather = weather_for(settings, base, schedule)
        assert weather and weather.day == day
        seasons[weather.season] += 1
        assert len(weather.hourly) == 18
        assert 0 < weather.mean_speed_ms < 20
        if day == "2023-10-14":
            assert weather.mean_from_deg == 351.7
        deck, hourly = scheduled_deck(settings, base, base, schedule)
        assert not hourly and "HOUREMIS" not in deck.inp_text
        assert "NO2 H1H" in deck.inp_text and deck.ranks == {"EVENT": 1}
        assert "ME STARTEND" in deck.inp_text
        if day == "2023-03-18":
            assert "ME STARTEND  2023 3 18 13 2023 3 19 6" in deck.inp_text
    assert seasons == {"Winter": 2, "Spring": 2, "Summer": 2, "Fall": 2}


def test_missing_weather_is_not_an_outage_window(tmp_path: Path) -> None:
    from watermark.air.aermod.schedules import outage_weather

    surface = tmp_path / "short.sfc"
    surface.write_text("header\n")
    with pytest.raises(ValueError, match="Incomplete"):
        outage_weather(surface, "2023-01-07")
