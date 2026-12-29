"""Verify the paired geometry and the new placement series independently of the UI."""

import zlib
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from watermark.air.aermod import runs, windows
from watermark.air.aermod.layouts import hall_scenarios
from watermark.air.aermod.placement import ALL_CASES, AXIS_CASES, CASES, ROW_CASES, placement_design
from watermark.air.aermod.screening import ScreeningDeck
from watermark.air.residential import receptor_inventory, residential_deck
from watermark.config import Settings

DATA = Path(__file__).resolve().parents[1] / "data"


def _center(deck: ScreeningDeck) -> tuple[float, float]:
    engines = [s for s in deck.sources if s.src_id not in deck.auxiliary_ids]
    return sum(s.x_m for s in engines) / len(engines), sum(s.y_m for s in engines) / len(engines)


def test_shift_and_spread_hold_the_permit_fleet_fixed() -> None:
    settings = Settings(site="lima", data_dir=DATA)
    full = hall_scenarios(settings)[-1]
    shifts = set()
    for pol in runs.PUBLISHED_POLLUTANTS:
        base = runs.published_deck(pol, settings)
        assert base
        proposal = full.deck(base)
        design = placement_design(base, proposal)
        shifts.add((design.east_m, design.north_m))
        assert design.north_m > 0 and design.east_m > 0
        north, spread, both = [design.deck(case) for case in CASES]
        assert _center(spread) == pytest.approx(_center(base), abs=0.005)
        assert _center(both) == pytest.approx(_center(north), abs=0.005)
        for a, b, dx, dy in [
            (base, north, 0.0, design.north_m),
            (spread, both, 0.0, design.north_m),
            (both, proposal, design.east_m, 0.0),
        ]:
            for old, new in zip(a.sources, b.sources, strict=True):
                assert (
                    old.model_copy(
                        update={"x_m": round(old.x_m + dx, 2), "y_m": round(old.y_m + dy, 2)}
                    )
                    == new
                )
        for deck in [north, spread, both, proposal]:
            assert [
                line
                for line in deck.inp_text.splitlines()
                if not line.startswith(("SO LOCATION", "CO TITLEONE"))
            ] == [
                line
                for line in base.inp_text.splitlines()
                if not line.startswith(("SO LOCATION", "CO TITLEONE"))
            ]
        with pytest.raises(ValueError, match="Only positions"):
            placement_design(base, replace(proposal, sources=list(reversed(proposal.sources))))
    assert len(shifts) == 1


def test_placement_output_matches_annual_maxima(hydrated_simulations: None) -> None:
    settings = Settings(site="lima", data_dir=DATA)
    full = hall_scenarios(settings)[-1]
    for pol in runs.PUBLISHED_POLLUTANTS:
        base = runs.published_deck(pol, settings)
        assert base
        inv = receptor_inventory(settings, base)
        assert inv
        design = placement_design(base, full.deck(base))
        ref = windows.current_windows(settings, 0, pol, residential_deck(settings, base, inv))
        assert ref
        for case in ALL_CASES:
            deck = residential_deck(settings, design.deck(case), inv)
            record = windows.current_windows(settings, case, pol, deck)
            assert record and record.run.state == "current"
            assert record.run.engine.binary_sha256 == ref.run.engine.binary_sha256
            assert record.run.model_options == ref.run.model_options
            assert record.run.met.surface_file.sha256 == ref.run.met.surface_file.sha256
            assert record.run.met.profile_file.sha256 == ref.run.met.profile_file.sha256
            idx = record.index
            assert (idx.starts, idx.complete, idx.calm, idx.missing) == (
                ref.index.starts,
                ref.index.complete,
                ref.index.calm,
                ref.index.missing,
            )
            root = windows.window_root(settings, case) / settings.site / pol.lower()
            encoded = zlib.decompress((root / windows.SERIES).read_bytes())
            planes = np.frombuffer(encoded, dtype="u1").reshape(6, -1)
            counts = planes[0]
            ends = np.cumsum(counts, dtype=np.int64)
            assert ends[-1] == idx.starts * idx.receptors
            assert np.all(
                ends // idx.starts - (ends - counts) // idx.starts == (ends % idx.starts == 0)
            )
            peaks = planes[2:].T.copy().view("<u4").ravel()
            maxima = np.maximum.reduceat(peaks, np.flatnonzero((ends - counts) % idx.starts == 0))
            plotted = np.loadtxt(root / "peak.plt", comments="*", usecols=(0, 1, 2))
            np.testing.assert_array_equal(plotted[:, :2], deck.discrete_only)
            np.testing.assert_allclose(
                maxima / idx.scale, plotted[:, 2], rtol=0, atol=1 / idx.scale
            )


def _coordinates(deck: ScreeningDeck) -> list[tuple[float, float]]:
    return [(p.x_m, p.y_m) for p in deck.sources]


