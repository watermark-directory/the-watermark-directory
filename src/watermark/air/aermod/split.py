"""Run one AERMOD deck as several executions, one per subset of its receptors.

AERMOD is single-threaded, and a published deck is the better part of an hour of one core:
115-197 sources times about 3,000 receptors times 8,760 hours, all of it inside the per-receptor
loop. In the published configuration a receptor's concentration does not depend on which other
receptors the deck holds, so the same deck with its ``RE`` pathway narrowed to a subset computes
those receptors' rows — and ``N`` such decks run side by side, one core each.

What is split is the **receptor list and nothing else**. Every line outside ``RE STARTING`` …
``RE FINISHED`` is copied byte for byte, so each execution reads the same sources, meteorology
and options. The rows are then put back in the order one execution would have written them.

* **The grid keeps its network.** Part ``k`` takes grid rows ``k, k+N, k+2N…`` as a ``GRIDCART``
  of the deck's own network id with a wider Y increment. Rewriting grid nodes as ``DISCCART``
  would compute the same numbers but blank the plotfile's ``NET ID`` column, and the row would
  no longer be the row an unsplit run writes.
* **Interleaved rows, not bands**, so each part holds receptors at every distance from the
  stacks and the parts take about as long as each other.
* **The discrete receptors are dealt in contiguous runs**, each next one to whichever part holds
  fewest receptors so far, so the parts hold equal counts and concatenating the runs in part
  order restores the deck's order.

That a subset reproduces the whole is **measured, not documented by AERMOD** (``docs/AERMOD.md``
has the numbers): on the published decks a split run's merged plotfiles are the unsplit run's.
It was measured for a FLAT deck of one ``GRIDCART … XYINC`` network plus ``DISCCART x y``
receptors. Residential runs explicitly opt into a discrete-only pathway. They distribute
successive coordinates round-robin across parts and restore the inventory order on merge.
"""

from __future__ import annotations

import os
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from watermark.air.aermod.engine import RawRun, WarningMessage

# How many executions `watermark air run` splits a deck into by default: the performance cores of
# the machines these runs are made on. Not a modelling choice — the rows do not depend on it — so
# it is an operator option (`--parts`), capped by the cores the machine has.
DEFAULT_PARTS = 8

_NUM = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
_XYINC_RE = re.compile(
    rf"^RE GRIDCART (\S+) XYINC ({_NUM}) (\d+) ({_NUM}) ({_NUM}) (\d+) ({_NUM})$"
)
_GRID_BRACKET_RE = re.compile(r"^RE GRIDCART (\S+) (STA|END)$")
_DISCCART_RE = re.compile(rf"^RE DISCCART ({_NUM}) ({_NUM})$")
_TOTAL_RE = re.compile(r"(FOR A TOTAL OF)(\s*\d+)(\s+RECEPTORS)")
# The run's date ends a plotfile's first header line and its time ends the second.
_RUN_STAMP_RE = re.compile(r"\s+(?:\d{2}/\d{2}/\d{2}|\d{2}:\d{2}:\d{2})$")
# A plotfile prints coordinates to five decimals (``F13.5``).
_COORD_TOLERANCE_M = 1e-5

Coord = tuple[float, float]


class SplitError(ValueError):
    """A deck that cannot be split, or parts that do not add up to the deck they were cut from."""


@dataclass(frozen=True)
class SplitPlan:
    """One deck cut into ``len(inp_texts)`` decks, and how their rows go back together."""

    inp_text: str  # the deck that was split, verbatim
    inp_texts: tuple[str, ...]  # one deck per part: ``inp_text`` with a narrower ``RE`` pathway
    # Each part's receptors in the order AERMOD writes them (its grid rows, then its discrete).
    coords: tuple[tuple[Coord, ...], ...]
    # The unsplit deck's receptor order, as (part, row within that part's plotfile).
    order: tuple[tuple[int, int], ...]

    @property
    def parts(self) -> int:
        return len(self.inp_texts)

    @property
    def receptors(self) -> int:
        return len(self.order)


@dataclass(frozen=True)
class SplitRun:
    """The executions of one :class:`SplitPlan`, in part order."""

    plan: SplitPlan
    parts: tuple[RawRun, ...]


def default_parts() -> int:
    """:data:`DEFAULT_PARTS`, or the machine's core count when it has fewer."""
    return max(1, min(DEFAULT_PARTS, os.cpu_count() or 1))


def _deal(held: list[int], discrete: int) -> list[int]:
    """How many of ``discrete`` receptors each part takes: each to the part holding fewest."""
    counts = [0] * len(held)
    for _ in range(discrete):
        k = min(range(len(counts)), key=lambda j: (held[j] + counts[j], j))
        counts[k] += 1
    return counts


def _grid_coords(m: re.Match[str]) -> list[Coord]:
    """The nodes of one ``GRIDCART … XYINC`` line, row by row from its origin (AERMOD's order)."""
    x0, nx, dx = float(m.group(2)), int(m.group(3)), float(m.group(4))
    y0, ny, dy = float(m.group(5)), int(m.group(6)), float(m.group(7))
    return [(x0 + i * dx, y0 + j * dy) for j in range(ny) for i in range(nx)]


