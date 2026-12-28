"""Per-chemical toxic screen vs Ohio WQS criteria over the committed RSEI/ECHO/7Q10 data (WS-07)."""

from __future__ import annotations

from watermark.config import Settings
from watermark.hydrology import toxics, units
from watermark.hydrology.model import ProvenancedValue
from watermark.rsei import RseiFacility


def _by_name(inv: toxics.ToxicDischargeInventory, needle: str) -> toxics.ToxicDischargeScreen:
    return next(s for s in inv.screens if needle in s.facility)


def _chem(s: toxics.ToxicDischargeScreen, needle: str) -> toxics.ChemicalScreen:
    return next(c for c in s.chemical_screens if needle in c.chemical)


def _crit(cs: toxics.ChemicalScreen, ctype: str) -> toxics.CriterionScreen:
    return next(c for c in cs.criteria if c.criterion_type == ctype)


# --- resolution / provenance (unchanged behaviour) -----------------------------------------
def test_screen_builds_and_the_refinery_majors_are_critical() -> None:
    inv = toxics.build_screen(Settings())
    assert inv.meta["water_releaser_count"] == len(inv.screens)
    # The three refinery-complex majors: heavy per-chemical loads exceeding an Ohio aquatic-life
    # criterion on a near-undiluted reach.
    for name in ("INEOS", "LIMA REFINING", "PCS NITROGEN"):
        assert _by_name(inv, name).flag == "critical"
    assert inv.meta["critical_count"] == len(inv.flagged) >= 3
    assert inv.meta["exceeding_chemical_count"] > 0


def test_lima_refining_receiving_water_is_echo_cited() -> None:
    s = _by_name(toxics.build_screen(Settings()), "LIMA REFINING")
    assert s.receiving_water_source == "connector"
    assert s.npdes_id == "OH0002623"
    assert s.receiving_water is not None and "OTTAWA" in s.receiving_water.upper()


def test_corridor_inference_is_tagged_and_cited() -> None:
    for name in ("INEOS", "PCS NITROGEN"):
        s = _by_name(toxics.build_screen(Settings()), name)
        assert s.receiving_water_source == "assumption"
        assert s.receiving_water == "Ottawa River"
        assert s.receiving_water_citation is not None
        assert "corridor" in s.receiving_water_citation.lower()
        assert "not independently cited" in s.receiving_water_citation.lower()


def test_low_flow_is_the_cited_7q10() -> None:
    s = _by_name(toxics.build_screen(Settings()), "LIMA REFINING")
    assert s.low_flow_7q10 is not None
    assert s.low_flow_7q10.source == "document"
    assert s.low_flow_7q10.value == 0.2


def test_uncharacterized_when_no_receiving_water() -> None:
    inv = toxics.build_screen(Settings())
    unchar = [s for s in inv.screens if s.flag == "uncharacterized"]
    assert unchar, "expected some facilities we cannot place on a cited reach"
    for s in unchar:
        assert s.receiving_water is None
        assert s.receiving_water_source is None
        assert s.low_flow_7q10 is None
        assert s.chemical_screens == []


# --- per-chemical screening (WS-07) ---------------------------------------------------------
def test_ammonia_is_ineos_top_water_chemical_and_screens_all_three_flows() -> None:
    """The screen keys on the *water* chemical (ammonia), not the all-media top-by-score."""
    s = _by_name(toxics.build_screen(Settings()), "INEOS")
    assert s.top_water_chemical is not None and "Ammonia" in s.top_water_chemical
    ammonia = _chem(s, "Ammonia")
    # Ammonia carries an acute + chronic Ohio criterion (no human-health value).
    types = {c.criterion_type for c in ammonia.criteria}
    assert {"acute", "chronic"} <= types and "human_health" not in types


def test_design_flow_matches_criterion_type() -> None:
    """acute -> 1Q10 (0 for the Ottawa), chronic -> 7Q10 (0.2), human health -> harmonic mean (4.8)."""
    s = _by_name(toxics.build_screen(Settings()), "LIMA REFINING")
    ammonia = _chem(s, "Ammonia")
    assert _crit(ammonia, "acute").design_flow.value == 0.0  # Ottawa 1Q10
    assert _crit(ammonia, "chronic").design_flow.value == 0.2  # cited 7Q10
    benzene = _chem(s, "Benzene")  # human-health only
    assert _crit(benzene, "human_health").design_flow.value == 4.8  # harmonic mean


def test_1q10_zero_acute_is_a_degenerate_exceedance_not_infinity() -> None:
    """At 1Q10 = 0 there is no acute assimilative capacity: flagged, but no Inf concentration."""
    s = _by_name(toxics.build_screen(Settings()), "LIMA REFINING")
    acute = _crit(_chem(s, "Ammonia"), "acute")
    assert acute.flag == "exceedance"
    assert acute.derived_concentration is None
    assert acute.exceedance_factor is None
    assert acute.loading_capacity_lb_day == 0.0
    assert acute.note is not None and "no assimilative capacity" in acute.note


