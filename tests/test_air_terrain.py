"""AERMAP terrain for the screening deck (AQ-17 terrain half, #2112).

Hermetic: the committed NED fixture DEM (``air_settings``) and Lima's committed parcels; no
network and no AERMAP binary. The binary's output is stood in for by files written in AERMAP's
own record format (``RE DISCCART x y zelev zhill`` / ``SO LOCATION id POINT x y z``) at the UTM
coordinates the staging manifest gave it — exactly what the loader has to pair back.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml
from pyproj import Transformer

from tests.conftest import FIXTURES, REPO_ROOT
from watermark.air.aermod import dispersion as d
from watermark.air.aermod.ambient import _to_local_m, local_m_to_lonlat
from watermark.air.aermod.screening import build_screening_run
from watermark.air.aermod.terrain import (
    MANIFEST,
    RECEPTOR_OUTPUT,
    SOURCE_OUTPUT,
    TerrainMismatchError,
    parse_aermap_receptors,
    parse_aermap_sources,
    stage_screening_aermap,
)
from watermark.air.domain import air_domain_center
from watermark.config import Settings


@pytest.fixture(scope="module")
def staged(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Settings]:
    """One offline staging of Lima's screening deck, shared by the module (it samples ~3k points)."""
    settings = Settings(
        data_dir=REPO_ROOT / "data", air_offline=True, air_fixtures_dir=FIXTURES / "air"
    )
    out = tmp_path_factory.mktemp("aermap")
    stage_screening_aermap(out_dir=out, settings=settings)
    return out, settings


def _manifest(out: Path) -> list[dict[str, Any]]:
    return list(yaml.safe_load((out / MANIFEST).read_text(encoding="utf-8"))["points"])


def _fake_aermap(out: Path, *, drop_receptors: int = 0) -> None:
    """Write AERMAP-format outputs for the staged points (elevation from the UTM easting).

    As AERMAP writes them: the pathway id on the first record only, continuation lines after it
    (AERMAP User's Guide Figure 2-5).
    """
    pts = _manifest(out)
    rec = [p for p in pts if p["role"] == "receptor"]
    src = [p for p in pts if p["role"] == "source"]
    rec = rec[: len(rec) - drop_receptors]
    (out / RECEPTOR_OUTPUT).write_text(
        "RE ELEVUNIT METERS\n"
        + "".join(
            f"    DISCCART  {p['utm_x']:12.2f} {p['utm_y']:12.2f} "
            f"{250 + (p['utm_x'] % 7):8.2f} {270 + (p['utm_x'] % 7):8.2f}\n"
            for p in rec
        ),
        encoding="utf-8",
    )
    (out / SOURCE_OUTPUT).write_text(
        "SO ELEVUNIT METERS\n"
        + "".join(
            f"   LOCATION  {p['id']:<8} POINT  {p['utm_x']:12.2f} {p['utm_y']:12.2f} 251.50\n"
            for p in src
        ),
        encoding="utf-8",
    )


def test_deck_frame_inverse_round_trips(staged: tuple[Path, Settings]) -> None:
    _, settings = staged
    anchor = air_domain_center(settings)
    fwd = _to_local_m(anchor)
    for x, y in [(0.0, 0.0), (2500.0, -2500.0), (-1234.5, 987.6)]:
        lon, lat = local_m_to_lonlat(anchor, x, y)
        bx, by = fwd(lon, lat)  # type: ignore[operator]
        assert (bx, by) == pytest.approx((x, y), abs=1e-6)


def test_staging_writes_every_receptor_and_source_once(staged: tuple[Path, Settings]) -> None:
    out, settings = staged
    deck = build_screening_run(settings=settings)
    assert deck is not None and deck.grid is not None
    pts = _manifest(out)
    sources = [p for p in pts if p["role"] == "source"]
    receptors = [p for p in pts if p["role"] == "receptor"]
    assert [p["id"] for p in sources] == [s.src_id for s in deck.sources]
    assert len(receptors) >= deck.grid.nx * deck.grid.ny  # grid nodes, then fenceline
    control = (out / "aermap.inp").read_text(encoding="ascii")
    assert control.count("SO LOCATION") == len(sources)
    assert control.count("RE DISCCART") == len(receptors)


