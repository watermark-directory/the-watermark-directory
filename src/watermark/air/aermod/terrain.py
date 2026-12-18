"""AERMAP-processed terrain for the screening deck (AQ-17 terrain half, #2112).

The screening deck lives in a local frame: metres, true-north-aligned, about the facility anchor
(:func:`watermark.air.domain.air_domain_center`). AERMAP works in UTM, where grid north differs
from true north by the meridian convergence (about 2° at Lima). A single ``ANCHORXY`` offset
would rotate the grid against the DEM and misplace its corners by tens of metres, so the
round trip goes point by point instead:

1. :func:`stage_screening_aermap` takes every receptor (grid node and fenceline) and every
   source of the deck. It inverts the deck frame to lon/lat, projects each point to UTM, and
   writes AERMAP's runstream plus ``aermap-points.yaml``, a manifest pairing each point's deck
   coordinates with the UTM ones AERMAP is given.
2. The AERMAP binary runs in that directory. It writes ``aermap_receptors.rou``
   (``RE DISCCART x y zelev zhill``) and ``aermap_sources.src`` (``SO LOCATION id POINT x y z``).
3. :func:`load_screening_terrain` reads those outputs back and pairs them to deck points by the
   manifest's UTM coordinates.

**Nothing is filled in.** The hill-height scale only AERMAP can compute, so a deck carries
``TERRAIN ELEV`` only when every one of its receptors and sources has an AERMAP value. A partial
or mismatched set is refused, never padded. The bilinear DEM samples the staging step also
records are a reading aid, not a substitute for AERMAP's output.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

import yaml
from pyproj import Transformer

from watermark.air.aermod.ambient import local_m_to_lonlat
from watermark.air.aermod.model import AermodSource, ReceptorGrid
from watermark.config import Settings, get_settings
from watermark.logging import get_logger
from watermark.yamlio import safe_load

log = get_logger(__name__)

MANIFEST = "aermap-points.yaml"
RECEPTOR_OUTPUT = "aermap_receptors.rou"  # the OU RECEPTOR name the staged runstream asks for
SOURCE_OUTPUT = "aermap_sources.src"  # the OU SOURCLOC file

# UTM coordinates are written to AERMAP at 0.1 m and echoed back at that precision or finer, so
# a pairing within half a metre is exact for this purpose and cannot cross to a neighbour
# (receptors are at least 25 m apart).
_MATCH_TOL_M = 0.5


class TerrainMismatchError(ValueError):
    """AERMAP output that does not cover, or does not belong to, the deck being built."""


@dataclass(frozen=True)
class ScreeningTerrain:
    """AERMAP's elevations for one deck's points, keyed in the deck's own frame.

    ``receptors`` maps a deck ``(x, y)`` (rounded to the millimetre) to ``(zelev, zhill)``;
    ``sources`` maps a source id to its base elevation. Elevations are metres above sea level.
    """

    receptors: dict[tuple[float, float], tuple[float, float]]
    sources: dict[str, float]
    dem_source: str
    aermap_dir: str
    utm_epsg: int
    notes: list[str] = field(default_factory=list)


def _key(x: float, y: float) -> tuple[float, float]:
    return (round(x, 3), round(y, 3))


def grid_nodes(grid: ReceptorGrid) -> list[tuple[float, float]]:
    """Every node of a uniform grid, row by row from the south-west corner."""
    return [
        _key(grid.x0_m + i * grid.dx_m, grid.y0_m + j * grid.dy_m)
        for j in range(grid.ny)
        for i in range(grid.nx)
    ]


def deck_receptors(
    grid: ReceptorGrid, fenceline: list[tuple[float, float]]
) -> list[tuple[float, float]]:
    """The deck's receptors in order: grid nodes, then fenceline points not already a node."""
    out = grid_nodes(grid)
    seen = set(out)
    for x, y in fenceline:
        k = _key(x, y)
        if k not in seen:
            seen.add(k)
            out.append(k)
    return out


