"""The AERMOD receptor split: one deck run as several executions (`air/aermod/split.py`).

A split run must commit the **same artifact** as an unsplit one: the unsplit deck and one
plotfile per period whose data rows are the rows one execution writes, in its order. These tests
hold the parts to that with synthetic plotfiles (see ``test_air_committed_runs`` for what makes
a run synthetic and why one can never stand as a site's result). That real AERMOD reproduces a
whole deck's rows from its parts is a measurement, recorded in ``docs/AERMOD.md``; no engine
runs here.
"""

from __future__ import annotations

import datetime as dt
import threading
from collections import Counter
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import pytest
import yaml
from typer.testing import CliRunner

from tests.test_air_committed_runs import (
    _SUMMARY,
    _SYNTHETIC_BANNER,
    REPO_ROOT,
    _conc,
    _met,
    _no_site_meteorology,  # noqa: F401 - autouse: a synthetic run read a synthetic met pair
    _raw,
    _rewrite_manifest,
    _settings,
    _synthetic_plotfile,
)
from watermark.air.aermod import dispersion as d
from watermark.air.aermod import engine, runs, split
from watermark.air.aermod.inp import receptor_pathway
from watermark.air.aermod.screening import ScreeningDeck
from watermark.air.aermod.terrain import grid_nodes
from watermark.air.model import Pollutant
from watermark.config import Settings, get_settings

# What every part reports whatever receptors it holds: the note about the meteorology.
_PART_SUMMARY = (
    " *** Message Summary : AERMOD Model Execution ***\n"
    " A Total of            0 Fatal Error Message(s)\n"
    " A Total of            1 Warning Message(s)\n"
    "    ********   WARNING MESSAGES   ********\n"
    " ME W186     511       MEOPEN: THRESH_1MIN 1-min ASOS wind speed threshold used   0.50\n"
    "    ************************************\n"
)

_SMALL_DECK = """CO STARTING
CO MODELOPT  CONC FLAT
CO FINISHED
SO STARTING
SO LOCATION  P001 POINT 0 0 0
SO FINISHED
RE STARTING
RE GRIDCART G1 STA
RE GRIDCART G1 XYINC -200 3 100 -200 5 100
RE GRIDCART G1 END
RE DISCCART  10.5 20
RE DISCCART  30 -40.25
RE DISCCART  7 7
RE FINISHED
OU STARTING
OU PLOTFILE  1 ALL 2ND 1.plt
OU FINISHED
"""


def _key(xy: tuple[float, float]) -> tuple[float, float]:
    return (round(xy[0], 5), round(xy[1], 5))


def _deck(tmp_path: Path, pollutant: Pollutant = "NOx", site: str = "lima") -> ScreeningDeck:
    deck = runs.published_deck(pollutant, _settings(tmp_path, site))
    assert deck is not None
    return deck


def _split_run(
    deck: ScreeningDeck,
    pollutant: str,
    tmp_path: Path,
    parts: int,
    *,
    spoil: Callable[[int, engine.RawRun], dict[str, Any]] | None = None,
) -> split.SplitRun:
    """Synthetic executions of ``deck``'s parts: each writes the rows of its own receptors.

    Part 1 also reports the two ``RE`` warnings the unsplit synthetic run reports, as the part
    holding those receptor lines would.
    """
    plan = split.plan_split(deck.inp_text, parts)
    binary = tmp_path / "not-aermod"
    binary.write_text("synthetic stand-in for the engine binary\n", encoding="utf-8")
    raws = []
    for k, coords in enumerate(plan.coords):
        raw = engine.RawRun(
            binary=binary,
            returncode=0,
            out_text=f"{_SYNTHETIC_BANNER}\n{_SUMMARY if k == 0 else _PART_SUMMARY}",
            plotfile_texts={
                ave: _synthetic_plotfile(deck, ave, _conc(pollutant, ave), receptors=coords)
                for ave in deck.plotfiles
            },
        )
        raws.append(engine.RawRun(**{**raw.__dict__, **(spoil(k, raw) if spoil else {})}))
    return split.SplitRun(plan=plan, parts=tuple(raws))


def _write(
    settings: Settings,
    tmp_path: Path,
    deck: ScreeningDeck,
    pollutant: Pollutant,
    executed: engine.RawRun | split.SplitRun,
) -> tuple[runs.CommittedRun, Path]:
    sfc, pfl, provenance = _met(tmp_path, deck)
    return runs.write_committed_run(
        deck, executed, pollutant=pollutant, surface_path=sfc, profile_path=pfl,
        met=provenance, run_date=dt.date(2026, 12, 23), synthetic=True, settings=settings,
    )  # fmt: skip