def test_loading_capacity_and_exceedance_factor_math() -> None:
    """Chronic screen: loading capacity = criterion x Q x 8.34; factor = derived / criterion."""
    s = _by_name(toxics.build_screen(Settings()), "LIMA REFINING")
    chronic = _crit(_chem(s, "Ammonia"), "chronic")
    assert chronic.derived_concentration is not None and chronic.exceedance_factor is not None
    mgd = units.cfs_to_mgd(chronic.design_flow.value)
    expected_lc = chronic.criterion.value * mgd * 8.34
    assert chronic.loading_capacity_lb_day is not None
    assert abs(chronic.loading_capacity_lb_day - expected_lc) < 1e-2
    expected_factor = chronic.derived_concentration.value / chronic.criterion.value
    assert abs(chronic.exceedance_factor - expected_factor) < 5e-3
    # The criterion is a `reference` value citing the OAC rule; the concentration is derived.
    assert chronic.criterion.source == "reference" and "3745-1" in (
        chronic.criterion.citation or ""
    )
    assert chronic.derived_concentration.source == "derived"


def test_nitrate_screens_human_health_only() -> None:
    """Nitrate has no aquatic-life criterion — only the human-health (harmonic-mean) screen."""
    s = _by_name(toxics.build_screen(Settings()), "LIMA REFINING")
    nitrate = _chem(s, "Nitrate")
    assert {c.criterion_type for c in nitrate.criteria} == {"human_health"}


def test_no_criterion_chemical_is_reported_not_guessed() -> None:
    """A water chemical with no committed Ohio criterion is flagged no_criterion, empty criteria."""
    s = _by_name(toxics.build_screen(Settings()), "INEOS")
    glycol = _chem(s, "Ethylene glycol")
    assert glycol.flag == "no_criterion"
    assert glycol.criteria == []


def test_trace_discharger_with_only_zero_flow_acute_is_elevated_not_critical() -> None:
    """Teledyne's 5 lb of chromium: a degenerate 1Q10=0 acute 'exceedance' alone -> elevated.

    Critical is reserved for a *computed* chronic/nonzero-flow acute exceedance, so a trace
    discharger is never alarmistly flagged critical.
    """
    inv = toxics.build_screen(Settings())
    teledyne = _by_name(inv, "TELEDYNE")
    assert teledyne.water_pounds < 10
    assert teledyne.flag == "elevated"
    # It DOES carry the honest zero-capacity acute note (surfaced, not hidden).
    chrome = _chem(teledyne, "Chromium")
    acute = _crit(chrome, "acute")
    assert acute.flag == "exceedance" and acute.exceedance_factor is None
    # ...but no chemical has a computed aquatic-life exceedance.
    assert not any(
        c.criterion_type in ("acute", "chronic")
        and c.flag == "exceedance"
        and c.exceedance_factor is not None
        for cs in teledyne.chemical_screens
        for c in cs.criteria
    )


def test_human_health_approach_lifts_facility_to_elevated() -> None:
    """A human-health *approach* (no aquatic exceedance) flags the facility elevated (review #2).

    Symmetric with an aquatic-life approach — no aquatic/human-health asymmetry.
    """
    s = _by_name(toxics.build_screen(Settings()), "EQUILON")
    hh = _crit(_chem(s, "Benzene"), "human_health")
    assert hh.flag == "approach"  # ~0.1x the drinking-water benzene criterion at the harmonic mean
    # No aquatic-life exceedance anywhere on this facility...
    assert not any(
        c.criterion_type in ("acute", "chronic") and c.flag == "exceedance"
        for cs in s.chemical_screens
        for c in cs.criteria
    )
    # ...yet it is elevated — the human-health approach is not silently dropped to "context".
    assert s.flag == "elevated"


def test_stored_factor_and_flag_never_disagree() -> None:
    """exceedance_factor and flag derive from the same rounded value — no boundary mismatch (#1)."""
    inv = toxics.build_screen(Settings())
    for s in inv.screens:
        for cs in s.chemical_screens:
            for c in cs.criteria:
                if c.exceedance_factor is not None:
                    assert c.flag == toxics._criterion_flag(c.exceedance_factor), (
                        f"{cs.chemical} {c.criterion_type}: flag {c.flag} disagrees with "
                        f"factor {c.exceedance_factor}"
                    )


def test_every_critical_facility_has_a_computed_aquatic_exceedance() -> None:
    inv = toxics.build_screen(Settings())
    for s in inv.flagged:
        assert any(
            c.criterion_type in ("acute", "chronic")
            and c.flag == "exceedance"
            and c.exceedance_factor is not None
            for cs in s.chemical_screens
            for c in cs.criteria
        ), f"{s.facility} is critical without a computed exceedance"


