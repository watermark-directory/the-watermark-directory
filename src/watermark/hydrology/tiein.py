"""Georeference a drawn sanitary tie-in and screen it against a POTW's overflow inventory (#2090).

Lima's "Cole St." question asks whether the campus's sanitary flow reaches the City of Lima's
Cole St. SSO basin or CSO outfall 037. The approved BOSC-1A plan set draws exactly one point of
connection to a public sewer (structure 47, on the existing 10" W Bluelick Rd main). This module
puts that point on the ground from the set's own survey control and measures it against every
overflow point the City filed with Ohio EPA, so the question is tested with geometry rather than
with a street name.

It is deliberately narrow:

* **What it computes** is location and distance — a similarity fit from index-map pixels to Ohio
  State Plane North, a WGS84 conversion, and great-circle distances. The control coordinates are
  ``[verified]``; every pixel measurement and everything derived from one is ``[inference]`` and
  carries the file's stated tolerance.
* **What it does not compute** is drainage. A tie-in is not a route: where the County main goes
  after structure 47 is not drawn, and no sewershed polygon for the Cole St. basin is in the corpus.
  :attr:`TieInScreen.open_items` says so on every result, so no caller can drop it.

Inputs are committed, reviewed extractions — never the raw PDFs:

* ``extracted/permits/4230061.tie-in.yaml`` — control points + the measured tie-in pixel.
* ``extracted/oepa/lima/edoc-1840393.overflow-inventory.yaml`` — the City's SSO/CSO points.
* ``reference/echo/maumee-wwtp.potw.yaml`` — plant coordinates (ECHO), for context distances.
"""

from __future__ import annotations

from cmath import phase
from math import degrees
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pyproj import Transformer

from watermark.config import Settings, get_settings
from watermark.hydrology._geo import haversine_ft
from watermark.yamlio import safe_load

TIE_IN_RELPATH = "extracted/permits/4230061.tie-in.yaml"
OVERFLOW_RELPATH = "extracted/oepa/lima/edoc-1840393.overflow-inventory.yaml"
ECHO_POTW_RELPATH = "reference/echo/maumee-wwtp.potw.yaml"

AMERICAN_BATH_NPDES = "OH0023841"
LIMA_WWTP_NPDES = "OH0026069"
OUTFALL_037 = "037"

FT_PER_MILE = 5280.0


class ControlPoint(BaseModel):
    """A surveyed reference point: State Plane coordinates + where it plots on the render."""

    model_config = ConfigDict(extra="allow")

    id: str
    northing_ft: float
    easting_ft: float
    pixel_x: float
    pixel_y: float


class TieInPixel(BaseModel):
    model_config = ConfigDict(extra="allow")

    structure: str
    pixel_x: float
    pixel_y: float
    tolerance_ft: float = Field(gt=0)


class RenderSpec(BaseModel):
    model_config = ConfigDict(extra="allow")

    page: int
    dpi: int
    printed_scale_ft_per_inch: float
    nominal_ft_per_pixel: float


class Georeference(BaseModel):
    model_config = ConfigDict(extra="allow")

    crs: str
    render: RenderSpec
    control_points: list[ControlPoint] = Field(min_length=2)
    tie_in: TieInPixel


class TieInExtraction(BaseModel):
    """``extracted/permits/4230061.tie-in.yaml``."""

    model_config = ConfigDict(extra="allow")

    doc_id: str
    source_path: str
    kind: Literal["plan_georeference"]
    pages_read: list[int]
    dpi: int
    georeference: Georeference


class OverflowPoint(BaseModel):
    model_config = ConfigDict(extra="allow")

    station: str
    kind: Literal["constructed_sso", "cso"]
    description: str
    latitude: float
    longitude: float
    receiving_water: str
    page: int


class OverflowInventory(BaseModel):
    model_config = ConfigDict(extra="allow")

    facility: str
    npdes_id: str
    points: list[OverflowPoint] = Field(min_length=1)


class OverflowInventoryExtraction(BaseModel):
    """``extracted/oepa/lima/edoc-1840393.overflow-inventory.yaml``."""

    model_config = ConfigDict(extra="allow")

    doc_id: str
    source_path: str
    kind: Literal["npdes_overflow_inventory"]
    pages_read: list[int]
    overflow_inventory: OverflowInventory


class SimilarityFit(BaseModel):
    """Pixel -> State Plane fit: ``E + iN = a * (x - i*y) + b`` (image y runs down)."""

    a_re: float
    a_im: float
    b_re: float
    b_im: float
    ft_per_pixel: float
    rotation_deg: float
    max_residual_ft: float

    def to_state_plane(self, x: float, y: float) -> tuple[float, float]:
        """(easting_ft, northing_ft) for a render pixel."""
        a = complex(self.a_re, self.a_im)
        z = a * complex(x, -y) + complex(self.b_re, self.b_im)
        return z.real, z.imag


def fit_similarity(points: list[ControlPoint]) -> SimilarityFit:
    """Least-squares similarity transform (scale, rotation, shift) from >= 2 control points."""
    if len(points) < 2:
        raise ValueError("a similarity fit needs at least two control points")
    src = [complex(p.pixel_x, -p.pixel_y) for p in points]
    dst = [complex(p.easting_ft, p.northing_ft) for p in points]
    n = len(points)
    ms = sum(src) / n
    md = sum(dst) / n
    num = sum((d - md) * (s - ms).conjugate() for s, d in zip(src, dst, strict=True))
    den = sum(abs(s - ms) ** 2 for s in src)
    a = num / den
    b = md - a * ms
    residuals = [abs(a * s + b - d) for s, d in zip(src, dst, strict=True)]
    return SimilarityFit(
        a_re=a.real,
        a_im=a.imag,
        b_re=b.real,
        b_im=b.imag,
        ft_per_pixel=abs(a),
        rotation_deg=degrees(phase(a)),
        max_residual_ft=max(residuals),
    )


