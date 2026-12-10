"""AERMAP input emitter — USGS NED DEM → receptor/source terrain elevations.

Composes the NED DEM pull (:mod:`.ned`) into the AERMAP file set: the receptor/source
ground elevations (bilinearly sampled from the authoritative DEM — deterministic
``[derived]`` values), a committed ``aermap-elevations.yaml`` deliverable, and a control
runstream (``aermap.inp``) staging the full AERMAP run against the GeoTIFF DEM.

Point coordinates are reprojected WGS84 → the site UTM (``hydro_utm_epsg``) with ``pyproj``
for the AERMAP ``SO``/``RE`` records. AERMAP's binary (#1178) recomputes elevations **and**
the hill-height scale from the DEM; #1179 supplies the elevations and stages the run. Absent an
explicit point list, only the domain centre is emitted. The screening deck's own receptors and
sources are staged by :func:`watermark.air.aermod.terrain.stage_screening_aermap` (AQ-17), which
passes ``source_ids`` so each point is written as a source or a receptor, not both.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import rasterio
import yaml
from pydantic import BaseModel, ConfigDict
from pyproj import CRS, Transformer

from watermark.air.connectors.ned import PointElevation, TerrainDomain, fetch_terrain, sample_points
from watermark.config import Settings, get_settings


class AermapOutputs(BaseModel):
    """The staged AERMAP input file set + the sampled terrain elevations."""

    model_config = ConfigDict(extra="forbid")

    site_label: str
    bbox: tuple[float, float, float, float]  # WGS84 DEM domain
    utm_epsg: int
    dem_path: str
    dem_source: str
    center_basis: str  # facility_parcels / loop_centroid / explicit (AQ-20)
    center_citation: str
    n_points: int
    elevations: list[PointElevation]
    control_path: str
    elevations_path: str


def build_aermap(
    *,
    points: list[tuple[str, float, float]] | None = None,
    out_dir: Path,
    site_label: str,
    center_lat: float | None = None,
    center_lon: float | None = None,
    utm_epsg: int | None = None,
    settings: Settings | None = None,
) -> AermapOutputs:
    """Fetch the DEM, sample the points, and write the AERMAP inputs + elevation deliverable.

    ``points`` are ``(id, lat, lon)`` receptor/source locations; when omitted the DEM domain
    centre is used — the facility anchor (AQ-20), not the hydrology loop centroid (the full
    receptor grid is #1182). ``utm_epsg`` defaults to the site's
    ``hydro_utm_epsg`` for the AERMAP UTM ``SO``/``RE`` records.
    """
    settings = settings or get_settings()
    domain = fetch_terrain(center_lat=center_lat, center_lon=center_lon, settings=settings)
    pts = points if points is not None else [("REC1", domain.center_lat, domain.center_lon)]
    elevations = sample_points(domain, pts)
    epsg = settings.hydro_utm_epsg if utm_epsg is None else utm_epsg
    return write_aermap_inputs(
        domain, elevations, out_dir=out_dir, site_label=site_label, utm_epsg=epsg
    )


# Geographic CRSs AERMAP reads NED GeoTIFFs in and converts to UTM itself (it treats WGS84 and
# NAD83 as equivalent). AERMAP User's Guide (EPA-454/B-24-008, v24142) §2.1: "standard NED data
# are expected to be in geographic coordinates"; it does not support non-UTM projections.
_AERMAP_GEOGRAPHIC_EPSG = frozenset({4326, 4269})


class AermapDemUnsupportedError(ValueError):
    """The staged DEM is one AERMAP cannot read, so no control file is written for it."""


def _check_dem_readable(domain: TerrainDomain, utm_epsg: int) -> None:
    """Refuse a DEM AERMAP can't consume (AQ-19), rather than emit a deck that only says so.

    AERMAP reads NED GeoTIFFs that are geographic (WGS84/NAD83) or in the run's own UTM zone,
    and only **uncompressed** ones (User's Guide §2.2: USGS-downloaded GeoTIFFs "cannot be read
    directly by AERMAP due to the data compression method" until decompressed).
    """
    if domain.epsg not in _AERMAP_GEOGRAPHIC_EPSG and domain.epsg != utm_epsg:
        raise AermapDemUnsupportedError(
            f"DEM CRS EPSG:{domain.epsg} is neither geographic (WGS84/NAD83) nor the run's UTM "
            f"zone EPSG:{utm_epsg}; AERMAP does not read other projections"
        )
    with rasterio.open(domain.dem_path) as dem:
        compression = dem.compression
    if compression is not None:
        raise AermapDemUnsupportedError(
            f"DEM {Path(domain.dem_path).name} is {compression.value}-compressed; AERMAP reads only "
            "uncompressed GeoTIFFs — decompress it (e.g. gdal_translate -co COMPRESS=NONE) first"
        )


def write_aermap_inputs(
    domain: TerrainDomain,
    elevations: list[PointElevation],
    *,
    out_dir: Path,
    site_label: str,
    utm_epsg: int,
    source_ids: set[str] | None = None,
) -> AermapOutputs:
    """Write ``aermap.inp`` + ``aermap-elevations.yaml`` for the sampled points.

    ``source_ids`` names the points that are sources (``SO LOCATION``); every other point is a
    receptor (``RE DISCCART``). ``None`` keeps the original single-point staging, where each
    point is written as both.

    Raises :class:`AermapDemUnsupportedError` — before writing anything — for a DEM AERMAP
    can't read (a non-UTM projection, or a compressed GeoTIFF).
    """
    _check_dem_readable(domain, utm_epsg)
    out_dir.mkdir(parents=True, exist_ok=True)
    # AERMAP opens DATAFILE relative to where it runs, which is this directory, and a missing
    # file is fatal (User's Guide §3.2). The runstream names the DEM by basename, so the DEM goes
    # beside it; a copy also keeps the name inside AERMAP's 200-character limit.
    dem_src = Path(domain.dem_path)
    dem_dst = out_dir / dem_src.name
    if not dem_dst.exists() or not dem_dst.samefile(dem_src):
        shutil.copy2(dem_src, dem_dst)
    tf = Transformer.from_crs("EPSG:4326", f"EPSG:{utm_epsg}", always_xy=True) if utm_epsg else None
    xy = {
        e.id: (tf.transform(e.longitude, e.latitude) if tf else (e.longitude, e.latitude))
        for e in elevations
    }

    # ANCHORXY relates the USER coordinate system to UTM (not to the DEM's frame). Our SO/RE
    # coordinates are already UTM, so the anchor is the identity — the documented usage when
    # "Xauser and Xautm are identical" (User's Guide §3.2.7). Reprojected once here so _control
    # stays free of the transformer.
    anchor = (
        tf.transform(domain.center_lon, domain.center_lat)
        if tf
        else (domain.center_lon, domain.center_lat)
    )

    control_path = out_dir / "aermap.inp"
    elevations_path = out_dir / "aermap-elevations.yaml"
    control_path.write_text(
        _control(domain, elevations, xy, anchor, site_label, utm_epsg, source_ids),
        encoding="ascii",
    )
    elevations_path.write_text(
        _elevation_doc(domain, elevations, xy, site_label, utm_epsg), encoding="utf-8"
    )

    return AermapOutputs(
        site_label=site_label,
        bbox=domain.bbox,
        utm_epsg=utm_epsg,
        dem_path=domain.dem_path,
        dem_source=domain.source,
        center_basis=domain.center_basis,
        center_citation=domain.center_citation,
        n_points=len(elevations),
        elevations=elevations,
        control_path=str(control_path),
        elevations_path=str(elevations_path),
    )


def _utm_zone(utm_epsg: int) -> tuple[str | None, int]:
    """``(display, number)`` UTM zone for an EPSG — handles N (326xx) and S (327xx). pyproj-derived."""
    if not utm_epsg:
        return None, 0
    zone = CRS.from_epsg(utm_epsg).utm_zone  # e.g. "17N" / "23S" / None
    return (zone, int(zone[:-1])) if zone else (None, 0)


def _dem_frame(domain: TerrainDomain, utm_epsg: int) -> str:
    if domain.epsg in _AERMAP_GEOGRAPHIC_EPSG:
        return f"geographic (EPSG:{domain.epsg})"
    return f"UTM (EPSG:{utm_epsg})"


def _control(
    domain: TerrainDomain,
    elevations: list[PointElevation],
    xy: dict[str, tuple[float, float]],
    anchor: tuple[float, float],
    site_label: str,
    utm_epsg: int,
    source_ids: set[str] | None = None,
) -> str:
    dem_name = Path(domain.dem_path).name
    zone_label, zone = _utm_zone(utm_epsg)
    ax, ay = anchor
    # Each AERMAP line carries its pathway id (CO/SO/RE/OU) — the AERMOD-family grammar, as in
    # watermark.air.aermod.inp. Coordinates are UTM metres (like the AERMOD SO/RE decks).
    as_src = [e for e in elevations if source_ids is None or e.id in source_ids]
    as_rec = [e for e in elevations if source_ids is None or e.id not in source_ids]
    src = [f"SO LOCATION  {e.id}  POINT  {xy[e.id][0]:.1f} {xy[e.id][1]:.1f}" for e in as_src]
    rec = [f"RE DISCCART  {xy[e.id][0]:.1f} {xy[e.id][1]:.1f}" for e in as_rec]
    lines = [
        "** AERMAP control file - generated by `watermark aermap` (#1179)",
        f"** Site: {site_label}   DEM: {dem_name} ({domain.source})",
        f"** Domain centre ({domain.center_basis}): {domain.center_citation}",
        f"** SO/RE coordinates are UTM zone {zone_label or '?'} (EPSG:{utm_epsg}). The DEM is",
        f"** {_dem_frame(domain, utm_epsg)}; AERMAP converts NED to UTM itself",
        "** (User's Guide 2.1), so ANCHORXY is the UTM identity. NADA 0: WGS84/NAD83 are",
        "** treated as equivalent, no NADCON shift files needed. AERMAP recomputes elevations",
        "** and the hill-height scale from the DEM (that is the #1178 binary's job).",
        "**",
        "CO STARTING",
        f"CO TITLEONE  {site_label} terrain (NED/3DEP)",
        "CO DATATYPE  NED",
        f"CO DATAFILE  {dem_name}",
        "CO TERRHGTS  EXTRACT",  # the default, stated (User's Guide §3.2.2)
        # ANCHORXY  Xauser Yauser  Xautm Yautm  Zone  NADA — user coords are UTM, so identity.
        f"CO ANCHORXY  {ax:.1f} {ay:.1f} {ax:.1f} {ay:.1f} {zone} 0",
        "CO RUNORNOT  RUN",
        "CO FINISHED",
        "",
        "SO STARTING",
        *src,
        "SO FINISHED",
        "",
        "RE STARTING",
        *rec,
        "RE FINISHED",
        "",
        "OU STARTING",
        "OU RECEPTOR  aermap_receptors.rou",
        # OU takes exactly RECEPTOR and SOURCLOC (User's Guide §3.5, Table B-7) — not SOURCE.
        "OU SOURCLOC  aermap_sources.src",
        "OU FINISHED",
        "",
    ]
    return "\n".join(lines)


def _elevation_doc(
    domain: TerrainDomain,
    elevations: list[PointElevation],
    xy: dict[str, tuple[float, float]],
    site_label: str,
    utm_epsg: int,
) -> str:
    doc = {
        "meta": {
            "subject": "AERMAP receptor/source terrain elevations",
            "site": site_label,
            "dem_source": domain.source,
            "domain_center": {
                "lat": domain.center_lat,
                "lon": domain.center_lon,
                "basis": domain.center_basis,
                "citation": domain.center_citation,
            },
            "dem_bbox_wgs84": list(domain.bbox),
            "dem_path": domain.dem_path,
            "utm_epsg": utm_epsg,
            "tool": "watermark aermap",
            "method": "bilinear sample of the USGS 3DEP/NED DEM at each point",
            "tags": {"elevation_m": "[derived]", "dem": "[reference]"},
            "caveats": [
                "Elevations are a deterministic bilinear read of the DEM; the AERMAP binary "
                "(#1178) recomputes them and the hill-height scale for the modelled run.",
                "Absent an explicit point list, only the domain centre is emitted — the full "
                "receptor grid is #1182.",
            ],
        },
        "points": [
            {
                "id": e.id,
                "latitude": e.latitude,
                "longitude": e.longitude,
                "utm_x": round(xy[e.id][0], 2),
                "utm_y": round(xy[e.id][1], 2),
                "elevation_m": e.elevation_m,
            }
            for e in elevations
        ],
    }
    return yaml.safe_dump(doc, sort_keys=False, allow_unicode=True)


__all__ = ["AermapOutputs", "build_aermap", "write_aermap_inputs"]