def stage_screening_aermap(
    *,
    out_dir: Path,
    settings: Settings | None = None,
    **deck_kwargs: Any,
) -> dict[str, Any]:
    """Stage an AERMAP run over a screening deck's own receptors and sources.

    Builds the deck (FLAT, as it stands without terrain), pulls the DEM around the deck's anchor,
    and writes ``aermap.inp``, ``aermap-elevations.yaml`` and the ``aermap-points.yaml`` manifest.
    Refuses (``ValueError``) when the site has no fleet, or when any point falls outside the DEM,
    because AERMAP would have no terrain to give it. Returns a summary of what was staged.
    """
    from watermark.air.aermod.screening import build_screening_run
    from watermark.air.connectors.aermap import write_aermap_inputs
    from watermark.air.connectors.ned import fetch_terrain, sample_points
    from watermark.air.domain import air_domain_center

    settings = settings or get_settings()
    deck = build_screening_run(settings=settings, **deck_kwargs)
    if deck is None or deck.grid is None:
        raise ValueError(f"site {settings.site!r} has no screening deck to stage terrain for")
    anchor = air_domain_center(settings)
    receptors = deck_receptors(deck.grid, deck.fenceline)
    points: list[tuple[str, str, float, float]] = [
        (s.src_id, "source", s.x_m, s.y_m) for s in deck.sources
    ]
    points += [(f"R{i:05d}", "receptor", x, y) for i, (x, y) in enumerate(receptors, start=1)]
    lonlat = {pid: local_m_to_lonlat(anchor, x, y) for pid, _, x, y in points}

    domain = fetch_terrain(center_lat=anchor.lat, center_lon=anchor.lon, settings=settings)
    elevations = sample_points(domain, [(pid, lat, lon) for pid, (lon, lat) in lonlat.items()])
    outside = [e.id for e in elevations if e.elevation_m is None]
    if outside:
        raise ValueError(
            f"{len(outside)} deck point(s) fall outside the DEM domain (e.g. {outside[:3]}); widen "
            "air_terrain_halfwidth_deg so AERMAP has terrain for every receptor"
        )
    epsg = settings.hydro_utm_epsg
    # A restage invalidates any earlier AERMAP output here: the point coordinates may be
    # unchanged while the DEM or domain is not, and the loader would otherwise accept the old
    # elevations as answers to the new inputs.
    for stale in (RECEPTOR_OUTPUT, SOURCE_OUTPUT):
        (out_dir / stale).unlink(missing_ok=True)
    staged = write_aermap_inputs(
        domain,
        elevations,
        out_dir=out_dir,
        site_label=settings.site,
        utm_epsg=epsg,
        source_ids={s.src_id for s in deck.sources},
    )
    tf = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    manifest = {
        "meta": {
            "subject": "AERMAP staging manifest for the AERMOD screening deck (AQ-17)",
            "site": settings.site,
            "utm_epsg": epsg,
            "dem_source": domain.source,
            "anchor": {"lat": anchor.lat, "lon": anchor.lon, "basis": anchor.basis},
            "note": (
                "Each point's deck (x, y) is the screening deck's local frame; utm_x/utm_y is "
                "what AERMAP is given, to 0.1 m. watermark pairs AERMAP's output back by these."
            ),
        },
        "points": [
            {
                "id": pid,
                "role": role,
                "deck_x": round(x, 3),
                "deck_y": round(y, 3),
                "utm_x": round(tf.transform(*lonlat[pid])[0], 1),
                "utm_y": round(tf.transform(*lonlat[pid])[1], 1),
            }
            for pid, role, x, y in points
        ],
    }
    (out_dir / MANIFEST).write_text(
        yaml.safe_dump(manifest, sort_keys=False, allow_unicode=True), encoding="utf-8"
    )
    log.info(
        "aermod.terrain.staged",
        site=settings.site,
        receptors=len(receptors),
        sources=len(deck.sources),
        out=str(out_dir),
    )
    return {
        "control_path": staged.control_path,
        "elevations_path": staged.elevations_path,
        "manifest_path": str(out_dir / MANIFEST),
        "receptors": len(receptors),
        "sources": len(deck.sources),
        "dem_source": domain.source,
        "utm_epsg": epsg,
    }


def _floats(tokens: list[str]) -> list[float] | None:
    try:
        return [float(t) for t in tokens]
    except ValueError:
        return None


def _record(line: str, pathway: str, keyword: str) -> list[str] | None:
    """The tokens after ``keyword`` on an AERMAP output record, or ``None``.

    AERMAP writes the pathway id only on its first record (``RE ELEVUNIT METERS``); the records
    after it are continuation lines without it (User's Guide Figure 2-5). Both forms are read.
    """
    tok = line.split()
    if tok[:1] == [pathway]:
        tok = tok[1:]
    return tok[1:] if tok[:1] == [keyword] else None


def parse_aermap_receptors(text: str) -> list[tuple[float, float, float, float]]:
    """``(x, y, zelev, zhill)`` from AERMAP's ``DISCCART`` receptor output records."""
    out: list[tuple[float, float, float, float]] = []
    for line in text.splitlines():
        rest = _record(line, "RE", "DISCCART")
        if rest is not None and len(rest) >= 4:
            vals = _floats(rest[:4])
            if vals is not None:
                out.append((vals[0], vals[1], vals[2], vals[3]))
    return out


def parse_aermap_sources(text: str) -> dict[str, tuple[float, float, float]]:
    """``{id: (x, y, zs)}`` from AERMAP's ``LOCATION id POINT x y zs`` source output records."""
    out: dict[str, tuple[float, float, float]] = {}
    for line in text.splitlines():
        rest = _record(line, "SO", "LOCATION")
        if rest is not None and len(rest) >= 5:
            vals = _floats(rest[2:5])
            if vals is not None:
                out[rest[0]] = (vals[0], vals[1], vals[2])
    return out


