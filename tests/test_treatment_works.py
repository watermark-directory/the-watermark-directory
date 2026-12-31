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
