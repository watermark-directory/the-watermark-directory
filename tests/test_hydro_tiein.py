"""#2090 — the BOSC-1A sanitary tie-in, georeferenced and screened against Lima's overflow inventory.

These pin the figures the committed finding (data/extracted/lima/cole-st-drainage-tie-in.md)
quotes, so the prose cannot drift from the arithmetic, and guard the evidentiary limits the
screen must always carry.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from watermark.config import Settings
from watermark.hydrology.tiein import (
    OPEN_ITEMS,
    ControlPoint,
    fit_similarity,
    load_overflow_inventory,
    load_tie_in,
    screen_tie_in,
)

REPO = Path(__file__).resolve().parents[1]
DATA = REPO / "data"
FINDING = DATA / "extracted/lima/cole-st-drainage-tie-in.md"


@pytest.fixture(scope="module")
def screen():  # type: ignore[no-untyped-def]
    return screen_tie_in(Settings(data_dir=DATA))


def test_similarity_fit_recovers_a_known_transform() -> None:
    # 2 ft/px, rotated 90 degrees, shifted — synthetic, exact.
    def sp(x: float, y: float) -> tuple[float, float]:
        z = 2j * complex(x, -y) + complex(1000, 5000)
        return z.real, z.imag

    pts = []
    for i, (x, y) in enumerate([(0, 0), (100, 0), (0, 50)]):
        e, n = sp(x, y)
        pts.append(ControlPoint(id=str(i), northing_ft=n, easting_ft=e, pixel_x=x, pixel_y=y))
    fit = fit_similarity(pts)
    assert fit.ft_per_pixel == pytest.approx(2.0)
    assert fit.rotation_deg == pytest.approx(90.0)
    assert fit.max_residual_ft == pytest.approx(0.0, abs=1e-6)
    assert fit.to_state_plane(30, 20) == pytest.approx(sp(30, 20))


def test_fit_needs_two_points() -> None:
    with pytest.raises(ValueError):
        fit_similarity([ControlPoint(id="x", northing_ft=0, easting_ft=0, pixel_x=0, pixel_y=0)])


def test_the_plan_sets_own_control_closes(screen) -> None:  # type: ignore[no-untyped-def]
    # The index map is 1" = 300' and the render 200 DPI: the fitted scale must agree with the
    # printed scale, and three surveyed points must close to a few feet, or the measurements are bad.
    assert screen.scale_check_ratio == pytest.approx(1.0, abs=0.005)
    assert screen.fit.max_residual_ft < 5.0
    assert abs(screen.fit.rotation_deg) < 0.5


def test_tie_in_location_and_distances(screen) -> None:  # type: ignore[no-untyped-def]
    assert screen.structure == "47"
    assert screen.latitude == pytest.approx(40.78764, abs=0.0003)
    assert screen.longitude == pytest.approx(-84.12326, abs=0.0004)
    assert screen.outfall_037.distance_mi == pytest.approx(3.10, abs=0.02)
    assert screen.nearest_overflow_station == "333"
    assert screen.northernmost_overflow_station == "333"
    assert screen.nearest_overflow.distance_mi == pytest.approx(0.98, abs=0.02)
    assert screen.north_of_all_overflows_ft > 10 * screen.tolerance_ft
    assert screen.beyond_tolerance_of_every_overflow
    assert screen.american_bath_wwtp.distance_mi == pytest.approx(0.45, abs=0.02)
    assert screen.lima_wwtp.distance_mi == pytest.approx(4.47, abs=0.02)


def test_screen_always_carries_its_open_items(screen) -> None:  # type: ignore[no-untyped-def]
    # A tie-in is not a drainage conclusion: the route past 47 and the missing basin polygon must
    # ride on every result, so no caller can quote the distances without them.
    assert screen.open_items == list(OPEN_ITEMS)
    joined = " ".join(screen.open_items)
    assert "past structure 47" in joined
    assert "basin boundary" in joined
    assert all(item.startswith("[open]") for item in screen.open_items)


def test_overflow_inventory_shape() -> None:
    inv = load_overflow_inventory(DATA).overflow_inventory
    assert inv.npdes_id == "OH0026069"
    kinds = [p.kind for p in inv.points]
    assert kinds.count("constructed_sso") == 34
    assert kinds.count("cso") == 20  # CSO 003 printed twice, kept as printed
    assert len({p.station for p in inv.points if p.kind == "cso"}) == 19
    o037 = next(p for p in inv.points if p.station == "037")
    assert (o037.latitude, o037.longitude) == (40.744167, -84.137778)
    # Every row cites the page it came from, and every page cited was read from the image.
    tie = load_tie_in(DATA)
    assert tie.georeference.control_points
    raw = load_overflow_inventory(DATA)
    assert {p.page for p in inv.points} <= set(raw.pages_read)


def test_finding_quotes_the_computed_figures(screen) -> None:  # type: ignore[no-untyped-def]
    text = FINDING.read_text(encoding="utf-8")
    assert f"{screen.nearest_overflow.distance_mi:.2f} mi" in text
    assert f"{screen.outfall_037.distance_mi:.2f} mi" in text
    assert f"{screen.american_bath_wwtp.distance_mi:.2f} mi" in text
    assert f"{screen.lima_wwtp.distance_mi:.2f} mi" in text
    assert f"{screen.latitude:.5f}" in text
    assert re.search(r"max residual \*\*1\.\d ft\*\*", text)
    # It is published as a negative at inference strength, never as verified.
    assert "negative, at `[inference]` strength" in text
