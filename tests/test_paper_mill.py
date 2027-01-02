"""The ``paper_mill`` facility kind, and Defiance's mill (#2418).

A second kind of facility that is not a data center. These tests hold four things. The kind is
one closed vocabulary Python and TypeScript agree on. A mill cannot carry a campus dimension, by
type, so no model can size it as a campus. A mill is named and grounded by an instrument, and the
block that says so cannot be left empty. And Defiance's registered mill says only what its
committed permit extraction says: the profile is checked against the record, not the other way.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest
from pydantic import ValidationError

from watermark.config import Settings
from watermark.facility.power import derive_power_basis
from watermark.hydrology import cooling_models
from watermark.hydrology.cooling import derive_cooling_basis
from watermark.site import impact_study
from watermark.site import readiness as readiness_mod
from watermark.sites import (
    SITES,
    CoolingModelType,
    DcEndUse,
    FacilityKind,
    FacilityLifecycle,
    GensetRatingBasis,
    ItLoadGrounding,
    PaperMill,
    SiteFacility,
    get_profile,
)
from watermark.yamlio import safe_load

if TYPE_CHECKING:
    from collections.abc import Callable

_REPO = Path(__file__).resolve().parents[1]
_WEB_CORE = _REPO / "web" / "packages" / "core" / "src"
_EXTRACTED = _REPO / "data" / "extracted"
DEFIANCE = "defiance"


def _mill(**overrides: object) -> PaperMill:
    base: dict[str, object] = {
        "classification": "SIC 2621, Papermills",
        "classification_citation": "NPDES fact sheet, p. 7 [verified]",
        "record_relpath": "oepa/test/permit.npdes.yaml",
        "record_citation": "NPDES permit, p. 1 [verified]",
    }
    base.update(overrides)
    return PaperMill(**base)  # type: ignore[arg-type]


def _mill_facility(**overrides: object) -> SiteFacility:
    base: dict[str, object] = {
        "name": "Test Mill",
        "status": FacilityLifecycle.CONSTRUCTION,
        "kind": FacilityKind.PAPER_MILL,
        "mill": _mill(),
        "cooling_model": CoolingModelType.OFF,
        "cooling_model_source": "assumption",
        "cooling_model_citation": "not a data-center facility",
    }
    base.update(overrides)
    return SiteFacility(**base)  # type: ignore[arg-type]


# --- the vocabulary -----------------------------------------------------------------------


def test_the_kind_enum_matches_the_typescript_union() -> None:
    feeds = (_WEB_CORE / "feeds.ts").read_text()
    union = re.search(r"export type FacilityKind =([^;]+);", feeds)
    assert union is not None
    assert re.findall(r'"([a-z_]+)"', union.group(1)) == [k.value for k in FacilityKind]


def test_the_kinds_the_study_takes_are_the_same_on_both_tiers() -> None:
    """One allowlist, two copies. A kind in neither is refused on both tiers."""
    facility = (_WEB_CORE / "facility.ts").read_text()
    block = re.search(r"export const STUDY_PROJECT_KINDS = \[(.*?)\] as const", facility, re.S)
    assert block is not None
    listed = set(re.findall(r'"([a-z_]+)"', block.group(1)))
    assert listed == set(impact_study._STUDY_PROJECT_KINDS)
    assert FacilityKind.PAPER_MILL.value not in listed
    # Every refused kind has a name a reader can be shown, on both tiers.
    refused = {k.value for k in FacilityKind} - listed
    assert refused == set(impact_study._KIND_LABELS)
    labels = re.search(r"const KIND_LABELS[^=]*=\s*\{(.*?)\};", facility, re.S)
    assert labels is not None
    assert dict(re.findall(r'([a-z_]+): "([^"]+)"', labels.group(1))) == impact_study._KIND_LABELS


def test_the_registry_holds_exactly_these_non_data_center_facilities() -> None:
    """A kind is added on an instrument. This is the whole list, so a third is a reviewed edit."""
    other = {
        slug: p.facility.kind
        for slug, p in SITES.items()
        if p.facility is not None and not p.facility.is_data_center
    }
    assert other == {
        "wpafb": FacilityKind.FEDERAL_INSTALLATION,
        DEFIANCE: FacilityKind.PAPER_MILL,
        "jeffersonville": FacilityKind.BATTERY_MANUFACTURER,
        "akron": FacilityKind.TREATMENT_WORKS,
        "ashville": FacilityKind.TREATMENT_WORKS,
        "athens": FacilityKind.TREATMENT_WORKS,
        "bryan": FacilityKind.TREATMENT_WORKS,
        "bucyrus": FacilityKind.TREATMENT_WORKS,
        "canton": FacilityKind.TREATMENT_WORKS,
        "chillicothe": FacilityKind.TREATMENT_WORKS,
        "cincinnati": FacilityKind.TREATMENT_WORKS,
        "cleveland": FacilityKind.TREATMENT_WORKS,
        "columbus": FacilityKind.TREATMENT_WORKS,
        "coshocton": FacilityKind.TREATMENT_WORKS,
        "fort-recovery": FacilityKind.TREATMENT_WORKS,
        "fremont": FacilityKind.TREATMENT_WORKS,
        "greenville": FacilityKind.TREATMENT_WORKS,
        "hamilton-middletown": FacilityKind.TREATMENT_WORKS,
        "johnstown": FacilityKind.TREATMENT_WORKS,
        "lancaster": FacilityKind.TREATMENT_WORKS,
        "lebanon": FacilityKind.TREATMENT_WORKS,
        "logan": FacilityKind.TREATMENT_WORKS,
        "lordstown": FacilityKind.STEAM_ELECTRIC_STATION,
        "mansfield": FacilityKind.TREATMENT_WORKS,
        "newark": FacilityKind.TREATMENT_WORKS,
        "oregon": FacilityKind.TREATMENT_WORKS,
        "ottawa": FacilityKind.TREATMENT_WORKS,
        "piketon": FacilityKind.TREATMENT_WORKS,
        "shalersville": FacilityKind.TREATMENT_WORKS,
        "tiffin": FacilityKind.TREATMENT_WORKS,
        "toledo": FacilityKind.TREATMENT_WORKS,
        "violet-township": FacilityKind.TREATMENT_WORKS,
        "wapakoneta": FacilityKind.TREATMENT_WORKS,
        "xenia": FacilityKind.TREATMENT_WORKS,
        "youngstown": FacilityKind.TREATMENT_WORKS,
        "zanesville": FacilityKind.TREATMENT_WORKS,
    }


# --- the refusal, at the type level -------------------------------------------------------

# Every campus dimension, each with a value a data center could legitimately carry. Set one at a
# time on a mill, each must be refused by name.
_CAMPUS_ONLY: dict[str, object] = {
    "hb176_federal_lease": "Federal lease, exhibit A",
    "hb176": {
        "as_of": "2027-01-02",
        "incentive": "Prior award",
        "outstanding": "Obtain agreement",
        "geography": "Check footprint",
        "environment": "Check permit",
        "scenario_mw": 100,
        "scenario_basis": "Illustration",
        "scenario_years": 10,
        "analysis_url": "https://example.org/analysis",
        "records_url": "https://example.org/records",
    },
    "infrastructure": {
        "instrument": "permit",
        "party": "Applicant",
        "citation": "Approval, p. 1",
        "source_url": "https://example.org/approval",
        "metric": "Authorized wetland fill",
        "quantity": 0.07,
        "unit": "acres",
        "scope": "Mixed development",
    },
    "expansion_request_relpath": "extracted/grid/example.yaml",
    "design_capacity": {
        "mw": 10,
        "applicant": "Example",
        "record_relpath": "test/example.yaml",
        "citation": "Form 1",
    },
    "it_load_mw": 100.0,
    "it_load_low_mw": 80.0,
    "it_load_high_mw": 120.0,
    "it_load_citation": "floor-area screening [inference]",
    "it_load_source": ItLoadGrounding.SCREENING,
    "load_scope": "phase 1",
    "air_permit_citation": "Air PTI [verified]",
    "other_phase_tower_citation": "Permit, response 15",
    "air_permit_relpath": "permits/air.epa.yaml",
    "equipment": {"record": "permits/air.epa.yaml", "generators": 40, "scope": "hall units"},
    "genset_count": 40,
    "genset_mw": 2.5,
    "genset_rating_basis": GensetRatingBasis.DISCLOSED,
    "genset_total_mw": 100.0,
    "genset_total_citation": "Air PTI [verified]",
    "genset_stack_citation": "Air PTI [verified]",
    "end_use": DcEndUse.HYPERSCALE,
    "gross_floor_area_sqft": 1_000_000,
    "disclosed_investment_usd": 1e9,
    "blowdown_mgd": 4.8,
    "blowdown_is_ceiling": True,
    "makeup_mgd": 8.3,
    "wue_l_per_kwh": 1.8,
    "cycles_of_concentration": 4.0,
    "heat_reject_multiplier": 1.15,
}


@pytest.mark.parametrize("field", sorted(_CAMPUS_ONLY))
def test_a_mill_cannot_carry_a_campus_dimension(field: str) -> None:
    with pytest.raises(ValidationError, match="carries no data-center dimensions") as exc:
        _mill_facility(**{field: _CAMPUS_ONLY[field]})
    assert field in str(exc.value)


def test_the_campus_only_list_covers_every_sizing_field_on_the_model() -> None:
    """A dimension added to ``SiteFacility`` later must be sorted on purpose.

    Every field is either one a mill may carry (identity, status, the cooling pin, geometry
    links, free-text type) or one refused above. A new field in neither set fails here, so it
    cannot become a way to size a mill by default.
    """
    allowed = {
        "name",
        "key",
        "status",
        "status_reached",
        "status_citation",
        "kind",
        "installation",
        "mill",
        "station",
        "battery",
        "works",
        "operator",
        "operator_citation",
        "footprint_relpath",
        "parcels_relpath",
        "project_points",
        "map_boundary",
        "cooling_model",
        "cooling_model_citation",
        "cooling_model_source",
        # Free text and its citation, paired by their own validator; no model sizes from them.
        "facility_type",
        "disclosure_citation",
    }
    # Refused through the field each is paired with: set alone they fail their own pairing
    # rule, and set with their partner the partner is refused above.
    refused_via_partner = {
        "end_use_citation": "end_use",
        "blowdown_citation": "blowdown_mgd",
        "makeup_citation": "makeup_mgd",
        "wue_citation": "wue_l_per_kwh",
        "cycles_citation": "cycles_of_concentration",
        "heat_reject_multiplier_citation": "heat_reject_multiplier",
        "genset_total_approximate": "genset_total_mw",
        "genset_stack_height_m": "genset_stack_citation",
        "genset_stack_diameter_m": "genset_stack_citation",
        "genset_stack_exit_velocity_ms": "genset_stack_citation",
        "genset_stack_exit_temp_k": "genset_stack_citation",
    }
    assert set(refused_via_partner.values()) <= set(_CAMPUS_ONLY)
    fields = set(SiteFacility.model_fields)
    assert fields == allowed | set(_CAMPUS_ONLY) | set(refused_via_partner)


def test_a_mill_must_pin_the_data_center_cooling_model_off() -> None:
    with pytest.raises(ValidationError, match="must pin cooling_model=off"):
        _mill_facility(
            cooling_model=CoolingModelType.UNKNOWN,
            cooling_model_citation="cooling method not disclosed in the record",
        )


def test_the_kind_and_its_block_travel_together() -> None:
    with pytest.raises(ValidationError, match="disagree"):
        _mill_facility(mill=None)
    with pytest.raises(ValidationError, match="disagree"):
        _mill_facility(kind=FacilityKind.DATA_CENTER)
    with pytest.raises(ValidationError, match="disagree"):
        _mill_facility(kind=FacilityKind.FEDERAL_INSTALLATION)
    # And a campus cannot pick the block up.
    lima = SITES["lima"].facility
    assert lima is not None
    with pytest.raises(ValidationError, match="disagree"):
        SiteFacility.model_validate({**lima.model_dump(), "mill": _mill().model_dump()})


@pytest.mark.parametrize(
    "field",
    ["classification", "classification_citation", "record_relpath", "record_citation"],
)
def test_a_mill_is_named_and_grounded_by_an_instrument(field: str) -> None:
    """The kind is a claim, so the words it rests on and the record they are in are required."""
    with pytest.raises(ValidationError):
        _mill(**{field: "  "})
    data = _mill().model_dump()
    del data[field]
    with pytest.raises(ValidationError):
        PaperMill.model_validate(data)


def test_a_mill_permit_id_carries_its_citation() -> None:
    with pytest.raises(ValidationError, match="set together"):
        _mill(npdes_permits=("OH0000000",))
    with pytest.raises(ValidationError, match="set together"):
        _mill(npdes_citation="permit p. 1")


def test_a_mill_is_graded_on_its_record_not_on_being_named() -> None:
    assert _mill_facility().is_instrument_grounded is True
    press = _mill_facility(mill=_mill(record_source="reference"))
    assert press.is_instrument_grounded is False


# --- Defiance's mill, against its own record ----------------------------------------------


def _record(relpath: str) -> dict[str, Any]:
    data = safe_load((_EXTRACTED / relpath).read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def test_defiances_mill_says_only_what_its_permit_says() -> None:
    fac = get_profile(DEFIANCE).facility
    assert fac is not None
    assert fac.mill is not None
    assert fac.kind is FacilityKind.PAPER_MILL

    permit = _record(fac.mill.record_relpath)
    assert permit["kind"] == "npdes"
    # The issued permit, not a draft or an application: it carries an action date and a signature.
    assert permit["issuance"]["permit_no"] == "2IA00004*AD"
    assert permit["issuance"]["action_date"] == "2025-12-01"
    assert permit["issuance"]["signed_by"] == "John Logue, Director"
    assert fac.operator == permit["issuance"]["permittee"]
    assert fac.mill.npdes_permits == (permit["issuance"]["application_no"],)
    for printed in ("2IA00004*AD", "2025-12-01", "River Mile 70.8", "4.8 MGD", "8.3 MGD"):
        assert printed in fac.mill.record_citation
    assert permit["discharge_location"]["river_mile"] == 70.8
    assert permit["effluent_limits_outfall_001"]["loading_basis_flow_mgd"] == 4.8
    assert permit["cooling_water_intake"]["design_intake_mgd"] == 8.3


def test_defiances_kind_and_stage_are_the_fact_sheets_words() -> None:
    fac = get_profile(DEFIANCE).facility
    assert fac is not None
    assert fac.mill is not None
    sheet = _record("oepa/defiance/edoc-3919574.npdes.yaml")
    described = sheet["facility_description"]
    # The kind: SIC 2621, Papermills, on the page the citation names.
    assert described["classification"]["sic"] == "2621"
    assert described["classification"]["sic_name"] == "Papermills"
    assert fac.mill.classification == "SIC 2621, Papermills"
    assert "edoc-3919574.npdes.yaml" in fac.mill.classification_citation
    assert f"p. {described['classification']['page']}" in fac.mill.classification_citation
    # The stage: the mill is being built. Nothing held says it has started up.
    assert described["stage_quote"] == (
        "First Quality Tissue is constructing a paper mill in Defiance, OH."
    )
    assert fac.status is FacilityLifecycle.CONSTRUCTION


def test_no_campus_model_sizes_defiances_mill() -> None:
    profile = get_profile(DEFIANCE)
    fac = profile.facility
    assert fac is not None
    assert profile.campus is None
    assert profile.has_facility_power_basis is False
    assert cooling_models.resolve_cooling_model(fac) is CoolingModelType.OFF
    assert cooling_models.reject_heat_load(fac) is None
    settings = Settings(site=DEFIANCE, hydro_offline=True)
    assert derive_power_basis(settings=settings) is None
    basis = derive_cooling_basis(settings=settings)
    assert basis.cooling_model is CoolingModelType.OFF
    # An explicit zero for the DATA-CENTER cooling model, never the mill's 8.3 MGD intake.
    assert basis.headline_makeup().value == 0


def test_defiances_facility_domain_is_live_on_the_permit() -> None:
    assert readiness_mod._facility_state(get_profile(DEFIANCE)) == "live"


# --- the bundle ---------------------------------------------------------------------------

_CAMPUS_COLUMNS = (
    "hb176_federal_lease",
    "hb176",
    "infrastructure",
    "service_expansion",
    "design_capacity",
    "it_load_mw",
    "it_load_low_mw",
    "it_load_high_mw",
    "it_load_citation",
    "air_permit_citation",
    "air_permit_relpath",
    "equipment",
    "building_plan",
    "building_footprint_acres",
    "building_footprint_citation",
    "genset_count",
    "genset_mw",
    "genset_rating_basis",
    "genset_total_mw",
    "genset_total_citation",
    "end_use",
    "gross_floor_area_sqft",
    "disclosed_investment_usd",
)


def _feed(bundle: Path, name: str) -> Any:
    return json.loads((bundle / "feeds" / f"{name}.json").read_text(encoding="utf-8"))


def test_the_facility_feed_carries_the_mill_and_no_campus_column(
    site_bundle: Callable[[str], Path],
) -> None:
    bundle = site_bundle(DEFIANCE)
    rows = _feed(bundle, "facility")
    assert [r["kind"] for r in rows] == ["paper_mill", "treatment_works"]
    row = rows[0]
    assert row["is_primary"] is True
    assert row["status"] == "construction"
    assert row["cooling_model"] == "off"
    assert {c: row[c] for c in _CAMPUS_COLUMNS} == dict.fromkeys(_CAMPUS_COLUMNS)
    manifest = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["readiness"]["domains"]["facility"] == "live"
    assert manifest["facility"]["status"] == "construction"


def test_the_mill_carries_no_demand_pressure_feed(site_bundle: Callable[[str], Path]) -> None:
    """A facility with no IT load carries no demand-pressure feed (#1446, decided 2026-12-24).

    That feed is a demand-to-price sensitivity derived from a campus power basis. The mill has no
    megawatt figure on the record, so nothing is written for it: not a zero row, not a bracket.
    Its facility domain is still ``live``, because the domain is graded on the instrument.
    """
    bundle = site_bundle(DEFIANCE)
    assert not (bundle / "feeds" / f"{readiness_mod.FACILITY_FEED}.json").exists()
    manifest = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
    names = {f["name"] if isinstance(f, dict) else f for f in manifest["feeds"]}
    assert readiness_mod.FACILITY_FEED not in names
    assert manifest["readiness"]["domains"]["facility"] == "live"


def test_the_study_computes_no_campus_chapter_for_the_mill(
    site_bundle: Callable[[str], Path],
) -> None:
    """Every project chapter is a Watch, and says a mill is on the record.

    "No disclosed project" would deny a permit the site holds. A gap would ask the mill for a
    campus's records: a cooling method, an air permit for backup generators.
    """
    rows = {r["chapter"]: r["model"] for r in _feed(site_bundle(DEFIANCE), "impact-study")}
    watch = {cid for cid, m in rows.items() if m["status"] == "na"}
    assert {"project", "water-supply", "heat", "air", "stormwater", "fiscal"} <= watch
    for cid in watch:
        (reason,) = rows[cid]["statusReasons"]
        assert reason.startswith(
            "First Quality Tissue Midwest is a paper mill. This chapter uses a data-center model"
        ), cid
        assert rows[cid]["facilityKey"] is None
        assert rows[cid]["stats"] == []


def test_a_federal_installation_is_still_the_studys_project(
    site_bundle: Callable[[str], Path],
) -> None:
    """The mill's refusal changes nothing at WPAFB, whose study hosts the enclave's modules."""
    rows = {r["chapter"]: r for r in _feed(site_bundle("wpafb"), "impact-study")}
    assert rows["project"]["model"]["status"] == "data"
    assert rows["water-supply"]["facility_key"] == "wright-patterson-afb"
    assert all(
        "This chapter uses a data-center model" not in reason
        for r in rows.values()
        for reason in r["model"]["statusReasons"]
    )