# --- the partition ------------------------------------------------------------------------------


@pytest.mark.parametrize("site", ["lima", "portsmouth"])
@pytest.mark.parametrize("pollutant", ["NOx", "CO"])
def test_the_parts_hold_every_receptor_once_and_differ_only_in_the_receptor_pathway(
    tmp_path: Path, site: str, pollutant: Pollutant
) -> None:
    deck = _deck(tmp_path, pollutant, site)
    assert deck.grid is not None
    receptors = [*grid_nodes(deck.grid), *deck.fenceline]
    lines = deck.inp_text.splitlines()
    head, tail = lines.index("RE STARTING"), lines.index("RE FINISHED")
    for parts in (2, 8, 12):
        plan = split.plan_split(deck.inp_text, parts)
        assert plan.parts == parts and plan.receptors == len(receptors)
        # Every receptor of the deck, exactly once across the parts…
        held = Counter(_key(xy) for coords in plan.coords for xy in coords)
        assert held == Counter(_key(xy) for xy in receptors)
        # …and in an order that puts the deck's own list back.
        assert [_key(plan.coords[k][i]) for k, i in plan.order] == [_key(xy) for xy in receptors]
        for k, text in enumerate(plan.inp_texts):
            part = text.splitlines()
            start, end = part.index("RE STARTING"), part.index("RE FINISHED")
            assert part[: start + 1] == lines[: head + 1], "a line ahead of RE differs"
            assert part[end:] == lines[tail:], "a line after RE differs"
            body = part[start + 1 : end]
            # One network under the deck's own id, so the plotfile's NET ID column is unchanged.
            assert body[0] == f"RE GRIDCART {deck.grid.net_id} STA"
            assert body[1].startswith(f"RE GRIDCART {deck.grid.net_id} XYINC ")
            assert body[2] == f"RE GRIDCART {deck.grid.net_id} END"
            assert all(line in lines[head:tail] for line in body[3:]), "a DISCCART line changed"
            assert len(plan.coords[k]) == int(body[1].split()[5]) * int(body[1].split()[8]) + len(
                body[3:]
            )
    eight = [len(c) for c in split.plan_split(deck.inp_text, 8).coords]
    assert max(eight) - min(eight) <= 1  # the parts take about as long as each other


def test_a_small_deck_is_cut_into_interleaved_rows_and_runs_of_discrete_receptors() -> None:
    plan = split.plan_split(_SMALL_DECK, 2)
    first, second = (text.splitlines() for text in plan.inp_texts)
    assert first[7:11] == [
        "RE GRIDCART G1 STA",
        "RE GRIDCART G1 XYINC -200 3 100 -200 3 200",  # rows 0, 2, 4
        "RE GRIDCART G1 END",
        "RE FINISHED",
    ]
    assert second[7:14] == [
        "RE GRIDCART G1 STA",
        "RE GRIDCART G1 XYINC -200 3 100 -100 2 200",  # rows 1, 3
        "RE GRIDCART G1 END",
        "RE DISCCART  10.5 20",  # the discrete receptors go to the part holding fewest
        "RE DISCCART  30 -40.25",
        "RE DISCCART  7 7",
        "RE FINISHED",
    ]
    assert [len(c) for c in plan.coords] == [9, 9]
    assert plan.coords[1][:3] == ((-200.0, -100.0), (-100.0, -100.0), (0.0, -100.0))
    assert plan.order[:4] == ((0, 0), (0, 1), (0, 2), (1, 0))
    assert plan.order[-3:] == ((1, 6), (1, 7), (1, 8))