def test_each_point_is_reprojected_not_offset(staged: tuple[Path, Settings]) -> None:
    out, settings = staged
    anchor = air_domain_center(settings)
    tf = Transformer.from_crs("EPSG:4326", f"EPSG:{settings.hydro_utm_epsg}", always_xy=True)
    ax, ay = tf.transform(anchor.lon, anchor.lat)
    corner = max(
        (p for p in _manifest(out) if p["role"] == "receptor"),
        key=lambda p: p["deck_x"] + p["deck_y"],
    )
    ux, uy = tf.transform(*local_m_to_lonlat(anchor, corner["deck_x"], corner["deck_y"]))
    assert (corner["utm_x"], corner["utm_y"]) == pytest.approx((ux, uy), abs=0.06)
    # Grid north is not true north here: translating the deck frame onto UTM would put the
    # corner tens of metres away from where it is — the reason for per-point projection.
    shifted = (ax + corner["deck_x"], ay + corner["deck_y"])
    assert max(abs(shifted[0] - ux), abs(shifted[1] - uy)) > 50


def test_aermap_output_turns_the_deck_to_elevated_terrain(
    staged: tuple[Path, Settings], tmp_path: Path
) -> None:
    out, settings = staged
    run = tmp_path / "run"
    run.mkdir()
    for name in (MANIFEST, "aermap.inp"):
        (run / name).write_bytes((out / name).read_bytes())
    _fake_aermap(run)
    flat = build_screening_run(settings=settings)
    deck = build_screening_run(settings=settings, terrain_dir=run)
    assert flat is not None and deck is not None and deck.terrain is not None
    lines = deck.inp_text.splitlines()
    assert any(ln.startswith("CO MODELOPT") and ln.endswith(" ELEV") for ln in lines)
    re_block = lines[lines.index("RE STARTING") : lines.index("RE FINISHED")]
    assert re_block[1] == "RE ELEVUNIT METERS"  # AERMAP's unit card opens the pathway
    assert not any("GRIDCART" in ln for ln in re_block)
    disc = [ln.split() for ln in re_block if ln.startswith("RE DISCCART")]
    assert len(disc) == len(deck.terrain.receptors)
    assert all(len(t) == 6 for t in disc)  # x y zelev zhill
    # The same receptor positions as the flat deck: plotfiles and the field still line up.
    flat_grid = flat.grid
    assert flat_grid is not None and deck.grid == flat_grid
    assert {(float(t[2]), float(t[3])) for t in disc} >= {
        (flat_grid.x0_m, flat_grid.y0_m),
        (flat_grid.x0_m + (flat_grid.nx - 1) * flat_grid.dx_m, flat_grid.y0_m),
    }
    assert all(s.base_elev_m == 251.5 for s in deck.sources)
    assert all(ln.endswith(" 251.5") for ln in lines if ln.startswith("SO LOCATION"))


def test_a_partial_aermap_output_is_refused_not_padded(
    staged: tuple[Path, Settings], tmp_path: Path
) -> None:
    out, settings = staged
    run = tmp_path / "partial"
    run.mkdir()
    (run / MANIFEST).write_bytes((out / MANIFEST).read_bytes())
    _fake_aermap(run, drop_receptors=1)
    with pytest.raises(TerrainMismatchError, match="1 staged receptor"):
        build_screening_run(settings=settings, terrain_dir=run)


def test_a_deck_the_staging_never_saw_is_refused(
    staged: tuple[Path, Settings], tmp_path: Path
) -> None:
    out, settings = staged
    run = tmp_path / "other"
    run.mkdir()
    (run / MANIFEST).write_bytes((out / MANIFEST).read_bytes())
    _fake_aermap(run)
    # A finer grid has nodes the staging never placed.
    with pytest.raises(TerrainMismatchError, match="never staged"):
        build_screening_run(settings=settings, terrain_dir=run, grid_spacing_m=50.0)


def test_no_aermap_output_is_refused_with_the_next_step(
    staged: tuple[Path, Settings], tmp_path: Path
) -> None:
    out, settings = staged
    run = tmp_path / "unrun"
    run.mkdir()
    (run / MANIFEST).write_bytes((out / MANIFEST).read_bytes())
    with pytest.raises(TerrainMismatchError, match="run the AERMAP binary"):
        build_screening_run(settings=settings, terrain_dir=run)


