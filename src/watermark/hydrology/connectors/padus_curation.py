"""Curated groundwater-dependence overlay for a site's PAD-US protected areas.

**Not a connector** — no network, no ``cached_get``. A committed, cited *overlay* read off
disk and merged into the regenerated inventory, so ``watermark protected-areas`` can re-pull
PAD-US **without clobbering reviewed data**. The shape is
:mod:`watermark.hydrology.connectors.echo_curation`'s, reused rather than reinvented.

The gap it fills: PAD-US says where a protected unit is and who holds it. It does not say
what feeds it. Whether a unit is a groundwater-dependent feature is a statement some other
document makes, so it is declared here, with that document, and re-applied on every pull.

Discipline:

* An entry **never invents a dependence**. It carries the citations that state it and the
  ``standing`` those citations can bear: a journal paper or an agency web page is
  ``reference``, never ``verified``.
* An entry is **pinned to the PAD-US row it was reviewed against** — its unit name, state and
  feature class, plus the acreage and local designation PAD-US showed at review time. PAD-US
  mints ``OBJECTID`` per edition, so those five values are the only identity that survives one.
* The pull **refuses to write** when that pin no longer holds:

  - ``stale`` — no unit in the pull matches the entry. The unit was renamed, dropped from the
    edition, or the pull's radius no longer reaches it.
  - ``conflict`` — the unit is there but its acreage or local designation has moved off the
    reviewed value, so the polygon a human classified is not the polygon now being served.
  - ``ambiguous`` — more than one unit matches. PAD-US repeats names (every easement in a
    county's Wetlands Reserve Program carries the same one), and a classification attached to
    whichever came first would be a guess.

  Each is a reviewable event. Re-review the entry against the new pull; do not edit the output.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from watermark.config import Settings, get_settings
from watermark.hydrology.connectors.padus import (
    GroundwaterDependence,
    ProtectedArea,
    ProtectedAreaInventory,
)
from watermark.logging import get_logger
from watermark.yamlio import safe_load

log = get_logger(__name__)

__all__ = [
    "AppliedReceptor",
    "Curation",
    "CurationError",
    "CurationOverlay",
    "ReceptorEntry",
    "curate",
    "load_overlay",
    "overlay_path",
    "overlay_relpath",
]

# Overlays sit in their own subdirectory so a hand-authored file is never mistaken for
# connector output (the `data/reference/echo/curation/` convention).
_CURATION_SUBDIR = "curation"
_SUFFIX = "groundwater-dependence"

Outcome = Literal["applied", "conflict", "stale", "ambiguous"]
_BLOCKING: frozenset[Outcome] = frozenset({"conflict", "stale", "ambiguous"})


class CurationError(RuntimeError):
    """The overlay is malformed, or it no longer reconciles against the pull."""


class ReceptorEntry(BaseModel):
    """One reviewed classification, pinned to the PAD-US row it was reviewed against."""

    model_config = ConfigDict(extra="forbid")

    # --- the pin -----------------------------------------------------------------------
    unit_name: str  # Unit_Nm, exactly as PAD-US spells it
    state: str  # State_Nm
    feat_class: str  # FeatClass
    padus_gis_acres: float | None  # GIS_Acres observed when this was reviewed
    padus_local_designation: str | None  # Loc_Ds observed when this was reviewed
    # --- the classification ------------------------------------------------------------
    feature_type: str = Field(min_length=1)
    standing: Literal["verified", "reference"]
    basis: str = Field(min_length=1)
    citations: list[str] = Field(min_length=1)
    caveat: str | None = None
    issue: int | None = None  # the GitHub issue the entry was reviewed under


class OverlayMeta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject: str
    site: str  # the site slug this overlay belongs to; cross-checked on load
    rationale: str


class CurationOverlay(BaseModel):
    model_config = ConfigDict(extra="forbid")

    meta: OverlayMeta
    receptors: list[ReceptorEntry] = Field(default_factory=list)


class AppliedReceptor(BaseModel):
    """How one entry reconciled against one pull."""

    model_config = ConfigDict(extra="forbid")

    entry: ReceptorEntry
    outcome: Outcome
    detail: str | None = None  # what moved, for a blocking outcome


class Curation(BaseModel):
    """The result of reconciling a site's overlay against a pull."""

    model_config = ConfigDict(extra="forbid")

    relpath: str | None = None  # overlay path relative to settings.data_dir (None = no overlay)
    applied: list[AppliedReceptor] = Field(default_factory=list)

    @property
    def blocked(self) -> list[AppliedReceptor]:
        return [a for a in self.applied if a.outcome in _BLOCKING]