@pytest.mark.parametrize(
    ("change", "why"),
    [
        (lambda t: t, "at least 2 parts"),
        (lambda t: t.replace("RE DISCCART  7 7\n", "RE DISCCART  7 7 251.2 260\n"), "DISCCART"),
        (lambda t: t.replace("RE DISCCART  7 7\n", "RE ELEVUNIT METERS\n"), "ELEVUNIT"),
        (
            lambda t: "\n".join(line for line in t.splitlines() if "GRIDCART" not in line),
            "no GRIDCART",
        ),
        (
            lambda t: t.replace(
                "RE GRIDCART G1 END\n",
                "RE GRIDCART G1 END\nRE GRIDCART G2 STA\n"
                "RE GRIDCART G2 XYINC 0 2 10 0 2 10\nRE GRIDCART G2 END\n",
            ),
            "not one GRIDCART network",
        ),
        (
            lambda t: t.replace("RE DISCCART  7 7\n", "RE DISCCART  7 7\nRE GRIDCART G1 END\n"),
            "does not handle",
        ),
        (lambda t: t.replace("XYINC -200 3 100 -200 5 100", "XPNTS -200 0 200"), "XPNTS"),
        (lambda t: t.replace("RE FINISHED\n", ""), "RE STARTING … RE FINISHED"),
        (lambda t: t, "fewer than two"),
    ],
)
def test_a_deck_that_was_not_measured_is_refused(change: Callable[[str], str], why: str) -> None:
    parts = {"at least 2 parts": 1, "fewer than two": 3}.get(why, 2)
    with pytest.raises(split.SplitError, match=why):
        split.plan_split(change(_SMALL_DECK), parts)


def test_an_elevated_terrain_deck_is_refused(tmp_path: Path) -> None:
    """An ELEV deck is all ``DISCCART x y zelev zhill``: no network, and not what was measured."""
    deck = _deck(tmp_path, "CO")
    assert deck.grid is not None
    flat = receptor_pathway(deck.grid, discrete=deck.fenceline)
    assert flat in deck.inp_text
    elevated = receptor_pathway(
        deck.grid, elevated=[(x, y, 251.0, 260.0) for x, y in grid_nodes(deck.grid)]
    )
    with pytest.raises(split.SplitError, match="does not handle"):
        split.plan_split(deck.inp_text.replace(flat, elevated), 8)


# --- the merge ----------------------------------------------------------------------------------


@pytest.mark.parametrize("parts", [2, 8])
def test_the_merged_plotfile_is_the_unsplit_one_row_for_row(tmp_path: Path, parts: int) -> None:
    deck = _deck(tmp_path, "NOx", "portsmouth")
    plan = split.plan_split(deck.inp_text, parts)
    for ave in deck.plotfiles:
        # A value that differs at every receptor, so a row out of place cannot go unseen.
        def conc(x: float, y: float) -> float:
            return 500.0 + x / 7.0 + y / 13.0

        whole = _synthetic_plotfile(deck, ave, conc)
        texts = [_synthetic_plotfile(deck, ave, conc, receptors=c) for c in plan.coords]
        merged = split.merge_plotfiles(plan, texts)
        rows = [line for line in whole.splitlines() if not line.startswith("*")]
        assert len(set(rows)) > 3000
        assert [line for line in merged.splitlines() if not line.startswith("*")] == rows
        # With the receptor total restated the header is the unsplit file's too.
        assert merged == whole
        assert f"FOR A TOTAL OF {len(rows):5d} RECEPTORS." in merged


def _small_plot(coords: Sequence[tuple[float, float]], *, stamp: str = "15:32:15") -> str:
    head = [
        "* AERMOD (26135 ):  a small deck                                    12/23/26",
        f"* AERMET ( 26135):                                                  {stamp}",
        "* MODELING OPTIONS USED:   NonDFAULT  CONC  FLAT  RURAL",
        "*         PLOT FILE OF HIGH   2ND HIGH  1-HR VALUES FOR SOURCE GROUP: ALL",
        f"*         FOR A TOTAL OF {len(coords):5d} RECEPTORS.",
    ]
    rows = [f"{x:14.5f}{y:14.5f}{x * 1000 + y:14.5f}    1-HR  ALL  2ND  G1" for x, y in coords]
    return "\n".join([*head, *rows]) + "\n"


def test_the_merge_keeps_part_ones_header_and_restates_only_the_receptor_total() -> None:
    plan = split.plan_split(_SMALL_DECK, 2)
    texts = [_small_plot(plan.coords[0]), _small_plot(plan.coords[1], stamp="15:32:16")]
    merged = split.merge_plotfiles(plan, texts).splitlines()
    # The executions finished a second apart; that is not a different header.
    assert merged[:4] == texts[0].splitlines()[:4]
    assert merged[4] == "*         FOR A TOTAL OF    18 RECEPTORS."
    whole = _small_plot([plan.coords[k][i] for k, i in plan.order]).splitlines()
    assert merged[5:] == whole[5:]