def plan_split(inp_text: str, parts: int, *, discrete_only: bool = False) -> SplitPlan:
    """Cut ``inp_text`` into ``parts`` decks that differ only in which receptors they hold.

    By default require one GRIDCART XYINC network followed by optional DISCCART
    lines, with at least two grid rows per part. With discrete_only, require only
    distinct DISCCART x y points. Both modes reject elevation-bearing records.
    """
    if parts < 2:
        raise SplitError(f"a split needs at least 2 parts, not {parts}")
    lines = inp_text.splitlines(keepends=True)
    marks = [" ".join(line.split()) for line in lines]
    if marks.count("RE STARTING") != 1 or marks.count("RE FINISHED") != 1:
        raise SplitError("the deck's RE pathway is not one RE STARTING … RE FINISHED block")
    start, end = marks.index("RE STARTING"), marks.index("RE FINISHED")
    if end < start:
        raise SplitError("the deck's RE pathway is not one RE STARTING … RE FINISHED block")

    grid: re.Match[str] | None = None
    brackets: list[str] = []
    discrete: list[str] = []  # the DISCCART lines, verbatim
    discrete_xy: list[Coord] = []
    for mark, line in zip(marks[start + 1 : end], lines[start + 1 : end], strict=True):
        if m := _XYINC_RE.match(mark):
            if grid is not None or discrete:
                raise SplitError(
                    "the RE pathway is not one GRIDCART network ahead of its DISCCART lines"
                )
            grid = m
        elif m := _DISCCART_RE.match(mark):
            discrete.append(line)
            discrete_xy.append((float(m.group(1)), float(m.group(2))))
        elif (m := _GRID_BRACKET_RE.match(mark)) and not discrete:
            brackets.append(f"{m.group(2)} {m.group(1)}")
        else:
            raise SplitError(f"the RE pathway holds a line this split does not handle: {mark!r}")
    if discrete_only:
        if grid or brackets or len(discrete) < parts or len(set(discrete_xy)) != len(discrete):
            raise SplitError("Expected distinct DISCCART receptors only, at least one per part")
        return SplitPlan(
            inp_text=inp_text,
            inp_texts=tuple(
                "".join([*lines[: start + 1], *discrete[k::parts], *lines[end:]])
                for k in range(parts)
            ),
            coords=tuple(tuple(discrete_xy[k::parts]) for k in range(parts)),
            order=tuple((i % parts, i // parts) for i in range(len(discrete))),
        )
    if grid is None:
        raise SplitError("the RE pathway has no GRIDCART … XYINC network")
    net = grid.group(1)
    if brackets != [f"STA {net}", f"END {net}"]:
        raise SplitError(f"the RE pathway does not bracket network {net} with one STA and one END")
    x0, nx, dx = float(grid.group(2)), int(grid.group(3)), float(grid.group(4))
    y0, ny, dy = float(grid.group(5)), int(grid.group(6)), float(grid.group(7))
    if ny // parts < 2:
        raise SplitError(
            f"{parts} parts would leave a part with fewer than two of the grid's {ny} rows; "
            f"this grid splits into at most {ny // 2}"
        )

    rows = [len(range(k, ny, parts)) for k in range(parts)]
    dealt = _deal([n * nx for n in rows], len(discrete))
    starts = [sum(dealt[:k]) for k in range(parts)]
    newline = "\r\n" if lines[start].endswith("\r\n") else "\n"
    inp_texts: list[str] = []
    coords: list[tuple[Coord, ...]] = []
    for k in range(parts):
        xyinc = (
            f"RE GRIDCART {net} XYINC {x0:g} {nx} {dx:g} {y0 + k * dy:g} {rows[k]} {dy * parts:g}"
        )
        written = _XYINC_RE.match(xyinc)
        if written is None:  # pragma: no cover - the line was just built in that form
            raise SplitError(f"part {k + 1}'s grid line is not a GRIDCART XYINC line: {xyinc!r}")
        mine = slice(starts[k], starts[k] + dealt[k])
        body = [f"RE GRIDCART {net} STA", xyinc, f"RE GRIDCART {net} END"]
        inp_texts.append(
            "".join(
                [*lines[: start + 1], *(b + newline for b in body), *discrete[mine], *lines[end:]]
            )
        )
        # Read back from the line as written, so a number `:g` shortened cannot pass unseen.
        coords.append((*_grid_coords(written), *discrete_xy[mine]))
    order = [(r % parts, (r // parts) * nx + i) for r in range(ny) for i in range(nx)]
    order += [(k, rows[k] * nx + j) for k in range(parts) for j in range(dealt[k])]
    plan = SplitPlan(
        inp_text=inp_text, inp_texts=tuple(inp_texts), coords=tuple(coords), order=tuple(order)
    )
    # The parts must hold every receptor of the deck exactly once, in an order that restores it.
    if [plan.coords[k][i] for k, i in plan.order] != [*_grid_coords(grid), *discrete_xy]:
        raise SplitError(
            f"{parts} strided parts do not restore this deck's receptor list exactly (a grid "
            "origin or spacing the part decks cannot restate to the digit)"
        )
    return plan


def _plotfile_parts(text: str, where: str) -> tuple[list[str], list[str]]:
    """``(header lines, data rows)`` of a plotfile, each verbatim with its line ending."""
    header: list[str] = []
    rows: list[str] = []
    for line in text.splitlines(keepends=True):
        if line.lstrip().startswith("*"):
            if rows:
                raise SplitError(f"{where}: a header line follows the data rows")
            header.append(line)
        elif line.strip():
            rows.append(line if line.endswith("\n") else line + "\n")
    return header, rows


def _comparable(header: list[str]) -> list[str]:
    """A header with the things that differ between two executions of one deck taken out.

    The first two lines end in the run's date and its time; the ``FOR A TOTAL OF n RECEPTORS``
    line counts that execution's receptors. Everything else — the title, the versions, the
    options, the statistic, the format — must be the same in every part.
    """
    out = []
    for i, line in enumerate(header):
        body = _TOTAL_RE.sub(r"\1 n\3", line.rstrip())
        out.append(_RUN_STAMP_RE.sub("", body) if i < 2 else body)
    return out


def merge_plotfiles(plan: SplitPlan, texts: Sequence[str]) -> str:
    """The plotfile one execution of ``plan.inp_text`` writes, assembled from the parts' own.

    Every data row is a part's row, verbatim, in the unsplit deck's receptor order. The header
    is part 1's, with its receptor total restated for the whole deck: the one number in the
    result that no single execution printed. Raises :class:`SplitError` unless every part wrote
    exactly its receptors, in order, under the same header.
    """
    if len(texts) != plan.parts:
        raise SplitError(f"{len(texts)} plotfiles for a split into {plan.parts} parts")
    headers: list[list[str]] = []
    rows: list[list[str]] = []
    for k, text in enumerate(texts):
        where = f"part {k + 1} of {plan.parts}"
        header, data = _plotfile_parts(text, where)
        want = plan.coords[k]
        if len(data) != len(want):
            raise SplitError(
                f"{where} wrote {len(data)} rows; its deck holds {len(want)} receptors"
            )
        for total in _TOTAL_RE.finditer("".join(header)):
            if int(total.group(2)) != len(want):
                raise SplitError(
                    f"{where} states a total of {int(total.group(2))} receptors; its deck "
                    f"holds {len(want)}"
                )
        for i, (line, (x, y)) in enumerate(zip(data, want, strict=True)):
            cells = line.split()
            try:
                at = (float(cells[0]), float(cells[1]))
            except (IndexError, ValueError) as exc:
                raise SplitError(f"{where}: row {i + 1} is not a receptor row") from exc
            if abs(at[0] - x) > _COORD_TOLERANCE_M or abs(at[1] - y) > _COORD_TOLERANCE_M:
                raise SplitError(
                    f"{where}: row {i + 1} is the receptor at ({at[0]:g}, {at[1]:g}), where its "
                    f"deck has ({x:g}, {y:g})"
                )
        headers.append(header)
        rows.append(data)
    for k, header in enumerate(headers[1:], start=2):
        if _comparable(header) != _comparable(headers[0]):
            raise SplitError(
                f"part {k} of {plan.parts} wrote a different plotfile header from part 1: the "
                "executions did not run the same deck with the same engine"
            )

    def restate(match: re.Match[str]) -> str:
        width = len(match.group(2))
        total = str(plan.receptors)
        if len(total) >= width:  # AERMOD's field always leaves the separating blank
            raise SplitError(f"the header has no room for a total of {plan.receptors} receptors")
        return f"{match.group(1)}{total.rjust(width)}{match.group(3)}"

    head = [_TOTAL_RE.sub(restate, line) for line in headers[0]]
    return "".join([*head, *(rows[k][i] for k, i in plan.order)])


def merge_warning_messages(per_part: Sequence[Sequence[WarningMessage]]) -> list[WarningMessage]:
    """The warnings one execution of the whole deck reports, from each part's own listing.

    Every part repeats the warnings about the deck and the meteorology (an option noted, an
    averaging period short of valid hours), so a message is counted as often as the part that
    reports it most. A warning on the ``RE`` pathway is about a receptor line, which only the
    part holding that receptor reports, so those are summed. Messages are ``(pathway, code,
    text)``, in the order they are first met reading the parts in turn.
    """
    counts = [Counter(messages) for messages in per_part]
    merged: list[WarningMessage] = []
    seen: set[WarningMessage] = set()
    for messages in per_part:
        for message in messages:
            if message in seen:
                continue
            seen.add(message)
            each = [c[message] for c in counts]
            merged += [message] * (sum(each) if message[0] == "RE" else max(each))
    return merged