def _match(
    want: tuple[float, float], got: dict[tuple[int, int], list[tuple[float, ...]]]
) -> tuple[float, ...] | None:
    """The output row NEAREST ``want`` within ``_MATCH_TOL_M``, from its 1 m bucket and neighbours.

    A bucket keeps every row in it: receptors closer than a metre (a sub-metre grid) share one,
    and the first-found row would hand one receptor another's terrain.
    """
    bx, by = round(want[0]), round(want[1])
    best: tuple[float, ...] | None = None
    best_d = _MATCH_TOL_M
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for row in got.get((bx + dx, by + dy), []):
                ex, ey = abs(row[0] - want[0]), abs(row[1] - want[1])
                if ex <= _MATCH_TOL_M and ey <= _MATCH_TOL_M and max(ex, ey) <= best_d:
                    best, best_d = row, max(ex, ey)
    return best


def load_screening_terrain(
    aermap_dir: Path,
    *,
    receptors: list[tuple[float, float]],
    sources: list[AermodSource],
) -> ScreeningTerrain:
    """AERMAP's elevations for exactly these deck points, or :class:`TerrainMismatchError`.

    Every requested receptor and source must be in the staging manifest and must have a value in
    AERMAP's output. Extra points (a manifest staged for a larger deck) are ignored; a missing
    one is not, because a deck with ``TERRAIN ELEV`` and one receptor at a default 0 m would be
    a fabricated terrain.
    """
    manifest_path = aermap_dir / MANIFEST
    if not manifest_path.is_file():
        raise TerrainMismatchError(
            f"{aermap_dir} has no {MANIFEST}: stage it with `watermark air aermap --screening`"
        )
    doc = cast("dict[str, Any]", safe_load(manifest_path.read_text(encoding="utf-8")))
    meta = doc.get("meta") or {}
    by_deck = {
        _key(float(p["deck_x"]), float(p["deck_y"])): (float(p["utm_x"]), float(p["utm_y"]))
        for p in doc.get("points") or []
        if p.get("role") == "receptor"
    }
    src_utm = {
        str(p["id"]): (float(p["utm_x"]), float(p["utm_y"]))
        for p in doc.get("points") or []
        if p.get("role") == "source"
    }
    src_deck = {
        str(p["id"]): _key(float(p["deck_x"]), float(p["deck_y"]))
        for p in doc.get("points") or []
        if p.get("role") == "source"
    }
    outputs = {name: aermap_dir / name for name in (RECEPTOR_OUTPUT, SOURCE_OUTPUT)}
    missing_files = [n for n, p in outputs.items() if not p.is_file()]
    if missing_files:
        raise TerrainMismatchError(
            f"AERMAP output {missing_files} not found in {aermap_dir} — run the AERMAP binary "
            "on the staged aermap.inp first"
        )
    rec_rows = parse_aermap_receptors(outputs[RECEPTOR_OUTPUT].read_text(encoding="utf-8"))
    src_rows = parse_aermap_sources(outputs[SOURCE_OUTPUT].read_text(encoding="utf-8"))
    buckets: dict[tuple[int, int], list[tuple[float, ...]]] = {}
    for r in rec_rows:
        buckets.setdefault((round(r[0]), round(r[1])), []).append(r)

    out_rec: dict[tuple[float, float], tuple[float, float]] = {}
    unstaged: list[tuple[float, float]] = []
    unprocessed: list[tuple[float, float]] = []
    for x, y in receptors:
        k = _key(x, y)
        utm = by_deck.get(k)
        if utm is None:
            unstaged.append(k)
            continue
        row = _match(utm, buckets)
        if row is None:
            unprocessed.append(k)
            continue
        out_rec[k] = (row[2], row[3])
    out_src: dict[str, float] = {}
    bad_src: list[str] = []
    for s in sources:
        utm = src_utm.get(s.src_id)
        row = src_rows.get(s.src_id)
        # The same id at a different deck position (a different array spacing) is a different
        # point: its ground elevation was not computed here.
        if (
            src_deck.get(s.src_id) != _key(s.x_m, s.y_m)
            or utm is None
            or row is None
            or abs(row[0] - utm[0]) > _MATCH_TOL_M
            or abs(row[1] - utm[1]) > _MATCH_TOL_M
        ):
            bad_src.append(s.src_id)
            continue
        out_src[s.src_id] = row[2]
    if unstaged or unprocessed or bad_src:
        raise TerrainMismatchError(
            f"AERMAP terrain in {aermap_dir} does not cover this deck: {len(unstaged)} receptor(s) "
            f"were never staged, {len(unprocessed)} staged receptor(s) have no AERMAP output, "
            f"{len(bad_src)} source(s) are missing or moved (e.g. "
            f"{(unstaged + unprocessed)[:2] or bad_src[:2]}). Re-stage for this deck — a partial "
            "terrain set is not used."
        )
    return ScreeningTerrain(
        receptors=out_rec,
        sources=out_src,
        dem_source=str(meta.get("dem_source", "")),
        aermap_dir=str(aermap_dir),
        utm_epsg=int(meta.get("utm_epsg") or 0),
    )


__all__ = [
    "ScreeningTerrain",
    "TerrainMismatchError",
    "deck_receptors",
    "grid_nodes",
    "load_screening_terrain",
    "parse_aermap_receptors",
    "parse_aermap_sources",
    "stage_screening_aermap",
]