def overlay_relpath(site: str) -> str:
    """The overlay's path relative to the data dir."""
    return f"reference/padus/{_CURATION_SUBDIR}/{site}.{_SUFFIX}.yaml"


def overlay_path(site: str, *, settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    return settings.data_dir / overlay_relpath(site)


def load_overlay(site: str, *, settings: Settings | None = None) -> CurationOverlay | None:
    """The site's committed overlay, or ``None`` when it has none."""
    path = overlay_path(site, settings=settings)
    if not path.is_file():
        return None
    try:
        overlay = CurationOverlay.model_validate(safe_load(path.read_text(encoding="utf-8")) or {})
    except ValueError as exc:
        raise CurationError(f"{overlay_relpath(site)} is not a valid overlay: {exc}") from exc
    if overlay.meta.site != site:
        raise CurationError(
            f"{overlay_relpath(site)} declares site '{overlay.meta.site}', expected '{site}'"
        )
    pins = [(r.unit_name, r.state, r.feat_class) for r in overlay.receptors]
    if len(set(pins)) != len(pins):
        raise CurationError(f"{overlay_relpath(site)} carries two entries for the same unit")
    return overlay


def _same_acres(a: float | None, b: float | None) -> bool:
    if a is None or b is None:
        return a is b
    return abs(a - b) < 0.5  # PAD-US publishes whole acres on this layer


def _matches(entry: ReceptorEntry, area: ProtectedArea) -> bool:
    return (area.unit_name, area.state, area.feat_class) == (
        entry.unit_name,
        entry.state,
        entry.feat_class,
    )


def _reconcile(
    entry: ReceptorEntry, areas: list[ProtectedArea], radius_m: int
) -> tuple[AppliedReceptor, ProtectedArea | None]:
    hits = [a for a in areas if _matches(entry, a)]
    if not hits:
        return (
            AppliedReceptor(
                entry=entry,
                outcome="stale",
                detail=f"no unit of that name, state and feature class within {radius_m:,} m",
            ),
            None,
        )
    if len(hits) > 1:
        return (
            AppliedReceptor(
                entry=entry,
                outcome="ambiguous",
                detail=f"{len(hits)} units share that name, state and feature class",
            ),
            None,
        )
    area = hits[0]
    moved: list[str] = []
    if not _same_acres(entry.padus_gis_acres, area.gis_acres):
        moved.append(f"GIS_Acres reviewed {entry.padus_gis_acres}, now {area.gis_acres}")
    if entry.padus_local_designation != area.local_designation:
        moved.append(
            f"Loc_Ds reviewed {entry.padus_local_designation!r}, now {area.local_designation!r}"
        )
    if moved:
        return AppliedReceptor(entry=entry, outcome="conflict", detail="; ".join(moved)), None
    return AppliedReceptor(entry=entry, outcome="applied"), area


def _blocking_message(blocked: list[AppliedReceptor], relpath: str) -> str:
    lines = [
        f"{relpath} no longer reconciles against PAD-US; refusing to write.",
        "Re-review each entry against the new pull (do not edit the regenerated output):",
    ]
    lines += [f"  - {b.entry.unit_name} [{b.outcome}]: {b.detail}" for b in blocked]
    return "\n".join(lines)


def curate(
    inventory: ProtectedAreaInventory, *, settings: Settings | None = None
) -> tuple[ProtectedAreaInventory, Curation]:
    """Merge the site's overlay into ``inventory``; raise :class:`CurationError` if it cannot.

    A site with no overlay passes through untouched (``Curation.relpath is None``). Returns a
    new inventory; the input is not mutated.
    """
    settings = settings or get_settings()
    overlay = load_overlay(inventory.site, settings=settings)
    if overlay is None:
        return inventory, Curation()
    relpath = overlay_relpath(inventory.site)

    applied: list[AppliedReceptor] = []
    classified: dict[int, GroundwaterDependence] = {}
    for entry in overlay.receptors:
        result, area = _reconcile(entry, inventory.areas, inventory.radius_m)
        applied.append(result)
        if area is not None:
            classified[id(area)] = GroundwaterDependence(
                feature_type=entry.feature_type,
                standing=entry.standing,
                basis=entry.basis,
                citations=list(entry.citations),
                caveat=entry.caveat,
                overlay=relpath,
            )
    curation = Curation(relpath=relpath, applied=applied)
    if curation.blocked:
        raise CurationError(_blocking_message(curation.blocked, relpath))

    areas = [
        a.model_copy(update={"groundwater_dependence": classified[id(a)]})
        if id(a) in classified
        else a
        for a in inventory.areas
    ]
    log.info("padus_curation.applied", site=inventory.site, n=len(classified))
    return inventory.model_copy(update={"areas": areas, "curation": relpath}), curation