@pytest.mark.parametrize(
    ("spoil", "why"),
    [
        (lambda t: ["\n".join(t[0].splitlines()[:-1]) + "\n", t[1]], "part 1 of 2 wrote 8 rows"),
        (lambda t: [t[1], t[0]], "part 1 of 2: row 1 is the receptor at"),
        (
            lambda t: [t[0], t[1].replace("TOTAL OF     9", "TOTAL OF    18")],
            "part 2 of 2 states a total of 18 receptors",
        ),
        (
            lambda t: [t[0], t[1].replace("NonDFAULT  CONC  FLAT", "RegDFAULT  CONC  ELEV")],
            "part 2 of 2 wrote a different plotfile header",
        ),
        (lambda t: [t[0], t[1].replace("(26135 )", "(24142 )")], "different plotfile header"),
        (lambda t: [t[0]], "1 plotfiles for a split into 2 parts"),
        (
            lambda t: [t[0], t[1].replace("\n", "\n* a stray header line\n", 7)],
            "a header line follows the data rows",
        ),
    ],
)
def test_parts_that_do_not_add_up_to_the_deck_are_not_merged(
    spoil: Callable[[list[str]], list[str]], why: str
) -> None:
    plan = split.plan_split(_SMALL_DECK, 2)
    texts = [_small_plot(c) for c in plan.coords]
    with pytest.raises(split.SplitError, match=why):
        split.merge_plotfiles(plan, spoil(texts))


def test_warnings_every_part_repeats_are_counted_once_and_receptor_warnings_are_summed() -> None:
    met = ("ME", "W186", "MEOPEN: THRESH_1MIN 1-min ASOS wind speed threshold used 0.50")
    calm = ("CN", "W733", "AVER: 8-hr avg, < 6 hours of data, calms policy used. 2023040108")
    late = ("CN", "W733", "AVER: 8-hr avg, < 6 hours of data, calms policy used. 2023040116")
    rec = ("RE", "W228", "DISCAR: Default(s) Used for Missing Parameters on Keyword DISCCART")
    merged = split.merge_warning_messages(
        [[met, calm, late, rec, rec], [met, calm, late], [met, calm, late, rec]]
    )
    assert Counter(merged) == {met: 1, calm: 1, late: 1, rec: 3}
    assert merged[:3] == [met, calm, late]  # in the order one execution lists them
    tally = engine.tally_warnings(merged)
    assert [(t.code, t.pathway, t.count) for t in tally] == [
        ("W186", "ME", 1),
        ("W228", "RE", 3),
        ("W733", "CN", 2),
    ]
    assert tally[2].first == calm[2]


def test_the_warning_listing_is_read_one_message_at_a_time() -> None:
    out = f"{_SYNTHETIC_BANNER}\n{_SUMMARY}"
    messages = engine.parse_warning_messages(out)
    assert [(p, c) for p, c, _ in messages] == [("ME", "W186"), ("RE", "W228"), ("RE", "W228")]
    # The deck line a message is about is not part of it: that is where two parts differ.
    assert messages[1] == messages[2]
    assert engine.parse_warning_tally(out) == engine.tally_warnings(messages)
    assert engine.parse_warning_messages(_SYNTHETIC_BANNER) == []


# --- a split run is the same committed artifact ---------------------------------------------------


