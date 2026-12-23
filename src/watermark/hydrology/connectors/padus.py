"""USGS PAD-US connector — the protected areas within reach of a site's campus parcels.

The **Protected Areas Database of the United States** is the USGS Gap Analysis Project's
national inventory of protected land: fee-owned units, designations, and conservation
easements, one polygon each, published as a public ArcGIS FeatureServer. This connector asks
one spatial question of it — *which protected units lie within a search radius of the site's
recorded campus parcels, and how far away is each?* — and lands the answer as a committed
per-site reference dataset (``data/reference/padus/<slug>/protected-areas.yaml``).

It exists so a site can place a **receptor** on the record. A preserve beside a campus is a
subject some local assessment may need to speak to, and a subject has to be put there by a
committed, cited artifact (:mod:`watermark.site.study_modules`). The unit list here is that
artifact's spatial half.

What PAD-US does **not** say is anything about hydrology. It carries ownership, management,
designation, acreage and protection status; whether a unit is fed by groundwater is outside
its schema. That classification is a reviewed, document-cited **overlay**
(:mod:`watermark.hydrology.connectors.padus_curation`) merged into every pull, never a field
this connector infers from a unit's name.

Discipline:

* **The search radius is a stated screening assumption, not a finding.** A unit inside it is
  *near* the campus; nothing here says the campus affects it. The radius is written into the
  file beside the units it selected.
* **Distance is measured, edge to edge**, between the union of the recorded parcel polygons
  and the PAD-US polygon, both projected to the site's own UTM zone
  (``SiteProfile.hydro_utm_epsg``). A unit that touches the parcels reads ``0``.
* **A PAD-US polygon is the unit as PAD-US maps it**, which may be one owner's holding inside
  a larger named place. The acreage is PAD-US's own ``GIS_Acres``, never recomputed.
* **Fields are read by name**, and a null stays null.
* **The edition is the service's own statement** (the layer's ``copyrightText``), not a
  constant retyped here, so a re-pointed service cannot be cited under the wrong DOI.

National and site-agnostic: any registered site with recorded parcels can be pulled. Like
every hydrology connector this goes through :func:`_cache.cached_get` (on-disk cache + TTL +
offline/committed-fixture fallback), so tests never touch the network.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Literal, cast

import httpx
import yaml
from pydantic import BaseModel, ConfigDict, Field
from pyproj import Transformer
from shapely.geometry import shape
from shapely.geometry.base import BaseGeometry
from shapely.ops import nearest_points, unary_union
from shapely.ops import transform as shapely_transform

from watermark.config import Settings, get_settings
from watermark.connectors import to_float, to_str
from watermark.hydrology.connectors._cache import cached_get
from watermark.logging import get_logger
from watermark.sites import active_profile
from watermark.yamlio import safe_load

log = get_logger(__name__)

__all__ = [
    "DEFAULT_RADIUS_M",
    "PADUS_LAYER",
    "GroundwaterDependence",
    "PadusError",
    "ProtectedArea",
    "ProtectedAreaInventory",
    "fetch_protected_areas",
    "load_inventory",
    "reference_path",
    "write_inventory",
]

# The single polygon layer of the service (intrinsic to it, not per-site config).
PADUS_LAYER = 0

# The default search radius around the campus parcels. A screening assumption: wide enough to
# catch a receptor a few kilometres off, narrow enough that the list stays about THIS site.
DEFAULT_RADIUS_M = 5000

# ArcGIS page size; the loop pages to completion on ``exceededTransferLimit``.
_PAGE_SIZE = 1000

# Coordinate precision requested of the service (decimal degrees; 6 places is ~0.1 m). Bounds
# the committed fixture without moving a boundary by a distance the metre-rounded result shows.
_GEOMETRY_PRECISION = 6

# Layer-0 fields read **by name**. ``OBJECTID`` / ``GlobalID`` are deliberately not carried:
# they are minted per edition, so they identify a row in one release and nothing across two.
_FIELDS = (
    "FeatClass",
    "Category",
    "Own_Type",
    "Own_Name",
    "Loc_Own",
    "Mang_Type",
    "Mang_Name",
    "Loc_Mang",
    "Des_Tp",
    "Loc_Ds",
    "Unit_Nm",
    "Loc_Nm",
    "State_Nm",
    "GIS_Acres",
    "GAP_Sts",
    "IUCN_Cat",
    "Pub_Access",
    "Date_Est",
    "Src_Date",
    "Agg_Src",
    "GIS_Src",
    "Comments",
)


class PadusError(RuntimeError):
    """The pull cannot be made or trusted: an ArcGIS error, or a site with no recorded parcels."""


class GroundwaterDependence(BaseModel):
    """A reviewed classification of a unit's dependence on groundwater (overlay-sourced).

    Never produced by the connector: PAD-US has no such field. Present only where the site's
    curation overlay carries a cited entry for the unit
    (:mod:`watermark.hydrology.connectors.padus_curation`).
    """

    model_config = ConfigDict(extra="forbid")

    feature_type: str  # what the cited sources call the feature (e.g. "fen")
    standing: Literal["verified", "reference"]
    basis: str  # one sentence: what the sources state about its water
    citations: list[str] = Field(min_length=1)
    caveat: str | None = None
    overlay: str  # the overlay file this came from, relative to the data dir


class ProtectedArea(BaseModel):
    """One PAD-US unit within the search radius, verbatim plus its measured distance."""

    model_config = ConfigDict(extra="forbid")

    unit_name: str | None  # Unit_Nm
    local_name: str | None  # Loc_Nm
    state: str | None  # State_Nm
    feat_class: str | None  # FeatClass — Fee | Designation | Easement | Marine | Proclamation
    category: str | None
    owner_type: str | None
    owner_name: str | None
    local_owner: str | None
    manager_type: str | None
    manager_name: str | None
    local_manager: str | None
    designation_type: str | None  # Des_Tp (PAD-US coded domain)
    local_designation: str | None  # Loc_Ds — the data steward's own label
    gis_acres: float | None  # PAD-US's own acreage for this polygon
    gap_status: str | None  # GAP_Sts 1-4 (1 = strictest biodiversity protection)
    iucn_category: str | None
    public_access: str | None
    date_established: str | None
    source_date: str | None  # Src_Date — when the steward's boundary was current
    aggregator_source: str | None
    gis_source: str | None
    comments: str | None
    distance_m: int  # nearest edge of the campus parcels to nearest edge of this polygon
    bearing_deg: int  # compass bearing along that nearest line, campus -> unit (0 = north)
    groundwater_dependence: GroundwaterDependence | None = None


class ProtectedAreaInventory(BaseModel):
    """The protected units within ``radius_m`` of a site's recorded campus parcels."""

    model_config = ConfigDict(extra="forbid")

    site: str
    footprint: str  # the recorded parcels the distances are measured from (data-dir relative)
    radius_m: int
    utm_epsg: int
    source_url: str
    source_citation: str  # the layer's own copyrightText (names the edition and its DOI)
    curation: str | None = None  # the overlay merged into this pull, when the site has one
    caveats: list[str] = Field(default_factory=list)
    areas: list[ProtectedArea]


