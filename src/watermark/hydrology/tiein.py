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

Inputs are committed, reviewed extractions — never the raw PDFs — named per site on
:attr:`watermark.sites.SiteProfile.sanitary_tie_in` (Lima: ``extracted/permits/4230061.tie-in.yaml``
for the control points + measured tie-in pixel, ``extracted/oepa/lima/edoc-1840393.overflow-inventory.yaml``
for the City's SSO/CSO points). Plant coordinates come from the site basin's committed ECHO POTW
inventory. A site with no ``sanitary_tie_in`` is refused, never screened against Lima's inputs.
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
from watermark.hydrology.basin import _BASIN_POTW_INVENTORY
from watermark.hydrology.models import ProvenancedValue, SourceKind
from watermark.sites import SanitaryTieIn, active_profile
from watermark.yamlio import safe_load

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
    asof: str  # the date of the drawing read (the plan set's approval date)
    georeference: Georeference
    open_items: list[str] = Field(min_length=1)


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
    submitted: str
    points: list[OverflowPoint] = Field(min_length=1)


class OverflowInventoryExtraction(BaseModel):
    """``extracted/oepa/lima/edoc-1840393.overflow-inventory.yaml``."""

    model_config = ConfigDict(extra="allow")

    doc_id: str
    source_path: str
    kind: Literal["npdes_overflow_inventory"]
    pages_read: list[int]
    overflow_inventory: OverflowInventory


class FitProvenance(BaseModel):
    """Provenance for the pixel -> State Plane fit as a whole (the fit is not a single number)."""

    source: SourceKind
    citation: str
    confidence: Literal["high", "medium", "low"]
    asof: str
    basis: str  # why the confidence is what it is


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
    """A great-circle distance from the tie-in to one point, with its provenance."""

    label: str
    latitude: float
    longitude: float
    distance_ft: ProvenancedValue
    distance_mi: float  # the same distance in miles, rounded for display


class TieInScreen(BaseModel):
    """Where the drawn tie-in is, and how far it sits from the municipal POTW's overflow points."""

    site: str
    structure: str
    easting_ft: ProvenancedValue
    northing_ft: ProvenancedValue
    latitude: float
    longitude: float
    tolerance_ft: float
    fit: SimilarityFit
    fit_provenance: FitProvenance
    scale_check_ratio: float  # fitted ft/px over the printed scale's nominal ft/px
    named_outfall: Distance
    nearest_overflow: Distance
    nearest_overflow_station: str
    northernmost_overflow_station: str
    # Due-north separation from the northernmost overflow point (> 0: the tie-in lies north of
    # every point). NOT the same quantity as `nearest_overflow.distance_ft`, which is radial.
    north_of_all_overflows_ft: ProvenancedValue
    overflow_points_screened: int
    receiving_potw: Distance
    municipal_potw: Distance
    beyond_tolerance_of_every_overflow: bool  # decided on the UNROUNDED nearest distance
    open_items: list[str]


def _distance(
    label: str,
    lat0: float,
    lon0: float,
    lat: float,
    lon: float,
    *,
    citation: str,
    asof: str,
    tolerance_ft: float,
) -> tuple[Distance, float]:
    """A rounded, provenanced :class:`Distance` plus the unrounded feet it was rounded from."""
    ft = haversine_ft(lat0, lon0, lat, lon)
    value = round(ft, 1)
    return (
        Distance(
            label=label,
            latitude=lat,
            longitude=lon,
            distance_ft=ProvenancedValue.derived(
                value,
                "ft",
                citation,
                asof=asof,
                low=round(max(ft - tolerance_ft, 0.0), 1),
                high=round(ft + tolerance_ft, 1),
            ),
            distance_mi=round(ft / FT_PER_MILE, 3),
        ),
        ft,
    )


def _echo_plant(data_dir: Path, relpath: str, npdes_id: str) -> tuple[str, float, float, str]:
    """(name, lat, lon, retrieved) for one permit in a committed ECHO POTW inventory."""
    rows = safe_load((data_dir / relpath).read_text(encoding="utf-8"))
    retrieved = str(((rows.get("meta") or {}).get("pull") or {}).get("retrieved", ""))
    for row in rows.get("facilities", []) if isinstance(rows, dict) else rows:
        if isinstance(row, dict) and row.get("npdes_id") == npdes_id:
            return str(row["name"]), float(row["latitude"]), float(row["longitude"]), retrieved
    raise KeyError(f"{npdes_id} not in {relpath}")


def _inputs(settings: Settings) -> SanitaryTieIn:
    profile = active_profile(settings)
    if profile.sanitary_tie_in is None:
        raise ValueError(
            f"site {settings.site!r} declares no sanitary_tie_in on its SiteProfile; there is no "
            "drawn point of connection on record to screen"
        )
    return profile.sanitary_tie_in


def load_tie_in(data_dir: Path, relpath: str) -> TieInExtraction:
    return TieInExtraction.model_validate(
        safe_load((data_dir / relpath).read_text(encoding="utf-8"))
    )


def load_overflow_inventory(data_dir: Path, relpath: str) -> OverflowInventoryExtraction:
    return OverflowInventoryExtraction.model_validate(
        safe_load((data_dir / relpath).read_text(encoding="utf-8"))
    )


def screen_tie_in(settings: Settings | None = None) -> TieInScreen:
    """Georeference the site's drawn tie-in and measure it against the municipal overflow inventory."""
    settings = settings or get_settings()
    cfg = _inputs(settings)
    data_dir = Path(settings.data_dir)
    tie_doc = load_tie_in(data_dir, cfg.tie_in_relpath)
    inv_doc = load_overflow_inventory(data_dir, cfg.overflow_inventory_relpath)
    tie, inv = tie_doc.georeference, inv_doc.overflow_inventory
    if inv.npdes_id != cfg.municipal_potw_npdes:
        raise ValueError(
            f"overflow inventory is for {inv.npdes_id}, profile names {cfg.municipal_potw_npdes}"
        )
    _, echo_relpath = _BASIN_POTW_INVENTORY[active_profile(settings).basin]
    echo_relpath = f"reference/echo/{echo_relpath}"
    tol = tie.tie_in.tolerance_ft

    fit = fit_similarity(tie.control_points)
    east, north = fit.to_state_plane(tie.tie_in.pixel_x, tie.tie_in.pixel_y)
    to_wgs = Transformer.from_crs(tie.crs, "EPSG:4326", always_xy=True)
    lon, lat = to_wgs.transform(east, north)

    tie_cite = (
        f"{cfg.tie_in_relpath} (doc {tie_doc.doc_id}, {tie_doc.source_path} "
        f"pages {tie_doc.pages_read}); similarity fit over control "
        f"{[c.id for c in tie.control_points]}"
    )
    inv_cite = f"{cfg.overflow_inventory_relpath} ({inv_doc.source_path}, page {{page}})"

    def to_point(
        label: str, la: float, lo: float, far_cite: str, asof: str
    ) -> tuple[Distance, float]:
        return _distance(
            label,
            lat,
            lon,
            la,
            lo,
            citation=f"great-circle from {cfg.tie_in_relpath} tie-in to {far_cite}",
            asof=asof,
            tolerance_ft=tol,
        )

    nearest = min(inv.points, key=lambda p: haversine_ft(lat, lon, p.latitude, p.longitude))
    northernmost = max(inv.points, key=lambda p: p.latitude)
    outfall = next(p for p in inv.points if p.station == cfg.named_outfall)
    # Due-north separation: the meridian arc between the two latitudes at the tie-in's longitude.
    north_margin = haversine_ft(lat, lon, northernmost.latitude, lon)
    if lat < northernmost.latitude:
        north_margin = -north_margin

    near_dist, near_ft = to_point(
        f"{nearest.kind} {nearest.station} {nearest.description}",
        nearest.latitude,
        nearest.longitude,
        inv_cite.format(page=nearest.page),
        inv.submitted,
    )
    out_dist, _ = to_point(
        f"{outfall.kind} {outfall.station} {outfall.description}",
        outfall.latitude,
        outfall.longitude,
        inv_cite.format(page=outfall.page),
        inv.submitted,
    )
    rp_name, rp_lat, rp_lon, rp_asof = _echo_plant(data_dir, echo_relpath, cfg.receiving_potw_npdes)
    mp_name, mp_lat, mp_lon, mp_asof = _echo_plant(data_dir, echo_relpath, cfg.municipal_potw_npdes)
    rp_dist, _ = to_point(
        rp_name, rp_lat, rp_lon, f"{echo_relpath} {cfg.receiving_potw_npdes} (ECHO)", rp_asof
    )
    mp_dist, _ = to_point(
        mp_name, mp_lat, mp_lon, f"{echo_relpath} {cfg.municipal_potw_npdes} (ECHO)", mp_asof
    )

    return TieInScreen(
        site=settings.site,
        structure=tie.tie_in.structure,
        easting_ft=ProvenancedValue.derived(
            round(east, 1), "ft", tie_cite, asof=tie_doc.asof, plus_minus=tol
        ),
        northing_ft=ProvenancedValue.derived(
            round(north, 1), "ft", tie_cite, asof=tie_doc.asof, plus_minus=tol
        ),
        latitude=round(lat, 6),
        longitude=round(lon, 6),
        tolerance_ft=tol,
        fit=fit,
        fit_provenance=FitProvenance(
            source="derived",
            citation=tie_cite,
            # The fit is between surveyed coordinates printed on the sheet and their plotted
            # markers; it is graded on how well it closes and on its scale against the printed one.
            confidence=(
                "high"
                if fit.max_residual_ft <= 5.0
                and abs(fit.ft_per_pixel / tie.render.nominal_ft_per_pixel - 1.0) <= 0.005
                else "medium"
            ),
            asof=tie_doc.asof,
            basis=(
                f"{len(tie.control_points)} control points close to "
                f"{fit.max_residual_ft:.1f} ft; fitted scale "
                f"{fit.ft_per_pixel / tie.render.nominal_ft_per_pixel:.4f} of the printed scale"
            ),
        ),
        scale_check_ratio=round(fit.ft_per_pixel / tie.render.nominal_ft_per_pixel, 4),
        named_outfall=out_dist,
        nearest_overflow=near_dist,
        nearest_overflow_station=nearest.station,
        northernmost_overflow_station=northernmost.station,
        north_of_all_overflows_ft=ProvenancedValue.derived(
            round(north_margin, 1),
            "ft",
            f"meridian arc from {cfg.tie_in_relpath} tie-in to the latitude of "
            f"{inv_cite.format(page=northernmost.page)} station {northernmost.station}",
            asof=inv.submitted,
            plus_minus=tol,
        ),
        overflow_points_screened=len(inv.points),
        receiving_potw=rp_dist,
        municipal_potw=mp_dist,
        beyond_tolerance_of_every_overflow=near_ft > tol,
        open_items=list(tie_doc.open_items),
    )
