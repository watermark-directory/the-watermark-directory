"""Alternative hall dispatches. Keep the published permit-wide screen independent."""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from pathlib import Path

from watermark.air.aermod.inp import source_pathway
from watermark.air.aermod.screening import ScreeningDeck
from watermark.air.domain import air_domain_center
from watermark.config import Settings
from watermark.facility_plan import Ring

Point = tuple[float, float]


@dataclass(frozen=True)
class HallScenario:
    halls: tuple[str, ...]
    positions: tuple[Point, ...]
    hub_id: str
    hub: Point
    pitch: float
    assumptions: tuple[str, ...]

    def __post_init__(self) -> None:
        points = (*self.positions, self.hub)
        if len(set(points)) != len(points) or not all(
            math.isfinite(v) for pair in points for v in pair
        ):
            raise ValueError("Layout positions must be distinct finite coordinates")

    def root(self, settings: Settings) -> Path:
        """Keep production artifacts separate and honor isolated test and user run roots."""
        if settings.air_runs_dir is not None:
            return settings.air_runs_dir / "layouts" / f"{len(self.halls)}-hall"
        return settings.data_dir / "scenarios" / "air-layouts" / f"{len(self.halls)}-hall"

    def deck(self, base: ScreeningDeck) -> ScreeningDeck:
        """Keep meteorology, source rates, receptors, ranking and options identical."""
        n = len(self.positions)
        if (
            base.auxiliary_ids != [self.hub_id]
            or base.sources[-1].src_id != self.hub_id
            or base.fleet_units < n
            or base.terrain
        ):
            raise ValueError("Expected one separate hub after the hall fleet on flat terrain")
        points = (*self.positions, self.hub)
        sources = [
            s.model_copy(update={"x_m": x, "y_m": y})
            for s, (x, y) in zip([*base.sources[:n], base.sources[-1]], points, strict=True)
        ]
        original = source_pathway(base.sources)
        if base.inp_text.count(original) != 1:
            raise ValueError("Cannot identify source pathway")
        text = base.inp_text.replace(original, source_pathway(sources)).replace(
            f"{len(base.sources)} units", f"{n + 1} units, {len(self.halls)} hall layout"
        )
        layout = base.layout.model_copy(
            update={
                "units": n + 1,
                "rows": len(self.halls),
                "columns": n // len(self.halls),
                "unit_ids": [s.src_id for s in sources],
                "spacing_m": base.layout.spacing_m.model_copy(
                    update={
                        "value": self.pitch,
                        "citation": "Assumed along-row spacing on traced pad span. Hub modeled separately.",
                    }
                ),
            }
        )
        return replace(
            base,
            inp_text=text,
            sources=sources,
            layout=layout,
            fleet_units=n,
            fleet_rate_g_s=round(sum(s.emission_g_s.value for s in sources), 6),
        )


def bounds(points: Ring) -> tuple[int, int, int, int]:
    xs, ys = zip(*points, strict=True)
    return min(xs), min(ys), max(xs), max(ys)


def hall_scenarios(settings: Settings) -> list[HallScenario]:
    """Mirror equipmentRows in the cutaway, before camera projection."""
    from watermark.site.facility import build_facility_feed

    facilities = build_facility_feed(settings)
    if not facilities:
        return []
    plan = facilities[0].building_plan
    eq = facilities[0].equipment
    if not plan or not eq or not eq.hall_layout or not plan.registration or not plan.context_plan:
        return []
    layout = eq.hall_layout
    reg = plan.registration
    origin = air_domain_center(settings)
    if origin.basis != "facility_parcels":
        return []
    theta = math.radians(reg.bearing)
    c, s = math.cos(theta), math.sin(theta)

    # Match the registered parcel trace's degrees per sheet pixel, then use the
    # AERMOD receptor grid's own tangent-plane conversion about the parcel centroid.
    def project(x: float, y: float) -> Point:
        dx, dy = x - reg.origin[0], y - reg.origin[1]
        step = reg.metres_per_pixel / 111120
        lon = reg.longitude + step * (s * dx + c * dy) / math.cos(math.radians(reg.latitude))
        lat = reg.latitude + step * (c * dx - s * dy)
        return round((lon - origin.lon) * 111320 * math.cos(math.radians(origin.lat)), 2), round(
            (lat - origin.lat) * 111320, 2
        )

    (hub,) = [g for g in plan.context_plan.areas if g.possible_unit]
    if not hub.possible_unit:
        raise ValueError("No hub unit identified")
    west, north, east, south = bounds(hub.rings[0])
    proxy = project((west + east) / 2, (north + south) / 2)
    yard = next(g for g in plan.equipment if g.label == layout.generator_row)
    left, top, right, bottom = bounds([p for ring in yard.rings for p in ring])
    count = eq.generator_groups[layout.generator_groups[0]]
    pitch = (right - left) / count
    ref = plan.outlines[layout.reference_hall]
    x0, y0, x1, y1 = bounds(ref)
    halls = [(layout.reference_hall, ref)] + [(g.label, g.rings[0]) for g in plan.candidates]
    if {h for h, _ in halls} != set(layout.hall_evidence) or len(
        halls
    ) * count + 1 != eq.generators:
        raise ValueError("Hall groups do not reconcile to generator inventory")
    scenarios = []
    positions: list[Point] = []
    names: list[str] = []
    for name, ring in halls:
        x, y, u, v = bounds(ring)
        if (u - x, v - y) != (x1 - x0, y1 - y0):
            raise ValueError("Hall dimensions differ")
        names.append(name)
        positions.extend(
            project(left + (i + 0.5) * pitch + x - x0, (top + bottom) / 2 + y - y0)
            for i in range(count)
        )
        scenarios.append(
            HallScenario(
                tuple(names),
                tuple(positions),
                hub.possible_unit,
                proxy,
                math.dist(positions[0], positions[1]),
                (
                    reg.basis,
                    plan.context_plan.note,
                    f"{count} inferred generator positions evenly spaced across the span of "
                    f"{len(yard.rings)} traced pads per row. Offsets in metres east and north "
                    "of the grid origin are model inputs, not surveyed locations.",
                    *(f"{h} — {layout.hall_evidence[h]}" for h in names),
                    f"{hub.possible_unit} placed at the center of the proposed hub area as "
                    "a proxy. All included engines run continuously at permit load-point "
                    "rates with the same assumed stack parameters.",
                ),
            )
        )
    return scenarios