# --- geometry -----------------------------------------------------------------------------


def _campus_geometry(path: Path) -> BaseGeometry:
    """The union of the polygon features in the recorded parcels GeoJSON (WGS84)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    features = data.get("features", []) if isinstance(data, dict) else []
    polys = [
        shape(f["geometry"]).buffer(0)
        for f in features
        if (f.get("geometry") or {}).get("type") in ("Polygon", "MultiPolygon")
    ]
    if not polys:
        raise PadusError(f"{path} holds no polygon features to measure from")
    return unary_union(polys)


def _envelope(campus_utm: BaseGeometry, radius_m: int, utm_epsg: int) -> str:
    """The WGS84 query envelope: the campus bounds padded by the radius, 5-decimal degrees.

    Built in UTM and projected back so the pad is metres on the ground at any latitude. A
    rectangle is a superset of the true radius; the exact cut is made on measured distance.
    """
    minx, miny, maxx, maxy = campus_utm.bounds
    back = Transformer.from_crs(utm_epsg, 4326, always_xy=True)
    corners = [
        back.transform(x, y)
        for x in (minx - radius_m, maxx + radius_m)
        for y in (miny - radius_m, maxy + radius_m)
    ]
    lons = [c[0] for c in corners]
    lats = [c[1] for c in corners]
    return f"{min(lons):.5f},{min(lats):.5f},{max(lons):.5f},{max(lats):.5f}"


def _bearing(campus_utm: BaseGeometry, unit_utm: BaseGeometry) -> int:
    """Compass bearing along the nearest campus -> unit line; 0 when the two touch."""
    a, b = nearest_points(campus_utm, unit_utm)
    if a.equals(b):
        return 0
    return round(math.degrees(math.atan2(b.x - a.x, b.y - a.y)) % 360) % 360


# --- ArcGIS query --------------------------------------------------------------------------


def _layer_metadata(*, settings: Settings) -> dict[str, Any]:
    """The layer's own description record (carries the edition citation)."""
    url = f"{settings.padus_base_url}/{PADUS_LAYER}"

    def fetch() -> Any:
        log.info("padus.fetch_metadata", url=url)
        resp = httpx.get(url, params={"f": "json"}, timeout=settings.hydro_request_timeout_s)
        resp.raise_for_status()
        return resp.json()

    payload = cast(
        "dict[str, Any]",
        cached_get("padus", {"layer": PADUS_LAYER, "metadata": True}, fetch, settings=settings),
    )
    if "error" in payload:
        raise PadusError(f"ArcGIS error on PAD-US layer {PADUS_LAYER}: {payload['error']}")
    return payload