def test_row_controls_change_only_the_intended_geometry() -> None:
    settings = Settings(site="lima", data_dir=DATA)
    full = hall_scenarios(settings)[-1]
    for pol in runs.PUBLISHED_POLLUTANTS:
        base = runs.published_deck(pol, settings)
        assert base
        design = placement_design(base, full.deck(base))
        meta = design.geometry()
        assert 0 < meta.angle_deg < 90 and meta.hub_move_m > 0
        assert meta.compact_gap_m == base.layout.spacing_m.value
        for case in (*ROW_CASES, *AXIS_CASES):
            deck = design.deck(case)
            assert len(set(_coordinates(deck))) == len(base.sources)
            assert [
                s.model_copy(update={"x_m": p.x_m, "y_m": p.y_m})
                for s, p in zip(base.sources, deck.sources, strict=True)
            ] == deck.sources
            assert [
                line
                for line in deck.inp_text.splitlines()
                if not line.startswith(("SO LOCATION", "CO TITLEONE"))
            ] == [
                line
                for line in base.inp_text.splitlines()
                if not line.startswith(("SO LOCATION", "CO TITLEONE"))
            ]
        for original, close, separate, turned, target in [
            (
                base,
                design.deck("compact"),
                design.deck("apart"),
                design.deck("turned"),
                design.deck("spread"),
            ),
            (
                design.deck("north"),
                design.deck("north-compact"),
                design.deck("north-apart"),
                design.deck("north-turned"),
                design.deck("north-spread"),
            ),
        ]:
            for control in (close, separate, turned):
                assert control.sources[-1] == original.sources[-1]
                np.testing.assert_allclose(_center(control), _center(original), atol=0.011)
            assert turned.sources[:-1] == target.sources[:-1]
            assert turned.sources[-1] != target.sources[-1]
            assert np.linalg.norm(
                np.subtract(_coordinates(target)[-1], _coordinates(turned)[-1])
            ) == pytest.approx(meta.hub_move_m, abs=0.006)
            a, b, c = [
                np.asarray(_coordinates(control)[:-1]).reshape(len(full.halls), meta.per_row, 2)
                for control in (close, separate, turned)
            ]
            # First set the row pitch. Then only centers change, then only angle.
            np.testing.assert_allclose(np.diff(a[:, 0, 1]), meta.compact_gap_m, atol=0.01)
            np.testing.assert_allclose(np.ptp(a[:, :, 1], axis=1), 0)
            np.testing.assert_allclose(np.ptp(b[:, :, 1], axis=1), 0)
            np.testing.assert_allclose(np.ptp(b - a, axis=1), 0, atol=0.011)
            np.testing.assert_allclose(b.mean(axis=1), c.mean(axis=1), atol=0.006)
            np.testing.assert_allclose(
                np.linalg.norm(np.diff(b, axis=1), axis=2),
                np.linalg.norm(np.diff(c, axis=1), axis=2),
                atol=0.011,
            )
            v = c[:, -1] - c[:, 0]
            np.testing.assert_allclose(
                np.degrees(np.arctan2(v[:, 1], v[:, 0])), meta.angle_deg, atol=0.01
            )


def test_axis_controls_use_endpoint_coordinates_at_both_centers() -> None:
    settings = Settings(site="lima", data_dir=DATA)
    full = hall_scenarios(settings)[-1]
    for pol in runs.PUBLISHED_POLLUTANTS:
        base = runs.published_deck(pol, settings)
        assert base
        design = placement_design(base, full.deck(base))
        for close, ew, ns, both in (
            (design.deck("compact"), design.deck("ew"), design.deck("ns"), design.deck("apart")),
            (
                design.deck("north-compact"),
                design.deck("north-ew"),
                design.deck("north-ns"),
                design.deck("north-apart"),
            ),
        ):
            assert ew.sources[-1] == ns.sources[-1] == both.sources[-1] == close.sources[-1]
            a, b, c, d = [np.asarray(_coordinates(deck)) for deck in (close, ew, ns, both)]
            np.testing.assert_array_equal(b[:, 0], d[:, 0])
            np.testing.assert_array_equal(b[:, 1], a[:, 1])
            np.testing.assert_array_equal(c[:, 0], a[:, 0])
            np.testing.assert_array_equal(c[:, 1], d[:, 1])
            size = design.geometry().per_row
            displacement = (d[:-1] - a[:-1]).reshape(len(full.halls), size, 2)
            np.testing.assert_allclose(np.ptp(displacement, axis=1), 0, atol=0.011)
            assert np.all(np.ptp(displacement.mean(axis=1), axis=0) > 0)
            for deck in (ew, ns):
                np.testing.assert_allclose(_center(deck), _center(close), atol=0.011)
