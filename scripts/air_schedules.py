"""Run hourly testing and outage sensitivities on both receptor networks."""

import argparse
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from watermark.air.aermod import engine, runs
from watermark.air.aermod.layouts import HallScenario, hall_scenarios
from watermark.air.aermod.schedules import (
    HOURLY,
    Schedule,
    schedule_dates,
    schedule_root,
    scheduled_deck,
)
from watermark.air.model import Pollutant
from watermark.air.residential import receptor_inventory, residential_deck
from watermark.config import get_settings


def run_pair(schedule: Schedule, scenario: HallScenario | None, pol: Pollutant) -> None:
    settings = get_settings()
    met = runs.met_dir(settings)
    prov = runs.load_met_provenance(met)
    base = runs.published_deck(pol, settings)
    if not base or not prov:
        raise ValueError("Missing baseline or met provenance")
    halls = len(scenario.halls) if scenario else 0
    deck, hourly = scheduled_deck(
        settings, base, scenario.deck(base) if scenario else base, schedule
    )
    inventory = receptor_inventory(settings, deck)
    if not inventory:
        raise ValueError("Missing receptor inventory")
    with (
        TemporaryDirectory() as tmp,
        engine.met_snapshot(
            {name: met / name for name in (deck.surface_file, deck.profile_file)}
        ) as held,
    ):
        file = Path(tmp) / HOURLY
        if hourly:
            file.write_bytes(hourly)
            held[HOURLY] = file
        del hourly
        for homes in (False, True):
            root = schedule_root(settings, schedule, halls, homes)
            target = residential_deck(settings, deck, inventory) if homes else deck
            if runs.resolve_committed_run(target, pol, settings, layout_root=root).result.available:
                continue
            print("Running", root, pol, flush=True)
            raw = engine.execute(
                target.inp_text,
                plotfiles=target.plotfiles,
                met_paths=held,
                timeout_s=1800,
                settings=settings,
            )
            if not raw:
                raise RuntimeError("AERMOD engine unavailable")
            if schedule.startswith("event-"):
                for count, label in [
                    (18, "Hours Were Processed"),
                    (0, "Calm Hours Identified"),
                    (0, "Missing Hours Identified"),
                ]:
                    if not re.search(rf"A Total of\s+{count} {label}", raw.out_text):
                        raise RuntimeError(f"Invalid event meteorology for {schedule} ({label})")
            runs.write_committed_run(
                target,
                raw,
                pollutant=pol,
                surface_path=held[deck.surface_file],
                profile_path=held[deck.profile_file],
                met=prov,
                regeneration=f"WATERMARK_SITE={settings.site} uv run python scripts/air_schedules.py",
                settings=settings.model_copy(update={"air_runs_dir": root}),
            )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--events-only", action="store_true", help="Run only the isolated 18-hour windows"
    )
    args = parser.parse_args()
    scenarios = hall_scenarios(get_settings())
    if not scenarios:
        raise ValueError("No registered layout scenarios")
    with ThreadPoolExecutor(max_workers=3 if args.events_only else 8) as pool:
        tasks = [
            pool.submit(run_pair, schedule, case, pol)
            for schedule in schedule_dates(get_settings())
            if not args.events_only or schedule.startswith("event-")
            for case in [*scenarios, None]
            for pol in runs.PUBLISHED_POLLUTANTS
        ]
        for task in tasks:
            task.result()


if __name__ == "__main__":
    main()