def test_parsers_read_aermap_records_and_skip_the_rest() -> None:
    rec = parse_aermap_receptors(
        "RE ELEVUNIT METERS\n** comment\n   RE DISCCART  236446.60 4520792.80   250.10   262.00\n"
    )
    assert rec == [(236446.6, 4520792.8, 250.1, 262.0)]
    src = parse_aermap_sources("SO ELEVUNIT METERS\nSO LOCATION  P001  POINT  1.0 2.0 251.5\n")
    assert src == {"P001": (1.0, 2.0, 251.5)}


def test_caveat_says_which_terrain_the_deck_models(
    staged: tuple[Path, Settings], tmp_path: Path
) -> None:
    out, settings = staged
    flat = build_screening_run(settings=settings)
    assert flat is not None
    assert "Terrain is FLAT" in d._terrain_caveat(flat)
    assert "air aermap --screening" in d._terrain_caveat(flat)
    run = tmp_path / "cav"
    run.mkdir()
    (run / MANIFEST).write_bytes((out / MANIFEST).read_bytes())
    _fake_aermap(run)
    elev = build_screening_run(settings=settings, terrain_dir=run)
    assert elev is not None
    text = d._terrain_caveat(elev)
    assert "Terrain is ELEV" in text and "AERMAP" in text and "[derived]" in text


# --- review fixes (#2236) ---------------------------------------------------------------------


def test_staged_runstream_names_aermaps_own_keywords_and_has_its_dem(
    staged: tuple[Path, Settings],
) -> None:
    out, _ = staged
    control = (out / "aermap.inp").read_text(encoding="ascii")
    # OU takes RECEPTOR and SOURCLOC only (User's Guide §3.5); SOURCE is not a keyword.
    assert "OU SOURCLOC  aermap_sources.src" in control
    assert "OU SOURCE " not in control
    assert "CO TERRHGTS  EXTRACT" in control
    dem = next(ln.split()[2] for ln in control.splitlines() if ln.startswith("CO DATAFILE"))
    assert (out / dem).is_file()  # AERMAP opens DATAFILE where it runs: here


def test_restaging_discards_the_previous_aermap_output(
    staged: tuple[Path, Settings], tmp_path: Path
) -> None:
    _, settings = staged
    run = tmp_path / "restage"
    stage_screening_aermap(out_dir=run, settings=settings)
    _fake_aermap(run)
    assert build_screening_run(settings=settings, terrain_dir=run) is not None
    stage_screening_aermap(out_dir=run, settings=settings)
    assert not (run / RECEPTOR_OUTPUT).exists() and not (run / SOURCE_OUTPUT).exists()
    with pytest.raises(TerrainMismatchError, match="run the AERMAP binary"):
        build_screening_run(settings=settings, terrain_dir=run)


def test_moved_sources_are_refused_even_with_the_same_ids(
    staged: tuple[Path, Settings], tmp_path: Path
) -> None:
    out, settings = staged
    run = tmp_path / "moved"
    run.mkdir()
    (run / MANIFEST).write_bytes((out / MANIFEST).read_bytes())
    _fake_aermap(run)
    with pytest.raises(TerrainMismatchError, match="source"):
        build_screening_run(settings=settings, terrain_dir=run, spacing_m=30.0)


def test_receptors_sharing_a_metre_bucket_each_get_their_own_row(tmp_path: Path) -> None:
    from watermark.air.aermod.terrain import _match

    rows: list[tuple[float, ...]] = [(100.2, 200.2, 1.0, 9.0), (100.4, 200.4, 2.0, 8.0)]
    got = {(100, 200): rows}
    assert _match((100.4, 200.4), got) == rows[1]
    assert _match((100.2, 200.2), got) == rows[0]


def test_parsers_read_aermaps_continuation_records() -> None:
    rec = parse_aermap_receptors(
        "RE ELEVUNIT METERS\n    DISCCART   236446.60  4520792.80   250.10   262.00\n"
    )
    assert rec == [(236446.6, 4520792.8, 250.1, 262.0)]
    src = parse_aermap_sources("SO ELEVUNIT METERS\n   LOCATION  P001  POINT  1.0 2.0 251.5\n")
    assert src == {"P001": (1.0, 2.0, 251.5)}
