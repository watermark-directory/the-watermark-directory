"""Reproduce the rolling residential peak series on the active site's AERMET year."""

import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from watermark.air.aermod import engine, runs, windows
from watermark.air.aermod.layouts import HallScenario, hall_scenarios
from watermark.air.aermod.placement import ALL_CASES, Placement, placement_design
from watermark.air.aermod.screening import ScreeningDeck
from watermark.air.model import Pollutant
from watermark.air.residential import receptor_inventory, residential_deck
from watermark.config import Settings, get_settings


def process(
    settings: Settings,
    case: int | Placement,
    pol: Pollutant,
    deck: ScreeningDeck,
    work: Path,
    binary: Path,
) -> None:
    if (work / "aermod.inp").read_text() != deck.inp_text:
        raise ValueError("Unexpected deck in hourly work directory")
    raw = engine.RawRun(
        binary=binary,
        returncode=0,
        out_text=(work / "aermod.out").read_text(),
        plotfile_texts={"1MAX": (work / "peak.plt").read_text()},
    )
    # A dedicated run with one receptor keeps the full met year and records the
    # engine's own hour flags (wind speed alone misses some unavailable hours).
    qa = engine.execute(
        windows.quality_deck(deck),
        plotfiles={"flags": "hours.log"},
        met_paths={name: work / name for name in (deck.surface_file, deck.profile_file)},
        settings=settings,
    )
    if (
        not qa
        or qa.binary.resolve() != binary
        or qa.returncode != 0
        or "AERMOD Finishes Successfully" not in qa.out_text
    ):
        raise RuntimeError("Missing weather quality log")
    windows.publish(settings, case, pol, deck, work, raw, qa.plotfile_texts["flags"])


def run(settings: Settings, scenario: HallScenario | Placement | None, pol: Pollutant) -> None:
    base = runs.published_deck(pol, settings)
    binary = engine.aermod_bin(settings)
    if not base or not binary:
        raise ValueError("Expected a published screening configuration and AERMOD engine")
    case: int | Placement
    if isinstance(scenario, str):
        full = hall_scenarios(settings)[-1].deck(base)
        layout = placement_design(base, full).deck(scenario)
        case = scenario
    else:
        layout = scenario.deck(base) if scenario else base
        case = len(scenario.halls) if scenario else 0
    inventory = receptor_inventory(settings, base)
    if not inventory:
        raise ValueError("No residential inventory")
    residential = residential_deck(settings, layout, inventory)
    payload = windows.window_root(settings, case) / settings.site / pol.lower() / windows.SERIES
    if payload.is_file() and windows.current_windows(settings, case, pol, residential):
        return
    deck = windows.hourly_deck(residential)
    met = runs.met_dir(settings)
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name in (deck.surface_file, deck.profile_file):
            (work / name).write_bytes((met / name).read_bytes())
        (work / "aermod.inp").write_text(deck.inp_text)
        subprocess.run([binary.resolve()], cwd=work, check=True, capture_output=True, timeout=7200)
        process(settings, case, pol, deck, work, binary.resolve())


def main() -> None:
    settings = get_settings()
    scenarios = hall_scenarios(settings)
    if not scenarios:
        raise ValueError("No registered generator layouts")
    with ThreadPoolExecutor(max_workers=8) as pool:
        tasks = [
            pool.submit(run, settings, case, pol)
            for case in [None, *scenarios, *ALL_CASES]
            for pol in runs.PUBLISHED_POLLUTANTS
        ]
        for task in tasks:
            task.result()


if __name__ == "__main__":
    main()
