"""Hall scenarios reuse the cutaway registration and the published screening method."""

from pathlib import Path
from shutil import copytree

import pytest

from watermark.air.aermod.layouts import hall_scenarios
from watermark.air.aermod.runs import published_deck, resolve_committed_run
from watermark.config import Settings
from watermark.site.export import _dispersion_field

DATA = Path(__file__).resolve().parents[1] / "data"


@pytest.mark.parametrize("pollutant", ["NOx", "CO"])
def test_rows_and_hub(pollutant: str) -> None:
    settings = Settings(site="lima", data_dir=DATA)
    base = published_deck(pollutant, settings)
    assert base
    layouts = hall_scenarios(settings)
    assert [len(case.positions) for case in layouts] == [38, 76, 114]
    full = layouts[-1]
    assert full.halls == ("Building 01", "East pad", "South pad")
    assert full.positions[::38] == ((-269.38, 497.95), (47.61, 504.59), (55.47, 129.74))
    assert full.hub == (-87.37, 177.53)
    for case in layouts:
        deck = case.deck(base)
        assert deck.inp_text.split("SO FINISHED")[1] == base.inp_text.split("SO FINISHED")[1]
        assert case.positions == full.positions[: deck.fleet_units]
        assert deck.sources[-1].src_id == "P115"
        assert [(s.x_m, s.y_m) for s in deck.sources] == [*case.positions, full.hub]
        for s, ref in zip(
            deck.sources, [*base.sources[: deck.fleet_units], base.sources[-1]], strict=True
        ):
            assert s == ref.model_copy(update={"x_m": s.x_m, "y_m": s.y_m})
    assert full.deck(base).fleet_rate_g_s == pytest.approx(base.fleet_rate_g_s)


def test_independent_runs(tmp_path: Path) -> None:
    settings = Settings(site="lima", data_dir=DATA, air_runs_dir=tmp_path)
    assert not hall_scenarios(Settings(site="fort-wayne", data_dir=DATA))
    case = hall_scenarios(settings)[0]
    base = published_deck("NOx", settings)
    assert base
    assert not resolve_committed_run(
        case.deck(base), "NOx", settings, layout_root=case.root(settings)
    ).result.available
    fields = _dispersion_field(settings)
    assert fields
    for field in fields:
        assert len(field.layouts) == 3
        for layout in field.layouts:
            assert not layout.screens and not any(p.values for p in layout.periods)


def test_export_matches_run_status() -> None:
    fields = _dispersion_field(Settings(site="lima", data_dir=DATA))
    assert fields
    for field in fields:
        for case in field.layouts:
            if not case.run or case.run.state != "current":
                assert not case.screens and not any(p.values for p in case.periods)
                continue
            assert case.provenance == "assumption"
            assert len(case.source_ids) == len(case.sources_m)
            assert case.source_ids[-1] == case.hub_id
            assert case.assumptions
            assert len(case.screens) == len(case.periods) == 2
            for period in case.periods:
                assert len(period.values) == field.grid.nx * field.grid.ny
                assert None in period.values
                screen = next(
                    s for s in case.screens if s.averaging_period == period.averaging_period
                )
                assert len(period.boundary_values) == len(field.boundary_m)
                assert screen.max_conc_ug_m3 == max(
                    v for v in [*period.values, *period.boundary_values] if v is not None
                )


def test_layout_root_does_not_allow_synthetic_runs(tmp_path: Path) -> None:
    settings = Settings(site="lima", data_dir=DATA)
    case = hall_scenarios(settings)[0]
    original = case.root(settings) / settings.site / "nox"
    if not original.is_dir():
        pytest.skip("no committed layout to copy")
    copied = copytree(original, tmp_path / settings.site / "nox")
    manifest = copied / "run.yaml"
    manifest.write_text(manifest.read_text().replace("synthetic: false", "synthetic: true"))
    base = published_deck("NOx", settings)
    assert base
    resolved = resolve_committed_run(case.deck(base), "NOx", settings, layout_root=tmp_path)
    assert resolved.record and resolved.record.state == "stale"
    assert any("synthetic" in reason for reason in resolved.record.reasons)
    assert not resolved.result.available


def test_dwelling_layer_is_scoped_and_excludes_parcel_interior() -> None:
    import math

    from watermark.air.aermod.ambient import ambient_flags
    from watermark.air.domain import air_domain_center

    settings = Settings(site="lima", data_dir=DATA)
    fields = _dispersion_field(settings)
    assert fields and fields[0].residential
    homes = fields[0].residential
    assert homes.site == settings.site
    assert len({p[0] for p in homes.points}) == len(homes.points) > 0
    assert all(f.residential == homes for f in fields)
    deck = published_deck("NOx", settings)
    assert deck and deck.boundary
    origin = air_domain_center(settings)
    assert all(
        ambient_flags(
            deck.boundary,
            [
                (
                    (x - origin.lon) * 111320 * math.cos(math.radians(origin.lat)),
                    (y - origin.lat) * 111320,
                )
                for _, x, y, _, _ in homes.points
            ],
        )
    )


def test_residential_deck_replaces_only_receptors() -> None:
    from watermark.air.aermod.runs import expected_receptors
    from watermark.air.aermod.split import SplitError, plan_split
    from watermark.air.residential import receptor_inventory, residential_deck

    settings = Settings(site="lima", data_dir=DATA)
    base = published_deck("NOx", settings)
    assert base
    inventory = receptor_inventory(settings, base)
    assert inventory
    deck = residential_deck(settings, base, inventory)
    assert not deck.grid and not deck.fenceline
    assert expected_receptors(deck) == len(inventory.points) == len(set(deck.discrete_only))
    assert deck.inp_text.count("RE DISCCART") == len(inventory.points)
    assert "RE GRIDCART" not in deck.inp_text
    assert deck.inp_text.split("RE STARTING")[0] == base.inp_text.split("RE STARTING")[0]
    assert deck.inp_text.split("RE FINISHED")[1] == base.inp_text.split("RE FINISHED")[1]
    split = plan_split(deck.inp_text, 10, discrete_only=True)
    assert tuple(split.coords[k][i] for k, i in split.order) == deck.discrete_only
    with pytest.raises(SplitError):
        plan_split(base.inp_text, 10, discrete_only=True)
    with pytest.raises(SplitError):
        plan_split(deck.inp_text, len(inventory.points) + 1, discrete_only=True)
    with pytest.raises(ValueError):
        residential_deck(
            settings, base, inventory.model_copy(update={"points": inventory.points[:1] * 2})
        )


def test_residential_publication_and_staleness() -> None:
    from watermark.air.residential import receptor_inventory, residential_deck, residential_root

    settings = Settings(site="lima", data_dir=DATA)
    fields = _dispersion_field(settings)
    assert fields
    for field in fields:
        assert field.residential
        for case in [field, *field.layouts]:
            for p in case.periods:
                if case.residential_run and case.residential_run.state == "current":
                    assert len(p.residential_values) == len(field.residential.points)
                else:
                    assert not p.residential_values
    base = published_deck("NOx", settings)
    assert base
    inventory = receptor_inventory(settings, base)
    assert inventory
    root = residential_root(settings, 0)
    if not (root / settings.site / "nox").exists():
        pytest.skip("no committed uniform residential deck")
    moved = inventory.model_copy(update={"points": inventory.points[::-1]})
    result = resolve_committed_run(
        residential_deck(settings, base, moved), "NOx", settings, layout_root=root
    )
    assert not result.result.available and not result.result.receptors
    assert result.record and result.record.state == "stale"
