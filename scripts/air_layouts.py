"""Run the active site's inferred layouts separately from the published baseline."""

import argparse
import time

from watermark.air.aermod import runs
from watermark.air.aermod.engine import execute_parts, met_snapshot
from watermark.air.aermod.layouts import HallScenario, hall_scenarios
from watermark.air.aermod.split import SplitRun, default_parts, plan_split
from watermark.air.residential import receptor_inventory, residential_deck, residential_root
from watermark.config import get_settings


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--parts",
        type=int,
        default=max(2, default_parts()),
        help="Number of receptor subsets (2-25)",
    )
    parser.add_argument("--force", action="store_true", help="Rerun even current layouts")
    parser.add_argument(
        "--residential",
        action="store_true",
        help="Run the baseline and layouts at dwelling coordinates only",
    )
    args = parser.parse_args()
    settings = get_settings()
    scenarios = hall_scenarios(settings)
    if not scenarios:
        parser.error(f"No registered hall scenarios for {settings.site}")
    met = runs.met_dir(settings)
    prov = runs.load_met_provenance(met)
    if prov is None:
        raise SystemExit(f"Missing AERMET provenance in {met}")
    cases: list[HallScenario | None] = [*scenarios]
    if args.residential:
        cases.insert(0, None)
    for scenario in cases:
        halls = scenario.halls if scenario else ()
        for pol in runs.PUBLISHED_POLLUTANTS:
            base = runs.published_deck(pol, settings)
            if base is None:
                raise SystemExit(f"No published {pol} configuration")
            deck = scenario.deck(base) if scenario else base
            if args.residential:
                inventory = receptor_inventory(settings, deck)
                if not inventory:
                    raise SystemExit("Missing residential inventory for this domain")
                deck = residential_deck(settings, deck, inventory)
                root = residential_root(settings, len(halls))
            else:
                assert scenario
                root = scenario.root(settings)
            print(
                time.ctime(),
                halls or "Uniform grid",
                pol,
                len(deck.sources),
                len(deck.discrete_only),
                flush=True,
            )
            if (
                not args.force
                and runs.resolve_committed_run(
                    deck, pol, settings, layout_root=root
                ).result.available
            ):
                print("Current run retained")
                continue
            split = plan_split(deck.inp_text, args.parts, discrete_only=args.residential)
            with met_snapshot(
                {name: met / name for name in [deck.surface_file, deck.profile_file]}
            ) as held:
                results = execute_parts(
                    split.inp_texts,
                    plotfiles=deck.plotfiles,
                    met_paths=held,
                    timeout_s=3600,
                    settings=settings,
                )
                if not results:
                    raise SystemExit("AERMOD engine unavailable")
                runs.write_committed_run(
                    deck,
                    SplitRun(plan=split, parts=tuple(results)),
                    pollutant=pol,
                    surface_path=held[deck.surface_file],
                    profile_path=held[deck.profile_file],
                    met=prov,
                    regeneration=f"WATERMARK_SITE={settings.site} uv run python scripts/air_layouts.py"
                    + (" --residential" if args.residential else ""),
                    settings=settings.model_copy(update={"air_runs_dir": root}),
                )


if __name__ == "__main__":
    main()