@pytest.mark.parametrize("pollutant", ["NOx", "CO"])
def test_a_split_run_commits_the_artifact_an_unsplit_run_commits(
    tmp_path: Path, pollutant: Pollutant
) -> None:
    deck = _deck(tmp_path, pollutant)
    one = _settings(tmp_path / "one")
    many = _settings(tmp_path / "many")
    (tmp_path / "one").mkdir()
    (tmp_path / "many").mkdir()
    whole, whole_dir = _write(one, tmp_path, deck, pollutant, _raw(deck, pollutant, tmp_path))
    parted, parted_dir = _write(
        many, tmp_path, deck, pollutant, _split_run(deck, pollutant, tmp_path, 8)
    )

    # The same files: the unsplit deck and each period's plotfile, byte for byte.
    assert sorted(p.name for p in parted_dir.iterdir()) == sorted(
        p.name for p in whole_dir.iterdir()
    )
    assert (parted_dir / runs.DECK_NAME).read_bytes() == deck.inp_text.encode("utf-8")
    for name in deck.plotfiles.values():
        assert (parted_dir / name).read_bytes() == (whole_dir / name).read_bytes()
    assert parted.deck == whole.deck and parted.plotfiles == whole.plotfiles
    # And the same account of AERMOD's warnings: the note every part repeats is counted once.
    assert (parted.warnings, parted.warning_tally) == (whole.warnings, whole.warning_tally)

    # The manifest says how it was made, and an unsplit run's says nothing.
    assert whole.parts == [] and len(parted.parts) == 8
    plan = split.plan_split(deck.inp_text, 8)
    assert [p.receptors for p in parted.parts] == [len(c) for c in plan.coords]
    assert [p.deck_sha256 for p in parted.parts] == [
        runs.sha256_bytes(t.encode("utf-8")) for t in plan.inp_texts
    ]
    assert [p.warnings for p in parted.parts] == [3, 1, 1, 1, 1, 1, 1, 1]
    assert all(sorted(p.plotfiles) == sorted(deck.plotfiles) for p in parted.parts)
    assert parted.output_sha256 != whole.output_sha256
    text = (parted_dir / runs.MANIFEST_NAME).read_text(encoding="utf-8")
    assert "# Made as 8 executions" in text and "no single execution printed" in text
    assert "Made as" not in (whole_dir / runs.MANIFEST_NAME).read_text(encoding="utf-8")

    # It resolves as current and screens the same peaks.
    resolved = runs.resolve_committed_run(deck, pollutant, many)
    assert resolved.record is not None
    assert (resolved.record.state, resolved.record.reasons) == ("current", [])
    assert len(resolved.record.parts) == 8
    assert resolved.result == runs.resolve_committed_run(deck, pollutant, one).result
    row_many = d.committed_calibration_dispersion(pollutant=pollutant, settings=many)
    row_one = d.committed_calibration_dispersion(pollutant=pollutant, settings=one)
    assert row_many is not None and row_one is not None
    assert row_many.available is True and row_many.screens == row_one.screens
    assert row_many.any_naaqs_exceeded == row_one.any_naaqs_exceeded
    assert row_many.caveats == row_one.caveats


def _short(raw: engine.RawRun) -> dict[str, Any]:
    return {
        "plotfile_texts": {
            ave: "\n".join(text.splitlines()[:-1]) + "\n"
            for ave, text in raw.plotfile_texts.items()
        }
    }


@pytest.mark.parametrize(
    ("part", "spoil", "why"),
    [
        (2, lambda raw: {"timed_out": True, "returncode": None}, "part 3 of 8: AERMOD timed out"),
        (4, lambda raw: {"returncode": 3, "stderr": "boom"}, "part 5 of 8: AERMOD exited 3"),
        (
            0,
            lambda raw: {"out_text": raw.out_text.replace(" 0 Fatal", " 2 Fatal")},
            "part 1 of 8: AERMOD reported 2 fatal error",
        ),
        (7, lambda raw: {"out_text": _SYNTHETIC_BANNER}, "part 8 of 8: aermod.out carries no mess"),
        (1, lambda raw: {"out_text": _PART_SUMMARY}, "part 2 of 8: aermod.out carries no version"),
        (
            5,
            lambda raw: {
                "plotfile_texts": {k: v for k, v in raw.plotfile_texts.items() if k != "1"}
            },
            "part 6 of 8: AERMOD wrote no plotfile for averaging period 1",
        ),
        (6, _short, "part 7 of 8 wrote 356 rows; its deck holds 357"),
        (
            3,
            lambda raw: {"out_text": raw.out_text.replace(" 1 Warning", " 4 Warning")},
            "part 4 of 8: aermod.out lists 1 warning",
        ),
    ],
)
def test_a_split_run_with_one_part_that_is_not_a_clean_run_is_refused(
    tmp_path: Path, part: int, spoil: Callable[[engine.RawRun], dict[str, Any]], why: str
) -> None:
    settings = _settings(tmp_path)
    deck = _deck(tmp_path)
    executed = _split_run(
        deck, "NOx", tmp_path, 8, spoil=lambda k, raw: spoil(raw) if k == part else {}
    )
    with pytest.raises(runs.RunRefusedError, match=why):
        _write(settings, tmp_path, deck, "NOx", executed)
    assert not runs.run_dir("NOx", settings).exists()


