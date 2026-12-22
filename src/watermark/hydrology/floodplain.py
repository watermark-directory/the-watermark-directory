"""Campus footprint vs the FEMA floodplain — a committed, dossier-ready finding.

The stormwater analysis cares whether the data-center footprint sits in (or beside)
the FEMA Special Flood Hazard Area. That is a *spatial* question against the DFIRM
floodzone layer (:mod:`watermark.hydrology.connectors.lima_gis`), so — like the live GIS
pulls — the answer is computed once and committed to
``data/reference/hydrology/campus-floodzone.yaml`` (Lima) or
``data/reference/hydrology/<slug>/campus-floodzone.yaml`` (every other site, #2373); the dossier
reads that file so ``render_report`` stays offline-deterministic.

Mirrors :mod:`watermark.hydrology.maumee`: a committed, cited finding is the grounded
source; the renderer never hits the network.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml
from pydantic import BaseModel, ConfigDict

from watermark.config import Settings, get_settings
from watermark.sites import active_profile, site_scoped_path
from watermark.yamlio import safe_load

if TYPE_CHECKING:
    from watermark.hydrology.connectors.lima_gis import FloodZone


def _label(fld_zone: str | None, subtype: str | None) -> str:
    """A compact zone label, e.g. ``AE`` or ``AE (FLOODWAY)``."""
    z = (fld_zone or "?").strip()
    sub = (subtype or "").strip()
    return f"{z} ({sub})" if sub else z


class CampusFloodzone(BaseModel):
    """Whether the recorded campus parcels lie in — or near — the FEMA floodplain."""

    model_config = ConfigDict(extra="forbid")

    footprint: str
    in_parcels_zones: list[str]  # distinct SFHA zones intersecting the parcels (empty = none)
    nearby_buffer_m: int
    nearby_zones: list[str]  # distinct SFHA zones within the buffer of the parcels
    firm: str  # the FEMA DFIRM / FIS citation
    citation: str

    @property
    def in_floodplain(self) -> bool:
        return bool(self.in_parcels_zones)


def _reference_path(settings: Settings) -> Path:
    """The active site's own finding: Lima's flat file, a peer's ``<slug>/`` copy (#2373).

    Until #2373 this was one unscoped file, so a peer write would have overwritten Lima's finding
    and been read back as Lima's; peers were therefore reported and never stored.
    """
    flat = settings.data_dir / "reference" / "hydrology" / "campus-floodzone.yaml"
    return site_scoped_path(flat, settings.site, is_dir=False)


def load_campus_floodzone(*, settings: Settings | None = None) -> CampusFloodzone | None:
    """Load the committed campus-floodzone finding, or ``None`` if absent."""
    settings = settings or get_settings()
    path = _reference_path(settings)
    if not path.is_file():
        return None
    data = safe_load(path.read_text(encoding="utf-8")) or {}
    return CampusFloodzone.model_validate(data)


class CampusFloodzoneFeed(CampusFloodzone):
    """The finding as the bundle's ``campus-floodzone`` object feed (contract 2.15.0).

    The finding plus the repo-relative path of the committed file it was read from, so the study
    chapter that carries it can cite the file without re-deriving the Lima-flat / peer-slugged
    path rule on the TypeScript side.
    """

    source_path: str


def export_campus_floodzone(settings: Settings | None = None) -> CampusFloodzoneFeed | None:
    """The active site's committed finding as a feed, or ``None`` when it has none (#2373)."""
    settings = settings or get_settings()
    finding = load_campus_floodzone(settings=settings)
    if finding is None:
        return None
    rel = _reference_path(settings).relative_to(settings.data_dir).as_posix()
    return CampusFloodzoneFeed(**finding.model_dump(), source_path=f"data/{rel}")


