"""Check the permit and lot independently for every treatment works."""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError
from shapely.geometry import shape

from watermark.models import TreatmentAuthorization
from watermark.sites import SITES, CoolingModelType, FacilityKind, TreatmentWorks
from watermark.yamlio import safe_load

DATA = Path(__file__).resolve().parents[1] / "data"


def test_treatment_works_match_their_permit_and_have_their_own_lots() -> None:
    permits: set[str] = set()
    for slug, profile in SITES.items():
        fac = profile.facility
        if fac is None or fac.kind != FacilityKind.TREATMENT_WORKS:
            continue
        works = fac.works
        assert works is not None and fac.is_instrument_grounded
        assert fac.cooling_model == CoolingModelType.OFF and fac.it_load_mw is None
        assert profile.campus is None
        record = DATA / "extracted" / works.record_relpath
        permit = safe_load(record.read_text())["permit"]
        assert fac.name == permit["facility_name"]
        assert fac.operator == permit.get("permittee", permit.get("applicant"))
        assert works.npdes_permits == (permit["application_no"],)
        assert permit["permit_no"] in works.record_citation
        assert permit["application_no"] not in permits
        permits.add(permit["application_no"])
        parcels, _ = profile.facility_geometry(fac)
        assert parcels.startswith(f"reference/{slug}/")
        if slug in {"mansfield", "lebanon"}:
            assert parcels != profile.parcels_relpath
        features = json.loads((DATA / parcels).read_text())["features"]
        assert features
        for feature in features:
            assert feature["properties"]["parcel_id"]
            polygon = shape(feature["geometry"])
            assert polygon.geom_type in {"Polygon", "MultiPolygon"}
            assert polygon.is_valid and not polygon.is_empty, slug
    assert permits


def test_authorization_rejects_a_mismatched_source_or_an_indirect_permit() -> None:
    record = safe_load((DATA / "extracted/akron/treatment-works.yaml").read_text())
    record["permit"]["permit_no"] = "2PD00025*UD"
    with pytest.raises(ValidationError, match="Ohio permit number"):
        TreatmentAuthorization.model_validate(record)
    facility = SITES["akron"].facility
    assert facility and facility.works
    data = facility.works.model_dump()
    data.update(npdes_permits=[], npdes_citation=None)
    with pytest.raises(ValidationError, match="direct NPDES"):
        TreatmentWorks.model_validate(data)


def test_oregon_city_plant_has_two_tax_ids_on_one_boundary() -> None:
    site = SITES["oregon"]
    plant = site.facility
    assert plant and plant.works and plant.map_boundary
    assert plant.works.npdes_permits == ("OH0052914",)
    assert site.campus is None and not site.has_facility_power_basis
    features = json.loads((DATA / site.facility_geometry(plant)[0]).read_text())["features"]
    assert (
        {f["properties"]["parcel_id"] for f in features}
        == set(plant.map_boundary.identifiers)
        == {"4400434", "4400436"}
    )
    first, second = features
    assert shape(first["geometry"]).equals(shape(second["geometry"]))
    for feature in features:
        props = feature["properties"]
        assert props["owner"] == "OREGON CITY OF"
        assert props["situs_address"].startswith("1570 DUPONT RD,")


def test_secondary_plant_locations_and_monitoring_match_the_permit() -> None:
    inventory = {
        row["npdes_id"]: row
        for path in (DATA / "reference/echo").glob("*.potw.yaml")
        for row in safe_load(path.read_text())["facilities"]
    }
    for slug, profile in SITES.items():
        for facility in profile.facilities[1:]:
            works = facility.works
            if not works or not facility.project_points:
                continue
            permit = safe_load((DATA / "extracted" / works.record_relpath).read_text())["permit"]
            number = permit["application_no"]
            assert works.npdes_permits == (number,)
            assert facility.name == permit["facility_name"]
            assert facility.map_boundary is None and facility.it_load_mw is None
            (point,) = facility.project_points
            assert point.latitude == inventory[number]["latitude"]
            assert point.longitude == inventory[number]["longitude"]
            for year in (2025, 2026):
                path = DATA / "extracted" / slug / f"{number.lower()}-{year}.dmr.yaml"
                report = safe_load(path.read_text())["permit"]
                assert report["npdes_id"] == number
                assert report["window"] == f"{year}-01-01..{year}-12-31"