def test_chemical_flag_is_the_worst_of_its_criteria() -> None:
    s = _by_name(toxics.build_screen(Settings()), "LIMA REFINING")
    ammonia = _chem(s, "Ammonia")
    assert ammonia.flag == "exceedance"  # chronic exceeds


# --- format helper --------------------------------------------------------------------------
def test_format_factor() -> None:
    assert toxics.format_factor(float("inf")) == "∞"
    assert toxics.format_factor(1.101) == "1.1x"
    assert toxics.format_factor(13007.2) == "13,007x"


# --- aggregate context helper (unchanged) ---------------------------------------------------
def test_screening_concentration_conversion() -> None:
    """1 lb/day into 1 cfs is the textbook ~0.186 mg/L; confirm the mass balance."""
    q7 = ProvenancedValue.from_document(1.0, "cfs", "test")
    conc = toxics._screening_concentration(365.0, q7)  # 365 lb/yr == 1 lb/day
    assert conc is not None
    assert abs(conc.value - 0.186) < 0.002
    assert conc.source == "derived" and conc.confidence == "low"


def test_zero_flow_or_zero_load_yields_no_aggregate_concentration() -> None:
    assert (
        toxics._screening_concentration(1000.0, ProvenancedValue.from_document(0.0, "cfs", "t"))
        is None
    )
    assert (
        toxics._screening_concentration(0.0, ProvenancedValue.from_document(0.2, "cfs", "t"))
        is None
    )


# --- annualization helper (unchanged) -------------------------------------------------------
def _fac_with_years(water_lbs: float, years: list[int]) -> object:
    from watermark.rsei import RseiFacility, RseiYearScore

    return RseiFacility(
        facility_id="TEST",
        facility_number="0",
        name="TEST",
        fips="39003",
        pounds_by_media={"water": water_lbs},
        first_year=years[0] if years else None,
        last_year=years[-1] if years else None,
        years=[
            RseiYearScore(year=y, score=0, cancer_score=0, noncancer_score=0, hazard=0, pounds=0)
            for y in years
        ],
    )


def test_annualizes_over_reporting_years_not_span() -> None:
    fac = _fac_with_years(1000.0, [1988, 2022])  # 2 reporting years, 35 calendar
    assert toxics._annual_water_pounds(fac) == 500.0


def test_annualize_guards_empty_year_record() -> None:
    assert toxics._annual_water_pounds(_fac_with_years(50.0, [])) == 50.0


# --- persistence ----------------------------------------------------------------------------
def test_write_load_roundtrip_preserves_chemical_screens(tmp_path: object) -> None:
    from pathlib import Path

    ref = Path(str(tmp_path))
    inv = toxics.build_screen(Settings())
    path = toxics.write_screen(inv, ref / "rsei")
    assert path.is_file()
    reloaded = toxics.load_screen(ref)
    assert reloaded is not None
    assert len(reloaded.screens) == len(inv.screens)
    assert reloaded.meta["critical_count"] == inv.meta["critical_count"]
    # The nested per-chemical screens survive the YAML round-trip.
    ineos = _by_name(reloaded, "INEOS")
    assert ineos.chemical_screens and any(cs.criteria for cs in ineos.chemical_screens)
    assert toxics.load_screen(ref / "nonexistent") is None


# --- permit-aware ECHO match (general-permit coverages are not "the" permit) -----------------
# Fixtures copy the rows ECHO returned for the Maumee pull committed in #2244
# (data/reference/echo/maumee-wwtp.all-npdes.yaml) and the RSEI facilities they were matched to
# by distance alone. Each case is a coverage held by another operator inside the tolerance.
_LIMA = frozenset({"LIMA"})

_PCS_COVERAGE = {
    "npdes_id": "OHGP00032",
    "name": "PCS NITROGEN OHIO, L.P.",
    "permit_type": "General Permit Covered Facility",
    "receiving_water": None,
    "latitude": 40.714167,
    "longitude": -84.132222,
}
_PCS_INDIVIDUAL = {
    "npdes_id": "OH0002615",
    "name": "PCS NITROGEN OHIO LP",
    "permit_type": "NPDES Individual Permit",
    "receiving_water": None,
    "latitude": 40.714167 + 0.00333,
    "longitude": -84.132222,
}
_BUCKEYE_LIMA_STATION = {
    "npdes_id": "OHGB00062",
    "name": "BUCKEYE PIPE LINE CO - LP LIMA STATION",
    "permit_type": "General Permit Covered Facility",
    "receiving_water": None,
    "latitude": 40.70,
    "longitude": -84.10,
}
_BUCKEYE_LIMA_SOUTH = {
    "npdes_id": "OHGB00037",
    "name": "BUCKEYE TERMINALS LIMA SOUTH TERMINAL",
    "permit_type": "General Permit Covered Facility",
    "receiving_water": None,
    "latitude": 40.69,
    "longitude": -84.12,
}


