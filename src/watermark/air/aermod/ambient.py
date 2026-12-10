"""The ambient-air boundary: which receptors a NAAQS comparison may use (AQ-08).

Ambient air is "that portion of the atmosphere, external to buildings, to which the general
public has access" (40 CFR 50.1(e)). A NAAQS comparison therefore excludes receptors on land
the facility controls. The screening grid is a uniform square about the facility anchor, so
without a boundary it puts receptors on the stacks themselves and across the campus interior,
and the "peak" it reports can be one no member of the public could breathe.

The boundary is the facility's **committed parcel assemblage** (``SiteProfile.facility_geometry``),
the same geometry :func:`watermark.air.domain.air_domain_center` takes the anchor from, projected
into the deck's metre frame about that anchor. Treating the parcel line as the point where public
access ends is an ``assumption``: no record documents a fence, and land the facility owns but does
not fence is ambient air. The run therefore keeps the in-property peak beside the ambient one, so
the cost of the assumption is visible rather than argued.

Receptors are also placed **on** the boundary (``RE DISCCART``), because for low release heights
the ambient maximum usually sits at the fenceline, between grid nodes. A site with no committed
parcel geometry gets no boundary, and the screen says it compares every receptor.
"""

from __future__ import annotations

import json
import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from shapely import contains_xy
from shapely.geometry import LineString, MultiPolygon, Polygon, shape
from shapely.geometry.base import BaseGeometry
from shapely.ops import transform, unary_union

from watermark.air.domain import AirDomainCenter, air_domain_center
from watermark.config import Settings, get_settings
from watermark.logging import get_logger
from watermark.sites import active_profile

log = get_logger(__name__)

# Metres per degree of latitude: the same local flat-earth projection the published field's
# ``geo_ref`` uses (``site.export._grid_geo_ref``), so a boundary and the field it masks agree.
M_PER_DEG_LAT = 111_320.0

# Fenceline receptor spacing. EPA modeling practice spaces fenceline receptors no wider than
# ~100 m; 25 m keeps the boundary peak from falling between receptors for a low, closely spaced
# array, at a few hundred receptors for a campus-sized assemblage.
FENCELINE_SPACING_M = 25.0


class AmbientBoundary(BaseModel):
    """The fenceline a run's NAAQS screen respects, and how much it is resting on."""

    model_config = ConfigDict(extra="forbid")

    basis: Literal["facility_parcels"] = "facility_parcels"
    source: Literal["assumption"] = "assumption"
    citation: str
    parcels: int  # parcel polygons merged into the boundary
    area_m2: float
    perimeter_m: float
    fenceline_spacing_m: float
    fenceline_receptors: int
    why: str = (
        "The parcel line is taken as where public access ends (40 CFR 50.1(e)); no record "
        "documents a fence, and owned land the public can reach is ambient air."
    )
    # The projected outline (metres about the anchor), kept so the screen and the field mask
    # exactly the same region. Not published: the parcels feed already carries the geometry.
    outline_m: list[list[tuple[float, float]]] = Field(default_factory=list, exclude=True)

    def geometry(self) -> BaseGeometry:
        """The outline back as a shapely geometry (for masking)."""
        return unary_union([Polygon(ring) for ring in self.outline_m])


def _to_local_m(anchor: AirDomainCenter) -> object:
    m_per_deg_lon = M_PER_DEG_LAT * math.cos(math.radians(anchor.lat))

    def fn(lon: float, lat: float, z: float | None = None) -> tuple[float, float]:
        return ((lon - anchor.lon) * m_per_deg_lon, (lat - anchor.lat) * M_PER_DEG_LAT)

    return fn


def local_m_to_lonlat(anchor: AirDomainCenter, x_m: float, y_m: float) -> tuple[float, float]:
    """The deck frame back to ``(lon, lat)`` — the exact inverse of :func:`_to_local_m`.

    The deck's metres are true-north-aligned offsets from the anchor, not UTM: a point bound for
    AERMAP goes through this and then a real UTM projection, never a translation (AQ-17).
    """
    m_per_deg_lon = M_PER_DEG_LAT * math.cos(math.radians(anchor.lat))
    return (anchor.lon + x_m / m_per_deg_lon, anchor.lat + y_m / M_PER_DEG_LAT)


