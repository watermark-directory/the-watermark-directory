"""The air-modeling anchor point: where the terrain domain and the dispersion field are centred.

AQ-20 (#2115): the AERMAP terrain domain used to centre on ``nasa_power_lat/lon`` — the site's
**hydrology** loop centroid, a NASA-POWER ET0 knob — and the published ``air-dispersion-field``
on the site's map centre. Neither is the facility. At Lima the loop centroid sits ~6 km south of
the campus; at Fort Wayne ~10 km, against an ~11 km terrain half-width, so the campus can land at
the edge of its own DEM.

The anchor is now the **centroid of the facility's committed parcel assemblage** (the
``SiteProfile.facility_geometry`` parcels GeoJSON — the same geometry the places domain
publishes), tagged ``derived``. A site with no campus, or whose parcel file is absent, falls
back to the loop centroid as an ``assumption`` with a logged substitution — never silently.
"""

from __future__ import annotations

import json
from typing import Literal

from pydantic import BaseModel, ConfigDict
from shapely.geometry import shape
from shapely.ops import unary_union

from watermark.config import Settings, get_settings
from watermark.logging import get_logger
from watermark.sites import active_profile

log = get_logger(__name__)


class AirDomainCenter(BaseModel):
    """The point the air terrain domain and dispersion field are anchored to, and why."""

    model_config = ConfigDict(extra="forbid")

    lat: float
    lon: float
    basis: Literal["facility_parcels", "loop_centroid"]
    source: Literal["derived", "assumption"]
    citation: str


def air_domain_center(settings: Settings | None = None) -> AirDomainCenter:
    """The active site's air-modeling anchor: the campus parcel centroid, else the loop centroid.

    The centroid is a planar centroid in WGS84 degrees — adequate at campus scale (a few km),
    where the distortion is far below the DEM posting. It locates the facility, not a stack: no
    record places the stacks (the array layout stays an ``assumption`` in the deck).
    """
    settings = settings or get_settings()
    profile = active_profile(settings)
    campus = profile.campus
    if campus is not None:
        parcels_relpath, _ = profile.facility_geometry(campus)
        path = settings.data_dir / parcels_relpath
        if path.is_file():
            doc = json.loads(path.read_text(encoding="utf-8"))
            geoms = [shape(f["geometry"]) for f in doc.get("features", []) if f.get("geometry")]
            if geoms:
                c = unary_union(geoms).centroid
                return AirDomainCenter(
                    lat=round(c.y, 6),
                    lon=round(c.x, 6),
                    basis="facility_parcels",
                    source="derived",
                    citation=(
                        f"centroid of the {len(geoms)}-parcel facility assemblage "
                        f"({parcels_relpath})"
                    ),
                )
    log.warning(
        "air.domain.loop_centroid_substituted",
        site=settings.site,
        reason="no campus" if campus is None else "no committed parcel geometry",
    )
    return AirDomainCenter(
        lat=settings.nasa_power_lat,
        lon=settings.nasa_power_lon,
        basis="loop_centroid",
        source="assumption",
        citation=(
            "SUBSTITUTED: the site's hydrology loop centroid (nasa_power_lat/lon) — no committed "
            "facility parcel geometry locates the campus"
        ),
    )