def _query_envelope(envelope: str, *, settings: Settings) -> list[dict[str, Any]]:
    """Every GeoJSON feature intersecting ``envelope`` on layer 0, paged to completion."""
    url = f"{settings.padus_base_url}/{PADUS_LAYER}/query"
    out_fields = ",".join(_FIELDS)
    features: list[dict[str, Any]] = []
    offset = 0
    while True:
        params: dict[str, Any] = {
            "layer": PADUS_LAYER,
            "envelope": envelope,
            "outFields": out_fields,
            "geometryPrecision": _GEOMETRY_PRECISION,
            "resultOffset": offset,
            "resultRecordCount": _PAGE_SIZE,
        }

        def fetch(_offset: int = offset) -> Any:
            log.info("padus.fetch", envelope=envelope, offset=_offset)
            resp = httpx.get(
                url,
                params={
                    "f": "geojson",
                    "where": "1=1",
                    "geometry": envelope,
                    "geometryType": "esriGeometryEnvelope",
                    "inSR": 4326,
                    "outSR": 4326,
                    "spatialRel": "esriSpatialRelIntersects",
                    "outFields": out_fields,
                    "returnGeometry": "true",
                    "geometryPrecision": _GEOMETRY_PRECISION,
                    "orderByFields": "OBJECTID",
                    "resultOffset": _offset,
                    "resultRecordCount": _PAGE_SIZE,
                },
                timeout=settings.hydro_request_timeout_s,
            )
            resp.raise_for_status()
            return resp.json()

        payload = cast("dict[str, Any]", cached_get("padus", params, fetch, settings=settings))
        if "error" in payload:
            raise PadusError(f"ArcGIS error on PAD-US layer {PADUS_LAYER}: {payload['error']}")
        page = payload.get("features") or []
        features.extend(page)
        # A GeoJSON response reports the flag at the top level or under ``properties``.
        more = payload.get("exceededTransferLimit") or (payload.get("properties") or {}).get(
            "exceededTransferLimit"
        )
        if not page or not more:
            return features
        offset += len(page)


def _area_from_feature(
    feature: dict[str, Any], campus_utm: BaseGeometry, to_utm: Transformer, radius_m: int
) -> ProtectedArea | None:
    """A unit within the radius, or ``None`` when it has no geometry or lies beyond it."""
    geometry = feature.get("geometry")
    if not geometry:
        return None
    unit_utm = shapely_transform(to_utm.transform, shape(geometry).buffer(0))
    distance = campus_utm.distance(unit_utm)
    if distance > radius_m:
        return None
    p: dict[str, Any] = feature.get("properties") or {}
    return ProtectedArea(
        unit_name=to_str(p.get("Unit_Nm")),
        local_name=to_str(p.get("Loc_Nm")),
        state=to_str(p.get("State_Nm")),
        feat_class=to_str(p.get("FeatClass")),
        category=to_str(p.get("Category")),
        owner_type=to_str(p.get("Own_Type")),
        owner_name=to_str(p.get("Own_Name")),
        local_owner=to_str(p.get("Loc_Own")),
        manager_type=to_str(p.get("Mang_Type")),
        manager_name=to_str(p.get("Mang_Name")),
        local_manager=to_str(p.get("Loc_Mang")),
        designation_type=to_str(p.get("Des_Tp")),
        local_designation=to_str(p.get("Loc_Ds")),
        gis_acres=to_float(p.get("GIS_Acres")),
        gap_status=to_str(p.get("GAP_Sts")),
        iucn_category=to_str(p.get("IUCN_Cat")),
        public_access=to_str(p.get("Pub_Access")),
        date_established=to_str(p.get("Date_Est")),
        source_date=to_str(p.get("Src_Date")),
        aggregator_source=to_str(p.get("Agg_Src")),
        gis_source=to_str(p.get("GIS_Src")),
        comments=to_str(p.get("Comments")),
        distance_m=round(distance),
        bearing_deg=_bearing(campus_utm, unit_utm),
    )