def _polygons(geom: BaseGeometry) -> list[Polygon]:
    if isinstance(geom, Polygon):
        return [geom]
    if isinstance(geom, MultiPolygon):
        return list(geom.geoms)
    return []


def facility_footprint_m(
    settings: Settings | None = None,
) -> tuple[BaseGeometry, AirDomainCenter, int, str] | None:
    """The merged facility parcels in the deck's metre frame, or ``None`` with no geometry.

    Returns ``(geometry, anchor, parcel_count, relpath)``. ``None`` when the site has no campus,
    no committed parcel file, or the anchor itself was substituted (a loop-centroid anchor means
    the parcels were not found, and the two must come from the same geometry).
    """
    settings = settings or get_settings()
    profile = active_profile(settings)
    campus = profile.campus
    if campus is None:
        return None
    anchor = air_domain_center(settings)
    if anchor.basis != "facility_parcels":
        return None
    relpath, _ = profile.facility_geometry(campus)
    path = settings.data_dir / relpath
    doc = json.loads(path.read_text(encoding="utf-8"))
    geoms = [shape(f["geometry"]) for f in doc.get("features", []) if f.get("geometry")]
    polys = [p for g in geoms for p in _polygons(g)]
    if not polys:
        return None
    merged = transform(_to_local_m(anchor), unary_union(polys))
    return merged, anchor, len(polys), relpath


def fenceline_points(geom: BaseGeometry, spacing_m: float) -> list[tuple[float, float]]:
    """Points every ``spacing_m`` along each exterior ring of ``geom`` (rounded to 0.1 m)."""
    pts: list[tuple[float, float]] = []
    for poly in _polygons(geom):
        ring = LineString(poly.exterior.coords)
        n = max(4, math.ceil(ring.length / spacing_m))
        for i in range(n):
            p = ring.interpolate(i * ring.length / n)
            pts.append((round(p.x, 1), round(p.y, 1)))
    return pts


def ambient_boundary(
    settings: Settings | None = None, *, spacing_m: float = FENCELINE_SPACING_M
) -> tuple[AmbientBoundary, list[tuple[float, float]]] | None:
    """The run's ambient-air boundary and its fenceline receptors, or ``None`` without parcels."""
    settings = settings or get_settings()
    fp = facility_footprint_m(settings)
    if fp is None:
        log.info("aermod.ambient.no_boundary", site=settings.site)
        return None
    geom, _anchor, n, relpath = fp
    fence = fenceline_points(geom, spacing_m)
    return (
        AmbientBoundary(
            citation=f"union of the {n} committed facility parcels ({relpath})",
            parcels=n,
            area_m2=round(geom.area, 1),
            perimeter_m=round(sum(p.exterior.length for p in _polygons(geom)), 1),
            fenceline_spacing_m=spacing_m,
            fenceline_receptors=len(fence),
            outline_m=[
                [(float(x), float(y)) for x, y, *_ in p.exterior.coords] for p in _polygons(geom)
            ],
        ),
        fence,
    )


# Fenceline receptors are rounded to 0.1 m, so one can land a hair inside the line it marks.
# Excluding only what lies inside the boundary shrunk by this margin keeps every one of them.
_EDGE_TOLERANCE_M = 0.5


def ambient_flags(
    boundary: AmbientBoundary | None, points: list[tuple[float, float]]
) -> list[bool]:
    """Per receptor, whether it is in ambient air: anything not strictly inside the boundary.

    A receptor **on** the line (the fenceline receptors) is ambient — the boundary is where
    public access begins. Without a boundary every receptor is ambient.
    """
    if boundary is None or not points:
        return [True] * len(points)
    inner = boundary.geometry().buffer(-_EDGE_TOLERANCE_M)
    xs = [x for x, _ in points]
    ys = [y for _, y in points]
    return [not bool(v) for v in contains_xy(inner, xs, ys)]
