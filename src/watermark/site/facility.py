"""Project the active site's documented facilities into the `facility` bundle feed.

Generated from ``SiteProfile.facilities`` (the multi-facility model, #1628 / epic #1626 F2) — a
machine-readable projection, not a new extraction: each figure's provenance rides on the validated
model and is carried through verbatim, so nothing is re-keyed by hand across the seam. Peer of
:mod:`watermark.site.economics` (the feed IS the projected model). Facility-gated — ``None`` (feed
skipped) / summary absent for a site with no disclosed facility, exactly like the readiness
``facility`` domain gate.
"""

from __future__ import annotations

from watermark.config import Settings, get_settings
from watermark.facility.power import service_expansion
from watermark.facility_plan import BuildingPlan
from watermark.site.feeds import FacilityItem, FacilitySummary
from watermark.sites import SiteFacility, SiteProfile, active_profile
from watermark.sites._model import HB176Review
from watermark.yamlio import safe_load


def _committed_geometry(
    profile: SiteProfile, fac: SiteFacility, *, is_primary: bool, settings: Settings
) -> tuple[str | None, str | None]:
    """Resolve a facility's ``(parcels_relpath, footprint_relpath)`` for the feed (#1628 review).

    Only the PRIMARY (modeled) campus inherits the site-level geometry; a secondary campus carries
    ONLY its own (``None`` when it hasn't committed any) — inheriting the primary's would
    misattribute one campus's parcels to another. And a link is emitted only when the artifact
    actually exists under ``settings.data_dir`` — an ``[open]``/placeholder path that was never
    committed ships as ``null``, not a phantom link.
    """
    parcels: str | None
    footprint: str | None
    if is_primary:
        parcels, footprint = profile.facility_geometry(fac)
    else:
        parcels, footprint = fac.parcels_relpath, fac.footprint_relpath

    def _existing(relpath: str | None) -> str | None:
        return relpath if relpath and (settings.data_dir / relpath).is_file() else None

    return _existing(parcels), _existing(footprint)


def build_facility_feed(settings: Settings | None = None) -> list[FacilityItem] | None:
    """Project the active site's ``facilities`` into a list of :class:`FacilityItem` rows.

    Returns ``None`` (feed skipped) for a facility-less site. The first facility is the primary
    (modeled) campus; its geometry inherits the site default, secondaries carry only their own.
    """
    settings = settings or get_settings()
    profile = active_profile(settings)
    if not profile.facilities:
        return None
    items: list[FacilityItem] = []
    for i, fac in enumerate(profile.facilities):
        industrial = fac.industrial_record
        record = fac.installation or industrial
        parcels, footprint = _committed_geometry(
            profile, fac, is_primary=(i == 0), settings=settings
        )
        # Only the resolved facility footprint can supply a plan. Parcel and floor
        # areas cannot stand in for a measured building footprint.
        drawing = None
        equipment_plan = None
        acres = None
        citation = None
        if footprint:
            data = safe_load((settings.data_dir / footprint).read_text(encoding="utf-8"))
            if isinstance(data, dict):
                if data.get("building_plan") is not None:
                    drawing = BuildingPlan.model_validate(data["building_plan"])
                if data.get("equipment_plan") is not None:
                    equipment_plan = BuildingPlan.model_validate(data["equipment_plan"])
                area = data.get("building_footprint_acres")
                if isinstance(area, dict) and area.get("value") is not None:
                    if area.get("unit") != "acre" or not area.get("citation"):
                        raise ValueError(f"{footprint}: expected cited building area in acres")
                    acres, citation = area["value"], area["citation"]
        items.append(
            FacilityItem(
                key=fac.key,
                project_points=fac.project_points,
                map_boundary=fac.map_boundary,
                name=fac.name,
                is_primary=(i == 0),
                status=fac.status,
                status_reached=fac.status_reached,
                status_citation=fac.status_citation,
                kind=fac.kind,
                npdes_permits=record.npdes_permits if record else (),
                npdes_citation=record.npdes_citation if record else None,
                indirect_discharge=industrial.indirect_discharge if industrial else None,
                operator=fac.operator,
                operator_citation=fac.operator_citation,
                end_use=fac.end_use,
                end_use_citation=fac.end_use_citation,
                facility_type=fac.facility_type,
                hb176=fac.hb176 if isinstance(fac.hb176, HB176Review) else None,
                hb176_assessment=None if isinstance(fac.hb176, HB176Review) else fac.hb176,
                hb176_federal_lease=fac.hb176_federal_lease,
                infrastructure=fac.infrastructure,
                service_expansion=service_expansion(fac, settings),
                design_capacity=fac.design_capacity,
                it_load_mw=fac.it_load_mw,
                it_load_low_mw=fac.it_load_low_mw,
                it_load_high_mw=fac.it_load_high_mw,
                # Keep the two groundings distinct so the permit-vs-screening discriminant survives
                # (#1697 / #1628 review) — exactly one is set on a disclosed load, both None on [open].
                air_permit_citation=fac.air_permit_citation,
                air_permit_relpath=fac.air_permit_relpath,
                it_load_citation=fac.it_load_citation,
                it_load_grounding=fac.it_load_grounding,
                # The disclosed backup fleet (#1771). The cited total ships as the record's own
                # figure, marker and all — the frontend used to carry Lima's 313 MW / 114 gensets
                # / 2,750 ekW as TS literals duplicating these very fields.
                genset_count=fac.genset_count,
                genset_mw=fac.genset_mw,
                genset_rating_basis=fac.genset_rating_basis,
                genset_total_mw=fac.genset_total_mw,
                genset_total_approximate=fac.genset_total_approximate,
                genset_total_citation=fac.genset_total_citation,
                gross_floor_area_sqft=fac.gross_floor_area_sqft,
                disclosed_investment_usd=fac.disclosed_investment_usd,
                disclosure_citation=fac.disclosure_citation,
                cooling_model=fac.cooling_model,
                cooling_model_source=fac.cooling_model_source,
                cooling_model_citation=fac.cooling_model_citation,
                equipment=fac.equipment,
                building_plan=drawing,
                equipment_plan=equipment_plan,
                building_footprint_acres=acres,
                building_footprint_citation=citation,
                makeup_mgd=fac.makeup_mgd,
                makeup_citation=fac.makeup_citation,
                blowdown_mgd=fac.blowdown_mgd,
                blowdown_citation=fac.blowdown_citation,
                blowdown_is_ceiling=fac.blowdown_is_ceiling,
                parcels_relpath=parcels,
                footprint_relpath=footprint,
            )
        )
    return items


def build_facility_summary(settings: Settings | None = None) -> FacilitySummary | None:
    """The manifest's compact facility block: the PRIMARY campus's status + the facility count.

    ``None`` for a facility-less site, so the frontend badge reader defaults to ``investigation``.
    """
    settings = settings or get_settings()
    profile = active_profile(settings)
    primary = profile.facility
    if primary is None:
        return None
    return FacilitySummary(
        status=primary.status,
        status_reached=primary.status_reached,
        count=len(profile.facilities),
        primary_name=primary.name,
        primary_kind=primary.kind,
        primary_operator=primary.operator,
        primary_end_use=primary.end_use,
    )