class WwtpFloodzone(BaseModel):
    """A WWTP discharge point's FEMA flood exposure (point-in-polygon + buffered)."""

    model_config = ConfigDict(extra="forbid")

    name: str
    npdes: str
    receiving_water: str | None = None
    lat: float
    lon: float
    in_sfha_zones: list[str]  # SFHA zones at the facility point (empty = not in SFHA)
    zones_by_buffer: dict[int, list[str]]  # buffer metres -> distinct SFHA zone labels

    @property
    def in_sfha(self) -> bool:
        return bool(self.in_sfha_zones)

    def nearest_buffer(self, *, contains: str = "") -> int | None:
        """Smallest buffer (m) at which a zone (optionally matching ``contains``) appears."""
        for b in sorted(self.zones_by_buffer):
            if any(contains.upper() in z.upper() for z in self.zones_by_buffer[b]):
                return b
        return None


class WwtpFloodzones(BaseModel):
    """The committed WWTP-outfall flood-exposure finding."""

    model_config = ConfigDict(extra="forbid")

    note: str
    citation: str
    plants: list[WwtpFloodzone]


def load_wwtp_floodzones(*, settings: Settings | None = None) -> WwtpFloodzones | None:
    """Load the committed WWTP-outfall flood-exposure finding, or ``None`` if absent."""
    settings = settings or get_settings()
    path = settings.data_dir / "reference" / "hydrology" / "wwtp-floodzone.yaml"
    if not path.is_file():
        return None
    data = safe_load(path.read_text(encoding="utf-8")) or {}
    plants = [
        WwtpFloodzone(
            name=p["name"],
            npdes=p["npdes"],
            receiving_water=p.get("receiving_water"),
            lat=float(p["lat"]),
            lon=float(p["lon"]),
            in_sfha_zones=list(p.get("in_sfha_zones") or []),
            zones_by_buffer={int(k): list(v) for k, v in (p.get("zones_by_buffer") or {}).items()},
        )
        for p in (data.get("plants") or [])
    ]
    return WwtpFloodzones(
        note=data.get("note", ""), citation=data.get("citation", ""), plants=plants
    )


def write_campus_floodzone(
    in_parcels: list[FloodZone],
    nearby: list[FloodZone],
    *,
    buffer_m: int,
    footprint: str,
    settings: Settings | None = None,
) -> Path:
    """Write the campus floodplain-proximity finding from connector results."""
    settings = settings or get_settings()
    path = _reference_path(settings)
    path.parent.mkdir(parents=True, exist_ok=True)

    def zones(fzs: list[FloodZone]) -> list[str]:
        return sorted({_label(f.fld_zone, f.zone_subtype) for f in fzs})

    # The GIS source + footprint path come from the active profile (the flood schema's meta +
    # parcels_relpath), so the citation is the site's own — not a Lima hardcode. (Lima's
    # committed campus-floodzone.yaml predates this and is unchanged; this only shapes regens.)
    prof = active_profile(settings)
    gis_source = (
        prof.gis_flood.meta.source if prof.gis_flood is not None else "FEMA flood-hazard layer"
    )
    # The FIRM comes from the polygons themselves. With no polygon in reach there is no FIRM to
    # cite, so the layer is named instead: this once fell back to Allen County's DFIRM 39003C,
    # which a peer with no nearby flood zone would have published as its own map (#2373).
    firm = next((f.source_cit for f in (*in_parcels, *nearby) if f.source_cit), gis_source)
    doc: dict[str, Any] = {
        "footprint": footprint,
        "in_parcels_zones": zones(in_parcels),
        "nearby_buffer_m": buffer_m,
        # A polygon that intersects the parcels is, trivially, within any buffer of them. The
        # national NFHL's buffered query is not monotone (Sandusky: 10 m returns its AE polygon,
        # 50 m and 200 m drop it), so the union keeps `nearby_zones` a superset of the
        # intersection instead of contradicting it.
        "nearby_zones": zones([*in_parcels, *nearby]),
        "firm": str(firm),
        "citation": (
            f"{gis_source} intersected with the recorded parcel footprints "
            f"({prof.parcels_relpath}). source: connector."
        ),
    }
    path.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return path