def test_a_part_that_wrote_another_parts_receptors_is_refused(tmp_path: Path) -> None:
    """Two parts of equal size with their plotfiles exchanged: every count still adds up."""
    settings = _settings(tmp_path)
    deck = _deck(tmp_path)
    executed = _split_run(deck, "NOx", tmp_path, 8)
    first, second, *rest = executed.parts
    assert len(executed.plan.coords[0]) == len(executed.plan.coords[1])
    swapped = split.SplitRun(
        plan=executed.plan,
        parts=(
            engine.RawRun(**{**first.__dict__, "plotfile_texts": second.plotfile_texts}),
            engine.RawRun(**{**second.__dict__, "plotfile_texts": first.plotfile_texts}),
            *rest,
        ),
    )
    with pytest.raises(runs.RunRefusedError, match="part 1 of 8: row 1 is the receptor at"):
        _write(settings, tmp_path, deck, "NOx", swapped)
    # So is a split planned for some other deck than the one being committed.
    other = _deck(tmp_path, "CO")
    with pytest.raises(runs.RunRefusedError, match="planned for another deck"):
        _write(settings, tmp_path, other, "CO", executed)
    assert not runs.runs_root(settings).exists()


def test_a_manifest_whose_parts_are_not_the_split_of_the_committed_deck_is_stale(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    deck = _deck(tmp_path)
    _, directory = _write(settings, tmp_path, deck, "NOx", _split_run(deck, "NOx", tmp_path, 8))

    def state() -> tuple[str, str]:
        record = runs.resolve_committed_run(deck, "NOx", settings).record
        assert record is not None
        return record.state, " ".join(record.reasons)

    assert state() == ("current", "")
    original = (directory / runs.MANIFEST_NAME).read_text(encoding="utf-8")

    def tamper(change: Callable[[list[dict[str, Any]]], None]) -> tuple[str, str]:
        (directory / runs.MANIFEST_NAME).write_text(original, encoding="utf-8")
        _rewrite_manifest(directory, lambda data: change(data["parts"]))
        return state()

    # A part that ran some other deck.
    verdict, why = tamper(lambda parts: parts[2].update(deck_sha256="0" * 64))
    assert verdict == "stale" and "part 3 of 8 ran a deck" in why
    # A part with another receptor count than that part of the split holds.
    verdict, why = tamper(lambda parts: parts[7].update(receptors=parts[7]["receptors"] + 1))
    assert verdict == "stale" and "part 8 of 8 records 357 receptors" in why
    # Fewer parts than were run: none of them is a part of that split.
    verdict, why = tamper(lambda parts: parts.pop())
    assert verdict == "stale" and "part 1 of 7 ran a deck" in why
    # One "part" is not a split at all.
    verdict, why = tamper(lambda parts: parts.__delitem__(slice(1, None)))
    assert verdict == "stale" and "not a split of the committed deck" in why
    # A part with no record of a period's plotfile.
    verdict, why = tamper(lambda parts: parts[0]["plotfiles"].pop("1"))
    assert verdict == "stale" and "part 1 of 8 records plotfiles" in why
    row = d.committed_dispersion(pollutant="NOx", settings=settings)
    assert row is not None and row.available is False and row.screens == []

    (directory / runs.MANIFEST_NAME).write_text(original, encoding="utf-8")
    assert state() == ("current", "")


@pytest.mark.parametrize("site", ["lima", "portsmouth"])
@pytest.mark.parametrize("pollutant", ["NOx", "CO"])
def test_the_runs_committed_to_the_repository_still_resolve_as_current(
    site: str, pollutant: Pollutant
) -> None:
    """Each was made as one execution, before `parts` existed: their manifests are unchanged."""
    settings = Settings(
        site=site,
        data_dir=REPO_ROOT / "data",
        aermod_bin="",
        econ_offline=True,
        econ_fixtures_dir=REPO_ROOT / "tests" / "fixtures" / "economics",
    )
    assert settings.air_runs_dir is None
    deck = runs.published_deck(pollutant, settings)
    assert deck is not None
    manifest = runs.run_dir(pollutant, settings) / runs.MANIFEST_NAME
    assert "parts" not in yaml.safe_load(manifest.read_text(encoding="utf-8"))
    resolved = runs.resolve_committed_run(deck, pollutant, settings)
    assert resolved.record is not None and resolved.result.available is True
    assert (resolved.record.state, resolved.record.reasons) == ("current", [])
    assert resolved.record.parts == []
    # And the published deck of each can be split, should it be run again.
    assert split.plan_split(deck.inp_text, split.DEFAULT_PARTS).receptors == (
        runs.expected_receptors(deck)
    )


# --- the engine and the CLI ---------------------------------------------------------------------


def test_the_parts_are_executed_side_by_side_and_returned_in_part_order(tmp_path: Path) -> None:
    """A stand-in engine that copies its deck to ``aermod.out``: each part ran its own deck."""
    fake = tmp_path / "aermod"
    fake.write_text("#!/bin/sh\ncp aermod.inp aermod.out\ncp met.sfc 1.plt\n", encoding="utf-8")
    fake.chmod(0o755)
    met = tmp_path / "met.sfc"
    met.write_text("the met file every part reads\n", encoding="utf-8")
    settings = Settings(data_dir=REPO_ROOT / "data", aermod_bin=str(fake))
    plan = split.plan_split(_SMALL_DECK, 2)
    raws = engine.execute_parts(
        plan.inp_texts, plotfiles={"1": "1.plt"}, met_paths={"met.sfc": met}, settings=settings
    )
    assert raws is not None
    assert [raw.out_text for raw in raws] == list(plan.inp_texts)
    assert all(raw.returncode == 0 and raw.binary == fake for raw in raws)
    assert all(raw.plotfile_texts == {"1": met.read_text(encoding="utf-8")} for raw in raws)
    none = Settings(data_dir=REPO_ROOT / "data", aermod_bin=str(tmp_path / "absent"))
    assert engine.execute_parts(plan.inp_texts, plotfiles={}, settings=none) is None


def test_every_part_reads_one_copy_of_the_met_files_taken_before_any_part_starts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`air met` replaces a met pair in place; a part must not see the replacement."""
    met = tmp_path / "met.sfc"
    met.write_text("first generation\n", encoding="utf-8")
    fake = tmp_path / "aermod"
    fake.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    fake.chmod(0o755)
    settings = Settings(data_dir=REPO_ROOT / "data", aermod_bin=str(fake))
    one_at_a_time = threading.Lock()
    read: list[tuple[Path, str]] = []

    def stub(inp_text: str, *, met_paths: dict[str, Path], **_: Any) -> engine.RawRun:
        with one_at_a_time:  # each part starts after the one before it replaced the original
            read.append((met_paths["met.sfc"], met_paths["met.sfc"].read_text(encoding="utf-8")))
            met.write_text(f"replaced under part {len(read)}\n", encoding="utf-8")
        return engine.RawRun(binary=fake, returncode=0, out_text=inp_text)

    monkeypatch.setattr(engine, "execute", stub)
    raws = engine.execute_parts(
        ["part 1", "part 2", "part 3"], plotfiles={}, met_paths={"met.sfc": met}, settings=settings
    )
    assert raws is not None and len(read) == 3
    assert {text for _, text in read} == {"first generation\n"}
    assert len({path for path, _ in read}) == 1 and read[0][0] != met
    assert not read[0][0].exists()  # the copy lasts as long as the run and no longer

    with engine.met_snapshot({"met.sfc": met}) as held:
        assert held["met.sfc"].read_text(encoding="utf-8") == "replaced under part 3\n"
        met.write_text("again\n", encoding="utf-8")
        assert held["met.sfc"].read_text(encoding="utf-8") == "replaced under part 3\n"
    with (
        pytest.raises(ValueError, match="escapes the scratch dir"),
        engine.met_snapshot({"../met.sfc": met}),
    ):
        pass


@pytest.mark.parametrize("parts", ["1", "4"])
def test_air_run_records_the_met_files_the_engine_read_not_what_is_there_afterwards(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, parts: str
) -> None:
    from watermark.cli import app

    settings = _settings(tmp_path)
    deck = _deck(tmp_path, "CO")
    sfc, pfl, provenance = _met(tmp_path, deck)
    (sfc.parent / runs.MET_MANIFEST_NAME).write_text(
        yaml.safe_dump(provenance.model_dump(mode="json")), encoding="utf-8"
    )
    fake = tmp_path / "aermod"
    fake.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    fake.chmod(0o755)
    monkeypatch.setenv("WATERMARK_SITE", "lima")
    monkeypatch.setenv("WATERMARK_AIR_RUNS_DIR", str(tmp_path / "runs"))
    monkeypatch.setenv("WATERMARK_AERMOD_BIN", str(fake))
    get_settings.cache_clear()
    before = {path.name: runs.sha256_file(path) for path in (sfc, pfl)}
    given: list[dict[str, str]] = []

    def replace_the_pair(met_paths: dict[str, Path]) -> None:
        """What a concurrent `air met` does, while AERMOD is running."""
        given.append({name: runs.sha256_file(path) for name, path in met_paths.items()})
        assert not any(path.parent == sfc.parent for path in met_paths.values())
        for path in (sfc, pfl):
            path.write_text("another generation of the meteorology\n", encoding="utf-8")

    def parts_stub(
        inp_texts: Sequence[str], *, met_paths: dict[str, Path], **_: Any
    ) -> list[engine.RawRun]:
        replace_the_pair(met_paths)
        return list(_split_run(deck, "CO", tmp_path, len(inp_texts)).parts)

    def one_stub(inp_text: str, *, met_paths: dict[str, Path], **_: Any) -> engine.RawRun:
        replace_the_pair(met_paths)
        return _raw(deck, "CO", tmp_path)

    monkeypatch.setattr(engine, "execute_parts", parts_stub)
    monkeypatch.setattr(engine, "execute", one_stub)
    try:
        result = CliRunner().invoke(
            app, ["air", "run", "--pollutant", "CO", "--met-dir", str(sfc.parent), "--parts", parts]
        )
        assert result.exit_code == 0, result.output
        made = runs.load_committed_run("CO", settings)
    finally:
        get_settings.cache_clear()
    assert made is not None and given == [before]
    recorded = {f.name: f.sha256 for f in (made[0].met.surface_file, made[0].met.profile_file)}
    assert recorded == before
    assert recorded != {path.name: runs.sha256_file(path) for path in (sfc, pfl)}


def test_air_run_splits_by_default_and_takes_parts_as_an_operator_option(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from watermark.cli import app

    settings = _settings(tmp_path)
    deck = _deck(tmp_path, "CO")
    sfc, _, provenance = _met(tmp_path, deck)
    (sfc.parent / runs.MET_MANIFEST_NAME).write_text(
        yaml.safe_dump(provenance.model_dump(mode="json")), encoding="utf-8"
    )
    fake = tmp_path / "aermod"
    fake.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    fake.chmod(0o755)
    monkeypatch.setenv("WATERMARK_SITE", "lima")
    monkeypatch.setenv("WATERMARK_AIR_RUNS_DIR", str(tmp_path / "runs"))
    monkeypatch.setenv("WATERMARK_AERMOD_BIN", str(fake))
    get_settings.cache_clear()
    asked: list[int] = []

    def parts_stub(inp_texts: Sequence[str], **_: Any) -> list[engine.RawRun]:
        asked.append(len(inp_texts))
        executed = _split_run(deck, "CO", tmp_path, len(inp_texts))
        assert executed.plan.inp_texts == tuple(inp_texts)
        return list(executed.parts)

    def one_stub(inp_text: str, **_: Any) -> engine.RawRun:
        asked.append(1)
        assert inp_text == deck.inp_text
        return _raw(deck, "CO", tmp_path)

    monkeypatch.setattr(engine, "execute_parts", parts_stub)
    monkeypatch.setattr(engine, "execute", one_stub)
    monkeypatch.setattr(split.os, "cpu_count", lambda: 6)
    runner = CliRunner()
    args = ["air", "run", "--pollutant", "CO", "--met-dir", str(sfc.parent)]
    try:
        default = runner.invoke(app, args)
        assert default.exit_code == 0, default.output
        assert asked == [6]  # 8, capped by the machine's cores
        assert "6 executions of" in default.output and "of wall clock" in default.output
        made = runs.load_committed_run("CO", settings)
        assert made is not None and len(made[0].parts) == 6
        plotfiles = {p.name: p.sha256 for p in made[0].plotfiles}

        single = runner.invoke(app, [*args, "--parts", "1"])
        assert single.exit_code == 0, single.output
        assert asked == [6, 1] and "one execution" in single.output
        again = runs.load_committed_run("CO", settings)
        assert again is not None and again[0].parts == []
        # The rows do not depend on the option.
        assert {p.name: p.sha256 for p in again[0].plotfiles} == plotfiles

        refused = runner.invoke(app, [*args, "--parts", "30"])
        assert refused.exit_code == 1 and asked == [6, 1]
        assert "cannot be run in 30 parts" in refused.output and "--parts 1" in refused.output
    finally:
        get_settings.cache_clear()
