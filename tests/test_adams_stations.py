"""Adams County has one campus and two historical steam stations."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from watermark.config import Settings
from watermark.site.facility import build_facility_feed
from watermark.sites import FacilityKind, FacilityLifecycle, SiteFacility, get_profile
from watermark.yamlio import safe_load


def test_stations_match_their_own_discharge_records() -> None:
    profile = get_profile("west-union")
    campus, *stations = profile.facilities
    assert profile.campus is campus
    assert campus.key == "buck-canyon"
    assert not profile.has_facility_power_basis
    extracted = Path(__file__).resolve().parents[1] / "data/extracted"
    for facility, permit in zip(stations, ("OH0004316", "OH0060046"), strict=True):
        assert facility.kind is FacilityKind.STEAM_ELECTRIC_STATION
        assert facility.is_instrument_grounded
        station = facility.station
        assert station is not None
        record = safe_load((extracted / station.record_relpath).read_text())
        assert facility.name == record["facility_name"]
        assert station.npdes_permits == (permit,) == (record["npdes_id"],)
        assert station.classification == record["classification"] == facility.facility_type
        assert record["coal_boilers_permanently_shut_down_by"] == "2018-06-01"
        assert facility.status is FacilityLifecycle.DECOMMISSIONED
        assert facility.status_reached is FacilityLifecycle.OPERATING
        with pytest.raises(ValidationError, match="disagree"):
            SiteFacility.model_validate({**facility.model_dump(), "station": None})
        with pytest.raises(ValidationError, match="no data-center dimensions"):
            SiteFacility.model_validate({**facility.model_dump(), "makeup_mgd": 1.0})


def test_station_rows_never_borrow_campus_geometry_or_load() -> None:
    rows = build_facility_feed(Settings(site="west-union"))
    assert rows
    assert [row.key for row in rows] == ["buck-canyon", "stuart-station", "killen-station"]
    assert rows[0].is_primary
    for row in rows[1:]:
        assert not row.is_primary
        assert row.parcels_relpath is row.footprint_relpath is None
        assert row.it_load_mw is row.genset_count is None
        assert row.cooling_model == "off"