def _rsei(
    name: str,
    lat: float,
    lon: float,
    *,
    parent: str | None = None,
    npdes: str | None = None,
) -> RseiFacility:
    return RseiFacility(
        facility_id="FIXTURE",
        facility_number="0",
        name=name,
        parent_name=parent,
        fips="39003",
        latitude=lat,
        longitude=lon,
        npdes_permit=npdes,
        water_releases=True,
    )


def test_ineos_is_not_handed_pcs_nitrogens_coverage_at_distance_zero() -> None:
    ineos = _rsei("INEOS NITRILES USA LLC", 40.714167, -84.132222, parent="INEOS NITRILES USA LLC")
    # PCS's individual permit is 0.00333 deg away — outside the tolerance, so nothing matches.
    assert toxics._match_echo(ineos, [_PCS_COVERAGE, _PCS_INDIVIDUAL], place=_LIMA) is None


def test_mplx_is_not_handed_buckeyes_lima_station_coverage() -> None:
    mplx = _rsei(
        "MPLX TERMINALS LLC - LIMA OH TERMINAL",
        40.70 + 0.00177,
        -84.10,
        parent="MARATHON PETROLEUM CORP",
    )
    assert toxics._match_echo(mplx, [_BUCKEYE_LIMA_STATION], place=_LIMA) is None


def test_equilon_is_not_handed_buckeyes_lima_south_coverage() -> None:
    # Probably the same terminal under a later operator — but no record here says so, and
    # "LIMA", "SOUTH" and "TERMINAL" name a place and a kind of facility, not an operator.
    equilon = _rsei("EQUILON ENTERPRISES LLC LIMA SOUTH TERMINAL", 40.69, -84.12)
    assert toxics._match_echo(equilon, [_BUCKEYE_LIMA_SOUTH], place=_LIMA) is None


def test_a_coverage_echo_cites_to_a_water_is_still_not_another_operators_permit() -> None:
    cited = {**_PCS_COVERAGE, "receiving_water": "OTTAWA RIVER"}
    ineos = _rsei("INEOS NITRILES USA LLC", 40.714167, -84.132222)
    assert toxics._match_echo(ineos, [cited], place=_LIMA) is None


def test_individual_permit_wins_over_a_nearer_coverage_of_the_same_operator() -> None:
    # The coverage sits 0.0003 deg away, the individual permit 0.0012 — both inside tolerance.
    pcs = _rsei("PCS NITROGEN OHIO L.P.", 40.714167 + 0.0003, -84.132222)
    near_individual = {**_PCS_INDIVIDUAL, "latitude": 40.714167 + 0.0015}
    match = toxics._match_echo(pcs, [_PCS_COVERAGE, near_individual], place=_LIMA)
    assert match is not None
    assert match["npdes_id"] == "OH0002615"


def test_a_coverage_is_admitted_on_operator_name_agreement() -> None:
    pcs = _rsei("PCS NITROGEN OHIO L.P.", 40.714167, -84.132222, parent="NUTRIEN US CORP A INC.")
    match = toxics._match_echo(pcs, [_PCS_COVERAGE], place=_LIMA)
    assert match is not None
    assert match["npdes_id"] == "OHGP00032"


def test_a_coverage_is_admitted_when_tri_reports_its_permit_number() -> None:
    equilon = _rsei("EQUILON ENTERPRISES LLC LIMA SOUTH TERMINAL", 40.69, -84.12, npdes="OHGB00037")
    match = toxics._match_echo(equilon, [_BUCKEYE_LIMA_SOUTH], place=_LIMA)
    assert match is not None
    assert match["npdes_id"] == "OHGB00037"


def test_place_name_alone_is_not_operator_agreement() -> None:
    assert not toxics._name_tokens("BUCKEYE TERMINALS LIMA SOUTH TERMINAL", place=_LIMA) & (
        toxics._name_tokens("EQUILON ENTERPRISES LLC LIMA SOUTH TERMINAL", place=_LIMA)
    )


def test_committed_screen_attaches_no_other_operators_coverage() -> None:
    inv = toxics.build_screen(Settings())
    by_id = {s.rsei_facility_id: s for s in inv.screens}
    for rsei_id in ("45805BPCHMFORTA", "45804MRTHN2990S", "45804LMTRM1500B"):
        assert by_id[rsei_id].npdes_id is None, rsei_id
    # Individual permits are untouched.
    assert by_id["45802RCDNH1900F"].npdes_id == "OH0002615"
    assert by_id["45804SHLCM1150S"].npdes_id == "OH0002623"
    assert by_id["45804SRMYL1155B"].npdes_id == "OH0111198"