class Distance(BaseModel):
    label: str
    latitude: float
    longitude: float
    distance_ft: float
    distance_mi: float


class TieInScreen(BaseModel):
    """The #2090 screen: where the tie-in is, and how far it sits from the City's overflow points."""

    structure: str
    easting_ft: float
    northing_ft: float
    latitude: float
    longitude: float
    tolerance_ft: float
    fit: SimilarityFit
    scale_check_ratio: float  # fitted ft/px over the printed scale's nominal ft/px
    outfall_037: Distance
    nearest_overflow: Distance
    nearest_overflow_station: str
    northernmost_overflow_station: str
    north_of_all_overflows_ft: float  # > 0 when the tie-in lies north of every City overflow point
    overflow_points_screened: int
    american_bath_wwtp: Distance
    lima_wwtp: Distance
    open_items: list[str]

    @property
    def beyond_tolerance_of_every_overflow(self) -> bool:
        """True when even the nearest City overflow point is farther than the tie-in's tolerance."""
        return self.nearest_overflow.distance_ft > self.tolerance_ft


def _distance(label: str, lat0: float, lon0: float, lat: float, lon: float) -> Distance:
    ft = haversine_ft(lat0, lon0, lat, lon)
    return Distance(
        label=label,
        latitude=lat,
        longitude=lon,
        distance_ft=round(ft, 1),
        distance_mi=round(ft / FT_PER_MILE, 3),
    )


def _echo_plant(data_dir: Path, npdes_id: str) -> tuple[str, float, float]:
    rows = safe_load((data_dir / ECHO_POTW_RELPATH).read_text(encoding="utf-8"))
    for row in rows if isinstance(rows, list) else rows.get("facilities", []):
        if isinstance(row, dict) and row.get("npdes_id") == npdes_id:
            return str(row["name"]), float(row["latitude"]), float(row["longitude"])
    raise KeyError(f"{npdes_id} not in {ECHO_POTW_RELPATH}")


def load_tie_in(data_dir: Path) -> TieInExtraction:
    return TieInExtraction.model_validate(
        safe_load((data_dir / TIE_IN_RELPATH).read_text(encoding="utf-8"))
    )


def load_overflow_inventory(data_dir: Path) -> OverflowInventoryExtraction:
    return OverflowInventoryExtraction.model_validate(
        safe_load((data_dir / OVERFLOW_RELPATH).read_text(encoding="utf-8"))
    )


OPEN_ITEMS = (
    "[open] Downstream routing of the existing 10-inch W Bluelick Rd main past structure 47 is not "
    "drawn; it needs the Allen County Sanitary Engineering collection-system map.",
    "[open] No Cole St. SSO basin boundary (sewershed polygon) is in the corpus, so the tie-in is "
    "screened against the City's overflow POINTS, not tested for containment in the basin.",
    "[open] The permanent 2,700 GPM pump station and its force main are named but not drawn; its "
    "receiving point is not on the record.",
)


def screen_tie_in(settings: Settings | None = None) -> TieInScreen:
    """Georeference structure 47 and measure it against the City of Lima's overflow inventory."""
    settings = settings or get_settings()
    data_dir = Path(settings.data_dir)
    tie = load_tie_in(data_dir).georeference
    inv = load_overflow_inventory(data_dir).overflow_inventory

    fit = fit_similarity(tie.control_points)
    east, north = fit.to_state_plane(tie.tie_in.pixel_x, tie.tie_in.pixel_y)
    to_wgs = Transformer.from_crs(tie.crs, "EPSG:4326", always_xy=True)
    lon, lat = to_wgs.transform(east, north)

    by_dist = sorted(inv.points, key=lambda p: haversine_ft(lat, lon, p.latitude, p.longitude))
    nearest = by_dist[0]
    northernmost = max(inv.points, key=lambda p: p.latitude)
    o037 = next(p for p in inv.points if p.station == OUTFALL_037 and p.kind == "cso")
    # Due-north separation: the meridian arc between the two latitudes at the tie-in's longitude.
    north_margin = haversine_ft(lat, lon, northernmost.latitude, lon)
    if lat < northernmost.latitude:
        north_margin = -north_margin

    ab_name, ab_lat, ab_lon = _echo_plant(data_dir, AMERICAN_BATH_NPDES)
    lw_name, lw_lat, lw_lon = _echo_plant(data_dir, LIMA_WWTP_NPDES)

    return TieInScreen(
        structure=tie.tie_in.structure,
        easting_ft=round(east, 1),
        northing_ft=round(north, 1),
        latitude=round(lat, 6),
        longitude=round(lon, 6),
        tolerance_ft=tie.tie_in.tolerance_ft,
        fit=fit,
        scale_check_ratio=round(fit.ft_per_pixel / tie.render.nominal_ft_per_pixel, 4),
        outfall_037=_distance(
            f"CSO {o037.station} {o037.description}", lat, lon, o037.latitude, o037.longitude
        ),
        nearest_overflow=_distance(
            f"{nearest.kind} {nearest.station} {nearest.description}",
            lat,
            lon,
            nearest.latitude,
            nearest.longitude,
        ),
        nearest_overflow_station=nearest.station,
        northernmost_overflow_station=northernmost.station,
        north_of_all_overflows_ft=round(north_margin, 1),
        overflow_points_screened=len(inv.points),
        american_bath_wwtp=_distance(ab_name, lat, lon, ab_lat, ab_lon),
        lima_wwtp=_distance(lw_name, lat, lon, lw_lat, lw_lon),
        open_items=list(OPEN_ITEMS),
    )
