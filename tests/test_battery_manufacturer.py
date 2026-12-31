"""A battery manufacturer's industrial connection and the receiving works are distinct."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from watermark.config import Settings
from watermark.models import InspectionExtraction
from watermark.pipeline.corpus import load_corpus
from watermark.site.facility import build_facility_feed, build_facility_summary
from watermark.sites import FacilityKind, FacilityLifecycle, SiteFacility, get_profile
from watermark.yamlio import safe_load


def test_battery_matches_ohio_epa_inspection() -> None:
    settings = Settings(site="jeffersonville", hydro_offline=True)
    fac = get_profile(settings.site).facility
    assert fac and fac.battery and fac.battery.indirect_discharge
    assert fac.kind is FacilityKind.BATTERY_MANUFACTURER and fac.is_instrument_grounded
    assert fac.status is FacilityLifecycle.LIVE
    path = fac.battery.record_relpath
    doc = safe_load((settings.extracted_dir / path).read_text())
    inspection = InspectionExtraction.model_validate(doc).inspection
    assert any(rel == path for rel, _ in load_corpus(settings).inspections)
    assert fac.name == fac.operator == inspection.facility
    assert fac.battery.classification == doc["inspection"]["classification"]
    assert fac.battery.classification in doc["source_text_excerpt"]
    assert path in (fac.operator_citation or "")
    link = fac.battery.indirect_discharge
    assert link.permit == inspection.permit_no
    assert link.receiving_plant == doc["inspection"]["receiving_plant"]
    assert link.receiving_plant_permit == doc["inspection"]["receiving_plant_permit"]
    assert path in link.citation
    assert not fac.battery.npdes_permits
    manifest = safe_load(
        (
            Path(__file__).resolve().parents[1]
            / "data/documents/oepa/jeffersonville/filename-map.yaml"
        ).read_text()
    )
    assert doc["meta"]["sha256"] == manifest["documents"][0]["sha256"]


def test_indirect_discharge_survives_projection_without_campus_estimates() -> None:
    profile = get_profile("jeffersonville")
    assert profile.campus is None and not profile.has_facility_power_basis
    settings = Settings(site=profile.slug)
    rows = build_facility_feed(settings)
    summary = build_facility_summary(settings)
    assert rows and summary
    (row,) = rows
    assert row.is_primary and row.kind == summary.primary_kind == FacilityKind.BATTERY_MANUFACTURER
    assert row.indirect_discharge and row.indirect_discharge.permit == "4DP00034*AP"
    assert row.indirect_discharge.receiving_plant_permit == "4PH00007"
    assert row.npdes_permits == () and row.npdes_citation is None
    assert row.it_load_mw is row.genset_count is row.end_use is None
    assert row.cooling_model == "off"
    mill = build_facility_feed(Settings(site="defiance"))
    assert mill and mill[0].npdes_permits == ("OH0151754",)
    assert mill[0].indirect_discharge is None


def test_battery_rejects_campus_fields_and_incomplete_records() -> None:
    fac = get_profile("jeffersonville").facility
    assert fac and fac.battery and fac.battery.indirect_discharge
    for change in (
        {"battery": None},
        {"kind": "data_center"},
        {"makeup_mgd": 1.0},
        {"cooling_model": "unknown"},
    ):
        with pytest.raises(ValidationError):
            SiteFacility.model_validate({**fac.model_dump(), **change})
    link = fac.battery.indirect_discharge
    for key in type(link).model_fields:
        with pytest.raises(ValidationError):
            type(link).model_validate({**link.model_dump(), key: " "})
    for permit in (link.permit, link.receiving_plant_permit):
        with pytest.raises(ValidationError, match="facility outfalls"):
            type(fac.battery).model_validate(
                {
                    **fac.battery.model_dump(),
                    "npdes_permits": (permit,),
                    "npdes_citation": link.citation,
                }
            )