def _sort_key(area: ProtectedArea) -> tuple[int, str, str, float, int]:
    """Nearest first; the rest only makes the order total, so an unchanged pull is byte-stable."""
    return (
        area.distance_m,
        area.unit_name or "",
        area.feat_class or "",
        area.gis_acres or 0.0,
        area.bearing_deg,
    )


def fetch_protected_areas(
    *, radius_m: int = DEFAULT_RADIUS_M, settings: Settings | None = None
) -> ProtectedAreaInventory:
    """The PAD-US units within ``radius_m`` of the active site's recorded campus parcels.

    Uncurated: ``groundwater_dependence`` is ``None`` on every unit. Merge the site's overlay
    with :func:`watermark.hydrology.connectors.padus_curation.curate` before writing.
    """
    settings = settings or get_settings()
    if radius_m <= 0:
        raise PadusError(f"radius_m must be positive, got {radius_m}")
    profile = active_profile(settings)
    footprint = settings.data_dir / profile.parcels_relpath
    if not footprint.is_file():
        raise PadusError(
            f"site '{profile.slug}' has no recorded campus parcels at {profile.parcels_relpath}; "
            "protected-area distances are measured from the recorded parcels only"
        )
    utm_epsg = profile.hydro_utm_epsg
    to_utm = Transformer.from_crs(4326, utm_epsg, always_xy=True)
    campus_utm = shapely_transform(to_utm.transform, _campus_geometry(footprint))

    features = _query_envelope(_envelope(campus_utm, radius_m, utm_epsg), settings=settings)
    areas = [
        a
        for a in (_area_from_feature(f, campus_utm, to_utm, radius_m) for f in features)
        if a is not None
    ]
    areas.sort(key=_sort_key)

    citation = to_str(_layer_metadata(settings=settings).get("copyrightText"))
    if not citation:
        raise PadusError(
            "the PAD-US layer states no copyrightText, so the edition it serves cannot be cited"
        )
    return ProtectedAreaInventory(
        site=profile.slug,
        footprint=profile.parcels_relpath,
        radius_m=radius_m,
        utm_epsg=utm_epsg,
        source_url=f"{settings.padus_base_url}/{PADUS_LAYER}",
        source_citation=citation,
        caveats=[
            f"The {radius_m:,} m search radius is a screening assumption. A unit listed here "
            "is near the campus parcels; nothing in this file says the campus affects it.",
            "Each polygon is the unit as PAD-US maps it, which can be one owner's holding "
            "inside a larger named place. gis_acres is PAD-US's own figure for that polygon.",
            "PAD-US carries no hydrology. groundwater_dependence, where present, comes from "
            "the reviewed overlay named under `curation`, not from the service.",
        ],
        areas=areas,
    )


# --- reference dataset ---------------------------------------------------------------------


def reference_path(settings: Settings | None = None) -> Path:
    """``data/reference/padus/<slug>/protected-areas.yaml`` for the active site.

    Slug-scoped for every site, the reference build included: the file is a per-site point
    output with no basin-shared form, so no flat copy exists for a peer to inherit.
    """
    settings = settings or get_settings()
    return settings.reference_dir / "padus" / settings.site / "protected-areas.yaml"


def write_inventory(inventory: ProtectedAreaInventory, path: Path) -> Path:
    """Write the inventory as deterministic YAML (no timestamp: an unchanged pull is byte-stable)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = inventory.model_dump(mode="json", exclude_none=False)
    path.write_text(
        yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=100), encoding="utf-8"
    )
    return path


def load_inventory(*, settings: Settings | None = None) -> ProtectedAreaInventory | None:
    """The active site's committed inventory, or ``None`` when it has none."""
    path = reference_path(settings)
    if not path.is_file():
        return None
    return ProtectedAreaInventory.model_validate(safe_load(path.read_text(encoding="utf-8")) or {})
