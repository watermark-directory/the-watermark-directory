"""Separate translation, row formation, hall separation, bearing and hub placement."""

import math
from dataclasses import dataclass, replace
from typing import Literal

from pydantic import BaseModel, ConfigDict

from watermark.air.aermod.inp import source_pathway
from watermark.air.aermod.model import AermodSource
from watermark.air.aermod.screening import ScreeningDeck

Placement = Literal[
    "ew",
    "ns",
    "north-ew",
    "north-ns",
    "north",
    "spread",
    "north-spread",
    "compact",
    "apart",
    "turned",
    "north-compact",
    "north-apart",
    "north-turned",
]
ROW_CASES: tuple[Placement, ...] = (
    "compact",
    "apart",
    "turned",
    "north-compact",
    "north-apart",
    "north-turned",
)
CASES: tuple[Placement, ...] = ("north", "spread", "north-spread")

AXIS_CASES: tuple[Placement, ...] = ("ew", "ns", "north-ew", "north-ns")
ALL_CASES = (*CASES, *ROW_CASES, *AXIS_CASES)


class RowGeometry(BaseModel):
    """Dimensions of the counterfactual controls in local model coordinates."""

    model_config = ConfigDict(extra="forbid")
    per_row: int
    compact_gap_m: float
    pitch_m: float
    angle_deg: float
    centers_m: list[tuple[float, float]]
    hub_move_m: float


@dataclass(frozen=True)
class PlacementDesign:
    north_m: float
    east_m: float
    grid: ScreeningDeck
    rows: ScreeningDeck

    def geometry(self) -> RowGeometry:
        target = self.deck("spread")
        size = target.layout.columns
        main = target.sources[:-1]
        first, last = main[0], main[size - 1]
        dx, dy = last.x_m - first.x_m, last.y_m - first.y_m
        centers = []
        for j in range(target.layout.rows):
            row = main[j * size : (j + 1) * size]
            centers.append(
                (round(sum(p.x_m for p in row) / size, 2), round(sum(p.y_m for p in row) / size, 2))
            )
        a, b = self.grid.sources[-1], target.sources[-1]
        return RowGeometry(
            per_row=size,
            compact_gap_m=self.grid.layout.spacing_m.value,
            pitch_m=round(math.hypot(dx, dy) / (size - 1), 2),
            angle_deg=round(math.degrees(math.atan2(dy, dx)), 2),
            centers_m=centers,
            hub_move_m=round(math.hypot(a.x_m - b.x_m, a.y_m - b.y_m), 2),
        )

    def _row_deck(self, case: Placement) -> ScreeningDeck:
        """Hold the grid hub fixed until the final step, at each northing."""
        north = case.startswith("north-")
        step = case.removeprefix("north-")
        base = self.deck("north") if north else self.grid
        target = self.deck("north-spread" if north else "spread")
        groups = target.layout.rows
        size = target.layout.columns
        main = target.sources[:-1]
        if (
            groups * size != len(main)
            or size < 2
            or target.auxiliary_ids != [target.sources[-1].src_id]
        ):
            raise ValueError("Expected equal rows and a trailing hub")
        x = sum(p.x_m for p in main) / len(main)
        y = sum(p.y_m for p in main) / len(main)
        gap = self.grid.layout.spacing_m.value
        sources = []
        for j in range(groups):
            row = main[j * size : (j + 1) * size]
            cx = sum(p.x_m for p in row) / size
            cy = sum(p.y_m for p in row) / size
            rx, ry = cx, cy
            # Use the same per-engine coordinates as the two endpoints on each axis.
            if step in ("compact", "ns"):
                cx = x
            if step in ("compact", "ew"):
                cy = y + (j - (groups - 1) / 2) * gap
            for point in row:
                if step == "turned":
                    sources.append(point)
                else:
                    dx = math.copysign(math.hypot(point.x_m - rx, point.y_m - ry), point.x_m - rx)
                    sources.append(
                        point.model_copy(update={"x_m": round(cx + dx, 2), "y_m": round(cy, 2)})
                    )
        sources.append(base.sources[-1])
        if len({(p.x_m, p.y_m) for p in sources}) != len(sources):
            raise ValueError("Overlapping placement controls")
        return self._replace_sources(self.rows, case, sources)

    def deck(self, case: Placement) -> ScreeningDeck:
        """Translate the whole template, including its auxiliary generator."""
        if case in ROW_CASES or case in AXIS_CASES:
            return self._row_deck(case)
        if case not in CASES:
            raise ValueError("Unknown placement experiment")
        template = self.grid if case == "north" else self.rows
        dx = 0.0 if case == "north" else -self.east_m
        dy = {"north": self.north_m, "spread": -self.north_m, "north-spread": 0.0}[case]
        sources = [
            s.model_copy(update={"x_m": round(s.x_m + dx, 2), "y_m": round(s.y_m + dy, 2)})
            for s in template.sources
        ]
        return self._replace_sources(template, case, sources)

    @staticmethod
    def _replace_sources(
        template: ScreeningDeck, case: Placement, sources: list[AermodSource]
    ) -> ScreeningDeck:
        original = source_pathway(template.sources)
        if template.inp_text.count(original) != 1:
            raise ValueError("Cannot identify placement source pathway")
        text = template.inp_text.replace(original, source_pathway(sources))
        text = text.replace("Watermark AERMOD screening:", f"Placement experiment {case}:")
        return replace(template, sources=sources, inp_text=text)


def placement_design(grid: ScreeningDeck, rows: ScreeningDeck) -> PlacementDesign:
    """Use the center of equal-rate main engines, independent of pollutant."""
    if grid.terrain or rows.terrain or grid.auxiliary_ids != rows.auxiliary_ids:
        raise ValueError("Placement comparison needs matching flat decks")
    for a, b in zip(grid.sources, rows.sources, strict=True):
        if a.model_copy(update={"x_m": b.x_m, "y_m": b.y_m}) != b:
            raise ValueError("Only positions may change in placement experiments")
    main = [
        (a, b)
        for a, b in zip(grid.sources, rows.sources, strict=True)
        if a.src_id not in grid.auxiliary_ids
    ]
    if not main or len({a.emission_g_s.value for a, _ in main}) != 1:
        raise ValueError("Expected equal-rate main engines")
    return PlacementDesign(
        north_m=round(sum(b.y_m - a.y_m for a, b in main) / len(main), 2),
        east_m=round(sum(b.x_m - a.x_m for a, b in main) / len(main), 2),
        grid=grid,
        rows=rows,
    )
