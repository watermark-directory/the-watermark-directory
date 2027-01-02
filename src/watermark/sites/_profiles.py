"""The registered :class:`SiteProfile` literals + the ``SITES`` registry (#597 split).

One profile per watershed point. Lima is the live reference build; basin sites come online
via their onboarding issues. Per-profile values that equal the network-wide default
(Ohio ``eia_state``/``gnis_default_state``, the 136th GA, ``serving_utility_source``) are
omitted here and supplied by the :class:`SiteProfile` model defaults — only the outliers
(Fort Wayne/Indiana, Lima's corpus-grounded utility source) carry an explicit value.
"""

from __future__ import annotations

from watermark.facility.screening import ceiling_screen, design_screen, floor_area_screen
from watermark.sites._gis_schemas import (
    ADAMS_PARCEL_SCHEMA,
    ALLEN_IN_PARCEL_SCHEMA,
    CHAMPAIGN_PARCEL_SCHEMA,
    CLARK_PARCEL_SCHEMA,
    CLINTON_PARCEL_SCHEMA,
    ERIE_PARCEL_SCHEMA,
    FINDLAY_ZONING_SCHEMA,
    FORT_WAYNE_ZONING_SCHEMA,
    LIMA_FLOOD_SCHEMA,
    LIMA_PARCEL_SCHEMA,
    LIMA_ZONING_SCHEMA,
    LUCAS_AREIS_PARCEL_SCHEMA,
    LUCAS_ZONING_SCHEMA,
    MIAMI_PARCEL_SCHEMA,
    MIDDLETON_ZONING_SCHEMA,
    NATIONAL_NFHL_FLOOD_SCHEMA,
    OHIO_STATEWIDE_PARCEL_SCHEMA,
    PERKINS_ZONING_SCHEMA,
    PIQUA_ZONING_SCHEMA,
    PUTNAM_PARCEL_SCHEMA,
    RICHLAND_PARCEL_SCHEMA,
    SCIOTO_PARCEL_SCHEMA,
    SHELBY_PARCEL_SCHEMA,
    SIDNEY_ZONING_SCHEMA,
    SPRINGFIELD_ZONING_SCHEMA,
    VAN_WERT_PARCEL_SCHEMA,
    WARREN_PARCEL_SCHEMA,
    WILMINGTON_ZONING_SCHEMA,
    WOOD_PARCEL_SCHEMA,
)
from watermark.sites._model import (
    BatteryManufacturer,
    CampusInfrastructure,
    CoolingModelType,
    DcEndUse,
    DischargeReach,
    FacilityBoundary,
    FacilityKind,
    FacilityLifecycle,
    FederalInstallation,
    FiledCampusCapacity,
    GensetRatingBasis,
    GridAirFactors,
    HallLayout,
    HB176Assessment,
    HB176Review,
    IndirectDischarge,
    ItLoadGrounding,
    PaperMill,
    PermitEquipment,
    ProjectPoint,
    SanitaryTieIn,
    SiteFacility,
    SiteProfile,
    SteamElectricStation,
    TreatmentWorks,
)


def _treatment_works(
    name: str,
    permittee: str,
    state: str,
    federal: str,
    record: str,
    *,
    tax_ids: tuple[str, ...] = (),
    point: ProjectPoint | None = None,
    parcels: str | None = None,
) -> SiteFacility:
    """The permit documents the works and its legal permittee, independent of other projects."""
    if bool(tax_ids) == bool(point):
        raise ValueError("Provide either tax lots or an EPA facility point")
    source = "permit record" if point else "authorization sheet"
    citation = (
        f"[verified] Ohio EPA {state} ({federal}), {source}, "
        f"data/extracted/{record}. Permittee of record. Current operations, service area "
        "and individual customers remain open."
    )
    return SiteFacility(
        name=name,
        key=f"npdes-{federal.lower()}",
        kind=FacilityKind.TREATMENT_WORKS,
        status=FacilityLifecycle.CONFIRMED,
        operator=permittee,
        parcels_relpath=parcels,
        map_boundary=FacilityBoundary(
            basis="tax_map",
            identifiers=tax_ids,
            citation=f"[reference] Municipal tax lots matched to Ohio EPA {state} ({federal}). "
            "Parcel sources and address limitations in docs/treatment-works.md.",
        )
        if tax_ids
        else None,
        project_points=(point,) if point else (),
        operator_citation=citation,
        cooling_model=CoolingModelType.OFF,
        cooling_model_source="assumption",
        cooling_model_citation="[assumption] IT load cannot size wastewater treatment.",
        works=TreatmentWorks(
            classification="Municipal wastewater treatment works",
            classification_citation=citation,
            record_relpath=record,
            record_citation=citation,
            npdes_permits=(federal,),
            npdes_citation=citation,
        ),
    )


# The live reference build. Every value reproduces the pre-#325 hardcoded default exactly —
# see tests/test_sites.py for the zero-drift golden snapshot.
_LIMA = SiteProfile(
    slug="lima",
    air_outage_dates=(
        "2023-07-01",
        "2023-01-07",
        "2023-04-08",
        "2023-10-14",
        "2023-02-04",
        "2023-03-18",
        "2023-06-03",
        "2023-09-16",
    ),
    air_testing_basis=(
        "Ohio EPA permit P0138965, responses 50-52 and 55 (PDF pp. 16-17), B.4 and C.1.d(2) "
        "(p. 59). Similar Ohio facilities typically test for up to 12 hours per engine annually. "
        "The ordinary maintenance and readiness limit is 100 hours per engine per year. "
        "The 500 hours used for potential emissions are not a schedule. All operation counts "
        "toward the rolling 12-month fleet limits of 235.62 tons NOₓ and 96.06 tons CO."
    ),
    basin="maumee",
    # config knobs
    nwis_sites=["04187100", "04186500"],
    nasa_power_lat=40.74,
    nasa_power_lon=-84.11,
    rsei_fips="39003",
    econ_fips="39003",
    eia861_utility_number=14006,
    parcels_url=(
        "https://gis.allencountyohio.com/arcgis/rest/services/AGOL/AGOL_NonEditLayers/MapServer/1"
    ),
    zoning_url=(
        "https://colgis.cityhall.lima.oh.us/server/rest/services/"
        "CitywideMaps/Lima_Zoning/MapServer/6"
    ),
    floodzone_url=(
        "https://colgis.cityhall.lima.oh.us/server/rest/services/"
        "CitywideMaps/Lima_Zoning/MapServer/4"
    ),
    hydro_utm_epsg=32617,
    # [derived] AERMET stations — nearest to the facility anchor with a full 2023 record, per
    # data/reference/air/lima/met-stations.yaml (`watermark --site lima air stations`, AQ-16):
    # Lima Allen County Airport (KAOH, 13.1 km) + the Wilmington, OH radiosonde (ILN, 155 km).
    # Representativeness is [open].
    air_surface_station="724298-04850",
    air_upperair_station="USM00072426",
    # GIS field-maps (Allen County parcels + City of Lima zoning/floodzone)
    gis_parcel=LIMA_PARCEL_SCHEMA,
    gis_zoning=LIMA_ZONING_SCHEMA,
    gis_flood=LIMA_FLOOD_SCHEMA,
    # stormwater
    design_lat=40.797,
    design_lon=-84.123,
    corridor_name="Cole St / Bluelick corridor",
    dominant_hsg="C",
    hsg_citation=(
        "Allen County, OH dominant hydrologic soil group C (NRCS soil survey; assumption)"
    ),
    pre_cover="cropland",
    post_cover="developed_campus",
    developed_pervious_cover="open_space",
    # Tc bounds (hr): cropland catchment ~1.0 hr; a fully-paved campus routes ~3x faster
    # (paved gutter/pipe velocities vs sheet flow over cropland) -> ~0.35 hr. Screening-grade.
    pre_tc_hr=1.0,
    post_tc_hr=0.35,
    roundabout_tc_hr=0.2,  # small Cole/Beery roundabout catchment (Pike Run theory)
    noaa_fallback_24h_depth_in={
        1: 2.11,
        2: 2.52,
        5: 3.10,
        10: 3.58,
        25: 4.25,
        50: 4.81,
        100: 5.39,
        200: 6.01,
        500: 6.88,
        1000: 7.59,
    },
    parcels_relpath="reference/periplus/bosc-parcels.geojson",
    footprint_relpath="extracted/plans/bosc-site-footprint.yaml",
    storm_area_label="BOSC data-center campus",
    parcels_citation_note="recorded Bistrozzi parcel footprints",
    corridor_geo_relpath="reference/periplus",  # the frozen Periplus corridor study area + centerline
    dewatering_wellfield_relpath="reference/ohio-waterwells/lima-campus-dewatering.csv",
    # The Ottawa River reach bracketing the campus: gains from the Lima gage (upstream, 128 sq mi)
    # to the Kalida gage (downstream, 350 sq mi). A dewatering discharge to the Ottawa would ride in
    # the reach gain, but the 222 sq mi of incremental drainage between them swamps a ~7.6 cfs source.
    dewatering_discharge_reach=DischargeReach(
        upstream_gage="04187100",
        upstream_name="Ottawa River at Lima OH",
        upstream_da_sqmi=128.0,
        downstream_gage="04188100",
        downstream_name="Ottawa River near Kalida OH",
        downstream_da_sqmi=350.0,
    ),
    dewatering_discharge_relpath="reference/hydrology/dewatering-discharge.yaml",
    # Design-storm routing tables (#1806): Lima pins its legacy un-slugged paths; a peer
    # leaves these None and resolves reference/hydrology/<slug>/<file> via site_reference_path.
    hydrology_network_relpath="reference/hydrology/network.yaml",
    hydrology_reaches_relpath="reference/hydrology/reaches.yaml",
    reach_nav_relpath="reference/hydrology/reach-nav.yaml",
    routed_hydrograph_relpath="reference/hydrology/routed-hydrograph.yaml",
    sanitary_tie_in=SanitaryTieIn(
        tie_in_relpath="extracted/permits/4230061.tie-in.yaml",
        overflow_inventory_relpath="extracted/oepa/lima/edoc-1840393.overflow-inventory.yaml",
        receiving_potw_npdes="OH0023841",  # American-Bath (Allen County) — eDoc 4116228
        municipal_potw_npdes="OH0026069",  # City of Lima WWTP — 2022 Form 2A inventory
        named_outfall="037",
    ),
    # per-site onboard reach outputs (Lima = legacy un-slugged paths)
    climatology_relpath="reference/hydrology/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/baseline.yaml",
    rsei_relpath="reference/rsei/inventory.yaml",
    consumer_energy_relpath="reference/eia/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/demand-pressure.yaml",
    # The only abatement instrument in the network on the record (CRA No. 1, Res #548-25).
    abatement_parameters_relpath="reference/economics/abatement-parameters.yaml",
    grid_relpath="reference/eia/grid-profile.yaml",
    # Lima pins the un-slugged legacy regulatory-stack paths (#1639/B1); peers use the
    # slug-scoped default. (ba-interchange stays basin-shared — not a per-site relpath.)
    ferc_relpath="reference/ferc/ferc-seam.yaml",
    pjm_relpath="reference/pjm/pjm-market.yaml",
    federal_relpath="reference/federal/federal-energy.yaml",
    # civil plan artifact (#901)
    storm_inventory_relpath="extracted/plans/lma1a.storm-inventory.yaml",
    # toxics
    toxic_corridor_bbox=(40.695, 40.725, -84.140, -84.105),
    # balance
    plant_receiving={
        "watch-american-ii-wwtp": ("Dug Run", "Ohio EPA fact sheet 2PH00006 (American II WWTP)"),
        "watch-american-bath-wwtp": (
            "Pike Run",
            "Ohio EPA fact sheet 2PH00007 (American Bath WWTP)",
        ),
        "watch-shawnee-ii-wwtp": (
            "Ottawa River",
            "Ohio EPA fact sheet 2PK00002 (Shawnee II WWTP)",
        ),
    },
    abstraction_gage="04187100",
    # the Lima WTP intake reach (#1159): grounded with live Ottawa-at-Lima streamflow
    abstraction_node_id="lima-wtp",
    abstraction_node_name="Lima WTP intake (Ottawa/Auglaize)",
    abstraction_river="Ottawa River",
    # refill (primary = Auglaize @ Fort Jennings; secondary = Ottawa @ Lima)
    supply_gage_primary="04186500",
    supply_gage_secondary="04187100",
    passby_primary_cfs=2.5,
    passby_secondary_cfs=0.2,
    supply_river_primary="Auglaize River",
    supply_river_secondary="Ottawa River",
    supply_note_primary=(
        "gauged at Fort Jennings, DOWNSTREAM of Lima's Auglaize intakes with more "
        "drainage area — overstates the flow at the intake (optimistic refill)"
    ),
    supply_note_secondary="net of Lima's upstream Ottawa intakes; reaches 0 cfs in drought",
    # (332-128)/332 = 0.614: nets the Ottawa's drainage (128 sq mi at Lima, routed separately as
    # the secondary river) out of the 332-sq-mi Fort-Jennings Auglaize record to isolate the
    # Auglaize's own flow at the intake reach — the committed transfer from low-flow-7q10.derived.yaml.
    intake_da_ratio_primary=0.614,
    # tier-1 SWMM campus sanitary routing (#1159): FM labels, receiving-plant names, the
    # dry-weather base + capacity fallback consulted only when the cited basis is absent
    forcemain_labels={"bosc-fm1": "FM-1", "bosc-fm2": "FM-2"},
    sanitary_receiver_names={
        "watch-lima-fm2-terminus": "City of Lima WWTP",
        "watch-american-bath-wwtp": "American Bath WWTP",
        "watch-american-ii-wwtp": "American II WWTP",
    },
    sanitary_capacity_fallback=[
        (
            "American II WWTP",
            3.6,
            "FM-1",
            "Ohio EPA fact sheet 2PH00006: peak hydraulic capacity 3.6 MGD",
        ),
    ],
    # BOSC pump-station firm capacity (County CMAR RFQ, Res #137-26) — a procured ceiling on the
    # campus's total wastewater, not an FM-2 flow (FM-2 is `planned`, #2090 follow-up)
    campus_dry_weather_mgd=2.5,
    # grid / facility (the disclosed Lima campus; serving-utility provenance = the corpus)
    facilities=(
        SiteFacility(
            name="Project BOSC",
            hb176=HB176Review(
                as_of="2027-01-02",
                incentive=(
                    "In our reading of §301.32, the 2025 abatement alone would generate no "
                    "enhanced homeowner payment. "
                    "Resolution 548-25 authorized a 75% exemption for 15 years per building. "
                    "Later construction under that approval does not create a new incentive."
                ),
                outstanding=(
                    "Check for a separate new incentive and an agreed peak. Verify whether "
                    "prior payments satisfy the ordinary agreement exception. The 2025 road "
                    "contract predates the law. Water and sewer contracts, the state exemption "
                    "application and the first energization date need separate review."
                ),
                geography=(
                    "Start with American Township. Deed 202508130008312 includes land in "
                    "Sugar Creek Township too. Check the facility footprint and incentive "
                    "parcel schedule before including both townships in the first tier."
                ),
                environment=(
                    "Ohio EPA permit 2DP00130*AP limits the permitted outfall to 130,000 "
                    "gallons a day. Buildings 1 and 2 share that interim limit to American "
                    "Bath. The reported design splits up to 500,000 gallons a day between "
                    "American Bath and American #2, with excess routed to Lima. Verify "
                    "commissioning and actual flows before comparing the modeled 0.78 million "
                    "gallons a day of blowdown for the permitted configuration. Plant totals "
                    "cannot isolate this site."
                ),
                scenario_mw=348,
                scenario_basis=(
                    "For the permitted configuration, we estimate 275 MW of IT load. "
                    "At a power usage effectiveness of 1.265, that gives about 348 MW of "
                    "facility draw. The agreed peak remains unknown."
                ),
                scenario_years=15,
                analysis_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/research/lima-hb176-2027-01-02/findings.md"
                ),
                records_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/research/lima-hb176-records-2027-01-02/findings.md"
                ),
            ),
            map_boundary=FacilityBoundary(
                basis="holding",
                identifiers=(
                    "Campus parcel 36-0100-03-002.000",
                    "Campus parcel 36-1200-02-001.001",
                    "Campus parcel 36-1200-03-001.000",
                    "Campus parcel 36-1200-03-001.001",
                    "Campus parcel 36-1200-03-001.002",
                    "Campus parcel 36-1200-03-001.003",
                    "Campus parcel 36-1200-03-001.004",
                    "Campus parcel 36-1200-03-001.005",
                    "Campus parcel 36-1200-03-001.006",
                    "Campus parcel 36-1200-03-002.000",
                ),
                citation="[reference] Allen County GIS · Bistrozzi parcels, Watermark campus layer",
            ),
            status=FacilityLifecycle.CONSTRUCTION,  # air-permit-grounded; the disclosed build (#234)
            operator="Google (developer of record)",
            operator_citation=(
                "[verified] Google is the developer of record for the Lima campus (Select-Committee "
                "record #234); the deed fixes the builder, not the occupant."
            ),
            # end_use left [open] on purpose — which type the Lima campus is (and who can use it) is the
            # unresolved question the end-use explorer (endUse.ts / docs/end-use-and-workloads.md) turns on.
            equipment=PermitEquipment(
                record="permits/4132514.epa.yaml",
                generators=115,
                generator_groups={"GEN 1": 38, "GEN 2": 38, "GEN 3": 38, "Hub": 1},
                towers=36,
                hall_layout=HallLayout(
                    reference_hall="Building 01",
                    generator_row="Rectangular pads",
                    tower_row="MCP pads",
                    generator_groups=("GEN 1", "GEN 2", "GEN 3"),
                    tower_groups={"TWR 1": 12, "TWR 2": 12, "TWR 3": 12},
                    hall_evidence={
                        "Building 01": (
                            "Sheet 3107 shows long pads by a fuel cabinet to the north and "
                            "12 MCP pads near the MWT pair to the south. The December image "
                            "shows strips on both sides. Equipment assignments are inferred."
                        ),
                        "East pad": (
                            "The November and December images show a strip north of the east pad "
                            "aligned with the long pads at Building 01. The tower row is a weaker "
                            "inference based on the matching hall dimensions."
                        ),
                        "South pad": (
                            "Lowest confidence. Imagery supports a graded rectangle but does not "
                            "resolve either equipment row. Both rows repeat the Building 01 pattern."
                        ),
                    },
                    basis=(
                        "The permit lists three equal groups per system without mapping group "
                        "numbers to buildings. The model spreads 38 generator symbols across "
                        "the span of 34 traced pads and places 12 tower symbols over the MCP "
                        "row. P115 is separate from these hall groups. Sentinel-2 pixels "
                        "cover 10 m and cannot confirm individual units."
                    ),
                ),
                scope="P001-P114 serve the halls. P115 is a smaller hub generator. The permit lists three groups of 38 hall generators and three groups of 12 towers.",
            ),
            genset_count=114,
            genset_mw=2.75,  # MW each (~2,750 ekW), per the air permit
            # [verified: draft] the ~2,750 ekW rating is on the draft public notice and CBI-redacted
            # in the issued permit — the redaction the whole load report is built on.
            genset_rating_basis=GensetRatingBasis.DRAFT_ONLY,
            # The site's most-cited number, TRANSCRIBED from the corpus, not multiplied out (#1771).
            # The record says "~313 MW" everywhere it appears; 114 x 2.75 = 313.5, so deriving it
            # would restate the headline as 313.5/314 and contradict the permit extraction, the
            # essay and the docs. The `~` rides as data (genset_total_approximate) so every
            # rendering keeps it. The model reconciles this against the components on validation.
            genset_total_mw=313.0,
            genset_total_approximate=True,
            genset_total_citation=(
                "~313 MW backup total, as stated in the committed final-permit extraction "
                "data/extracted/permits/4132514.epa.yaml ('the ~2,750 ekW/engine figure behind "
                "the ~313 MW backup total'). NOT a figure of the issued permit, which withholds "
                "the per-engine rating as trade secret and so cannot state the total: it is the "
                "final permit's unit COUNT (114 hall gensets) x the DRAFT public notice's "
                "~2,750 ekW/engine (eDocs 3987141/3987144), approximate as transcribed."
            ),
            expansion_request_relpath="extracted/grid/aep-lyka-transmission-2026.project.yaml",
            it_load_mw=275.0,  # [inference] midpoint of the 250-300 MW N+1 estimate (IT ~= backup),
            # The draft rating and final count support a baseline, not a buildout ceiling.
            load_scope=(
                "the permitted configuration under P0138965. Phased expansion is a working "
                "hypothesis [inference]. Actual demand and ultimate IT capacity remain [open]"
            ),
            it_load_low_mw=250.0,
            it_load_high_mw=300.0,
            air_permit_citation=(
                "OEPA Air PTI P0138965 (Facility 0302022054), committed "
                "data/extracted/permits/4132514.epa.yaml (final, 2026-05-28): "
                "114 hall gensets x 2.75 MW (~2,750 ekW) = ~313 MW backup; IT ~250-300 MW (N+1). "
                "Per-engine rating from the draft public notice (3987141/3987144); engine "
                "size CBI-redacted in the final permit under an Ohio EPA trade-secret grant "
                "(OAC 3745-49-03, 2025-10-08; data/extracted/permits/3859883.epa.yaml)."
            ),
            blowdown_mgd=2.5,  # BOSC pump-station firm capacity, as a blowdown upper bound
            blowdown_is_ceiling=True,  # a capacity ceiling, not a disclosed discharge
            blowdown_citation=(
                "BOSC pump station 2.5 MGD firm capacity at full build-out (County CMAR RFQ "
                "§A.6, Res #137-26) — a procured ceiling on the campus's total wastewater, "
                "taken as cooling blowdown upper bound"
            ),
            # The permit documents wet towers. WUE and cycles remain separate assumptions.
            cooling_model=CoolingModelType.EVAPORATIVE_TOWER,
            cooling_model_source="document",
            cooling_model_citation=(
                "[verified] Ohio EPA P0138965, pp. 64-65, P120-P155: 36 non-contact "
                "cooling towers with circulating water, drift loss limited to 0.001% and "
                "monthly dissolved-solids testing. Responses 35-36 address continuous "
                "tower duty and drift. [inference] Model evaporative heat rejection. "
                "Flow rates are withheld. Water use and cycles remain modeled. "
                "See data/extracted/permits/4132514.epa.yaml."
            ),
            wue_l_per_kwh=1.8,  # evaporative hyperscale; Google fleet avg ~1.1, evaporative higher
            wue_citation=(
                "evaporative-cooled hyperscale WUE ~1.8 L/kWh (Google fleet avg ~1.1; "
                "36 cooling towers on the air permit)"
            ),
            cycles_of_concentration=5.0,  # cooling-tower cycles of concentration (typical 4-6)
            cycles_citation="cooling-tower cycles of concentration ~5 (typical 4-6)",
            # Air-quality modeling (#1172/#1180): the committed OEPA PTI P0138965 extraction that
            # grounds the fleet's emission rates + synthetic-minor NSR caps. Stack geometry is
            # deliberately left unset — the final permit redacts engine make/model/size as CBI, so
            # the AERMOD deck uses the assumption-tagged screening geometry, never a fabricated fact.
            air_permit_relpath="permits/4132514.epa.yaml",
        ),
        _treatment_works(
            "City of Lima WWTP",
            "City of Lima",
            "2PE00000*OD",
            "OH0026069",
            "oepa/2PE00000.npdes.yaml",
            point=ProjectPoint(
                latitude=40.72298,
                longitude=-84.12747,
                citation="[reference] EPA ECHO facility location for OH0026069, "
                "data/reference/echo/maumee-wwtp.potw.yaml.",
            ),
        ),
        _treatment_works(
            "American Bath wastewater treatment works",
            "Allen County Board of Commissioners",
            "2PH00007*MD",
            "OH0023841",
            "oepa/oepa-2PH00007-american-bath-permit.npdes.yaml",
            point=ProjectPoint(
                latitude=40.78226,
                longitude=-84.12803,
                citation="[reference] EPA ECHO facility location for OH0023841, "
                "data/reference/echo/maumee-wwtp.potw.yaml.",
            ),
        ),
        _treatment_works(
            "Shawnee II WWTP",
            "Allen County Board of Commissioners",
            "2PK00002*LD",
            "OH0023850",
            "oepa/oepa-2PK00002-shawnee-ii-permit.npdes.yaml",
            point=ProjectPoint(
                latitude=40.72264,
                longitude=-84.17776,
                citation="[reference] EPA ECHO facility location for OH0023850, "
                "data/reference/echo/maumee-wwtp.potw.yaml.",
            ),
        ),
        _treatment_works(
            "American II Wastewater Treatment Plant",
            "Allen County Board of Commissioners",
            "2PH00006*LD",
            "OH0037338",
            "oepa/oepa-2PH00006-american-ii-permit.npdes.yaml",
            point=ProjectPoint(
                latitude=40.78016,
                longitude=-84.17824,
                citation="[reference] EPA ECHO facility location for OH0037338, "
                "data/reference/echo/maumee-wwtp.potw.yaml.",
            ),
        ),
    ),
    serving_utility_source="document",
    serving_utility_territory_check="PUCO map named as the formal confirmation in the cited relator appendix, with AEP Ohio's tariff threshold and Allen County minutes",
    serving_utility_citation=(
        "relator data appendix (data/extracted/legal/select-committee-2026/relator-testimony/"
        "bosc-data-appendix-2026-06-01.md): the 25 MW threshold 'matches the AEP Ohio tariff'; "
        "corroborated by Allen County commissioners' minutes (local AEP 3-phase service, "
        "Res #974-25). Formal confirmation: EIA-861 service territory / PUCO map. Further "
        "corroborated (not newly established) by AEP Ohio's own 'Lyka Transmission Project' "
        "(345kV substation + line, same township; data/extracted/grid/"
        "aep-lyka-transmission-2026.project.yaml) and AEP's PJM TEAC slides "
        "(2026-12-01, pp. 34-35), which name proposed Lyka-Bosc lines [verified]. "
        "The OH016 heading (2025-08-05, p. 5) matches the proposed Maddox Creek-East Lima "
        "tap for Lyka. Linking the unnamed 500/900 MW request (2026-12-01, p. 26) to BOSC "
        "is a high-confidence [inference]. The proposal groups five needs."
    ),
    # grid
    grid_air_factors=GridAirFactors(
        subregion="RFCW",
        year=2023,
        co2e_lb_mwh=916.054,
        nox_lb_mwh=0.422,
        so2_lb_mwh=0.412,
        citation="EPA eGRID2023 rev 2, RFC West annual output rates, https://www.epa.gov/egrid/summary-data",
    ),
    lmp_usd_mwh=45.81,  # connector-sourced AEP-zone 2025 day-ahead annual mean (#121)
    lmp_citation=(
        "PJM Data Miner 2 da_hrl_lmps, AEP zone (pnode 8445784), 2025 day-ahead annual mean "
        "$45.81/MWh (8760 h); connector-sourced 2026-06-21 (watermark lmp)"
    ),
    lmp_pnode_id=8445784,
    lmp_pnode_name="AEP",
    # rsei
    county_name="Allen County, OH",
    # civic corridor vocabulary (#1523): the project-specific subjects that put a subdivision
    # meeting on the corridor timeline. Verbatim the former module constant (bosc/bistrozzi/
    # datacenter/google) — ambiguous names (hume/amazon) stay searchable in the index but off
    # the chronology. Peers default empty until they declare their own.
    corridor_subjects=("bosc", "bistrozzi", "datacenter", "google"),
    # oepa permits (#844); 2PE00000 = the City of Lima WWTP, the municipal receiving
    # plant / un-requested municipal custodian (#1536)
    npdes_permits=["2PH00006", "2PH00007", "2PK00002", "2PE00000"],
)


# The first cohort watershed point (#237): Findlay, OH on the Blanchard River (a Maumee
# tributary via the Auglaize). The data-center dimension is now DISCLOSED (#1459): the One Power
# Co "Findlay Megawatt Hub" and its 150 MW MARA Holdings take-or-pay customer populate the
# gross power basis below. Its IT share is a screening inference (see
# data/extracted/findlay/data-centers.md). The remaining facility-specific hydrology inputs (the
# development land-cover scenario, the toxics corridor, per-WWTP receiving waters, the refill
# supply gages + passby minimums) stay `TODO` pending their own epic #1265 sub-issues — the
# dimension onboard does not capture, and `watermark onboard findlay --check` tracks the gaps.
# Provenance tags inline: [verified] cited primary source; [inference] grounded reasoning;
# [reference] authoritative dataset; [open] genuinely unsourced (a known lift / pending a site).
_FINDLAY_LOAD = design_screen(150, 1.15, 1.50)
_FINDLAY = SiteProfile(
    slug="findlay",
    basin="maumee",  # [verified] Blanchard R. → Auglaize → Maumee → Lake Erie; HUC-8 04100008
    # config knobs
    nwis_sites=[
        "04189000",  # [verified] Blanchard River near Findlay OH (primary, active since 1990; 346 sq mi)
        "04188496",  # [verified] Eagle Creek above Findlay OH (water-quality super-gage; ~51 sq mi)
    ],
    nasa_power_lat=41.0428,  # [verified] Findlay city centroid (Census Gazetteer place 3927048)
    nasa_power_lon=-83.6422,
    rsei_fips="39063",  # [verified] Hancock County, OH
    econ_fips="39063",
    eia861_utility_number=14006,  # [verified] Ohio Power Co (AEP Ohio); no municipal electric utility
    # GIS — schema-driven (#237): the field-maps live in gis_parcel/gis_zoning/gis_flood below.
    parcels_url=(  # [reference] Hancock County has no county parcel REST (Beacon/Schneider-only);
        # substitute = the OGRIP Ohio statewide parcels public view, scoped to County='Hancock'
        "https://services2.arcgis.com/MlJ0G8iWUyC7jAmu/arcgis/rest/services/"
        "OhioStatewidePacels_full_view/FeatureServer/0"
    ),
    zoning_url=(  # [verified] City of Findlay hosted zoning FeatureServer (ArcGIS Online org XMr9uonP553LyU3o)
        "https://services6.arcgis.com/XMr9uonP553LyU3o/arcgis/rest/services/FindlayZoning/FeatureServer/0"
    ),
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28) — confirmed 2026-06-19
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    # GIS field-maps: parcels = the OGRIP statewide layer scoped to Hancock (FIPS 39063) — a partial
    # owner-redacted catalog (no owner/value/sale; see OHIO_STATEWIDE_PARCEL_SCHEMA); zoning = the
    # verified City FeatureServer (polygon-only catalog); flood = the shared national NFHL layer.
    gis_parcel=OHIO_STATEWIDE_PARCEL_SCHEMA.model_copy(
        update={"reference_dir": "findlay-gis", "query_scope": "County='Hancock'"}
    ),
    gis_zoning=FINDLAY_ZONING_SCHEMA,
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "findlay-gis"}),
    hydro_utm_epsg=32617,  # [verified] UTM 17N (Findlay ~83.64degW; zone 17 spans 84-78degW)
    # stormwater (the Atlas-14 corridor point = city centroid; cover scenario pending a site)
    design_lat=41.0428,  # [verified] city centroid = NOAA Atlas-14 point
    design_lon=-83.6422,
    corridor_name="Blanchard River corridor",  # [inference] the receiving-water design corridor
    # [verified] SSURGO over the committed Megawatt Hub assemblage (#1462, closing #355) — and it
    # CORRECTS the prior [inference] D by one notch, the same correction Ottawa (#1420) and Van
    # Wert (#1403) took. The county-scale reasoning was not wrong about the region, but it was
    # wrong about this ground: the hub sits on the Wisconsinan till/moraine mix east of the lake
    # plain, and NRCS rates every map unit under it the DUAL group C/D — not the flat D the
    # inference read off Hoytville. Pewamo IS here, and NRCS rates Pewamo C/D too, so the profile's
    # letter was wrong even for the series it named; Hoytville does not appear under this footprint
    # at all. Recorded verbatim per WS-20/#1620 so pre_/post_drainage_condition resolve the dual
    # rating rather than the profile pre-collapsing a letter no scenario can see.
    dominant_hsg="C/D",
    hsg_citation=(
        'One Power Co "Findlay Megawatt Hub" holding, Allen Township — SSURGO dominant hydrologic '
        "soil group C/D at 23 of 23 grid points over "
        "data/reference/findlay/parcel-assemblage.geojson "
        "(watermark.hydrology.connectors.ssurgo.dominant_hsg, grid_n=8, read 2026-08-02): Del "
        "Rey-Blount complex 0-3% slopes (12 points, Del Rey 55%, somewhat poorly drained), Pewamo "
        "silty clay loam 0-1% (6, Pewamo 85%, very poorly drained), Glynwood-Blount-Houcktown "
        "complex 1-4% (4) and Shinrock till-substratum-Glynwood complex 1-4% (1). UNANIMOUS on "
        "two finer grids as well — 53 of 53 points at grid_n=12 and 89 of 89 at grid_n=16 — so "
        "the dual rating is the whole footprint, not a sampling artifact. C where the field tile "
        "is installed and maintained, D in the natural undrained condition. This RETIRES the "
        "county-scale [inference] D (NRCS Soil Survey of Hancock County 2006 + Hoytville OSD): "
        "Hoytville is not under this ground, and Pewamo — the other series that inference named — "
        "is rated C/D, not D. See data/extracted/findlay/bosc-site-footprint.yaml"
    ),
    # [open] The land-cover scenario stays unfilled, but the REASON has moved (#1462): the site is
    # no longer unidentified — the committed assemblage names it — and what is missing now is a
    # measured cover split. The auditor classes the holding industrial/commercial (399 Ind-Other,
    # 301 Ind-Custom, 447 Com-Office, 521 Res-Custom), which is enough to rule OUT Van Wert's
    # `cropland` pre-cover but not enough to adopt Ottawa's `developed_campus`: a use class is not
    # an impervious fraction, and a wind campus is mostly pervious ground around turbine pads and
    # access drives. Needs the OEPA Rule-5 / CGP construction-stormwater NOI or a site plan — the
    # same instrument that would make the footprint a `permit` record and let the discharge screen run.
    pre_cover="TODO",
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={  # [reference] NOAA Atlas-14 Vol 2 v3 (Ohio River Basin) PDS at 41.0428/-83.6422
        1: 2.04,
        2: 2.44,
        5: 3.01,
        10: 3.48,
        25: 4.14,
        50: 4.69,
        100: 5.26,
        200: 5.87,
        500: 6.72,
        1000: 7.42,
    },
    # [verified] committed 2026-08-02 (#1462) — the eight One Energy / OEE parcels of the Megawatt
    # Hub holding (108.65 ac CAMA / 105.873 ac planar, two blocks 200 m apart), read through the
    # ohio_parcels connector off the OGRIP Hancock scope. ⚠️ That scope's CurrentTo is 2023-05-08,
    # so the file is the holding as of that date and can name no 2025/2026 grantee; the deed chain
    # stays [open] because the county's own systems are machine-inaccessible (Beacon = Cloudflare
    # 403, Kofile CountyFusion = login-gated). See the geojson's `bosc:provenance`.
    parcels_relpath="reference/findlay/parcel-assemblage.geojson",
    # The footprint record is documentary, not a permit transcription: like every peer's (Sidney,
    # Ottawa, Wilmington, Van Wert) it declares `record_kind: documentary`, so load_site_footprint()
    # reads it as "no model-ready footprint" — no Rule-5/CGP earth-disturbance permit for the hub
    # is in the corpus, so the discharge screen stays held out rather than run on invented acreages.
    footprint_relpath="extracted/findlay/bosc-site-footprint.yaml",
    # per-site onboard reach outputs (slug-scoped — never clobber Lima)
    climatology_relpath="reference/hydrology/findlay/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/findlay/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/findlay/baseline.yaml",
    rsei_relpath="reference/rsei/findlay/inventory.yaml",
    consumer_energy_relpath="reference/eia/findlay/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/findlay/demand-pressure.yaml",
    grid_relpath="reference/eia/findlay/grid-profile.yaml",
    # toxics (no identified industrial corridor yet)
    toxic_corridor_bbox=(
        0.0,
        0.0,
        0.0,
        0.0,
    ),  # [open] pending an identified corridor on the Blanchard
    # balance — Findlay WPCC (OH0025135 / 2PD00008), the Blanchard subbasin's anchor POTW.
    # Receiving water and the cited low flow are now on the record from the plant's own issued
    # NPDES fact sheet (#1460, closing #352): outfall 2PD00008001 to the Blanchard River at
    # RIVER MILE 56.42, average design flow 15 MGD (23.208 cfs), peak hydraulic 40 MGD.
    # ⚠️ The cited 0.21 cfs below IS the denominator now — #1458 reconciled it and RETIRED the
    # derived 8.67 cfs (LP3 at USGS 04189000) for this reach. Two disqualifying defects, either
    # sufficient: that gage is REGULATED (Straub 2001 REMARKS — Findlay Reservoir diversion + a
    # low-flow augmentation release returning upstream of the station) and it sits DOWNSTREAM of
    # this very outfall (gage 41.05589/-83.68799 vs outfall 41.049722/-83.667778 on a westward
    # reach), so screening the WPCC against it put the plant's own effluent in its own denominator.
    # Where the Blanchard is unregulated USGS publishes 0-0.03 cfs (04188337, 04188496). The basin
    # screen reaches the cited value through the permit-scoped `permits:` index in
    # low-flow-7q10.yaml, so it binds to THIS permit only and never to the river as a whole:
    # 15 MGD / 23.208 cfs against 0.21 cfs is ~110x, dilution 0.009:1, and the fact sheet computes
    # an acute dilution ratio of 1.0 outright — at design flow the Blanchard below RM 56.42 IS the
    # effluent. See data/reference/network/findlay-ottawa-comparison.yaml.
    plant_receiving={
        "findlay-wpcc": (
            "Blanchard River at River Mile 56.42",
            "Ohio EPA NPDES fact sheet 2PD00008*UD (data/documents/oepa/findlay/2PD00008.fs.pdf), "
            "p. 7 — outfall 2PD00008001, HUC 04100008-03-04, Ohio EPA river code 04-160; "
            "Table 12 (p. 28) annual 7Q10 0.21 cfs / 1Q10 0.17 cfs / harmonic mean 1.84 cfs "
            "(USGS gages 04188300 + 04189000), design flow 23.208 cfs, acute dilution ratio 1.0 "
            "(p. 13) — data/extracted/oepa/findlay/2PD00008.fs.npdes.yaml",
        ),
    },  # [verified: OEPA 2PD00008*UD fact sheet]. The key IS the watch-item id (#829): since
    # #1265 the site commits data/reference/findlay/watch-items.geojson, so the routed balance
    # reads this entry and the two ids match.
    # ⚠️ The display name above is "Blanchard River at River Mile 56.42" and is UNSAFE as a lookup
    # key: `lowflow._normalize` strips an "at …" suffix, collapsing it to the bare "blanchard
    # river" — which in the committed tables is the DERIVED at-gage proxy 8.67 cfs that #1458
    # retired for this outfall (USGS 04189000 is regulated and sits BELOW this discharge, so it
    # measures this plant's own effluent plus the reservoir augmentation return). Screening
    # against it would credit this outfall with ~41x the dilution it has. So the lookup goes
    # through the permit-scoped, parenthesized reach key below, which survives `_normalize`
    # intact and cannot collide with the bare river; the name above is for display only. Same
    # key data/reference/hydrology/findlay/routing.yaml uses (#1995's convention, on the reach
    # that established it).
    receiving_low_flow_key="Blanchard River (Findlay WPCC outfall, RM 56.42)",
    abstraction_gage="04189000",  # [inference] the primary Blanchard gage near Findlay
    # refill (the water-balance supply model is not yet designed for Findlay)
    supply_gage_primary="TODO",  # [open] refill supply gage — pending the site's water-balance model
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,  # [open] in-stream passby minimums — pending the model
    passby_secondary_cfs=0.0,
    # grid / facility
    # facility CONFIRMED (#1459) — the One Power Co "Findlay Megawatt Hub" (MWHub 01), the ~170-ac
    # campus in Allen Township (I-75 at TR 215 / CR 99), and its anchor take-or-pay customer MARA
    # Holdings, Inc. (NASDAQ: MARA, ex-Marathon Digital — bitcoin mining).
    # The host reports transformer capacity and the customer's commitment. MARA labels
    # 150 MW gross site capacity. Only the full-capacity scenario is modeled here.
    # Ohio mining testimony supports the dry scenario. The Findlay circuit remains open.
    # EntityGraph guard: MARA Holdings, Inc.
    # (NASDAQ: MARA) != Marathon Petroleum Corp (the Findlay-HQ refiner + a Hancock-County NPDES
    # permittee) — two unrelated companies; never merge them. See data/extracted/findlay/data-centers.md.
    facilities=(
        SiteFacility(
            name="Findlay Megawatt Hub (MWHub 01)",
            hb176=HB176Review(
                as_of="2027-01-02",
                incentive=(
                    "Virtual currency mining is covered by the use definition. One Power reports "
                    "service beginning in 2023. That date matters for electric rules, but no "
                    "site-specific property exemption was established here."
                ),
                outstanding=(
                    "Check Hancock County's exemption schedule and separate the operating mining "
                    "facility from proposed expansions. Confirm any material load increase with "
                    "the utility regulator."
                ),
                geography=(
                    "Use Allen Township in Hancock County. Confirm the occupied parcels near "
                    "Township Road 215 and County Road 99 before using Findlay city totals."
                ),
                environment=(
                    "MARA describes air cooling. Check actual intake and the sanitary connection "
                    "independently, including any change in use as the hub expands."
                ),
                scenario_mw=150,
                scenario_years=1,
                scenario_basis=(
                    "One Power's 150 MW planned maximum and MARA's take-or-pay capacity are "
                    "alternative evidence for the same ceiling. The figure is neither a meter "
                    "reading nor an agreed statutory peak."
                ),
                analysis_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/research/ohio-hb176-2027-01-02/findings.md#findlay-megawatt-hub-mwhub-01"
                ),
                records_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/extracted/findlay/data-centers.md"
                ),
            ),
            map_boundary=FacilityBoundary(
                basis="holding",
                identifiers=(
                    "020000004530",
                    "020000004900",
                    "020001001794",
                    "020001002940",
                    "020001005171",
                    "020001011628",
                    "020001011800",
                    "020001011802",
                ),
                citation="[reference] Ohio statewide parcels · Hancock County, May 2023. One Energy and OEE holdings only.",
            ),
            status=FacilityLifecycle.LIVE,  # "Status: Operating" — 30 MW energized (One Power S-1)
            operator="MARA Holdings, Inc. (NASDAQ: MARA); host One Power Co",
            operator_citation=(
                "[verified] One Power Co Form S-1 (EDGAR CIK 2039139) + MARA Holdings 2024-11-11 "
                "release: MARA is the 150 MW, 15-year take-or-pay customer at the One Power Findlay "
                "Megawatt Hub (host/host-operator One Power Co)."
            ),
            end_use=DcEndUse.BITCOIN,
            end_use_citation=(
                "[verified] behind-the-meter bitcoin mining — MARA Holdings, Inc. is a bitcoin miner "
                "(its own customer); MARA volunteered the distinction 'we don't have customers in "
                "Bitcoin' at the 2026-06-04 Lima Select-Committee hearing (data/extracted/legal/"
                "select-committee-2026/hearings-audio/bosc-committee-hearing-2026-06-04-pm2."
                "transcript.md [11:55])."
            ),
            design_capacity=FiledCampusCapacity(
                mw=150,
                applicant="One Power Co",
                record_relpath="findlay/data-centers.md",
                citation=(
                    "[verified] One Power Co Form S-1, SEC 0001628280-25-002278, Findlay Megawatt "
                    "Hub, 150 MW of available capacity under a 15-year lease. MARA's Findlay "
                    "listing at mara.com/locations identifies 150 MW as gross site capacity."
                ),
            ),
            load_scope="Findlay hub at full contracted capacity. Current utilization remains open.",
            it_load_mw=_FINDLAY_LOAD.central,
            it_load_low_mw=_FINDLAY_LOAD.low,
            it_load_high_mw=_FINDLAY_LOAD.high,
            it_load_source=ItLoadGrounding.SCREENING,
            it_load_citation=(
                "[inference] MARA Findlay, 150 MW gross (One Power S-1 and MARA locations). "
                "The earlier 30 MW transformer bay describes a different stage. Excludes the "
                "separate 300 MW interconnection. Assumes dry heat rejection for mining. "
                f"{_FINDLAY_LOAD.citation}"
            ),
            # No disclosed gensets / air permit found at web level (an [open] check — OEPA eSuite, One
            # Power / MARA generator banks) → genset/backup basis + air-dispatch fleet model absent;
            # genset_count/genset_mw/air_permit_citation stay None (no fabricated fleet).
            facility_type=(
                "behind-the-meter compute load — bitcoin mining (MARA Holdings, Inc.; NASDAQ: MARA) at "
                'the One Power Co "Findlay Megawatt Hub" (MWHub 01), Allen Township — Status: Operating'
            ),  # [verified] operator / host / status
            # MARA's commitment is separate from the 2026 land assembly. Floor area stays open.
            disclosed_investment_usd=60_000_000,
            disclosure_citation=(
                "[verified] MARA reported $60 million committed to Findlay (Ohio House HB 18 "
                "testimony, May 27, 2025, p. 1). "
                "[verified] One Power Co Form S-1 (EDGAR CIK 2039139: DRS 2024-11-12, IPO S-1 filed "
                "2025-01-23, withdrawn Form RW 2025-05-09, Form D private placement 2025-07-23) + MARA "
                "Holdings 2024-11-11 press release (ir.mara.com/news-events/press-releases/detail/1375). "
                "Host: One Power Co (CEO Jereme Kent); OnSite Partners — funds advised by Basalt "
                "Infrastructure Partners — acquired One Power, announced 2026-02-16. The hub first "
                "energized 2023 with 'the first fully digital substation in the United States.' See "
                "data/extracted/findlay/data-centers.md."
            ),
            # Screen the water boundary shared by air and dry immersion systems.
            # The internal circuit and measured use remain open.
            cooling_model=CoolingModelType.DRY_AIR,
            cooling_model_source="reference",
            cooling_model_citation=(
                "[reference] MARA names Findlay among three Ohio sites and reports no water "
                "requirement (Ohio House HB 18, May 27, 2025, pp. 1-2). Its June 3, 2026 "
                "written testimony (pp. 1, 3) describes air and immersion cooling at most sites. "
                "The June 4 hearing identifies the 30 MW Findlay mine (16:13). A MARA tour "
                "photo shared by Jayson Browder shows louvers. Both air-cooled and liquid-cooled "
                "containers can have them. The installed cooling system remains unconfirmed. "
                "[inference] The later 60 MW Central Ohio operation likely matches Findlay "
                "(MARA Q2 2026 p. 7 and Q3 p. 13). "
                "[inference] Dry heat rejection and zero cooling makeup at 150 MW assume "
                "the same mining practice at full buildout. Findlay equipment, metered use "
                "and any AI conversion remain open. See data/extracted/findlay/data-centers.md."
            ),
        ),
        _treatment_works(
            "City of Findlay Water Pollution Control Center",
            "City of Findlay",
            "2PD00008*VD",
            "OH0025135",
            "oepa/findlay/2PD00008.npdes.yaml",
            point=ProjectPoint(
                latitude=41.04568,
                longitude=-83.66417,
                citation="[reference] EPA ECHO facility location for OH0025135, "
                "data/reference/echo/maumee-wwtp.potw.yaml.",
            ),
        ),
    ),
    # The one hand-authored string that reaches the connector-generated grid-profile.yaml
    # (`derive_grid_profile` → `ServingUtility.utility.citation`). The site's qualitative grid
    # POSTURE — Schedule DCT, the OPSB siting pair, the behind-the-meter fleet, the undocumented
    # +300 MW — is NOT inlined there: `GridProfile` is an `extra="forbid"` model of connector-
    # pulled denominators that the next run rewrites, so the posture lives as cited corpus
    # records under data/extracted/grid/findlay/ and this citation points at them (#1464).
    serving_utility_territory_check="PUCO certified-territory map (cited)",
    serving_utility_citation=(  # [reference] not Lima's corpus
        "EIA-861 service-territory file (Ohio Power Co #14006) + PUCO certified-territory map; "
        "AEP Ohio serving Findlay corroborated by the City of Findlay (AEP smart-meter notice); "
        "Hancock-Wood Electric Cooperative serves the rural county and has no located large-load "
        "or data-center customer (negative re-checked 2026-07-31). Retail terms for a >25,000 kW "
        "load here are AEP Ohio Schedule DCT, P.U.C.O. No. 22 Original Sheet Nos. 223-1..223-7 "
        "(origin PUCO 24-508-EL-ATA, on appeal as Ohio S.Ct. 2025-1458) — "
        "data/extracted/grid/findlay/aep-dct-tariff-posture.yaml"
    ),
    # grid (same PJM AEP zone as Lima — Ohio Power Co)
    lmp_usd_mwh=45.81,  # connector-sourced AEP-zone 2025 day-ahead annual mean (same zone as Lima)
    lmp_citation=(
        "PJM Data Miner 2 da_hrl_lmps, AEP zone (pnode 8445784), 2025 day-ahead annual mean "
        "$45.81/MWh (8760 h); connector-sourced 2026-06-21 (watermark lmp) — same AEP zone as Lima"
    ),
    lmp_pnode_id=8445784,
    lmp_pnode_name="AEP",
    # OEPA permit registry — what `watermark oepa discover` annotates as "known" (#844).
    npdes_permits=["2PD00008"],  # City of Findlay WPCC / application OH0025135
    # Corpus scope (#762/#780/#1505). Findlay's worked record spans four collections: its own
    # `findlay/` tree (flood, WARN, brownfield, governance, narratives), the site-scoped OEPA
    # sub-collection `oepa/findlay/` holding the 2PD00008 instrument set, `grid/findlay/` — the
    # grid-posture set (#1464: the Rocky Ford OPSB pair, Schedule DCT read against the Megawatt
    # Hub, the behind-the-meter fleet, the +300 MW gap) — and `legal/one-energy-v-allen-twp/`,
    # the published Third District opinion in the Open Meetings Act litigation that shadowed
    # Allen Township's move from unzoned to zoned (#1463). That last one follows the
    # `legal/thor-v-urbana` precedent exactly: a filed court instrument is filed by CASE under
    # `legal/`, not under the site, and the site reaches it by naming the prefix here — no rule
    # derives a case name. The site's own `findlay/` collection and its `oepa/findlay/` +
    # `grid/findlay/` subtrees need no entry (#1405): they are eponymous, so
    # `_eponymous_prefixes` grants them and subtracts them from Lima's scope automatically.
    corpus_relpaths=("legal/one-energy-v-allen-twp",),
    # Civic subject vocabulary (#1523/#1839) — the meeting keywords that put a Hancock County
    # subdivision meeting on this site's chronology. NOT Lima's: `bosc`/`bistrozzi`/`google` are
    # Allen County parties and appear nowhere in this record. Each term below is cited:
    #   datacenter    — Allen Township's July-2026 amendments, which would write "data center"
    #                   into a zoning resolution where the phrase appears ZERO times
    #                   (data/documents/findlay/governance/Res.DataCenters.pdf; the adopted book
    #                   at Zoning-Book-Effective-05-11-26.pdf), plus the county's own SB 52
    #                   restricted-area notice.
    #   one_power     — One Power Co and its "Findlay Megawatt Hub" (MWHub 01), the site's
    #                   disclosed facility. [verified] One Power Form S-1, EDGAR CIK 2039139 —
    #                   data/extracted/findlay/data-centers.md entry 1.
    #   mara_holdings — MARA Holdings, Inc., the hub's 150 MW take-or-pay customer. [verified]
    #                   same S-1 + MARA 2024-11-11 release.
    # Deliberately EXCLUDED: `interstate_capital` (the live SR-613 rezoning applicant). Nothing
    # in the corpus connects it to a data center — allen-twp-rezoning-interstate-capital-2026.yaml
    # says so outright — and a corridor subject is an assertion of relevance, so naming it here
    # would manufacture the very link that artifact refuses to draw. Generic township topics
    # (annexation/rezoning/solar/easement, the actual bulk of these minutes' hits) stay
    # searchable in the index but off the chronology, exactly as at Lima.
    corridor_subjects=("datacenter", "one_power", "mara_holdings"),
    # rsei
    county_name="Hancock County, OH",  # [verified]
)


# The marquee Maumee comparison node (#235): Fort Wayne, IN — the basin's largest discharger
# (Fort Wayne WWTP 74.0 MGD → Baldwin Ditch → Maumee mainstem; ~4x Lima; ECHO effluent
# [violation]). A *coming-soon* point. The first **out-of-state** site, so it exercises the
# per-site axis across a jurisdiction boundary: Indiana FIPS/state/utility, a UTM-16 reach, the
# national NFHL for flood, and the Ohio-only LSC connector falling away. Geography is sourced +
# cited below. The data-center dimension is now DOCUMENTED (#360): the disclosed facility is Google's
# $2B "Project Zodiac" campus (700+ ac, SE Fort Wayne, served by I&M, operational Dec 2025) — see
# data/extracted/fort-wayne/datacenter-facility.md. The Hatchworks=Google link is [verified] (no longer
# inference): the IDEM §401 WQC001454 record names the applicant verbatim as "Google Data Center"
# (data/extracted/idem/fort-wayne/wqc001454.idem.yaml). The `facility` power basis is populated from
# the operating air permit as modified 2026-06-01 (data/extracted/idem/fort-wayne/48840f.idem.yaml,
# #1450): 174 diesel gensets → ~445 MW IT for the full permitted campus (genset_mw DERIVED from the
# stated engine output). The grid `load_share` in
# grid-profile.yaml is still null — it's now derivable (derive_grid_profile reads the power basis) but
# regenerating it needs a live EIA-861 pull for I&M (#9324) + Indiana state retail (WATERMARK_EIA_API_KEY);
# offline it falls back to Ohio denominators, so the regen is a keyed follow-up.
_FORT_WAYNE = SiteProfile(
    slug="fort-wayne",
    basin="maumee",  # [verified] St. Joseph + St. Marys form the Maumee at Fort Wayne; HUC-8 04100005
    # The Maumee at Fort Wayne is an INDIANA water draining to Lake Erie: its temperature criterion
    # is 327 IAC 2-1.5-8 Table 8-5 ("All Other Indiana Streams in the Great Lakes System"), not
    # Ohio's 3745-1-35 — Ohio's own Maumee zone (I) begins at the state line (#2376).
    temperature_criteria="indiana",
    # config knobs
    nwis_sites=[
        "04182900",  # [verified] Maumee River at Fort Wayne IN (mainstem, the receiving reach)
        "04180500",  # [verified] St. Joseph River near Fort Wayne IN (north fork of the Maumee)
        "04182000",  # [verified] St. Marys River near Fort Wayne IN (south fork of the Maumee)
    ],
    nasa_power_lat=41.0891,  # [verified] Fort Wayne city centroid (Census 2023 Gazetteer place 1825000)
    nasa_power_lon=-85.1439,
    rsei_fips="18003",  # [verified] Allen County, IN
    econ_fips="18003",
    eia861_utility_number=9324,  # [verified] Indiana Michigan Power Co (AEP subsidiary); EIA-860 via EIA API
    eia_state="IN",
    # GIS — schema-driven (#237): flood = the shared national NFHL; parcels/zoning = the Allen
    # County (IN) iMap ArcGIS (gis1.acimap.us), the live replacement for the endpoints the
    # 2026-06-19 onboarding found (they 404'd by 2026-06-23). Confirmed live 2026-06-26 (#360).
    parcels_url=(  # [verified] Allen County IN iMap — Parcel_Poly layer 10 (owner + TransferDate)
        "https://gis1.acimap.us/imapweb/rest/services/QueryLayers/QueryLayers/MapServer/10"
    ),
    zoning_url=(  # [verified] Allen County IN iMap — Zoning_Polygons layer 9 (county-wide catalog)
        "https://gis1.acimap.us/imapweb/rest/services/QueryLayers/QueryLayers/MapServer/9"
    ),
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28)
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    gis_parcel=ALLEN_IN_PARCEL_SCHEMA,  # [verified] owner-bearing, owner + transfer date (#360)
    gis_zoning=FORT_WAYNE_ZONING_SCHEMA,  # [verified] county-wide zoning catalog (polygon-only)
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "fort-wayne-gis"}),
    gnis_default_state="IN",
    hydro_utm_epsg=32616,  # [verified] UTM 16N (Fort Wayne ~85.14 degW; zone 16 spans 90-84 degW)
    lsc_default_ga="",  # [n/a] the LSC connector is Ohio-only (statusreport.lsc.ohio.gov); FW is in Indiana
    # [reference] Allen County, IN keeps Eastern time (IANA America/Indiana/Indianapolis, EST
    # standard). Indiana is split between Eastern and Central, so the state can't supply it (AQ-05).
    air_met_timezone="America/Indiana/Indianapolis",
    # [derived] AERMET stations — nearest to the facility anchor with a full 2023 record, per
    # data/reference/air/fort-wayne/met-stations.yaml (AQ-16): Fort Wayne International (KFWA,
    # 14.7 km) + the Wilmington, OH radiosonde (ILN, 207 km). Representativeness is [open].
    air_surface_station="725330-14827",
    air_upperair_station="USM00072426",
    # stormwater (the Atlas-14 corridor point = city centroid; cover scenario pending a site)
    design_lat=41.0891,  # [verified] city centroid = NOAA Atlas-14 point
    design_lon=-85.1439,
    corridor_name="Maumee headwaters corridor",  # [inference] the St. Joseph/St. Marys → Maumee reach
    dominant_hsg="C/D",  # [verified] SSURGO over the assemblage: 50% C/D + 50% D — the dual group, verbatim
    hsg_citation=(
        "Allen County, IN dominant hydrologic soil group C/D — [verified] USDA NRCS SSURGO via Soil "
        "Data Access, a 30-point grid sample over the committed Hatchworks parcel assemblage "
        "(parcel-assemblage.geojson): 50% C/D + 50% D (Pewamo / Blount-Glynwood lake-plain clays of "
        "the upper Maumee). Carried as the DUAL group rather than pre-collapsed to its drained C: "
        "drained it runs as C — confirming the prior NRCS-narrative inference — and undrained, the "
        "natural condition of every sampled point here, as D (high runoff). WS-20 / #1620 resolves "
        "which per scenario. See data/extracted/fort-wayne/bosc-site-footprint.yaml (#362). A "
        "SURVEYED developed footprint is still pending the stormwater-permit extraction."
    ),
    pre_cover="TODO",  # [open] development land-cover scenario — pending the Project Zodiac stormwater permit (#360)
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={  # [reference] NOAA Atlas-14 Vol 2 (Ohio River Basin) PDS at 41.0891/-85.1439
        1: 2.18,
        2: 2.61,
        5: 3.26,
        10: 3.78,
        25: 4.51,
        50: 5.11,
        100: 5.73,
        200: 6.39,
        500: 7.30,
        1000: 8.04,
    },
    parcels_relpath="reference/fort-wayne/parcel-assemblage.geojson",  # [reference] the Hatchworks assemblage
    # [reference] #362: the facility is Google "Project Zodiac" (#360); the Allen County (IN) parcel REST
    # is wired (gis1.acimap.us, gis_parcel above) and the assemblage geometry is committed — the 11
    # Hatchworks LLC parcels (anchor 6015 Adams Center Rd, mailing Mountain View CA; transferred Jan-2024
    # + a second wave Oct-2025), pulled as WGS84 GeoJSON (parcel-assemblage.geojson, catalogued fort-wayne-
    # parcels). Measured planar acreage ~856 ac (UTM 16N). This is the recorded OWNERSHIP assemblage,
    # NOT a surveyed developed footprint — the developed/impervious boundary stays [open] pending the
    # #360 deed/rezoning/stormwater-permit extraction (mirrors Findlay #355).
    footprint_relpath="extracted/fort-wayne/bosc-site-footprint.yaml",
    # per-site onboard reach outputs (slug-scoped — never clobber Lima/Findlay)
    climatology_relpath="reference/hydrology/fort-wayne/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/fort-wayne/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/fort-wayne/baseline.yaml",
    rsei_relpath="reference/rsei/fort-wayne/inventory.yaml",
    consumer_energy_relpath="reference/eia/fort-wayne/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/fort-wayne/demand-pressure.yaml",
    grid_relpath="reference/eia/fort-wayne/grid-profile.yaml",
    # toxics (no identified industrial corridor yet)
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),  # [open] pending an identified corridor on the Maumee
    # balance — Fort Wayne WWTP (IN0032191), the basin's largest POTW. Immediate receptor is
    # Baldwin Ditch (an ungaged ditch → the screen leaves it unscreened, omit-don't-guess); the
    # ditch joins the Maumee at the St. Joseph/St. Marys headwaters (derived 7Q10 ≈ 69.7 cfs). #358/#359.
    plant_receiving={
        "fort-wayne-wwtp": (
            "Baldwin Ditch (immediate receptor) → Maumee River at the St. Joseph/St. Marys headwaters",
            "ECHO NPDES IN0032191 receiving water "
            "(BALDWIN DITCH, MAUMEE R TO ST MARYS RIVER, MAUMEE RIVER); design 74.0 MGD, "
            "actual ~43.9 MGD (2023 DMR) — data/extracted/fort-wayne/wwtp-in0032191.dmr.yaml",
        ),
    },  # [verified: ECHO IN0032191]
    abstraction_gage="04182900",  # [inference] the Maumee-at-Fort-Wayne mainstem gage
    # refill (the water-balance supply model is not yet designed for Fort Wayne)
    supply_gage_primary="TODO",  # [open] refill supply gage — pending the site's water-balance model
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,  # [open] in-stream passby minimums — pending the model
    passby_secondary_cfs=0.0,
    # grid / facility (no identified data-center facility → grid backdrop only, no campus share)
    # Facility CONFIRMED — Google "Project Zodiac" $2B campus (#360, data/extracted/fort-wayne/
    # datacenter-facility.md). Power basis populated from the committed IDEM Title V air-permit
    # extraction (data/extracted/idem/fort-wayne/48840f.idem.yaml).
    facilities=(
        SiteFacility(
            name="Project Zodiac",
            project_points=(
                ProjectPoint(
                    latitude=41.030378,
                    longitude=-85.048069,
                    citation="[verified] Indiana DEM · WQC001454, Phase 3, §401 public notice §3",
                ),
            ),
            map_boundary=FacilityBoundary(
                basis="holding",
                identifiers=(
                    "021327100001000077",
                    "021327451001000077",
                    "021327451001003039",
                    "021327451001004039",
                    "021327476001001039",
                    "021327476002000039",
                    "021327476003000039",
                    "021327476004000039",
                    "021327476005000039",
                    "021327476006000039",
                    "021327476007000039",
                ),
                citation="[reference] Allen County, Indiana iMap · Hatchworks LLC parcels",
            ),
            status=FacilityLifecycle.LIVE,  # operating data center on an issued IDEM Title V permit
            operator="Hatchworks LLC (Project Zodiac) — 'a stationary data center'",
            operator_citation=(
                "[verified] IDEM Title V air permit 003-47378-00530 (issued 2024-09-06, modified "
                "2026-06-01) names the operator as 'a stationary data center' (SIC 7374); developer "
                "entity Hatchworks LLC."
            ),
            # end_use left [open] — the permit discloses a stationary data center, not the workload
            # type or the ultimate operator identity (the GCP attribution is [inference], not on record).
            # The fleet is the one the operating permit in force covers: IDEM Significant Permit
            # Modification 003-48840-00530, issued 2026-06-01 (#1450). It replaced the 2024 permit's
            # 34 engines, rated by heat input only.
            equipment=PermitEquipment(
                record="idem/fort-wayne/48840f.idem.yaml",
                generators=177,
                generator_groups={"2024 main": 34, "2026 main": 140, "Ancillary": 3},
                towers=64,
                scope="Conditions A.2-A.3 list 174 main generators and three ancillary generators. The tower groups cover 15 and 49 units.",
            ),
            genset_count=174,  # [verified] Gen 1-34 (approved 2024) + Gen 35-174 (approved 2025), A.2
            # [inference] The permit states ENGINE output, "4,043 Bhp (3,015 kW)", not what the
            # generator delivers. 3.015 MW x ~0.96 generator efficiency [assumption] = ~2.9 MWe, so
            # the basis stays `derived`: `disclosed` is for a stated electrical rating.
            genset_mw=2.9,
            genset_rating_basis=GensetRatingBasis.DERIVED,
            # air_permit_relpath stays unwired, and the old reason is gone: the 2026 permit counts
            # tons by hours at load (D.1.3-D.1.5), which the air model can evaluate, and
            # 48840f.idem.yaml carries the rates in the shape it reads. Wiring it publishes the
            # air-scenario and dispersion feeds for this site, whose stack geometry and terrain have
            # not been reviewed. That is its own change; until then the cap standing reads unknown.
            # No genset_total_mw: the permit states no backup TOTAL (~505 MW is this profile's own
            # arithmetic). A consumer that needs one derives it and must label it derived.
            it_load_mw=445.0,  # [inference] N+1: IT ~= 0.88 x backup (Lima 275/313 convention); 174 x 2.9 ~= 505 MW
            it_load_low_mw=405.0,  # [inference] 0.80 x 504.6 (Lima's 250/313 low ratio)
            it_load_high_mw=485.0,  # [inference] 0.96 x 504.6 (Lima's 300/313 high ratio)
            load_scope=(
                "the whole permitted campus (174 generators); not current demand. The 34 generators "
                "approved in 2024 account for ~87 MW of it; the 140 others were cleared to operate on "
                "2026-06-01, and how many are built is not on the record"
            ),  # [verified] units and dates, 003-48840-00530 A.2 + p. 5; [inference] the 87 MW share
            air_permit_citation=(
                "IDEM Significant Permit Modification 003-48840-00530 (issued 2026-06-01), the Title V "
                "operating permit as modified, committed data/extracted/idem/fort-wayne/"
                "48840f.idem.yaml: 174 diesel emergency generators (Gen 1-174), each a rated maximum "
                "of 4,043 Bhp (3,015 kW) engine output (A.2). genset_mw and it_load are DERIVED: no "
                "electrical rating (ekW), backup total or computing load is stated."
            ),
            # No disclosed cooling/industrial blowdown VOLUME → None, so the cooling back-solve uses
            # the power-derived consumptive as the high bound (no Lima leak).
            # Cooling archetype (#1054): documented since the 2026 permits. The towers' 6,000 gpm is
            # a RECIRCULATION rate, never a withdrawal; the state's response calls it "water usage",
            # and the permit's own term is the one followed.
            cooling_model=CoolingModelType.EVAPORATIVE_TOWER,
            cooling_model_source="document",
            cooling_model_citation=(
                "[verified] IDEM 003-48840-00530 (data/extracted/idem/fort-wayne/48840f.idem.yaml): 64 "
                "cooling towers, each at a 6,000 gpm maximum recirculation rate (A.3), and IDEM's "
                "account of them (p. 135): part of the water evaporates, the rest recirculates, and "
                "blowdown is replaced with municipal water from the City's Three Rivers plant. "
                "Neither the volume drawn nor the volume discharged is stated [open]."
            ),
        ),
    ),
    serving_utility_territory_check="Indiana IURC certified territory (cited)",
    serving_utility_citation=(  # [reference] not corpus
        "EIA-861 service-territory file (Indiana Michigan Power Co #9324, an AEP subsidiary) + "
        "Indiana IURC certified-territory; I&M serves the Fort Wayne area (Google Project Zodiac campus)"
    ),
    # grid: Indiana Michigan Power (I&M) settles in PJM's AEP zone — PJM has no separate I&M zone
    # (the 23 ZONE pnodes carry no I&M), so Fort Wayne's zonal LMP IS the AEP zone (#361, verified
    # 2026-06-21 against the live PJM Data Miner 2 zone list). Same AEP pnode/fixture as Lima.
    lmp_usd_mwh=45.81,  # connector-sourced AEP-zone 2025 day-ahead annual mean (I&M is in the AEP zone)
    lmp_citation=(
        "PJM Data Miner 2 da_hrl_lmps, AEP zone (pnode 8445784), 2025 day-ahead annual mean "
        "$45.81/MWh (8760 h); connector-sourced 2026-06-21 (watermark lmp) — I&M settles in the PJM AEP zone"
    ),
    lmp_pnode_id=8445784,
    lmp_pnode_name="AEP",
    # corpus scope (#762): only Fort Wayne's own extracted records — the `fort-wayne/` collection
    # plus the IDEM (Indiana) jurisdiction+site subtree `idem/fort-wayne/`. Both are eponymous, so
    # since #1405 `_eponymous_prefixes` derives them and no `corpus_relpaths` entry is needed;
    # Fort Wayne files nothing under a case/project name.
    # rsei
    county_name="Allen County, IN",  # [verified]
)


# The small-stream headwaters comparator: Van Wert, OH — the Auglaize-subbasin point. Unlike
# the mainstem comparators (Defiance 12 MGD, Fort Wayne 74 MGD), Van Wert's WWTP is a 4.0 MGD
# plant discharging to a *small tributary* (Town Creek → Middle Creek → Little Auglaize → Auglaize
# → Maumee → Lake Erie),
# so the dilution denominator is tiny — the effluent-dominance end of the basin spectrum. A
# *coming-soon* point; an Ohio site (AEP Ohio / PJM AEP zone, the Ohio LSC connector applies),
# so the cross-state connector axis is not re-exercised. Geography is sourced + cited below. The
# data-center dimension is no longer undisclosed: the QTS Van Wert Mega Site went public 2026-05-29
# ($10B on the 901.698 ± ac the City annexed and zoned on 2026-05-11 — the ordinances' OWN figure,
# read off Exhibit A in #1401; the "~962 ac" this comment used to carry was a press number with no
# support in the record), so a `SiteFacility` is pinned below (#1402, the #1327 Urbana precedent)
# — the campus MW is a [reference] bracket, never a fabricated disclosure.
# See data/extracted/van-wert/data-centers.md.
# Neither floor area nor investment-scaled load screens Van Wert; the only MW figure is the
# announced "up to 500 MW" ceiling → the announced-ceiling screen (watermark.facility.screening,
# #1629; central/high = the ceiling, low divides out the PUE ceiling). Replaces the old literal.
_VAN_WERT_LOAD = ceiling_screen(500.0)
_VAN_WERT = SiteProfile(
    slug="van-wert",
    # [verified] Town Creek → Middle Creek → Little Auglaize → Auglaize → Maumee → Lake Erie;
    # HUC-8 04100007. Town Creek reaches Middle Creek by combining with Maddox Creek — the chain
    # is the 2PD00006 fact sheet's own "Subsequent Stream Network" line, and MIDDLE CREEK IS NOT
    # OPTIONAL in it (this comment omitted it until #1402).
    basin="maumee",
    # config knobs
    nwis_sites=[
        "04191000",  # [verified] Town Creek near Van Wert OH (the WWTP receiving reach; HUC 04100007)
        "04191003",  # [verified] Stripe Creek near Van Wert OH (adjacent Little Auglaize tributary)
    ],
    nasa_power_lat=40.8696,  # [verified] Van Wert city centroid (OSM admin boundary; Census place 45891)
    nasa_power_lon=-84.5829,
    rsei_fips="39161",  # [verified] Van Wert County, OH
    econ_fips="39161",
    eia861_utility_number=14006,  # [verified] Ohio Power Co (AEP Ohio); the Van Wert County AEP aggregation
    # GIS — schema-driven (#237/#421): parcels = the county's AGOL auditor-CAMA join (the bhamaps
    # PAT MapServer died with its expired cert — ArcGIS Server removed from the host — and the
    # county migrated to ArcGIS Online); flood = the shared national NFHL; zoning stays a
    # confirmed negative (townships are map-only; city zoning is static PDFs + amlegal).
    parcels_url=(  # [verified] Van Wert County GIS AGOL — parcel_joinedVWOH layer 0 (auditor CAMA)
        "https://services8.arcgis.com/G5sGKRBVtJMunpVA/arcgis/rest/services/"
        "parcel_joinedVWOH/FeatureServer/0"
    ),
    zoning_url="TODO",  # [open] no Van Wert zoning REST anywhere (map-only/PDF) — unchanged negative
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28)
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    gis_parcel=VAN_WERT_PARCEL_SCHEMA,  # [verified] AGOL parcel_joinedVWOH — owner + CAMA (#421)
    gis_zoning=None,  # [open] no City of Van Wert zoning REST found (map-only/PDF)
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "van-wert-gis"}),
    hydro_utm_epsg=32616,  # [verified] UTM 16N (Van Wert ~84.58 degW; zone 16 spans 90-84 degW)
    # stormwater (the Atlas-14 corridor point = city centroid; cover scenario pending a site)
    design_lat=40.8696,  # [verified] city centroid = NOAA Atlas-14 point
    design_lon=-84.5829,
    # [verified] the receiving-water reach. Instrument-confirmed for the CAMPUS since #1402: the
    # QTS construction-stormwater NOI (2GC08872*AG) names "Town Creek" as the receiving stream,
    # the same water the City's WWTP discharges to (2PD00006) and draws its drinking water from.
    # The name is verified; treating this reach as the design-storm subject is still the modeling
    # choice `design_lat/lon` encodes (city centroid, NOT the campus point the NOI gives —
    # 40.893356/-84.5528, 3.66 km northeast; re-pointing is a hydrology decision, not this pin's).
    corridor_name="Town Creek / Little Auglaize corridor",
    # [verified] SSURGO over the committed campus assemblage (#1403). The old [inference] named the
    # right ground — the Great Black Swamp lake plain — but pre-collapsed a DUAL rating to its
    # undrained letter. Recorded verbatim per WS-20/#1620 so pre_/post_drainage_condition resolve
    # it (drained C on the tile-drained CAUV cropland it is today, undrained D once site work
    # severs that tile) instead of the profile fixing one letter where no scenario can see it.
    dominant_hsg="C/D",
    hsg_citation=(
        "Van Wert Mega Site campus — SSURGO dominant hydrologic soil group C/D at 44 of 45 grid "
        "points over data/reference/van-wert/parcel-assemblage.geojson "
        "(watermark.hydrology.connectors.ssurgo.dominant_hsg, grid_n=8, read 2026-07-31): "
        "Hoytville silty clay 0-1% slopes (40 points) + Hoytville silty clay loam 0-1% (1) and "
        "Wabasha silty clay loam (3), all very poorly drained; the lone D point is Nappanee silt "
        "loam 0-2%, somewhat poorly drained. Great Black Swamp lake-plain clays, as the prior "
        "[inference] read them — but NRCS rates Hoytville C/D, not flat D: C where the field tile "
        "is installed and maintained, D in the natural undrained condition. "
        "See data/extracted/van-wert/bosc-site-footprint.yaml"
    ),
    # [verified] pre-development cover from the auditor CAMA land use across the five committed
    # campus parcels — 110 'cash-grain/general farm' + 199 'other agricultural', three of them
    # CAUV-flagged, i.e. CAUV row crop with no campus improvement yet on the tax record.
    # post/developed_pervious are the network's standard screening pair (NLCD 24 high-intensity +
    # NLCD 21 developed open space): QTS has disclosed NO floor area and no site plan, so those
    # two stay `source: assumption`-grade until the Rule-5 SWPPP / site plan lands (#1401).
    pre_cover="cropland",
    post_cover="developed_campus",
    developed_pervious_cover="open_space",
    noaa_fallback_24h_depth_in={  # [reference] NOAA Atlas-14 Vol 2 (Ohio River Basin) PDS at 40.8696/-84.5829
        1: 2.13,
        2: 2.56,
        5: 3.15,
        10: 3.64,
        25: 4.33,
        50: 4.89,
        100: 5.48,
        200: 6.10,
        500: 6.98,
        1000: 7.68,
    },
    # [verified] committed #1403 — the five parcels deeded to QTS VAN WERT LLC in June 2026
    # (900.59 ac CAMA / 901.502 ac planar, against the 902-ac campus figure QTS quotes) + the
    # footprint record derived from them.
    parcels_relpath="reference/van-wert/parcel-assemblage.geojson",
    footprint_relpath="extracted/van-wert/bosc-site-footprint.yaml",
    # per-site onboard reach outputs (slug-scoped — never clobber Lima/Findlay/Fort Wayne)
    climatology_relpath="reference/hydrology/van-wert/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/van-wert/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/van-wert/baseline.yaml",
    rsei_relpath="reference/rsei/van-wert/inventory.yaml",
    consumer_energy_relpath="reference/eia/van-wert/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/van-wert/demand-pressure.yaml",
    grid_relpath="reference/eia/van-wert/grid-profile.yaml",
    # toxics (no identified industrial corridor yet)
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),  # [open] pending an identified corridor on Town Creek
    # balance (per-WWTP receiving waters pending the site's NPDES fact sheets)
    plant_receiving={
        "van-wert-wwtp": ("Town Creek", "Ohio EPA fact sheet 2PD00006 (Van Wert WWTP)"),
    },  # [verified] OH0027910 → Town Creek RM 13.87; design flow 4.0 MGD; fact sheet 2PD00006
    abstraction_gage="04191000",  # [inference] the Town Creek near Van Wert receiving-reach gage
    # refill (the water-balance supply model is not yet designed for Van Wert)
    supply_gage_primary="TODO",  # [open] refill supply gage — pending the site's water-balance model
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,  # [open] in-stream passby minimums — pending the model
    passby_secondary_cfs=0.0,
    # grid / facility — the disclosed QTS Van Wert Mega Site (#1402). NOT air-permit-grounded
    # (contrast Lima / Fort Wayne): operator/type/investment are disclosed [verified], but the campus
    # MW is NOT officially disclosed — QTS's own FAQ declines to state capacity. The only MW figure is
    # Thor/Form8tion's "up to 500 MW" [reference], carried as a bracket (never a point disclosure).
    # Unlike Urbana/Troy-Piqua/Bowling Green, no gross floor area is disclosed, so the it_load bracket
    # is built off the 500 MW ceiling (not a floor-area screen): 500 MW central/high (the announced
    # "up to" ceiling — conservative-high downstream, like the Bowling Green disclosed-peak pin
    # #1435), and a low that reads the same 500 MW as the ALL-IN campus draw and divides out the PUE
    # ceiling (500 / 1.43 ~= 350 MW implied IT).
    #
    # Construction coverage establishes this facility. The notice leaves the PTI
    # program unspecified. The AEP request names no customer, and QTS describes
    # a water loop without disclosing a heat rejection schedule. Keep both grades.
    # See data/extracted/van-wert/data-centers.md.
    facilities=(
        SiteFacility(
            name="Van Wert Mega Site",
            hb176=HB176Assessment(
                as_of="2027-01-02",
                incentive=(
                    "Van Wert's December 14, 2026 minutes describe a proposed first-phase "
                    "exemption and payments in lieu of taxes. The agreements were still under "
                    "legal review at that meeting."
                ),
                outstanding=(
                    "The term sheet is insufficient to date an award. Check subsequent approvals, "
                    "executed schedules and which QTS buildings they cover. Separate any one-time "
                    "community investment."
                ),
                geography=(
                    "Match the annexed mega site and later additions to city, township and school "
                    "boundaries. Proposed payments to Lincolnview and Vantage do not define "
                    "eligibility."
                ),
                environment=(
                    "The public commitment concerning groundwater for cooling leaves purchased "
                    "water unresolved. Check municipal deliveries, loop fill and any separate "
                    "process discharge."
                ),
                analysis_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/research/ohio-hb176-2027-01-02/findings.md#van-wert-mega-site"
                ),
                records_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/extracted/van-wert/data-centers.md"
                ),
            ),
            infrastructure=CampusInfrastructure(
                instrument="permit",
                party="QTS Realty Trust Inc.",
                metric="Planned land disturbance",
                quantity=792,
                unit="acres",
                citation="Ohio EPA 2GC08872*AG, coverage 4209398 and notice 4209395, p. 1",
                source_url="https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=4209398",
                scope="Proposed disturbance in the notice covered by the construction stormwater permit. Actual grading and operating demand remain open.",
            ),
            project_points=(
                ProjectPoint(
                    latitude=40.893356,
                    longitude=-84.5528,
                    citation="[verified] Ohio EPA · Stormwater notice of intent 2GC08872, document 4209395",
                ),
            ),
            map_boundary=FacilityBoundary(
                basis="holding",
                identifiers=(
                    "12-034459.0000",
                    "17-034718.0000",
                    "17-034718.0100",
                    "17-034718.0200",
                    "33-047500.0000",
                ),
                citation="[reference] Van Wert County Auditor · QTS Van Wert LLC parcels",
            ),
            # Land assembled / annexed / zoned / deeded, and now authorized to disturb ground — but
            # NOT yet `construction`. The network's trigger for that stage is a grading or building
            # permit (the Sidney precedent, whose IDENTICAL OHC000006 stormwater coverage issued
            # 2025-12-05 and did NOT move it — the City grading permit of 2026-05-15 did). Van Wert's
            # equivalent City permit is not in the corpus, so the stage stays `confirmed` and the
            # grading permit is the watch (#1408). NOTE the press "groundbreaking Q4 2026" is now
            # contradicted by the applicant's own filing: the NOI gives a project start of
            # 2026-08-03 and completion 2030-08-03.
            status=FacilityLifecycle.CONFIRMED,
            operator="QTS Data Centers (QTS Realty Trust Inc. — Blackstone); developer Thor Equities Group",
            operator_citation=(
                "[verified] QTS Data Centers publicly named as the Van Wert Mega Site end user/owner "
                "2026-05-29 (q.com/data-centers/van-wert; Data Center Dynamics; VW Independent); land "
                "assembled by Thor Equities / Form8tion. The operator is now INSTRUMENT-named as well "
                "as press-named: the campus's Ohio EPA construction-stormwater NOI, certified under "
                "penalty of law 2026-07-21 and approved 2026-07-30, gives the applicant of record as "
                "'QTS Realty Trust Inc.', 2470 Satellite Blvd NW, Duluth GA 30096 (coverage "
                "2GC08872*AG, facility 'QTS Data Center', 8002 Mendon Road — data/extracted/oepa/"
                "van-wert/2GC08872.noi.npdes.yaml). Two register corrections ride on that: the entity "
                "is an **Inc.**, not the 'QTS Realty Trust, LLC' press carried, and its address of "
                "record is Georgia, not Overland Park KS. The LAND-HOLDING entity is a third and "
                "different one — QTS Van Wert LLC, the June 2026 deed grantee (#1403) — so all three "
                "names are live and none is a synonym for the others; the SOS/deed chain that would "
                "relate them is still [open] (#1404)."
            ),
            end_use=DcEndUse.COLOCATION,
            end_use_citation=(
                "[verified] colocation — QTS Data Centers is a landlord/colocation operator (it "
                "builds and powers the hall; tenants own the compute), the network's canonical "
                "colocation example (docs/end-use-and-workloads.md), NOT an owner-runs-own-workloads "
                "hyperscaler; public disclosure 2026-05-29 (q.com/data-centers/van-wert)."
            ),
            it_load_mw=_VAN_WERT_LOAD.central,  # [reference] the announced "up to 500 MW" ceiling — carried central/high
            it_load_low_mw=_VAN_WERT_LOAD.low,  # ceiling / PUE ceiling (implied IT); see it_load_citation
            it_load_high_mw=_VAN_WERT_LOAD.high,  # the announced "up to 500 MW" ceiling
            it_load_source=ItLoadGrounding.REFERENCE,
            it_load_citation=(
                "[reference] 'up to 500 MW' — Thor Equities / Form8tion's 2025-08-19 land-acquisition "
                "release (GlobeNewswire; citybiz; Data Center Dynamics) and local press; NOT an "
                "air-permit or PJM-interconnection disclosure of the campus's own load. QTS's own site "
                "DECLINES to state capacity ('we don't disclose specific power capacity', "
                "q.com/data-centers/van-wert), so this stays a [reference] bracket, never a point "
                "disclosure — the official/interconnection MW is [open]. Carried central at the announced "
                "500 MW ceiling per #1402 (like the Bowling Green disclosed-peak precedent, #1435): 500 is "
                "an 'up to'/campus-draw ceiling, so treating it as the IT load makes downstream figures "
                "(facility_draw = IT x PUE, then x load factor) run conservative-high. The low bound reads "
                "the same 'up to 500 MW' as the ALL-IN campus/grid-interconnection draw and divides out "
                "the cooling-dominated PUE ceiling (the announced-ceiling screen, "
                f"watermark.facility.screening — #1629): 500 / 1.43 ~= {_VAN_WERT_LOAD.low:g} MW implied "
                f"IT load — the bracket ({_VAN_WERT_LOAD.low:g}-{_VAN_WERT_LOAD.high:g} MW) thus spans "
                "the campus-total-vs-IT-only interpretive ambiguity. No floor-area screen is possible (gross "
                "floor area is not disclosed, unlike Urbana #1327 / Troy-Piqua #1482 / Bowling Green "
                "#1435). Replace with the disclosed load when an OEPA air PTI, a PJM interconnection "
                "filing, or the AEP Ohio load contract (PUCO tariff 24-508-EL-ATA) surfaces it; the "
                "AEP Ohio Transco Van Wert-Haviland 138 kV LON (OPSB 25-0697-EL-BLN, $45M, in-service "
                "Dec 2026) is a [reference] transmission signal whose stated need is generic (#1401). "
                "The construction stormwater notice (Ohio EPA 4209395, p. 1) marks PTI as "
                "yet to apply without identifying an air permit. Its 792 acres measure proposed "
                "disturbance. Approval 2GC08872*AG (4209398, p. 1) covers construction runoff. "
                "AEP Ohio reported 5,342 MW under signed agreements across its portfolio at the "
                "May 4 council hearing (#1401). Neither source gives this campus a rating. "
                "[verified] AEP-2025-OH019 (PJM TEAC, Dec 1 2026, slide 29) requests 500 MW "
                "initially and 1,300 MW total south of Maddox Creek. The proposed Norse station "
                "off Stripe Road and the 500 MW by 2028 in both AEP's original request "
                "(Aug 5 2025, slide 7) and Thor's Aug 19 release support a QTS link [inference]. "
                "AEP names no customer. "
                "Neither grid figure establishes IT demand."
            ),
            # No disclosed gensets or air permit → the N+1 backup cross-check and the air-dispatch
            # fleet model are absent; QTS states the generators are emergency backup only (tested
            # monthly). The Dec 31 AIR PERMIT search returned QTS records only in Licking County.
            facility_type=(
                'hyperscale data-center campus ("Van Wert Mega Site"; end user/operator QTS Data Centers '
                "(permit applicant of record QTS Realty Trust Inc. — Blackstone); developer of record "
                "Thor Equities Group via Form8tion; land-holding entity QTS Van Wert LLC)"
            ),  # [verified] operator/developer + the Inc. from the 2026-07-21 NOI; [verified] land-holding LLC (#1403 CAMA)
            # gross_floor_area_sqft NOT disclosed → left None (up to 7 buildings; no floor area on record).
            disclosed_investment_usd=10_000_000_000,  # [verified] ~$10B total capital investment (QTS; all outlets)
            disclosure_citation=(
                "[verified] QTS Data Centers publicly named as the Van Wert Mega Site end user/owner on "
                "2026-05-29 (q.com/data-centers/van-wert; Data Center Dynamics; VW Independent 2026-05-29; "
                "corroborated by Toledo Blade, WANE): a ~$10B campus, up to 7 buildings, ~200 permanent "
                "full-time jobs (>1,500 construction), first building operational Q1 2029. Land assembled "
                "by Thor Equities / Form8tion from the Marsh Foundation (~221-ac initial buy Aug 2025, "
                "anchor parcel 170347180100). Gross floor area is NOT disclosed (left None). End-use "
                "[verified] (public disclosure by the named operator). "
                "THE NAMING INSTRUMENTS ARE NOW COMMITTED and three press figures this citation used to "
                "carry are corrected against them (#1401, data/extracted/van-wert/mega-site-instruments"
                ".yaml). The City annexed and zoned **901.698 ± ac**, not '902 of ~962' — Exhibit A's "
                "four component acreages sum exactly to the figure in both ordinance titles, and the "
                "962 has no support in the record. The three emergency ordinances of 2026-05-11 "
                "(26-05-028 annexation, 26-05-029 the amendment that defined 'Data Center' in the Van "
                "Wert Code for the first time and made it an I-2 use, 26-05-030 the conditional I-2 "
                "zoning) did NOT pass '6-0' — the minutes record no numeric tally at all, only 'all "
                "concurred', with Roberts abstaining as an employee of the Marsh Foundation; '6-0' is a "
                "press reconstruction. And the 'conditional' in the conditional zoning is a landscape "
                "mound: Exhibit C is the entire set of conditions, with no noise, height, water-supply "
                "or discharge limit. "
                "THE CONSTRUCTION SCHEDULE IS NOW THE APPLICANT'S OWN, not the press's: its Ohio EPA "
                "construction-stormwater NOI (2GC08872*AG, effective 2026-07-30) gives a project start "
                "of **2026-08-03** and completion **2030-08-03**, against the press 'groundbreaking Q4 "
                "2026 / buildout ~2032', and puts **792.0000 ac** of land disturbance — 87.8% of the "
                "zoned area — inside the property line, standing back from Town Creek in the northwest "
                "(data/extracted/oepa/van-wert/2GC08872.noi.npdes.yaml; the site map it attaches is the "
                "first site plan in the corpus). See data/extracted/van-wert/data-centers.md."
            ),
            # Cooling archetype (#1054): CLOSED_LOOP_DRY recorded as the operator's [reference] claim —
            # the same closed-loop pattern that undercut the Urbana water thesis (#1327), not a document
            # extraction. The initial-fill volume + still-negotiated water/sewer carry an [open]
            # discrepancy tracked at the water-service / leads sub-issues, not decided here.
            cooling_model=CoolingModelType.CLOSED_LOOP_DRY,
            cooling_model_source="reference",
            cooling_model_citation=(
                "[reference] QTS describes a one-time water charge of the data hall loop. "
                "Heat rejection equipment and fill volume remain open (Van Wert FAQ). "
                "The developer describes closed-loop cooling "
                "(Danfoss-patented equipment); QTS states the campus 'does not consume water for cooling "
                "once operational', characterizing ongoing use as 'about what 4 households use per month' "
                "(q.com/data-centers/van-wert; vanwert.org/water-treatment). Same closed-loop pattern that "
                "undercut the Urbana water thesis (#1327). Carries an [open] discrepancy on the initial "
                "closed-loop fill (~660,000 gal from the City of Van Wert — local press frames it "
                "'annually' while the 2026-06-11 event framed it as a one-time fill); reconciling the fill "
                "volume + the still-negotiated water/sewer service agreement is the water-service "
                "instrument (#1407) / water-contradiction lead (#1409), not this pin. B2 (#1682) ran the "
                "A3 cooling-cycling reconciliation harness (`watermark cooling-reconcile`) on this claim: "
                "with no metered makeup (A1 built no Van Wert County withdrawal) and no facility-own "
                "blowdown (A2: OHD000001 was WITHDRAWN 2026-07-21, Ohio EPA declined to finalize it, so no "
                "general-permit coverage will ever exist), the outcome is a `gap` that KEEPS this "
                "[reference] pin — "
                "the ~660k gal figure is a single-source self-report, not an instrument, so it can "
                "neither upgrade the source nor re-archetype; the initial-fill open quantity is sharpened "
                "into a C2 records request (#1688/#1409). Replace with a "
                "documented cooling design when an NPDES/mechanical instrument lands — which, with OHD000001 "
                "withdrawn, means an INDIVIDUAL NPDES permit on the direct-discharge path, or the "
                "City industrial-pretreatment (IU) permit / sewer-use agreement if it blows down to "
                "sewer (#1408). "
                "AN NPDES INSTRUMENT DID LAND ON 2026-07-30 AND IT IS NOT THAT ONE. Coverage "
                "2GC08872*AG under general permit OHC000006 is CONSTRUCTION-SITE STORMWATER: it "
                "authorizes runoff from 792 ac of land disturbance, expires 2028-04-22, and documents "
                "no cooling system, no process discharge and no operating water use whatsoever. It "
                "leaves this archetype exactly where it was — the operator's [reference] claim. Do not "
                "let a permit number matching 'NPDES' upgrade the cooling grade. "
                "The fill discrepancy also WIDENED on the City instruments (#1401): the ~660,000 gal "
                "'one-time' figure (Safety-Service Director, 2026-04-21) sits against 700,000 gal that "
                "'will last 6 to 8 years' (a County Commissioner) and 5,500 gal (the since-lost FAQ) — "
                "and six days after his own press release the same director told Council the City "
                "'would be incapable' of supplying the fill water. He also said facility water goes to "
                "the WWTP 'not ... town creek', which the WWTP's own permit contradicts: 2PD00006 "
                "discharges to Town Creek (#1406)."
            ),
        ),
        _treatment_works(
            "Van Wert WWTP",
            "City of Van Wert",
            "2PD00006*WD",
            "OH0027910",
            "oepa/van-wert/2PD00006.f8aaad0a.npdes.yaml",
            point=ProjectPoint(
                latitude=40.88822,
                longitude=-84.58449,
                citation="[reference] EPA ECHO facility location for OH0027910, "
                "data/reference/echo/maumee-wwtp.potw.yaml.",
            ),
        ),
    ),
    serving_utility_territory_check="PUCO certified territory (cited)",
    serving_utility_citation=(  # [reference] not corpus
        "EIA-861 service-territory file (Ohio Power Co #14006) + PUCO certified-territory; AEP Ohio "
        "serving the City of Van Wert corroborated by the Van Wert County AEP Ohio electric-aggregation program"
    ),
    # grid (same PJM AEP zone as Lima/Findlay — Ohio Power Co)
    lmp_usd_mwh=45.81,  # connector-sourced AEP-zone 2025 day-ahead annual mean (same zone as Lima)
    lmp_citation=(
        "PJM Data Miner 2 da_hrl_lmps, AEP zone (pnode 8445784), 2025 day-ahead annual mean "
        "$45.81/MWh (8760 h); connector-sourced 2026-06-21 (watermark lmp) — same AEP zone as Lima"
    ),
    lmp_pnode_id=8445784,
    lmp_pnode_name="AEP",
    # rsei
    county_name="Van Wert County, OH",  # [verified]
)


# The tidal/lake comparator: Toledo, OH — the Lower Maumee at Lake Erie (#236). Where Lima
# discharges to tiny tributaries and Fort Wayne to the headwaters, the Lucas Co WRRF (22.5 MGD,
# NPDES OH0034223) discharges to the **tidal lower Maumee** at the lake — a fundamentally
# different dilution regime (the "is Lima's tributary siting the outlier?" contrast). A
# *coming-soon* point. The first Ohio site **not on AEP**: Toledo Edison (FirstEnergy, EIA
# #18997) in PJM's **ATSI** zone — so it exercises the grid connector across a utility/holding-
# company/market-zone boundary the AEP sites (Lima/Findlay/Van Wert) never do, while staying in
# Ohio (PUCO, the Ohio LSC). Geography is sourced + cited; the data-center dimension and
# facility-specific model inputs stay `[open]` until a site is identified.
_TOLEDO = SiteProfile(
    slug="toledo",
    basin="maumee",  # [verified] Lower Maumee → Lake Erie; HUC-8 04100009 (Lucas Co WRRF discharge)
    # config knobs
    nwis_sites=[
        "04193500",  # [verified] Maumee River at Waterville OH (mainstem, long record — the basin 7Q10 ref)
        "04193990",  # [verified] Maumee River at Anthony Wayne Bridge, Toledo OH (the tidal lower reach)
    ],
    nasa_power_lat=41.6529,  # [verified] Toledo city centroid (OSM admin boundary; Lucas County)
    nasa_power_lon=-83.5378,
    rsei_fips="39095",  # [verified] Lucas County, OH
    econ_fips="39095",
    eia861_utility_number=18997,  # [verified] The Toledo Edison Co (FirstEnergy); EIA-861 2024 States sheet
    # GIS — schema-driven (#237): flood = the shared national NFHL; parcels/zoning discovered in
    # a follow-up live metadata read (Lucas County GIS / AREIS + City of Toledo GIS).
    # GIS — schema-driven (#237 / #384). Lucas County's AREIS is the richest GIS in the network:
    # parcels = the owner-bearing AREIS land-use-classification layer (38); zoning = the parcel-level
    # AREIS Parcel_Zoning layer; flood = the shared national NFHL. The appraised-value PARID join
    # (AREIS layer 83) is a tracked follow-up — market values stay null until then.
    parcels_url=(  # [verified] Lucas County Auditor AREIS — layer 38 (owner + land-use CAMA)
        "https://lcaudgis.co.lucas.oh.us/gisaudserver/rest/services/AREIS_Web_Map_MIL1/MapServer/38"
    ),
    zoning_url=(  # [verified] Lucas County AREIS — Parcel_Zoning layer 0 (parcel-level zoning)
        "https://lcaudgis.co.lucas.oh.us/gisaudserver/rest/services/"
        "LandUse_Zoning/Parcel_Zoning/MapServer/0"
    ),
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28)
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    gis_parcel=LUCAS_AREIS_PARCEL_SCHEMA,  # [verified] AREIS layer 38 — owner + land-use (#384)
    gis_zoning=LUCAS_ZONING_SCHEMA,  # [verified] AREIS Parcel_Zoning — parcel-level catalog (#384)
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "toledo-gis"}),
    hydro_utm_epsg=32617,  # [verified] UTM 17N (Toledo ~83.54 degW; zone 17 spans 84-78 degW)
    # stormwater (the Atlas-14 corridor point = city centroid; cover scenario pending a site)
    design_lat=41.6529,  # [verified] city centroid = NOAA Atlas-14 point
    design_lon=-83.5378,
    corridor_name="Lower Maumee / tidal corridor",  # [inference] the tidal Maumee → Lake Erie reach
    dominant_hsg="D",  # [inference] Lucas Co lake-plain Black Swamp clays (Hoytville/Toledo/Lucas) → HSG D
    hsg_citation=(
        "Lucas County, OH dominant hydrologic soil group D — very-poorly-drained Great Black "
        "Swamp lake-plain clays (Hoytville/Toledo/Lucas series; NRCS Soil Survey of Lucas County); "
        "[inference] pending an SSURGO area-weighted confirmation (onboard SSURGO step needs a footprint)"
    ),
    pre_cover="TODO",  # [open] development land-cover scenario — pending an identified site
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={  # [reference] NOAA Atlas-14 Vol 2 (Ohio River Basin) PDS at 41.6529/-83.5378
        1: 2.01,
        2: 2.42,
        5: 3.03,
        10: 3.53,
        25: 4.25,
        50: 4.84,
        100: 5.47,
        200: 6.15,
        500: 7.12,
        1000: 7.92,
    },
    parcels_relpath="reference/toledo/parcel-assemblage.geojson",
    footprint_relpath="extracted/toledo/bosc-site-footprint.yaml",  # [open] pending an identified site
    # per-site onboard reach outputs (slug-scoped — never clobber Lima/Findlay/Fort Wayne/Van Wert)
    climatology_relpath="reference/hydrology/toledo/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/toledo/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/toledo/baseline.yaml",
    rsei_relpath="reference/rsei/toledo/inventory.yaml",
    consumer_energy_relpath="reference/eia/toledo/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/toledo/demand-pressure.yaml",
    grid_relpath="reference/eia/toledo/grid-profile.yaml",
    # toxics (no identified industrial corridor yet)
    toxic_corridor_bbox=(
        0.0,
        0.0,
        0.0,
        0.0,
    ),  # [open] pending an identified corridor on the Lower Maumee
    # balance (per-WWTP receiving waters pending the site's NPDES fact sheets)
    plant_receiving={},  # [open] pending Toledo-area WWTP NPDES fact sheets
    abstraction_gage="04193500",  # [inference] the Maumee-at-Waterville mainstem gage (nearest the WRRF reach)
    # refill (the water-balance supply model is not yet designed for Toledo)
    supply_gage_primary="TODO",  # [open] refill supply gage — pending the site's water-balance model
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,  # [open] in-stream passby minimums — pending the model
    passby_secondary_cfs=0.0,
    # The Oregon proposal did not proceed. Keep Bay View separate.
    facilities=(
        _treatment_works(
            "City of Toledo Bay View Water Reclamation Facility",
            "City of Toledo",
            "2PF00000*OD",
            "OH0027740",
            "oepa/toledo/2PF00000.npdes.yaml",
            tax_ids=("1800013", "1877906", "1877917", "1877925", "1877935"),
        ),
    ),
    serving_utility_territory_check="PUCO certified territory (cited)",
    serving_utility_citation=(  # [reference] not corpus
        "EIA-861 service-territory file (The Toledo Edison Co #18997, a FirstEnergy operating "
        "company) + PUCO certified-territory; Toledo Edison serves the Toledo metro"
    ),
    # grid (Toledo Edison is in PJM's ATSI / FirstEnergy zone — NOT the AEP zone of the other OH sites)
    lmp_usd_mwh=45.84,  # connector-sourced ATSI-zone 2025 day-ahead annual mean (#387; not the AEP value)
    lmp_citation=(
        "PJM Data Miner 2 da_hrl_lmps, ATSI zone (FirstEnergy / Toledo Edison, pnode 116013753), "
        "2025 day-ahead annual mean $45.84/MWh (8760 h); connector-sourced 2026-06-21 (watermark lmp)"
    ),
    lmp_pnode_id=116013753,
    lmp_pnode_name="ATSI",
    # rsei
    county_name="Lucas County, OH",  # [verified]
)


# The Maumee-mainstem comparator: Defiance, OH (#238). The Defiance WWTP (12.0 MGD, NPDES
# OH0024899) discharges to the **Maumee mainstem** right at the Maumee/Auglaize/Tiffin
# confluence — where the river carries far more flow than Lima's tributaries, so the screen
# reads "tight" (~6.2:1) rather than violation (docs/bigger-picture.md §2): the cleanest test
# of "is Lima's tributary siting what drives its violation?". A *coming-soon* point. Served by
# Toledo Edison (FirstEnergy / PJM ATSI, EIA #18997 — same as Toledo, the largest IOU in
# Defiance County), so it reuses the non-AEP grid path (#236) and stays in Ohio (PUCO, the
# Ohio LSC). Geography is sourced + cited; the data-center dimension and facility-specific
# model inputs stay `[open]` until a site is identified.
_DEFIANCE = SiteProfile(
    slug="defiance",
    basin="maumee",  # [verified] Maumee mainstem at the Auglaize/Tiffin confluence; HUC-8 04100009
    # config knobs
    nwis_sites=[
        "04192500",  # [verified] Maumee River near Defiance OH (the mainstem receiving reach, below the confluence)
        "04191500",  # [verified] Auglaize River near Defiance OH (the major tributary joining at Defiance)
    ],
    nasa_power_lat=41.2868,  # [verified] Defiance city centroid (OSM admin boundary; Defiance County)
    nasa_power_lon=-84.3621,
    rsei_fips="39039",  # [verified] Defiance County, OH
    econ_fips="39039",
    eia861_utility_number=18997,  # [reference] The Toledo Edison Co (FirstEnergy) — largest IOU in Defiance Co
    # GIS — schema-driven (#237): flood = the shared national NFHL; parcels/zoning discovered in
    # a follow-up live metadata read (Defiance County GIS + City of Defiance GIS).
    parcels_url="TODO",  # [open] pending the Defiance County, OH GIS REST endpoint discovery
    zoning_url="TODO",  # [open] pending the City of Defiance GIS REST endpoint discovery
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28)
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    gis_parcel=None,  # [open] pending Defiance County, OH parcel-layer discovery
    gis_zoning=None,  # [open] pending City of Defiance zoning-layer discovery
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "defiance-gis"}),
    hydro_utm_epsg=32616,  # [verified] UTM 16N (Defiance ~84.36 degW; zone 16 spans 90-84 degW)
    # stormwater (the Atlas-14 corridor point = city centroid; cover scenario pending a site)
    design_lat=41.2868,  # [verified] city centroid = NOAA Atlas-14 point
    design_lon=-84.3621,
    corridor_name="Maumee-Auglaize confluence corridor",  # [inference] the Maumee mainstem reach at Defiance
    dominant_hsg="D",  # [inference] Defiance Co Maumee lake-plain Black Swamp clays (Hoytville/Nappanee) → HSG D
    hsg_citation=(
        "Defiance County, OH dominant hydrologic soil group D — very-poorly-drained Great Black "
        "Swamp lake-plain clays (Hoytville/Nappanee/Paulding; NRCS Soil Survey of Defiance County); "
        "[inference] pending an SSURGO area-weighted confirmation (onboard SSURGO step needs a footprint)"
    ),
    pre_cover="TODO",  # [open] development land-cover scenario — pending an identified site
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={  # [reference] NOAA Atlas-14 Vol 2 (Ohio River Basin) PDS at 41.2868/-84.3621
        1: 2.06,
        2: 2.48,
        5: 3.08,
        10: 3.57,
        25: 4.26,
        50: 4.82,
        100: 5.41,
        200: 6.03,
        500: 6.90,
        1000: 7.60,
    },
    parcels_relpath="reference/defiance/parcel-assemblage.geojson",
    footprint_relpath="extracted/defiance/bosc-site-footprint.yaml",  # [open] pending an identified site
    # per-site onboard reach outputs (slug-scoped — never clobber the other sites)
    climatology_relpath="reference/hydrology/defiance/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/defiance/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/defiance/baseline.yaml",
    rsei_relpath="reference/rsei/defiance/inventory.yaml",
    consumer_energy_relpath="reference/eia/defiance/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/defiance/demand-pressure.yaml",
    grid_relpath="reference/eia/defiance/grid-profile.yaml",
    # toxics (no identified industrial corridor yet)
    # [inference] the Defiance industrial cluster on the Maumee/Auglaize mainstem from the
    # Auglaize/Tiffin confluence downstream (#393): covers GM Defiance Casting (now GM Global
    # Propulsion Systems, 41.282/-84.292), the three Johns Manville fiberglass plants (~41.28-41.30/
    # -84.34 to -84.36), and GT Technologies (41.27/-84.39); excludes the far-west Hicksville cluster
    # (Syn Ind. -84.75). A water-releasing RSEI facility inside the box is inferred to discharge to
    # the Maumee (tagged `assumption`). (lat_min, lat_max, lon_min, lon_max)
    toxic_corridor_bbox=(41.26, 41.31, -84.40, -84.28),
    # balance — the receiving water and the at-outfall design low flow are now the permit's own
    # (#392). Ohio EPA computes the design low flow AT THE OUTFALL from the three arms ABOVE
    # Defiance (Maumee at Antwerp 04183500 + Tiffin at Stryker 04185000 + Auglaize near Defiance
    # 04191500 — drainage 2129 + 410 + 2318 = 4857 mi² in that order), NOT from gage 04192500 that
    # sits below the city with 5545 mi² — which is why the permit's 94.1 cfs is lower than the
    # 139.24 cfs LP3 value #391 derived at that gage. Both are correct about different sections of
    # river; only 94.1 cfs is the number the regulator allocates on.
    plant_receiving={
        "defiance-wpc": (
            "Maumee River at River Mile 62.05",
            "Ohio EPA NPDES fact sheet 2PD00013*VD (data/documents/oepa/defiance/2PD00013.fs.pdf), "
            "printed p. 7 — outfall 2PD00013001, HUC 04100009-02-01, Ohio EPA river code 04-001, "
            "Modified Warmwater Habitat + Outstanding State Water; Table 15 (printed p. 31) annual "
            "7Q10 94.1 cfs / 1Q10 67.2 cfs / harmonic mean 650.5 cfs (USGS 04183500, 04191500, "
            "04185000), average design flow 6.0 MGD (9.2834 cfs) — 10.14:1 at the outfall, on a "
            "THREE-WAY shared WLA segment with GM Casting 2IN00004 and GM remediation 2IN00202001 "
            "(total discharger flow 11.225 cfs, 25% average mixing assumption). Structured read "
            "data/extracted/oepa/defiance/2PD00013.fs.npdes.yaml",
        ),
    },  # [verified: OEPA 2PD00013*VD fact sheet]. Key is the future watch-item id — the convention
    # is #829's (same phrasing as the Findlay and Ottawa entries above; its title names troy-piqua
    # but it is where the watch-items.geojson + cited-reach-7Q10 un-gate was settled network-wide).
    # Defiance's own artifact is tracked by #1445. It has no committed watch-items.geojson yet, so
    # the routed balance does not read this entry; it is the cited datum of record until that file
    # lands, and the two must match then.
    # NB the design flow here (6.0 MGD, printed three times across the permit and fact sheet) is
    # HALF the 12 MGD ECHO carries for OH0024899 — see data/extracted/defiance/ONBOARDING.md.
    abstraction_gage="04192500",  # [inference] the Maumee-near-Defiance mainstem gage (below the confluence)
    # refill (the water-balance supply model is not yet designed for Defiance)
    supply_gage_primary="TODO",  # [open] refill supply gage — pending the site's water-balance model
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,  # [open] in-stream passby minimums — pending the model
    passby_secondary_cfs=0.0,
    # grid / facility. No data-center facility is on the record here, so the grid stack still emits
    # the backdrop with no campus share. What IS on the record is a paper mill (#2418, #1446):
    # Ohio EPA issued First Quality Tissue Midwest an individual NPDES permit on 2025-12-01. It is
    # registered on that instrument and on nothing else. The enterprise zone agreement
    # (060-26-01) is a register row whose text is not held, so no investment or job figure is
    # carried, and no air permit or Ohio DNR withdrawal registration is held either. A data
    # center found here later would be a SECOND facility, of kind `data_center`.
    facilities=(
        SiteFacility(
            name="First Quality Tissue Midwest",
            key="first-quality-tissue-midwest",
            map_boundary=FacilityBoundary(
                basis="tax_map",
                identifiers=("C170036000401",),
                citation=(
                    "[reference] Defiance County GIS. The tax lot contains the county address point "
                    "for 12050 Ashwood Road."
                ),
            ),
            kind=FacilityKind.PAPER_MILL,
            # [verified] the fact sheet, printed p. 6: "First Quality Tissue is constructing a
            # paper mill in Defiance, OH." The fact sheet does not date the sentence; its public
            # notice date is 2025-10-27. Nothing held says the mill has started up, and the
            # permit's own conditions run from when "the discharge has commenced".
            status=FacilityLifecycle.CONSTRUCTION,
            operator="First Quality Tissue Midwest, LLC",
            operator_citation=(
                "Ohio EPA NPDES permit 2IA00004*AD (Application No. OH0151754), action date "
                "2025-12-01, p. 1: the permittee authorized to discharge from its wastewater "
                "treatment works at 12050 Ashwood Road, Defiance — data/extracted/oepa/defiance/"
                "edoc-3919577.npdes.yaml [verified]"
            ),
            # Pinned `off` because there is no IT load to derive a cooling-water demand from. It
            # is a statement about the MODEL's scope, not about the mill, so it travels as an
            # assumption; the SiteFacility validator requires `off` for a paper mill. The mill
            # does take cooling water (about 0.264 MGD of a 6.4 MGD expected intake, permit
            # p. 11), and that figure is read from the record, never from this archetype.
            cooling_model=CoolingModelType.OFF,
            cooling_model_source="assumption",
            cooling_model_citation=(
                "not a data-center facility: a paper mill has no IT-load-driven cooling-water "
                "demand to derive, so the data-center cooling model reports an explicit zero "
                "rather than a bracket. The mill's own intake and discharge are stated in its "
                "NPDES permit — see data/extracted/oepa/defiance/edoc-3919577.npdes.yaml"
            ),
            mill=PaperMill(
                classification="SIC 2621, Papermills",
                classification_citation=(
                    "Ohio EPA fact sheet for NPDES permit 2IA00004*AD (Public Notice No. 215699, "
                    '2025-10-27), printed p. 7: "The process operations at First Quality Tissue '
                    "are classified in the Standard Industrial Classification (SIC) category "
                    '2621, Papermills", regulated under 40 CFR 430 Subpart L; and p. 6: "First '
                    'Quality Tissue is constructing a paper mill in Defiance, OH" — '
                    "data/extracted/oepa/defiance/edoc-3919574.npdes.yaml [verified]"
                ),
                record_relpath="oepa/defiance/edoc-3919577.npdes.yaml",
                record_citation=(
                    "Ohio EPA NPDES permit 2IA00004*AD, Authorization to Discharge issued to First "
                    "Quality Tissue Midwest, LLC, action date 2025-12-01, effective 2026-01-01, "
                    "expires 2030-12-31, signed by the Director: discharge to the Maumee River at "
                    "River Mile 70.8 (p. 1), final effluent limits on a 4.8 MGD basis (pp. 2-3), a "
                    "cooling water intake structure designed to withdraw 8.3 MGD (p. 11) "
                    "[verified]"
                ),
                npdes_permits=("OH0151754",),
                npdes_citation=(
                    'Ohio EPA NPDES permit 2IA00004*AD, p. 1: "Application No: OH0151754" — the '
                    "same id EPA ECHO carries for the facility "
                    "(data/reference/echo/maumee-wwtp.all-npdes.yaml) [verified]"
                ),
            ),
        ),
        _treatment_works(
            "Defiance Water Pollution Control WWTP",
            "City of Defiance",
            "2PD00013*VD",
            "OH0024899",
            "oepa/defiance/2PD00013.npdes.yaml",
            point=ProjectPoint(
                latitude=41.28801,
                longitude=-84.31848,
                citation="[reference] EPA ECHO facility location for OH0024899, "
                "data/reference/echo/maumee-wwtp.potw.yaml.",
            ),
        ),
    ),
    serving_utility_territory_check="PUCO certified territory (cited)",
    serving_utility_citation=(  # [reference] not corpus
        "EIA-861 service-territory file (The Toledo Edison Co #18997, a FirstEnergy operating "
        "company; the largest IOU in Defiance County) + PUCO certified-territory; the City of "
        "Defiance electric-aggregation program rides Toledo Edison distribution"
    ),
    # grid (Toledo Edison is in PJM's ATSI / FirstEnergy zone — same non-AEP path as Toledo)
    lmp_usd_mwh=35.0,  # [inference] PJM ATSI-zone placeholder — verify via PJM Data Miner 2 (not the AEP value)
    lmp_citation=(
        "PJM ATSI zone (FirstEnergy / Toledo Edison) ~2024 annual average LMP ($/MWh) via PJM Data "
        "Miner 2 da_hrl_lmps; [inference] not the AEP-zone value used by the AEP OH sites — verify"
    ),
    # rsei
    county_name="Defiance County, OH",  # [verified]
)


# The municipal-utility / Tiffin-subbasin headwaters comparator: Bryan, OH (#380). The Bryan
# WWTP (NPDES OH0020532) discharges to Prairie Creek → Tiffin River → Maumee → Lake Erie at the
# far NW corner of the basin (HUC-8 04100006 Tiffin) — a small-tributary headwaters point like
# Van Wert, but in the Tiffin subbasin rather than the Auglaize. A *coming-soon* point. Its
# distinguishing feature is the GRID: Bryan is the network's **first municipal electric utility**
# (City of Bryan, EIA #2439; an American Municipal Power member, PJM) — not an IOU like every
# other registered site, so it exercises the grid connector's short-form (EIA-861S) path and the
# ownership-aware retail-regulator (municipal home rule, not PUCO). Geography is sourced + cited;
# the data-center dimension and facility-specific model inputs stay `[open]` until a site is found.
_BRYAN = SiteProfile(
    slug="bryan",
    basin="maumee",  # [verified] Prairie Creek → Tiffin River → Maumee → Lake Erie; HUC-8 04100006
    # config knobs
    nwis_sites=[
        "04185000",  # [verified] Tiffin River at Stryker OH (receiving Tiffin mainstem below Bryan; long record)
        "04184500",  # [verified] Bean Creek at Powers OH (the Tiffin's principal gaged headwaters tributary)
    ],
    nasa_power_lat=41.4748,  # [verified] Bryan city centroid (OSM admin boundary relation 182831; Census place 09064)
    nasa_power_lon=-84.5525,
    rsei_fips="39171",  # [verified] Williams County, OH
    econ_fips="39171",
    eia861_utility_number=2439,  # [verified] City of Bryan - (OH); MUNICIPAL, EIA-861S short-form filer (BA=PJM)
    # GIS — schema-driven (#237). Parcels (#410): Williams County, OH publishes NO county parcel
    # REST of its own (the bhamaps PAT MapServer that would host one has the same expired TLS cert
    # as Van Wert/Defiance, #421/#394), so — exactly like Findlay/Hancock — the substitute is the
    # OGRIP Ohio statewide parcels public view scoped to County='Williams'. NOTE: the ArcGIS org the
    # onboarding GIS-discovery pass flagged as a "wire-ready Williams County ArcGIS"
    # (services1.arcgis.com/D85sDZoJyameepNh) is Williams County, NORTH DAKOTA — a same-named-county
    # cross-state misidentification (situs cities Williston/Tioga/Grenora; owner Hess Tioga Gas
    # Plant). It is NOT wired here. Flood = the shared national NFHL; zoning stays [open].
    parcels_url=(  # [reference] OGRIP Ohio statewide parcels, scoped to County='Williams' (39171)
        "https://services2.arcgis.com/MlJ0G8iWUyC7jAmu/arcgis/rest/services/"
        "OhioStatewidePacels_full_view/FeatureServer/0"
    ),
    zoning_url="TODO",  # [open] pending a real City of Bryan / Williams Co OH zoning REST (none found)
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28)
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    gis_parcel=OHIO_STATEWIDE_PARCEL_SCHEMA.model_copy(
        # Williams' OGRIP LocalParcelID is the dashed NN-NNN-NN-NNN.NNN form (e.g. "062-350-02-013.001"),
        # not Hancock's dashless 12 digits — so id lookups are verbatim, with the dashed deed_id_regex.
        update={
            "reference_dir": "bryan-gis",
            "query_scope": "County='Williams'",
            "id_normalize": "verbatim",
            "deed_id_regex": r"\b\d{3}-\d{3}-\d{2}-\d{3}\.\d{3}\b",
        }
    ),
    gis_zoning=None,  # [open] no real City of Bryan/Williams OH zoning REST (the discovered one was ND)
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "bryan-gis"}),
    hydro_utm_epsg=32616,  # [verified] UTM 16N (Bryan ~84.55 degW; zone 16 spans 90-84 degW)
    # stormwater (the Atlas-14 corridor point = city centroid; cover scenario pending a site)
    design_lat=41.4748,  # [verified] city centroid = NOAA Atlas-14 point
    design_lon=-84.5525,
    corridor_name="Prairie Creek / Tiffin River corridor",  # [inference] the receiving-water reach
    dominant_hsg="C",  # [inference] Williams Co upper-Maumee/Tiffin till plain (Blount/Glynwood/Pewamo) → HSG C
    hsg_citation=(
        "Williams County, OH dominant hydrologic soil group C — upper-Maumee/Tiffin till-plain "
        "soils (Blount/Glynwood/Pewamo association; NRCS Soil Survey of Williams County), the "
        "till-plain headwaters rather than the lake-plain Black Swamp clays (HSG D) downstream; "
        "[inference] pending an SSURGO area-weighted confirmation (onboard SSURGO step needs a footprint)"
    ),
    pre_cover="TODO",  # [open] development land-cover scenario — pending an identified site
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={  # [reference] NOAA Atlas-14 Vol 2 (Ohio River Basin) PDS at 41.4748/-84.5525
        1: 2.07,
        2: 2.48,
        5: 3.10,
        10: 3.60,
        25: 4.30,
        50: 4.87,
        100: 5.48,
        200: 6.12,
        500: 7.04,
        1000: 7.78,
    },
    parcels_relpath="reference/bryan/parcel-assemblage.geojson",
    footprint_relpath="extracted/bryan/bosc-site-footprint.yaml",  # [open] pending an identified site
    # per-site onboard reach outputs (slug-scoped — never clobber the other sites)
    climatology_relpath="reference/hydrology/bryan/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/bryan/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/bryan/baseline.yaml",
    rsei_relpath="reference/rsei/bryan/inventory.yaml",
    consumer_energy_relpath="reference/eia/bryan/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/bryan/demand-pressure.yaml",
    grid_relpath="reference/eia/bryan/grid-profile.yaml",
    # [inference] the City of Bryan reach of Prairie Creek (#412): covers the Bryan-city industrial
    # cluster — NEW ERA OHIO (41.478/-84.559; now CLOSED, a legacy emitter), Titan Tire of Bryan
    # (41.467/-84.530; active), Hayes-Albion, Ohio Art, A-Stamp, Plastech — and excludes the
    # Montpelier/Edgerton/Stryker facilities on other drainages (Chase Brass 41.61, A Schulman
    # -84.43, Edgerton -84.75). A water-releasing RSEI facility inside the box is inferred to
    # discharge to Prairie Creek (tagged `assumption`). (lat_min, lat_max, lon_min, lon_max)
    toxic_corridor_bbox=(41.46, 41.49, -84.57, -84.52),
    # balance (per-WWTP receiving waters pending the site's NPDES fact sheets)
    plant_receiving={
        "bryan-wwtp": (
            "Pigeon Run at its confluence with Prairie Creek, River Mile 11.01",
            "Ohio EPA NPDES fact sheet bound in permit 2PD00018 (data/documents/oepa/bryan/"
            "2PD00018.pdf), printed p. 7 — outfall 2PD00018002 to Pigeon Run right before its "
            "confluence with Prairie Creek at RM 11.01, Ohio EPA river code 04-633, HUC "
            "04100006-04-03, Prairie Creek Warmwater Habitat; Table 11 (printed p. 31) annual "
            "7Q10 0.17 cfs / 1Q10 0.15 cfs / harmonic mean 1.28 cfs (USGS 04185000, 1990-2023), "
            "average design flow 3.1 MGD (4.7964 cfs) — 0.035:1 at the outfall. Structured read "
            "data/extracted/oepa/bryan/2PD00018.npdes.yaml (fact_sheet.stream_design_flows)",
        ),
    },  # [verified: OEPA 2PD00018 fact sheet] (#408)
    abstraction_gage="04185000",  # [inference] the Tiffin-at-Stryker mainstem gage (receiving reach below Bryan)
    # refill (the water-balance supply model is not yet designed for Bryan)
    supply_gage_primary="TODO",  # [open] refill supply gage — pending the site's water-balance model
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,  # [open] in-stream passby minimums — pending the model
    passby_secondary_cfs=0.0,
    # grid / facility (no identified data-center facility → grid backdrop only, no campus share)
    facilities=(
        _treatment_works(
            "City of Bryan Wastewater Treatment Plant",
            "City of Bryan",
            "2PD00018*RD",
            "OH0020532",
            "oepa/bryan/2PD00018.npdes.yaml",
            tax_ids=("063-210-02-034.000",),
        ),
    ),
    serving_utility_citation=(  # [reference] municipal home-rule electric (NOT PUCO rate-regulated)
        "EIA-861S Short Form (City of Bryan - OH, #2439; Municipal, BA=PJM, ~160 GWh sold 2024) — "
        "Bryan Municipal Utilities, a municipally-owned electric system and American Municipal "
        "Power (AMP) member; municipal home-rule retail, the network's first municipal/short-form "
        "utility. Wholesale power + PJM scheduling are through AMP, not an IOU holding company"
    ),
    # grid: Bryan municipal load is scheduled into PJM via AMP, but the City-of-Bryan load settles
    # in the PJM AEP zone — the live PJM Data Miner 2 pnode table lists CTYBRYAN ("City of Bryan",
    # LOAD pnodes 32411011/32411013) in zone AEP (#411, verified 2026-06-21). So Bryan's zonal LMP
    # IS the AEP zone (same pnode/fixture as the AEP OH sites), despite the AMP wholesale arrangement.
    lmp_usd_mwh=45.81,  # connector-sourced AEP-zone 2025 day-ahead annual mean (CTYBRYAN is in AEP)
    lmp_citation=(
        "PJM Data Miner 2 da_hrl_lmps, AEP zone (pnode 8445784), 2025 day-ahead annual mean "
        "$45.81/MWh (8760 h); connector-sourced 2026-06-21 (watermark lmp) — the City-of-Bryan load "
        "(CTYBRYAN) settles in the PJM AEP zone"
    ),
    lmp_pnode_id=8445784,
    lmp_pnode_name="AEP",
    # rsei
    county_name="Williams County, OH",  # [verified]
)


# The intra-tributary (same-river) comparator: Ottawa, OH (#381) — the **Village** of Ottawa,
# Putnam County, on the **Blanchard River**, the downstream sibling of Findlay (#237, also on the
# Blanchard). The Ottawa WWTP (NPDES OH0026921, 3.0 MGD) discharges to the Blanchard → Auglaize →
# Maumee → Lake Erie (HUC-8 04100008). Where most network points compare *across* tributaries,
# Findlay↔Ottawa is a comparison *along one river* — same receiving water, two points ~40 river-mi
# apart — a clean control on watershed identity. A *coming-soon* point; an Ohio AEP site (AEP Ohio /
# PJM AEP zone, the Ohio LSC applies), so the cross-state / non-AEP connector axes are not
# re-exercised. (Disambiguation: NOT Ottawa County / Port Clinton, and NOT the Ottawa River of Lima
# or Toledo.) Geography is sourced + cited; the data-center dimension and facility-specific model
# inputs stay `[open]` until a site is identified.
_OTTAWA = SiteProfile(
    slug="ottawa",
    basin="maumee",  # [verified] Blanchard R. → Auglaize → Maumee → Lake Erie; HUC-8 04100008 (Blanchard)
    # config knobs
    nwis_sites=[
        "04189260",  # [verified] Blanchard River at Ottawa OH (the WWTP receiving reach, at the village)
        "04189500",  # [verified] Blanchard River at Glandorf OH (the long-record Blanchard gage just downstream)
    ],
    nasa_power_lat=41.0192,  # [verified] Ottawa village centroid (OSM admin boundary relation 182178; Putnam Co)
    nasa_power_lon=-84.0472,
    rsei_fips="39137",  # [verified] Putnam County, OH
    econ_fips="39137",
    eia861_utility_number=14006,  # [reference] Ohio Power Co (AEP Ohio) — the IOU serving the incorporated village
    # GIS — schema-driven (#237): parcels = Putnam County's self-hosted ArcGIS (#420); flood = the
    # shared national NFHL; zoning is a searched negative — the Village publishes none (see below).
    parcels_url=(  # [verified] Putnam County GIS — Parcels layer 0 (auditor CAMA + geometry)
        "https://putnamcountygis.com/arcgis/rest/services/Parcels/Parcels/MapServer/0"
    ),
    # [open] SEARCHED AND NEGATIVE, not undiscovered (#1420, 2026-07-31). The Village publishes
    # NO zoning GIS of any kind: its ordinances are text-only on American Legal
    # (codelibrary.amlegal.com/codes/ottawa/latest/ottawa_oh/), its own site offers no mapping
    # application, and an ArcGIS Online org search for Putnam/Ottawa zoning returns four items,
    # none of them zoning (an Indiana DNR flood layer, a county drainage web map, and two ODNR
    # download links). The county's own ArcGIS server publishes only Parcels, Sections and an
    # Ottawa water-utility folder. Its /services/Zoning path answers `499 Token Required`, but so
    # does a folder name that certainly does not exist — 499 is this server's generic reply to any
    # unlisted path, so it is NOT evidence a secured zoning service exists. The posture is also
    # IN FLUX and dated: the Village issued a Request for Proposals for "Zoning, Development, and
    # Related Regulatory Code Modernization Services" on 2026-06-23 (questions due 2026-07-14,
    # proposals due 2026-08-04 16:00; ottawaohio.us/DocumentCenter/View/3308), so the code itself
    # is under active procurement to be rewritten. Re-check after that award, not before.
    zoning_url="TODO",
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28)
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    gis_parcel=PUTNAM_PARCEL_SCHEMA,  # [verified] Putnam County Parcels (owner + CAMA values; #420)
    gis_zoning=None,  # [open] no Village of Ottawa zoning layer exists to wire — see zoning_url
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "ottawa-gis"}),
    hydro_utm_epsg=32616,  # [verified] UTM 16N (Ottawa ~84.05 degW; zone 16 spans 90-84 degW)
    # stormwater (the Atlas-14 corridor point = village centroid; cover scenario from the campus)
    design_lat=41.0192,  # [verified] village centroid = NOAA Atlas-14 point
    design_lon=-84.0472,
    corridor_name="Lower Blanchard River corridor",  # [inference] the receiving-water reach below Findlay
    # [verified] SSURGO over the committed campus assemblage (#1420) — and it CORRECTS the prior
    # [inference] D by one notch. The geology the inference reasoned from is right (Great Black
    # Swamp lake plain) but the series it named are not the ones under this ground, and NRCS rates
    # the ones that are as the DUAL group C/D, not flat D. Recorded verbatim per WS-20/#1620 so
    # pre_/post_drainage_condition resolve it rather than the profile pre-collapsing a letter.
    dominant_hsg="C/D",
    hsg_citation=(
        "Former Philips/Sylvania CRT campus, 700-804 N Pratt St — SSURGO dominant hydrologic soil "
        "group C/D at 22 of the 23 RATED grid points over "
        "data/reference/ottawa/parcel-assemblage.geojson "
        "(watermark.hydrology.connectors.ssurgo.dominant_hsg, grid_n=8, read 2026-07-31): Toledo "
        "silty clay loam (10 points) + Fulton silty clay loam 2-6% (7) and 0-2% (5); the lone C "
        "point is Lucas silty clay loam 6-12%, moderately eroded. The same answer comes back "
        "unanimously on two coarser grids — the onboard default grid_n=6 (14 of 14 rated points) "
        "and grid_n=4 (5 of 5). Great Black Swamp lake-plain soils, as the prior "
        "[inference] read them — but Toledo/Fulton, not the Hoytville/Latty/Paulding it named, and "
        "NRCS rates these C/D: C where drainage is installed and maintained, D in the natural "
        "undrained condition. CAVEAT, and it is the point of the site: 36 of the 59 grid points "
        "(61%) return NO rated component because they map to URBAN LAND — the built-over plant. "
        "So this group describes the campus's unbuilt remainder, and a runoff model driven by it "
        "is modelling the soil under a site that is already largely impervious. CORROBORATED "
        "independently by the county's own per-parcel soil split (Land_Features/LandUseParcels, "
        "by area): Urban land 57.7% of 38.257 ac, then Toledo/Fulton/Lucas — the same map units, "
        "and 700 N Pratt alone is 91.4% Urban land. "
        "See data/extracted/ottawa/bosc-site-footprint.yaml (dominant_hsg)."
    ),
    # [verified] The pre-development cover here is DEVELOPED, not farmland — this is a brownfield,
    # not a greenfield, and two independent sources say so: the auditor's use code is 350
    # (industrial/manufacturing) with standing building value on both parcels, and SSURGO maps 61%
    # of the campus as Urban land. That makes pre_cover == post_cover, and the equality is the
    # FINDING, not an unfilled knob: redeveloping this campus adds no new impervious area at
    # screening grade, unlike every greenfield site in the network. The measured impervious
    # FRACTION is still [open] — no site plan, Rule-5 SWPPP or floor area is in the corpus (#1421)
    # — so these stay screening-grade NLCD proxies (24 high-intensity / 21 developed open space).
    pre_cover="developed_campus",
    post_cover="developed_campus",
    developed_pervious_cover="open_space",
    noaa_fallback_24h_depth_in={  # [reference] NOAA Atlas-14 Vol 2 (Ohio River Basin) PDS at 41.0192/-84.0472
        1: 2.07,
        2: 2.48,
        5: 3.05,
        10: 3.52,
        25: 4.19,
        50: 4.74,
        100: 5.31,
        200: 5.91,
        500: 6.75,
        1000: 7.44,
    },
    # [verified] committed #1420 — the two contiguous parcels the former Sylvania/GTE/Philips
    # Display Components CRT campus was subdivided into and sold as in 2006 (38.234 ac CAMA /
    # 38.293 ac planar) + the footprint record derived from them. This is the site's anchor PLACE,
    # a FORMER industrial works — NOT a data-center campus (facilities=() below is not an omission).
    parcels_relpath="reference/ottawa/parcel-assemblage.geojson",
    footprint_relpath="extracted/ottawa/bosc-site-footprint.yaml",
    # per-site onboard reach outputs (slug-scoped — never clobber the other sites)
    climatology_relpath="reference/hydrology/ottawa/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/ottawa/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/ottawa/baseline.yaml",
    rsei_relpath="reference/rsei/ottawa/inventory.yaml",
    consumer_energy_relpath="reference/eia/ottawa/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/ottawa/demand-pressure.yaml",
    grid_relpath="reference/eia/ottawa/grid-profile.yaml",
    # toxics (no identified industrial corridor yet)
    toxic_corridor_bbox=(
        0.0,
        0.0,
        0.0,
        0.0,
    ),  # [open] pending an identified corridor on the Blanchard
    # balance — the Ottawa WWTP fact sheet is now committed (#1422, closing the #415 pull).
    # Findlay↔Ottawa intra-tributary comparison (#417): the Ottawa WWTP (OH0026921, 3.0 MGD →
    # 4.64 cfs) screens TIGHT against the shared derived Blanchard 7Q10 (8.67 cfs, USGS 04189000;
    # low-flow-7q10.derived.yaml, #414) at 0.54x, and TIGHT again at 0.60x against Ohio EPA's own
    # 7.78 cfs — the band does not turn on the choice here, unlike at Findlay. Its upstream sibling
    # screens VIOLATION on either basis. The outfalls are 34.32 river miles apart (RM 56.42 vs
    # RM 22.1), now cited to both fact sheets rather than estimated. See the committed artifact
    # data/reference/network/findlay-ottawa-comparison.yaml, whose `regulatory_denominators` block
    # carries the derived and regulatory values side by side and prefers neither.
    plant_receiving={
        "ottawa-wwtp": (
            "Blanchard River at River Mile 22.1",
            "Ohio EPA NPDES fact sheet 2PD00028*PD (data/documents/oepa/ottawa/2PD00028.fs.pdf), "
            "p. 6 — outfall 2PD00028001, HUC 04100008-06-02, Ohio EPA river code 04-160; Table 12 "
            "(p. 28) annual 7Q10 7.78 cfs / 1Q10 5.42 cfs / 90Q10 21.66 cfs / harmonic mean "
            "55.13 cfs (USGS gauge 04189500 at Glandorf, 1921-1951, drainage-adjusted), design "
            "flow 4.6417 cfs, acute dilution ratio 2.2 (p. 11) — "
            "data/extracted/oepa/ottawa/2PD00028.fs.npdes.yaml",
        ),
    },  # [verified: OEPA 2PD00028*PD fact sheet]. Key is the future watch-item id (#829) — Ottawa
    # has no committed watch-items.geojson yet, so the routed balance does not read this entry; it
    # is the cited datum of record until that file lands, and the two must match then.
    abstraction_gage="04189260",  # [inference] the Blanchard-at-Ottawa receiving-reach gage
    # refill (the water-balance supply model is not yet designed for Ottawa)
    supply_gage_primary="TODO",  # [open] refill supply gage — pending the site's water-balance model
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,  # [open] in-stream passby minimums — pending the model
    passby_secondary_cfs=0.0,
    # grid / facility (no identified data-center facility → grid backdrop only, no campus share)
    # [verified] SWEPT AND NEGATIVE, not unfilled (#1423, 2026-07-31). This empty tuple is a
    # FINDING with a register behind it — data/extracted/ottawa/data-centers.md — not a knob nobody
    # got to. Six record systems were queried record-by-record: PJM's public planning queue (9,263
    # projects; 9 in Putnam, ALL generation, all wind/solar, nothing above 138 kV — and note the
    # queue carries no load-interconnection project type at all, so it corroborates without being
    # dispositive, and its SubmittedDate frontier is 2025-06-03); the ODJFS WARN lists for 2024,
    # 2025 and 2026 (241 notices, ONE Putnam hit and it is a CLOSURE — RK Industries, 725 N Locust
    # St, 80 jobs, ceasing 2024-07-14, notice 007-24-042); EPA ECHO ICIS-Air (33 county facilities,
    # 3 majors, ZERO NAICS 518210, no genset bank); ECHO CWA (48 permits, 14 active construction
    # NOIs, every one a road/utility/municipal job); RSEI v234 (14 TRI reporters, no 518210); and
    # BLS QCEW 2023 (Information LQ 0.21 on 50 jobs vs Manufacturing LQ 3.72). The county's own
    # SB 52 blanket restriction (Sept 2023) capped its pipeline at two grandfathered solar projects,
    # and the sharper fact is that one of them — Blue Harvest, 49.9 MW, in service 2023-11-22 —
    # sells its output to AMAZON/AWS: Putnam exports to the build-out it does not host. Do NOT
    # scaffold a facility here to light up the readiness domain; the lock is the answer. ⚠️
    # Disambiguation: Putnam County, WEST VIRGINIA has a live multibillion-dollar Google campus
    # (~1,700 ac at Buffalo, announced March 2026) and owns the obvious search terms — it is not
    # this county. One check stays [open]: the paywalled Toledo Blade article of 2025-12-13.
    facilities=(
        _treatment_works(
            "Ottawa Wastewater Treatment Plant",
            "Village of Ottawa",
            "2PD00028*PD",
            "OH0026921",
            "oepa/ottawa/2PD00028.npdes.yaml",
            tax_ids=("321061100000", "321061400000", "321071400000"),
            parcels="reference/ottawa/treatment-parcels.geojson",
        ),
    ),
    serving_utility_territory_check="PUCO certified territory (cited)",
    serving_utility_citation=(  # [reference] not corpus
        "EIA-861 service-territory file (Ohio Power Co #14006) + PUCO certified-territory: AEP Ohio "
        "serves the incorporated Village of Ottawa; rural Putnam County is served by cooperatives "
        "(Paulding-Putnam, Midwest, Hancock-Wood, Tricounty) — the village seat is AEP Ohio"
    ),
    # grid (same PJM AEP zone as Lima/Findlay/Van Wert — Ohio Power Co; Findlay is the Blanchard sibling)
    lmp_usd_mwh=45.81,  # connector-sourced AEP-zone 2025 day-ahead annual mean (same zone as Lima)
    lmp_citation=(
        "PJM Data Miner 2 da_hrl_lmps, AEP zone (pnode 8445784), 2025 day-ahead annual mean "
        "$45.81/MWh (8760 h); connector-sourced 2026-06-21 (watermark lmp) — same AEP zone as Lima/Findlay"
    ),
    lmp_pnode_id=8445784,
    lmp_pnode_name="AEP",
    # OEPA permit registry — what `watermark oepa discover` annotates as "known" (#844).
    npdes_permits=["2PD00028"],  # Village of Ottawa WWTP / application OH0026921
    # Corpus scope (#762/#780/#1505/#1405). Ottawa's worked record spans two collections: its own
    # `ottawa/` tree (the standing water watch and the drinking-water instruments — the SDWA half
    # of this site's story) and the site-scoped OEPA sub-collection `oepa/ottawa/` holding the
    # 2PD00028 instrument set (the CWA half). Both are eponymous, so `_eponymous_prefixes` grants
    # them and subtracts them from Lima's reference-build scope with no entry here.
    # rsei
    county_name="Putnam County, OH",  # [verified]
)


# The network's FIRST Miami-basin site (the second basin branch) and the flagship of the
# Wright-Patterson / Mad River corridor expansion. Urbana sits on the **Mad River** in
# Champaign County — the clean headwaters of the **Mad River buried-valley aquifer** (glacial
# outwash sand & gravel; a US-EPA sole-source aquifer that supplies the Springfield/Dayton/
# Wright-Patterson AFB corridor downstream). That geology is the deliberate CONTRAST with the
# Maumee lake-plain sites: a groundwater-dominated, highly permeable HSG A/B valley fill, the
# inverse of the poorly-drained Black Swamp clays (HSG D). Sink is the Ohio River, not Lake
# Erie, and there is no Maumee-style basin TMDL — a genuinely different mix of influences.
# Registered for onboarding (#440); most fields are [open] research targets filled by
# `watermark onboard urbana --research` — only the verified geography/gages are set here.
# IT load is undisclosed → a floor-area SCREENING bracket off the disclosed 460k sq ft
# (watermark.facility.screening, the single home for the 75-250 W/sq ft band — #1641 D2).
_URBANA_LOAD = floor_area_screen(460_000)
_URBANA = SiteProfile(
    slug="urbana",
    basin="great-miami",  # [verified] Mad River → Great Miami River → Ohio River (HUC-8 05080001)
    nwis_sites=[
        "03267000",  # [verified] Mad River near Urbana OH (the at-site supply/abstraction reach)
        "03267900",  # [verified] Mad River at St Paris Pike at Eagle City OH (downstream of Urbana)
    ],
    nasa_power_lat=40.1084,  # [verified] Urbana city centroid (Census place 3979002)
    nasa_power_lon=-83.7524,
    rsei_fips="39021",  # [verified] Champaign County, OH
    econ_fips="39021",
    eia861_utility_number=4922,  # Dayton Power & Light (AES Ohio) — EIA-861 2024 Service_Territory, Champaign Co [verified]
    parcels_url=(  # [verified] Champaign County Engineer (CCEO) AGOL — parcel_joined layer 0 (owner CAMA)
        "https://services5.arcgis.com/HBIN2hfRscrws7eM/arcgis/rest/services/"
        "parcel_joined/FeatureServer/0"
    ),
    zoning_url="TODO",  # [open] no public per-parcel City of Urbana / Champaign Co OH zoning REST found
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28)
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    hydro_utm_epsg=32617,  # [verified] UTM 17N (Urbana ~83.75 degW; zone 17 spans 84-78 degW)
    gis_parcel=CHAMPAIGN_PARCEL_SCHEMA,  # [verified] CCEO parcel_joined — owner + CAMA values (#797)
    gis_zoning=None,  # [open] pending City of Urbana zoning-layer discovery
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "urbana-gis"}),
    design_lat=40.1084,  # [verified] city centroid = NOAA Atlas-14 point
    design_lon=-83.7524,
    corridor_name="Mad River buried-valley corridor",  # [inference] the Mad River valley reach at Urbana
    dominant_hsg="C",  # [verified] SSURGO area-weighted survey over the committed site assemblage (was [inference] B)
    hsg_citation=(
        "[verified] USDA NRCS SSURGO via Soil Data Access, 30-point grid sample over the committed "
        "Urbana Technology Hub assemblage (reference/urbana/parcel-assemblage.geojson; "
        "watermark.hydrology.connectors.ssurgo.dominant_hsg, grid_n=8, 2026-07-08): C 47% + C/D 33% "
        "+ B 20% -> drained-basis HSG C. This CORRECTS the prior [inference] of HSG B: the deep Mad "
        "River buried-valley aquifer (glacial outwash sand & gravel, a US-EPA sole-source aquifer "
        "feeding the Springfield/Dayton/Wright-Patterson AFB corridor) is well-drained, but the "
        "SURFACE till/lacustrine soils governing the runoff CN across this specific site are "
        "dominantly the C/C-D units (consistent with the Vance Brands 401 approved-JD soil list). "
        "See data/extracted/urbana/bosc-site-footprint.yaml (dominant_hsg)."
    ),
    pre_cover="TODO",  # [open] development land-cover scenario — pending an identified site
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},  # [open] pending the NOAA Atlas-14 pull (onboard corridor-DDF step)
    # corpus scope (#762): Urbana's committed corpus doesn't live under a `urbana/` collection —
    # it's the Highland55 land-assembly permit bundle (permits/highland55, the Thor §401 WQC /
    # Corps JD instruments, PR #803) and the City-of-Urbana OEPA/NPDES record (oepa/urbana). Scope
    # to those two prefixes plus the slug so the bundle's documents/timeline feeds carry Urbana's
    # actual record (flips the `record` readiness domain live) — never Lima's Allen-County tree.
    # `legal/thor-v-urbana` joins them (#1724): the filed federal complaint (S.D. Ohio
    # 3:26-cv-00196) is the legal spine of THIS site's dispute and the source of its
    # `litigation-thor-v-urbana.yaml` read, but it sat outside every peer prefix — so Lima's
    # whole-tree-minus-peers scope swallowed it and Urbana's own document catalog didn't carry
    # the instrument its record cites. Naming it here moves it in both directions at once
    # (#1505), because Lima's exclusion set IS the union of the peers' scopes.
    # `urbana` and `oepa/urbana` are eponymous and derived (#1405); only the two project-/case-named
    # collections need naming here.
    corpus_relpaths=("permits/highland55", "legal/thor-v-urbana"),
    parcels_relpath="reference/urbana/parcel-assemblage.geojson",  # [verified] 4 parcels / 3 Thor SPEs / ~230 ac (#1326)
    footprint_relpath="extracted/urbana/bosc-site-footprint.yaml",  # [verified] recorded ownership assemblage (#1326)
    climatology_relpath="reference/hydrology/urbana/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/urbana/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/urbana/baseline.yaml",
    rsei_relpath="reference/rsei/urbana/inventory.yaml",
    consumer_energy_relpath="reference/eia/urbana/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/urbana/demand-pressure.yaml",
    grid_relpath="reference/eia/urbana/grid-profile.yaml",
    toxic_corridor_bbox=(
        0.0,
        0.0,
        0.0,
        0.0,
    ),  # [open] pending an identified corridor on the Mad River
    plant_receiving={
        "urbana-wpcf": (
            "Mad River",
            # NPDES OH0027880 / Ohio EPA 1PD00011 (City of Urbana WPCF); outfall 001 at
            # 40.095278 -83.797222 (0.38 mi south SR 36); design flow 4.5 MGD; avg ~1.6 MGD.
            # Source: permit renewal application eDoc 3832476 (filed 2025-05-29) [verified].
            "NPDES OH0027880/1PD00011 (City of Urbana WPCF); outfall 001 → Mad River; "
            "design flow 4.5 MGD [verified — permit renewal app eDoc 3832476]",
        ),
    },
    # Source-water / abstraction screen (#441 self-research). RE-SCOPED (#1330): these fields are a
    # REACH-LEVEL screen — valid for the Mad River sole-source buried-valley aquifer generally, and
    # for any future high-water abstractor — but they are NOT the binding constraint for the disclosed
    # Urbana Technology Hub facility, which uses CLOSED-LOOP cooling (water "comparable to a standard
    # office building", see facility.cooling_model below). For THAT facility the binding constraint is
    # grid/power (end-user-funded transmission upgrades, AES Ohio / PJM DAY) + land use, not consumptive
    # cooling draw. Retained, not deleted — the abstraction thesis still holds for the aquifer at large.
    abstraction_gage="03267000",  # [verified] Mad River near Urbana OH
    supply_gage_primary="03267000",  # [verified] Mad River near Urbana
    supply_gage_secondary="03267900",  # [verified] Mad River at Eagle City (downstream)
    # [verified] Regulatory annual 7Q10 = 35 cfs at USGS 03267000 (Mad River near Urbana),
    # from the Ohio EPA NPDES fact sheet for permit 1PD00011 (OH0027880) — Stream Flows table,
    # source "USGS gage 03267000, 1997 flow document". This is the design low flow OEPA uses
    # for the Mad River wasteload allocation; it supersedes the earlier [derived] LP3 value
    # (53.67 cfs, 1980-2024). The 2025-cycle renewal (app eDoc 3832476, filed 2025-05-29) had
    # still not issued as of the 2026-08-06 re-check (#1355), on three checks — OEPA doc library
    # still serves the 2020 issuance byte-identical, ECHO (ICIS-NPDES extract 2026-07-31) reports
    # the permit "Expired", and eDoc carries no Permit doc under 1PD00011 after the 2025-09-19
    # application package — so the permit remains in administrative continuance past its
    # 2025-11-30 expiry and the 2020 fact sheet (corpus: oepa/urbana/1PD00011.fs.pdf) is the
    # effective instrument. Re-verify this passby if/when the renewal issues and its fact sheet
    # revises the 7Q10.
    passby_primary_cfs=35.0,
    passby_secondary_cfs=0.0,  # [open]
    # facility CONFIRMED (#1327) — the "Urbana Technology Hub" data-center campus, corner of
    # SR-55 & US-68, disclosed at the Feb-2026 City of Urbana meeting + the Feb-2026 site-plan
    # application (developer Thor Equities via Form8tion / Urbana Owner I LLC + Highland55
    # Investments LLC). This RESOLVES the corpus's central [open] "is Highland55 a data center?"
    # question. This is a SITE-PLAN-grounded facility, not an air-permit one: the disclosed
    # non-power attributes (type / 460k sqft / ~$1B / closed-loop cooling / AES Ohio serving)
    # are populated, but the MW load is NOT disclosed — it is a floor-area SCREENING bracket
    # ([inference], see it_load_citation), never presented as a disclosure. The disclosed
    # interconnection/air-permit MW stays [open] (a tracked #1263 sub-lead: PJM queue position,
    # air permit). See data/extracted/urbana/datacenter-facility.md.
    facilities=(
        SiteFacility(
            name="Urbana Technology Hub",
            hb176=HB176Assessment(
                as_of="2027-01-02",
                incentive=(
                    "Urbana designated a reinvestment area without awarding this project an "
                    "exemption. Section 8 of the settlement text says Thor will not seek one for "
                    "these parcels."
                ),
                outstanding=(
                    "Verify execution and the separate community betterment agreement. Section 7 "
                    "ties payments to permits and occupancy. Test any binding obligation under "
                    "the ordinary rule rather than counting it as homeowner relief."
                ),
                geography=(
                    "Compare the settlement's parcel list with the annexation record and the city "
                    "boundary. Use the actual site even where the reinvestment district excludes "
                    "land."
                ),
                environment=(
                    "Section 7.3 calls for an independent environmental study before the first "
                    "building permit. Compare its Cedar Bog baseline with subsequent pumping, "
                    "deliveries and returns."
                ),
                analysis_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/research/ohio-hb176-2027-01-02/findings.md#urbana-technology-hub"
                ),
                records_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/extracted/urbana/data-centers.md"
                ),
            ),
            infrastructure=CampusInfrastructure(
                instrument="permit",
                party="Urbana Owner I LLC",
                metric="Authorized wetland fill",
                quantity=0.07,
                unit="acres",
                citation="Ohio EPA 251995W, pp. 1-2 (January 8, 2026)",
                source_url="https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=3963850",
                scope="Mixed development including an electrical substation. This authorization covers wetland fill only. The separate mitigation purchase was 0.2 acre.",
            ),
            project_points=(
                ProjectPoint(
                    latitude=40.0887,
                    longitude=-83.7611,
                    citation="[verified] Ohio EPA · Brand I development, wetland authorization 251995W, p. 1, document 3963850",
                ),
            ),
            map_boundary=FacilityBoundary(
                basis="holding",
                identifiers=(
                    "K48-25-11-01-30-001-00",
                    "K48-25-11-01-30-005-00",
                    "K48-25-11-01-30-006-00",
                    "K48-25-11-01-32-005-00",
                ),
                citation="[reference] Champaign County Auditor · Urbana Owner I, Urbana Owner II and Highland55 Investments",
            ),
            status=FacilityLifecycle.CONFIRMED,  # disclosed Feb 2026; MW load still [open] (#1327/#1353)
            operator="Thor Equities Group (developer of record)",
            operator_citation=(
                "[reference] Disclosed at the Feb-2026 City of Urbana meeting + site-plan application "
                "(Urbana Daily Citizen 2026-02-18; DataCenterDynamics) — Thor Equities' 460,000 sq ft "
                "Urbana Technology Hub campus."
            ),
            # end_use left [open] — a Thor-developed campus whose ultimate tenant/workload is undisclosed
            # (the naming site-plan/permit instrument was not reachable to ingest, #1263).
            it_load_mw=_URBANA_LOAD.central,  # [inference] SCREENING central (MW-midpoint); see it_load_citation
            it_load_low_mw=_URBANA_LOAD.low,  # 460k sqft x 75 W/sqft whole-building IT density (low)
            it_load_high_mw=_URBANA_LOAD.high,  # 460k sqft x 250 W/sqft whole-building IT density (high)
            it_load_source=ItLoadGrounding.SCREENING,
            it_load_citation=(
                "[inference] SCREENING bracket — NOT a disclosure; the disclosed interconnection/"
                "air-permit MW is [open] (#1263 sub-lead: PJM queue position / air permit). Derived "
                "from the disclosed 460,000 sq ft gross floor area (City-hosted Project Overview: Urbana "
                "Technology Hub, p. 3, single-story footprint) x a whole-building IT power-density band of 75-250 W/sq ft "
                "(stated screening assumption): ~34.5 MW low, ~74.8 MW central (MW-midpoint), 115 MW "
                "high (watermark.facility.screening — #1641 D2). The "
                "single-story ~40 ft form factor + the disclosed CLOSED-LOOP DRY cooling ('water use "
                "comparable to a standard office building') argue against the max-density liquid-AI "
                "archetype, so the band is bounded well below GB200-class rack densities. Replace with "
                "the disclosed load when a PJM interconnection application or an air permit surfaces it. "
                "RETAINED after a search for a naming instrument (#1353, 2026-07-10; PJM half corrected "
                "2026-12-26): PJM need Dayton-2025-006 asks for 150 MW by 10/2026 and 300 MW by 6/2030 "
                "near AES Ohio's Urbana Substation. NV5's 150 MW proposal (Nov 3 2026 council "
                "packet, p. 140) leaves the power basis unspecified. The PJM request probably "
                "relates to this campus [inference], but it names "
                "no customer and is a total grid request, so it is not adopted here (lead URB-PJM-NEED). "
                "The only Champaign generation "
                "queue item is Woodstock Solar AE2-342 (40 MW, withdrawn); and US-EPA ECHO ICIS-AIR shows no "
                "campus air permit at the SR-55/US-68 site (7 pre-existing Urbana sources only). No MW "
                "was disclosed at the Feb-2026 city meeting; no figure fabricated. NB: the 100 MW->1.3 GW "
                "AES Ohio figure is ADAMS COUNTY (Stuart substation) and the ~500 MW figure is Thor's "
                "VAN WERT campus — neither is Urbana. Full record: "
                "data/extracted/urbana/facility-power-instrument-search.md."
            ),
            # No disclosed gensets or air permit (site-plan-grounded) → genset/backup basis and the
            # air-dispatch fleet model are absent; genset_count/genset_mw/air_permit_citation stay None.
            # Confirmed still None by the #1353 negative air-permit search (ECHO ICIS-AIR, 2026-07-10).
            facility_type="data-center campus (Urbana Technology Hub)",  # [reference]
            gross_floor_area_sqft=460_000,  # [reference] disclosed site plan — 460k sqft, single-story, ~40 ft
            disclosed_investment_usd=1_000_000_000,  # [reference] ~$1B disclosed investment
            disclosure_citation=(
                "[verified] Ohio EPA authorization 251995W (3963850, pp. 1-2) covers wetland "
                "fill for mixed development. CEC Figure 2 (3962107) labels the substation and "
                "detention basin. The industrial building's tenant and MW remain open. "
                "[verified] NV5 described a 150 MW proposal to Thor (Urbana council packet, "
                "Nov 3 2026, Exhibit C, PDF p. 140). The proposal leaves the IT share and "
                "phase unspecified. Thor withdrew the settlement offer on Nov 17. "
                "[reference] Disclosed at the Feb-2026 City of Urbana meeting + the Feb-2026 site-plan "
                "application; Urbana Daily Citizen 'Data center plans revealed at city meeting' "
                "(2026-02-18); DataCenterDynamics 'Thor Equities ... 460,000 sq ft data center campus "
                "near Urbana'. End-use [reference] (public disclosure), not yet [verified] — the naming "
                "site-plan/permit instrument was not reachable to ingest from this build env (#1263)."
            ),
            # Cooling archetype (#1054): CLOSED_LOOP_DRY — the key water-thesis finding. The developer
            # disclosed closed-loop cooling with 'water use comparable to a standard office building',
            # which undercuts the Mad River water-abstraction thesis. [reference], not a document extraction.
            cooling_model=CoolingModelType.CLOSED_LOOP_DRY,
            cooling_model_source="reference",
            cooling_model_citation=(
                "[reference] The Urbana project describes air heat rejection without towers, "
                "evaporation or geothermal cooling (urbanaohiodatacenter.com/sustainability, "
                "Dec 31 2026). The final equipment schedule remains [open]. "
                "Closed-loop cooling disclosed at the Feb-2026 City of Urbana meeting — "
                "developer stated water use 'comparable to a standard office building' (Urbana Daily "
                "Citizen 2026-02-18). Undercuts the buried-valley water-abstraction thesis. Not a "
                "document extraction; refine to [verified] on an ingested mechanical/plumbing permit. "
                "B4 (#1684) reviewed it against the record and the pin is KEPT unchanged, because "
                "neither instrument the reconciliation harness reads can reach this campus: the "
                "City's own Pre-Annexation Agreement (Ord. 4612-24) obliges it to 'provide water and "
                "sewer', so the campus buys City water (invisible to the Ohio DNR withdrawal "
                "registry — it is absent from all 31 Champaign County registrations) and discharges "
                "to the City WPCF's sewer (no NPDES outfall, so no DMR). Outcome route_blind, NOT "
                "'confirmed dry'. The claim also states no figure at all, and its two readings are "
                "three orders of magnitude apart: an evaporative read at this facility's own "
                "screening IT-load bracket implies 0.49-1.64 MGD against the City's entire reported "
                "1.76 MGD municipal withdrawal (2024). See "
                "data/reference/oepa/cooling-reconciliation.yaml + "
                "data/extracted/urbana/cooling-water-account.md."
            ),
        ),
        _treatment_works(
            "City of Urbana Water Reclamation Facility",
            "City of Urbana",
            "1PD00011*PD",
            "OH0027880",
            "oepa/urbana/1PD00011.npdes.yaml",
            point=ProjectPoint(
                latitude=40.10405,
                longitude=-83.78147,
                citation="[reference] EPA ECHO facility location for OH0027880, "
                "data/reference/echo/great-miami-wwtp.potw.yaml.",
            ),
        ),
    ),
    serving_utility_citation="EIA-861 2024 Service_Territory: Dayton Power & Light Co (AES Ohio, #4922) is the IOU serving Champaign County, OH — the Urbana LSE (no municipal electric). [verified]",
    lmp_usd_mwh=46.42,  # connector-sourced DAY-zone 2025 day-ahead annual mean [verified]
    lmp_citation=(
        "PJM Data Miner 2 da_hrl_lmps, DAY zone (pnode 34508503), 2025 day-ahead annual mean "
        "$46.42/MWh (8760 h); connector-sourced 2026-07-01 (watermark lmp) — AES Ohio (DP&L) "
        "territory, Champaign County, OH [verified]"
    ),
    lmp_pnode_id=34508503,  # [verified] PJM DAY zone (AES Ohio / Dayton Power & Light)
    lmp_pnode_name="DAY",
    county_name="Champaign County, OH",  # [verified]
)


# The network's SECOND Miami-basin site (onboarding #452 under epic #451) and the MID-CORRIDOR
# node of the Mad River line: Springfield sits ~20 mi downstream of Urbana and ~25 mi upstream
# of Dayton / Wright-Patterson AFB, on the same **Mad River buried-valley sole-source aquifer**
# (US-EPA designated) — the Springfield municipal well field is the textbook draw on that
# outwash sand & gravel. What distinguishes Springfield from headwater Urbana is a SECOND
# supply water: **Buck Creek**, regulated by USACE **C.J. Brown Reservoir** (a flood-control +
# water-supply impoundment NE of the city), joining the Mad River at Springfield — a managed,
# two-source hydrology versus Urbana's single free-flowing reach. The data-center dimension
# (the thread the Springfield epic #451 tracks) is the 5C Data Centers / Vultr build at
# PrimeOhio (601 Benjamin Drive) plus a separate Crusoe build (discovered #454, 2026-06-22) —
# the Roshel / International Motors "Springfield APA" (2026-03-30) is an armored-vehicle plant
# Asset Purchase Agreement (manufacturing, NOT a data center) and is scoped out of the graph
# (#453). All such fields stay [open] research targets filled by `watermark onboard springfield`.
_SPRINGFIELD = SiteProfile(
    slug="springfield",
    basin="great-miami",  # [verified] Mad River → Great Miami River → Ohio River (HUC-8 05080001)
    nwis_sites=[
        "03269500",  # [verified] Mad River near Springfield OH (the at-site supply/abstraction reach)
        "03267900",  # [verified] Mad River at St Paris Pike at Eagle City OH (upstream, Urbana→Springfield)
        "03268100",  # [verified] Buck Creek bl CJ Brown Reservoir nr Springfield OH (the second supply water)
    ],
    nasa_power_lat=39.9242,  # [verified] Springfield, OH city centroid (39deg55'27"N 83deg48'32"W)
    nasa_power_lon=-83.8089,
    # [derived] AERMET stations — owed since the facility carries a genset fleet (final FEPTIO
    # P0137676, #1414). Nearest to the facility anchor with a full 2023 record, per
    # data/reference/air/springfield/met-stations.yaml: Wright-Patterson AFB (KFFO, 28.7 km — a
    # nearer station, 724295-63888 at 12.4 km, was passed over for 2023 recovery of 79.9%, below
    # AERMET's per-quarter floor) + the Wilmington, OH radiosonde (55.1 km). Representativeness is
    # [open].
    air_surface_station="745700-13840",
    air_upperair_station="USM00072426",
    rsei_fips="39023",  # [verified] Clark County, OH
    econ_fips="39023",
    eia861_utility_number=4922,  # Dayton Power & Light (AES Ohio) — EIA-861 2024 Service_Territory, Clark Co [verified]
    parcels_url=(  # [verified] Clark County AGOL auditor-CAMA parcels (#1411)
        "https://services3.arcgis.com/VYdZ1CPI3COqRVej/arcgis/rest/services/parcel_joined/FeatureServer/0"
    ),
    # [verified] the City's own districts (WMAS/City_Zoning layer 0, #1270). City limits only:
    # the six township holding parcels sit on the county FS/Zoning layer instead (not wired).
    zoning_url="https://ago.clarkcountyohio.gov/ccoarcgis/rest/services/WMAS/City_Zoning/MapServer/0",
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28)
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    hydro_utm_epsg=32617,  # [verified] UTM 17N (Springfield ~83.81 degW; zone 17 spans 84-78 degW)
    gis_parcel=CLARK_PARCEL_SCHEMA,  # [verified] owner + CAMA on one county layer (#1411)
    gis_zoning=SPRINGFIELD_ZONING_SCHEMA,  # [verified] City districts, catalog-only (#1270)
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "springfield-gis"}),
    design_lat=39.9242,  # [verified] city centroid = NOAA Atlas-14 point
    design_lon=-83.8089,
    corridor_name="Mad River buried-valley corridor",  # [inference] the Mad River valley reach at Springfield
    dominant_hsg="B",  # [verified] SSURGO over the committed CMH01 holding (#1411) — plurality, drained basis
    hsg_citation=(
        "USDA NRCS SSURGO via Soil Data Access, 8x8 grid over the committed CMH01 HOLDINGS LP "
        "holding (data/reference/springfield/parcel-assemblage.geojson, 2026-12-20): of 35 "
        "points, 31 rated - B 14 (45%), B/D 8 (26%), C/D 6 (19%), C 3 (10%). B is the plurality "
        "and holds on a drained basis (B + B/D = 71%); undrained the duals split B 14 / D 14, a "
        "tie, so B is a drained-condition reading, not a raw majority. [verified] - confirms the "
        "prior [inference] of Mad River buried-valley outwash (HSG B), the inverse of the Maumee "
        "lake-plain clays (HSG D). See data/extracted/springfield/bosc-site-footprint.yaml"
    ),
    pre_cover="TODO",  # [open] development land-cover scenario — pending an identified site
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},  # [open] pending the NOAA Atlas-14 pull (onboard corridor-DDF step)
    parcels_relpath="reference/springfield/parcel-assemblage.geojson",  # [verified] CMH01 HOLDINGS LP holding (#1411)
    footprint_relpath="extracted/springfield/bosc-site-footprint.yaml",  # [verified] recorded ownership holding (#1411)
    climatology_relpath="reference/hydrology/springfield/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/springfield/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/springfield/baseline.yaml",
    rsei_relpath="reference/rsei/springfield/inventory.yaml",
    consumer_energy_relpath="reference/eia/springfield/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/springfield/demand-pressure.yaml",
    grid_relpath="reference/eia/springfield/grid-profile.yaml",
    toxic_corridor_bbox=(
        0.0,
        0.0,
        0.0,
        0.0,
    ),  # [open] pending an identified corridor on the Mad River
    # The instrument is in hand (#1415): NPDES 1PE00007*VD, City of Springfield WWTP, 965 Dayton
    # Ave, discharges to the Mad River at RM 25.35 plus CSOs mostly to Buck Creek
    # (data/extracted/oepa/springfield/1PE00007.npdes.yaml) [verified]. It is NOT keyed in here
    # yet because the key must be a watch-item id from data/reference/springfield/watch-items.geojson
    # (the routed balance joins on it, as Findlay's does), and that layer is not committed for
    # Springfield. Keying it to an invented id would be a lookup that matches nothing. [open]
    plant_receiving={},
    abstraction_gage="03269500",  # [verified] Mad River near Springfield OH
    supply_gage_primary="03269500",  # [verified] Mad River near Springfield
    supply_gage_secondary="03268100",  # [verified] Buck Creek bl CJ Brown Reservoir (the second supply water)
    passby_primary_cfs=0.0,  # [open] pending the in-stream passby minimum
    passby_secondary_cfs=0.0,  # [open]
    # 5C Data Centers USA / Vultr "CMH01" at PrimeOhio Corporate Park — the facility domain (#1412).
    # PERMIT-GROUNDED since #1414: Ohio EPA FINAL FEPTIO P0137676 (Facility 0812105048), issued
    # 2025-07-09 to CMH01 Holdings LP at 601 Benjamin Dr and administered by RAPCA, authorizes 48
    # emergency diesel generators B004-B051, each "2,000 kW Baudouin generator", beside three
    # existing 2 MW Kohler units (B001-B003) kept under Permit-by-Rule. `genset_count` is the
    # identical data-hall fleet the PTIO authorizes (48 x 2.0 MW = 96 MW) — the air model, the
    # AERMOD source list and the ledger read it as exactly that; the three PBR units carry a
    # different authorization and are NOT in it (no rate group for them is on this permit). The wired permit makes `is_instrument_grounded` True, so the facility domain
    # reads `live`. The IT load is DERIVED [inference] from that backup at the network's N+1 ratios
    # (the Sandusky/Fort Wayne convention); the redundancy configuration is not on the record. The
    # City FAQ's 150 MW max load and the ~900 MW buildout are NOT supported by this fleet and stay
    # [open]. `air_permit_relpath` is deliberately NOT wired, and the reason is the permit, not the
    # reader (`watermark.air.permit` reads this extraction's cap). P0137676 counts NOx by gallons:
    # 155.47 lb per 1,000 gal x rolling fuel use, plus a fixed 32.71 tons for the three Kohler
    # units, against 99.1 tpy (f)(1)a.). It states no per-engine lb/hr rate and no hourly fuel
    # burn, so engine-hours do not convert to tons: the permit-basis tonnage is not computable from
    # it. A burn rate could only be supplied by assumption (the 854,064 gal / 4,320 hr ratio rests
    # on reading the hours limit as fleet-combined, which the permit does not say; the 4.71
    # g/kW-hr the factor was converted from needs the unreconciled 2,000 kW vs 2.64 MW rating) —
    # an evidentiary choice held for review, not made here. The factor itself is in the
    # extraction's prose only; a structured `nox_emission_factors_lb_per_gal` block is the
    # re-extraction step. Wired as it stands the scenario would carry a cap and no tonnage.
    facilities=(
        SiteFacility(
            name='5C Data Centers "CMH01"',
            hb176=HB176Assessment(
                as_of="2027-01-02",
                incentive=(
                    "The school board packet describes a conditional 100% enterprise zone "
                    "exemption for 15 years at 601 Benjamin Drive. A later first exempt tax year "
                    "would not by itself date the award."
                ),
                outstanding=(
                    "Find the city's adopted authorization and executed agreement covering the "
                    "renovation and expansion. Keep the state equipment award and any new campus "
                    "phase separate."
                ),
                geography=(
                    "Use the Benjamin Drive parcels in Springfield. Confirm which school "
                    "districts intersect the city before applying the second tier."
                ),
                environment=(
                    "The developer describes recirculating cooling. Separate existing operations "
                    "from expansion demand and compare initial fill, ongoing purchases and "
                    "wastewater by phase."
                ),
                analysis_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/research/ohio-hb176-2027-01-02/findings.md#5c-data-centers-cmh01"
                ),
                records_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/extracted/springfield/data-centers.md"
                ),
            ),
            map_boundary=FacilityBoundary(
                basis="holding",
                identifiers=(
                    "3000700010102008",
                    "3000700010200001",
                    "3000700010300002",
                    "3000700010400001",
                    "3000700010400002",
                    "3000700010400013",
                    "3300700004000071",
                ),
                citation="[reference] Clark County Auditor · CMH01 Holdings LP parcels",
            ),
            status=FacilityLifecycle.CONSTRUCTION,  # "under construction" (5C FAQ / JobsOhio)
            operator="5C Data Centers USA, Inc. (anchor tenant Vultr)",
            operator_citation=(
                "[verified] City of Springfield 5C FAQ (springfieldohio.gov/5c-data-center-faqs) — 5C "
                "Data Centers USA, Inc., anchor tenant Vultr, 601 Benjamin Drive, PrimeOhio Corporate Park. "
                "The air permit's holder is CMH01 Holdings LP (P0137676); Ohio EPA's application notice "
                "209816 reads '5C Data Centers is applying'. CMH01's corporate tie to 5C is [open] (#1954)."
            ),
            end_use=DcEndUse.COLOCATION,
            end_use_citation=(
                "[verified] colocation — 5C Data Centers is the landlord/operator that builds and "
                "powers the hall; its anchor TENANT Vultr owns and runs the compute (a named tenant, "
                "not an owner-operated hyperscale campus). City of Springfield 5C FAQ."
            ),
            # [verified] final FEPTIO P0137676: B004-B051 "2,000 kW Baudouin generator" (Section C.1,
            # printed pp. 17-18, image). The three existing 2 MW Kohler engines B001-B003 "remain
            # authorized under PBR" (Response to Comments, PDF p. 3, image) — a separate
            # authorization, so outside the identical fleet this field counts.
            equipment=PermitEquipment(
                record="oepa/springfield/P0137676.ptio.yaml",
                generators=48,
                towers=None,
                scope="Section C.1 covers 48 new generators. Three existing engines have separate authorization.",
            ),
            genset_count=48,
            genset_mw=2.0,
            genset_rating_basis=GensetRatingBasis.DISCLOSED,
            # No genset_total_mw: no backup TOTAL is stated anywhere on the record; 96 MW is this
            # profile's own arithmetic (48 x 2.0) and must be labelled derived wherever it renders.
            it_load_mw=84.0,  # [inference] N+1 convention IT ~= 0.88 x backup (96 MW) — the Fort Wayne ratio
            it_load_low_mw=77.0,  # [inference] 0.80 x 96 (Lima's 250/313 low ratio)
            it_load_high_mw=92.0,  # [inference] 0.96 x 96 (Lima's 300/313 high ratio)
            air_permit_citation=(
                "Ohio EPA FINAL Air Permit-to-Install and Operate (FEPTIO) P0137676 (Facility "
                "0812105048, application A0078823), issued and effective 2025-07-09, expiring "
                "2030-07-09, to CMH01 Holdings LP, 601 Benjamin Dr; processed by RAPCA. Committed "
                "data/extracted/oepa/springfield/P0137676.ptio.yaml: 48 emergency ULSD generators "
                "B004-B051 at 2,000 kW each (the Response to Comments calls the engines '2.64 MW' — "
                "unreconciled; the equipment table's kW rating is carried) + 3 existing 2 MW Kohler "
                "units under Permit-by-Rule; synthetic minor to avoid Title V and NOx RACT — NOx 99.1 "
                "tpy, 4,320 operating hours and 854,064 gal ULSD per rolling 12 months for B004-B051. "
                "IT load is DERIVED [inference] at the network's N+1 ratios over the 96 MW permitted "
                "fleet (the 6 MW of PBR Kohler units excluded; with them, 102 MW and ~82-98 MW); a 2N "
                "fleet would roughly halve it, and the redundancy configuration is not on the record. "
                "The City FAQ's 'up to 150 MW max load' (the prior HIGH) and a 50 MW first tranche "
                "[reference] bracket this band; ~900 MW stays [open]. A PTIO authorizes installation, "
                "not what is built, and lapses 2027-01-09 unless construction has begun or been "
                "contracted ([open])."
            ),
            facility_type=(
                'data-center campus (5C Data Centers USA, Inc. / anchor tenant Vultr, "CMH01") — '
                "601 Benjamin Drive, PrimeOhio Corporate Park; under construction"
            ),  # [verified] operator/tenant + site + status
            gross_floor_area_sqft=214_000,  # [verified] buildout footprint (67,000 existing -> 214,000; JobsOhio)
            disclosed_investment_usd=1_300_000_000,  # [verified] up to $1.3B total (Constant Company capital $901.3M/JobsOhio)
            disclosure_citation=(
                "[verified] City of Springfield 5C FAQ (springfieldohio.gov/5c-data-center-faqs) + "
                "JobsOhio (Vultr / The Constant Company, LLC capital $901,311,378) + Springfield "
                "News-Sun (2026-07-10). Operator 5C Data Centers USA, Inc. (parent 5C Group Inc., "
                "Montreal); anchor cloud tenant Vultr (product of The Constant Company, LLC); site the "
                "former LexisNexis data center at 601 Benjamin Drive, PrimeOhio Corporate Park. "
                "Investment up to $1.3B total; footprint 67,000 -> 214,000 sq ft; ~120 FT jobs. Status: "
                "UNDER CONSTRUCTION (Vultr operational target early 2026, full build 'late 2027 if "
                "financing and construction move forward', News-Sun 2026-07-10); no Vultr Ohio "
                "public-cloud region live (api.vultr.com/v2/regions checked 2026-07-10). Enterprise-Zone "
                "counterparty CMH01 Holdings Inc. (SOS pull -> #1413). See "
                "data/extracted/springfield/data-centers.md, 'Project 1'."
            ),
            # Cooling archetype (#1054): CLOSED_LOOP_DRY — the City FAQ discloses closed-loop /
            # direct-liquid recirculating cooling, EXPLICITLY "not evaporative". [reference] disclosure,
            # not a document extraction; the water sub-issue (#1415) owns the discharge / receiving-water
            # screen. blowdown_mgd stays None — the disclosed 300,000 gal/day is a permitted WITHDRAWAL
            # ceiling (~30k gal/day realistic), not a blowdown discharge, so there is no FM-2-style cross-check.
            cooling_model=CoolingModelType.CLOSED_LOOP_DRY,
            cooling_model_source="reference",
            cooling_model_citation=(
                "[reference] Closed-loop / direct-liquid recirculating cooling, disclosed 'not "
                "evaporative' by the City of Springfield 5C FAQ (springfieldohio.gov/5c-data-center-"
                "faqs); up to 300,000 gal/day permitted from the municipal system at an >80degF "
                "extreme-heat max ('near zero' most of the year, ~30k gal/day realistic), with an "
                "on-site reservoir under study to avoid the municipal tap. A largely dry recirculating "
                "design undercuts the Mad River buried-valley abstraction thesis. B3 (#1683) ran the A3 "
                "cooling-cycling reconciliation harness (`watermark cooling-reconcile`) on this claim: "
                "with no matching makeup record on file (the Ohio DNR WWFRP water-withdrawal registry has "
                "no Clark County withdrawal pull built) and no matching facility-own discharge record on "
                "file (OHD000001 was WITHDRAWN 2026-07-21 — Ohio EPA declined to finalize it, so it never "
                "covered this or any facility; no facility-specific "
                "NPDES/DMR located) — an absence of records, not evidence of zero use — the outcome is a "
                "`gap` that KEEPS this "
                "[reference] pin. The 300,000 gal/day is a permitted-withdrawal CEILING self-disclosed by "
                "this same FAQ — NOT an independently-negotiated reservation, so (unlike Troy-Piqua B1) "
                "it is not a reservation_conflict: a dry loop sits far below it, and a self-report cannot "
                "corroborate its own claim. The actual metered withdrawal vs the ceiling is sharpened "
                "into a C2 records request (#1688/#1415). Not a document extraction; refine to [verified] "
                "on an ingested mechanical/plumbing permit. The receiving-water / source-water screen is "
                "the water sub-issue (#1415)."
            ),
        ),
        _treatment_works(
            "Springfield Wastewater Treatment Plant",
            "City of Springfield",
            "1PE00007*VD",
            "OH0027481",
            "oepa/springfield/1PE00007.npdes.yaml",
            point=ProjectPoint(
                latitude=39.9161,
                longitude=-83.84472,
                citation="[reference] EPA ECHO facility location for OH0027481, "
                "data/reference/echo/great-miami-wwtp.potw.yaml.",
            ),
        ),
    ),
    # The COUNTY backdrop stays DP&L #4922 (issue #1416's own discipline: keep the feed on the
    # county-verified default until the territory instrument is pulled), but the CAMPUS is not on
    # it: ATSI's OPSB construction notice 24-0809-EL-BNR (2024-09-30) taps an ATSI 138 kV line for
    # two "retail delivery points" to 5C's own Benjamin Substation, ~200 MVA in two phases, costs
    # allocated among "ATSI, Ohio Edison and the Customer" (PDF pp. 2-6) — PJM zone ATSI, not DAY.
    serving_utility_citation="EIA-861 2024 Service_Territory: Clark County, OH is served by Dayton Power & Light (#4922), Duke Energy Ohio (#3542) and Ohio Edison — no AEP; DP&L #4922 is carried here as the COUNTY BENCHMARK LSE, not as the campus's retail utility, and every DP&L-denominated figure on this page (the campus share of utility sales included) is a share of that benchmark. [verified] CAVEAT — the 5C CMH01 campus at 601 Benjamin Dr is served off ATSI's East Springfield-North Titus 138 kV line through the customer-owned Benjamin Substation (OPSB 24-0809-EL-BNR, ~200 MVA, PJM need ATSI-2024-044), so its load lands in PJM ATSI; the retail utility is Ohio Edison [inference — named in the notice's cost allocation; the PUCO territory map is open].",
    serving_utility_is_county_benchmark=True,  # DP&L #4922 is the Clark County benchmark, not 5C CMH01's LSE (ATSI Benjamin Substation tap; Ohio Edison [inference])
    # The LMP is the CAMPUS's pricing zone (grid.market labels it so), and the campus connects on
    # ATSI's 138 kV line under PJM need ATSI-2024-044 [verified, OPSB 24-0809-EL-BNR] — so ATSI, not
    # the county-benchmark DAY zone (DAY's 2025 mean was $46.42/MWh, pnode 34508503).
    lmp_usd_mwh=45.84,  # connector-sourced ATSI-zone 2025 day-ahead annual mean (the Toledo pull, #387)
    lmp_citation=(
        "PJM Data Miner 2 da_hrl_lmps, ATSI zone (FirstEnergy, pnode 116013753), 2025 day-ahead "
        "annual mean $45.84/MWh (8760 h); connector-sourced 2026-06-21 for Toledo (watermark lmp). "
        "The CMH01 campus load lands in ATSI (OPSB 24-0809-EL-BNR, PJM need ATSI-2024-044) "
        "[verified]; the county-benchmark LSE DP&L #4922 sits in DAY (2025 mean $46.42/MWh)"
    ),
    lmp_pnode_id=116013753,  # [verified] PJM ATSI zone — the campus's interconnection zone
    lmp_pnode_name="ATSI",
    county_name="Clark County, OH",  # [verified]
)


# The network's FIRST Little Miami-basin site (a THIRD basin branch, after Maumee and Great
# Miami) and the WPAFB-adjacent node: Xenia / Greene County sits on the **Little Miami River**,
# SE of Wright-Patterson AFB. Its distinguishing influence is NOT a new geology but a heightened
# **regulatory overlay** the other sites lack — the Little Miami is a **National & State Scenic
# River** (NPS Wild & Scenic + Ohio Scenic River), a protected receiving water that materially
# constrains a large new discharger/withdrawal. The aquifer is the same buried-valley sole-source
# system (Greene County's Xenia/Beavercreek well fields draw on the Mad River / Little Miami
# outwash valleys), but the inter-valley till uplands at Xenia proper are less permeable than the
# Mad River outwash - so the dominant HSG is footprint-dependent. The WPAFB defense-supplier
# corridor + the base groundwater plume are the [open] data-center/contamination overlays (#444).
_XENIA = SiteProfile(
    slug="xenia",
    basin="little-miami",  # [verified] Little Miami River → Ohio River (HUC-8 05090202); a 3rd basin branch
    nwis_sites=[
        "03240000",  # [verified] Little Miami River near Oldtown OH (at-site reach, just N of Xenia)
        "03241500",  # [verified] Massies Creek at Wilberforce OH (the local tributary E of Xenia)
        "03242050",  # [verified] Little Miami River near Spring Valley OH (downstream, Greene/Warren)
    ],
    nasa_power_lat=39.6861,  # [verified] Xenia, OH city centroid (39deg41'10"N 83deg55'44"W)
    nasa_power_lon=-83.9289,
    rsei_fips="39057",  # [verified] Greene County, OH
    econ_fips="39057",
    eia861_utility_number=4922,  # Dayton Power & Light (AES Ohio) — EIA-861 2024 Service_Territory, Greene Co [verified]
    parcels_url="TODO",  # [open] pending the Greene County, OH GIS REST endpoint discovery
    zoning_url="TODO",  # [open] pending the City of Xenia / Greene County zoning REST endpoint discovery
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28)
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    hydro_utm_epsg=32617,  # [verified] UTM 17N (Xenia ~83.93 degW; zone 17 spans 84-78 degW)
    gis_parcel=None,  # [open] pending Greene County, OH parcel-layer discovery
    gis_zoning=None,  # [open] pending City of Xenia / Greene County zoning-layer discovery
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "xenia-gis"}),
    design_lat=39.6861,  # [verified] city centroid = NOAA Atlas-14 point
    design_lon=-83.9289,
    corridor_name="Little Miami buried-valley corridor",  # [inference] the Little Miami valley reach at Xenia
    dominant_hsg="B",  # [inference] Greene County buried-valley outwash (valley fill); footprint-dependent
    hsg_citation=(
        "Greene County is underlain by the Mad River / Little Miami buried-valley aquifer system "
        "- glacial outwash sand & gravel, a US-EPA sole-source aquifer the Xenia/Beavercreek well "
        "fields draw on [reference: ODNR/USGS] - so the valley fill is well-drained HSG A/B; but "
        "the inter-valley till uplands at Xenia proper are less permeable (HSG C/D), so the "
        "dominant class is footprint-dependent; [inference] pending an SSURGO area-weighted "
        "confirmation (onboard SSURGO needs a footprint)"
    ),
    pre_cover="TODO",  # [open] development land-cover scenario — pending an identified site
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},  # [open] pending the NOAA Atlas-14 pull (onboard corridor-DDF step)
    parcels_relpath="reference/xenia/parcel-assemblage.geojson",
    footprint_relpath="extracted/xenia/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/xenia/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/xenia/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/xenia/baseline.yaml",
    rsei_relpath="reference/rsei/xenia/inventory.yaml",
    consumer_energy_relpath="reference/eia/xenia/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/xenia/demand-pressure.yaml",
    grid_relpath="reference/eia/xenia/grid-profile.yaml",
    toxic_corridor_bbox=(
        0.0,
        0.0,
        0.0,
        0.0,
    ),  # [open] pending an identified corridor (incl. the WPAFB plume overlay)
    plant_receiving={
        "xenia-ford-road-wwtp": (
            "Little Miami River",
            # The one Xenia-area plant whose permit AND fact sheet are in the corpus. The cited
            # 7Q10 at this outfall (11.50 cfs) is permit-bound in low-flow-7q10.yaml.
            "NPDES 1PD00015*OD / OH0028193 (City of Xenia Ford Road WWTP); → Little Miami River "
            "at River Mile 77.03; design flow 3.6 MGD [verified — "
            "data/extracted/oepa/xenia/1PD00015.npdes.yaml]",
        ),
        # [open] Xenia Glady Run WWTP (OH0028207, 4.0 MGD) and Greene Co. Beavercreek WRRF
        # (OH0025381, 10.6 MGD): ECHO's receiving_water is null for both and neither permit is in
        # the corpus. The Ford Road fact sheet names their streams (Glady Run, Beaver Creek) as
        # WLA context only — not a substitute for each plant's own permit (#458).
    },
    abstraction_gage="03240000",  # [verified] Little Miami River near Oldtown OH
    supply_gage_primary="03240000",  # [verified] Little Miami River near Oldtown
    supply_gage_secondary="03241500",  # [verified] Massies Creek at Wilberforce (the local tributary)
    passby_primary_cfs=0.0,  # [open] pending the in-stream passby minimum (scenic-river protection likely raises it)
    passby_secondary_cfs=0.0,  # [open]
    facilities=(
        _treatment_works(
            "City of Xenia - Ford Road WWTP",
            "City of Xenia",
            "1PD00015*OD",
            "OH0028193",
            "oepa/xenia/1PD00015.npdes.yaml",
            tax_ids=("M36000100150003000",),
        ),
    ),
    serving_utility_citation="EIA-861 2024 Service_Territory: Dayton Power & Light Co (AES Ohio, #4922) is the IOU serving Greene County, OH — the Xenia LSE (Duke #3542 fringes the SW county; Village of Yellow Springs muni is separate). [verified]",
    lmp_usd_mwh=46.42,  # connector-sourced DAY-zone 2025 day-ahead annual mean [verified]
    lmp_citation=(
        "PJM Data Miner 2 da_hrl_lmps, DAY zone (pnode 34508503), 2025 day-ahead annual mean "
        "$46.42/MWh (8760 h); connector-sourced 2026-07-01 (watermark lmp) — AES Ohio (DP&L) "
        "territory, Greene County, OH [verified]"
    ),
    lmp_pnode_id=34508503,  # [verified] PJM DAY zone (AES Ohio / Dayton Power & Light)
    lmp_pnode_name="DAY",
    county_name="Greene County, OH",  # [verified]
)


# The DOWNSTREAM TERMINUS of the Mad River corridor (Urbana → Springfield → **Dayton/WPAFB**) and
# the richest node of the Miami expansion: the SW-Ohio analog to Lima's JSMC / tank-plant defense
# nexus. Wright-Patterson AFB (AFRL, the Air Force Rapid Sustainment Office, AFLCMC) is one of
# Ohio's largest single-site employers, and — unlike the bare greenfield Miami sites — **the corpus
# already carries this thread**: written testimony §8 "Ohio defense footprint" (Google Distributed
# Cloud air-gapped DoD IL5, RSO a named early customer, GDIT + Google Public Sector at Exercise
# Mobility Guardian 2025) + the `cloud-consumer-candidates.yaml` WPAFB-adjacent corridor entry. The
# distinctive data-center variant here is **regulated/air-gapped DoD cloud**, not hyperscale. Two
# overlays make it load-bearing: WPAFB runs its own production well-field on the **Great Miami /
# Mad River Buried Valley Aquifer** (US-EPA sole-source, 53 Fed. Reg. 15876 (May 4, 1988), FRL-3369-5
# [verified]) and is the source of a documented **TCE / PFAS groundwater plume** on that same
# drinking-water aquifer (CERCLA §120 FFA; NPL listing 1989-10-04, 54 FR 41021 [verified]). Both were
# to-verify at onboarding; the primary records are now in the corpus (#1397 — data/extracted/wpafb/
# ssa-53fr15876.epa.yaml + cercla-ffa-1991.epa.yaml). The buried-valley supply (not surface
# 7Q10 dilution) is the water story. GEOGRAPHY NOTES: the base STRADDLES Greene + Montgomery counties
# — the economic/toxics unit chosen here is **Montgomery County (Dayton metro, FIPS 39113)** (the
# well-field + defense-metro + plume context), distinct from the Greene-County (Xenia #444) economics
# on the Little Miami side; and at ~84.05 degW the base is WEST of the 84 degW meridian, so it is the
# network's first **UTM zone 16N** site (NOT the zone 17 the other Miami sites use).
_WPAFB = SiteProfile(
    slug="wpafb",
    basin="great-miami",  # [verified] Mad River → Great Miami River → Ohio River (HUC-8 05080001/2)
    nwis_sites=[
        "03270000",  # [verified] Mad River near Dayton OH (the at-base reach; corridor terminus)
        "03270500",  # [verified] Great Miami River at Dayton OH (metro mainstem / well-field reach)
        "03263000",  # [verified] Great Miami River at Taylorsville OH (upstream of the Mad confluence)
    ],
    nasa_power_lat=39.8261,  # [verified] Wright-Patterson AFB centroid (39deg49'34"N 84deg02'58"W)
    nasa_power_lon=-84.0494,
    rsei_fips="39113",  # [verified] Montgomery County, OH (Dayton metro; base straddles Greene+Montgomery)
    econ_fips="39113",
    eia861_utility_number=4922,  # Dayton Power & Light (AES Ohio) — EIA-861 2024 Service_Territory, Greene+Montgomery Co [verified]
    parcels_url="TODO",  # [open] pending the Montgomery County, OH GIS REST endpoint discovery
    zoning_url="TODO",  # [open] pending the City of Dayton / Montgomery County zoning REST endpoint discovery
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28)
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    hydro_utm_epsg=32616,  # [verified] UTM 16N (WPAFB ~84.05 degW; zone 16 spans 90-84 degW) — NOT zone 17
    gis_parcel=None,  # [open] pending Montgomery County, OH parcel-layer discovery (+ the WPAFB federal enclave)
    gis_zoning=None,  # [open] pending City of Dayton / Montgomery County zoning-layer discovery
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "wpafb-gis"}),
    design_lat=39.8261,  # [verified] base centroid = NOAA Atlas-14 point
    design_lon=-84.0494,
    corridor_name="Great Miami / Mad River buried-valley corridor (Dayton terminus)",  # [inference]
    dominant_hsg="B",  # [inference] Great Miami / Mad River buried-valley outwash (well-drained valley fill)
    hsg_citation=(
        "Dayton / WPAFB sits on the Great Miami / Mad River Buried Valley Aquifer - glacial outwash "
        "sand & gravel, a US-EPA designated sole-source aquifer [verified: 53 Fed. Reg. 15876 "
        "(May 4, 1988), FRL-3369-5, SDWA 1424(e); the Dayton municipal + WPAFB production well fields "
        "draw on it - data/extracted/wpafb/ssa-53fr15876.epa.yaml] - so the valley fill is "
        "well-drained HSG A/B, the INVERSE of the Maumee lake-plain Black Swamp clays (HSG D); the "
        "HSG A/B letter itself stays [inference]. SSURGO does NOT confirm it: grid-sampled over the "
        "only committed geometry, the DoD MIRTA enclave boundary (reference/wpafb/federal-land."
        "geojson), on 2026-12-21 the dominant group flips with grid density (grid 8: B, 6 rated "
        "points; grid 12: C, 16; grid 16: C 9 / B/D 8 / B 6 / C/D 4 of 27 rated, of 70 sampled) "
        "- most points fall on unrated urban/made land. No stable dominant group, so no letter is "
        "substituted; there is no development footprint here for a stormwater scenario to need one"
    ),
    pre_cover="TODO",  # [open] development land-cover scenario — pending an identified site
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},  # [open] pending the NOAA Atlas-14 pull (onboard corridor-DDF step)
    parcels_relpath="reference/wpafb/parcel-assemblage.geojson",  # [open] commit the site's own geometry
    footprint_relpath="extracted/wpafb/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/wpafb/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/wpafb/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/wpafb/baseline.yaml",
    rsei_relpath="reference/rsei/wpafb/inventory.yaml",
    consumer_energy_relpath="reference/eia/wpafb/consumer-energy.yaml",
    # facility=None (the DoD-cloud dimension is the #442 research target), so there is no facility
    # to size a demand→price-pressure sensitivity against — the feed is facility-gated and omitted.
    # None (no destination) rather than a dangling path to a file that can never be written (#1660).
    demand_pressure_relpath=None,
    grid_relpath="reference/eia/wpafb/grid-profile.yaml",
    toxic_corridor_bbox=(
        0.0,
        0.0,
        0.0,
        0.0,
    ),  # [open] pending the identified corridor (the WPAFB TCE/PFAS plume + Dayton industrial reach)
    plant_receiving={
        "fairborn-wrc": (
            "Mad River",
            # NPDES OH0025062 (Fairborn Water Reclamation Center); design flow 6.0 MGD; outfall
            # at 39.8365 -84.0606, on the northern edge of WPAFB — the at-base Mad River reach
            # (USGS 03270000). Source: EPA ECHO CWA inventory, great-miami-wwtp.potw.yaml.
            "NPDES OH0025062 (Fairborn Water Reclamation Center); → Mad River; design flow "
            "6.0 MGD [connector — EPA ECHO CWA, great-miami-wwtp.potw.yaml]",
        ),
        "western-regional-wrf": (
            "Great Miami River",
            # NPDES OH0026638 (Montgomery Co. Western Regional WRF); design flow 20.0 MGD; the
            # metro-mainstem discharger on the well-field reach (Great Miami at Dayton, 03270500).
            # Source: EPA ECHO CWA inventory, great-miami-wwtp.potw.yaml.
            "NPDES OH0026638 (Western Regional WRF, Montgomery Co.); → Great Miami River; design "
            "flow 20.0 MGD [connector — EPA ECHO CWA, great-miami-wwtp.potw.yaml]",
        ),
        "dayton-wrf": (
            "Great Miami River",
            # NPDES OH0024881 = Ohio EPA 1PF00000*RD (City of Dayton WRF), 72 MGD, outfall at Great
            # Miami RM 76.11. ECHO carries no receiving water; the great-miami overlay supplies it.
            "NPDES 1PF00000*RD / OH0024881 (City of Dayton WRF); → Great Miami River at RM 76.11; "
            "design flow 72 MGD [verified — data/extracted/oepa/wpafb/1PF00000.npdes.yaml] (#464)",
        ),
        "tri-cities-north": (
            "Great Miami River",
            # NPDES OH0049646 = Ohio EPA 1PD00020*OD (Tri-Cities North Regional WWA), 11.2 MGD
            # (17.3 MGD authorized, not online before 2032), outfall at Great Miami RM 86.45.
            "NPDES 1PD00020*OD / OH0049646 (Tri-Cities North Regional WWA); → Great Miami River at "
            "RM 86.45; design flow 11.2 MGD [verified — data/extracted/oepa/wpafb/1PD00020.npdes.yaml] (#464)",
        ),
    },  # [connector] Fairborn WRC (at-base Mad River) + Western Regional WRF (Great Miami);
    # [verified] Dayton WRF + Tri-Cities North from their own permits (#464). [open] Neither
    # modification fact sheet states a stream low flow, so no cited 7Q10 exists at any of the four
    # outfalls; the screen uses the derived mainstem proxies. Regulatory passby minimums [open].
    abstraction_gage="03270000",  # [verified] Mad River near Dayton OH
    supply_gage_primary="03270000",  # [verified] Mad River near Dayton (the buried-valley supply reach)
    supply_gage_secondary="03270500",  # [verified] Great Miami River at Dayton (the well-field mainstem)
    passby_primary_cfs=0.0,  # [open] pending the in-stream passby minimum
    passby_secondary_cfs=0.0,  # [open]
    # The enclave itself is the facility (#1664). NOT the data-center dimension — the DoD-cloud /
    # GDIT-RSO question stays the open research target (#442) and would be a SECOND, `data_center`
    # facility if it ever lands. What is on the record today is the installation: 8,200 acres, its
    # own two community water systems, its own two NPDES outfalls, and its own Superfund listing.
    # Its electrical load is [open] and stays that way — the base is unmistakably a large power
    # user, which is exactly why no figure may be invented for it.
    facilities=(
        SiteFacility(
            name="Wright-Patterson Air Force Base",
            map_boundary=FacilityBoundary(
                basis="federal",
                identifiers=("Wright-Patterson Air Force Base",),
                citation="[reference] US Department of Defense · MIRTA installation register, planning boundary",
            ),
            key="wright-patterson-afb",
            kind=FacilityKind.FEDERAL_INSTALLATION,
            status=FacilityLifecycle.LIVE,  # [verified] MIRTA SITEOPERATIONALSTATUS "Act"
            operator="United States Department of the Air Force",
            operator_citation=(
                "CERCLA §120 Federal Facility Agreement, U.S. EPA Region V and the U.S. Department "
                "of the Air Force, executed 1991-03-31 — data/extracted/wpafb/"
                "cercla-ffa-1991.epa.yaml [verified]"
            ),
            # Pinned `off` because there is no IT load to derive a cooling-water demand from — the
            # base's water is potable supply from its own wells, not condenser cooling. This is a
            # statement about the MODEL's scope, not a disclosure about the base, so it travels as
            # an assumption; the SiteFacility validator requires `off` for a federal installation.
            cooling_model=CoolingModelType.OFF,
            cooling_model_source="assumption",
            cooling_model_citation=(
                "not a data-center facility: a federal installation has no IT-load-driven "
                "cooling-water demand to derive, so the data-center cooling model reports an "
                "explicit zero rather than a bracket. The enclave's actual water is its two "
                "community water systems on the Miami Buried Valley Aquifer — see the "
                "installation record, data/extracted/wpafb/cercla-ffa-1991.epa.yaml"
            ),
            installation=FederalInstallation(
                component="U.S. Air Force",  # [verified] MIRTA SITEREPORTINGCOMPONENT "USAF"
                agency="U.S. Department of Defense",  # [verified] EPA TRI asgn_agency "DOD"
                register_name="Wright-Patterson Air Force Base",
                register_citation=(
                    "DoD MIRTA (Military Installations, Ranges, and Training Areas) site-boundary "
                    "register, FEATURENAME 'Wright-Patterson Air Force Base' (SITEREPORTINGCOMPONENT "
                    "USAF, STATENAMECODE OH) — the authoritative DoD boundary layer, published via "
                    "Esri US Federal Data; boundaries encompass federally owned or otherwise "
                    "managed lands per the Base Structure Report, planning-grade, not a survey "
                    "[connector — watermark federal-land]"
                ),
                record_relpath="wpafb/cercla-ffa-1991.epa.yaml",
                record_citation=(
                    "CERCLA §120 Federal Facility Agreement (U.S. EPA Region V / U.S. Air Force, "
                    "executed 1991-03-31), Findings of Fact: ~8,200 acres in Areas A/C and B over "
                    "the Miami Buried Valley Aquifer; three well fields with 17 drinking-water "
                    "supply wells; five air-stripping units; ≥58 waste-disposal sites; NPL listing "
                    "1989-10-04, 54 Fed. Reg. 41021 [verified]"
                ),
                pwsids=("OH2903412", "OH2903312"),  # Area A, then Area B
                pws_citation=(
                    "EPA SDWIS (Envirofacts water_system) — OH2903412 'WRIGHT-PATTERSON AFB AREA A "
                    "PWS' and OH2903312 'WRIGHT-PATTERSON AFB AREA B PWS', both active community "
                    "water systems on GROUND WATER (the Miami Buried Valley Aquifer of the FFA "
                    "Findings of Fact); cross-referenced from the SDWAIDs on both of the base's "
                    "ECHO NPDES records [connector — watermark enclave]"
                ),
                npdes_permits=("OH0010243", "OH0105422"),
                npdes_citation=(
                    "EPA ECHO CWA facility records — OH0010243 'WRIGHT-PATTERSON AIR FORCE BASE' "
                    "and OH0105422 'U.S. AIR FORCE WRIGHT-PATTERSON AIR FORCE BASE', both "
                    "Effective NPDES individual permits, FacFederalAgencyName 'Defense: Air "
                    "Force', Greene County OH (39057) [connector — watermark enclave]"
                ),
                # [open] — the installation's electrical load and raw-water withdrawal. Neither is
                # disclosed by any instrument in the corpus; the grid stack carries the AES Ohio /
                # PJM DAY backdrop with load_share=None rather than sizing the base.
                tri_facility_id="45433SDDSFDEPAR",
                tri_county_fips="39057",  # GREENE — NOT this site's rsei_fips/econ_fips (39113)
                tri_county_name="Greene County, OH",
                epa_registry_id="110001987958",  # EPA FRS; matches ECHO RegistryID on both permits
                tri_citation=(
                    "EPA TRI facility register (Envirofacts tri_facility): 45433SDDSFDEPAR 'U.S. "
                    "DOD USAF WRIGHT-PATTERSON AFB OH', asgn_federal_ind 'F', asgn_agency 'DOD', "
                    "county GREENE / state_county_fips_code 39057, EPA registry id 110001987958 "
                    "[verified]"
                ),
            ),
        ),
        _treatment_works(
            "City of Dayton Water Reclamation Facility",
            "City of Dayton",
            "1PF00000*RD",
            "OH0024881",
            "oepa/wpafb/1PF00000.npdes.yaml",
            point=ProjectPoint(
                latitude=39.72541,
                longitude=-84.23007,
                citation="[reference] EPA ECHO facility location for OH0024881, "
                "data/reference/echo/great-miami-wwtp.potw.yaml.",
            ),
        ),
        _treatment_works(
            "Tri-Cities North Regional Wastewater Authority wastewater treatment works",
            "Tri-Cities North Regional Wastewater Authority",
            "1PD00020*OD",
            "OH0049646",
            "oepa/wpafb/1PD00020.npdes.yaml",
            point=ProjectPoint(
                latitude=39.825,
                longitude=-84.150472,
                citation="[reference] EPA ECHO facility location for OH0049646, "
                "data/reference/echo/great-miami-wwtp.potw.yaml.",
            ),
        ),
    ),
    # The enclave's own toxics row lives in Greene County (39057) — the county this profile did
    # NOT pick as its economic/RSEI unit — so the county backdrop above misses the base by
    # construction. This second, one-facility reduction reconciles them (#1664).
    enclave_rsei_relpath="reference/rsei/wpafb/enclave.yaml",
    federal_land_relpath="reference/wpafb/federal-land.geojson",
    serving_utility_citation="EIA-861 2024 Service_Territory: Dayton Power & Light Co (AES Ohio, #4922) serves both Greene and Montgomery counties, OH — the WPAFB-area LSE. [verified]",
    lmp_usd_mwh=46.42,  # connector-sourced DAY-zone 2025 day-ahead annual mean [verified]
    lmp_citation=(
        "PJM Data Miner 2 da_hrl_lmps, DAY zone (pnode 34508503), 2025 day-ahead annual mean "
        "$46.42/MWh (8760 h); connector-sourced 2026-07-01 (watermark lmp) — AES Ohio (DP&L) "
        "territory, Montgomery/Greene counties, OH [verified]"
    ),
    lmp_pnode_id=34508503,  # [verified] PJM DAY zone (AES Ohio / Dayton Power & Light)
    lmp_pnode_name="DAY",
    county_name="Montgomery County, OH",  # [verified] (Dayton metro; base straddles Greene+Montgomery)
    # [inference] Reader guard (#465): WPAFB straddles Greene + Montgomery; the econ unit here is
    # Montgomery (well-field/plume/Dayton-metro toxics context). The defense-supplier signature the
    # WPAFB thesis rests on is NOT in this unit — Montgomery Professional/Scientific/Technical
    # (NAICS 54) LQ 0.82, Information (NAICS 51) LQ 0.85, neither elevated. That concentration lives
    # in adjacent Greene County (NAICS 54 LQ 2.11), carried by the Xenia baseline (FIPS 39057, #444).
    econ_unit_note=(
        "Economic-unit caveat: Wright-Patterson AFB straddles Greene + Montgomery counties; this "
        "baseline is Montgomery County (39113) — the well-field / TCE-PFAS-plume / Dayton-metro "
        "toxics context. The defense-supplier Professional/Scientific/Technical concentration the "
        "WPAFB thesis rests on is NOT visible in this unit (Montgomery NAICS 54 LQ 0.82, NAICS 51 "
        "LQ 0.85 — neither elevated); it lives in adjacent Greene County (NAICS 54 LQ 2.11), "
        "covered by the Xenia baseline (Greene County, FIPS 39057). Do not read this single-county "
        "unit as 'no defense concentration.'"
    ),
)


# The LOWER Great Miami **heavy-industry** node and the I-75 Cincinnati-Dayton corridor's southern
# anchor, near the Great Miami's Ohio River confluence. This is the **established-industry comparator**
# to the speculative-greenfield Miami sites: **Cleveland-Cliffs Middletown Works** (the former AK Steel
# integrated mill) anchors a legacy steel/paper/chemicals corridor of large existing water users +
# NPDES dischargers on the Great Miami **mainstem** — so unlike the bare headwaters, the toxics/NPDES
# dimension here is REAL and rich. The water story shifts too: the lower Great Miami is a large
# mainstem (genuine dilution capacity), not a buried-valley headwater 7Q10 — though the buried-valley
# sole-source aquifer is wider here near the confluence. The grid story is distinctive: the City of
# Hamilton runs its own **municipal electric utility** (AMP member, home-rule — the EIA-861S short-form
# pattern), while Middletown is Duke Energy Ohio; both settle in PJM's **DEOK** (Duke Energy Ohio/
# Kentucky) zone — a third PJM zone for the network (after AEP and DAY). DISAMBIGUATION: the City of
# Hamilton is the seat of **Butler County (FIPS 39017)** — NOT Hamilton County, OH (which is
# Cincinnati). Both cities sit west of the 84 degW meridian, so this is a **UTM 16N** site (like WPAFB).
_MILA_LOAD = floor_area_screen(880_000)
_HAMILTON_MIDDLETOWN = SiteProfile(
    slug="hamilton-middletown",
    basin="great-miami",  # [verified] lower Great Miami River → Ohio River (HUC-8 05080002)
    nwis_sites=[
        "03274000",  # [verified] Great Miami River at Hamilton OH (downstream reach; Hamilton well-field)
        "03272100",  # [verified] Great Miami River at Middletown OH (the Middletown Works reach)
    ],
    nasa_power_lat=39.3994,  # [verified] Hamilton, OH city centroid (39deg23'58"N 84deg33'41"W)
    nasa_power_lon=-84.5613,
    rsei_fips="39017",  # [verified] Butler County, OH (seat = City of Hamilton; NOT Hamilton County/Cincinnati)
    econ_fips="39017",
    eia861_utility_number=3542,  # Duke Energy Ohio (dominant Butler Co IOU, PJM DEOK) — EIA-861 2024 Service_Territory [verified]; Hamilton muni #7977 is the Hamilton-side split [inference]
    ba_code="PJM",  # Duke Energy Ohio, DEOK zone
    rto_name="PJM Interconnection",
    parcels_url="TODO",  # [open] pending the Butler County, OH GIS REST endpoint discovery
    zoning_url="TODO",  # [open] pending the City of Hamilton / Middletown GIS REST endpoint discovery
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28)
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    hydro_utm_epsg=32616,  # [verified] UTM 16N (Hamilton ~84.56 degW; zone 16 spans 90-84 degW) — NOT zone 17
    gis_parcel=None,  # [open] pending Butler County, OH parcel-layer discovery
    gis_zoning=None,  # [open] pending City of Hamilton / Middletown zoning-layer discovery
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(
        update={"reference_dir": "hamilton-middletown-gis"}
    ),
    design_lat=39.3994,  # [verified] Hamilton centroid = NOAA Atlas-14 point
    design_lon=-84.5613,
    corridor_name="Lower Great Miami industrial corridor",  # [inference] the Hamilton-Middletown mainstem reach
    dominant_hsg="B",  # [inference] lower Great Miami buried-valley outwash (wider near the Ohio confluence)
    hsg_citation=(
        "The lower Great Miami valley (Hamilton/Middletown, Butler County) sits on the Great Miami "
        "Buried Valley Aquifer - glacial outwash sand & gravel, a US-EPA designated sole-source "
        "aquifer, wider near the Ohio River confluence - so the valley fill is well-drained HSG A/B, "
        "the INVERSE of the Maumee lake-plain Black Swamp clays (HSG D); [inference] pending an "
        "SSURGO area-weighted confirmation (onboard SSURGO needs a footprint)"
    ),
    pre_cover="TODO",  # [open] development land-cover scenario — pending an identified site
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},  # [open] pending the NOAA Atlas-14 pull (onboard corridor-DDF step)
    parcels_relpath="reference/hamilton-middletown/parcel-assemblage.geojson",
    footprint_relpath="extracted/hamilton-middletown/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/hamilton-middletown/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/hamilton-middletown/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/hamilton-middletown/baseline.yaml",
    rsei_relpath="reference/rsei/hamilton-middletown/inventory.yaml",
    consumer_energy_relpath="reference/eia/hamilton-middletown/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/hamilton-middletown/demand-pressure.yaml",
    grid_relpath="reference/eia/hamilton-middletown/grid-profile.yaml",
    toxic_corridor_bbox=(
        0.0,
        0.0,
        0.0,
        0.0,
    ),  # [open] pending the identified corridor (the Middletown Works + Hamilton industrial reach)
    plant_receiving={
        "hamilton-wrf": (
            "Great Miami River",
            # The permit's authorization sentence names the Great Miami alone. ECHO lists
            # "GREAT MIAMI RIVER, TWO MILE CREEK" for the permit as a whole (the second is an
            # SSO station's water), which the basin screen rightly refuses as a compound.
            "NPDES 1PE00002*OD / OH0025445 (City of Hamilton Water Reclamation Facility); → Great "
            "Miami River (no river mile printed); design flow 32.0 MGD [verified — "
            "data/extracted/oepa/hamilton-middletown/1PE00002.npdes.yaml]",
        ),
        "middletown-wwtp": (
            "Great Miami River",
            "NPDES 1PE00003*RD / OH0026522 (City of Middletown WWTP); → Great Miami River; design "
            "flow 26 MGD [verified — data/extracted/oepa/hamilton-middletown/1PE00003.npdes.yaml]",
        ),
        # [open] Neither permit binds a fact sheet, so there is no CITED 7Q10 at either outfall —
        # only the derived at-gauge values (03274000 Hamilton, 03272100 Middletown). [verified] The
        # Middletown Works industrial permit (OH0009997 = Ohio EPA 1ID00001*ND, #2372) discharges to
        # three waters — outfall 011 to the Great Miami at RM 51.45, the rest to Dicks Creek and
        # its North Branch — and states no design flow, so it is not a plant_receiving entry
        # (data/extracted/oepa/hamilton-middletown/1ID00001.npdes.yaml).
    },
    abstraction_gage="03274000",  # [verified] Great Miami River at Hamilton OH
    supply_gage_primary="03274000",  # [verified] Great Miami River at Hamilton
    supply_gage_secondary="03272100",  # [verified] Great Miami River at Middletown (the Works reach)
    passby_primary_cfs=0.0,  # [open] pending the in-stream passby minimum
    passby_secondary_cfs=0.0,  # [open]
    facilities=(
        _treatment_works(
            "City of Middletown Wastewater Treatment Works",
            "City of Middletown",
            "1PE00003*RD",
            "OH0026522",
            "oepa/hamilton-middletown/1PE00003.npdes.yaml",
            tax_ids=("C1710018000053",),
        ),
        SiteFacility(
            name="Project Mila (Trenton)",
            hb176=HB176Assessment(
                as_of="2027-01-02",
                incentive=(
                    "Reporting places Trenton's approval of a 75% exemption for 15 years in 2026. "
                    "If the executed authorization matches that account, the original deal "
                    "predates enhanced relief."
                ),
                outstanding=(
                    "Check the final Prologis agreement and school payment terms against the "
                    "city's earlier presentation. The site plan and subsequent zoning dispute do "
                    "not date an exemption."
                ),
                geography=(
                    "Trace the Trenton industrial park parcels in Butler County. Check the "
                    "Edgewood district overlap separately from vocational school compensation."
                ),
                environment=(
                    "Compare Trenton well-water purchases with sewer transfers to Butler County. "
                    "Test the developer's seasonal cooling claim against peak summer days."
                ),
                analysis_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/research/ohio-hb176-2027-01-02/findings.md#project-mila"
                ),
                records_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/extracted/hamilton-middletown/data-centers.md"
                ),
            ),
            key="project-mila",
            status=FacilityLifecycle.CONSTRUCTION,
            operator="Prologis (developer)",
            operator_citation=(
                "[reference] WCPO, Prologis sues Trenton over voter-approved data center "
                "restrictions, 2026. Work continues while the permitted scale is disputed."
            ),
            gross_floor_area_sqft=880_000,
            disclosure_citation=(
                "[reference] Prologis, March 2, 2026 public forum, About Project Mila "
                "(trentonoh.gov/DocumentCenter/View/2403). Four proposed buildings of "
                "220,000 square feet each. Final permitted scale remains open."
            ),
            it_load_mw=_MILA_LOAD.central,
            it_load_low_mw=_MILA_LOAD.low,
            it_load_high_mw=_MILA_LOAD.high,
            it_load_source=ItLoadGrounding.SCREENING,
            it_load_citation=(
                "[inference] Prologis four-building proposal in Trenton public forum document "
                "2403. Full proposed scale only, subject to litigation. "
                f"{_MILA_LOAD.citation}"
            ),
            cooling_model=CoolingModelType.HYBRID_ADIABATIC,
            cooling_model_source="reference",
            cooling_model_citation=(
                "[reference] City of Trenton document 2403, Prologis Project Mila forum, "
                "pp. 5-6, Water. Developer proposal for four buildings. "
                "Outside air with direct evaporative cooling using water about 3% of the year. "
                "See data/extracted/hamilton-middletown/data-centers.md. IT capacity remains open."
            ),
        ),
    ),
    serving_utility_citation="EIA-861 2024 Service_Territory: Butler County, OH is split — Duke Energy Ohio Inc (#3542, PJM DEOK) serves Middletown + most of the county; the City of Hamilton municipal (#7977) serves Hamilton. Pinned to Duke #3542 as the dominant IOU (the Middletown Works mainstem load); the Hamilton-muni share is [inference]. [verified]",
    lmp_usd_mwh=45.10,  # connector-sourced DEOK-zone 2025 day-ahead annual mean [verified]
    lmp_citation=(
        "PJM Data Miner 2 da_hrl_lmps, DEOK zone (pnode 124076095), 2025 day-ahead annual mean "
        "$45.10/MWh (8760 h); connector-sourced 2026-07-01 (watermark lmp) — Duke Energy Ohio (DEOK) "
        "territory, Butler County, OH; Hamilton muni on AMP (same DEOK wholesale zone) [verified]"
    ),
    lmp_pnode_id=124076095,  # [verified] PJM DEOK zone (Duke Energy Ohio)
    lmp_pnode_name="DEOK",
    county_name="Butler County, OH",  # [verified] (seat = City of Hamilton; NOT Hamilton County/Cincinnati)
)


# The UPPER Great Miami mainstem node (Miami County) — the I-75 corridor between the Great Miami
# headwaters (Indian Lake / Sidney) and Dayton, **upstream of WPAFB** — the upstream complement to
# the lower-mainstem Hamilton/Middletown node. Same buried-valley sole-source aquifer, but a mid-size
# **manufacturing** county (Hobart commercial food equipment HQ in Troy, auto parts) rather than
# Butler's heavy steel, and a second muni-power story: **Piqua runs its own municipal electric
# utility** (AMP member, Great Miami hydro), Troy/Miami County otherwise AES Ohio (DP&L #4922,
# confirmed #830 — and the Klondike campus's intended long-term utility under a
# 30-yr franchise, Ord. O-7-26, passed 2026-08-18). The site
# also carries a distinct second supply water — the **Stillwater River** (gage 03265000). Both cities
# sit west of the 84 degW meridian, so this is a **UTM 16N** site (like WPAFB / Hamilton-Middletown).
# IT load undisclosed → floor-area SCREENING bracket off the disclosed 700k sq ft (#1641 D2).
_TROY_PIQUA_LOAD = floor_area_screen(700_000)
_TROY_PIQUA = SiteProfile(
    slug="troy-piqua",
    basin="great-miami",  # [verified] upper Great Miami River → Ohio River (HUC-8 05080001)
    nwis_sites=[
        "03262700",  # [verified] Great Miami River at Troy OH (the Troy reach; county seat)
        "03262500",  # [verified] Great Miami River at Piqua OH (the upstream Piqua reach)
        "03265000",  # [verified] Stillwater River at Pleasant Hill OH (the second supply water)
    ],
    nasa_power_lat=40.0392,  # [verified] Troy, OH city centroid (40deg02'21"N 84deg12'12"W)
    nasa_power_lon=-84.2033,
    rsei_fips="39109",  # [verified] Miami County, OH
    econ_fips="39109",
    eia861_utility_number=4922,  # Dayton Power & Light (AES Ohio) — county-dominant IOU AND the Klondike campus's intended long-term utility (30-yr franchise, Ord. O-7-26, passed 2026-08-18; AES acceptance not held) [verified]; Piqua muni #15095 (full-form, not 861S) serves the city + construction power — see serving_utility_citation
    parcels_url=(  # [verified] Miami County AGOL parcel_joined layer 0 (auditor CAMA + geometry, #1483)
        "https://services3.arcgis.com/wCWf4EGMg4PzHwzA/arcgis/rest/services/"
        "parcel_joined/FeatureServer/0"
    ),
    zoning_url=(  # [verified] City of Piqua zoning FeatureServer/17 'Code Piqua' (#830); carries the auditor PARCEL id
        "https://services8.arcgis.com/kZPPWTIJ6kOFJTWc/arcgis/rest/services/"
        "Zoning_Districts_public_view/FeatureServer/17"
    ),
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28)
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    hydro_utm_epsg=32616,  # [verified] UTM 16N (Troy ~84.20 degW; zone 16 spans 90-84 degW) — NOT zone 17
    gis_parcel=MIAMI_PARCEL_SCHEMA,  # [verified] Miami County AGOL parcel_joined — owner + CAMA (#1483)
    gis_zoning=PIQUA_ZONING_SCHEMA,  # [verified] City of Piqua 'Code Piqua' — form-based code, parcel-join (#830)
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "troy-piqua-gis"}),
    design_lat=40.0392,  # [verified] Troy centroid = NOAA Atlas-14 point
    design_lon=-84.2033,
    corridor_name="Upper Great Miami industrial corridor",  # [inference] the Troy-Piqua mainstem reach
    dominant_hsg="C/D",  # [verified] SSURGO dual C/D over the committed footprint (#1483) — see hsg_citation
    hsg_citation=(
        "[verified] USDA NRCS SSURGO via Soil Data Access, 8x8 grid (48 interior points) over the "
        "committed campus footprint (data/reference/troy-piqua/parcel-assemblage.geojson), 2026-07-13: "
        "C/D 47 pts (97.9%) + C 1 pt (2.1%) -> the DUAL hydrologic soil group C/D, carried verbatim. "
        "Drained (the tile-drained CAUV cropland now on the ground) it runs as C; undrained — the "
        "natural condition, and the basis for developed ground that severs the tile — it runs as D "
        "(WS-20 / #1620 resolves which per scenario; this profile no longer pre-collapses it to the "
        "drained C, which understated post-development runoff over 98% of the footprint). This also "
        "CORRECTS the prior [inference] of HSG 'B': the deep Great Miami Buried Valley Aquifer "
        "(glacial outwash sand & gravel, a US-EPA sole-source aquifer the Troy/Piqua well fields "
        "draw on) is well-drained, but the SURFACE till/lacustrine soils that govern the runoff CN "
        "across this Farrington-Rd footprint are the C/D units - the same surface-vs-aquifer "
        "correction found at Urbana (B->C). Full survey in "
        "data/extracted/troy-piqua/bosc-site-footprint.yaml (dominant_hsg)."
    ),
    pre_cover="TODO",  # [open] development land-cover scenario — pending an identified site
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},  # [open] pending the NOAA Atlas-14 pull (onboard corridor-DDF step)
    parcels_relpath="reference/troy-piqua/parcel-assemblage.geojson",  # [open] commit the site's own geometry
    footprint_relpath="extracted/troy-piqua/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/troy-piqua/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/troy-piqua/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/troy-piqua/baseline.yaml",
    rsei_relpath="reference/rsei/troy-piqua/inventory.yaml",
    consumer_energy_relpath="reference/eia/troy-piqua/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/troy-piqua/demand-pressure.yaml",
    grid_relpath="reference/eia/troy-piqua/grid-profile.yaml",
    # [verified footprint-anchored / inference extent] (lat_min, lat_max, lon_min, lon_max) — set
    # once the committed campus footprint landed (#1483, deferred from #1481). Anchored on the J5
    # "Project Klondike" campus (data/reference/troy-piqua/parcel-assemblage.geojson, lat
    # 40.104-40.124 / lon -84.259 to -84.242) and extended NE to span the Piqua Great-Miami
    # manufacturing reach — the RSEI water-relevant cluster (Hobart Brothers filler-metals 40.161/
    # -84.232, Copperweld 40.166/-84.222, French Oil 40.150/-84.255, Hartzell 40.141/-84.269) and
    # the Piqua WWTP receptor. Miami County's RSEI water_pounds are all 0, so the box frames the
    # corridor for the map, not an active water-discharge screen.
    toxic_corridor_bbox=(40.104, 40.168, -84.272, -84.221),
    plant_receiving={
        "piqua-wwtp": (
            # Receiving water named "Upper Great Miami River" (not bare "Great Miami River")
            # so the assimilative screen (watermark.hydrology.assimilative) resolves the
            # reach-specific cited 7Q10 in low-flow-7q10.yaml ("upper great miami river",
            # 24.0 cfs) instead of the bare "great miami river" key, which is the basin-screen's
            # derived Hamilton mainstem proxy (407.67 cfs) and must not stand in for this reach.
            # HUC-8 05080001 = Upper Great Miami (ECHO FRS 110000578919). (#829)
            "Upper Great Miami River",
            # OEPA NPDES 1PD00008 / App. OH0027049 (Piqua WWTP), fact sheet Public Notice
            # 22-006-011 (2022-06-21) — extracted/oepa/troy-piqua/1PD00008.fs.npdes.yaml + …/1PD00008.npdes.yaml.
            # Outfall 001 → Great Miami River (→ Ohio River; HUC-8 05080001); average design flow
            # 8.7 MGD (13.46 cfs), peak hydraulic 22.5 MGD. WLA basis (fact-sheet Stream Flows,
            # printed p.28): GMR above Sidney 7Q10 = 24.0 cfs annual (USGS #03261500, 1927-2021).
            # Reported 2023 actual mean 3.224 MGD (37.1% of design, 0 CSO/exceedances) —
            # data/extracted/troy-piqua/wwtp-oh0027049.dmr.yaml [verified — OEPA fact sheet + ECHO DMR].
            "OEPA NPDES 1PD00008 (OH0027049, Piqua WWTP) → Great Miami River; design 8.7 MGD, "
            "actual ~3.224 MGD (2023 DMR); fact-sheet 7Q10 24.0 cfs (GMR above Sidney, USGS 03261500) "
            "— data/extracted/oepa/troy-piqua/1PD00008.fs.npdes.yaml [verified]",
        ),
    },
    abstraction_gage="03262700",  # [verified] Great Miami River at Troy OH
    supply_gage_primary="03262700",  # [verified] Great Miami River at Troy
    supply_gage_secondary="03262500",  # [verified] Great Miami River at Piqua (the upstream reach)
    # [derived] LP3 7Q10 at USGS 03262700 (Great Miami River at Troy OH, 44 yr 1980-2024) —
    # conservative abstraction screen floor and the receiving-reach denominator for the Troy/Piqua
    # WWTP assimilative screen. The Piqua WWTP fact sheet (1PD00008, #828) is now in-corpus; its
    # WLA cites a GMR-above-Sidney 7Q10 of 24.0 cfs at USGS 03261500 (upstream of the Piqua outfall),
    # the conservative regulatory receptor — the Troy-gage LP3 value below stays the local passby floor.
    passby_primary_cfs=44.75,
    passby_secondary_cfs=0.0,  # [open] Great Miami at Piqua (03262500) daily record starts 2012 (<20 yr) — no derived 7Q10; passby pending
    # facility CONFIRMED (#1482) — "Project Klondike" (J5 LLC dba Shaytura LLC), Piqua I-75
    # Business & Industrial Park, disclosed on the City of Piqua's project page + approved by
    # the Piqua City Commission 4-0 on 2025-11-03. This is a SITE-PLAN-grounded facility, not an
    # air-permit one (contrast Lima / Fort Wayne): the disclosed non-power attributes (type /
    # 700k sqft / ~$1B) are populated, but the MW load is NOT disclosed — it is a floor-area
    # SCREENING bracket ([inference], see it_load_citation), never presented as a disclosure.
    # The later two-building dry design remains in conflict with the water agreement.
    facilities=(
        SiteFacility(
            name="Project Klondike",
            hb176=HB176Assessment(
                as_of="2027-01-02",
                incentive=(
                    "Piqua's signed financing documents point to a pre-cutoff deal. Tax increment "
                    "financing applies to the increase in value after the reinvestment exemption. "
                    "Adding both percentages would double count value."
                ),
                outstanding=(
                    "January 23, 2026 is an effective date. Signatures span multiple dates. "
                    "Verify the original exemption legislation and who owes each tier of the "
                    "service payments."
                ),
                geography=(
                    "Use the J5 project boundary in Piqua. Separate the host city from the wider "
                    "Miami County water service area."
                ),
                environment=(
                    "The sewer agreement reserves up to one million gallons daily and 250 million "
                    "annually. Compare meter records to each limit separately. Neither limit is "
                    "measured cooling flow."
                ),
                analysis_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/research/ohio-hb176-2027-01-02/findings.md#project-klondike"
                ),
                records_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/extracted/troy-piqua/data-centers.md"
                ),
            ),
            infrastructure=CampusInfrastructure(
                instrument="executed_utility_agreement",
                party="J5 LLC",
                metric="Reserved water capacity",
                quantity=2000000,
                unit="gal/day",
                citation="City of Piqua and J5, January 23, 2026 water agreement, section 3(a) and Exhibit B",
                source_url="https://piquaoh.gov/DocumentCenter/View/3717",
                scope="Tier II includes Tier I. The annual ceiling is 500 million gallons. The reservation does not measure use or specify cooling.",
            ),
            project_points=(
                ProjectPoint(
                    latitude=40.113282,
                    longitude=-84.251579,
                    citation="[verified] Ohio EPA · Project Klondike, wetland authorization 262358W, p. 1, document 4003729",
                ),
            ),
            map_boundary=FacilityBoundary(
                basis="holding",
                identifiers=("N44-101770", "N44-101834", "N44-101846"),
                citation="[reference] Miami County Auditor · J5 LLC parcels",
            ),
            status=FacilityLifecycle.CONFIRMED,  # approved 4-0 2025-11-03; MW load still [open] (#1482)
            operator="J5 LLC dba Shaytura LLC (developer of record)",
            operator_citation=(
                "[verified] City of Piqua project page (piquaoh.gov/1673); approved by the Piqua City "
                "Commission 4-0 on 2025-11-03. J5 LLC dba Shaytura LLC is the party to every "
                "instrument. The company behind it is Meta: the City's page says the company 'secured "
                "site entitlements as J5 LLC' until it announced the project, under the heading 'Meta "
                "Project Information' (read 2026-12-26), and Meta's own fact sheet calls it 'Proposed "
                "Meta Data Center Project in Piqua' [verified as both parties' statements]. No held "
                "instrument or corporate filing shows who owns J5 LLC, so that stays [open]."
            ),
            # end_use left [open] — Meta is named, but no source states the workload archetype.
            load_scope=(
                "two buildings in the city's 700,000 sq ft estimate. J5's February filing describes "
                "four data center buildings without a floor area for each (Ohio EPA 4002783, §2C)"
            ),
            it_load_mw=_TROY_PIQUA_LOAD.central,  # [inference] SCREENING central (MW-midpoint); see it_load_citation
            it_load_low_mw=_TROY_PIQUA_LOAD.low,  # 700k sqft x 75 W/sqft whole-building IT density (low)
            it_load_high_mw=_TROY_PIQUA_LOAD.high,  # 700k sqft x 250 W/sqft whole-building IT density (high)
            it_load_source=ItLoadGrounding.SCREENING,
            it_load_citation=(
                "[inference] SCREENING bracket — NOT a disclosure; the disclosed interconnection/"
                "air-permit MW stays [open] (a direct OEPA eSuite/DAPC search for 'J5 LLC' / "
                "'Shaytura LLC' / the Farrington Road address found no PTI filing, confirmed-negative "
                "as of 2026-07-11). Derived from the disclosed 700,000 sq ft gross floor area (two "
                "~350,000 sq ft buildings; City of Piqua project page piquaoh.gov/1673, approved by "
                "the Piqua City Commission 4-0 on 2025-11-03) x the same whole-building IT "
                "power-density screening band used elsewhere in the network (75-250 W/sq ft, the "
                "Urbana Technology Hub precedent, #1327): 52.5 MW low, ~113.8 MW central (MW-midpoint), "
                "175 MW high (watermark.facility.screening — #1641 D2). The July 7 minutes link dry "
                "cooling to two buildings but disclose no IT density. A candidate-site tracker (ryangrissinger.com, "
                "OH-DC-0028) reports ~180 MW peak IT for the initial two buildings — [reported], not "
                "officially disclosed (the City page and Data Center Dynamics state capacity figures "
                "'weren't shared') — sitting just above (~3%) the top of this screening bracket, "
                "within the screening estimate's uncertainty (a ~3% gap, not rounding), not a "
                "reconciliation. Replace "
                "with the disclosed load when an air permit or a grid filing that names this campus "
                "surfaces it. PJM need Dayton-2025-007 (Eldean Substation, Piqua) asks for 1,400 MW by "
                "05/2033. [verified] AES Ohio's J5 agreement (FERC ER27-852, 20261217-5158, "
                "public Attachment B, pp. 32-33) matches the Concord and Brown substations and "
                "three 138 kV and six 345 kV customer feeds [inference]. The maximum capacity "
                "is redacted on p. 36. The PJM figure is a "
                "total grid request, so it is not adopted here (lead CAMPUS-LOAD). The AES Ohio "
                "franchise ordinance (O-7-26), once expected to carry a load "
                "schedule, is now held and states no MW; the 10 MW in the 2026-08-03 Electric "
                "Services Agreement is construction power only."
            ),
            # No disclosed gensets or air permit (site-plan-grounded) → genset/backup basis and the
            # air-dispatch fleet model are absent; genset_count/genset_mw/air_permit_citation stay None.
            facility_type='data-center campus ("Project Klondike"; developer of record J5 LLC dba Shaytura LLC)',  # [verified]
            gross_floor_area_sqft=700_000,  # [verified] two ~350,000 sq ft buildings
            disclosed_investment_usd=1_000_000_000,  # [verified] "$1 billion plus" fixed-asset investment
            disclosure_citation=(
                "[verified] J5's February 11 filing describes four data center buildings, six "
                "generator pads, one utility substation and three data center substations on "
                "about 577 acres (Ohio EPA 4002783, §2C). Pads do not give an engine count. "
                "The city's smaller building count is the scope of the floor-area screen. "
                "[verified] Disclosed on the City of Piqua's official project page "
                "(piquaoh.gov/1673/Data-Center-Project); approved by the Piqua City Commission 4-0 on "
                "2025-11-03 (emergency resolution, three readings waived); Data Center Dynamics 'Data "
                "center project coming to Piqua, Ohio'; Miami Valley Today commission coverage. Two "
                "~350,000 sq ft buildings (~700,000 sq ft total), '$1 billion plus' fixed-asset "
                "investment plus ~$76M developer-funded utility infrastructure, in the Piqua I-75 "
                "Business & Industrial Park. The Miami County auditor pull (#1483) shows the "
                "developer-owned campus is ~607.8 ac (three parcels deeded to J5 LLC, purchased "
                "2025-12-24 for $62.23M; data/reference/troy-piqua/parcel-assemblage.geojson) — a "
                "NESTED SCOPE within the ~1,026-ac cumulative annexation record (2022-2025) and the "
                "~1,200-ac whole business park, not a fourth-parcel gap (reconciliation in "
                "data/extracted/troy-piqua/bosc-site-footprint.yaml). See "
                "data/extracted/troy-piqua/data-centers.md."
            ),
            # The July minutes specify the same two buildings as the floor-area screen.
            # Retain the executed agreement as a separate reservation conflict (#1486).
            cooling_model=CoolingModelType.CLOSED_LOOP_DRY,
            cooling_model_source="reference",
            cooling_model_citation=(
                "[reference] Piqua Land Co. described two dry-cooled buildings with mostly "
                "domestic water use (July 7, 2026 commission minutes, July 21 packet, pp. 13-14). "
                "Meta describes a closed loop with dry coolers. [inference] Model only those "
                "two buildings. The other two in the wetland filing and peak makeup remain open. "
                "[verified] The January 23 water agreement anticipates evaporation and cooling "
                "discharge (sections 6(f), 2(d)). Its 2 MGD water and 1 MGD wastewater "
                "reservations remain in conflict with the design claim. The 6 MGD booster "
                "serves a shared pressure zone (December 22 packet, p. 88). Neither capacity "
                "measures use. See data/extracted/troy-piqua/data-centers.md."
            ),
        ),
        _treatment_works(
            "City of Piqua wastewater treatment works",
            "City of Piqua",
            "1PD00008*WD",
            "OH0027049",
            "oepa/troy-piqua/1PD00008.npdes.yaml",
            point=ProjectPoint(
                latitude=40.13699,
                longitude=-84.238441,
                citation="[reference] EPA ECHO facility location for OH0027049, "
                "data/reference/echo/great-miami-wwtp.potw.yaml.",
            ),
        ),
    ),
    serving_utility_citation=(  # confirmed for #830 (primary EIA-861 2024 file + the franchise ordinance)
        "EIA-861 2024: Miami County, OH is served by two utilities, both confirmed against the "
        "2024 bulk file's Sales_Ult_Cust + Service_Territory sheets — Dayton Power & Light Co "
        "(AES Ohio, #4922, Investor Owned; a full-form filer whose territory spans 24 OH counties "
        "incl. Miami) is the county-dominant IOU (Troy + most of the county), and the City of "
        "Piqua - (OH) (#15095, Municipal, an AMP member) serves the City of Piqua. Pinned to "
        "DP&L #4922: it is both the county-dominant IOU AND the campus's disclosed intended "
        "LONG-TERM serving utility — Piqua Ordinance O-7-26, passed 4-1 on 2026-08-18, grants AES "
        "Ohio a 30-year limited franchise to serve the J5 LLC campus only [verified: signed "
        "ordinance]. It is void unless AES Ohio accepted in writing within 60 days, and no "
        "acceptance is held [open]. The Piqua muni supplies only temporary construction power, up "
        "to 10 MW, under the Electric Services Agreement of 2026-08-03 [verified: executed "
        "agreement]. The #830 "
        "'municipal EIA-861S short-form' watch resolves NEGATIVE: Piqua #15095 files the FULL "
        "EIA-861 form (present in Sales_Ult_Cust — 10,943 customers, 281,641 MWh 2024; ABSENT from "
        "Short_Form_2024), so neither the backdrop nor the campus load basis rides the short-form "
        "path. The county geographic muni/IOU boundary split is [inference]; the #4922 pin and both "
        "utility identities/forms are [verified]. Both instruments are read in "
        "data/extracted/troy-piqua/city-commission/."
    ),
    lmp_usd_mwh=46.42,  # connector-sourced DAY-zone 2025 day-ahead annual mean [verified]
    lmp_citation=(
        "PJM Data Miner 2 da_hrl_lmps, DAY zone (pnode 34508503), 2025 day-ahead annual mean "
        "$46.42/MWh (8760 h); connector-sourced 2026-07-01 (watermark lmp) — AES Ohio (DP&L) "
        "territory, Miami County, OH; Piqua muni on AMP (same DAY wholesale zone) [verified]"
    ),
    lmp_pnode_id=34508503,  # [verified] PJM DAY zone (AES Ohio / Dayton Power & Light)
    lmp_pnode_name="DAY",
    county_name="Miami County, OH",  # [verified]
    # Corpus scope (#1484): the OEPA document extractions mirror the source tree under
    # oepa/troy-piqua/ (like the docs at data/documents/oepa/troy-piqua/), so that prefix must
    # reach this site — else the Piqua WWTP permit + fact sheet orphan out of its
    # record/timeline/entities and leak into Lima's whole-tree corpus. It was enumerated here
    # until #1405 made the eponymous nesting derivable for every site at once.
)


# The UPPER-UPPER Great Miami node (Shelby County) — the next mainstem city UPSTREAM of Troy/Piqua
# (#475): headwaters (Indian Lake) -> Sidney -> Piqua -> Troy -> Dayton, on I-75. Same upper Great
# Miami buried-valley sole-source aquifer as Troy/Piqua (groundwater-dominated HSG A/B), and a
# compressor/refrigeration-manufacturing town (Emerson/Copeland HQ) — the upstream sibling of the
# Troy/Piqua manufacturing reach. Tracking -> onboarding (#481 / epic #440).
_SIDNEY = SiteProfile(
    slug="sidney",
    basin="great-miami",  # [verified] upper Great Miami River → Ohio River (HUC-8 05080001)
    nwis_sites=[
        "03261500",  # [verified] Great Miami River at Sidney OH (the at-site mainstem reach)
        "03262000",  # [verified] Loramie Creek at Lockington OH (the major local tributary; Lockington dam)
        "03261950",  # [verified] Loramie Creek near Newport OH (upstream Loramie tributary)
    ],
    nasa_power_lat=40.2842,  # [verified] Sidney, OH city centroid (40deg17'03"N 84deg09'21"W)
    nasa_power_lon=-84.1558,
    # [derived] AERMET stations — owed since the facility carries a genset fleet (draft PTI
    # P0141118). Nearest to the facility anchor with a full 2023 record, per
    # data/reference/air/sidney/met-stations.yaml: Dayton International (KDAY, 40.5 km — two
    # nearer stations were passed over for 2023 recovery below AERMET's floor) + the
    # Wilmington, OH radiosonde (ILN, 99.5 km). Representativeness is [open].
    air_surface_station="724290-93815",
    air_upperair_station="USM00072426",
    rsei_fips="39149",  # [verified] Shelby County, OH
    econ_fips="39149",
    eia861_utility_number=4922,  # Dayton Power & Light (AES Ohio) — EIA-861 2024 Service_Territory, Shelby Co [verified] (not 'City of Shelby' #17043, a Richland-Co muni)
    parcels_url=(  # [verified] Shelby County Engineer's Office AGOL — auditor CAMA + geometry (#1379)
        "https://services6.arcgis.com/fzPZZJiNVtryYcsC/arcgis/rest/services/Parcels/FeatureServer/0"
    ),
    zoning_url=(  # [verified] City of Sidney GIS zoning districts (polygon-only; city limits only)
        "https://cama.shelbycountyauditors.com/arcgis/rest/services/City_of_Sidney/"
        "SidneyGIS_AllLayers/MapServer/270"
    ),
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28)
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    hydro_utm_epsg=32616,  # [verified] UTM 16N (Sidney ~84.16 degW; zone 16 spans 90-84 degW) — NOT zone 17
    # #1379: was the OGRIP statewide substitute, which for Shelby is owner-redacted AND a
    # 2023-05-23 extract — it predates the whole Project Galaxy transfer and can name no grantee.
    # The county engineer's own layer carries the full auditor CAMA (owner / deed / conveyance).
    gis_parcel=SHELBY_PARCEL_SCHEMA,
    gis_zoning=SIDNEY_ZONING_SCHEMA,
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "sidney-gis"}),
    design_lat=40.2842,  # [verified] Sidney centroid = NOAA Atlas-14 point
    design_lon=-84.1558,
    # #1999: the meeting keywords that put a Project Galaxy item in this site's corridor. Each is
    # an ASSERTION OF RELEVANCE and is cited (#1839), and each must be a slug `keywords.scan_text`
    # can actually emit — `corridor_subjects` is matched against its fixed vocabulary, not against
    # free text.
    #   datacenter    — the City's own page is titled "Proposed Data Center FAQ" (sidneyoh.com/526)
    #                   and every committed instrument names the use.
    #   tax_abatement — the CRA abatement is the vehicle: Res. 69-25 designates the area, 80-25
    #                   authorizes the agreement, 81-25/82-25 divide the proceeds with the two
    #                   school boards. It is what Council actually voted on.
    #   annexation    — the campus parcel's zoning/corporate status is a documented CURRENCY GAP
    #                   (#1379): the City's own annexation layer stops at Ord. A-3145 (2023-08-28)
    #                   while the auditor's TY2025 tax district already places the parcel inside
    #                   the corporate limits. The ordinance that closes it is a council item.
    # ⚠️ `amazon` is deliberately OMITTED even though it is the permittee on every instrument:
    # `keywords.py` classes it an AMBIGUOUS name that stays in the searchable index `hits` and
    # never in `subjects`. Overriding that here would make every mention of the retailer
    # corridor-relevant. `project_galaxy` is not in the vocabulary and is not added: in Ohio EPA's
    # records that name belongs to a DIFFERENT Amazon campus in Fayette County.
    corridor_subjects=("datacenter", "tax_abatement", "annexation"),
    corridor_name="Upper Great Miami headwaters corridor",  # [inference] the Sidney mainstem reach (I-75)
    dominant_hsg="D",  # [verified] SSURGO over the committed campus footprint (#1379) — see citation
    hsg_citation=(
        "[verified] USDA NRCS SSURGO via Soil Data Access, 8x8 grid sample (64 interior points) "
        "over data/reference/sidney/parcel-assemblage.geojson - the AWS Project Galaxy campus "
        "parcel 26-03-201-002 (watermark.hydrology.connectors.ssurgo.dominant_hsg, grid_n=8, "
        "2026-07-31): D 62 pts (96.9%) + C/D 2 pts (3.1%). A SINGLE group, so the drained-vs-"
        "undrained switch is inert here. Dominant map units: Blount silt loam, end moraine, 2-4% "
        "slopes (mukey 2765022) and Glynwood silt loam, end moraine, 2-6% slopes (mukey 2856692), "
        "both HSG D. This REPLACES the prior [inference] of HSG 'B' and its reasoning: that "
        "argued from the Great Miami Buried Valley sole-source aquifer (glacial outwash sand & "
        "gravel, well-drained), which is true of the Sidney WELL FIELD but not of this campus - "
        "the site sits ~2 mi west of the valley on the Wisconsinan END MORAINE, whose till "
        "surface governs the runoff CN. Same surface-vs-aquifer correction as Urbana (B->C) and "
        "Troy-Piqua (B->C/D), sharper here because the ground is moraine, not valley fill. "
        "See data/extracted/sidney/bosc-site-footprint.yaml"
    ),
    # [verified] pre-development cover from the auditor CAMA land use across the campus and its
    # five pre-consolidation predecessors - 110/111 'Agr-CAUV' + 101 'Agr-Cash-Grain Farm', i.e.
    # CAUV row crop (the campus parcel is still land use 110 today). post/developed_pervious are
    # the network's standard screening pair (NLCD 24 high-intensity + NLCD 21 developed open
    # space): AWS has disclosed NO floor area or site plan for Project Galaxy, so these are
    # `source: assumption`-grade until the Rule-5 SWPPP / site plan lands (#1380).
    pre_cover="cropland",
    post_cover="developed_campus",
    developed_pervious_cover="open_space",
    # [reference] The 24-hr row of this site's OWN committed corridor DDF,
    # data/reference/hydrology/sidney/atlas14-corridor-ddf.yaml (NOAA Atlas-14 PDS point query at
    # 40.2842/-84.1558, the design_lat/lon above) — transcribed here so `stormwater._resolve_storm`
    # has an offline depth for this site instead of failing. #1996 closed the "[open] pending the
    # NOAA Atlas-14 pull" this carried: the onboard corridor-DDF step had already run and the
    # committed table was sitting unread, because _resolve_storm reads only this dict (unlike
    # roundabout._storm_depths, which reads the DDF first and falls back to here).
    # ⚠️ FIVE return periods, not the ten Lima and the other peers carry. The corridor-DDF pull
    # captures 2/10/25/50/100-yr only; 1/5/200/500/1000-yr are NOT in it and are deliberately NOT
    # interpolated — a request for one still fails loudly naming the missing (site, return period)
    # key, which is the #1604 rule. Everything the stormwater chain actually asks for is here: the
    # 2-yr channel-forming surrogate (tier0-parameters.yaml), the 25-yr design storm and the
    # 10/25/100-yr discharge set.
    noaa_fallback_24h_depth_in={
        2: 2.63,
        10: 3.73,
        25: 4.44,
        50: 5.03,
        100: 5.66,
    },
    # [verified] committed #1379 — the single consolidated parcel 26-03-201-002 deeded to Amazon
    # Data Services, Inc. (243.092 ac CAMA / 235.468 ac planar) + its footprint record.
    parcels_relpath="reference/sidney/parcel-assemblage.geojson",
    footprint_relpath="extracted/sidney/bosc-site-footprint.yaml",
    climatology_relpath="reference/hydrology/sidney/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/sidney/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/sidney/baseline.yaml",
    rsei_relpath="reference/rsei/sidney/inventory.yaml",
    consumer_energy_relpath="reference/eia/sidney/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/sidney/demand-pressure.yaml",
    grid_relpath="reference/eia/sidney/grid-profile.yaml",
    # [inference] the Sidney manufacturing reach: Emerson Climate Technologies (1675 W Campbell Rd,
    # 40.280/-84.182) + Copeland Shelby Mfg (320 Adams St, 40.289/-84.152) + Copeland Condensing
    # Unit Div. (756 S Brooklyn Ave, 40.277/-84.148), the three Emerson Electric subsidiaries that
    # anchor Sidney's compressor/refrigeration complex. Box extends to cover the adjacent heavy-
    # industrial cluster (Thermoseal, American Trim, ITW Food Equipment, Reliable Castings,
    # Mechanical Galv-Plating, Ross Aluminum Castings, LEROI, Masland, NORCOLD, Stolle);
    # excludes Anna Engine Plant (~40.37) and GKN/Airstream (~40.44) in Anna/Jackson Center,
    # and Ross Aluminum Avon Div (~40.253) south of Sidney proper. (lat_min, lat_max, lon_min, lon_max)
    toxic_corridor_bbox=(40.268, 40.308, -84.210, -84.140),
    # #1995: the display name is "Great Miami River"; the CITED reach this site screens against is
    # the permit-scoped entry #1992 added — 24.0 cfs annual 7Q10, bound to OH0027421 / 1PD00009.
    # The bare river key resolves to the basin screen's derived Hamilton mainstem proxy (407.67
    # cfs), so without this the scenario either screened against ~17x the dilution this outfall
    # has or, as it actually did, reported no committed 7Q10 at all. Same key routing.yaml uses.
    receiving_low_flow_key="Great Miami River (Sidney WWTP outfall, RM 128.68)",
    plant_receiving={
        "sidney-wwtp": (
            "Great Miami River",
            # Permit-sourced since #1383: Ohio EPA 1PD00009*SD (application OH0027421), City of
            # Sidney WWTP, 1091 Children's Home Road; outfall 1PD00009001 → Great Miami River at
            # RM 128.68; average design 7.0 MGD, peak hydraulic 13.5 MGD; effective 2023-01-01,
            # expires 2027-12-31 (renewal due ~2027-07-04). Serves Sidney, Port Jefferson, the
            # Mill Creek Subdivision and the Honda of America plant at Anna; allocated jointly
            # with the Piqua and Troy WWTPs as interactive dischargers. The #833 "fact sheet
            # pending" note is discharged — the fact sheet is committed and read.
            "Ohio EPA NPDES 1PD00009*SD / OH0027421 (City of Sidney WWTP) → Great Miami River "
            "at RM 128.68; average design 7.0 MGD (peak hydraulic 13.5 MGD), actual ~4.01 MGD "
            "(2023 DMR, MO AVG mean) — data/extracted/oepa/sidney/1PD00009.npdes.yaml + "
            "data/extracted/sidney/wwtp-oh0027421.dmr.yaml [verified — permit + ECHO]",
        ),
    },
    abstraction_gage="03261500",  # [verified] Great Miami River at Sidney OH
    supply_gage_primary="03261500",  # [verified] Great Miami River at Sidney
    supply_gage_secondary="03262000",  # [verified] Loramie Creek at Lockington (the major local tributary)
    # [verified] CITED regulatory stream design flow, not a BOSC derivation (#1383). Ohio EPA's
    # "Fact Sheet for NPDES Permit Renewal, City of Sidney WWTP, 2022" (permit 1PD00009*SD,
    # application OH0027421), Table 14 "Instream Conditions and Discharger Flow", p.32:
    # Great Miami River above Sidney, annual 7Q10 = 24.0 cfs (USGS 03261500, 1927-2021); the
    # same table gives annual 1Q10 19.4, summer 30Q10 29.0, harmonic mean 119.2 cfs. This
    # SUPERSEDES the 30.95 cfs placeholder carried here since onboarding, which was a BOSC LP3
    # derivation over 1980-2024 explicitly held "pending the OEPA NPDES fact sheet" (#833) — the
    # regulator's long-record value is 22% lower, so the placeholder was the more permissive of
    # the two. Source bytes: data/documents/oepa/sidney/1PD00009.c43b66fd.pdf; structured read
    # data/extracted/oepa/sidney/1PD00009.npdes.yaml.
    passby_primary_cfs=24.0,
    # [verified] same Table 14: Loramie Creek at Mouth, annual 7Q10 = 3.43 cfs (USGS 03262000,
    # 1916-2020). Closes the [open] that carried 0.0 with a derived 3.55 cfs noted alongside —
    # the derivation corroborates the cited value within 3.5%.
    passby_secondary_cfs=3.43,
    # The draft fleet sizes a backup-based IT estimate. The city agreement supplies
    # water projections independently of Amazon's seasonal cooling description.
    facilities=(
        SiteFacility(
            # Ohio EPA's own name for it. The local codename "Project Galaxy" is deliberately
            # NOT in the published identity: on the agency's record that name belongs to a
            # DIFFERENT Amazon campus in Fayette County (#1383), so publishing it as this site's
            # primary_name would broadcast the collision the register exists to prevent. It is
            # kept, with its caveat, in facility_type / disclosure_citation and the register.
            name="AWS Sidney Data Center Campus",
            hb176=HB176Assessment(
                as_of="2027-01-02",
                incentive=(
                    "Sidney's Resolution 80-25 authorized a 100% exemption for 30 years per "
                    "building in October 2025. The infrastructure condition points to April 2026. "
                    "Both dates precede the anticipated cutoff."
                ),
                outstanding=(
                    "Check the 2035 building start limit and 2065 end date. Resolution 81-25 "
                    "separates a $4 million initial payment from a $46 million payment cap. Test "
                    "the owner and recipient under the ordinary agreement rule."
                ),
                geography=(
                    "Match Amazon's qualifying buildings in Sidney to the city and overlapping "
                    "school districts. The school compensation split does not determine homeowner "
                    "eligibility."
                ),
                environment=(
                    "Separate annual cooling withdrawal from consumption. Compare hot-day "
                    "evaporative operation with metered deliveries and returns. Exclude unrelated "
                    "Project Galaxy permits."
                ),
                analysis_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/research/ohio-hb176-2027-01-02/findings.md#cmh-232"
                ),
                records_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/extracted/sidney/data-centers.md"
                ),
            ),
            project_points=(
                ProjectPoint(
                    latitude=40.26920527,
                    longitude=-84.19566214,
                    citation="[verified] Ohio EPA · Stormwater notice of intent 1GC10596, document 3931140",
                ),
                ProjectPoint(
                    latitude=40.266278,
                    longitude=-84.194246,
                    citation="[verified] Ohio EPA · §401 application DSW401251911W, document 3935117",
                ),
            ),
            map_boundary=FacilityBoundary(
                basis="holding",
                identifiers=("26-03-201-002",),
                citation="[reference] Shelby County Auditor · Amazon Data Services, consolidated lot 7658",
            ),
            # Pinned rather than minted from `name` (`_fill_key`). This key is a ROUTE segment
            # (`/study/f/<facility-key>/…`) and a cross-feed join, so it must not move when the
            # display name is edited — which it just did. CMH-232 is Amazon Data Services' own
            # project identifier on its Ohio EPA §401 filings: stable, machine-readable, and free
            # of the codename collision.
            key="cmh-232",
            status=FacilityLifecycle.CONSTRUCTION,  # grading permit signed 2026-05-15; groundbreaking ~Jan 2026
            operator="Amazon Web Services, Inc. (operator); Amazon Data Services, Inc. (developer)",
            operator_citation=(
                "[verified] City of Sidney FAQ (sidneyoh.com/526) + Data Center Dynamics (Oct 2025) — "
                "Amazon's $3B campus, locally called 'Project Galaxy'; grading permit signed "
                "2026-05-15 (#1380 — the permit's own signature block; 5-14-2026 is the City's "
                "upload FILENAME, which is not evidence of a date). Ohio EPA permits it as "
                "'Sidney Data Center Campus' / 'CMH-232' "
                "(#1383) — the codename is not a search key, see disclosure_citation."
            ),
            end_use=DcEndUse.HYPERSCALE,
            end_use_citation=(
                "[verified] hyperscale data-center campus — Amazon Web Services (public disclosure)."
            ),
            # THE FLEET, from Ohio EPA draft air PTI P0141118 (eDoc 4330768, action date
            # 2026-11-09) — a DRAFT. Grounding on it was a deliberate choice made after the
            # 2026-12-18 pass found it (#1998): the draft is an agency instrument and names a
            # fleet, which the investment screen this replaced never could. What it is NOT is an
            # issued permit, and a final can differ from its draft, so every field below is
            # graded to that and the rating carries `DRAFT_PENDING`, not Lima's `DRAFT_ONLY`.
            #
            # The draft lists 190 emergency generators. The model takes one count x one rating,
            # so — Lima's precedent, which carries its 114 hall gensets and leaves the smaller
            # HUBGEN out — `genset_count` is the 184 units the draft rates at 2.75 MW (132 MTU,
            # P001-P112 + P165-P184; 52 Caterpillar, P113-P164). The six smaller units (P185 at
            # 0.40 MW, P186 at 0.25 MW, P187-P190 at 1.60 MW each; 7.05 MW together) are named
            # in the citation and excluded from the product. Restating the count as 190 would
            # multiply six engines by a rating the draft does not give them.
            equipment=PermitEquipment(
                record="oepa/sidney/4330768.epa.yaml",
                generators=190,
                generator_groups={"Group 1 · MTU": 132, "Group 2 · Cat": 52, "Smaller units": 6},
                towers=None,
                scope="The draft lists 184 generators at 2.75 MW and six smaller units. The final permit may differ.",
            ),
            genset_count=184,  # [verified: draft] 132 + 52 units rated 2.75 MW (eDoc 4330768)
            genset_mw=2.75,  # [verified: draft] stated per-engine rating, both 2.75 MW groups
            genset_rating_basis=GensetRatingBasis.DRAFT_PENDING,
            # No genset_total_mw: the draft states no fleet total. 184 x 2.75 = 506 MW is this
            # profile's arithmetic (513.05 MW with the six smaller units), so a consumer derives
            # it and must label it derived — never [verified].
            #
            # IT load — [inference], the network's N+1 convention applied to the 506 MW above
            # (Lima: 275 central / 250-300 over ~313 MW backup, i.e. ~0.88 with a 0.80-0.96 band).
            # The draft carries NO load figure; these three numbers are derived, not read.
            # ⚠️ They sit ABOVE the $3B investment screen this replaced (~150-353 MW, ~251
            # central). The two are different inferences from different records and are not
            # reconciled here: a draft fleet can be sized for full build-out or carry redundancy
            # beyond N+1 (either would put the real load below this band), and a capex screen
            # over an announced figure can run low. The divergence is reported, not smoothed.
            it_load_mw=445.0,  # [inference] ~0.88 x 506 MW
            it_load_low_mw=405.0,  # [inference] ~0.80 x 506 MW
            it_load_high_mw=485.0,  # [inference] ~0.96 x 506 MW
            air_permit_citation=(
                "[verified: draft] Ohio EPA DRAFT air Permit-to-Install P0141118 (eDocument "
                "4330768, action date 2026-11-09; facility ID 0375015024, application A0082227, "
                "'CMH232 Campus'), committed data/extracted/oepa/sidney/4330768.epa.yaml. A DRAFT: "
                "public hearing 2026-12-15, comment period closed 2026-12-18, and NO final permit "
                "had issued when this was written — a final can differ from its draft, and at "
                "Lima the issued permit redacted the per-engine rating its draft stated. The "
                "draft lists 190 emergency generators fired on ULSD or HVO: 132 MTU units at "
                "2.75 MW (P001-P112, P165-P184) and 52 Caterpillar units at 2.75 MW (P113-P164) "
                "— the 184 carried as genset_count — plus six smaller units not in that product "
                "(P185 0.40 MW, P186 0.25 MW, P187-P190 1.60 MW each). It states no fleet total "
                "and NO operating or IT load: 506 MW (184 x 2.75) and the 405-485 MW IT band "
                "(central 445) are [inference], the latter by the network's N+1 convention "
                "(IT ~0.88 x backup, Lima's 275/313). That band sits above the ~150-353 MW "
                "investment screen it replaced ($3B over a ~$8.5-20M per MW-IT [reference] cost "
                "norm; watermark.facility.screening); the two are not reconciled. Also on the "
                "draft and unresolved: the facility-wide NOx cap is stated twice, as 164.0 and as "
                "165.0 tons per rolling 12 months; the printed address is 2852 W Millcreek Rd, "
                "which matches no situs elsewhere in this record; and the applicant's legal "
                "person is not established by the extraction ([open]). The air program files "
                "this campus as 'CMH232 Campus' (no hyphen); the 401 program files it 'CMH-232'. "
                "Re-read against the FINAL when it issues and regrade genset_rating_basis from "
                "what the final states. See data/extracted/sidney/regulatory-watch.yaml."
            ),
            # air_permit_relpath stays None (Fort Wayne's posture): the permit-basis air model
            # reads Lima's extraction shape (per-engine lb/hr rate groups), and wiring a DRAFT's
            # limits in as permit caps is a separate decision for the final.
            facility_type=(
                'hyperscale data-center campus (Ohio EPA: "Sidney Data Center Campus" / "CMH-232"; '
                'locally "Project Galaxy"; operator Amazon Web Services, Inc.; '
                "developer Amazon Data Services, Inc.) — under construction"
            ),  # [verified] operator/developer + status
            # gross_floor_area_sqft = [open]: AWS has disclosed no building size for this campus.
            disclosed_investment_usd=3_000_000_000,  # [verified] $3 billion campus (DCD Oct 2025; sidneyoh.com/526)
            disclosure_citation=(
                "[verified] City of Sidney FAQ (sidneyoh.com/526/Proposed-Data-Center-FAQ) + Data "
                "Center Dynamics 'Amazon secures tax break for $3bn data center campus in Sidney, "
                "Ohio' (Oct 2025). Amazon Data Services, Inc. (developer) / Amazon Web Services, Inc. "
                "(operator); $3B campus at 2388 W. Millcreek Road (NW corner of Vandemark & Millcreek "
                "Roads), Sidney — the address AS DISCLOSED; that situs was retired by the "
                "Consolidation Plat (V37 P50), whose LOT NUMBER does not reconcile across the "
                "record — this line's 7658 against the 7647 the City's own Res. 14-26 states in "
                "accepting the plat, against the 7646/7647/7648 the Development Agreement's "
                "Exhibit A recites for the three deeds (#1998, [open]). The parcel of record is "
                "now 26-03-201-002, situs "
                "1151 S Vandemark Rd (#1379). Status: UNDER CONSTRUCTION — grading permit signed "
                "2026-05-15, "
                "groundbreaking ~January 2026, site plan under City-staff review as of June 2026; "
                "operations target 2028-12-31 (CRA Agreement 80-25 deadline). ~75 long-term jobs by "
                "2030 / $6.75M annual payroll. INCENTIVE TERMS RESTATED FROM THE EXECUTED "
                "INSTRUMENTS (#1380 — the three figures below were carried here from the FAQ and an "
                "advocacy site, and all three were wrong): the CRA was ESTABLISHED city-wide by "
                "Resolution 84-22, adopted 2022-10-10 (ODOD #149-72424-06), and EXPANDED by "
                "Resolution 69-25, adopted 2025-09-08, which also added the 30-year megaproject "
                "tier its §4 had never carried — there is no 'Res. 18-25 of October 2025', which is "
                "why it was never findable, and 69-25 is not itself the designating act (#1998; "
                "this line said it was until both instruments were read). The abatement agreement is "
                "Res. 80-25 of 2025-10-27, 30-yr 100% real-property, per Building, with no "
                "exemption commencing after TY2035 or extending past TY2065. The PILOT is capped at "
                "$46,000,000 over 14 years (CRA Agreement Sec. 7(b) + Exhibit E) PLUS a separate "
                "one-time $4,000,000 initial payment (Sec. 8) — together the '$50M' the press "
                "reported, but never '$50M over 15 years'; the schools' half divides $21,220,529 "
                "SCSD / $3,779,471 UVCC, not '$25M to Sidney'. Up to $8.0M AWS Millcreek Road "
                "reconstruction (Res 27-26, "
                "adopted 2026-04-27). Structured read: data/extracted/sidney/"
                "incentive-instruments.yaml (`corrections_to_the_register`). "
                "SITE EXTENT now permit-sourced (#1383): Amazon Data Services' "
                "own Ohio EPA filings state 236.7 acres 'of agricultural and residential land' "
                "converted (401 application, project name CMH-232) and 230.7 acres of total land "
                "disturbance (construction-stormwater NOI); coverage 1GC10596*AG under general "
                "permit OHC000006 ran effective 2025-12-05, 161 days (a little over five months) "
                "before the City's grading permit of 2026-05-15. NAMING: Ohio EPA files this campus as 'Sidney Data Center Campus' and "
                "'CMH-232', never as 'Project Galaxy' — that name in Ohio EPA's own records belongs "
                "to a DIFFERENT Amazon Data Services campus at 1000 Innovation Way, Jeffersonville "
                "(Fayette County), which does hold an individual NPDES permit and a cooling-water "
                "discharge force main. See data/extracted/sidney/data-centers.md and "
                "data/extracted/sidney/regulatory-watch.yaml."
            ),
            # THE CONTRACTED WATER ACCOUNT (#1995) — both sides of it, stated in an executed
            # instrument. This is the network's inverse case: no operating MW and no floor area
            # are disclosed here, so the IT load above is an [inference] (N+1 over a draft
            # fleet), while the GALLONS are [verified]. `buildout_scenario` therefore drives the
            # water chapter from these rather than from that load, which would stack an
            # inference on an inference.
            # ⚠️ 4,600,000 gal/yr is the WITHDRAWAL, not the consumption — the register carried it
            # as "projected cooling-water consumption" and `incentive-instruments.yaml`
            # (`corrections_to_the_register`) corrects it. Consumption is the DIFFERENCE, 3,440,000
            # gal/yr, because 1,160,000 returns to the sanitary sewer. Reading 4.6M as consumption
            # overstates this campus's net basin loss by ~34% (0.0195 cfs vs 0.0146).
            makeup_mgd=0.0126,  # 4,600,000 gal/yr / 365 = ~12,603 gpd
            makeup_citation=(
                "[verified] City of Sidney / Amazon Web Services, Inc. Water and Wastewater "
                "Service Agreement (Execution Version), authorized by Resolution 26-26 adopted "
                "2026-04-27, Sec. 1.1 reserved capacity: cooling water 1.0 MGD maximum at 694 gpm "
                "with 4,600,000 gallons PROJECTED ANNUAL VOLUME = ~12,603 gpd = 0.0126 MGD. The "
                "1.0 MGD is a reserved CEILING (14.3% of the City's 7 MGD plant, and what the "
                "impact-fee schedule prices), not a demand — modelling the ceiling as the draw "
                "would overstate the intake ~79x. Structured read: "
                "data/extracted/sidney/incentive-instruments.yaml "
                "(`water_and_wastewater_service_agreement.reserved_capacity`); resolution record: "
                "data/extracted/sidney/council/2026-04-27-res-26-26-water-and-wastewater-service"
                ".resolution.yaml (#1380 / #2003)."
            ),
            blowdown_mgd=0.00318,  # 1,160,000 gal/yr / 365 = ~3,178 gpd
            blowdown_citation=(
                "[verified] Same instrument, Sec. 1.1 reserved capacity — sewer discharge 390,493 "
                "gpd maximum at 716 gpm gravity, with 1,160,000 gallons PROJECTED ANNUAL VOLUME = "
                "~3,178 gpd = 0.00318 MGD. Again the 390,493 gpd is the reserved ceiling (5.60% of "
                "the 7 MGD WWTP); the projected volume is the flow. This return is what makes the "
                "consumption 3,440,000 gal/yr rather than 4,600,000. NOTE it goes to the SANITARY "
                "SEWER, not to surface water — there is no NPDES discharge to meter here, so this "
                "figure is a contracted projection and not a DMR reading."
            ),
            cooling_model=CoolingModelType.HYBRID_ADIABATIC,
            cooling_model_source="reference",
            cooling_model_citation=(
                "[reference] Amazon's Sidney webinar (2026-09-03, 28:57-29:18) describes outside "
                "air with evaporative assistance during the hottest 3% of the year. The City "
                "(sidneyoh.com/526) summarizes about 5 million gallons annually at seven buildings. "
                "Use the executed agreement for projected cooling withdrawals and sewer returns. "
                "Neither the seasonal share nor the ratio of contracted volumes measures tower "
                "cycles or actual consumption. See data/extracted/sidney/data-centers.md."
            ),
        ),
        _treatment_works(
            "City of Sidney WWTP",
            "City of Sidney",
            "1PD00009*SD",
            "OH0027421",
            "oepa/sidney/1PD00009.npdes.yaml",
            point=ProjectPoint(
                latitude=40.2709,
                longitude=-84.15031,
                citation="[reference] EPA ECHO facility location for OH0027421, "
                "data/reference/echo/great-miami-wwtp.potw.yaml.",
            ),
        ),
    ),
    serving_utility_citation="EIA-861 2024 Service_Territory: Dayton Power & Light Co (AES Ohio, #4922) is the IOU serving Shelby County, OH / Sidney — distinct from 'City of Shelby' (#17043, a Richland-County muni). [verified]",
    lmp_usd_mwh=46.42,  # connector-sourced DAY-zone 2025 day-ahead annual mean [verified]
    lmp_citation=(
        "PJM Data Miner 2 da_hrl_lmps, DAY zone (pnode 34508503), 2025 day-ahead annual mean "
        "$46.42/MWh (8760 h); connector-sourced 2026-07-01 (watermark lmp) — AES Ohio (DP&L) "
        "territory, Shelby County, OH [verified]. TARIFF POSTURE (#1383, checked 2026-07-31): the "
        "retail terms this zone's data centers will actually pay under are not settled — AES Ohio "
        "announced on 2026-07-21 an UNOPPOSED Stipulation with PUCO Staff and 16 parties in Case "
        "No. 25-958-EL-AIR for a three-year rate plan including 'a new Data Center Tariff as "
        "recommended by the PUCO', with distribution rates planned through 2029 [reference — the "
        "utility's own account of its own filing, data/documents/grid/sidney/]. The four DCT rate "
        "classes the PUCO Staff Report recommended (secondary / primary / primary-substation / "
        "high-voltage) are NOT confirmed from the stipulation itself: PUCO's docketing system is "
        "WAF-blocked, so the docket is unsearched, not empty. No AES service agreement or "
        "interconnection filing naming this campus is on the record [open]."
    ),
    lmp_pnode_id=34508503,  # [verified] PJM DAY zone (AES Ohio / Dayton Power & Light)
    lmp_pnode_name="DAY",
    county_name="Shelby County, OH",  # [verified]
    # Sidney owns two sub-collections outside its slug directory (#1383): the Ohio EPA
    # permits under oepa/sidney/ (the campus's stormwater / wetland / PTI instruments and
    # the receiving POTW's NPDES permit) and the utility record under grid/sidney/. Both are
    # eponymous, so #1405 derives them; enumerating them here was never sufficient anyway —
    # 1PV00037's extraction still sat flat at extracted/oepa/ and reached Lima, not Sidney.
)


# The AGRICULTURAL / basin-edge node (Darke County, seat Greenville) — WEST of Miami County on the
# Indiana border, the most DIFFERENT Miami-basin candidate and a deliberate contrast to the
# industrial mainstem nodes. Darke straddles a drainage divide: eastern Darke (Greenville Creek ->
# Stillwater R. -> Great Miami -> Ohio R.) is the Great-Miami headwaters edge; western Darke drains
# to the Wabash (direct Mississippi). A till-plain county (NOT buried-valley) and one of Ohio's top
# agricultural counties — the data-center angle is greenfield farmland conversion, and the likely
# utility is a rural electric co-op (a third utility type for the network). Tracking -> onboarding
# (#482 / epic #440).
_GREENVILLE = SiteProfile(
    slug="greenville",
    basin="great-miami",  # [verified] eastern Darke: Greenville Creek → Stillwater R. → Great Miami → Ohio R.
    nwis_sites=[
        "03264000",  # [verified] Greenville Creek near Bradford OH (the at-site receiving-water reach)
        "03265000",  # [verified] Stillwater River at Pleasant Hill OH (downstream Stillwater context; Greenville Ck feeds it)
    ],
    nasa_power_lat=40.1023,  # [verified] Greenville, OH city centroid (40deg06'08"N 84deg37'59"W)
    nasa_power_lon=-84.6330,
    rsei_fips="39037",  # [verified] Darke County, OH
    econ_fips="39037",
    eia861_utility_number=4922,  # Dayton Power & Light (AES Ohio) — the City of Greenville distribution LSE [verified]; rural Darke is a Darke-REC-co-op / AEP / muni patchwork (#514 reconciled — same IOU-over-co-op convention as West Union)
    parcels_url=(  # [reference] OGRIP Ohio statewide parcels, scoped to County='Darke' (39037) —
        # Darke County self-hosts no public parcel ArcGIS REST (the auditor's darkecountyrealestate.org
        # is a Cloudflare-fronted vendor SPA with no exposed service), so use the shared OGRIP view.
        "https://services2.arcgis.com/MlJ0G8iWUyC7jAmu/arcgis/rest/services/"
        "OhioStatewidePacels_full_view/FeatureServer/0"
    ),
    zoning_url="TODO",  # [open] pending the City of Greenville / Darke County zoning REST endpoint discovery
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28)
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    hydro_utm_epsg=32616,  # [verified] UTM 16N (Greenville ~84.63 degW; zone 16 spans 90-84 degW)
    gis_parcel=OHIO_STATEWIDE_PARCEL_SCHEMA.model_copy(
        # Darke County OGRIP layer — owner-redacted public view (31,368 parcels). LocalParcelID is a
        # district-letter prefix + 17 digits (e.g. "L45021118000010600"), verified against a live
        # Greenville sample 2026-07-03 — hence the deed_id_regex override off the Hancock-12-digit base.
        # id_normalize="verbatim" (not the base "dashless"): dashless strips the leading letter and
        # breaks exact fetch_parcel lookups; the IDs carry no dashes, so verbatim preserves them.
        update={
            "reference_dir": "greenville-gis",
            "query_scope": "County='Darke'",
            "deed_id_regex": r"\b[A-Z]\d{17}\b",
            "id_normalize": "verbatim",
        }
    ),
    gis_zoning=None,  # [open] pending City of Greenville / Darke County zoning-layer discovery
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "greenville-gis"}),
    design_lat=40.1023,  # [verified] Greenville centroid = NOAA Atlas-14 point
    design_lon=-84.6330,
    corridor_name="Greenville Creek agricultural headwaters",  # [inference] the basin-edge / ag reach (not industrial)
    dominant_hsg="C",  # [inference] Darke till plain (ground moraine) — less-permeable uplands, NOT buried valley
    hsg_citation=(
        "Darke County is largely glaciated till plain (Wisconsinan ground moraine) - likely "
        "less-permeable HSG C/D uplands, with glacial outwash only in the Stillwater/Greenville "
        "Creek valleys - the till-plain CONTRAST to the Great Miami buried-valley aquifer at "
        "Troy/Piqua/Sidney; [inference] pending an SSURGO area-weighted confirmation (onboard "
        "SSURGO needs a footprint)"
    ),
    pre_cover="TODO",  # [open] development land-cover scenario — pending an identified site
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={  # [reference] NOAA Atlas-14 Vol 2 (Ohio River Basin) PDS at 40.1023/-84.633
        1: 2.22,
        2: 2.66,
        5: 3.25,
        10: 3.74,
        25: 4.40,
        50: 4.92,
        100: 5.47,
        200: 6.04,
        500: 6.82,
        1000: 7.43,
    },
    parcels_relpath="reference/greenville/parcel-assemblage.geojson",
    footprint_relpath="extracted/greenville/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/greenville/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/greenville/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/greenville/baseline.yaml",
    rsei_relpath="reference/rsei/greenville/inventory.yaml",
    consumer_energy_relpath="reference/eia/greenville/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/greenville/demand-pressure.yaml",
    grid_relpath="reference/eia/greenville/grid-profile.yaml",
    # [inference] Greenville urban-industrial corridor: the RSEI-dominant cluster is NOT
    # ag/food-processing (as expected going in) but a mixed manufacturing core —
    # BASF Corp (1175 Martin St, plastics/chemicals, RSEI #2 by score), Honeywell
    # (851 Jackson St, auto parts/formaldehyde, RSEI #1 historically 1988-2000), Greif
    # Packaging (526 Markwith Ave, steel drums), Corning Inc (1025 Martin St, glass),
    # Whirlpool KitchenAid (1701 KitchenAid Way, appliances), and the Jaysville-St Johns
    # Rd industrial park (Textron Cadillac Gage, Spartech, Greenville Technology Inc,
    # The Andersons Marathon Ethanol). Box covers the tight Greenville urban industrial
    # zone; excludes Union City Non-Ferrous (~17 mi NW), Norcold/Gettysburg (~10 mi E),
    # Production Paint Finishers/Bradford (~13 mi E), Florida Production Engineering/
    # New Madison (~8 mi S), and Midmark/Versailles (~15 mi N). (lat_min, lat_max,
    # lon_min, lon_max)
    toxic_corridor_bbox=(40.063, 40.140, -84.650, -84.578),
    # [verified] ECHO POTW record (FRS 110002345472, NPDES OH0025429): Greenville WWTP
    # → Greenville Creek, design flow 3.5 MGD. Fact sheet not yet in corpus; receiving
    # water and NPDES ID sourced from EPA ECHO great-miami-wwtp.potw.yaml.
    plant_receiving={
        "greenville-wwtp": (
            "Greenville Creek",
            "EPA ECHO POTW record, NPDES OH0025429 (Greenville WWTP, 3.5 MGD design flow)",
        ),
    },
    abstraction_gage="03264000",  # [verified] Greenville Creek near Bradford OH
    supply_gage_primary="03264000",  # [verified] Greenville Creek near Bradford
    supply_gage_secondary="03265000",  # [verified] Stillwater River at Pleasant Hill (downstream context)
    # [inference] LP3 7Q10 from USGS NWIS as conservative supply passby proxy (no abstraction
    # permit on record); regenerable via `watermark derive-low-flows`.
    # Greenville Creek near Bradford (03264000): 7Q10 = 11.34 cfs, 41 yr 1980-2024.
    # Stillwater at Pleasant Hill (03265000): 7Q10 = 15.69 cfs, 44 yr 1980-2024.
    passby_primary_cfs=11.34,
    passby_secondary_cfs=15.69,
    facilities=(
        _treatment_works(
            "Greenville Wastewater Treatment Plant",
            "City of Greenville",
            "1PD00005*OD",
            "OH0025429",
            "oepa/greenville/1PD00005.npdes.yaml",
            tax_ids=("F27221236040312600",),
        ),
    ),
    serving_utility_citation=(
        # #514 reconciliation: the issue's premise was that heavily-rural Darke County is likely
        # served by a co-op (Darke REC / Pioneer), so #4922 (an IOU) might be wrong. Resolved to
        # the IOU for the site as defined: AES Ohio (DP&L)'s published delivery-service territory
        # explicitly lists the City of Greenville (with Dayton/Springfield/Troy/Xenia/Piqua), and
        # Greenville has no municipal electric — so the city/industrial-core distribution LSE is
        # DP&L #4922. Darke Rural Electric Cooperative (#4796; HQ 1120 Fort Jefferson Ave, Greenville)
        # serves the RURAL remainder of Darke/Preble/Mercer (~5,000 meters), not the city core — being
        # HQ'd in the county seat ≠ serving it, and Ohio co-ops sit outside retail choice. EIA IDs
        # 4922 (DP&L) and 4796 (Darke REC) both cross-checked against OpenEI's EIA-861 records. Pinned
        # #4922 as the design-point (city + RSEI industrial corridor) distribution IOU, per the same
        # IOU-over-rural-co-op convention as West Union (#4796/#14006 are the fallbacks a rural-
        # greenfield facility would flip the pin to).
        "EIA-861 2024 Service_Territory: Darke County, OH is a patchwork — DP&L (AES Ohio) #4922, "
        "AEP #14006 on the east fringe, Darke Rural Electric co-op #4796 (rural Darke/Preble/Mercer), "
        "village munis Arcanum/Versailles. The City of Greenville LSE is Dayton Power & Light #4922: "
        "AES Ohio's delivery territory lists Greenville and the city has no municipal electric; Darke "
        "REC (HQ in Greenville) serves the rural remainder, not the city core. Pinned #4922 as the "
        "design-point distribution IOU; a rural-greenfield facility would flip the LSE to Darke REC "
        "#4796 or AEP #14006 (cf. West Union). EIA IDs 4922/4796 cross-checked against OpenEI. [verified]"
    ),
    lmp_usd_mwh=46.42,  # connector-sourced DAY-zone 2025 day-ahead annual mean [verified]
    lmp_citation=(
        "PJM Data Miner 2 da_hrl_lmps, DAY zone (pnode 34508503), 2025 day-ahead annual mean "
        "$46.42/MWh (8760 h); connector-sourced 2026-07-01 (watermark lmp) — City of Greenville LSE "
        "is AES Ohio (DP&L) #4922, whose PJM transmission zone is DAY (Dayton). [verified]"
    ),
    lmp_pnode_id=34508503,  # [verified] PJM DAY zone (AES Ohio / Dayton Power & Light)
    lmp_pnode_name="DAY",
    county_name="Darke County, OH",  # [verified] FIPS 39037
)


# The Little Miami's SECOND tracking point (with Xenia #444), east of the river in Clinton County —
# defined by a single dominant large-load tenant: the Wilmington Air Park (ILN), the former DHL /
# Airborne Express super-hub (the 2008 DHL pullout is a landmark company-town economic collapse),
# now an Amazon Air cargo hub + ATSG base. The "place shaped by one tenant" comparator and an
# Amazon footprint to set against the Lima Amazon data-center tenant. Receiving water is Todd Fork
# -> Little Miami (a National & State Scenic River, the same anti-degradation overlay as Xenia).
# Todd Fork has NO CURRENTLY REPORTING discharge gage — but it is not unstudied: the discontinued
# 03244000 (Todd Fork near Roachester, DA 219 mi²) holds 21 complete climatic years of daily
# discharge, 1952-09-01..1974-10-29, which is now the at-site 7Q10 anchor (#1472). That record is
# invisible to these knobs by construction — they resolve through the NWIS INSTANTANEOUS-values
# service, and 03244000 has produced no IV since 1974 — so the gages below stay the nearest ACTIVE
# mainstem integrators and the low-flow statistic lives in the screen doc, not in a knob. Two water
# threads, kept separate: the City WITHDRAWS from Caesar Creek Lake (USACE storage contract) and
# DISCHARGES to Lytle Creek -> Todd Fork; neither screens the other. Full derivation, drainage areas
# and instruments: data/extracted/wilmington/low-flow-screen.md.
# Tracking -> onboarding (#492 / epic #440).
# IT load undisclosed → floor-area SCREENING from the nine-building Port Authority FAQ
# (watermark.facility.screening — #1641 D2; reconciles the old off-midpoint 300 MW central).
_WILMINGTON_LOAD = floor_area_screen(1_920_299)
_WILMINGTON = SiteProfile(
    slug="wilmington",
    basin="little-miami",  # [verified] Todd Fork → Little Miami River → Ohio River (HUC-8 05090202)
    # Live-reading gages only (NWIS instantaneous values). Deliberately EXCLUDES the two Todd Fork
    # stations, for reasons that differ (#1472): 03244000 (Roachester) carries the 21-year daily
    # record that anchors the at-site 7Q10 but has been dark since 1974, and 03243150 (Clarksville,
    # DA 56.6 mi²) is a water-quality/partial-record site whose entire "record" is ONE sample visit
    # on 1981-08-21 — no daily or unit values in any form. Neither can serve a latest-reading knob.
    nwis_sites=[
        "03245500",  # [verified] Little Miami River at Milford OH (downstream mainstem integrator, incl. Todd Fork)
        "03240000",  # [verified] Little Miami River near Oldtown OH (upstream Xenia reach — brackets Todd Fork above)
        "03242350",  # [verified] Caesar Creek near Wellman OH — the WITHDRAWAL-side gage (Caesar Creek Lake is the
        # City's principal raw supply since 1994); reports stage + temperature only, no discharge since 1974-06-30
    ],
    nasa_power_lat=39.4453,  # [verified] Wilmington, OH city centroid (39deg26'43"N 83deg49'43"W)
    nasa_power_lon=-83.8285,
    rsei_fips="39027",  # [verified] Clinton County, OH
    econ_fips="39027",
    eia861_utility_number=4922,  # Dayton Power & Light (AES Ohio) — EIA-861 2024 Service_Territory, Clinton Co [verified]
    parcels_url=(  # [verified] the Clinton County GIS Department's own auditor CAMA join, which
        # REPLACED the OGRIP Ohio statewide substitute this profile carried (#1470). That layer is
        # owner-redacted by construction and for Clinton reports a NULL `CurrentTo` — no stated
        # export date at all — with SitusAddressAll/LandArea null on a large share of rows, so the
        # whole Cosler Farm / Ardent-TAC corridor was unreadable through it. This layer names the
        # grantee and carries deed instrument + conveyance + appraised values (2026-07-30 extract).
        "https://services1.arcgis.com/tAhcHWpOD9ygNPbJ/arcgis/rest/services/"
        "cntyparcelsRealPropData_gdb/FeatureServer/0"
    ),
    zoning_url=(  # [verified] City of Wilmington zoning, published by the Clinton County Regional
        # Planning Commission — the Zoning layer of the City's own "Wilmington Zoning Map 2024"
        # app. Polygon-only (13 districts / 29 polygons), city limits only, edited 2026-02-10.
        "https://services7.arcgis.com/5ML1cxkkvVfOhDrS/arcgis/rest/services/"
        "ProposedZoning9/FeatureServer/0"
    ),
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28)
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    hydro_utm_epsg=32617,  # [verified] UTM 17N (Wilmington ~83.83 degW; zone 17 spans 84-78 degW) — east of 84 degW
    gis_parcel=CLINTON_PARCEL_SCHEMA,  # [verified] Clinton County auditor CAMA join (#1470)
    gis_zoning=WILMINGTON_ZONING_SCHEMA,  # [verified] City of Wilmington districts, catalog-only (#1470)
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "wilmington-gis"}),
    design_lat=39.4453,  # [verified] Wilmington centroid = NOAA Atlas-14 point
    design_lon=-83.8285,
    corridor_name="Wilmington Air Park (single-tenant) corridor",  # [reference] ILN — Amazon Air / ATSG cargo hub
    dominant_hsg="C",  # [verified] SSURGO over the committed campus geometry (#1470) — see citation
    hsg_citation=(
        "[verified] USDA NRCS SSURGO via Soil Data Access (SDA), grid-sampled over the committed "
        "data/reference/wilmington/parcel-assemblage.geojson "
        "(watermark.hydrology.connectors.ssurgo.dominant_hsg, 2026-08-01). The AWS campus tract "
        "285-13-02-01 alone returns C at EVERY grid resolution tested — 8x8 (41 interior points: "
        "C 16 / B/D 15 / C/D 10), 10x10 (61), 12x12 (89) and 16x16 (158 pts: C 43.7%, B/D 34.8%, "
        "C/D 21.5%) — so the letter is not a grid artefact. Dominant map units are the Southern "
        "Ohio Till Plain association: Miamian silt loam 6-12% eroded (C), Xenia silt loam 2-6% "
        "(C), Sligo silt loam occasionally flooded (C), Fincastle silt loam 0-4% (B/D and C/D) "
        "and Treaty silty clay loam 0-1% (B/D). This CONFIRMS the prior [inference] letter 'C' "
        "and its reasoning (glaciated till plain, NOT buried-valley outwash) and upgrades it to "
        "[verified]. TWO CAVEATS THAT MATTER. (1) It is a PLURALITY over a genuinely mixed "
        "mosaic, not a uniform C: ~60% of sampled campus points carry a DUAL rating whose "
        "undrained letter is D, so post-development (tile severed, watermark.hsg / WS-20 "
        "post_drainage_condition='undrained') the runoff basis brackets materially above a flat "
        "C — the screen should state that bracket rather than read C as settled. (2) The letter "
        "is grid-STABLE for the campus but NOT for the whole 1,023-ac corridor, which flips C/D "
        "at 8x8/10x10/12x12 and back to C at 16x16 as the four petitioned Ardent/TAC tracts pull "
        "it wetter; the profile value characterizes the disclosed CAMPUS, which is what the "
        "stormwater screen models. onboard's default 6x6 over the corridor also returns C."
    ),
    # [verified] land-cover scenario — grounded on the corridor's own auditor land use: every one
    # of the five annexed tracts is Ohio use 111 "CASH-GRAIN OR GENERAL FARM (CAUV)" or 110
    # "AGRICULTURAL VACANT LAND (CAUV)", i.e. working cropland, and the disclosed build is a
    # near-impervious data-center campus (#1468).
    pre_cover="cropland",
    post_cover="developed_campus",
    developed_pervious_cover="open_space",
    noaa_fallback_24h_depth_in={},  # [open] pending the NOAA Atlas-14 pull (onboard corridor-DDF step)
    parcels_relpath="reference/wilmington/parcel-assemblage.geojson",  # [verified] the US-68 S / SR-730 corridor (#1470)
    footprint_relpath="extracted/wilmington/bosc-site-footprint.yaml",  # [verified] parcel-grounded (#1470)
    climatology_relpath="reference/hydrology/wilmington/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/wilmington/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/wilmington/baseline.yaml",
    rsei_relpath="reference/rsei/wilmington/inventory.yaml",
    consumer_energy_relpath="reference/eia/wilmington/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/wilmington/demand-pressure.yaml",
    grid_relpath="reference/eia/wilmington/grid-profile.yaml",
    # "Corridor" sense 3 (TOXICS SCREENING WINDOW) — DERIVED, not drawn: the WGS84 envelope of the
    # committed corridor geometry (data/reference/wilmington/parcel-assemblage.geojson: seven
    # contiguous auditor parcels, union bounds 39.400429-39.428541 N / -83.869890--83.833400 W),
    # rounded OUTWARD to 3 decimals. #1470. Deliberately NOT the Air Park reach the profile's
    # corridor_name (sense 1) refers to, and deliberately NOT extended north to the Wilmington
    # WWTP (39.4391, -83.85132), which is 1,224 m beyond the nearest campus boundary: this is a
    # land window for the RSEI receiving-water inference, not a discharge window. It captures
    # exactly one inventoried facility — AHRESTY WILMINGTON CORP (39.413526, -83.844830, NAICS
    # 331523 aluminum die-casting), whose RSEI record has water_releases false and no NPDES id,
    # so the inference it licenses is the POTW pathway (844.7 lb to the Wilmington WWTP ->
    # NPDES OH0028134 -> Lytle Creek), which is this site's receiving_water_name.
    toxic_corridor_bbox=(
        39.400,
        39.429,
        -83.870,
        -83.833,
    ),  # [verified — derived from the geometry]
    plant_receiving={
        "wilmington-wwtp": (
            "Lytle Creek",
            # NPDES OH0028134 / Ohio EPA 1PD00013*QD (City of Wilmington WWTP); outfall 001 at
            # Lytle Creek RM 6.83, 475 S Nelson Ave, Wilmington OH; current design flow 3.0 MGD;
            # PTI #1543170 expansion to 4.5 MGD (new limits effective 2026-03-01).
            # Source: Ohio EPA NPDES fact sheet 1PD00013.fs (2023-05-19) [verified].
            "NPDES OH0028134/1PD00013*QD (City of Wilmington WWTP); outfall 001 → Lytle Creek "
            "RM 6.83; design flow 3.0 MGD (expanding to 4.5 MGD per PTI #1543170) [verified — "
            "Ohio EPA NPDES fact sheet 1PD00013.fs, 2023-05-19]",
        ),
    },
    # [open] Nearest ACTIVE discharge gage, not the right one: Milford's DA is 1203 mi² (NWIS
    # published — NOT the 1664 this repo previously carried) against an at-site 79.0 mi² just below
    # the Lytle Creek confluence, a 15x overstatement of contributing area and so of dilution. There
    # is no live discharge gage on Todd Fork, Lytle Creek, or Caesar Creek below the dam (#1472).
    abstraction_gage="03245500",
    supply_gage_primary="03245500",  # [verified] Little Miami River at Milford (downstream integrator)
    supply_gage_secondary="03240000",  # [verified] Little Miami River near Oldtown (upstream reach; brackets Todd Fork)
    # [open] and STRUCTURALLY MISMATCHED, which is the honest finding rather than a gap to fill: the
    # refill model passes these against the two Little Miami mainstem gages, but the City does not
    # abstract from the Little Miami mainstem at all — it draws a CONTRACTED STORAGE ALLOCATION
    # (~12 billion gal) from Caesar Creek Lake under the 1970 USACE/ODNR contract, which the refill
    # model has no slot for. A plausible-looking passby here would make an inapplicable model emit a
    # confident number, so it stays 0.0/[open] until either an Ohio EPA anti-degradation in-stream
    # minimum lands or the supply is remodeled as a reservoir allocation (#1472 §3.2).
    passby_primary_cfs=0.0,
    passby_secondary_cfs=0.0,
    # grid / facility — the disclosed AWS "Cosler Farm" campus (#1468). Site-plan-grounded (the
    # Urbana #1327 seam): a floor-area/investment [inference] IT-load bracket, NOT a fabricated MW.
    # The disclosed interconnection/air-permit MW stays [open] (#1469). Ardent/TAC (§2 of the
    # register) is now this site's SECOND facility (#1628) — known by its rezoning only, every
    # figure [open]; the primary Cosler Farm campus (first) is what drives the water/power math.
    facilities=(
        SiteFacility(
            name="Cosler Farm campus",
            hb176=HB176Assessment(
                as_of="2027-01-02",
                incentive=(
                    "The auditor records a 30-year, 100% tax increment financing designation for "
                    "tax year 2026 on the Amazon campus tract. Our reading places this incentive "
                    "before the cutoff even though the separate abatement flag reads no."
                ),
                outstanding=(
                    "Confirm the authorizing ordinance and service payment terms. Check the "
                    "school compensation agreement separately from any later property exemption."
                ),
                geography=(
                    "Start with the Cosler tract in district 285, Union Township and Wilmington. "
                    "Confirm the annexation boundary. Exclude the separate Ardent corridor."
                ),
                environment=(
                    "Verify the actual water reservation and site-specific discharge route. The "
                    "statewide general permit was withdrawn in July 2026. Its former availability "
                    "does not establish current coverage."
                ),
                analysis_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/research/ohio-hb176-2027-01-02/findings.md#cosler-farm-campus"
                ),
                records_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/extracted/wilmington/data-centers.md"
                ),
            ),
            map_boundary=FacilityBoundary(
                basis="holding",
                identifiers=("285-13-02-01-0000-00",),
                citation="[reference] Clinton County Auditor · Cosler Farm campus tract, deed 2025-00005287. Excludes road strips.",
            ),
            status=FacilityLifecycle.CONFIRMED,  # proposed/disclosed; zoning ordinances in remand (Sharp v. City)
            operator="Amazon Data Services, Inc. (AWS)",
            operator_citation=(
                "[verified] joint Clinton County Port Authority / City of Wilmington Data Center FAQs — "
                "AWS acquired the former Cosler Farm in a private transaction; Amazon Data Services, Inc. "
                "is the intervenor in Sharp v. City of Wilmington (S.D. Ohio 1:26-cv-00448)."
            ),
            end_use=DcEndUse.HYPERSCALE,
            end_use_citation=(
                "[reported] hyperscale data-center campus — Amazon Data Services, Inc. (wnewsj 2025-12-03; WCPO)."
            ),
            it_load_mw=_WILMINGTON_LOAD.central,  # [inference] SCREENING central (MW-midpoint); see it_load_citation
            it_load_low_mw=_WILMINGTON_LOAD.low,  # floor-area low (1,920,299 sqft x 75 W/sqft = 144.0)
            it_load_high_mw=_WILMINGTON_LOAD.high,  # floor-area high (1,920,299 sqft x 250 W/sqft = 480.1)
            it_load_source=ItLoadGrounding.SCREENING,
            it_load_citation=(
                "[inference] SCREENING bracket — NOT a disclosure. A DISCLOSED LOAD FIGURE NOW "
                "EXISTS AND IS DELIBERATELY NOT ADOPTED HERE (#1469): PJM's TEAC Dayton "
                "Supplemental filing of 2026-07-07 carries M-3 Need Dayton-2025-002, 'AES Ohio "
                "has a customer request for service in the vicinity of its Clinton Substation "
                "near Wilmington, OH', ramping 35 MW (1/2028) -> 100 MW (4/2028) -> 300 MW "
                "(1/2029) -> 500 MW (1/2030). It is not adopted for three reasons, each "
                "sufficient: (a) it is TOTAL REQUESTED NEW LOAD at a delivery point — facility "
                "demand, not IT load (read back through this repo's own PUE band 1.13-1.45 it "
                "implies ~345-442 MW of IT, which lands inside the bracket below and under its "
                "480.1 high, so the two methods AGREE rather than conflict); (b) it is a request "
                "with a 2030 terminal year, not installed capacity; and (c) decisively, THE "
                "FILING NAMES A SUBSTATION AND A CITY, NEVER A CUSTOMER — the Clinton Substation "
                "parcel is 53 m from the nearest Ardent/TAC petitioned-rezoning tract and 1.03 mi "
                "from the nearest AWS-owned Cosler Farm holding, so the 500 MW cannot be assigned "
                "to this campus on the present record (the Van Wert #1408 shape: an instrument "
                "that documents the load but not the customer does not lift the facility). "
                "Records: data/extracted/grid/wilmington/clinton-delivery-point.interconnection.yaml, "
                "data/extracted/wilmington/power-watch.yaml. Primary basis = the network "
                "floor-area screen (cf. Urbana #1327 / Troy-Piqua): Clinton County Port Authority, Data Center FAQs, "
                "1,920,299 sq ft across nine buildings x a whole-building IT power-density band "
                "of 75-250 W/sq ft (stated screening assumption) -> 144.0 MW low, ~312 MW central "
                "(MW-midpoint; watermark.facility.screening — #1641 D2), 480.1 MW high. Corroborated "
                "(not a second source) by the investment screen (cf. Sidney): the "
                "[reported] $4B campus / a hyperscale ~$8.5-20M-per-MW-IT construction-cost band -> ~200 "
                "MW ($20M/MW) .. ~470 MW ($8.5M/MW) — the two independent screens agree at an "
                "order-of-magnitude ~150-480 MW, so the bracket is set there (central ~312 MW). Signals "
                "that point HIGHER but are NOT adopted into the bracket: (a) the 9->12-building revision "
                "tabled 2026-03-27 is unreconciled [open] and would scale the floor area up; (b) the "
                "[reported] 252 Tier-4 diesel gensets, at a typical hyperscale per-unit rating (undisclosed), "
                "imply a larger N+1 backup envelope. RETIRED signal: the widely repeated '1.5 GW' is NOT "
                "this campus's figure at all and must not be carried as one — #1469 traced it to the SAME "
                "PJM deck's PREVIOUS slide, Need Dayton-2025-001, 'in the vicinity of its Fayette "
                "Substation in Jeffersonville, OH' (Fayette County, ~27 mi away), 35 MW (9/2026) -> 480 MW "
                "(9/2028) -> 1.5 GW (1/2031); AES Ohio's own project pages for the two Fayette customer "
                "feeds (OPSB 25-0742/25-0743-EL-BLN) attach it to 'the Jeffersonville, Ohio area' in its "
                "own words. A Dayton-market press ranking mislabelled it 'Wilmington' and this repo "
                "repeated the mislabel. Replace this bracket with the disclosed load the moment an "
                "instrument names THE CAMPUS's MW — the highest-value candidate is the OPSB filing for "
                "PJM's 'Customer Service Lines from Clinton 1 & 2' ($20M, two ~2-mile 345 kV feeds to an "
                "as-yet-unnamed customer substation, ISD 2028-12-31), whose affected-property table would "
                "name the served parcels. "
                "Full record: data/extracted/wilmington/data-centers.md. This is a Clinton County "
                "record, assembled on its own; it is not linked to any other site's land assembly."
            ),
            # 252 Tier-4 gensets are disclosed by COUNT only (no per-unit rating on the record), so no
            # backup figure can be formed without inventing the rating: genset_count/genset_mw stay None
            # (site-plan-grounded, like Urbana/Sidney). The count lives in the register + the citation
            # above, not the power basis; the air-dispatch fleet model refuses cleanly.
            facility_type=(
                'hyperscale data-center campus ("Cosler Farm"; developer/operator Amazon Data Services, '
                "Inc., the intervenor in Sharp v. City of Wilmington) — proposed"
            ),  # [verified] entity + [reported] type
            gross_floor_area_sqft=1_920_299,  # [reported] 9-building site plan (Nov/Dec 2025); 9->12 revision unreconciled [open]
            disclosed_investment_usd=4_000_000_000,  # [reported — wnewsj 2025-12-03; WCPO] $4B proposal
            disclosure_citation=(
                "Disclosed Nov 2025 via the joint Clinton County Port Authority / City of Wilmington "
                "Data Center FAQs [verified — chooseclintoncountyoh.org/news/data-center-faqs, "
                "wilmingtonohio.gov/data-center-faqs]: a ~471-acre campus on the former Cosler Farm at "
                "1488 S US Route 68 (SW Wilmington), acquired by AWS in a PRIVATE transaction (not "
                "brokered by the Port Authority / City / JobsOhio); minimum 100 permanent jobs / ~$8M "
                "annual payroll. The $4B investment and the 9-building / 1,920,299 sq ft site plan are "
                "[reported — wnewsj 2025-12-03 'officials detail $4B AWS data center proposal'; WCPO]; a "
                "revised 12-building plan tabled 2026-03-27 is UNRECONCILED against the 9-building figure "
                "[open — resolve from the site-plan PDFs, #1470]. Legal posture (carried honestly): a "
                "federal court ordered the City to REDO three ordinances underpinning the campus — the "
                "data-center zoning-text amendment, the generator-noise exemption, and the Cosler Farm "
                "map rezoning — for defective public notice (Sharp v. City of Wilmington, S.D. Ohio "
                "1:26-cv-00448, ruling ~2026-07-09/10 [reported — WCPO/WDTN/wnewsj converging]); the "
                "conditional-use ordinance O-26-33 has its final vote 2026-07-16. A proposed campus whose "
                "zoning basis is in remand is still a disclosed facility with pullable instruments, not a "
                "reason to zero the domain out. Ardent/TAC (a second ~545-ac rezoning corridor, O-26-04-07, "
                "passed 5-2 on 2026-02-19 and rejected by voters on 2026-11-03 [inference]) is now structured as this site's SECOND facility (below), its "
                "investment / MW / instruments all [open]. See data/extracted/wilmington/data-centers.md."
            ),
            # The filed design establishes the cooling method independently of the IT screen.
            cooling_model=CoolingModelType.HYBRID_ADIABATIC,
            cooling_model_source="document",
            cooling_model_citation=(
                "[verified] Bohler, LLC, March 2, 2026 response to City of Wilmington Planning, "
                "pp. 3-4, data/extracted/wilmington/data-centers.md. The proposed air handlers "
                "use direct evaporative cooling with optional in-row liquid heat exchangers. "
                "The applicant projects water use on 11 days per year and about 6 million "
                "gallons annually. Installed equipment, actual use and IT demand remain open."
            ),
        ),
        SiteFacility(
            name="Ardent/TAC corridor",
            hb176=HB176Assessment(
                as_of="2027-01-02",
                incentive=(
                    "The original proposal appears to have ended. Later land-use proceedings do "
                    "not establish a replacement data center."
                ),
                outstanding=(
                    "The underlying termination document remains open. Reassess only if a "
                    "successor identifies a facility, eligible incentive and site-specific peak. "
                    "Keep the Amazon agreements separate."
                ),
                geography=(
                    "Retain the four historical tracts for identification. The zoning questions "
                    "on ordinances O-26-04 through O-26-07 establish no current relief area."
                ),
                environment=(
                    "No operating cooling or discharge baseline has been established for this "
                    "proposal. Do not transfer utility data from Cosler Farm."
                ),
                analysis_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/research/ohio-hb176-2027-01-02/findings.md#ardent-tac-corridor"
                ),
                records_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/extracted/wilmington/data-centers.md"
                ),
            ),
            map_boundary=FacilityBoundary(
                basis="rezoning",
                identifiers=(
                    "285-13-02-02-0000-00",
                    "285-13-04-01-0000-00",
                    "285-13-11-02-0000-00",
                    "285-13-03-01-0000-00",
                ),
                citation="[reference] Clinton County Auditor · Wilmington ordinances O-26-04 through O-26-07. Petitioned tracts only. Ownership and zoning approval are separate questions.",
            ),
            # The proposal ended before the referendum. The landowners' subsequent
            # light-industrial applications do not identify a successor data center.
            status=FacilityLifecycle.WITHDRAWN,
            status_reached=FacilityLifecycle.CONFIRMED,
            status_citation=(
                "[reference] At the December 1, 2026 Wilmington Planning Commission meeting "
                "(Ohio Record transcript, 04:17-04:41 and 06:07-06:21), the representative "
                "addressing both McGuinn Road tracts reported that the Ardent contract ended "
                "in summer and there was no current data center proposal. A parcel representative "
                "also reported the termination to Real Change Wilmington before the referendum. "
                "[inference] Withdrawn describes the original Ardent proposal only. "
                "See data/extracted/wilmington/data-centers.md, December 1 testimony."
            ),
            facility_type=(
                "Former Ardent/TAC data center proposal on about 545 acres. The owners later "
                "sought light industrial zoning without naming a data center developer."
            ),
            disclosure_citation=(
                "[verified] Council rezoned four tracts on 2026-02-19 (O-26-04 through O-26-07). "
                "The Clinton County election notice identifies the four changes from rural "
                "residential to light industrial. About 80% voted No for each (November 16 "
                "canvass). The December 1 and January 5 planning agendas address the land "
                "again. [open] The original contract, investment, IT demand and cooling remain "
                "undocumented. Neither the reported $6 billion nor the nearby substation "
                "allocation establishes a load. See data/extracted/wilmington/data-centers.md."
            ),
        ),
        _treatment_works(
            "City of Wilmington WWTP",
            "City of Wilmington",
            "1PD00013*QD",
            "OH0028134",
            "oepa/wilmington/1PD00013.npdes.yaml",
            point=ProjectPoint(
                latitude=39.4391,
                longitude=-83.85132,
                citation="[reference] EPA ECHO facility location for OH0028134, "
                "data/reference/echo/little-miami-wwtp.potw.yaml.",
            ),
        ),
    ),
    serving_utility_citation="EIA-861 2024 Service_Territory: Dayton Power & Light Co (AES Ohio, #4922) is the IOU serving Clinton County, OH — the Wilmington / Air Park LSE (Duke #3542 + South Central Power co-op also in-county). [verified]",
    lmp_usd_mwh=46.42,  # connector-sourced DAY-zone 2025 day-ahead annual mean [verified]
    lmp_citation=(
        "PJM Data Miner 2 da_hrl_lmps, DAY zone (pnode 34508503), 2025 day-ahead annual mean "
        "$46.42/MWh (8760 h); connector-sourced 2026-07-01 (watermark lmp) — AES Ohio (DP&L) "
        "territory, Clinton County, OH [verified]"
    ),
    lmp_pnode_id=34508503,  # [verified] PJM DAY zone (AES Ohio / Dayton Power & Light)
    lmp_pnode_name="DAY",
    county_name="Clinton County, OH",  # [verified] FIPS 39027
)


# The network's THIRD-basin branch and the data-center EPICENTER (Scioto epic #484, onboarding
# #485): New Albany / Licking County, OH — Intel "Ohio One" fab + Google/Meta/AWS/Microsoft/QTS in
# the New Albany International Business Park. It STRADDLES the Scioto↔Muskingum divide: the city
# core (Franklin Co) drains Rocky Fork + Blacklick → Big Walnut Creek → Scioto (HUC 05060001); the
# Intel/business-park epicenter (Licking Co, Jersey Twp) drains the South Fork Licking → Licking →
# Muskingum (HUC 05040006). The DC footprint is [verified] on the Beech Rd / Licking / Muskingum
# side (#485 register); `basin="scioto"` holds for the SOURCE-WATER screen — the cluster's cooling
# draw is on the City of Columbus / Scioto system (Intel ~5 MGD, its effluent routed to Columbus'
# Scioto-discharging WWTPs) — while surface drainage is Muskingum (no S. Fork Licking 7Q10 yet,
# [open]). Grid is PINNED: AEP Ohio (Ohio Power #14006), PJM AEP zone — back to the Maumee sites'
# zone, unlike the Miami branch's DAY/DEOK.
_NEW_ALBANY = SiteProfile(
    slug="new-albany",
    # [verified] Big Walnut Creek → Scioto → Ohio River (HUC-8 05060001); [open] the Intel/Licking
    # epicenter drains S. Fork Licking → Muskingum (05040006) — flip if the footprint lands Licking.
    basin="scioto",
    nwis_sites=[
        "03228500",  # [verified] Big Walnut Creek at Central College OH (at-site Scioto-side reach; DV since 1938)
        "03229500",  # [verified] Big Walnut Creek at Rees OH (downstream Big Walnut→Scioto integrator; DV since 1921)
        "03145000",  # [verified] South Fork Licking River near Hebron OH (the Muskingum-side Intel/Licking drainage; DV since 1939)
    ],
    nasa_power_lat=40.09,  # [verified] New Albany city centroid (Census Gazetteer 2024 place 3953970)
    nasa_power_lon=-82.7763,
    rsei_fips="39089",  # [verified] Licking County, OH — the Intel/business-park epicenter (city core is Franklin 39049)
    econ_fips="39089",
    eia861_utility_number=14006,  # [verified] Ohio Power Co (AEP Ohio); serves New Albany + the business park — PJM AEP zone
    parcels_url=(  # [reference] Licking County's own ArcGIS parcel/zoning REST is currently stopped (HTTP 500);
        # substitute = the OGRIP Ohio statewide parcels public view, scoped to County='Licking'
        "https://services2.arcgis.com/MlJ0G8iWUyC7jAmu/arcgis/rest/services/"
        "OhioStatewidePacels_full_view/FeatureServer/0"
    ),
    zoning_url="TODO",  # [open] Licking Planning/Zoning REST is stopped; no confirmed New Albany / Jersey Twp zoning REST
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28)
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    hydro_utm_epsg=32617,  # [verified] UTM 17N (New Albany ~82.78 degW; zone 17 spans 84-78 degW)
    gis_parcel=OHIO_STATEWIDE_PARCEL_SCHEMA.model_copy(
        update={"reference_dir": "new-albany-gis", "query_scope": "County='Licking'"}
    ),  # [reference] OGRIP scoped to Licking (operative-for-DC); SitusAddressAll is null for Licking (thin catalog)
    gis_zoning=None,  # [open] pending a New Albany / Licking zoning-layer discovery (Licking REST stopped)
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "new-albany-gis"}),
    design_lat=40.09,  # [verified] New Albany centroid = NOAA Atlas-14 point
    design_lon=-82.7763,
    corridor_name="Rocky Fork-Blacklick / Big Walnut corridor",  # [inference] the Scioto-side New Albany reach
    dominant_hsg="C",  # [inference] central-Ohio glaciated till plain (Big Walnut headwaters), moderately-to-poorly drained
    hsg_citation=(
        "New Albany / Licking County sits on the central-Ohio glaciated till plain (Big Walnut / "
        "Rocky Fork headwaters), not a buried-valley outwash aquifer - so the soils are the "
        "moderately-to-poorly-drained till HSG C/D, unlike the Miami branch's well-drained HSG B "
        "buried valleys; [inference] pending an SSURGO area-weighted confirmation (onboard SSURGO "
        "needs a footprint)"
    ),
    pre_cover="TODO",  # [open] development land-cover scenario — pending an identified site
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},  # [open] pending the NOAA Atlas-14 pull (onboard corridor-DDF step)
    parcels_relpath="reference/new-albany/parcel-assemblage.geojson",
    footprint_relpath="extracted/new-albany/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/new-albany/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/new-albany/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/new-albany/baseline.yaml",
    rsei_relpath="reference/rsei/new-albany/inventory.yaml",
    consumer_energy_relpath="reference/eia/new-albany/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/new-albany/demand-pressure.yaml",
    grid_relpath="reference/eia/new-albany/grid-profile.yaml",
    # NOAA 2023 station selection anchored on the two QTS lots (air/new-albany/met-stations.yaml).
    air_surface_station="724280-14821",
    air_upperair_station="USM00072426",
    toxic_corridor_bbox=(
        0.0,
        0.0,
        0.0,
        0.0,
    ),  # [open] pending the corridor (the New Albany business-park reach)
    # [verified] Scioto-side (Rocky Fork+Blacklick→Big Walnut→Scioto); [open] the Intel/Licking side
    # discharges S. Fork Licking→Muskingum, and Intel's PROCESS wastewater goes to Columbus' sewer.
    plant_receiving={},  # [open] pending the New Albany-area WWTP NPDES fact sheet(s)
    abstraction_gage="03228500",  # [verified] Big Walnut Creek at Central College OH (Scioto-side at-site reach)
    supply_gage_primary="03228500",  # [verified] Big Walnut Creek at Central College
    supply_gage_secondary="03229500",  # [verified] Big Walnut Creek at Rees (the larger downstream reach)
    passby_primary_cfs=0.0,  # [open] pending the in-stream passby minimum
    passby_secondary_cfs=0.0,  # [open]
    facilities=(
        SiteFacility(
            name="QTS New Albany I",
            hb176=HB176Assessment(
                as_of="2027-01-02",
                incentive=(
                    "The state approved a 15-year exemption in December 2023 naming QTS New "
                    "Albany I and related entities. The city agenda names QTS NAL TX I for two "
                    "separate sites. Local coverage at 1225 Beech Road remains open."
                ),
                outstanding=(
                    "Match the adopted city resolutions and any assignments to the two auditor "
                    "lots. Do not transfer a related company's authorization or a neighboring "
                    "campus's exemption."
                ),
                geography=(
                    "Start with Licking County parcels 094-106404-00.009 and .010. Check "
                    "municipal and school boundaries independently of the 1235 and 785 Beech Road "
                    "facilities."
                ),
                environment=(
                    "The air permit identifies emergency equipment. Confirm the cooling system "
                    "for each building and separate the first fill from recurring water "
                    "deliveries."
                ),
                analysis_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/research/ohio-hb176-2027-01-02/findings.md#qts-new-albany-i"
                ),
                records_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/extracted/new-albany/data-centers.md"
                ),
            ),
            key="qts-new-albany-i",
            map_boundary=FacilityBoundary(
                basis="tax_map",
                identifiers=("094-106404-00.009", "094-106404-00.010"),
                citation=(
                    "[reference] Licking County Auditor. QTS tax lots at 1225 Beech Road SW, the "
                    "address in Ohio EPA P0134868."
                ),
            ),
            status=FacilityLifecycle.CONFIRMED,
            operator="QTS New Albany I, LLC",
            operator_citation="[verified] Ohio EPA P0134868, facility 0145000602, 1225 Beech Road SW, p. 1.",
            genset_count=102,
            genset_mw=2.5,
            genset_rating_basis=GensetRatingBasis.DISCLOSED,
            it_load_mw=224.4,
            it_load_low_mw=183.6,
            it_load_high_mw=244.8,
            air_permit_citation=(
                "[verified] Ohio EPA P0134868 (eDoc 2696198), pp. 7-8, 25, P001-P102. "
                "Permitted alternatives of 2.25 or 2.50 MWe per unit. [inference] Upper-rating "
                "scenario at 88%, range from 80% of the smaller fleet to 96% of the larger. "
                "Installed mix and redundancy unknown. See new-albany/data-centers.md."
            ),
            cooling_model=CoolingModelType.CLOSED_LOOP_DRY,
            cooling_model_source="reference",
            cooling_model_citation=(
                "[reference] QTS assigns the Freedom design to its 93-acre New Albany "
                "development (QTS Expands Development into Ohio, November 27, 2023). Its "
                "2022 Sustainability Report, p. 34, describes pumped refrigerant and outside "
                "air without cooling water. [inference] Apply dry rejection to the NAL1 "
                "pair at 1235 and 1225 Beech Road. The 222 MW announcement covers a wider "
                "development. Installed equipment and fill remain open. "
                "See data/extracted/new-albany/data-centers.md."
            ),
        ),
    ),
    serving_utility_citation=(
        "EIA-861 service territory (Ohio Power Co #14006) + PJM AEP zone; AEP Ohio serves New "
        "Albany / the New Albany International Business Park. [verified] No municipal electric utility."
    ),
    lmp_usd_mwh=45.81,  # [reference] connector-sourced AEP-zone day-ahead annual mean (same PJM AEP zone as Lima, #121)
    lmp_citation=(
        "PJM AEP-zone day-ahead annual-mean LMP applied to New Albany (AEP Ohio territory, PJM AEP "
        "zone — the same zone as the Maumee sites); [reference] connector-sourced (#121)"
    ),
    lmp_pnode_id=8445784,  # [verified] PJM AEP zone (same pnode as Lima)
    lmp_pnode_name="AEP",
    county_name="Licking County, OH",  # [verified] (city core spans Franklin Co 39049; DC cluster = Licking 39089)
)


# The Scioto mainstem METRO CORE (Scioto epic #484, onboarding #486): Columbus / Franklin County —
# the largest municipal water user in the basin and AEP's HQ city. Receiving water = the Scioto
# River (the Olentangy joins downtown); supply is a MANAGED metro system (the O'Shaughnessy / Hoover
# / Griggs upground reservoirs + well fields), not a sole-source headwater. Sink = Ohio R. at
# Portsmouth. Grid is PINNED: AEP Ohio (Ohio Power #14006), PJM AEP zone (AEP HQ is Columbus).
_COLUMBUS = SiteProfile(
    slug="columbus",
    basin="scioto",  # [verified] Scioto River mainstem → Ohio River (HUC-8 05060001)
    nwis_sites=[
        "03227500",  # [verified] Scioto River at Columbus OH (at-site mainstem/abstraction reach; DV since 1920)
        "03226800",  # [verified] Olentangy River near Worthington OH (Olentangy supply reach; 03227000 at Columbus has no discharge record)
    ],
    nasa_power_lat=39.9859,  # [verified] Columbus, OH city centroid (Census TIGER place 3918000)
    nasa_power_lon=-82.9856,
    rsei_fips="39049",  # [verified] Franklin County, OH
    econ_fips="39049",
    eia861_utility_number=14006,  # [verified] Ohio Power Co (AEP Ohio HQ Columbus); PJM AEP zone
    parcels_url=(  # [reference] substitute = the OGRIP Ohio statewide parcels public view, scoped to County='Franklin'
        # (the Franklin County Auditor also hosts a fuller native owner+CAMA layer — a follow-up upgrade)
        "https://services2.arcgis.com/MlJ0G8iWUyC7jAmu/arcgis/rest/services/"
        "OhioStatewidePacels_full_view/FeatureServer/0"
    ),
    zoning_url=(  # [verified] City of Columbus "All Base Zoning" (polygon-only district catalog; city limits only)
        "https://maps2.columbus.gov/arcgis/rest/services/Applications/Zoning/MapServer/31"
    ),
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28)
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    hydro_utm_epsg=32617,  # [verified] UTM 17N (Columbus ~82.99 degW; zone 17 spans 84-78 degW)
    gis_parcel=OHIO_STATEWIDE_PARCEL_SCHEMA.model_copy(
        update={"reference_dir": "columbus-gis", "query_scope": "County='Franklin'"}
    ),  # [reference] OGRIP scoped to Franklin; the Franklin County Auditor native owner+CAMA layer is a follow-up upgrade
    gis_zoning=None,  # [open] City of Columbus zoning is polygon-only (district catalog, city limits); schema-wiring deferred
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "columbus-gis"}),
    design_lat=39.9859,  # [verified] Columbus centroid = NOAA Atlas-14 point
    design_lon=-82.9856,
    corridor_name="Scioto-Olentangy metro corridor",  # [inference] the downtown Scioto mainstem reach
    dominant_hsg="C",  # [inference] central-Ohio glaciated till plain (Scioto valley), moderately-to-poorly drained
    hsg_citation=(
        "Columbus / Franklin County sits in the central-Ohio Scioto valley on glaciated till + "
        "valley-fill alluvium - a managed metro supply (the O'Shaughnessy/Hoover/Griggs upground "
        "reservoirs + well fields), not a sole-source buried-valley aquifer - so the uplands are "
        "moderately-to-poorly-drained till HSG C/D; [inference] pending an SSURGO area-weighted "
        "confirmation (onboard SSURGO needs a footprint)"
    ),
    pre_cover="TODO",  # [open] development land-cover scenario — pending an identified site
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},  # [open] pending the NOAA Atlas-14 pull (onboard corridor-DDF step)
    parcels_relpath="reference/columbus/parcel-assemblage.geojson",
    footprint_relpath="extracted/columbus/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/columbus/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/columbus/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/columbus/baseline.yaml",
    rsei_relpath="reference/rsei/columbus/inventory.yaml",
    consumer_energy_relpath="reference/eia/columbus/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/columbus/demand-pressure.yaml",
    grid_relpath="reference/eia/columbus/grid-profile.yaml",
    toxic_corridor_bbox=(
        0.0,
        0.0,
        0.0,
        0.0,
    ),  # [open] pending the corridor (the Columbus metro industrial reach)
    plant_receiving={},  # [open] pending the Columbus WWTP NPDES fact sheet(s) (Jackson Pike / Southerly)
    abstraction_gage="03227500",  # [verified] Scioto River at Columbus OH
    supply_gage_primary="03227500",  # [verified] Scioto River at Columbus
    supply_gage_secondary="03226800",  # [verified] Olentangy River near Worthington
    passby_primary_cfs=0.0,  # [open] pending the in-stream passby minimum
    passby_secondary_cfs=0.0,  # [open]
    facilities=(
        _treatment_works(
            "Jackson Pike Wastewater Treatment Plant",
            "City of Columbus",
            "4PF00000*QD",
            "OH0024732",
            "oepa/columbus/4PF00000.npdes.yaml",
            tax_ids=("010-095230",),
        ),
    ),
    serving_utility_citation=(
        "EIA-861 service territory (Ohio Power Co #14006, AEP HQ Columbus) + PJM AEP zone. [verified]"
    ),
    lmp_usd_mwh=45.81,  # [reference] connector-sourced AEP-zone day-ahead annual mean (same PJM AEP zone as Lima, #121)
    lmp_citation=(
        "PJM AEP-zone day-ahead annual-mean LMP applied to Columbus (AEP Ohio HQ, PJM AEP zone); "
        "[reference] connector-sourced (#121)"
    ),
    lmp_pnode_id=8445784,  # [verified] PJM AEP zone (same pnode as Lima)
    lmp_pnode_name="AEP",
    county_name="Franklin County, OH",  # [verified]
)


# The Muskingum basin's confluence city (epic #495, onboarding 2026-07-02): Coshocton /
# Coshocton County — where the Tuscarawas + Walhonding join to form the Muskingum. Data-center
# driver = Aligned Data Centers' Conesville mega-scale AI campus (~197 ac at the former AEP
# Conesville coal plant, groundbreaking Oct 11 2025, initial capacity mid-2026). Grid is PINNED:
# AEP Ohio (Ohio Power #14006, PJM AEP zone) — the Conesville Industrial Park is fed by on-site
# 138/345-kV AEP substations; Frontier Power co-op serves the surrounding rural territory, not the
# park load. No committed Muskingum POTW inventory yet → the basin screen degrades to empty (the
# documented behavior in hydrology/basin.py), never borrowing another basin's dischargers.
_COSHOCTON = SiteProfile(
    slug="coshocton",
    basin="muskingum",  # [verified] Tuscarawas + Walhonding → Muskingum River → Ohio River (subregion 0504)
    nwis_sites=[
        "03129000",  # [verified] Tuscarawas River at Newcomerstown OH (upstream confluence input; DA 2,443 mi²)
        "03138500",  # [verified] Walhonding River below Mohawk Dam at Nellie OH (Walhonding confluence input; DA 1,505 mi²)
        "03150000",  # [verified] Muskingum River at McConnelsville OH (downstream mainstem; DA 7,422 mi²)
    ],
    nasa_power_lat=40.272,  # [verified] City of Coshocton centroid
    nasa_power_lon=-81.860,
    rsei_fips="39031",  # [verified] Coshocton County, OH
    econ_fips="39031",
    eia861_utility_number=14006,  # [verified] Ohio Power Co (AEP Ohio); the Conesville Industrial Park/DC load is AEP (138/345-kV substations), not the Frontier Power rural co-op
    parcels_url=(  # [reference] OGRIP Ohio statewide parcels public view, scoped to County='Coshocton'
        "https://services2.arcgis.com/MlJ0G8iWUyC7jAmu/arcgis/rest/services/"
        "OhioStatewidePacels_full_view/FeatureServer/0"
    ),
    zoning_url="TODO",  # [open] pending a Coshocton County / City of Coshocton zoning REST discovery
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28)
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    hydro_utm_epsg=32617,  # [verified] UTM 17N (Coshocton ~81.86 degW; zone 17 spans 84-78 degW)
    gis_parcel=OHIO_STATEWIDE_PARCEL_SCHEMA.model_copy(
        update={"reference_dir": "coshocton-gis", "query_scope": "County='Coshocton'"}
    ),  # [reference] OGRIP scoped to Coshocton
    gis_zoning=None,  # [open] pending a Coshocton zoning-layer discovery
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "coshocton-gis"}),
    design_lat=40.272,  # [verified] city centroid = NOAA Atlas-14 point
    design_lon=-81.860,
    corridor_name="Tuscarawas-Walhonding-Muskingum confluence corridor",  # [inference]
    dominant_hsg="C",  # [inference] Muskingum valley: valley-fill alluvium over unglaciated-plateau till/bedrock
    hsg_citation=(
        "Coshocton sits at the Tuscarawas/Walhonding confluence in the unglaciated Allegheny "
        "Plateau's Muskingum valley — valley-fill alluvium in the floodplain over till/bedrock "
        "uplands; [inference] pending an SSURGO area-weighted confirmation (onboard SSURGO needs "
        "a footprint)"
    ),
    pre_cover="TODO",  # [open] development land-cover scenario — pending an identified site
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},  # [open] pending the NOAA Atlas-14 pull (onboard corridor-DDF step)
    parcels_relpath="reference/coshocton/parcel-assemblage.geojson",
    footprint_relpath="extracted/coshocton/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/coshocton/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/coshocton/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/coshocton/baseline.yaml",
    rsei_relpath="reference/rsei/coshocton/inventory.yaml",
    consumer_energy_relpath="reference/eia/coshocton/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/coshocton/demand-pressure.yaml",
    grid_relpath="reference/eia/coshocton/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),  # [open] pending an identified corridor
    plant_receiving={},  # [open] pending the Coshocton WWTP NPDES fact sheet (4.4 MGD → Muskingum River)
    abstraction_gage="03150000",  # [inference] Muskingum at McConnelsville (downstream mainstem; no discharge gage at Coshocton)
    supply_gage_primary="03129000",  # [verified] Tuscarawas at Newcomerstown (confluence input)
    supply_gage_secondary="03138500",  # [verified] Walhonding below Mohawk Dam at Nellie (confluence input)
    passby_primary_cfs=0.0,  # [open] pending the in-stream passby minimum
    passby_secondary_cfs=0.0,  # [open]
    facilities=(
        _treatment_works(
            "Coshocton Wastewater Treatment Plant",
            "City of Coshocton",
            "0PD00004*MD",
            "OH0024775",
            "oepa/coshocton/0PD00004.npdes.yaml",
            tax_ids=("0351530000900",),
        ),
        SiteFacility(
            name="Aligned CMH-02 (Conesville)",
            hb176=HB176Assessment(
                as_of="2027-01-02",
                incentive=(
                    "Coshocton County voted on December 21, 2026 to sign Tax Increment Financing "
                    "Agreement No. 1 with the port authority, Conesville Industrial Park and "
                    "Aligned. That vote is evidence of a pre-cutoff deal."
                ),
                outstanding=(
                    "Trace the underlying exemption resolution, signatures, parcels and service "
                    "payments. The vote to sign alone does not settle which buildings receive an "
                    "exemption or when."
                ),
                geography=(
                    "Locate the Aligned building footprint within the former plant tract. Check "
                    "township, village and school boundaries before assigning Conesville "
                    "households."
                ),
                environment=(
                    "Aligned describes air cooling with a recirculating loop. Identify fill, "
                    "maintenance water and the sewer endpoint. Keep the former power plant's "
                    "water rights separate."
                ),
                analysis_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/research/ohio-hb176-2027-01-02/findings.md#aligned-cmh-02"
                ),
                records_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/extracted/coshocton/data-centers.md"
                ),
            ),
            key="aligned-cmh-02",
            status=FacilityLifecycle.CONFIRMED,
            operator="Aligned Data Centers",
            operator_citation=(
                "[verified] Ohio EPA P0138243 p. 6 names Aligned CMH Conesville at 47201 "
                "County Road 273, matching the CMH-02 address and construction permit 0GC04677*AG."
            ),
            equipment=PermitEquipment(
                record="coshocton/data-centers.md",
                generators=41,
                generator_groups={"P001-P037": 37, "House P038-P041": 4},
                scope="Initial installation. Exclude the four 1.5 MW house units from IT sizing.",
            ),
            genset_count=37,
            genset_mw=3.0,
            genset_rating_basis=GensetRatingBasis.DISCLOSED,
            load_scope="Initial installation under P0138243. Full campus buildout remains open.",
            it_load_mw=97.7,
            it_load_low_mw=88.8,
            it_load_high_mw=106.6,
            air_permit_citation=(
                "[verified] Ohio EPA final PTI P0138243, facility 0616005030, eDoc 3817184, "
                "pp. 6, 27 and 33 (data/extracted/coshocton/data-centers.md). P001-P037 "
                "are rated 3,000 ekW each. Exclude four 1,500 ekW house units. [inference] "
                "37 x 3 MW gives 111 MW backup. IT assumes 80-96% of backup, central 88%. "
                "This covers the initial permit only. The reported 340 MW at full buildout "
                "has no stated IT share. Installed equipment and actual demand remain open."
            ),
            cooling_model=CoolingModelType.CLOSED_LOOP_DRY,
            cooling_model_source="reference",
            cooling_model_citation=(
                "[reference] Aligned, Coshocton County community FAQ, June 2026, p. 2. "
                "Air-cooled heat rejection and a sealed loop with deionized water. Initial "
                "fill and maintenance volumes remain open. See data/extracted/coshocton/data-centers.md."
            ),
        ),
    ),
    serving_utility_citation=(
        "AEP Ohio (Ohio Power Co #14006, PJM AEP zone) — the Conesville Industrial Park is fed by "
        "on-site 138/345-kV AEP substations per the park utility page; Frontier Power Company co-op "
        "serves the surrounding rural territory, not the park / data-center load. [verified]"
    ),
    lmp_usd_mwh=45.81,  # [reference] connector-sourced AEP-zone day-ahead annual mean (same PJM AEP zone as Lima)
    lmp_citation=(
        "PJM AEP-zone day-ahead annual-mean LMP applied to Coshocton (AEP Ohio, PJM AEP zone); "
        "[reference] connector-sourced (#121)"
    ),
    lmp_pnode_id=8445784,  # [verified] PJM AEP zone (same pnode as Lima)
    lmp_pnode_name="AEP",
    county_name="Coshocton County, OH",  # [verified]
)


# The Scioto basin's southern anchor (onboarding 2026-07-02): Piketon / Pike County — the former
# Portsmouth Gaseous Diffusion Plant (a DOE reservation). Data-center driver = SB Energy's PORTS
# Technology Campus (operating entity New Day Data Centers LLC): a 10 GW data-center load with
# ~9.2 GW of on-site natural-gas generation, groundbreaking March 20 2026 — the largest single
# data-center project announced in the U.S. Grid interconnect = AEP Ohio (Ohio Power #14006, PJM
# AEP zone; $4.2B in AEP 765-kV upgrades, SB-Energy-funded). South Central Power co-op serves the
# surrounding rural territory, not the campus interconnect. Water is officially undisclosed — the
# Scioto is the likely receiving water but is [open] pending a permit, not asserted here.
_PIKETON = SiteProfile(
    slug="piketon",
    basin="scioto",  # [verified] Scioto River mainstem → Ohio River (subregion 0506)
    nwis_sites=[
        "03237020",  # [verified] Scioto River at Piketon OH (at-site reach; DA 5,836 mi²; DV since 2001)
        "03234500",  # [verified] Scioto River at Higby OH (upstream long-record mainstem; DA 5,131 mi²; DV since 1930)
    ],
    nasa_power_lat=39.068,  # [verified] Piketon village centroid
    nasa_power_lon=-83.014,
    rsei_fips="39131",  # [verified] Pike County, OH
    econ_fips="39131",
    eia861_utility_number=14006,  # [verified] Ohio Power Co (AEP Ohio); the PORTS interconnect is AEP (765-kV), not the South Central Power rural co-op
    parcels_url=(  # [reference] OGRIP Ohio statewide parcels public view, scoped to County='Pike'
        "https://services2.arcgis.com/MlJ0G8iWUyC7jAmu/arcgis/rest/services/"
        "OhioStatewidePacels_full_view/FeatureServer/0"
    ),
    zoning_url="TODO",  # [open] pending a Pike County / Scioto Township zoning REST discovery
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28)
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    hydro_utm_epsg=32617,  # [verified] UTM 17N (Piketon ~83.01 degW; zone 17 spans 84-78 degW)
    gis_parcel=OHIO_STATEWIDE_PARCEL_SCHEMA.model_copy(
        update={"reference_dir": "piketon-gis", "query_scope": "County='Pike'"}
    ),  # [reference] OGRIP scoped to Pike
    gis_zoning=None,  # [open] pending a Pike County zoning-layer discovery
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "piketon-gis"}),
    design_lat=39.068,  # [verified] village centroid = NOAA Atlas-14 point
    design_lon=-83.014,
    corridor_name="Scioto River (Piketon) corridor",  # [inference] the at-site Scioto reach
    dominant_hsg="C",  # [inference] Scioto valley-fill alluvium over unglaciated-plateau uplands
    hsg_citation=(
        "Piketon sits in the Scioto River valley at the edge of the unglaciated Allegheny Plateau "
        "— valley-fill alluvium/terrace in the floodplain over till/bedrock uplands; [inference] "
        "pending an SSURGO area-weighted confirmation (onboard SSURGO needs a footprint)"
    ),
    pre_cover="TODO",  # [open] development land-cover scenario — pending an identified site
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},  # [open] pending the NOAA Atlas-14 pull (onboard corridor-DDF step)
    parcels_relpath="reference/piketon/parcel-assemblage.geojson",
    footprint_relpath="extracted/piketon/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/piketon/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/piketon/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/piketon/baseline.yaml",
    rsei_relpath="reference/rsei/piketon/inventory.yaml",
    consumer_energy_relpath="reference/eia/piketon/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/piketon/demand-pressure.yaml",
    grid_relpath="reference/eia/piketon/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),  # [open] pending an identified corridor
    plant_receiving={},  # [open] the PORTS water/wastewater plan is officially undisclosed (no NPDES issued)
    abstraction_gage="03237020",  # [verified] Scioto River at Piketon (at-site reach)
    supply_gage_primary="03237020",  # [verified] Scioto River at Piketon
    supply_gage_secondary="03234500",  # [verified] Scioto River at Higby (upstream long-record)
    passby_primary_cfs=0.0,  # [open] pending the in-stream passby minimum
    passby_secondary_cfs=0.0,  # [open]
    # The PORTS proposal remains separate from the village authorization.
    facilities=(
        _treatment_works(
            "Piketon Wastewater Treatment Works",
            "Village of Piketon",
            "0PB00031*KD",
            "OH0027031",
            "oepa/piketon/0PB00031.npdes.yaml",
            tax_ids=("210050020000", "210000196000"),
        ),
        SiteFacility(
            name="PORTS-Pike Technology Campus",
            hb176=HB176Assessment(
                as_of="2027-01-02",
                incentive=(
                    "The federal-land exclusion likely covers the planned building on leased "
                    "federal land. It could also cover adjacent private phases developed as "
                    "part of the same integrated campus. A later tax award alone would not "
                    "override either agreement exclusion."
                ),
                outstanding=(
                    "SB Energy describes one campus across separately permitted areas. Match "
                    "the federal lease exhibit to each private phase and its shared "
                    "infrastructure. Pike County's November 2026 term sheet was nonbinding. "
                    "Proposed county payments are separate from homeowner credits."
                ),
                geography=(
                    "A Scioto Township option follows a historic Atomic Energy Commission "
                    "boundary. A separate Seal Township option went to Oklo. Verify which "
                    "parcels serve the data center before assigning any township or municipal "
                    "credits."
                ),
                environment=(
                    "The federal-land test does not decide water reporting. Separate cooling-loop "
                    "fill and makeup from gas generation and cleanup wells. Ohio EPA's December "
                    "water certification concerns impacts to streams and wetlands. It establishes "
                    "no operating withdrawal or discharge rate."
                ),
                analysis_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/research/ohio-hb176-2027-01-02/findings.md#ports-pike"
                ),
                records_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/extracted/piketon/data-centers.md"
                ),
            ),
            key="ports-pike",
            hb176_federal_lease=(
                "The SB Energy S-1 reports that Pike County Portsmouth DC LLC signed a "
                "Department of Energy lease on February 26, 2026 for one data center building. "
                "Most planned buildings are on private land. The federal exclusion may apply. "
                "Check the lease, parcel boundaries and integrated project plans before "
                "estimating homeowner funding."
            ),
            status=FacilityLifecycle.CONFIRMED,
            operator="SB Energy (developer)",
            operator_citation=(
                "[verified] SB Energy S-1/A, November 19, 2026, accession 0001628280-26-075026, "
                "PORTS-Pike Technology Campus. See data/extracted/piketon/data-centers.md."
            ),
            it_load_mw=8000.0,
            it_load_low_mw=8000.0,
            it_load_high_mw=8000.0,
            it_load_source=ItLoadGrounding.DISCLOSURE,
            it_load_citation=(
                "[verified] SB Energy S-1/A, accession 0001628280-26-075026, definitions of "
                "PORTS-Pike Technology Campus and GW-IT. Approximately 8 GW of critical IT "
                "capacity across 17 planned buildings, excluding ancillary loads. Repeated "
                "endpoints express one disclosed design value. Actual demand remains open."
            ),
            cooling_model=CoolingModelType.CLOSED_LOOP_DRY,
            cooling_model_source="reference",
            cooling_model_citation=(
                "[reference] OpenAI, openai.com/index/openai-joins-ports-pike-project, "
                "August 17, 2026. Air-cooled recirculating loops for the data center. "
                "Initial fill, makeup and the separate generation facilities are outside this claim."
            ),
        ),
    ),
    serving_utility_citation=(
        "AEP Ohio (Ohio Power Co #14006, PJM AEP zone). The PORTS load is AEP's: PJM TEAC need "
        "AEP-2026-OH004 (2026-04-07) plans an 800 MW customer near Piketon on AEP's new Monza "
        "345 kV station [verified]; AEP's 765-kV Piketon-area OPSB cases (Baku-Gavin "
        "26-0426-EL-BTX et al.) are customer-funded per AEP [reference], and the $4.2B total is "
        "announcement/county-fact-sheet only [reference]. South Central Power Company co-op serves "
        "the surrounding rural Pike County territory, not the campus [reference]."
    ),
    lmp_usd_mwh=45.81,  # [reference] connector-sourced AEP-zone day-ahead annual mean (same PJM AEP zone as Lima)
    lmp_citation=(
        "PJM AEP-zone day-ahead annual-mean LMP applied to Piketon (AEP Ohio, PJM AEP zone); "
        "[reference] connector-sourced (#121)"
    ),
    lmp_pnode_id=8445784,  # [verified] PJM AEP zone (same pnode as Lima)
    lmp_pnode_name="AEP",
    county_name="Pike County, OH",  # [verified]
)


# The Sandusky/Lake-Erie shoreline point (onboarding 2026-07-02): Sandusky / Erie County — a
# DIRECT-to-Lake-Erie site, NOT the Sandusky River mainstem. Data-center driver = Aligned Data
# Centers' NEO-01 campus (Perkins Township, 2509 Hayes Ave, ~129 ac brownfield of the former
# KBI/GM bearing plant; groundbreaking May 2024; first building 96 MW, campus >200 MW). Basin
# nuance: the Aligned parcel + the Sandusky WWTP discharge to Sandusky Bay → Lake Erie; the local
# creeks (Pipe/Mills) are coded HUC 04100011 "Sandusky River & Sandusky Bay Tributaries" while the
# adjacent direct-Lake-Erie tributaries are 04100012 (Huron-Vermilion). Registered under the
# network's `sandusky` branch (the Sandusky Bay estuary system), receiving water = Sandusky Bay,
# NOT the Sandusky River — do not screen against a Sandusky-River 7Q10. Grid = FirstEnergy / PJM
# ATSI (Ohio Edison #13998, named by FirstEnergy's OPSB 26-0527-EL-BLN substation filing for the
# Aligned customer — see data/extracted/sandusky/data-centers.md §3).
_SANDUSKY = SiteProfile(
    slug="sandusky",
    basin="sandusky",  # [verified as Sandusky-Bay estuary system] direct to Sandusky Bay → Lake Erie; NOT the Sandusky River mainstem (see note above)
    nwis_sites=[
        "04199000",  # [reference] Huron River at Milan OH (nearest active discharge gage; DA 371 mi²) — Pipe/Mills Creek have no USGS flow gage
        "04199155",  # [reference] Old Woman Creek at Berlin Rd near Huron OH (nearest small-watershed gage; DA 22.1 mi²)
    ],
    nasa_power_lat=41.4489,  # [verified] City of Sandusky centroid (the Aligned parcel is in Perkins Twp just south, ~41.42/-82.71)
    nasa_power_lon=-82.7080,
    # [derived] AERMET stations — owed since the facility carries a genset fleet (final PTI
    # P0137086, #1377). Nearest to the facility anchor with a full 2023 record, per
    # data/reference/air/sandusky/met-stations.yaml: Lorain County Regional (KLPR, 46.2 km — a
    # nearer station, ISD A07086-00468 at 15.5 km, was passed over for 2023 recovery of 93.1%,
    # below AERMET's per-quarter floor) + the White Lake, MI radiosonde (154.0 km). Representativeness is
    # [open], and on a Lake Erie shoreline site the lake breeze makes it a real question.
    air_surface_station="725214-04849",
    air_upperair_station="USM00072632",
    rsei_fips="39043",  # [verified] Erie County, OH
    econ_fips="39043",
    eia861_utility_number=13998,  # [verified] Ohio Edison Co (FirstEnergy, PJM ATSI) — the OPSB 26-0527-EL-BLN Letter of Notification (read, #1385) names Ohio Edison as co-applicant extending the retail feeds to Aligned NEO PropCo
    ba_code="PJM",  # pin the BA explicitly (#13998 is now in SERVING_UTILITIES) (Ohio Edison = PJM ATSI) — B2/#1639
    rto_name="PJM Interconnection",
    parcels_url=(  # [verified] Erie County GIS auditor-CAMA parcels (#1375; replaces the 2023 OGRIP slice)
        "https://arcgis.eriecounty.oh.gov/arcgisdev/rest/services/WMAS/Parcels/MapServer/0"
    ),
    zoning_url=(  # [verified] Perkins Township parcel-level zoning (ArcGIS Online; last edited 2019)
        "https://services3.arcgis.com/r00vmm8eIzAwdHlO/arcgis/rest/services/"
        "Perkins_Zoning/FeatureServer/0"
    ),
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28)
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    hydro_utm_epsg=32617,  # [verified] UTM 17N (Sandusky ~82.71 degW; zone 17 spans 84-78 degW)
    gis_parcel=ERIE_PARCEL_SCHEMA,  # [verified] owner + CAMA on one county layer (#1375)
    gis_zoning=PERKINS_ZONING_SCHEMA,  # [verified] layer exists; 2019-dated, see its caveats
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "sandusky-gis"}),
    design_lat=41.4489,  # [verified] city centroid = NOAA Atlas-14 point
    design_lon=-82.7080,
    corridor_name="Sandusky Bay / Lake Erie shoreline corridor",  # [inference] the direct-to-bay reach
    dominant_hsg="C/D",  # [verified] SSURGO over the committed Aligned parcel (#1375) — dual, recorded verbatim
    hsg_citation=(
        "[verified] USDA NRCS SSURGO via Soil Data Access, 8x8 grid sample over "
        "reference/sandusky/parcel-assemblage.geojson (onboard ssurgo-hsg, 2026-12-18): of 28 "
        "interior points only 10 carry a rated dominant component — C/D 8, D 2 — so C/D is the "
        "dominant RATED group. The other 18 return no HSG: a spot check puts them on Udorthents, "
        "loamy, 0-6% slopes (UdB), the cut-and-fill made land of the former KBI/GM bearing plant, "
        "which SSURGO does not rate. The rating therefore describes the undisturbed margin, not "
        "the fill that covers most of the parcel. Replaces the prior [inference] of a flat 'C'."
    ),
    pre_cover="TODO",  # [open] development land-cover scenario — pending an identified site
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},  # [open] pending the NOAA Atlas-14 pull (onboard corridor-DDF step)
    parcels_relpath="reference/sandusky/parcel-assemblage.geojson",  # [verified] Aligned NEO PropCo's one parcel, 128.66 ac (#1375)
    footprint_relpath="extracted/sandusky/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/sandusky/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/sandusky/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/sandusky/baseline.yaml",
    rsei_relpath="reference/rsei/sandusky/inventory.yaml",
    consumer_energy_relpath="reference/eia/sandusky/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/sandusky/demand-pressure.yaml",
    grid_relpath="reference/eia/sandusky/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),  # [open] pending an identified corridor
    # [verified] The campus's sanitary sewage goes to the City of Sandusky WPC (#1384): Aligned's
    # application for Ohio EPA PTI DSWPTI-251011 (issued 2025-10-22) names "Sandusky WWTP" as the
    # receiving facility and its NPDES permit "2PF00001*QD", at a design flow of 0.0079 MGD for the
    # NEO01 building. That plant discharges to Sandusky Bay (2PF00001*SD, committed). The 3.8 MGD
    # carried here before had no source; the permit's own basis is 15.7 MGD average design flow.
    # Water SUPPLY (Erie County) and any process/cooling draw stay [open]; the 2026-12-20 portal
    # search found no permit discharging them. The key is not a watch-item id: Sandusky commits
    # no watch-items.geojson yet, so this is the fallback receiving water only. No 7Q10
    # screening: the bay is an embayment, not a reach.
    plant_receiving={
        "sandusky-wpc": (
            "Sandusky Bay (Lake Erie), outfall 2PF00001001",
            "Ohio EPA NPDES 2PF00001*SD, City of Sandusky WPC, Part II station table: outfall "
            "001 discharges 'approximately 1900 feet north into Sandusky Bay' "
            "(data/extracted/oepa/sandusky/2PF00001.npdes.yaml); the campus connects per Ohio "
            "EPA PTI DSWPTI-251011 application, receiving facility 'Sandusky WWTP', NPDES "
            "'2PF00001*QD', 0.0079 MGD design (data/extracted/sandusky/data-centers.md §4)",
        ),
    },
    abstraction_gage="04199000",  # [reference] Huron River at Milan (nearest active discharge gage; no gage on the site's own creeks)
    supply_gage_primary="TODO",  # [open] refill supply gage — pending the site's water-balance model
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,  # [open] in-stream passby minimums — pending the model
    passby_secondary_cfs=0.0,
    # grid / facility — the Aligned NEO-01 campus (#1376), declared at the depth the record
    # supports and no deeper. Identity, operator, land and the four documented incentive
    # instruments are [verified] (data/extracted/sandusky/data-centers.md). The power basis is the
    # FINAL Ohio EPA air PTI P0137086 (#1377, issued 2024-12-27; data/extracted/oepa/sandusky/
    # P0137086.pti.yaml): 186 emergency ULSD generators, of which the 182 hall units (Groups 1-4)
    # are each rated 3000 ekW IN THE ISSUED PERMIT — the network's first `disclosed` rating, no CBI
    # redaction (contrast Lima's draft-only ~2,750 ekW). The four house units carry heat input
    # only (14.14 mmBtu/hr) and are not counted. That wired permit makes `is_instrument_grounded`
    # True, so the facility domain reads `live`. The permit is DIESEL BACKUP: it neither confirms
    # nor rules out the withdrawn ~282 MW gas-engine claim, which stays unattributed. Still [open]:
    # installed cooling equipment (the announced design is [reference]), the end use (no tenant is named), and the redundancy
    # configuration behind the IT load. `air_permit_relpath` is deliberately NOT wired. The reader
    # (`watermark.air.permit`) now takes this permit's fuel-use formula and its lb/gal NOx factors
    # as stated — Tables 1-2 (NOx) and, since the 2026-12-23 re-extraction, Tables 3-4 (CO) —
    # and two things, both the permit's own, still stop a faithful scenario. (1) The permit
    # counts gallons and states no hourly fuel burn; heat input is given for Groups 1, 2 and 5
    # only and turning it into gal/hr needs a fuel heating value the permit does not state — an
    # assumption held for review. (2) Groups 3-4 (140 of the 182 hall units) are licensed against
    # three alternate engine models whose NOx factors differ, and the profile's 182-unit fleet
    # spans Groups 1-4, whose factors run from 0.011 to 0.474 lb/gal at low load — the model
    # refuses to rate that fleet at one group's figure.
    facilities=(
        SiteFacility(
            name="Aligned NEO-01 (Perkins Township)",
            hb176=HB176Assessment(
                as_of="2027-01-02",
                incentive=(
                    "Perkins Township approved tax increment financing in December 2023 and "
                    "continued it in March 2025. Our reading places that original incentive "
                    "before the cutoff."
                ),
                outstanding=(
                    "Match resolutions 2023-184, 2023-214 and 2025-37 to the executed agreements. "
                    "Check the owner's duties separately from the one-time $475,000 payment and "
                    "state equipment exemption."
                ),
                geography=(
                    "Start with Perkins Township in Erie County. Verify school intersections from "
                    "the tax map, independently of Sandusky's wastewater service area."
                ),
                environment=(
                    "The sanitary sewer installation permit identifies 0.0079 million gallons per "
                    "day to Sandusky. Verify whether any cooling water enters that line. Keep "
                    "stormwater permits separate."
                ),
                analysis_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/research/ohio-hb176-2027-01-02/findings.md#aligned-neo-01-perkins-township"
                ),
                records_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/extracted/sandusky/data-centers.md"
                ),
            ),
            map_boundary=FacilityBoundary(
                basis="holding",
                identifiers=("3201325000",),
                citation="[reference] Erie County Auditor · Aligned Data Centers NEO PropCo parcel",
            ),
            status=FacilityLifecycle.CONFIRMED,  # [verified] development agreement 2023-11-14; groundbreaking May 2024 [reference]; energized capacity [open]
            operator="Aligned Data Centers (NEO) Propco, LLC",
            operator_citation=(
                "[verified] the party named in Perkins Twp's development agreement, Res. 2023-184 "
                "(trustees, 2023-11-14), at 2509 Hayes Avenue; Ohio Tax Credit Authority 75%/15-yr "
                "Data Center Tax Exemption to the same entity (Governor's release, 2023-09-25). "
                "ATSI / Ohio Edison's OPSB 26-0527-EL-BLN Letter of Notification names the customer "
                "'Aligned Data Centers NEO PropCo LLC' [verified] as the applicants' statement (LoN "
                "pp. 1-2, read #1385). The deed instrument (KBI -> Aligned) is [open]."
            ),
            facility_type="data center campus (Aligned NEO-01; tenant and end use not named)",  # [verified] the incentives are for a data center; type beyond that [open]
            # [verified] final PTI P0137086, Section C: Groups 1-4 = 14 + 28 + 63 + 77 generators,
            # each "3000 ekW", diesel-fired (printed pp. 33, 41, 49, 58). House units P183-P186 excluded.
            equipment=PermitEquipment(
                record="oepa/sandusky/P0137086.pti.yaml",
                generators=186,
                generator_groups={
                    "Group 1": 14,
                    "Group 2": 28,
                    "Group 3": 63,
                    "Group 4": 77,
                    "House": 4,
                },
                towers=None,
                scope="Groups 1-4 cover 182 hall generators. Four more serve the buildings.",
            ),
            genset_count=182,
            genset_mw=3.0,
            genset_rating_basis=GensetRatingBasis.DISCLOSED,
            # No genset_total_mw: no backup TOTAL is stated anywhere on the record; 546 MW is this
            # profile's own arithmetic (182 x 3.0) and must be labelled derived wherever it renders.
            it_load_mw=480.0,  # [inference] N+1 convention IT ~= 0.88 x backup (546 MW) — the Fort Wayne ratio
            it_load_low_mw=437.0,  # [inference] 0.80 x 546 (Lima's 250/313 low ratio)
            it_load_high_mw=524.0,  # [inference] 0.96 x 546 (Lima's 300/313 high ratio)
            air_permit_citation=(
                "Ohio EPA Air PTI P0137086 (Facility 0322022037), FINAL, issued 2024-12-27, committed "
                "data/extracted/oepa/sandusky/P0137086.pti.yaml: 186 emergency ULSD generators — "
                "182 hall units x 3000 ekW (Groups 1-4, rating stated in the issued permit) + 4 "
                "house units at 14.14 mmBtu/hr; facility-wide synthetic-minor caps NOx 215.0 / CO "
                "207.9 tpy (rolling 12 mo, fuel-use formula). Permitted build-out across four "
                "buildings (NEO01 = 42 units; NEO02-NEO04 = 140, per Ohio EPA's write-up in the "
                "draft); a PTI authorizes installation, not what is built. IT load is DERIVED "
                "[inference] at the network's N+1 ratios; a 2N fleet would roughly halve it, and "
                "the redundancy configuration is not on the record."
            ),
            cooling_model=CoolingModelType.CLOSED_LOOP_DRY,
            cooling_model_source="reference",
            cooling_model_citation=(
                "[reference] Aligned's September 25, 2023 Perkins Township announcement names "
                "Delta3 waterless heat rejection for NEO-01. Its 2025 field update describes "
                "rooftop chillers. Township minutes (March 24, 2026, p. 4) describe a closed "
                "loop and trucked water. [inference] Apply dry rejection to the first building. "
                "Extension to all four buildings in the power screen is an assumption. Actual "
                "makeup and later equipment remain open. See sandusky/data-centers.md."
            ),
            disclosure_citation=(
                "[verified] 2509 Hayes Ave, Perkins Twp, Erie Co. OH, zoned I-2 Heavy Industrial and "
                "served water by Erie County (Perkins Twp trustees, 2025-03-25, written answers). "
                "Incentive instruments, all [verified] from sha256-pinned minutes and the Governor's "
                "release: Perkins TIF Res. 2023-214 (2023-12-19; 70/30; no bonds; $475,000 one-time "
                "payment — $300k Perkins Local Schools, $150k township, $25k EHOVE), TIRC "
                "continuation Res. 2025-37 (2025-03-25), development agreement Res. 2023-184, and "
                "the Ohio TCA 75%/15-yr Data Center Tax Exemption (2023-09-25; 18 jobs, $1.6M "
                "payroll). Floor area, investment, IT load, generation and cooling volume are all "
                "[open] — the press figures (129 ac, ~$52M purchase, '>$200M', 4 buildings / first "
                "~96 MW) are [reference] and not carried here. Serving utility Ohio Edison is "
                "[verified] as the applicants' statement in OPSB 26-0527-EL-BLN's Letter of "
                "Notification (LoN pp. 1-2, read #1385). See data/extracted/sandusky/data-centers.md."
            ),
        ),
        _treatment_works(
            "City of Sandusky Water Pollution Control wastewater treatment works",
            "City of Sandusky",
            "2PF00001*SD",
            "OH0027332",
            "oepa/sandusky/2PF00001.npdes.yaml",
            point=ProjectPoint(
                latitude=41.45134,
                longitude=-82.725,
                citation="[reference] EPA ECHO facility location for OH0027332, "
                "data/reference/echo/sandusky-wwtp.potw.yaml.",
            ),
        ),
    ),
    serving_utility_citation=(
        "FirstEnergy / PJM ATSI zone — Ohio Edison Co (#13998) serves the Aligned parcel: ATSI and "
        "Ohio Edison's OPSB 26-0527-EL-BLN (new 345/138 kV Sandusky South Substation, Perkins Twp) "
        "provides 'two 138 kV retail delivery points' for Aligned Data Centers NEO PropCo LLC "
        "[verified] as the applicants' statement in the Letter of Notification (read, #1385; ~155 MVA "
        "this phase). "
        "Perkins Twp's 2025-03-25 minutes say Aligned 'worked with Ohio Edison on supply updates'."
    ),
    lmp_usd_mwh=45.84,  # [reference] connector-sourced PJM ATSI-zone day-ahead annual mean (committed ATSI fixture)
    lmp_citation=(
        "PJM ATSI-zone day-ahead annual-mean LMP applied to Sandusky (FirstEnergy/Ohio Edison, PJM "
        "ATSI zone); [reference] connector-sourced (#121)"
    ),
    lmp_pnode_id=116013753,  # [verified] PJM ATSI zone
    lmp_pnode_name="ATSI",
    county_name="Erie County, OH",  # [verified]
)


# The network's first **Ohio River (direct)** node — West Union, Adams County, OHIO (#1117). Where
# every prior site drains to Lake Erie (Maumee/Sandusky/Cuyahoga) or the Ohio via a glaciated Miami/
# Scioto loop, Adams County is **far-southern, unglaciated Appalachian** (Western Allegheny Plateau,
# MLRA 124): no buried-valley aquifer, no till plain — Ohio Brush Creek drains straight to the Ohio
# River. A *coming-soon* point; geography/hydrology/grid are sourced + cited below, and the data-
# center dimension + the facility-specific model inputs (covers, footprint, refill passby minimums)
# stay `[open]` until an actual development site is identified (Adams County discovery is the "boom"
# research target, `--research` + corpus follow-up). NB: the ADAMS COUNTY NPDES rows in the Maumee
# reference data are Adams County **Indiana** (St. Marys headwaters) — a different place; this site
# has no existing data feeding it.
_BUCK_LOAD = design_screen(1300, 1.13, 1.45)
_WEST_UNION = SiteProfile(
    slug="west-union",
    # Redacted EPA copies are siblings of the agency's slug folder.
    corpus_relpaths=("oepa/west-union-redacted",),
    basin="ohio-brush-creek",  # [verified] Ohio Brush Creek → Ohio River; HUC-8 05090201 "Ohio Brush-Whiteoak"
    # config knobs
    nwis_sites=[
        "03237500",  # [verified] Ohio Brush Creek near West Union OH — DA 387 mi², daily discharge since 1926;
        # the only substantive active gage on the creek (the West Fork gages are trivial/short-record)
    ],
    nasa_power_lat=38.7945,  # [reference] West Union village centroid (Adams Co seat; GNIS 1074014, Census place)
    nasa_power_lon=-83.5452,
    rsei_fips="39001",  # [verified] Adams County, OH (state 39 / county 001)
    econ_fips="39001",
    # [reference] grid backdrop = AEP Ohio (Ohio Power Co #14006) — the AEP transmission + PJM-settlement
    # provider for Adams County, and the LSE on the village edge. The DOMINANT rural-county retail LSE is
    # **Adams Rural Electric Cooperative** (EIA ~118, ~9,274 meters; a Buckeye Power member) — see
    # serving_utility_citation; confirming the co-op's EIA-861 id against the primary file is a follow-up.
    eia861_utility_number=14006,
    # GIS — schema-driven (#237): flood = the shared national NFHL; parcels/zoning pending the raw
    # ArcGIS REST endpoint behind the Adams County OH GIS hub (acgis-adamso.hub.arcgis.com, an ArcGIS
    # Online hosted item — no on-prem MapServer directory surfaced yet).
    # [verified] Adams County OH tax-map parcel layer, found 2026-08-16 (#2049) via the org behind
    # the county's own GIS hub. ⚠️ Geometry only — NO owner/CAMA join exists in it; see
    # ADAMS_PARCEL_SCHEMA's caveats before reading a null owner as "unowned".
    parcels_url=(
        "https://services6.arcgis.com/eFMIGXUWac5mgGdc/arcgis/rest/services/"
        "Parcel_Layer/FeatureServer/4"
    ),
    zoning_url="TODO",  # [open] and likely to STAY open — the county is essentially unzoned (#1983)
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28)
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    gis_parcel=ADAMS_PARCEL_SCHEMA,
    gis_zoning=None,  # [open] pending Village of West Union / Adams County zoning-layer discovery
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "west-union-gis"}),
    hydro_utm_epsg=32617,  # [verified] UTM 17N (West Union ~83.54 degW; zone 17 spans 84-78 degW)
    # stormwater (the Atlas-14 corridor point = village centroid; cover scenario pending a site)
    design_lat=38.7945,  # [reference] village centroid = NOAA Atlas-14 point
    design_lon=-83.5452,
    corridor_name="Ohio Brush Creek corridor",  # [inference] the receiving-water design corridor
    dominant_hsg="D",  # [verified] SSURGO over the campus parcel, 17 of 23 grid points (#2374)
    hsg_citation=(
        "Buck Canyon campus parcel 1830000079000, Sprigg Township — SSURGO dominant hydrologic soil "
        "group D at 17 of 23 grid points (B 3, C 3) over "
        "data/reference/west-union/parcel-assemblage.geojson "
        "(watermark.hydrology.connectors.ssurgo.dominant_hsg, grid_n=8, USDA NRCS Soil Data Access, "
        "read 2026-12-22, #2374). No dual (A/D, B/D, C/D) rating at the dominant group. This "
        "replaces the pre-geometry [inference] of HSG C (unglaciated Western Allegheny Plateau "
        "shale residuum, MLRA 124): the survey reads the parcel one group wetter, the third peer "
        "where the area-weighted pull has inverted the inferred group (Findlay, Sidney). The "
        "parcel is the former DP&L landfill north of the retired J.M. Stuart Station, so the "
        "surveyed group describes the mapped soil units, not any fill or cap placed since."
    ),
    pre_cover="TODO",  # [open] development land-cover scenario — pending an identified site
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},  # [open] pending the NOAA Atlas-14 pull (onboard corridor-DDF step)
    parcels_relpath="reference/west-union/parcel-assemblage.geojson",  # [open] commit the site's own geometry
    footprint_relpath="extracted/west-union/bosc-site-footprint.yaml",  # [open] pending an identified site
    # per-site onboard reach outputs (slug-scoped — never clobber the other sites)
    climatology_relpath="reference/hydrology/west-union/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/west-union/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/west-union/baseline.yaml",
    rsei_relpath="reference/rsei/west-union/inventory.yaml",
    consumer_energy_relpath="reference/eia/west-union/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/west-union/demand-pressure.yaml",
    grid_relpath="reference/eia/west-union/grid-profile.yaml",
    # toxics (no identified industrial corridor yet)
    toxic_corridor_bbox=(
        0.0,
        0.0,
        0.0,
        0.0,
    ),  # [open] pending an identified corridor on Ohio Brush Creek
    # balance — West Union WWTP (Village of West Union), the only municipal POTW on record.
    plant_receiving={
        "west-union-wwtp": (
            "Beasley Fork (→ Ohio Brush Creek → Ohio River)",
            "US EPA NPDES OH0028088 / Ohio EPA permit 0PC00019 (West Union WWTP); design 0.7 MGD "
            "(Municipality 0.5-1.0 MGD class); immediate receptor Beasley Fork (warmwater habitat), "
            "a tributary within the Ohio Brush Creek system — data/reference (Ohio EPA NPDES service) "
            "[verified]; actual mean 0.483 MGD, 69% of design (2024 DMR) — "
            "data/extracted/west-union/wwtp-oh0028088.dmr.yaml [verified — ECHO DMR]",
        ),
    },
    abstraction_gage="03237500",  # [inference] the Ohio Brush Creek near West Union receiving-reach gage
    # refill (the water-balance supply model is not yet designed for West Union)
    supply_gage_primary="03237500",  # [verified] Ohio Brush Creek near West Union
    supply_gage_secondary="TODO",  # [open] no second active gage on Ohio Brush Creek
    passby_primary_cfs=0.0,  # [open] in-stream passby minimums — pending the model
    passby_secondary_cfs=0.0,
    # A filed total supports a full-capacity screen. Operating demand remains open.
    facilities=(
        SiteFacility(
            name="Buck Canyon",
            hb176=HB176Review(
                as_of="2027-01-02",
                incentive=(
                    "Adams County's draft links a property exemption to participation in a joint "
                    "economic development district. We found no final authorization in the "
                    "reviewed material."
                ),
                outstanding=(
                    "Check the executed county resolution and exemption agreement separately from "
                    "any district income tax. Construction and available power do not establish "
                    "an exemption."
                ),
                geography=(
                    "Start with Sprigg Township. Check the actual Buck Canyon footprint before "
                    "including Manchester households. Participation in a development district "
                    "alone is insufficient."
                ),
                environment=(
                    "Check the water district's signed service terms and any new Ohio River "
                    "intake authority. Keep the former Stuart and Killen generating stations' "
                    "permits outside the campus baseline."
                ),
                scenario_mw=1300,
                scenario_years=1,
                scenario_basis=(
                    "The signed application describes 1,300 MW available to the entire campus. "
                    "This illustration assumes that amount as a future agreed peak. It says "
                    "nothing about actual use."
                ),
                analysis_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/research/ohio-hb176-2027-01-02/findings.md#buck-canyon"
                ),
                records_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/extracted/west-union/data-centers.md"
                ),
            ),
            project_points=(
                ProjectPoint(
                    latitude=38.646748,
                    longitude=-83.659828,
                    citation="[verified] US Army Corps · LRH-2025-00457-OHR, §106 determination, February 3, 2026 (approximate)",
                ),
                ProjectPoint(
                    latitude=38.651394,
                    longitude=-83.665142,
                    citation="[verified] Ohio EPA · Buck Canyon stormwater notice of intent, document 4147394",
                ),
            ),
            map_boundary=FacilityBoundary(
                basis="tax_map",
                identifiers=("1830000079000",),
                citation="[reference] Adams County tax map · Buck Canyon tract, development agreement Exhibit A. Excludes the water-main route.",
            ),
            # The instruments call the project "Buck Canyon" (USACE "Buck Canyon Site Project";
            # Ohio EPA facility name "Buck Canyon LLC"). Amazon has NOT published a project name
            # for it, so the site's own regulatory identity is used rather than inventing one.
            # Earthwork reported as completed, beyond the prior permit authorization.
            status=FacilityLifecycle.CONSTRUCTION,
            operator="Amazon Web Services (AWS)",
            operator_citation=(
                "[verified] Amazon Web Services, named by ADAMS COUNTY ITSELF on its own "
                "government domain — amazon.adamscountyoh.gov, an `adamscountyoh.gov` subdomain "
                "carrying the county's Amazon project page and its 'Amazon Data Center Overview, "
                "Adams County, Ohio' brochure (June 2026). That is the county's publication, not "
                "a vendor microsite, which is why the operator is [verified] while the LOAD "
                "below is not. The unsigned County draft dated 2026-10-30 names Amazon Data "
                "Services, Inc. as developer (west-union/county/development-agreement.pdf). "
                "Two Ohio EPA permits for the site are now held by Amazon. Isolated wetland "
                "permit 252171W moved from **68 Yards, LLC** to Amazon Data Services effective "
                "2026-11-06 (Ohio EPA letter, 2026-11-12), and construction-stormwater coverage "
                "**0GC04922** (issued 2026-06-08 as *AG, 535.0 ac disturbance, 1022 Ginger Ridge "
                "Rd, Manchester) moved from **Derek Harmon** to Amazon Data Services, Inc. "
                "effective 2026-11-20 as *BG (Ohio EPA letter, 2026-12-08) — "
                "data/research/adams-stuart-killen-2026-12-27/findings.md. 68 Yards, LLC is also "
                "the name on the USACE Nationwide Permit 39 verification (2026-02-18), and no "
                "transfer of that one is held. How the prior holders relate to each other, or to "
                "Amazon, is [open]: the Ohio SoS chain is unpulled (#1950), and a permit transfer "
                "does not show affiliation. See data/extracted/west-union/data-centers.md."
            ),
            end_use=DcEndUse.HYPERSCALE,
            end_use_citation=(
                "[reference] hyperscale — AWS runs its own cloud workloads (the canonical "
                "operator-runs-own-workloads case, docs/end-use-and-workloads.md), not a "
                "landlord/colocation model. Amazon's own Adams County brochure describes serving "
                "'millions of customers' off its own platform. No instrument states the end use."
            ),
            # Block 19 describes the entire campus. Applying PUE again would overstate
            # its design draw. PJM Dayton-2026-001 still names no customer.
            design_capacity=FiledCampusCapacity(
                mw=1300,
                applicant="Amazon Data Services, Inc.",
                record_relpath="oepa/west-union/edoc-4289717.epa.yaml",
                citation=(
                    "Amazon Data Services, Buck Canyon, signed September 2, 2026. "
                    "Corps application ENG 4345, block 19 (PDF p. 49) and report (p. 7)."
                ),
            ),
            it_load_mw=_BUCK_LOAD.central,
            it_load_low_mw=_BUCK_LOAD.low,
            it_load_high_mw=_BUCK_LOAD.high,
            it_load_source=ItLoadGrounding.SCREENING,
            it_load_citation=(
                "[inference] Buck Canyon, Ohio EPA 4289717, pp. 7 and 49, block 19. "
                "The signed application states whole-campus power. IT power is not disclosed. "
                f"{_BUCK_LOAD.citation}"
            ),
            # No air permit exists — so no genset count, no rating, no N+1 derivation. Amazon
            # states the generators are Tier 4 and run "less than 10 hours per generator per
            # year" but discloses neither a count nor a per-engine rating.
            facility_type=(
                "hyperscale data-center campus — eighteen buildings proposed (Section 401 application "
                "262922A1), twelve in the USACE NWP 39 scope"
            ),
            disclosed_investment_usd=10_000_000_000.0,
            disclosure_citation=(
                "[verified] '$10B planned investment in Adams County' and '500 planned jobs' — "
                "Adams County's own Amazon page and brochure (amazon.adamscountyoh.gov, June "
                "2026). The twelve-building scope is [verified] from the USACE Nationwide Permit "
                "39 verification of 2026-02-18 ('twelve buildings, internal roadways, five "
                "stormwater basins, and utility infrastructure'), north and east of Ginger Ridge "
                "Road, west of U.S. Route 52, Sprigg Township. The eighteen-building campus is "
                "[verified] as Amazon's proposal from its Section 401/404 application of 2026-09-08 "
                "(data/extracted/oepa/west-union/edoc-4289717.epa.yaml). [verified] Ramboll's "
                "2026 annual report for Amazon (Ohio EPA eDoc 4463820, p. 1, Table 1) records "
                "fill at wetlands H and I in November. This documents site work only. "
                "The interim traffic study uses a trip-generation area. The power screen "
                "uses the signed electrical design instead."
            ),
            # Cooling: a DISCLOSED archetype, which is rare on this network — Amazon states the
            # mechanism directly rather than leaving it to a bracket.
            cooling_model=CoolingModelType.HYBRID_ADIABATIC,
            cooling_model_citation=(
                "[reference] hybrid/adiabatic — dry cooling with seasonal evaporative assist, "
                "disclosed by Amazon in its Adams County brochure (amazon.adamscountyoh.gov, "
                "June 2026): 'we will rely on outside natural air cooling for about 97% of the "
                "year and only use water-based cooling during the hottest periods, which is less "
                "than 3% of annual operations', reducing electricity demand 25-35% at summer "
                "peak. Cooling water comes from the OHIO RIVER — ~19.7 million gallons per year "
                "(~54,000 GPD average) — with domestic water capped at 40,000 GPD from the Adams "
                "County Regional Water District. ⚠️ This is an operator disclosure, not a permit: "
                "no Ohio River intake authorization (USACE §10 / ODNR registration / ORSANCO) has "
                "been located, and the receiving POTW for the campus's sanitary discharge is "
                "[open]. ⚠️ The withdrawal is on the OHIO RIVER MAINSTEM and the site's "
                "jurisdictional streams are Elk Run and Carter Hollow — NOT Ohio Brush Creek, "
                "which this profile's basin and gage 03237500 screen. A dilution screen on that "
                "gage answers the wrong question for this facility (see the register)."
            ),
            cooling_model_source="reference",
        ),
        SiteFacility(
            name="J. M. Stuart Station",
            key="stuart-station",
            kind=FacilityKind.STEAM_ELECTRIC_STATION,
            facility_type="coal-fired steam-electric generating station",
            # The company that ran the station, not today's permit holder. An ended facility's
            # operator is who operated it.
            operator="Dayton Power & Light",
            operator_citation=(
                "Ohio EPA NPDES fact sheet for 0IB00049*ND (OH0004316, public notice 2011-12-14), "
                "p. 1, names Dayton Power & Light J. M. Stuart Station as applicant; p. 8 says the "
                "station was jointly owned with Cincinnati Gas & Electric and Columbus Southern "
                "Electric. The current discharge permit, 0IB00049*SD, is held by Kingfisher "
                "Development LLC — data/extracted/oepa/west-union/OH0004316.station.yaml [verified]"
            ),
            disclosure_citation="[verified] Ohio EPA OH0004316 renewal fact sheet, pp. 7-8.",
            status=FacilityLifecycle.DECOMMISSIONED,
            status_reached=FacilityLifecycle.OPERATING,
            status_citation=(
                "[verified] Ohio EPA, 2019 SO₂ annual emissions report, p. 15, Table 9 discussion. "
                "All coal boilers at Stuart and Killen had permanently shut down by June 1, 2018. "
                "Ohio EPA's 2011 NPDES fact sheet (OH0004316, pp. 7-9) describes an Ohio River "
                "intake and once-through cooling discharges to Little Threemile Creek."
            ),
            station=SteamElectricStation(
                classification="coal-fired steam-electric generating station",
                classification_citation="[verified] Ohio EPA OH0004316 fact sheet, p. 8.",
                record_relpath="oepa/west-union/OH0004316.station.yaml",
                record_citation="[verified] Ohio EPA 2011 NPDES renewal fact sheet, pp. 1, 7-9.",
                npdes_permits=("OH0004316",),
                npdes_citation="[verified] Ohio EPA 2011 fact sheet, p. 1, application number.",
            ),
            cooling_model=CoolingModelType.OFF,
            cooling_model_source="assumption",
            cooling_model_citation="Historical station water use falls outside the campus cooling model.",
        ),
        SiteFacility(
            name="Killen Station",
            key="killen-station",
            kind=FacilityKind.STEAM_ELECTRIC_STATION,
            facility_type="coal-fired steam electric generating plant",
            operator="AES Ohio Generation, LLC",
            operator_citation=(
                "Ohio EPA NPDES fact sheet for 0IB00022*HD (OH0060046, public notice 2019-08-13), "
                "p. 1: applicant for the Killen Generation Station, formerly a Dayton Power and "
                "Light plant. The current discharge permit, 0IB00022*ID, is held by Kingfisher "
                "Development LLC — data/extracted/oepa/west-union/OH0060046.station.yaml [verified]"
            ),
            disclosure_citation="[verified] Ohio EPA OH0060046 renewal fact sheet, p. 7.",
            status=FacilityLifecycle.DECOMMISSIONED,
            status_reached=FacilityLifecycle.OPERATING,
            status_citation=(
                "[verified] Ohio EPA, 2019 SO₂ annual emissions report, p. 15, Table 9 discussion. "
                "All coal boilers at Stuart and Killen had permanently shut down by June 1, 2018. "
                "Ohio EPA's 2019 NPDES fact sheet (OH0060046, p. 7) reports idle intakes "
                "and residual flows to the ash pond after generation ended in May 2018."
            ),
            station=SteamElectricStation(
                classification="coal-fired steam electric generating plant",
                classification_citation="[verified] Ohio EPA OH0060046 fact sheet, p. 7.",
                record_relpath="oepa/west-union/OH0060046.station.yaml",
                record_citation="[verified] Ohio EPA 2019 NPDES renewal fact sheet, pp. 1, 7.",
                npdes_permits=("OH0060046",),
                npdes_citation="[verified] Ohio EPA 2019 fact sheet, p. 1, application number.",
            ),
            cooling_model=CoolingModelType.OFF,
            cooling_model_source="assumption",
            cooling_model_citation="Historical station water use falls outside the campus cooling model.",
        ),
        _treatment_works(
            "West Union Wastewater Treatment Plant",
            "Village of West Union",
            "0PC00019*KD",
            "OH0028088",
            "oepa/west-union/0PC00019.npdes.yaml",
            point=ProjectPoint(
                latitude=38.7883,
                longitude=-83.54301,
                citation="[reference] EPA ECHO facility location for OH0028088, "
                "data/reference/echo/ohio-brush-creek-wwtp.potw.yaml.",
            ),
        ),
    ),
    serving_utility_citation=(  # [reference] not corpus
        "Adams County, OH is predominantly served by Adams Rural Electric Cooperative, Inc. — EIA-861 "
        "#118 [verified] against the primary EIA-861 2024 Service_Territory file (utility 'Adams Rural "
        "Electric Coop, Inc', OH; counties Adams/Brown/Highland/Pike/Scioto; ~9,274 meters secondary; "
        "HQ West Union; a Buckeye Power / Ohio's Electric Cooperatives member). #118 is a short-form "
        "EIA-861 filer, so it reports no Sales_Ult_Cust retail line — the co-op cannot back a "
        "connector-sourced retail denominator. Ohio Power Co (AEP Ohio, EIA-861 #14006, full-filing) "
        "serves the Village of West Union edge and provides the AEP transmission + PJM-settlement "
        "footprint (AEP 'West Union Loop' projects); the profile therefore keeps AEP Ohio / the PJM AEP "
        "zone as the resolvable grid backdrop rather than the co-op's (unavailable) retail line."
    ),
    # grid (same PJM AEP zone as the AEP-Ohio sites — Ohio Power / co-op both settle in AEP)
    lmp_usd_mwh=45.81,  # connector-sourced AEP-zone 2025 day-ahead annual mean (same zone as Lima)
    lmp_citation=(
        "PJM Data Miner 2 da_hrl_lmps, AEP zone (pnode 8445784), 2025 day-ahead annual mean "
        "$45.81/MWh (8760 h); connector-sourced 2026-06-21 (bosc lmp) — Adams County OH settles in "
        "the PJM AEP zone (AEP transmission; Adams Rural Electric is a Buckeye Power member on AEP)"
    ),
    lmp_pnode_id=8445784,
    lmp_pnode_name="AEP",
    # rsei
    county_name="Adams County, OH",  # [verified]
)


# Mansfield / Richland County — the network's first Rocky Fork Mohican headwaters node (Black
# Fork → Mohican → Walhonding → Muskingum → Ohio; shares Coshocton's `muskingum` basin further
# downstream). Registered #1426 (identity + lat/lon, county FIPS, NWIS gages, EIA-861 utility
# number). The **backdrop floor** (#1427) adds the onboard-derived knobs: the design point +
# corridor name + SSURGO dominant HSG (the corridor-DDF/floor inputs), the serving-utility
# citation, and county_name — so the floor connectors (economics/consumer-energy/RSEI + Atlas-14
# + grid) write clean, TODO-free reference datasets. The hydrology design/facility fields still
# below stay TODO — the site earns those tiers from evidence (#1428 facility, #1429/#1430 record,
# #1431 places already live).
_MANSFIELD = SiteProfile(
    slug="mansfield",
    basin="muskingum",  # [verified] Rocky Fork → Mohican → Walhonding → Muskingum River → Ohio River;
    # shares Coshocton's basin slug (subregion 0504)
    nwis_sites=[
        "03131000",  # [verified] Rocky Fork near Mansfield OH — the WWTP's (2PE00001*PD) receiving
        # water; DA 39.0 mi². The revision is *PD, the 2025-06-17 modification effective
        # 2025-07-01, which is the one the corpus holds
        # (data/extracted/oepa/mansfield/2PE00001.npdes.yaml). *ND, named here until #1429, is
        # a prior revision nobody has captured.
        "03130500",  # [verified] Touby Run at Mansfield OH — the downtown-Mansfield creek; DA 5.44 mi²
        "03132500",  # [verified] Clear Fork at Newville OH — downstream of Clear Fork Reservoir
        # (the city's water supply); DA 174 mi²
    ],
    nasa_power_lat=40.7585,  # [verified] downtown Mansfield square centroid (data/sites.yaml map_lat)
    nasa_power_lon=-82.5155,
    rsei_fips="39139",  # [verified] Richland County, OH
    econ_fips="39139",
    eia861_utility_number=13998,  # [verified] Ohio Edison Co — EIA-861 2024 Service_Territory file
    ba_code="PJM",  # pin the BA explicitly (#13998 is now in SERVING_UTILITIES) (Ohio Edison = PJM ATSI) — B2/#1639
    rto_name="PJM Interconnection",
    # confirms Ohio Edison serves Richland County (Ohio Power Co/AEP #14006 also serves rural
    # Richland Co territory; City of Shelby is a separate Richland-County municipal utility, #17043
    # — NOT Ohio Edison — the footgun already flagged on the Sidney profile)
    eia_state="OH",
    parcels_url=(  # [verified] Richland County GIS — Parcel_CAMA MapServer layer 0 (auditor CAMA + geometry, #1431)
        "https://maps.richlandcountyoh.us/richlandgis/rest/services/Parcel_CAMA/MapServer/0"
    ),
    zoning_url="TODO",  # [open] no public per-parcel Richland Co / City of Mansfield zoning REST found
    floodzone_url="TODO",
    gnis_default_state="OH",
    hydro_utm_epsg=0,  # TODO
    lsc_default_ga="136",
    gis_parcel=RICHLAND_PARCEL_SCHEMA,  # [verified] Parcel_CAMA layer 0 — owner + CAMA values (#1431)
    gis_zoning=None,
    gis_flood=None,
    design_lat=40.7585,  # [verified] downtown Mansfield square centroid = NOAA Atlas-14 point
    design_lon=-82.5155,
    corridor_name="Rocky Fork Mohican corridor",  # [inference] the receiving-water reach at Mansfield
    # (Touby Run → Rocky Fork of Mohican River); the Black Fork is a separate Shelby stream, not the city's
    dominant_hsg="D",  # [verified] USDA SSURGO (SDA) dominant hydrologic soil group over the
    # parcel-assemblage geometry — 13/13 sampled points HSG D (high runoff potential), onboard #1427
    hsg_citation="USDA SSURGO (Soil Data Access) dominant hydrologic soil group sampled over the "
    "parcel-assemblage geometry (Airport West rezone footprint) — 13/13 points HSG D. [verified]",
    pre_cover="TODO",
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},  # TODO
    parcels_relpath="reference/mansfield/parcel-assemblage.geojson",  # [verified] Ord. 25-086 Airport West I-1->I-2 rezone footprint, 10/16 lots ~309 ac (#1431)
    footprint_relpath="extracted/mansfield/bosc-site-footprint.yaml",  # TODO: pending an identified site
    climatology_relpath="reference/hydrology/mansfield/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/mansfield/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/mansfield/baseline.yaml",
    rsei_relpath="reference/rsei/mansfield/inventory.yaml",
    consumer_energy_relpath="reference/eia/mansfield/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/mansfield/demand-pressure.yaml",
    grid_relpath="reference/eia/mansfield/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),  # TODO
    plant_receiving={},  # TODO
    abstraction_gage="TODO",
    supply_gage_primary="TODO",
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,  # TODO
    passby_secondary_cfs=0.0,  # TODO
    facilities=(
        _treatment_works(
            "Mansfield Wastewater Treatment Plant",
            "City of Mansfield",
            "2PE00001*PD",
            "OH0026328",
            "oepa/mansfield/2PE00001.npdes.yaml",
            tax_ids=("028-90-500-84-000",),
            parcels="reference/mansfield/treatment-parcels.geojson",
        ),
    ),
    serving_utility_citation="EIA-861 2024 Service_Territory: Ohio Edison Co (#13998, FirstEnergy — "
    "PJM ATSI zone) is the IOU serving Richland County, OH / Mansfield; Ohio Power Co/AEP (#14006) "
    "also serves rural Richland-Co territory. 'City of Shelby' (#17043) is a separate Richland-County "
    "municipal utility — NOT Ohio Edison. [verified]",
    lmp_usd_mwh=35.0,  # [inference] PJM ATSI-zone placeholder (Ohio Edison, same zone as Defiance/Toledo) — verify via PJM Data Miner 2 (not the AEP value)
    lmp_citation=(
        "PJM ATSI zone (FirstEnergy / Ohio Edison) ~2024 annual average LMP ($/MWh) via PJM Data "
        "Miner 2 da_hrl_lmps; [inference] not the AEP-zone value used by the AEP OH sites — verify"
    ),
    county_name="Richland County",  # [verified] FIPS 39139
)


# The Portage/Maumee-divide node (#1433, discovery sweep 2026-07-10) — Bowling Green / Middleton
# Twp, Wood County. Unusual in the network: it sits on the Great Black Swamp lakebed **straddling
# the Maumee-Portage divide**, so it DRINKS the Maumee (Waterville intake 04193500 → 170 MG
# up-ground reservoir) and DISCHARGES to the Portage (WPC 2PD00009/OH0024139 → Poe Ditch →
# North Branch Portage). `basin="portage"` holds for the receiving-water/POTW screen (no committed
# Portage POTW inventory exists yet → the basin screen degrades to empty, which is correct, not a
# gap — #1434); the intake side is carried by `abstraction_gage` on the Maumee. The **facility**
# domain is ACTIVE (#1435): Meta's "Bowling Green Data Center" ("Project Accordion") is
# site-plan-grounded (#1327 Urbana precedent) — operator disclosed, campus under construction, and
# a sibling OPSB instrument (25-0973-EL-BLN, the Apollo BTM plant) names Liames, LLC as customer of
# record. See data/extracted/bowling-green/data-centers.md. Backdrop floor + facility only; places/
# record/story stay locked pending their sub-issues (#1436/#1438/#1439/#1441).
# CASE SUFFIX — it is 25-0973-EL-**BLN**, not -BGN, and every -BGN in this file was wrong until
# #1437 read the filing. BLN is the Board Letter of Notification (the accelerated,
# automatic-approval track); BGN is the adjudicated generation-certificate track. OPSB's own
# 2026-02-03 news release says "25-973-EL-BGN" — wrong suffix AND a dropped zero — which is where
# the error came from; the docket caption, every Staff Report page footer and the DIS filing stamp
# all read 25-0973-EL-BLN, and OPSB's structured gas-fleet case table agrees. Do not "restore" BGN.
# Use Meta's initial project area consistently across the bracket (#1641 D2).
_BOWLING_GREEN_SCREEN = floor_area_screen(715_000)
_BOWLING_GREEN = SiteProfile(
    slug="bowling-green",
    basin="portage",  # [verified] discharges to North Branch Portage → Portage River → Lake Erie;
    # HUC-8 04100010 (the receiving/POTW-screen basin). The city DRINKS the Maumee (HUC 04100009,
    # Waterville intake) — that intake side is the `abstraction_gage` below, not the `basin`.
    # config knobs
    nwis_sites=[
        "04193500",  # [verified] Maumee River at Waterville OH — the intake/HAB-load reach (the WTP
        # intake sits just upstream of the gage); shared with Toledo as the basin 7Q10 reference
        "04195061",  # [verified] North Branch Portage River at Scotch Ridge OH — the effluent branch (active)
        "04195500",  # [verified] Portage River at Woodville OH — the Portage mainstem
    ],
    nasa_power_lat=41.3748,  # [verified] City of Bowling Green centroid (the Meta campus is ~6 mi N
    nasa_power_lon=-83.6513,  # in Middleton Twp; the county-level floor connectors key on the city)
    rsei_fips="39173",  # [verified] Wood County, OH
    econ_fips="39173",
    ba_code="PJM",  # off the confirmed _UTILITY_GRID map (#2054), so pin the BA (Bowling Green muni → AMP/PJM) — B2/#1639
    rto_name="PJM Interconnection",
    eia861_utility_number=2054,  # [verified] City of Bowling Green - (OH), Municipal (AMP member) —
    # EIA-861 2024 Utility_Data / Sales_Ult_Cust (f8612024.zip, released 2025-10-06), BA=PJM.
    # NB the Bowling Green, KY muni is #2056 (SERC/TVA) — the KY disambiguation trap, avoided here.
    eia_state="OH",
    # GIS — schema-driven (#237): flood = the shared national NFHL; parcels + zoning wired in #1436.
    # The parcel layer is Wood County's own Vision/CAMA join (owner-bearing, 73,839 features); its
    # vintage is NOT published by the server and has to be probed — max(Sale_Date) is 2025-07-25,
    # so it is a ~2025-07 snapshot and a negative owner read is a statement about July 2025.
    # ZONING IS THE TOWNSHIP'S, NOT THE CITY'S, and that is the whole point: the Meta campus is in
    # MIDDLETON TOWNSHIP ~6 mi north of the corporation limits, so the City of Bowling Green's
    # "Current Zoning" layer (gis.bgohio.org/.../UtilitiesWithZoning/MapServer/2, F2023_Desc, 14
    # districts) covers the Oppidan colo in the Woodbridge Business Park and NOT the campus. The
    # countywide township layer (Services_for_Web_Apps/Zoning_Districts/MapServer/1) is a 2013
    # snapshot (LASTUPDATE 2013-07-18..2013-08-08 on 1,338 of 1,339 polygons) and predates every
    # rezoning this site is about; the hosted Middleton service below was built 2025-11-13 and
    # carries the 2023 ag -> M-1 rezonings of the campus core. Neither carries the 2026-07-07
    # rezoning of the thirteen 31.82-ac parcels — see MIDDLETON_ZONING_SCHEMA's caveats.
    parcels_url=(  # [verified] Wood County Vision/CAMA join (WOOD_PARCEL_SCHEMA, #1436)
        "https://wcohiogis.woodcountyohio.gov/server/rest/services/"
        "Services_for_Web_Apps/Vision_Parcels/MapServer/0"
    ),
    zoning_url=(  # [verified] Middleton Twp parcel-joined zoning (MIDDLETON_ZONING_SCHEMA, #1436)
        "https://wcohiogis.woodcountyohio.gov/server/rest/services/"
        "Hosted/Middleton_Twp_Zoning_Viewer26/FeatureServer/1"
    ),
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28)
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    gis_parcel=WOOD_PARCEL_SCHEMA,
    gis_zoning=MIDDLETON_ZONING_SCHEMA,
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "bowling-green-gis"}),
    hydro_utm_epsg=32617,  # [verified] UTM 17N (Bowling Green ~83.65 degW; zone 17 spans 84-78 degW)
    # stormwater (the Atlas-14 corridor point = city centroid; the cover scenario is the campus)
    design_lat=41.3748,  # [verified] city centroid = NOAA Atlas-14 point
    design_lon=-83.6513,
    corridor_name="North Branch Portage corridor",  # [inference] the effluent receiving-water reach
    dominant_hsg="C/D",  # [verified] SSURGO over the committed campus — a DUAL rating, not "D" (#1436)
    hsg_citation=(
        "Hydrologic soil group C/D over the Liames campus — SSURGO via the USDA Soil Data Access "
        "service, grid-sampled over the twelve committed parcels "
        "(data/reference/bowling-green/parcel-assemblage.geojson, parcel_role=liames_assembly) at 6x6, "
        "8x8, 10x10, 12x12 and 16x16: 428 of 428 interior points returned C/D, with no other "
        "group appearing at any density, so the letter is not a grid artefact. [verified] — this "
        "REPLACES the pre-#1436 [inference] of a plain 'D' argued from the Great Black Swamp "
        "lakebed clays (Hoytville/Nappanee/Latty). The soils are those clays and the inference "
        "was reading them correctly; what it missed is that the survey rates them DUAL. C is the "
        "group where field tile is installed and maintained, D the natural undrained condition, "
        "and this is tiled farm ground — collapsing it to D pre-selects the high-runoff "
        "condition for every scenario, including the pre-development one, where the ground IS "
        "drained. The per-scenario switch (pre_drainage_condition / post_drainage_condition) is "
        "what resolves it; see data/extracted/bowling-green/bosc-site-footprint.yaml."
    ),
    pre_cover="cropland",  # [verified] CAMA use code 101 (cash-grain/general farm) on all four campus tracts
    post_cover="developed_campus",
    developed_pervious_cover="open_space",
    noaa_fallback_24h_depth_in={  # [reference] NOAA Atlas-14 Vol 2 (Ohio River Basin) PDS at 41.3748/-83.6513
        1: 1.99,
        2: 2.40,
        5: 2.98,
        10: 3.46,
        25: 4.14,
        50: 4.69,
        100: 5.28,
        200: 5.90,
        500: 6.76,
        1000: 7.47,
    },
    # [verified] the committed land assembly (#1436): twelve contiguous Wood County parcels deeded
    # to LIAMES, LLC, 775.020 ac deeded / 774.878 ac planar as ONE polygon, plus three rows that
    # are NOT part of that holding and are held apart by a `parcel_role` property — the A. Schaller tract
    # with a rezoning pending, the Apollo air permit's parcel of record, and the Oppidan colo
    # 4.83 mi away in the city. Read `parcel_role` before quoting an acreage off this file.
    parcels_relpath="reference/bowling-green/parcel-assemblage.geojson",
    footprint_relpath="extracted/bowling-green/bosc-site-footprint.yaml",
    # per-site onboard reach outputs (slug-scoped — never clobber Lima/the other sites)
    climatology_relpath="reference/hydrology/bowling-green/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/bowling-green/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/bowling-green/baseline.yaml",
    rsei_relpath="reference/rsei/bowling-green/inventory.yaml",
    consumer_energy_relpath="reference/eia/bowling-green/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/bowling-green/demand-pressure.yaml",
    grid_relpath="reference/eia/bowling-green/grid-profile.yaml",
    # toxics — the screening window is now the committed campus, expanded to the nearest 0.003 deg
    # (#1436). Coarser than the geometry by design; NOT the campus boundary. The committed union
    # of the twelve Liames parcels spans 41.45084-41.47292 N, -83.65023 to -83.62889 W.
    toxic_corridor_bbox=(
        41.448,
        41.475,
        -83.653,
        -83.626,
    ),  # [verified — derived from the geometry]
    # balance — the Portage-side receiving chain, resolved from the permit's own fact sheet (#1439).
    # The city's only municipal POTW. NB the receiving water is NOT the Maumee: BG drinks the Maumee
    # (see `abstraction_gage` below) and discharges to the Portage. Effluent screens key on the North
    # Branch Portage (active gage 04195061), never on the intake reach.
    plant_receiving={
        "bowling-green-wpc": (
            "Poe Ditch RM 2.5 (→ North Branch Portage River RM 8.56 → Portage River → Lake Erie)",
            "Ohio EPA NPDES permit 2PD00009*TD / application OH0024139 (Bowling Green Water "
            "Pollution Control, 901 N. Dunbridge Rd, Wood County); average design flow 10 MGD, "
            "peak hydraulic 30 MGD. Immediate receptor Poe Ditch at River Mile 2.5 (Ohio EPA "
            "river code 16-108, HUC 04100010-03-01, Limited Resource Water), entering the North "
            "Branch Portage River at River Mile 8.56 (river code 16-007, Warmwater Habitat / "
            "Primary Contact Recreation) — and the North Branch Portage's criteria are the ones "
            "applied to this discharge, 'to be protective of this higher quality stream'. "
            "Regulatory low flows (Table 12, drainage-area-adjusted from USGS 04195500 over "
            "1951-97): annual 7Q10 0.364 cfs, 1Q10 0.285 cfs, harmonic mean 3.233 cfs, against a "
            "stated discharger flow of 15.47 cfs — the plant is ~42x the 7Q10 of the water it "
            "enters. Fact Sheet 2PD00009 pp. 1, 6, 30; permit p. 1 — "
            "data/extracted/oepa/bowling-green/2PD00009.fs.npdes.yaml [verified]",
        ),
    },
    abstraction_gage="04193500",  # [inference] the Maumee-at-Waterville intake reach (the city drinks the Maumee)
    # refill (the water-balance supply model is not yet designed for Bowling Green)
    supply_gage_primary="TODO",  # [open] refill supply gage — pending the site's water-balance model
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,  # [open] in-stream passby minimums — pending the model
    passby_secondary_cfs=0.0,
    # The retail grid project and Apollo generation have separate filings.
    # Neither gives the IT load, generation share or actual grid purchases.
    facilities=(
        SiteFacility(
            name="Bowling Green Data Center (Project Accordion)",
            hb176=HB176Assessment(
                as_of="2027-01-02",
                incentive=(
                    "Wood County authorized a 75% exemption for 15 years for Liames on September "
                    "28, 2023. In our reading, that authorization predates enhanced relief, "
                    "including buildings later added under its original terms."
                ),
                outstanding=(
                    "Resolution 23-01249 and school approvals identify the parties. Check the "
                    "signed agreement for owner payments and look for a separate later tax "
                    "increment financing award. A discussion about future financing is "
                    "insufficient."
                ),
                geography=(
                    "Use Middleton Township at State Route 582 and Mercer Road. Check district "
                    "boundaries independently of which schools negotiated compensation."
                ),
                environment=(
                    "Meta describes a recirculating system. Compare the initial fill, subsequent "
                    "purchases and any process discharge against utility records. Generator "
                    "counts do not measure water use."
                ),
                analysis_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/research/ohio-hb176-2027-01-02/findings.md#bowling-green-data-center-project-accordion"
                ),
                records_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/extracted/bowling-green/data-centers.md"
                ),
            ),
            infrastructure=CampusInfrastructure(
                instrument="permit",
                party="Liames LLC",
                metric="Permitted emergency generators",
                quantity=7,
                unit="generators",
                citation="Ohio EPA P0140430, pp. 18 and 26 (July 14, 2026)",
                source_url="https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=4189722",
                scope="P001-P005 and P010-P011. Excludes three fire pumps and the separate Apollo plant. Electrical ratings remain undisclosed.",
            ),
            project_points=(
                ProjectPoint(
                    latitude=41.466186,
                    longitude=-83.637711,
                    citation="[verified] Ohio EPA · Project Accordion, stormwater notice 2GR02414, §II, document 3386824",
                ),
            ),
            map_boundary=FacilityBoundary(
                basis="holding",
                identifiers=(
                    "611190000003500",
                    "611190000029510",
                    "611300000001000",
                    "611300000002000",
                    "611190000037000",
                    "611190000033000",
                    "611190000036001",
                    "611190000034000",
                    "611190000008000",
                    "611190000035000",
                    "611190000009000",
                    "611190000025000",
                ),
                citation="[reference] Wood County Auditor · LIAMES LLC parcels only",
            ),
            status=FacilityLifecycle.CONFIRMED,  # Meta announced 2025-04-09; Apollo OPSB approved 2026-02-03
            operator="Meta Platforms; land/nominee entity Liames, LLC",
            operator_citation=(
                "[verified] Meta, 'Hello, Bowling Green' (2025-04-09); land/nominee entity Liames, LLC "
                "is the customer of record on Dowling-Optimus, OPSB 25-0040-EL-BNR, PDF p. 3."
            ),
            end_use=DcEndUse.HYPERSCALE,
            end_use_citation=(
                "[verified] hyperscale data center — Meta Platforms (Meta 'Hello, Bowling Green', 2025-04-09)."
            ),
            load_scope="Meta's initial 715,000 sq ft campus announcement, excluding later expansion.",
            it_load_mw=_BOWLING_GREEN_SCREEN.central,
            it_load_low_mw=_BOWLING_GREEN_SCREEN.low,
            it_load_high_mw=_BOWLING_GREEN_SCREEN.high,
            it_load_source=ItLoadGrounding.SCREENING,
            it_load_citation=(
                "[inference] Meta, Hello, Bowling Green! (April 9, 2025), "
                "datacenters.atmeta.com/2025/04/hello-bowling-green/. "
                f"{_BOWLING_GREEN_SCREEN.citation}. "
                "The reported 180 MW peak is a comparison only. FirstEnergy's 220 MVA "
                "(OPSB 25-0040-EL-BNR, pp. 2-4) and PJM's anticipated 220 MW grid load "
                "(ATSI-2023-044, slides 52-53) do not disclose IT demand."
            ),
            # The public copy of P0140430 omits generator ratings, so the N+1 backup
            # cross-check and the air-dispatch fleet model are absent; the Apollo gensets belong to a
            # separate OPSB-permitted power facility (#1437), not the DC's own emergency fleet.
            facility_type=(
                'hyperscale data center campus ("Bowling Green Data Center"; operator Meta Platforms; '
                'land/nominee entity Liames, LLC; codename "Project Accordion")'
            ),  # [verified] operator; [reference] codename
            gross_floor_area_sqft=715_000,  # [verified] Meta — 715,000 sq ft initial phase (+ ~1,700 parking spaces)
            disclosed_investment_usd=800_000_000,  # [verified] Meta ">$800M" (earlier Liames pro-forma ~$750M is [reference])
            disclosure_citation=(
                "[verified] Liames air permit P0140430 (Ohio EPA 4189722, pp. 18, 26) lists "
                "seven emergency generators and three fire pumps in separate groups. Electrical "
                "ratings remain open. Apollo generation is outside this count. "
                "[verified] Meta, 'Hello, Bowling Green' (2025-04-09) — the 'Bowling Green Data Center', "
                "Meta's 24th US / 28th global, 2nd in Ohio: 715,000 sq ft initial phase + ~1,700 parking "
                "spaces, >$800M, ~100 permanent jobs (avg ~mid-$80k) / >1,000 peak construction; "
                "corroborated by Middleton Township ('Meta introduced as company behind township data "
                "center'). Site: Middleton Twp, SR-582 between SR-25 and I-75, adjacent the FirstEnergy "
                "Mercer Rd substation; ~280-ac initial site (a site-plan figure, not derivable from the "
                "parcels [open]) inside the Liames, LLC assembly, which #1436 MEASURED at 775.020 ac "
                "deeded / 774.878 ac planar over twelve Wood County parcels whose union is one "
                "contiguous polygon [verified] — superseding the announcement's '~750-ac' press figure; "
                "deeds from 2023-09-05. Liames is the customer of record on OPSB 25-0973-EL-BLN. A "
                "SECOND data-center building is on the township's own record — the zoning inspector "
                "reported the applicant's schedule on 2025-01-15, 'The second data center is scheduled "
                "for completion April/May 2027' [verified]. (Meta's 2026-01-07 trustees letter is NOT a "
                "Phase-2 announcement — the word does not appear in it; #1438.) Meta states ~100 "
                "operational jobs, against the 50 jobs / $4,000,000 payroll the county's CRA resolution "
                "23-01249 was actually moved on. See data/extracted/bowling-green/data-centers.md and "
                "data/extracted/bowling-green/middleton-township/project-accordion-township-record.md."
            ),
            # No disclosed cooling/industrial blowdown → None (the cooling back-solve uses the power-
            # derived consumptive as the high bound, no Lima FM-2 leak). The company claims "no
            # operational water".
            # Cooling archetype (#1054): the COMPANY'S CLAIM, recorded as [reference] pending an
            # instrument. Meta describes closed-loop, liquid-cooled with dry coolers ("no operational
            # water"; domestic/cleaning/fire only) → closed_loop_dry. This is in tension with the NWWSD
            # BG-water wholesale (1.5 MGD contract ceiling; conflicting ~50k vs ~600k GPD) — reconciling
            # that is the water sub-issue's job (#1439), not this pin's. Not asserted as verified.
            cooling_model=CoolingModelType.CLOSED_LOOP_DRY,
            cooling_model_source="reference",
            cooling_model_citation=(
                "[reference] Meta's Middleton Township letter (Meta-Middleton-Township-Letter-010726.pdf, "
                "p. 1) describes closed-loop cooling. Epoch AI projects 68 unidentified dry coolers "
                "in Q2 2027 (Meta Bowling Green, Cooling). Meta describes a system that is "
                "liquid-cooled with dry coolers — 'no operational water', with domestic/cleaning/fire "
                "use only. In tension with the NWWSD wholesaling BG water to Meta (contract ceiling 1.5 "
                "MGD, Aug 2024; conflicting ~50k vs ~600k GPD figures; a Meta-funded 2 MG tank + 16-in "
                "main) — that reconciliation is tracked at the water sub-issue #1439, not decided here. "
                "B5 (#1685) RAN that tension through the A3 cooling harness and the pin SURVIVES, but "
                "as a reservation_conflict rather than an untested claim: the district-linked ~600,000 "
                "gpd design commitment is a demand signal independent of Meta's own account of its "
                "cooling, and is disproportionate to 'no operational water'. It cannot re-archetype the "
                "pin — a negotiated ceiling is not a withdrawal or discharge instrument — and the "
                "harness confirmed there is no instrument to be had: the campus buys finished water "
                "(so the Ohio DNR withdrawal registry, which records withdrawals from waters of the "
                "state, carries no Meta/Liames/Accordion/NWWSD registration in Wood County at all), and "
                "a full ECHO sweep of the county finds every campus-linked record under the "
                "CONSTRUCTION stormwater general permit with no process outfall and no DMR. With "
                "OHD000001 withdrawn 2026-07-21, an INDIVIDUAL NPDES permit is the only remaining "
                "instrument on the DIRECT-DISCHARGE path — but that is not the only path, and here "
                "it may well be the wrong one: this campus's discharge route is not established, and "
                "a facility blowing down to a sanitary sewer files no DMR at all and is disclosed "
                "instead by the City/district industrial-pretreatment (IU) permit and sewer-use "
                "agreement, which is what the records ask actually seeks. See "
                "data/reference/oepa/cooling-reconciliation.yaml. "
                "Replace with a documented cooling design when an NPDES/water instrument lands."
            ),
        ),
        _treatment_works(
            "Bowling Green Water Pollution Control",
            "City of Bowling Green",
            "2PD00009*TD",
            "OH0024139",
            "oepa/bowling-green/2PD00009.npdes.yaml",
            point=ProjectPoint(
                latitude=41.385022,
                longitude=-83.611078,
                citation="[reference] EPA ECHO facility location for OH0024139, "
                "data/reference/echo/portage-wwtp.potw.yaml.",
            ),
        ),
    ),
    serving_utility_citation=(  # [reference] not corpus
        "BOWLING GREEN IS A TWO-GRID SITE AND THIS KNOB CARRIES ONLY ONE OF THEM — the SITE's "
        "utility, which is the City of Bowling Green's municipal electric system (EIA-861 2024 "
        "Service_Territory, utility #2054, Municipal, BA=PJM, an American Municipal Power member; "
        "resolved #1434). It is deliberately NOT re-pointed at the campus's utility: the load "
        "shares, energy-burden and consumer-energy feeds all key on this number for the city's own "
        "14,850 retail customers, and moving it to flatter one facility's denominator would "
        "falsify the backdrop for all of them (#1440). "
        "THE META CAMPUS IS ON A DIFFERENT GRID. Middleton Twp sits in The Toledo Edison Company's "
        "territory (FirstEnergy / PJM ATSI) — and that is now tariff-grounded rather than "
        "press-sourced: Toledo Edison's own filed P.U.C.O. No. 8, Original Sheet 3, DEFINITION OF "
        "TERRITORY, effective 2026-03-01, names Wood County among the ten counties of 'Company's "
        "Territory' (data/documents/grid/bowling-green/TE-2026-Electric-Service.pdf). A county is "
        "not a parcel. [verified] The Dowling-Optimus notice (OPSB 25-0040-EL-BNR, "
        "PDF pp. 2-4) identifies Toledo Edison, ATSI and Liames and proposes four "
        "metered retail delivery points. Apollo's certificate (25-0973-EL-BLN, Condition 15) "
        "restricts the generator. Campus grid purchases remain [open]. "
        "READ THE PER-UTILITY LOAD SHARE BELOW AS A MAGNITUDE COMPARISON ONLY (the campus dwarfs "
        "the muni's retail at ~3.6x on energy — the point being that the muni could never serve "
        "it), NOT as the campus's serving-utility ratio; a per-facility serving-utility "
        "denominator is a grid-model follow-up. The city's OTHER data centre — the Oppidan "
        "colocation building in the Woodbridge Business Park, ~6 MW average / ~8 MW peak — IS on "
        "the muni ([inference], high confidence: five city-owned overhead electric features cross "
        "the parcel in the City's own GIS, the parcel is city-zoned IE under annexation ordinances "
        "8597/8824, and the BG utilities director called it 'a steady electric customer for the "
        "city'; the BPU minutes remain the instrument). Full per-load determination, the in-force "
        "Toledo Edison sheets (Rate GT, ESR §II.G) and the pending FirstEnergy Schedule DCT "
        "(PUCO 26-0697-EL-ATA) are at data/extracted/grid/bowling-green/ (#1440)."
    ),
    # grid (Bowling Green is inside the Toledo Edison / PJM ATSI footprint — the FirstEnergy zone,
    # same as Toledo/Defiance — NOT the AEP zone of the other OH sites)
    lmp_usd_mwh=45.84,  # connector-sourced ATSI-zone 2025 day-ahead annual mean (same zone as Toledo)
    lmp_citation=(
        "PJM Data Miner 2 da_hrl_lmps, ATSI zone (FirstEnergy / Toledo Edison, pnode 116013753), "
        "2025 day-ahead annual mean $45.84/MWh (8760 h); connector-sourced 2026-06-21 (watermark lmp) "
        "— Bowling Green is inside the Toledo Edison/ATSI footprint, not the AEP zone"
    ),
    lmp_pnode_id=116013753,
    lmp_pnode_name="ATSI",
    # rsei
    county_name="Wood County, OH",  # [verified]
)


# Portsmouth / Scioto County — the network's Ohio-mainstem node in Scioto County, registered
# to HOME "Project Dazzler" (the hyperscale campus in Green Township, Scioto County — Tilted Gate LLC's,
# Google an [inference] from a filing contact, on ~792-914 ac west of U.S. Route 52 near Franklin Furnace/Jr. Furnace, ~38.6067,-82.8392). The
# ten Dazzler §401/PTI wetland-mitigation filings landed FLAT in `data/extracted/permits/*.epa.yaml`
# (their source PDFs are correctly under `data/documents/permits/dazzler-permits/`), so with no site
# owning them they fell through Lima's whole-tree-minus-peers scope and rendered inside Lima's
# Allen-County record/documents/timeline feeds — the #1505 leak, one collection deeper. Registering
# this profile with `corpus_relpaths=("portsmouth", "permits/dazzler-permits")` (the extracted YAMLs
# were relocated under that subdir to mirror the source, per the "extracted mirrors documents by
# collection" rule) subtracts the Dazzler subtree from Lima and homes it here — the same fix pattern
# as Troy/Piqua's #1484 relocation. Backdrop onboarded 2026-12-17 (`watermark onboard portsmouth`:
# Atlas-14, NASA POWER, QCEW + ACS, RSEI, EIA consumer-energy + grid on AEP Ohio), so backdrop and
# record are live. Facility is live on Ohio EPA's final air PTI P0140356 (2026-11-17, #2256);
# places is live on the TILTED GATE LLC holding from Scioto County's own CAMA layer (26 parcels,
# 712.9 ac planar, data/reference/portsmouth/parcel-assemblage.geojson, #2256).
_PORTSMOUTH = SiteProfile(
    slug="portsmouth",
    # The footprint's own drainage (#2256). The Dazzler filings place it in HUC8 05090103 (Little
    # Scioto-Tygarts, Middle Ohio subregion 0509) — HUC-12s 050901030106 (Ginat Creek) and
    # 050901030107 (Grays Branch-Ohio River) [verified] (permits/dazzler-permits/4081890.epa.yaml,
    # 4081896.epa.yaml; a USGS WBD point query at the footprint agrees, 2026-12-18) — draining
    # straight to the OHIO RIVER mainstem at about -82.84 degW, i.e. UPSTREAM of Portsmouth and the
    # Scioto confluence (-83.0 degW) [inference from the coordinates]. No Scioto water reaches it,
    # so it screens its own unit's inventory, not the Scioto's.
    basin="little-scioto-tygarts",
    nwis_sites=[
        "03216600",  # [verified] Ohio River at Greenup Dam near Greenup KY — the at-reach mainstem gage
        # ~5 km NW of the footprint; DA 62,000 mi²; DV since 1968-10, IV since 2015-10 (USGS site
        # service, checked 2026-12-17)
        "03216070",  # [verified] Ohio River at Ironton OH — the next mainstem gage upstream; DA
        # 60,825 mi²; DV/IV since 2015-09 (USGS site service, checked 2026-12-17)
    ],
    nasa_power_lat=38.606686,  # [verified] Dazzler footprint (permits/dazzler-permits/4081910.epa.yaml)
    nasa_power_lon=-82.839197,  # [verified] "approx. 38.606686 latitude, -82.839197 longitude"
    # [derived] AERMET stations — owed since the facility carries a genset fleet (final PTI
    # P0140356). Nearest to the anchor with a full 2023 record, per
    # data/reference/air/portsmouth/met-stations.yaml: Huntington Tri-State (KHTS, 36.5 km,
    # 99.7% recovery) + the Wilmington, OH radiosonde (ILN, 124.1 km). The record calls its
    # anchor a substitution because no parcel geometry is committed yet; the point it uses is
    # the stormwater application's own footprint coordinate above. Representativeness is [open].
    air_surface_station="724250-03860",
    air_upperair_station="USM00072426",
    rsei_fips="39145",  # [verified] Scioto County, OH (state 39 / county 145)
    econ_fips="39145",
    eia861_utility_number=14006,  # [verified] Ohio Power Co (AEP Ohio) — PUCO Electric Service Areas layer at the footprint
    eia_state="OH",
    parcels_url=(  # [verified] Scioto County's own auditor-CAMA layer (county engineer OneView, #2256)
        "https://www.sciotocountyengineer.org/arcgis/rest/services/OneView/"
        "ParcelDocuments/MapServer/0"
    ),
    zoning_url="TODO",  # [open] pending a Scioto County / Green Township zoning REST endpoint
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28)
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    gnis_default_state="OH",
    hydro_utm_epsg=32617,  # [verified] UTM 17N (Portsmouth area ~82.84 degW; zone 17 spans 84-78 degW)
    lsc_default_ga="136",
    # [verified] owner + CAMA + deed locator on one county layer (#2256). Replaces the OGRIP
    # statewide view, which carries no owner and served a stale 2023 snapshot at the footprint.
    gis_parcel=SCIOTO_PARCEL_SCHEMA,
    gis_zoning=None,
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "portsmouth-gis"}),
    design_lat=38.606686,  # [verified] Dazzler footprint = NOAA Atlas-14 point
    design_lon=-82.839197,
    corridor_name="TODO",  # [open] pending the receiving-water design corridor
    dominant_hsg="C",  # [verified] SSURGO over the committed TILTED GATE LLC holding (#2256) — majority
    hsg_citation=(
        "USDA NRCS SSURGO via Soil Data Access, 24x24 grid over the committed TILTED GATE LLC "
        "holding (data/reference/portsmouth/parcel-assemblage.geojson, 2026-12-21): of 310 "
        "points, 297 rated - C 166 (56%), B 82 (28%), C/D 35 (12%), A 14 (5%). C is the "
        "majority on either drainage basis (drained C + C/D = 68%; undrained C 56% against D "
        "12%). A 16x16 grid agrees (C 58% of 124). The onboard default 8x8 grid is too coarse "
        "for a 713 ac holding: it ties B 8 / C 8 of 21 and its alphabetical tie-break reports B, "
        "so `watermark onboard portsmouth` flags a difference that the denser grids resolve. "
        "Both responses are recorded under tests/fixtures/hydrology/ssurgo/ "
        "(5e460bd61f33d9d7, 992d057a4cf58e8d)."
    ),
    pre_cover="TODO",
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},
    parcels_relpath="reference/portsmouth/parcel-assemblage.geojson",  # [verified] TILTED GATE LLC holding, Scioto CAMA
    footprint_relpath="extracted/portsmouth/bosc-site-footprint.yaml",  # [open] pending the campus footprint
    climatology_relpath="reference/hydrology/portsmouth/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/portsmouth/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/portsmouth/baseline.yaml",
    rsei_relpath="reference/rsei/portsmouth/inventory.yaml",
    consumer_energy_relpath="reference/eia/portsmouth/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/portsmouth/demand-pressure.yaml",
    grid_relpath="reference/eia/portsmouth/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),
    plant_receiving={},
    abstraction_gage="TODO",
    supply_gage_primary="TODO",
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,
    passby_secondary_cfs=0.0,
    # grid / facility — the Tilted Gate LLC campus ("Project Dazzler", #2256), grounded on Ohio EPA
    # FINAL air PTI P0140356 (Facility 0773000253, issued 2026-11-17; committed extraction
    # oepa/portsmouth/P0140356.pti.yaml, every figure read off the page images). The permit's
    # fleet is 197 emergency diesel generators in three rating groups and 32 cooling towers, sized
    # for FOUR buildings — but Ohio EPA's own Response to Comments 15 calls DC1/DC2 "the first two
    # planned data center halls" and DC3/DC4 "entirely speculative at this time". So the genset
    # basis below is the 94 units that carry a DC1/DC2 equipment ID (all 2,750 eKW), not the
    # full build-out; the 527.0 MW full-build-out sum is in the citation, labelled derived. That
    # wired permit makes `is_instrument_grounded` True, so the facility domain reads `live`.
    # Cooling is deliberately left UNKNOWN: the regulator's account is hedged ("expected to be
    # air-cooled", "Ohio EPA's understanding") and the permit authorizes 32 towers for DC3/DC4.
    # air_permit_relpath IS wired. P0140356 counts tons exactly as Lima's permit does — hours at
    # <=25% and >25% load x a per-unit lb/hr rate (B.4.b)(1)) — and its Tables 1 and 2 (printed
    # p. 54, read off the page image into the extraction's `per_engine_rates_lb_per_hr`) rate the
    # three groups P001-P186 / P187-P192 / P193-P197. SCOPE, and it differs from the power basis
    # above: the cap is "P001 through P197 combined", so the air model counts every permitted
    # unit — this profile's 94, the 92 other Group-1 units at the same rate, and the two smaller
    # ratings at theirs (197 modeled). That is the PERMITTED build-out the cap was written for,
    # not the two planned buildings; a scenario's tonnage is what the full authorized fleet
    # would emit at the stated hours, and says nothing about what is installed.
    facilities=(
        SiteFacility(
            name="Tilted Gate LLC / Project Dazzler (Green Township)",
            hb176=HB176Assessment(
                as_of="2027-01-02",
                incentive=(
                    "The January 22, 2026 Scioto County copy names Tilted Gate and specifies 75% "
                    "for 15 years per building. County signatures support a pre-cutoff approval. "
                    "The developer signature lines on this copy are blank."
                ),
                outstanding=(
                    "The $500,000 base payment adjusts for inflation and qualifying floor area. "
                    "Verify countersignature, litigation status and ownership before treating it "
                    "as a binding prior payment obligation."
                ),
                geography=(
                    "Use the Green Township project parcels in Scioto County. Check the agreement "
                    "exhibit against both sides of Gallia Pike and the school district map."
                ),
                environment=(
                    "Ohio EPA describes expected air cooling for the first two halls. Verify the "
                    "later halls separately and distinguish construction runoff from operating "
                    "discharges."
                ),
                analysis_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/research/ohio-hb176-2027-01-02/findings.md#tilted-gate-llc-project-dazzler-green-township"
                ),
                records_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/extracted/portsmouth/data-centers.md"
                ),
            ),
            project_points=(
                ProjectPoint(
                    latitude=38.606686,
                    longitude=-82.839197,
                    citation="[verified] US Army Corps · LRH-2025-00939-OHR public notice, document 4081910 (approximate)",
                ),
                ProjectPoint(
                    latitude=38.606958,
                    longitude=-82.838389,
                    citation="[verified] US Army Corps · Project Dazzler jurisdictional determination, study area, document 4081903",
                ),
            ),
            map_boundary=FacilityBoundary(
                basis="holding",
                identifiers=(
                    "06-0001.000",
                    "06-0001.002",
                    "06-0274.001",
                    "06-1041.000",
                    "06-1042.000",
                    "06-1045.000",
                    "06-1047.000",
                    "06-1048.000",
                    "06-1051.000",
                    "06-1052.000",
                    "06-1420.000",
                    "06-1446.000",
                    "06-1480.000",
                    "06-1656.000",
                    "06-1664.000",
                    "06-1668.000",
                    "06-2224.000",
                    "06-2295.000",
                    "06-2296.000",
                    "06-2322.000",
                    "06-2325.000",
                    "06-2751.000",
                    "06-2754.000",
                    "06-2795.000",
                    "06-2809.000",
                    "06-2846.000",
                ),
                citation="[reference] Scioto County Auditor · Tilted Gate LLC parcels on the tax roll",
            ),
            status=FacilityLifecycle.CONSTRUCTION,  # [verified] CGP 0GC04936*AG issued 2026-06-10 and "large-scale earthwork construction activity at the site" (P0140356 Responses 24-26); generators installed [open]
            operator="Tilted Gate LLC",
            operator_citation=(
                "[verified] the applicant and permittee on Ohio EPA air PTI P0140356 (final, "
                "2026-11-17), on every Ohio EPA / USACE wetland filing (permits/dazzler-permits/), "
                "and a Delaware LLC registered in Ohio 2025-09-29 (SOS 202527204518; "
                "permits/sos-tilted-gate-llc-2025-09-29.sos.yaml). Its stormwater applications give "
                "its address as 1600 Amphitheatre Parkway, Mountain View, and its 2026-12-18 "
                "wetland reports list Google as Construction Manager [verified] "
                "(permits/dazzler-permits/4174481.epa.yaml, 4450898.epa.yaml). That Google is the "
                "end user is an [inference] from those, and no instrument held names Google as "
                "owner, tenant or party. The deed owner of the campus land is [open]."
            ),
            facility_type="data center campus (Tilted Gate LLC; four buildings permitted, two planned)",  # [verified] P0140356 permit description + Response 15
            # [verified] P0140356 Section C.1 (p. 60) and the authorization list (pp. 17, 23, 28),
            # read off the images: P001-P047 = DC1_G001..G047 and P048-P094 = DC2_G001..G047,
            # each "2,750 eKW diesel fired emergency generator".
            equipment=PermitEquipment(
                record="oepa/portsmouth/P0140356.pti.yaml",
                generators=197,
                generator_groups={
                    "East · DC1": 47,
                    "East · DC2": 47,
                    "Possible west · DC3": 38,
                    "Possible west · DC4": 38,
                    "Hall unspecified": 27,
                },
                towers=32,
                scope="Response 15 (p. 8) places DC1 and DC2 east of Gallia Pike. Only these halls enter the load estimate. DC3 and DC4 west of the road and their tower cooling are possibilities. Counts follow the equipment IDs on pp. 16-52.",
            ),
            genset_count=94,
            genset_mw=2.75,
            genset_rating_basis=GensetRatingBasis.DISCLOSED,
            # No genset_total_mw: the permit states no backup TOTAL. 258.5 MW (94 x 2.75) and the
            # 527.0 MW full build-out are this profile's own arithmetic and are labelled derived.
            it_load_mw=227.5,  # [inference] N+1 convention IT ~= 0.88 x backup (258.5 MW) — the Fort Wayne ratio
            it_load_low_mw=206.8,  # [inference] 0.80 x 258.5 (Lima's 250/313 low ratio)
            it_load_high_mw=248.2,  # [inference] 0.96 x 258.5 (Lima's 300/313 high ratio)
            load_scope=(
                "planned DC1/DC2 only (P001-P094); not current demand and not the four-building "
                'permitted build-out (DC3/DC4 "entirely speculative", Response 15)'
            ),  # [verified] P0140356 authorization list + Response 15
            cooling_model=CoolingModelType.DRY_AIR,
            cooling_model_source="document",
            cooling_model_citation=(
                "[verified] Ohio EPA P0140356, responses 15 and 18 (pp. 8-9), describes "
                "expected air cooling for DC1/DC2. See data/extracted/oepa/portsmouth/"
                "P0140356.pti.yaml. [reference] Project Dazzler FAQ (projectdazzler.com, "
                "water supply and Ginat Creek) rules out cooling water for this phase. "
                "[inference] Dry scenario for those two halls only. The permit does not "
                "require that design. Installed equipment and actual use remain open."
            ),
            other_phase_tower_citation=(
                "P0140356 Response 15, p. 8 assigns potential tower cooling to DC3/DC4. "
                "The modeled load covers only DC1/DC2."
            ),
            air_permit_relpath="oepa/portsmouth/P0140356.pti.yaml",
            air_permit_citation=(
                "Ohio EPA Air PTI P0140356 (Facility 0773000253), FINAL, issued 2026-11-17 by the "
                "Director, administered by the Portsmouth Local Air Agency; committed "
                "data/extracted/oepa/portsmouth/P0140356.pti.yaml: 197 emergency diesel "
                "generators — 186 x 2,750 eKW, 6 x 1,750 eKW, 5 x 1,000 eKW (ratings stated in "
                "the issued permit) — and 32 cooling towers; facility-wide synthetic-minor caps "
                "NOx 225.70 / CO 126.20 tpy (rolling 12 mo, hours formula). Ohio EPA calls DC1 and "
                "DC2 'the first two planned data center halls' and DC3/DC4 'entirely speculative' "
                "(Response 15), so the backup basis here is the 94 DC1/DC2 units = 258.5 MW "
                "[inference, arithmetic]; all 197 units sum to 527.0 MW at permitted full "
                "build-out [inference, arithmetic]. A PTI authorizes installation, not what is "
                "built. IT load is DERIVED [inference] at the network's N+1 ratios; a 2N fleet "
                "would roughly halve it, and the redundancy configuration is not on the record."
            ),
            disclosure_citation=(
                "[verified] Gallia Pike, Franklin Furnace OH 45629, Green Twp, Scioto Co. — west of "
                "U.S. 52, east of the Ohio River, south of County Road 7 (permits/dazzler-permits/"
                "4071697.epa.yaml); DC1/DC2 east of Gallia Pike, DC3/DC4 permitted west of it "
                "(P0140356 Response 15). The applicant describes a '~792-acre data center campus "
                "(two buildings, ~1.7M sq ft)' on its 401 form [verified as the applicant's own "
                "statement]. Diesel storage 1,156,000 gal (P0140356 Response 20) [verified]. "
                "Cooling: Ohio EPA says DC1/DC2 'are expected to be air-cooled' and DC3/DC4 'may be "
                "water-cooled if constructed', each of 32 towers at a 5,160 gpm maximum "
                "recirculation rate [verified as the regulator's account; not a withdrawal]; the "
                "possible expansion water source is [open]. The CRA abatement terms and investment "
                "are [open] (press figures [reference] only). PJM's 1,000 MW and 20 MW requests are "
                "for grid service, not IT load, and do not size this facility "
                "(grid/portsmouth/razzler-customer-delivery.interconnection.yaml). See "
                "data/extracted/portsmouth/data-centers.md."
            ),
        ),
        _treatment_works(
            "Lawson Run WWTP",
            "City of Portsmouth",
            "0PD00013*PD",
            "OH0027197",
            "oepa/portsmouth/0PD00013.npdes.yaml",
            point=ProjectPoint(
                latitude=38.73117,
                longitude=-82.975702,
                citation="[reference] EPA ECHO facility location for OH0027197, "
                "data/reference/echo/little-scioto-tygarts-wwtp.potw.yaml.",
            ),
        ),
    ),
    serving_utility_territory_check="PUCO Electric Service Areas layer queried at the Dazzler footprint, 2026-12-17",
    serving_utility_citation=(
        "AEP Ohio (Ohio Power Co #14006, PJM AEP zone). The PUCO Electric Service Areas layer "
        "returns AEP Ohio, and no co-op, at the Dazzler footprint 38.6067,-82.8392 (queried "
        "2026-12-17) [verified]. PJM's 2026-12-01 AEP slides carry customer requests for 1,000 MW "
        "at 345 kV (AEP-2025-OH014) and 20 MW at 69 kV (AEP-2026-OH043) for a site they call "
        "Dazzler [verified] (grid/portsmouth/razzler-customer-delivery.interconnection.yaml). "
        "They are requests, not a contract or an IT load."
    ),
    lmp_usd_mwh=45.81,  # connector-sourced AEP-zone 2025 day-ahead annual mean (same PJM AEP zone as Lima)
    lmp_citation=(
        "PJM Data Miner 2 da_hrl_lmps, AEP zone (pnode 8445784), 2025 day-ahead annual mean "
        "$45.81/MWh (8760 h); connector-sourced 2026-06-21 (watermark lmp)"
    ),
    lmp_pnode_id=8445784,  # [verified] PJM AEP zone (same pnode as Lima and Piketon)
    lmp_pnode_name="AEP",
    # Home the Dazzler filings here and off Lima: the relocated `permits/dazzler-permits/`
    # collection is filed by PROJECT, not by site, so no rule derives it (subtracted from Lima by
    # `_peer_scope_prefixes`, #1505). This site's own `portsmouth/` subtree is eponymous (#1405).
    #
    # The second entry is ONE file, by its exact path: Tilted Gate LLC's Ohio foreign-LLC
    # registration (DOC ID 202527204518, filed 2025-09-29). Its source PDF was received with the
    # Lima pull and sits in `data/documents/permits/bistrozzi-permits/`, so the extraction landed
    # flat in `permits/` and read as Lima's record: Tilted Gate LLC was a party in Lima's records,
    # entities and corpus nodes. It is this site's campus holder (the applicant on PTI P0140356 and
    # every Dazzler wetland filing, the owner of the 26-parcel holding), and this site's register
    # says so in terms: "a sibling shell of the Lima Bistrozzi cluster, not evidence about Lima".
    # The byte stays where it was received (chain of custody); the read moves here, and
    # `_peer_scope_prefixes` takes it off Lima. Exact paths, never the `permits/sos-*` prefix:
    # the Magenta Capital and Bistrozzi Addition filings beside it are not this site's.
    #
    # BOTH trees are named, because the same prefixes scope both: the extraction (which feeds
    # records and the entity graph) and its source PDF (which the `documents` catalog lists).
    # Homing only the extraction left Lima's catalog holding a permit document with no read,
    # and this site holding a read with no document.
    corpus_relpaths=(
        "permits/dazzler-permits",
        "permits/sos-tilted-gate-llc-2025-09-29.sos.yaml",
        "permits/bistrozzi-permits/sos-tilted-gate-llc-2025-09-29.pdf",
    ),
    county_name="Scioto County, OH",  # [verified] FIPS 39145
)


# Registration only (#2184) — Wapakoneta / Auglaize County, the upper-Auglaize node (Auglaize →
# Maumee at Defiance → Lake Erie), UPSTREAM of the Ottawa River confluence Lima's screen routes
# through (#1488). Prompted by the City's own Facebook statement that Colocation Technology Services
# (CTS) approached WAEDC about a ~50 MW data center in the industrial park — a proposal with NO filed
# instrument (no conditional-use request, no annexation, no agreement). This is identity + the
# verifiable knobs only; every other field is an unfilled scaffold TODO, campus evidence pending a
# filing. The profile also gives `wapakoneta/` its own eponymous corpus scope, so the
# register under data/extracted/wapakoneta/ never falls into Lima's whole-tree-minus-peers scope.
_WAPAKONETA = SiteProfile(
    slug="wapakoneta",
    basin="maumee",  # [verified] HUC8 04100007 (Auglaize) — ECHO, data/reference/echo/maumee-wwtp.potw.yaml
    nwis_sites=[
        "04186500",  # [verified] Auglaize River near Fort Jennings OH — the nearest gage with live
        # instantaneous discharge (USGS IV, checked 2026-10-12); DA 332 mi², downstream of the city and
        # ABOVE the Ottawa confluence. Shared with Lima (its refill supply gage). 04185800 "Auglaize
        # River at Wapakoneta" (DA 103 mi²) serves no IV/DV series — never a profile knob (gage-role trap).
    ],
    nasa_power_lat=40.565229,  # [verified] 2024 Census Gazetteer place centroid, Wapakoneta city
    nasa_power_lon=-84.190695,  # (GEOID 3980766) — the watershed point, NOT a facility location
    rsei_fips="39011",  # [verified] Auglaize County, OH (2024 Census county gazetteer)
    econ_fips="39011",
    eia861_utility_number=20077,  # [verified] City of Wapakoneta - (OH), EIA-861 2024 Service_Territory
    eia_state="OH",
    ba_code="PJM",  # off the confirmed _UTILITY_GRID map (#20077), so pin the BA — [verified] EIA-861
    # 2024 Short_Form (861S): Municipal, OH, BA Code PJM (same on Advanced_Meters / Dynamic_Pricing)
    rto_name="PJM Interconnection",
    parcels_url="TODO",  # [open] pending the Auglaize County auditor parcel REST endpoint
    zoning_url="TODO",
    floodzone_url="TODO",
    gnis_default_state="OH",
    hydro_utm_epsg=32616,  # [verified] UTM 16N (Wapakoneta ~84.19 degW; zone 16 spans 90-84 degW)
    lsc_default_ga="136",
    gis_parcel=None,
    gis_zoning=None,
    gis_flood=None,
    design_lat=40.565229,  # [verified] 2024 Census Gazetteer place centroid = NOAA Atlas-14 point
    design_lon=-84.190695,  # (the network convention); the WCOIC parcel itself is still [open]
    corridor_name="Upper Auglaize corridor",  # [inference] the receiving-water reach at Wapakoneta
    # (WRF outfall at RM 84.9, above the Ottawa confluence); a rainfall subject, not a place
    dominant_hsg="TODO",
    hsg_citation="TODO",
    pre_cover="TODO",
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},
    parcels_relpath="reference/wapakoneta/parcel-assemblage.geojson",
    footprint_relpath="extracted/wapakoneta/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/wapakoneta/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/wapakoneta/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/wapakoneta/baseline.yaml",
    rsei_relpath="reference/rsei/wapakoneta/inventory.yaml",
    consumer_energy_relpath="reference/eia/wapakoneta/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/wapakoneta/demand-pressure.yaml",
    grid_relpath="reference/eia/wapakoneta/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),  # TODO
    plant_receiving={},  # TODO — the city WRF (2PD00019 / OH0027952) discharges to the Auglaize at RM 84.9
    abstraction_gage="TODO",
    supply_gage_primary="TODO",  # the city's supply is GROUNDWATER (Teays Valley aquifer, 2025 CCR) —
    supply_gage_secondary="TODO",  # a stream supply gage may never apply here
    passby_primary_cfs=0.0,
    passby_secondary_cfs=0.0,
    facilities=(
        _treatment_works(
            "City of Wapakoneta WRF",
            "City of Wapakoneta",
            "2PD00019*SD",
            "OH0027952",
            "oepa/wapakoneta/2PD00019.npdes.yaml",
            tax_ids=("B0707601500",),
        ),
    ),
    # Like Bowling Green, a TWO-GRID site, and this knob carries only the city's: the muni's retail
    # customers are what the consumer-energy/load-share backdrop keys on. Honest [open] citations,
    # not raw "TODO" (B3/#1639), so the grid-knob check locks rather than renders.
    serving_utility_citation=(
        "[reference] The SITE's utility is the City of Wapakoneta municipal electric system (EIA-861 "
        "2024 Service_Territory, utility #20077, an American Municipal Power member). The proposed "
        "CTS data center would NOT be served through it: per the City's own statement it would take a "
        "new direct connection to an AEP (Ohio Power Co, #14006) line and buy power as a Delivery "
        "Service Customer under separate AMP contracts. That arrangement is the developer's and City's "
        "description of a proposal, not a filed instrument [open]."
    ),
    lmp_usd_mwh=0.0,
    lmp_citation="[open] PJM pricing zone pending onboard (AEP zone is an [inference] from the Ohio Power line)",
    county_name="Auglaize County, OH",  # [verified] FIPS 39011
)


# Cleveland / Cuyahoga County, the lower-Cuyahoga node. Registered for the City's data-center
# moratorium (Ord. No. 556-2026, passed 2026-07-15) and the rejected Lakeland Equity Group
# proposal at 3560 E. 55th St; see data/extracted/cleveland/data-centers.md.
# Registration only (2026-11-02 sweep): identity + the verifiable knobs; every other field is
# an unfilled scaffold TODO, campus evidence pending a filing. The profile gives
# `cleveland/` its own eponymous corpus scope, so the register never falls into Lima's scope.
_CLEVELAND = SiteProfile(
    slug="cleveland",
    basin="cuyahoga",  # [inference] regional grouping only: the centroid is in HUC-8 04110003 Ashtabula-Chagrin (USGS WBD, 2026-11-02)
    nwis_sites=["TODO"],  # [open] pending a receiving-reach gage with live IV discharge
    nasa_power_lat=41.4993,  # [verified] Census Gazetteer place centroid
    nasa_power_lon=-81.6944,  # the watershed point, NOT a facility location
    rsei_fips="39035",  # [verified] Cuyahoga County, OH
    econ_fips="39035",
    eia861_utility_number=3755,
    eia_state="OH",
    parcels_url="TODO",  # [open] pending the county parcel REST endpoint
    zoning_url="TODO",
    floodzone_url="TODO",
    gnis_default_state="OH",
    hydro_utm_epsg=32617,  # [verified] UTM 17N (~81.69 degW; zone 17 spans 84-78 degW)
    lsc_default_ga="136",
    gis_parcel=None,
    gis_zoning=None,
    gis_flood=None,
    design_lat=41.4993,  # [verified] Census Gazetteer place centroid = NOAA Atlas-14 point
    design_lon=-81.6944,
    corridor_name="TODO",  # [open] pending the receiving-water design corridor
    dominant_hsg="TODO",
    hsg_citation="TODO",
    pre_cover="TODO",
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},
    parcels_relpath="reference/cleveland/parcel-assemblage.geojson",
    footprint_relpath="extracted/cleveland/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/cleveland/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/cleveland/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/cleveland/baseline.yaml",
    rsei_relpath="reference/rsei/cleveland/inventory.yaml",
    consumer_energy_relpath="reference/eia/cleveland/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/cleveland/demand-pressure.yaml",
    grid_relpath="reference/eia/cleveland/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),
    plant_receiving={},
    abstraction_gage="TODO",
    supply_gage_primary="TODO",
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,
    passby_secondary_cfs=0.0,
    facilities=(
        _treatment_works(
            "Southerly Wastewater Treatment Center",
            "Northeast Ohio Regional Sewer District",
            "3PF00002*QD",
            "OH0024651",
            "cleveland/treatment-works.yaml",
            tax_ids=("52214001",),
        ),
    ),
    # The territory check covers only the registered point. See data/reference/eia/cleveland/.
    serving_utility_territory_check=(
        "PUCO certified territory 603 at the Cleveland map point only (2026-12-31). "
        "Individual customer service remains open"
    ),
    serving_utility_citation=(
        "[reference] PUCO Electric_Certified_Territory MapServer layer 2 at (41.4993, -81.6944), "
        "2026-12-31, boundary 603, company 4, The Illuminating Company. EIA-861 2024 Cleveland "
        "Electric Illum Co (#3755). Cleveland Public Power also serves the city. Individual "
        "customer service remains open."
    ),
    lmp_usd_mwh=0.0,
    lmp_citation="[open] PJM pricing point pending customer service records",
    county_name="Cuyahoga County, OH",  # [verified] FIPS 39035
)


# Akron / Summit County, the upper-Cuyahoga node. Registered for Ord. O-251-2026 (data centers
# as a conditional use, a zoning ordinance, not a moratorium) and the Ark Data Centers
# expansion; see data/extracted/akron/data-centers.md.
# Registration only (2026-11-02 sweep): identity + the verifiable knobs; every other field is
# an unfilled scaffold TODO, campus evidence pending a filing. The profile gives
# `akron/` its own eponymous corpus scope, so the register never falls into Lima's scope.
_AKRON = SiteProfile(
    slug="akron",
    basin="cuyahoga",  # [verified] centroid in HUC-8 04110002 Cuyahoga (USGS WBD point query, 2026-11-02)
    nwis_sites=["TODO"],  # [open] pending a receiving-reach gage with live IV discharge
    nasa_power_lat=41.0814,  # [verified] Census Gazetteer place centroid
    nasa_power_lon=-81.519,  # the watershed point, NOT a facility location
    rsei_fips="39153",  # [verified] Summit County, OH
    econ_fips="39153",
    eia861_utility_number=13998,  # [reference] Ohio Edison Co (FirstEnergy) — #2375; see serving_utility_citation
    eia_state="OH",
    parcels_url="TODO",  # [open] pending the county parcel REST endpoint
    zoning_url="TODO",
    floodzone_url="TODO",
    gnis_default_state="OH",
    hydro_utm_epsg=32617,  # [verified] UTM 17N (~81.52 degW; zone 17 spans 84-78 degW)
    lsc_default_ga="136",
    gis_parcel=None,
    gis_zoning=None,
    gis_flood=None,
    design_lat=41.0814,  # [verified] Census Gazetteer place centroid = NOAA Atlas-14 point
    design_lon=-81.519,
    corridor_name="TODO",  # [open] pending the receiving-water design corridor
    dominant_hsg="TODO",
    hsg_citation="TODO",
    pre_cover="TODO",
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},
    parcels_relpath="reference/akron/parcel-assemblage.geojson",
    footprint_relpath="extracted/akron/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/akron/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/akron/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/akron/baseline.yaml",
    rsei_relpath="reference/rsei/akron/inventory.yaml",
    consumer_energy_relpath="reference/eia/akron/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/akron/demand-pressure.yaml",
    grid_relpath="reference/eia/akron/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),
    plant_receiving={},
    abstraction_gage="TODO",
    supply_gage_primary="TODO",
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,
    passby_secondary_cfs=0.0,
    facilities=(
        _treatment_works(
            "Akron Water Reclamation Facility",
            "City of Akron",
            "3PF00000*SD",
            "OH0023833",
            "akron/treatment-works.yaml",
            tax_ids=("7000003",),
        ),
    ),
    # Honest [open] citations, not raw "TODO" (B3/#1639), so the grid-knob check locks rather than renders.
    serving_utility_citation=(
        "[reference] Ohio Edison Co (EIA-861 #13998, FirstEnergy, PJM ATSI zone): FirstEnergy's own "
        "release on East Akron upgrades for 'about 12,000 Ohio Edison customers, including Summa "
        "Akron City Hospital' (firstenergycorp.com, 2025-07-24) and the City of Akron's aggregation "
        "notice pricing against 'the Ohio Edison price to compare' (2021-03-04). EIA-861 2024 Service "
        "Territory lists five other utilities in Summit County (incl. the Cuyahoga Falls, Hudson and "
        "Wadsworth munis); no source read says Ohio Edison serves the whole city (#2375)"
    ),
    lmp_usd_mwh=0.0,
    lmp_citation="[open] PJM pricing zone pending the serving-utility confirmation",
    county_name="Summit County, OH",  # [verified] FIPS 39153
)


# Lordstown / Trumbull County, the upper-Mahoning node. Registered for the Bristolville 25
# Developer application the village's moratorium (Ords. 1-2026, 29-2026) held unreviewed,
# upheld in 2026-Ohio-4073; see data/extracted/lordstown/data-centers.md.
# Registration only (2026-11-02 sweep): identity + the verifiable knobs; every other field is
# an unfilled scaffold TODO, campus evidence pending a filing. The profile gives
# `lordstown/` its own eponymous corpus scope, so the register never falls into Lima's scope.
_LORDSTOWN = SiteProfile(
    slug="lordstown",
    basin="mahoning",  # [verified] centroid in HUC-8 05030103 Mahoning (USGS WBD point query, 2026-11-02)
    nwis_sites=["TODO"],  # [open] pending a receiving-reach gage with live IV discharge
    nasa_power_lat=41.167,  # [verified] Census Gazetteer place centroid
    nasa_power_lon=-80.8548,  # the watershed point, NOT a facility location
    rsei_fips="39155",  # [verified] Trumbull County, OH
    econ_fips="39155",
    eia861_utility_number=13998,  # [verified] Ohio Edison Co, EIA-861 2024 Sales_Ult_Cust (Investor Owned, BA Code PJM)
    eia_state="OH",
    parcels_url="TODO",  # [open] pending the county parcel REST endpoint
    zoning_url="TODO",
    floodzone_url="TODO",
    gnis_default_state="OH",
    hydro_utm_epsg=32617,  # [verified] UTM 17N (~80.85 degW; zone 17 spans 84-78 degW)
    lsc_default_ga="136",
    gis_parcel=None,
    gis_zoning=None,
    gis_flood=None,
    design_lat=41.167,  # [verified] Census Gazetteer place centroid = NOAA Atlas-14 point
    design_lon=-80.8548,
    corridor_name="TODO",  # [open] pending the receiving-water design corridor
    dominant_hsg="TODO",
    hsg_citation="TODO",
    pre_cover="TODO",
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},
    parcels_relpath="reference/lordstown/parcel-assemblage.geojson",
    footprint_relpath="extracted/lordstown/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/lordstown/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/lordstown/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/lordstown/baseline.yaml",
    rsei_relpath="reference/rsei/lordstown/inventory.yaml",
    consumer_energy_relpath="reference/eia/lordstown/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/lordstown/demand-pressure.yaml",
    grid_relpath="reference/eia/lordstown/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),
    plant_receiving={},
    abstraction_gage="TODO",
    supply_gage_primary="TODO",
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,
    passby_secondary_cfs=0.0,
    facilities=(
        SiteFacility(
            name="Trumbull Energy Center",
            key="trumbull-energy-center",
            map_boundary=FacilityBoundary(
                basis="tax_map",
                identifiers=("45-141130", "45-025651"),
                citation=(
                    "[reference] Trumbull County tax map and Lordstown Council minutes, December "
                    "15, 2025, pp. 10-11. Parent holdings only. The subdivision and Tod Avenue "
                    "parcel match remain open."
                ),
            ),
            status=FacilityLifecycle.CONFIRMED,
            kind=FacilityKind.STEAM_ELECTRIC_STATION,
            operator="Clean Energy Future - Trumbull LLC",
            operator_citation="[verified] Ohio EPA 3IN00398*BD, p. 1, permittee at 7733 Tod Avenue SW.",
            facility_type="combined-cycle power plant",
            disclosure_citation="[verified] Ohio EPA 3IN00398*BD, PDF pp. 1, 28.",
            station=SteamElectricStation(
                classification="combined-cycle steam electric generating station",
                classification_citation="[verified] Ohio EPA 3IN00398*BD, PDF p. 28, gas and steam turbines.",
                record_relpath="lordstown/data-centers.md",
                record_citation="[verified] Ohio EPA 3IN00398*BD, PDF pp. 1, 28.",
                npdes_permits=("OH0148474",),
                npdes_citation="[verified] Ohio EPA 3IN00398*BD, p. 1, application number.",
            ),
            cooling_model=CoolingModelType.OFF,
            cooling_model_source="assumption",
            cooling_model_citation="Station water use falls outside the campus cooling model.",
        ),
    ),
    # Honest [open] citations, not raw "TODO" (B3/#1639), so the grid-knob check locks rather than renders.
    serving_utility_citation=(
        "[reference] The Census place centroid falls in Ohio Edison Co (FirstEnergy)'s certified electric "
        "territory (PUCO Electric_Certified_Territory MapServer layer 2, company id 22, "
        "firstenergycorp.com/ohio_edison; queried 2026-12-19); EIA-861 2024 utility #13998, BA Code PJM. "
        "The territory at the WATERSHED POINT, not a confirmed service arrangement for any proposed "
        "data center."
    ),
    lmp_usd_mwh=0.0,
    lmp_citation="[open] PJM pricing zone pending the serving-utility confirmation",
    county_name="Trumbull County, OH",  # [verified] FIPS 39155
)


# Youngstown / Mahoning County, the Mahoning-mainstem node. Registered for the City's stated
# pursuit of a data center, which names no project, and two unsized tracker leads; see
# data/extracted/youngstown/data-centers.md.
# Registration only (2026-11-02 sweep): identity + the verifiable knobs; every other field is
# an unfilled scaffold TODO, campus evidence pending a filing. The profile gives
# `youngstown/` its own eponymous corpus scope, so the register never falls into Lima's scope.
_YOUNGSTOWN = SiteProfile(
    slug="youngstown",
    basin="mahoning",  # [verified] centroid in HUC-8 05030103 Mahoning (USGS WBD point query, 2026-11-02)
    nwis_sites=["TODO"],  # [open] pending a receiving-reach gage with live IV discharge
    nasa_power_lat=41.0998,  # [verified] Census Gazetteer place centroid
    nasa_power_lon=-80.6495,  # the watershed point, NOT a facility location
    rsei_fips="39099",  # [verified] Mahoning County, OH
    econ_fips="39099",
    eia861_utility_number=13998,  # [verified] Ohio Edison Co, EIA-861 2024 Sales_Ult_Cust (Investor Owned, BA Code PJM)
    eia_state="OH",
    ba_code="PJM",  # pin the BA explicitly (#13998 is now in SERVING_UTILITIES) (Ohio Edison = PJM ATSI) —
    # [verified] EIA-861 2024 Sales_Ult_Cust BA Code PJM
    rto_name="PJM Interconnection",
    parcels_url="TODO",  # [open] pending the county parcel REST endpoint
    zoning_url="TODO",
    floodzone_url="TODO",
    gnis_default_state="OH",
    hydro_utm_epsg=32617,  # [verified] UTM 17N (~80.65 degW; zone 17 spans 84-78 degW)
    lsc_default_ga="136",
    gis_parcel=None,
    gis_zoning=None,
    gis_flood=None,
    design_lat=41.0998,  # [verified] Census Gazetteer place centroid = NOAA Atlas-14 point
    design_lon=-80.6495,
    corridor_name="TODO",  # [open] pending the receiving-water design corridor
    dominant_hsg="TODO",
    hsg_citation="TODO",
    pre_cover="TODO",
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},
    parcels_relpath="reference/youngstown/parcel-assemblage.geojson",
    footprint_relpath="extracted/youngstown/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/youngstown/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/youngstown/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/youngstown/baseline.yaml",
    rsei_relpath="reference/rsei/youngstown/inventory.yaml",
    consumer_energy_relpath="reference/eia/youngstown/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/youngstown/demand-pressure.yaml",
    grid_relpath="reference/eia/youngstown/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),
    plant_receiving={},
    abstraction_gage="TODO",
    supply_gage_primary="TODO",
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,
    passby_secondary_cfs=0.0,
    facilities=(
        _treatment_works(
            "Youngstown Wastewater Treatment Plant",
            "City of Youngstown",
            "3PE00006*PD",
            "OH0028223",
            "youngstown/treatment-works.yaml",
            tax_ids=("53-031-0-175.00-0",),
        ),
    ),
    # Honest [open] citations, not raw "TODO" (B3/#1639), so the grid-knob check locks rather than renders.
    serving_utility_citation=(
        "[reference] The Census place centroid falls in Ohio Edison Co (FirstEnergy)'s certified electric "
        "territory (PUCO Electric_Certified_Territory MapServer layer 2, company id 22, "
        "firstenergycorp.com/ohio_edison; queried 2026-12-17); EIA-861 2024 utility #13998, BA Code PJM. "
        "The territory at the WATERSHED POINT, not a confirmed service arrangement for any proposed "
        "data center."
    ),
    lmp_usd_mwh=0.0,
    lmp_citation="[open] PJM pricing zone pending the serving-utility confirmation",
    county_name="Mahoning County, OH",  # [verified] FIPS 39099
)


# Lancaster / Fairfield County, the upper-Hocking node. Registered for the Wilson Road assembly
# (Greenfield Twp to City of Lancaster); see data/extracted/lancaster/data-centers.md.
# Registration only (2026-11-02 sweep): identity + the verifiable knobs; every other field is
# an unfilled scaffold TODO, campus evidence pending a filing. The profile gives
# `lancaster/` its own eponymous corpus scope, so the register never falls into Lima's scope.
_LANCASTER = SiteProfile(
    slug="lancaster",
    basin="hocking",  # [verified] centroid in HUC-8 05030204 Hocking (USGS WBD point query, 2026-11-02)
    nwis_sites=["TODO"],  # [open] pending a receiving-reach gage with live IV discharge
    nasa_power_lat=39.7137,  # [verified] Census Gazetteer place centroid
    nasa_power_lon=-82.5993,  # the watershed point, NOT a facility location
    rsei_fips="39045",  # [verified] Fairfield County, OH
    econ_fips="39045",
    eia861_utility_number=14006,  # [reference] Ohio Power Co (AEP Ohio) — #2375; see serving_utility_citation
    eia_state="OH",
    parcels_url="TODO",  # [open] pending the county parcel REST endpoint
    zoning_url="TODO",
    floodzone_url="TODO",
    gnis_default_state="OH",
    hydro_utm_epsg=32617,  # [verified] UTM 17N (~82.60 degW; zone 17 spans 84-78 degW)
    lsc_default_ga="136",
    gis_parcel=None,
    gis_zoning=None,
    gis_flood=None,
    design_lat=39.7137,  # [verified] Census Gazetteer place centroid = NOAA Atlas-14 point
    design_lon=-82.5993,
    corridor_name="TODO",  # [open] pending the receiving-water design corridor
    dominant_hsg="TODO",
    hsg_citation="TODO",
    pre_cover="TODO",
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},
    parcels_relpath="reference/lancaster/parcel-assemblage.geojson",
    footprint_relpath="extracted/lancaster/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/lancaster/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/lancaster/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/lancaster/baseline.yaml",
    rsei_relpath="reference/rsei/lancaster/inventory.yaml",
    consumer_energy_relpath="reference/eia/lancaster/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/lancaster/demand-pressure.yaml",
    grid_relpath="reference/eia/lancaster/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),
    plant_receiving={},
    abstraction_gage="TODO",
    supply_gage_primary="TODO",
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,
    passby_secondary_cfs=0.0,
    facilities=(
        _treatment_works(
            "Lancaster Water Pollution Control Facility",
            "City of Lancaster",
            "4PD00001*OD",
            "OH0026026",
            "lancaster/treatment-works.yaml",
            tax_ids=("0535811000",),
        ),
    ),
    # Honest [open] citations, not raw "TODO" (B3/#1639), so the grid-knob check locks rather than renders.
    serving_utility_citation=(
        "[reference] Ohio Power Co (AEP Ohio, EIA-861 #14006, PJM AEP zone): City of Lancaster "
        "Temporary Ordinance No. 4-26 (2026-02-20) grants easements for 'Ohio Power Company to "
        "construct additional electric infrastructure to serve the City and its residents'. South "
        "Central Power Co (#18085) also serves part of the city — the City directs street-light "
        "reports to AEP, South Central Power or the City — and how much is [open] (#2375)"
    ),
    lmp_usd_mwh=0.0,
    lmp_citation="[open] PJM pricing zone pending the serving-utility confirmation",
    county_name="Fairfield County, OH",  # [verified] FIPS 39045
)


# Athens / Athens County, the lower-Hocking node. Registered for the Saadia Holding LLC US-33
# prospect and the local moratoria; see data/extracted/athens/data-centers.md.
# Registration only (2026-11-02 sweep): identity + the verifiable knobs; every other field is
# an unfilled scaffold TODO, campus evidence pending a filing. The profile gives
# `athens/` its own eponymous corpus scope, so the register never falls into Lima's scope.
_ATHENS = SiteProfile(
    slug="athens",
    basin="hocking",  # [verified] centroid in HUC-8 05030204 Hocking (USGS WBD point query, 2026-11-02)
    nwis_sites=["TODO"],  # [open] pending a receiving-reach gage with live IV discharge
    nasa_power_lat=39.3292,  # [verified] Census Gazetteer place centroid
    nasa_power_lon=-82.1013,  # the watershed point, NOT a facility location
    rsei_fips="39009",  # [verified] Athens County, OH
    econ_fips="39009",
    eia861_utility_number=14006,
    eia_state="OH",
    parcels_url="TODO",  # [open] pending the county parcel REST endpoint
    zoning_url="TODO",
    floodzone_url="TODO",
    gnis_default_state="OH",
    hydro_utm_epsg=32617,  # [verified] UTM 17N (~82.10 degW; zone 17 spans 84-78 degW)
    lsc_default_ga="136",
    gis_parcel=None,
    gis_zoning=None,
    gis_flood=None,
    design_lat=39.3292,  # [verified] Census Gazetteer place centroid = NOAA Atlas-14 point
    design_lon=-82.1013,
    corridor_name="TODO",  # [open] pending the receiving-water design corridor
    dominant_hsg="TODO",
    hsg_citation="TODO",
    pre_cover="TODO",
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},
    parcels_relpath="reference/athens/parcel-assemblage.geojson",
    footprint_relpath="extracted/athens/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/athens/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/athens/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/athens/baseline.yaml",
    rsei_relpath="reference/rsei/athens/inventory.yaml",
    consumer_energy_relpath="reference/eia/athens/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/athens/demand-pressure.yaml",
    grid_relpath="reference/eia/athens/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),
    plant_receiving={},
    abstraction_gage="TODO",
    supply_gage_primary="TODO",
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,
    passby_secondary_cfs=0.0,
    facilities=(
        _treatment_works(
            "City of Athens Wastewater Treatment Plant",
            "City of Athens",
            "0PD00000*LD",
            "OH0023931",
            "athens/treatment-works.yaml",
            tax_ids=("A027380001800",),
        ),
    ),
    # The territory check covers only the registered point. See data/reference/eia/athens/.
    serving_utility_territory_check=(
        "PUCO certified territory 52 at the Athens map point only (2026-12-31). "
        "Individual customer service remains open"
    ),
    serving_utility_citation=(
        "[reference] PUCO Electric_Certified_Territory MapServer layer 2 at (39.3292, -82.1013), "
        "2026-12-31, boundary 52, company 23, AEP Ohio. EIA-861 2024 Ohio Power Co (#14006). "
        "Individual customer service remains open."
    ),
    lmp_usd_mwh=0.0,
    lmp_citation="[open] PJM pricing point pending customer service records",
    county_name="Athens County, OH",  # [verified] FIPS 39009
)


# Fremont / Sandusky County, the lower-Sandusky node. Its register holds only a pending-
# confirmation lead, no numbered project; see data/extracted/fremont/data-centers.md.
# Registration only (2026-11-02 sweep): identity + the verifiable knobs; every other field is
# an unfilled scaffold TODO, campus evidence pending a filing. The profile gives
# `fremont/` its own eponymous corpus scope, so the register never falls into Lima's scope.
_FREMONT = SiteProfile(
    slug="fremont",
    basin="sandusky",  # [verified] centroid in HUC-8 04100011 Sandusky (USGS WBD point query, 2026-11-02)
    nwis_sites=["TODO"],  # [open] pending a receiving-reach gage with live IV discharge
    nasa_power_lat=41.3503,  # [verified] Census Gazetteer place centroid
    nasa_power_lon=-83.1219,  # the watershed point, NOT a facility location
    rsei_fips="39143",  # [verified] Sandusky County, OH
    econ_fips="39143",
    eia861_utility_number=14006,
    eia_state="OH",
    parcels_url="TODO",  # [open] pending the county parcel REST endpoint
    zoning_url="TODO",
    floodzone_url="TODO",
    gnis_default_state="OH",
    hydro_utm_epsg=32617,  # [verified] UTM 17N (~83.12 degW; zone 17 spans 84-78 degW)
    lsc_default_ga="136",
    gis_parcel=None,
    gis_zoning=None,
    gis_flood=None,
    design_lat=41.3503,  # [verified] Census Gazetteer place centroid = NOAA Atlas-14 point
    design_lon=-83.1219,
    corridor_name="TODO",  # [open] pending the receiving-water design corridor
    dominant_hsg="TODO",
    hsg_citation="TODO",
    pre_cover="TODO",
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},
    parcels_relpath="reference/fremont/parcel-assemblage.geojson",
    footprint_relpath="extracted/fremont/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/fremont/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/fremont/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/fremont/baseline.yaml",
    rsei_relpath="reference/rsei/fremont/inventory.yaml",
    consumer_energy_relpath="reference/eia/fremont/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/fremont/demand-pressure.yaml",
    grid_relpath="reference/eia/fremont/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),
    plant_receiving={},
    abstraction_gage="TODO",
    supply_gage_primary="TODO",
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,
    passby_secondary_cfs=0.0,
    facilities=(
        _treatment_works(
            "Fremont Water Reclamation Center",
            "City of Fremont",
            "2PD00007*WD",
            "OH0025291",
            "fremont/treatment-works.yaml",
            tax_ids=("346000002410",),
        ),
    ),
    # The territory check covers only the registered point. See data/reference/eia/fremont/.
    serving_utility_territory_check=(
        "PUCO certified territory 446 at the Fremont map point only (2026-12-31). "
        "Individual customer service remains open"
    ),
    serving_utility_citation=(
        "[reference] PUCO Electric_Certified_Territory MapServer layer 2 at (41.3503, -83.1219), "
        "2026-12-31, boundary 446, company 23, AEP Ohio. EIA-861 2024 Ohio Power Co (#14006). "
        "Toledo Edison also serves Fremont. This check does not cover Clyde or any customer."
    ),
    lmp_usd_mwh=0.0,
    lmp_citation="[open] PJM pricing point pending customer service records",
    county_name="Sandusky County, OH",  # [verified] FIPS 39143
)


# Tiffin / Seneca County, the mid-Sandusky node (#1287, #497): the county seat on the Sandusky
# River mainstem, between Bucyrus's headwaters reach and Fremont's mouth-ward one. No data
# center is proposed here — the register's one instrument is the City's own twelve-month
# moratorium (Res. 2026-42); see data/extracted/tiffin/data-centers.md.
# Registration + backdrop onboard (2026-12-18): identity + the verifiable knobs; every other
# field is an unfilled scaffold TODO, campus evidence pending a filing. The profile
# gives `tiffin/` its own eponymous corpus scope, so the register never falls into Lima's scope.
# NB "Tiffin" is also a RIVER in the Maumee basin (Bryan's subbasin, HUC-8 04100006) — unrelated
# to this city, which drains to the Sandusky.
_TIFFIN = SiteProfile(
    slug="tiffin",
    basin="sandusky",  # [verified] centroid in HUC-8 04100011 Sandusky (USGS WBD point query, 2026-12-18)
    nwis_sites=[
        "04197137",  # [verified] Sandusky River at Tiffin OH — live IV discharge (NWIS 00060, 2009-10-01 to present, read 2026-12-18); DA 966 mi², low flow regulated (USGS SIR 2024-5075 table 1)
    ],
    nasa_power_lat=41.1164,  # [verified] Census Gazetteer 2025 place centroid (Tiffin city, GEOID 3976778: 41.116422 / -83.179478)
    nasa_power_lon=-83.1795,  # the watershed point, NOT a facility location
    rsei_fips="39147",  # [verified] Seneca County, OH
    econ_fips="39147",
    eia861_utility_number=14006,  # [verified] Ohio Power Co (AEP Ohio) — the City's utilities page lists AEP as the electric utility; EIA-861 2024 Service_Territory carries #14006 in Seneca Co. (one of seven utilities there, so the county row alone would not pin the city)
    eia_state="OH",
    parcels_url="TODO",  # [open] pending the Seneca County parcel REST endpoint
    zoning_url="TODO",
    floodzone_url="TODO",
    gnis_default_state="OH",
    hydro_utm_epsg=32617,  # [verified] UTM 17N (~83.18 degW; zone 17 spans 84-78 degW)
    lsc_default_ga="136",
    gis_parcel=None,
    gis_zoning=None,
    gis_flood=None,
    design_lat=41.1164,  # [verified] Census Gazetteer 2025 place centroid = NOAA Atlas-14 point
    design_lon=-83.1795,
    corridor_name="Sandusky River (Tiffin) corridor",  # [inference] the at-site mainstem reach (gage 04197137)
    dominant_hsg="TODO",
    hsg_citation="TODO",
    pre_cover="TODO",
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},
    parcels_relpath="reference/tiffin/parcel-assemblage.geojson",
    footprint_relpath="extracted/tiffin/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/tiffin/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/tiffin/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/tiffin/baseline.yaml",
    rsei_relpath="reference/rsei/tiffin/inventory.yaml",
    consumer_energy_relpath="reference/eia/tiffin/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/tiffin/demand-pressure.yaml",
    grid_relpath="reference/eia/tiffin/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),
    plant_receiving={},  # [open] Tiffin WPCC (OH0052949, 4.0 MGD in ECHO) — its receiving water and at-outfall design low flow await the Ohio EPA permit/fact sheet
    abstraction_gage="04197137",  # [verified] Sandusky River at Tiffin (at-site reach)
    supply_gage_primary="TODO",
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,
    passby_secondary_cfs=0.0,
    facilities=(
        _treatment_works(
            "Tiffin Water Pollution Control Center",
            "City of Tiffin",
            "2PD00025*UD",
            "OH0052949",
            "tiffin/treatment-works.yaml",
            tax_ids=("Q53025370100000",),
        ),
    ),
    serving_utility_citation=(
        "City of Tiffin, 'Utilities' (tiffinohio.gov/residents/utilities, read 2026-12-18) lists "
        "AEP as the electric utility [verified]; Ohio Power Co (EIA #14006) is the AEP operating "
        "company carried for Seneca County in EIA-861 2024 Service_Territory. NOPEC is listed "
        "separately as the aggregation supplier, which is generation supply, not the wires."
    ),
    lmp_usd_mwh=45.81,  # [reference] connector-sourced AEP-zone day-ahead annual mean (same PJM AEP zone as Lima)
    lmp_citation=(
        "PJM AEP-zone day-ahead annual-mean LMP applied to Tiffin (AEP Ohio, PJM AEP zone); "
        "[reference] connector-sourced (#121)"
    ),
    lmp_pnode_id=8445784,  # [verified] PJM AEP zone (same pnode as Lima)
    lmp_pnode_name="AEP",
    county_name="Seneca County, OH",  # [verified] FIPS 39147
)


# Ashville / Pickaway County (#2209). Registered for the EdgeConneX / PowerConneX "Ashville
# Energy Center" and the referendum the Ohio Supreme Court ordered onto the ballot
# (2026-Ohio-3035); see data/extracted/ashville/data-centers.md.
# Registration only (2026-11-02 sweep): identity + the verifiable knobs; every other field is
# an unfilled scaffold TODO, campus evidence pending a filing. The profile gives
# `ashville/` its own eponymous corpus scope, so the register never falls into Lima's scope.
_ASHVILLE = SiteProfile(
    slug="ashville",
    basin="scioto",  # [verified] centroid in HUC-8 05060001 Upper Scioto (USGS WBD point query, 2026-11-02)
    nwis_sites=["TODO"],  # [open] pending a receiving-reach gage with live IV discharge
    nasa_power_lat=39.7243,  # [verified] Census Gazetteer place centroid
    nasa_power_lon=-82.9575,  # the watershed point, NOT a facility location
    rsei_fips="39129",  # [verified] Pickaway County, OH
    econ_fips="39129",
    eia861_utility_number=18085,  # [verified] South Central Power Company, EIA-861 2024 Sales_Ult_Cust (Cooperative, BA Code PJM)
    eia_state="OH",
    ba_code="PJM",  # off the confirmed _UTILITY_GRID map (#18085), so pin the BA (South Central Power = Buckeye Power co-op member, PJM) —
    # [verified] EIA-861 2024 Sales_Ult_Cust BA Code PJM
    rto_name="PJM Interconnection",
    parcels_url="TODO",  # [open] pending the county parcel REST endpoint
    zoning_url="TODO",
    floodzone_url="TODO",
    gnis_default_state="OH",
    hydro_utm_epsg=32617,  # [verified] UTM 17N (~82.96 degW; zone 17 spans 84-78 degW)
    lsc_default_ga="136",
    gis_parcel=None,
    gis_zoning=None,
    gis_flood=None,
    design_lat=39.7243,  # [verified] Census Gazetteer place centroid = NOAA Atlas-14 point
    design_lon=-82.9575,
    corridor_name="Upper Scioto corridor (Ashville)",  # [inference] the HUC-8 the centroid falls in; receiving reach [open]
    dominant_hsg="TODO",
    hsg_citation="TODO",
    pre_cover="TODO",
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},
    parcels_relpath="reference/ashville/parcel-assemblage.geojson",
    footprint_relpath="extracted/ashville/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/ashville/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/ashville/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/ashville/baseline.yaml",
    rsei_relpath="reference/rsei/ashville/inventory.yaml",
    consumer_energy_relpath="reference/eia/ashville/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/ashville/demand-pressure.yaml",
    grid_relpath="reference/eia/ashville/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),
    plant_receiving={},
    abstraction_gage="TODO",
    supply_gage_primary="TODO",
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,
    passby_secondary_cfs=0.0,
    facilities=(
        _treatment_works(
            "Ashville Water Resource Recovery Facility",
            "Village of Ashville",
            "4PC00103*BD",
            "OH0142581",
            "ashville/treatment-works.yaml",
            tax_ids=("D13-0-010-00-072-00",),
        ),
    ),
    # Honest [open] citations, not raw "TODO" (B3/#1639), so the grid-knob check locks rather than renders.
    serving_utility_citation=(
        "[reference] The Census place centroid falls in South Central Power Company's certified electric territory "
        "(PUCO Electric_Certified_Territory MapServer layer 2, company id 26, southcentralpower.com; queried "
        "2026-11-17); EIA-861 2024 utility #18085, BA Code PJM. The territory at the WATERSHED "
        "POINT, not a confirmed service arrangement for any proposed data center."
    ),
    lmp_usd_mwh=0.0,
    lmp_citation="[open] PJM pricing zone pending the serving-utility confirmation",
    county_name="Pickaway County, OH",  # [verified] FIPS 39129
)


# Canton / Stark County (#2210). Registered for Midwest Digital Gateway and the two Panattoni
# proposals (East Side former Ford site; Perry Twp); see data/extracted/canton/data-centers.md.
# Registration only (2026-11-02 sweep): identity + the verifiable knobs; every other field is
# an unfilled scaffold TODO, campus evidence pending a filing. The profile gives
# `canton/` its own eponymous corpus scope, so the register never falls into Lima's scope.
_CANTON_AREA = 995_788
_CANTON_LOAD = floor_area_screen(_CANTON_AREA)
_CANTON = SiteProfile(
    slug="canton",
    basin="muskingum",  # [verified] centroid in HUC-8 05040001 Tuscarawas (USGS WBD point query, 2026-11-02)
    nwis_sites=["TODO"],  # [open] pending a receiving-reach gage with live IV discharge
    nasa_power_lat=40.8077,  # [verified] Census Gazetteer place centroid
    nasa_power_lon=-81.3672,  # the watershed point, NOT a facility location
    rsei_fips="39151",  # [verified] Stark County, OH
    econ_fips="39151",
    eia861_utility_number=14006,  # [verified] Ohio Power Co (AEP Ohio), EIA-861 2024 Sales_Ult_Cust (Investor Owned, BA Code PJM)
    eia_state="OH",
    parcels_url="TODO",  # [open] pending the county parcel REST endpoint
    zoning_url="TODO",
    floodzone_url="TODO",
    gnis_default_state="OH",
    hydro_utm_epsg=32617,  # [verified] UTM 17N (~81.37 degW; zone 17 spans 84-78 degW)
    lsc_default_ga="136",
    gis_parcel=None,
    gis_zoning=None,
    gis_flood=None,
    design_lat=40.8077,  # [verified] Census Gazetteer place centroid = NOAA Atlas-14 point
    design_lon=-81.3672,
    corridor_name="Tuscarawas corridor (Canton)",  # [inference] the HUC-8 the centroid falls in; receiving reach [open]
    dominant_hsg="TODO",
    hsg_citation="TODO",
    pre_cover="TODO",
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},
    parcels_relpath="reference/canton/parcel-assemblage.geojson",
    footprint_relpath="extracted/canton/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/canton/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/canton/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/canton/baseline.yaml",
    rsei_relpath="reference/rsei/canton/inventory.yaml",
    consumer_energy_relpath="reference/eia/canton/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/canton/demand-pressure.yaml",
    grid_relpath="reference/eia/canton/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),
    plant_receiving={},
    abstraction_gage="TODO",
    supply_gage_primary="TODO",
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,
    passby_secondary_cfs=0.0,
    facilities=(
        _treatment_works(
            "City of Canton Water Reclamation Facility",
            "City of Canton Water Reclamation Facility",
            "3PE00000*RD",
            "OH0024350",
            "canton/treatment-works.yaml",
            tax_ids=("1380089", "1380085", "1380086", "10007278"),
        ),
        SiteFacility(
            name="Midwest Digital Gateway",
            hb176=HB176Assessment(
                as_of="2027-01-02",
                incentive=(
                    "Canton authorized a property tax exemption agreement with MDG Canton "
                    "Purchaser LLC on November 2, 2026. Our reading places that authorization "
                    "before the cutoff."
                ),
                outstanding=(
                    "Ordinance 171/2026 also authorizes compensation. Confirm the signed terms, "
                    "named payer and covered phases before applying the ordinary agreement "
                    "exception."
                ),
                geography=(
                    "Match the Millerton Street site to Canton's boundary and school districts. "
                    "Exclude the other projects in the same meeting."
                ),
                environment=(
                    "Ordinance 175/2026 approved a water main extension. It gives no measured "
                    "demand. Compare seasonal cooling purchases and returns with the service "
                    "contract."
                ),
                analysis_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/research/ohio-hb176-2027-01-02/findings.md#midwest-digital-gateway"
                ),
                records_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/extracted/canton/data-centers.md"
                ),
            ),
            key="midwest-digital-gateway",
            status=FacilityLifecycle.CONFIRMED,
            operator="Corscale (development services)",
            operator_citation="[reference] Affinius Capital, affiniuscapital.com/projects/mdg/.",
            gross_floor_area_sqft=_CANTON_AREA,
            disclosure_citation=(
                "[reference] Affinius Capital reports four buildings totaling 995,788 gross "
                "square feet and 312 MW of total AEP utility power under a service agreement. "
                "See affiniuscapital.com/projects/mdg/. The agreement itself remains open."
            ),
            it_load_mw=_CANTON_LOAD.central,
            it_load_low_mw=_CANTON_LOAD.low,
            it_load_high_mw=_CANTON_LOAD.high,
            it_load_source=ItLoadGrounding.SCREENING,
            it_load_citation=(
                "[inference] Affinius Capital four-building area, affiniuscapital.com/projects/mdg/. "
                f"{_CANTON_LOAD.citation}. No IT figure is disclosed."
            ),
            cooling_model=CoolingModelType.HYBRID_ADIABATIC,
            cooling_model_source="reference",
            cooling_model_citation=(
                "[reference] Corscale, Midwest Digital Gateway community presentation, p. 9 "
                "(mdgcanton.com/Corscale_MDG-Community_Meeting_Presentation.pdf): outside air "
                "most of the year and water assistance in the warmest months to avoid chillers. "
                "Projected campus use peaks near 400,000 gallons on a few days. July averages "
                "165,000 gallons/day. [inference] Seasonal hybrid cooling. The generic model "
                "exceeds this projection. Cooling share, equipment and actual use remain open. "
                "See canton/data-centers.md."
            ),
        ),
    ),
    # Honest [open] citations, not raw "TODO" (B3/#1639), so the grid-knob check locks rather than renders.
    serving_utility_citation=(
        "[reference] The Census place centroid falls in Ohio Power Co (AEP Ohio)'s certified electric territory "
        "(PUCO Electric_Certified_Territory MapServer layer 2, company id 23, aepohio.com; queried "
        "2026-11-17); EIA-861 2024 utility #14006, BA Code PJM. The territory at the WATERSHED "
        "POINT, not a confirmed service arrangement for any proposed data center."
    ),
    lmp_usd_mwh=0.0,
    lmp_citation="[open] PJM pricing zone pending the serving-utility confirmation",
    county_name="Stark County, OH",  # [verified] FIPS 39151
)


# Shalersville Township / Portage County (#2211). Registered for the Geis Cos. / Bitdeer
# Turnpike Commerce Center and the township's zoning response; see
# data/extracted/shalersville/data-centers.md.
# Registration only (2026-11-02 sweep): identity + the verifiable knobs; every other field is
# an unfilled scaffold TODO, campus evidence pending a filing. The profile gives
# `shalersville/` its own eponymous corpus scope, so the register never falls into Lima's scope.
_SHALERSVILLE = SiteProfile(
    slug="shalersville",
    basin="cuyahoga",  # [verified] centroid in HUC-8 04110002 Cuyahoga (USGS WBD point query, 2026-11-02)
    nwis_sites=["TODO"],  # [open] pending a receiving-reach gage with live IV discharge
    nasa_power_lat=41.2362,  # [verified] Census Gazetteer county-subdivision centroid (2024_Gaz_cousubs_39)
    nasa_power_lon=-81.2457,  # the watershed point, NOT a facility location
    rsei_fips="39133",  # [verified] Portage County, OH
    econ_fips="39133",
    eia861_utility_number=13998,  # [verified] Ohio Edison Co, EIA-861 2024 Sales_Ult_Cust (Investor Owned, BA Code PJM)
    eia_state="OH",
    ba_code="PJM",  # pin the BA explicitly (#13998 is now in SERVING_UTILITIES) (Ohio Edison = PJM ATSI) —
    # [verified] EIA-861 2024 Sales_Ult_Cust BA Code PJM
    rto_name="PJM Interconnection",
    parcels_url="TODO",  # [open] pending the county parcel REST endpoint
    zoning_url="TODO",
    floodzone_url="TODO",
    gnis_default_state="OH",
    hydro_utm_epsg=32617,  # [verified] UTM 17N (~81.25 degW; zone 17 spans 84-78 degW)
    lsc_default_ga="136",
    gis_parcel=None,
    gis_zoning=None,
    gis_flood=None,
    design_lat=41.2362,  # [verified] Census Gazetteer county-subdivision centroid (2024_Gaz_cousubs_39) = NOAA Atlas-14 point
    design_lon=-81.2457,
    corridor_name="Upper Cuyahoga corridor (Shalersville)",  # [inference] the HUC-8 the centroid falls in; receiving reach [open]
    dominant_hsg="TODO",
    hsg_citation="TODO",
    pre_cover="TODO",
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},
    parcels_relpath="reference/shalersville/parcel-assemblage.geojson",
    footprint_relpath="extracted/shalersville/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/shalersville/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/shalersville/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/shalersville/baseline.yaml",
    rsei_relpath="reference/rsei/shalersville/inventory.yaml",
    consumer_energy_relpath="reference/eia/shalersville/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/shalersville/demand-pressure.yaml",
    grid_relpath="reference/eia/shalersville/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),
    plant_receiving={},
    abstraction_gage="TODO",
    supply_gage_primary="TODO",
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,
    passby_secondary_cfs=0.0,
    facilities=(
        _treatment_works(
            "Red Fox WWTP",
            "Portage County Board of Commissioners, Water Resources Department",
            "3PH00037*LD",
            "OH0038601",
            "shalersville/treatment-works.yaml",
            tax_ids=("33-095-00-00-017-000",),
        ),
    ),
    # Honest [open] citations, not raw "TODO" (B3/#1639), so the grid-knob check locks rather than renders.
    serving_utility_citation=(
        "[reference] The Census place centroid falls in Ohio Edison Co's certified electric territory "
        "(PUCO Electric_Certified_Territory MapServer layer 2, company id 22, firstenergycorp.com/ohio_edison.html; queried "
        "2026-11-17); EIA-861 2024 utility #13998, BA Code PJM. The territory at the WATERSHED "
        "POINT, not a confirmed service arrangement for any proposed data center."
    ),
    lmp_usd_mwh=0.0,
    lmp_citation="[open] PJM pricing zone pending the serving-utility confirmation",
    county_name="Portage County, OH",  # [verified] FIPS 39133
)


# Fort Recovery village / Mercer County (#2245). Registered 2026-12-15 on a community report. On
# 2026-12-21 the mayor described a proposed 500 MW data center on ~218 acres in Recovery Township,
# outside the village; no application, permit, deed or agreement has been found. See
# data/extracted/fort-recovery/data-centers.md. The network's first WABASH point: the village sits
# on the Wabash headwaters at the Ohio-Indiana line, draining Wabash -> Ohio R. -> Mississippi.
# Campus evidence pending a filing: press and a mayor's statement add no facility. The
# profile gives `fort-recovery/` its own eponymous corpus scope, so the register never falls into
# Lima's scope.
_FORT_RECOVERY = SiteProfile(
    slug="fort-recovery",
    basin="wabash",  # [verified] centroid in HUC-8 05120101 Upper Wabash (USGS WBD point query, 2026-12-15)
    nwis_sites=["TODO"],  # [open] pending a receiving-reach gage with live IV discharge
    nasa_power_lat=40.4123,  # [verified] Census Gazetteer 2024 place centroid, Fort Recovery village (3927902)
    nasa_power_lon=-84.7763,  # the watershed point, NOT a facility location
    rsei_fips="39107",  # [verified] Mercer County, OH
    econ_fips="39107",
    eia861_utility_number=4922,  # [verified] Dayton Power & Light Co (AES Ohio), EIA-861 2024 Sales_Ult_Cust (Investor Owned, BA Code PJM)
    eia_state="OH",
    parcels_url=(  # [reference] OGRIP Ohio statewide parcels, scoped to County='Mercer' (39107)
        "https://services2.arcgis.com/MlJ0G8iWUyC7jAmu/arcgis/rest/services/"
        "OhioStatewidePacels_full_view/FeatureServer/0"
    ),
    zoning_url="TODO",  # [open] Recovery Township publishes no zoning layer found so far
    floodzone_url=(  # [verified] FEMA NFHL S_FLD_HAZ_AR (national layer 28); study 39107C answers here
        "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
    ),
    gnis_default_state="OH",
    hydro_utm_epsg=32616,  # [verified] UTM 16N (~84.78 degW; zone 16 spans 90-84 degW)
    lsc_default_ga="136",
    gis_parcel=OHIO_STATEWIDE_PARCEL_SCHEMA.model_copy(
        # Mercer's OGRIP rows are owner-redacted and current to 2023-06-02. LocalParcelID is ten
        # undashed digits (all 1,535 parcels around the village, 2026-12-25), hence the regex.
        update={
            "reference_dir": "fort-recovery-gis",
            "query_scope": "County='Mercer'",
            "deed_id_regex": r"\b\d{10}\b",
        }
    ),
    gis_zoning=None,
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "fort-recovery-gis"}),
    design_lat=40.4123,  # [verified] Census Gazetteer place centroid = NOAA Atlas-14 point
    design_lon=-84.7763,
    corridor_name="Upper Wabash corridor (Fort Recovery)",  # [inference] the HUC-8 the centroid falls in; receiving reach [open]
    dominant_hsg="TODO",
    hsg_citation="TODO",
    pre_cover="TODO",
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},
    parcels_relpath="reference/fort-recovery/parcel-assemblage.geojson",
    footprint_relpath="extracted/fort-recovery/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/fort-recovery/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/fort-recovery/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/fort-recovery/baseline.yaml",
    rsei_relpath="reference/rsei/fort-recovery/inventory.yaml",
    consumer_energy_relpath="reference/eia/fort-recovery/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/fort-recovery/demand-pressure.yaml",
    grid_relpath="reference/eia/fort-recovery/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),
    plant_receiving={},
    abstraction_gage="TODO",
    supply_gage_primary="TODO",
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,
    passby_secondary_cfs=0.0,
    facilities=(
        _treatment_works(
            "Village of Fort Recovery wastewater treatment works",
            "Village of Fort Recovery",
            "2PA00030*ND",
            "OH0025160",
            "fort-recovery/treatment-works.yaml",
            tax_ids=("1020276002",),
        ),
    ),
    # Honest [open] citations, not raw "TODO" (B3/#1639), so the grid-knob check locks rather than renders.
    serving_utility_citation=(
        "[reference] The Census place centroid falls in AES Ohio's certified electric territory "
        "(PUCO Electric_Certified_Territory MapServer layer 2, EL_BoundaryID 88; queried "
        "2026-12-15); EIA-861 2024 utility #4922 (Dayton Power & Light Co), BA Code PJM. EIA-861 "
        "lists no municipal electric for Fort Recovery. The territory at the WATERSHED POINT, not a "
        "confirmed service arrangement for any proposed data center."
    ),
    lmp_usd_mwh=0.0,
    lmp_citation="[open] PJM pricing zone pending the serving-utility confirmation",
    county_name="Mercer County, OH",  # [verified] FIPS 39107
)


# Violet Township / Fairfield County (#2503). Registered 2026-12-26 on a pending decision: zoning
# case ZAMD-26-2 would make data centers a permitted use in one subarea of the US 33 corridor
# overlay (trustees' hearing 2027-01-06). No application, company or parcel has been found; see
# data/extracted/violet-township/data-centers.md. Same county as lancaster, different basin: the
# centroid drains Sycamore Creek -> Walnut Creek -> Scioto, not the Hocking.
# Registration only: identity + the verifiable knobs; every other field is an unfilled scaffold
# TODO. The profile gives `violet-township/` its own eponymous corpus scope, so the register never
# falls into Lima's scope.
_VIOLET_TOWNSHIP = SiteProfile(
    slug="violet-township",
    basin="scioto",  # [verified] centroid in HUC-8 05060001 Upper Scioto (USGS WBD point query, 2026-12-26)
    nwis_sites=["TODO"],  # [open] pending a receiving-reach gage with live IV discharge
    nasa_power_lat=39.8763,  # [verified] Census Gazetteer county-subdivision centroid (2024_Gaz_cousubs_39)
    nasa_power_lon=-82.7438,  # the watershed point, NOT a facility location
    rsei_fips="39045",  # [verified] Fairfield County, OH
    econ_fips="39045",
    eia861_utility_number=18085,  # [verified] South Central Power Company, EIA-861 2024 Sales_Ult_Cust (Cooperative, BA Code PJM)
    eia_state="OH",
    ba_code="PJM",  # off the confirmed _UTILITY_GRID map (#18085), so pin the BA (South Central Power = Buckeye Power co-op member, PJM) —
    # [verified] EIA-861 2024 Sales_Ult_Cust BA Code PJM
    rto_name="PJM Interconnection",
    parcels_url="TODO",  # [open] pending the county parcel REST endpoint
    zoning_url="TODO",
    floodzone_url="TODO",
    gnis_default_state="OH",
    hydro_utm_epsg=32617,  # [verified] UTM 17N (~82.74 degW; zone 17 spans 84-78 degW)
    lsc_default_ga="136",
    gis_parcel=None,
    gis_zoning=None,
    gis_flood=None,
    design_lat=39.8763,  # [verified] Census Gazetteer county-subdivision centroid (2024_Gaz_cousubs_39) = NOAA Atlas-14 point
    design_lon=-82.7438,
    corridor_name="Upper Scioto corridor (Violet Township)",  # [inference] the HUC-8 the centroid falls in; receiving reach [open]
    dominant_hsg="TODO",
    hsg_citation="TODO",
    pre_cover="TODO",
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},
    parcels_relpath="reference/violet-township/parcel-assemblage.geojson",
    footprint_relpath="extracted/violet-township/bosc-site-footprint.yaml",  # [open] pending an identified site
    climatology_relpath="reference/hydrology/violet-township/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/violet-township/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/violet-township/baseline.yaml",
    rsei_relpath="reference/rsei/violet-township/inventory.yaml",
    consumer_energy_relpath="reference/eia/violet-township/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/violet-township/demand-pressure.yaml",
    grid_relpath="reference/eia/violet-township/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),
    plant_receiving={},
    abstraction_gage="TODO",
    supply_gage_primary="TODO",
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,
    passby_secondary_cfs=0.0,
    facilities=(
        _treatment_works(
            "Sycamore Creek Water Reclamation Facility",
            "Fairfield County Board of Commissioners",
            "4PG00027*ID",
            "OH0054844",
            "violet-township/treatment-works.yaml",
            tax_ids=("0360820500",),
        ),
    ),
    # Honest [open] citations, not raw "TODO" (B3/#1639), so the grid-knob check locks rather than renders.
    serving_utility_territory_check=(
        "PUCO certified territory 487 at the Violet Township Census point only "
        "(2026-12-31). Individual customer service remains open"
    ),
    serving_utility_citation=(
        "[reference] The Census county-subdivision centroid falls in South Central Power Company's certified electric territory "
        "(PUCO Electric_Certified_Territory MapServer layer 2, company id 26, southcentralpower.com; queried "
        "2026-12-26); EIA-861 2024 utility #18085, BA Code PJM. The territory at the WATERSHED "
        "POINT, not a service arrangement for any project; no data center is proposed on the record."
    ),
    lmp_usd_mwh=0.0,
    lmp_citation="[open] PJM pricing zone pending the serving-utility confirmation",
    county_name="Fairfield County, OH",  # [verified] FIPS 39045
)


# Chillicothe / Ross County (#2557). Registered 2026-12-28 on a filed figure: the August 2026 renewal of
# NPDES permit 0IA00002 by the owner of the former paper mill shows a "Digital Infrastructure
# Manufacturing" use at 15.8 MGD and outfall 001 to Paint Creek at 27.5 MGD by Q4 2026. A data
# hall is announced in the press only; see data/extracted/chillicothe/data-centers.md. The
# centroid is in HUC-8 05060002 Lower Scioto and the mill's outfall in 05060003 Paint: both
# scioto, upstream of piketon and portsmouth.
# Campus evidence pending a filing: the renewal names a use and a flow, not a
# facility, and the megawatt figure is a spoken one. Registration only: identity + the verifiable
# knobs; every other field is an unfilled scaffold TODO. The profile gives `chillicothe/` its own
# eponymous corpus scope, so the register never falls into Lima's scope.
_CHILLICOTHE = SiteProfile(
    slug="chillicothe",
    basin="scioto",  # [verified] centroid in HUC-8 05060002 Lower Scioto (USGS WBD point query, 2026-12-28)
    nwis_sites=["TODO"],  # [open] pending a receiving-reach gage with live IV discharge
    nasa_power_lat=39.3405,  # [verified] Census Gazetteer place centroid (2024_gaz_place_39, GEOID 3914184)
    nasa_power_lon=-82.9961,  # the watershed point, NOT a facility location
    rsei_fips="39141",  # [verified] Ross County, OH
    econ_fips="39141",
    eia861_utility_number=14006,  # [reference] Ohio Power Co (AEP Ohio), the certified territory at the centroid
    eia_state="OH",
    parcels_url="TODO",  # [open] pending the county parcel REST endpoint
    zoning_url="TODO",
    floodzone_url="TODO",
    gnis_default_state="OH",
    hydro_utm_epsg=32617,  # [verified] UTM 17N (~83.00 degW; zone 17 spans 84-78 degW)
    lsc_default_ga="136",
    gis_parcel=None,
    gis_zoning=None,
    gis_flood=None,
    design_lat=39.3405,  # [verified] Census Gazetteer place centroid = NOAA Atlas-14 point
    design_lon=-82.9961,
    corridor_name="Lower Scioto corridor (Chillicothe)",  # [inference] the HUC-8 the centroid falls in; receiving reach [open]
    dominant_hsg="TODO",
    hsg_citation="TODO",
    pre_cover="TODO",
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},
    parcels_relpath="reference/chillicothe/parcel-assemblage.geojson",
    footprint_relpath="extracted/chillicothe/bosc-site-footprint.yaml",  # [open] pending the deed and parcel record
    climatology_relpath="reference/hydrology/chillicothe/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/chillicothe/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/chillicothe/baseline.yaml",
    rsei_relpath="reference/rsei/chillicothe/inventory.yaml",
    consumer_energy_relpath="reference/eia/chillicothe/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/chillicothe/demand-pressure.yaml",
    grid_relpath="reference/eia/chillicothe/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),
    plant_receiving={},
    abstraction_gage="TODO",
    supply_gage_primary="TODO",
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,
    passby_secondary_cfs=0.0,
    facilities=(
        _treatment_works(
            "Chillicothe WWTP - Easterly",
            "City of Chillicothe",
            "0PD00003*PD",
            "OH0024406",
            "chillicothe/treatment-works.yaml",
            tax_ids=("305652026600",),
        ),
    ),
    # Honest [open] citations, not raw "TODO" (B3/#1639), so the grid-knob check locks rather than renders.
    serving_utility_territory_check=(
        "PUCO certified territory 52 at the Chillicothe Census point only "
        "(2026-12-31). Individual customer service remains open"
    ),
    serving_utility_citation=(
        "[reference] The Census place centroid falls in Ohio Power Co (AEP Ohio)'s certified electric territory "
        "(PUCO Electric_Certified_Territory MapServer layer 2, company id 23, aepohio.com; queried "
        "2026-12-28); EIA-861 2024 utility #14006, BA Code PJM. The territory at the WATERSHED "
        "POINT, not a service arrangement: the data-hall company is reported as saying it will "
        "generate its own power, and no filing states a load."
    ),
    lmp_usd_mwh=0.0,
    lmp_citation="[open] PJM pricing zone pending the serving-utility confirmation",
    county_name="Ross County, OH",  # [verified] FIPS 39141
)


# Johnstown (#2593). Census 2024 Gazetteer place 3939340 lies in HUC-8 05040006
# (USGS WBD point query). Ohio EPA permit 4PC00001*MD covers the municipal WWTP
# expansion on Raccoon Creek. No industrial customer is inferred from that permit.
_COLOGIX_LOAD = ceiling_screen(50 + 21, pue_ceiling=1.5)
_JOHNSTOWN = SiteProfile(
    slug="johnstown",
    # The city's issued permit is filed with the New Albany regional records.
    corpus_relpaths=("oepa/new-albany/4PC00001.npdes.yaml",),
    county_name="Licking County, OH",
    basin="muskingum",
    nwis_sites=["TODO"],
    nasa_power_lat=40.1491,
    nasa_power_lon=-82.6869,
    rsei_fips="39089",
    econ_fips="39089",
    eia861_utility_number=14006,
    eia_state="OH",
    parcels_url="TODO",
    zoning_url="TODO",
    floodzone_url="TODO",
    gnis_default_state="OH",
    hydro_utm_epsg=32617,
    lsc_default_ga="136",
    gis_parcel=None,
    gis_zoning=None,
    gis_flood=None,
    design_lat=40.1491,
    design_lon=-82.6869,
    corridor_name="Raccoon Creek (Johnstown)",
    dominant_hsg="TODO",
    hsg_citation="TODO",
    pre_cover="TODO",
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},
    parcels_relpath="reference/johnstown/parcel-assemblage.geojson",
    footprint_relpath="extracted/johnstown/bosc-site-footprint.yaml",
    climatology_relpath="reference/hydrology/johnstown/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/johnstown/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/johnstown/baseline.yaml",
    rsei_relpath="reference/rsei/johnstown/inventory.yaml",
    consumer_energy_relpath="reference/eia/johnstown/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/johnstown/demand-pressure.yaml",
    grid_relpath="reference/eia/johnstown/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),
    plant_receiving={},
    abstraction_gage="TODO",
    supply_gage_primary="TODO",
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,
    passby_secondary_cfs=0.0,
    facilities=(
        _treatment_works(
            "City of Johnstown WWTP",
            "City of Johnstown",
            "4PC00001*MD",
            "OH0020508",
            "oepa/new-albany/4PC00001.npdes.yaml",
            tax_ids=("053-177548-00.000",),
        ),
        SiteFacility(
            name="Cologix Johnstown (COL7 and COL8)",
            hb176=HB176Assessment(
                as_of="2027-01-02",
                incentive=(
                    "The June 1, 2026 state tax award covers Johnstown and Orange Township. It "
                    "does not establish a local property exemption for either Johnstown building."
                ),
                outstanding=(
                    "Look for local authorizations at both Duncan Plains addresses. Confirm "
                    "whether the reported 50 MW and 21 MW capacities measure the same thing and "
                    "how the agreement groups the buildings."
                ),
                geography=(
                    "Check 12017 and 11719 Duncan Plains Road in Licking County. Keep Delaware "
                    "County's Orange Township outside this calculation unless a qualifying site "
                    "actually crosses the boundary."
                ),
                environment=(
                    "Cologix describes recirculation and dry coolers. Separate the buildings' "
                    "fill, makeup and sewer allocation from capacity reserved for other "
                    "customers."
                ),
                analysis_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/research/ohio-hb176-2027-01-02/findings.md#cologix-johnstown"
                ),
                records_url=(
                    "https://github.com/watermark-directory/the-watermark-directory/blob/"
                    "main/data/extracted/johnstown/data-centers.md"
                ),
            ),
            key="cologix-johnstown",
            status=FacilityLifecycle.CONSTRUCTION,
            operator="Cologix",
            operator_citation=(
                "[reference] Cologix Johnstown project update, November 13, 2026. Two buildings "
                "under construction on Duncan Plains Road. See data/extracted/johnstown/data-centers.md."
            ),
            it_load_mw=_COLOGIX_LOAD.central,
            it_load_low_mw=_COLOGIX_LOAD.low,
            it_load_high_mw=_COLOGIX_LOAD.high,
            it_load_source=ItLoadGrounding.REFERENCE,
            it_load_citation=(
                "[inference] Cologix lists 50 MW at COL7 and 21 MW at COL8 "
                "(cologix.com/data-centers/columbus/col7/ and /col8/). Assumes both "
                "site ratings are additive at buildout. The operator does not separate "
                "overhead. The 105.21 MW draft backup fleet covers COL7 only. "
                f"{_COLOGIX_LOAD.citation}"
            ),
            cooling_model=CoolingModelType.CLOSED_LOOP_DRY,
            cooling_model_source="reference",
            cooling_model_citation=(
                "[reference] Cologix Johnstown project update, November 13, 2026, describes "
                "recirculation with dry coolers. Cologix lists site capacities of 50 MW at COL7 "
                "and 21 MW at COL8 without identifying the IT share. See cologix.com/data-centers/columbus/."
            ),
        ),
    ),
    serving_utility_territory_check=(
        "PUCO certified territory 54 at the Johnstown Census point only "
        "(2026-12-31). Individual customer service remains open"
    ),
    serving_utility_citation=(
        "[reference] PUCO Electric_Certified_Territory MapServer layer 2 at the city centroid "
        "(2026-12-30), boundary 54, company 23, aepohio.com. Ohio Power Co, EIA-861 "
        "utility 14006. Service to individual customers remains [open]."
    ),
    lmp_usd_mwh=0.0,
    lmp_citation="[open] PJM pricing point pending service records",
)


# City of Oregon, GNIS 1086529. Ohio EPA 2PD00035 identifies Maumee Bay.
_OREGON = SiteProfile(  # type: ignore[call-arg]  # _fill_from_yaml supplies required county_name.
    slug="oregon",
    basin="maumee",
    nwis_sites=["TODO"],
    nasa_power_lat=41.6530317,
    nasa_power_lon=-83.4319744,
    rsei_fips="39095",
    econ_fips="39095",
    eia861_utility_number=18997,
    # EIA-861 Sales_Ult_Cust_2024, utility 18997 (OH), bundled sales, BA Code.
    ba_code="PJM",
    rto_name="PJM Interconnection",
    eia_state="OH",
    parcels_url=LUCAS_AREIS_PARCEL_SCHEMA.meta.source_url,
    zoning_url=LUCAS_ZONING_SCHEMA.meta.source_url,
    floodzone_url=NATIONAL_NFHL_FLOOD_SCHEMA.meta.source_url,
    gnis_default_state="OH",
    hydro_utm_epsg=32617,
    lsc_default_ga="136",
    gis_parcel=LUCAS_AREIS_PARCEL_SCHEMA.model_copy(update={"reference_dir": "oregon-gis"}),
    gis_zoning=LUCAS_ZONING_SCHEMA.model_copy(update={"reference_dir": "oregon-gis"}),
    gis_flood=NATIONAL_NFHL_FLOOD_SCHEMA.model_copy(update={"reference_dir": "oregon-gis"}),
    design_lat=41.6530317,
    design_lon=-83.4319744,
    corridor_name="Maumee Bay (Oregon)",
    dominant_hsg="D",
    hsg_citation=(
        "[inference] NRCS Soil Survey of Lucas County, poorly drained lake-plain clays. "
        "Regional assumption pending a site-specific soil survey."
    ),
    pre_cover="TODO",
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},
    parcels_relpath="reference/oregon/parcel-assemblage.geojson",
    footprint_relpath="extracted/oregon/bosc-site-footprint.yaml",
    climatology_relpath="reference/hydrology/oregon/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/oregon/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/oregon/baseline.yaml",
    rsei_relpath="reference/rsei/oregon/inventory.yaml",
    consumer_energy_relpath="reference/eia/oregon/consumer-energy.yaml",
    demand_pressure_relpath=None,
    grid_relpath="reference/eia/oregon/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),
    plant_receiving={},
    abstraction_gage="TODO",
    supply_gage_primary="TODO",
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,
    passby_secondary_cfs=0.0,
    serving_utility_citation=(
        "[reference] EIA-861 service territory, Lucas County, The Toledo Edison Co 18997. "
        "Area reference only. No project service agreement inferred."
    ),
    lmp_usd_mwh=45.84,
    lmp_citation="PJM Data Miner 2 ATSI zone 2025 day-ahead annual mean, 8760 hours (#387).",
    lmp_pnode_id=116013753,
    lmp_pnode_name="ATSI",
    # The city's works are independent of the withdrawn Vantage proposal.
    # AREIS lists two IDs for the same polygon at the former municipal address.
    facilities=(
        _treatment_works(
            "Oregon Wastewater Treatment Plant",
            "City of Oregon",
            "2PD00035*QD",
            "OH0052914",
            "oregon/treatment-works.yaml",
            tax_ids=("4400434", "4400436"),
        ),
    ),
)


# Lebanon (#2596). Census 2024 place 3942364, USGS WBD 050902020803.
# Ohio EPA 1PC00003*JD names Turtle Creek and the Little Miami for the regional
# plant. The state exemption does not establish CIN5 or CIN7 utility connections.
_LEBANON = SiteProfile(  # type: ignore[call-arg]  # _fill_from_yaml supplies required county_name.
    slug="lebanon",
    basin="little-miami",
    nwis_sites=["TODO"],
    nasa_power_lat=39.4242,
    nasa_power_lon=-84.2180,
    rsei_fips="39165",
    econ_fips="39165",
    eia861_utility_number=10830,
    # EIA-861 Sales_Ult_Cust_2024, utility 10830 (OH), bundled sales, BA Code.
    ba_code="PJM",
    rto_name="PJM Interconnection",
    eia_state="OH",
    parcels_url=WARREN_PARCEL_SCHEMA.meta.source_url,
    zoning_url="TODO",
    floodzone_url="TODO",
    gnis_default_state="OH",
    hydro_utm_epsg=32616,
    lsc_default_ga="136",
    gis_parcel=WARREN_PARCEL_SCHEMA,
    gis_zoning=None,
    gis_flood=None,
    design_lat=39.4242,
    design_lon=-84.2180,
    corridor_name="Turtle Creek (Lebanon)",
    dominant_hsg="C",
    hsg_citation=(
        "[reference] USDA NRCS SSURGO via SDA, 2026-12-30, 6x6 grid over Warren County "
        "parcel 1202100015. Of 24 interior points, 17 rated (15 C, 1 B, 1 C/D) and "
        "7 unrated. See data/reference/lebanon/README.md (#2596)."
    ),
    pre_cover="TODO",
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},
    parcels_relpath="reference/lebanon/parcel-assemblage.geojson",
    footprint_relpath="extracted/lebanon/bosc-site-footprint.yaml",
    climatology_relpath="reference/hydrology/lebanon/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/lebanon/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/lebanon/baseline.yaml",
    rsei_relpath="reference/rsei/lebanon/inventory.yaml",
    consumer_energy_relpath="reference/eia/lebanon/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/lebanon/demand-pressure.yaml",
    grid_relpath="reference/eia/lebanon/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),
    plant_receiving={},
    abstraction_gage="TODO",
    supply_gage_primary="TODO",
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,
    passby_secondary_cfs=0.0,
    facilities=(
        _treatment_works(
            "City of Lebanon Regional WWTP",
            "City of Lebanon",
            "1PC00003*JD",
            "OH0021059",
            "lebanon/treatment-works.yaml",
            tax_ids=("1207200012", "1207400009"),
            parcels="reference/lebanon/treatment-parcels.geojson",
        ),
    ),
    serving_utility_citation=(
        "[reference] EIA-861 Utility_Data_2024, City of Lebanon - (OH), municipal "
        "utility 10830. Sales_Ult_Cust_2024 lists PJM. Campus service remains [open]."
    ),
    lmp_usd_mwh=0.0,
    lmp_citation="[open] PJM pricing point pending service records",
)


# Cincinnati (#2597). Census 2024 place 3915000, USGS WBD 050902030105.
_CINCINNATI = SiteProfile(  # type: ignore[call-arg]  # _fill_from_yaml supplies required county_name.
    slug="cincinnati",
    basin="middle-ohio-laughery",
    nwis_sites=["TODO"],
    nasa_power_lat=39.1402,
    nasa_power_lon=-84.5058,
    rsei_fips="39061",
    econ_fips="39061",
    eia861_utility_number=3542,
    eia_state="OH",
    parcels_url="TODO",
    zoning_url="TODO",
    floodzone_url="TODO",
    gnis_default_state="OH",
    hydro_utm_epsg=32616,
    lsc_default_ga="136",
    gis_parcel=None,
    gis_zoning=None,
    gis_flood=None,
    design_lat=39.1402,
    design_lon=-84.5058,
    corridor_name="Mill Creek (Cincinnati)",
    dominant_hsg="TODO",
    hsg_citation="TODO",
    pre_cover="TODO",
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},
    parcels_relpath="reference/cincinnati/parcel-assemblage.geojson",
    footprint_relpath="extracted/cincinnati/bosc-site-footprint.yaml",
    climatology_relpath="reference/hydrology/cincinnati/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/cincinnati/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/cincinnati/baseline.yaml",
    rsei_relpath="reference/rsei/cincinnati/inventory.yaml",
    consumer_energy_relpath="reference/eia/cincinnati/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/cincinnati/demand-pressure.yaml",
    grid_relpath="reference/eia/cincinnati/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),
    plant_receiving={},
    abstraction_gage="TODO",
    supply_gage_primary="TODO",
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,
    passby_secondary_cfs=0.0,
    facilities=(
        _treatment_works(
            "Mill Creek Wastewater Treatment Plant",
            "Hamilton County Board of County Commissioners",
            "1PM00001*QD",
            "OH0025461",
            "cincinnati/treatment-works.yaml",
            tax_ids=("1480010000190",),
        ),
    ),
    serving_utility_citation=(
        "[reference] PUCO Electric_Certified_Territory MapServer layer 2 at the city centroid "
        "(2026-12-30), boundary 94, company 5, duke-energy.com. Duke Energy Ohio, EIA-861 "
        "utility 3542. Individual customer service remains [open]."
    ),
    lmp_usd_mwh=0.0,
    lmp_citation="[open] PJM pricing point pending service records",
    serving_utility_territory_check=(
        "PUCO certified territory 94 at the Cincinnati city point only (2026-12-30). "
        "Service to CIN2 remains open"
    ),
)


# Jeffersonville (#2620). Census 2024 place 3938920 in Paint Creek (05060003),
# Scioto subregion 0506. Ohio EPA 4DP00034 links L-H Battery to the district,
# whose discharge enters Rattlesnake Creek away from the village point.
_JEFFERSONVILLE = SiteProfile(
    slug="jeffersonville",
    basin="scioto",
    nwis_sites=["TODO"],
    nasa_power_lat=39.6534,
    nasa_power_lon=-83.5516,
    rsei_fips="39047",
    econ_fips="39047",
    eia861_utility_number=4922,
    eia_state="OH",
    parcels_url="TODO",
    zoning_url="TODO",
    floodzone_url="TODO",
    gnis_default_state="OH",
    hydro_utm_epsg=32617,
    lsc_default_ga="136",
    gis_parcel=None,
    gis_zoning=None,
    gis_flood=None,
    design_lat=39.6534,
    design_lon=-83.5516,
    corridor_name="Sugar Creek (Jeffersonville)",
    dominant_hsg="TODO",
    hsg_citation="TODO",
    pre_cover="TODO",
    post_cover="TODO",
    developed_pervious_cover="TODO",
    noaa_fallback_24h_depth_in={},
    parcels_relpath="reference/jeffersonville/parcel-assemblage.geojson",
    footprint_relpath="extracted/jeffersonville/bosc-site-footprint.yaml",
    climatology_relpath="reference/hydrology/jeffersonville/nasa-power-climatology.yaml",
    corridor_ddf_relpath="reference/hydrology/jeffersonville/atlas14-corridor-ddf.yaml",
    baseline_relpath="reference/economics/jeffersonville/baseline.yaml",
    rsei_relpath="reference/rsei/jeffersonville/inventory.yaml",
    consumer_energy_relpath="reference/eia/jeffersonville/consumer-energy.yaml",
    demand_pressure_relpath="reference/eia/jeffersonville/demand-pressure.yaml",
    grid_relpath="reference/eia/jeffersonville/grid-profile.yaml",
    toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),
    plant_receiving={},
    abstraction_gage="TODO",
    supply_gage_primary="TODO",
    supply_gage_secondary="TODO",
    passby_primary_cfs=0.0,
    passby_secondary_cfs=0.0,
    facilities=(
        SiteFacility(
            key="lh-battery",
            map_boundary=FacilityBoundary(
                basis="tax_map",
                identifiers=("06001600001700",),
                citation=(
                    "[reference] Fayette County GIS. The 1 Innovation Way NW address point falls on "
                    "the Honda tax lot listed at 10601 State Route 729."
                ),
            ),
            name="L-H Battery Company",
            kind=FacilityKind.BATTERY_MANUFACTURER,
            # Production was underway while construction continued (inspection p. 1).
            status=FacilityLifecycle.LIVE,
            operator="L-H Battery Company",
            operator_citation=(
                "[verified] Ohio EPA inspected L-H Battery Company on August 26, 2026. "
                "The plant was producing cells for energy storage while construction continued. "
                "PDF pp. 1 and 6, data/extracted/oepa/jeffersonville/edoc-4345789.inspection.yaml"
            ),
            cooling_model=CoolingModelType.OFF,
            cooling_model_source="assumption",
            cooling_model_citation="[assumption] IT load cannot estimate water demand for battery manufacturing.",
            battery=BatteryManufacturer(
                classification="battery manufacturer",
                classification_citation="[verified] Ohio EPA industrial user checklist, item 10, PDF p. 6.",
                record_relpath="oepa/jeffersonville/edoc-4345789.inspection.yaml",
                record_citation="[verified] Ohio EPA industrial user inspection dated November 13, 2026, PDF pp. 1-2 and 6.",
                indirect_discharge=IndirectDischarge(
                    permit="4DP00034*AP",
                    receiving_plant="Rattlesnake Sewer District No. 1 Wastewater Treatment Plant",
                    receiving_plant_permit="4PH00007",
                    citation=(
                        "[verified] Ohio EPA identifies the industrial user on page 1 and "
                        "the receiving plant in finding 3 on page 2. "
                        "data/extracted/oepa/jeffersonville/edoc-4345789.inspection.yaml"
                    ),
                ),
            ),
        ),
    ),
    serving_utility_territory_check=(
        "PUCO certified territory 88 at the Jeffersonville Census point only "
        "(2026-12-31). Individual customer service remains open"
    ),
    serving_utility_citation=(
        "[reference] PUCO Electric_Certified_Territory MapServer layer 2 at the village "
        "point (39.6534, -83.5516), 2026-12-31: boundary 88, company 9, AES Ohio "
        "(Dayton Power & Light, EIA-861 #4922). Service to the battery plant remains [open]."
    ),
    lmp_usd_mwh=0.0,
    lmp_citation="[open] Pricing point for the battery plant remains unverified",
    county_name="Fayette County, OH",
)


# These four municipal points have verified streamflow stations and electric territories.
# Their permits, Census IDs and gage limitations are recorded in data/reference/<slug>/.
def _ohio_city_backdrop(
    *,
    slug: str,
    basin: str,
    county: str,
    fips: str,
    lat: float,
    lon: float,
    corridor: str,
    stations: list[str],
    territory: int,
    works: SiteFacility | None = None,
) -> SiteProfile:
    return SiteProfile(
        slug=slug,
        basin=basin,
        nwis_sites=stations,
        nasa_power_lat=lat,
        nasa_power_lon=lon,
        design_lat=lat,
        design_lon=lon,
        county_name=county,
        rsei_fips=fips,
        econ_fips=fips,
        hydro_utm_epsg=32617,
        corridor_name=corridor,
        eia861_utility_number=14006,
        serving_utility_territory_check=(
            f"PUCO certified territory {territory} at the {slug.title()} Census point only "
            "(2026-12-31). Individual customer service remains open"
        ),
        serving_utility_citation=(
            f"[reference] PUCO Electric_Certified_Territory MapServer layer 2 at "
            f"({lat}, {lon}), 2026-12-31, boundary {territory}, company 23, AEP Ohio. "
            "Ohio Power Co, EIA-861 utility 14006."
        ),
        lmp_usd_mwh=0.0,
        lmp_citation="[open] PJM pricing point pending service records",
        parcels_url="TODO",
        zoning_url="TODO",
        floodzone_url="TODO",
        gis_parcel=None,
        gis_zoning=None,
        gis_flood=None,
        dominant_hsg="TODO",
        hsg_citation="TODO",
        pre_cover="TODO",
        post_cover="TODO",
        developed_pervious_cover="TODO",
        noaa_fallback_24h_depth_in={},
        parcels_relpath=f"reference/{slug}/parcel-assemblage.geojson"
        if works
        else f"reference/{slug}/bosc-parcels.geojson",
        footprint_relpath=f"extracted/{slug}/bosc-site-footprint.yaml",
        climatology_relpath=f"reference/hydrology/{slug}/nasa-power-climatology.yaml",
        corridor_ddf_relpath=f"reference/hydrology/{slug}/atlas14-corridor-ddf.yaml",
        baseline_relpath=f"reference/economics/{slug}/baseline.yaml",
        rsei_relpath=f"reference/rsei/{slug}/inventory.yaml",
        consumer_energy_relpath=f"reference/eia/{slug}/consumer-energy.yaml",
        grid_relpath=f"reference/eia/{slug}/grid-profile.yaml",
        toxic_corridor_bbox=(0.0, 0.0, 0.0, 0.0),
        plant_receiving={},
        # Streamflow context alone cannot identify an intake or a refill agreement.
        abstraction_gage="TODO",
        supply_gage_primary="TODO",
        supply_gage_secondary="TODO",
        passby_primary_cfs=0.0,
        passby_secondary_cfs=0.0,
        facilities=(works,) if works else (),
    )


# #1288 · Ohio EPA 2PD00021 · Census place 3910030 · USGS WBD HUC-8 04100011
_BUCYRUS = _ohio_city_backdrop(
    slug="bucyrus",
    county="Crawford County, OH",
    basin="sandusky",
    fips="39033",
    lat=40.8051,
    lon=-82.9716,
    corridor="Sandusky River (Bucyrus)",
    stations=["04196000"],
    territory=404,
    works=_treatment_works(
        "City of Bucyrus WWTP",
        "City of Bucyrus",
        "2PD00021*OD",
        "OH0052922",
        "bucyrus/treatment-works.yaml",
        tax_ids=(
            "080050014000",
            "080050015000",
            "080050016000",
            "080050017000",
            "080050050000",
            "080016197002",
        ),
    ),
)

# #1295 · Ohio EPA 0PD00009 · Census place 3944632 · USGS WBD HUC-8 05030204
_LOGAN = _ohio_city_backdrop(
    slug="logan",
    county="Hocking County, OH",
    basin="hocking",
    fips="39073",
    lat=39.5384,
    lon=-82.4064,
    corridor="Hocking River (Logan)",
    stations=["03157500"],
    territory=372,
    works=_treatment_works(
        "City of Logan Wastewater Treatment Plant",
        "City of Logan",
        "0PD00009*OD",
        "OH0023388",
        "logan/treatment-works.yaml",
        tax_ids=("040002556000",),
    ),
)

# #1284 · Ohio EPA 4PE00001 · Census place 3954040 · USGS WBD HUC-8 05040006
_NEWARK = _ohio_city_backdrop(
    slug="newark",
    county="Licking County, OH",
    basin="muskingum",
    fips="39089",
    lat=40.0715,
    lon=-82.4242,
    corridor="Licking River (Newark)",
    stations=["03146500"],
    territory=372,
    works=_treatment_works(
        "City of Newark Wastewater Treatment Plant",
        "City of Newark",
        "4PE00001*PD",
        "OH0026671",
        "newark/treatment-works.yaml",
        tax_ids=("055-158602-00.000",),
    ),
)

# #1285 · Ohio EPA 0PE00000 · Census place 3988084 · USGS WBD HUC-8 05040004
_ZANESVILLE = _ohio_city_backdrop(
    slug="zanesville",
    county="Muskingum County, OH",
    basin="muskingum",
    fips="39119",
    lat=39.956,
    lon=-82.0135,
    corridor="Muskingum River (Zanesville)",
    stations=["03144500", "03150000"],
    territory=372,
    works=_treatment_works(
        "Zanesville wastewater treatment works",
        "City of Zanesville",
        "0PE00000*UD",
        "OH0028240",
        "zanesville/treatment-works.yaml",
        tax_ids=("81-21-01-05-000",),
    ),
)

SITES: dict[str, SiteProfile] = {
    _LIMA.slug: _LIMA,
    _FINDLAY.slug: _FINDLAY,
    _FORT_WAYNE.slug: _FORT_WAYNE,
    _VAN_WERT.slug: _VAN_WERT,
    _TOLEDO.slug: _TOLEDO,
    _OREGON.slug: _OREGON,
    _DEFIANCE.slug: _DEFIANCE,
    _BRYAN.slug: _BRYAN,
    _OTTAWA.slug: _OTTAWA,
    _URBANA.slug: _URBANA,
    _SPRINGFIELD.slug: _SPRINGFIELD,
    _XENIA.slug: _XENIA,
    _WPAFB.slug: _WPAFB,
    _HAMILTON_MIDDLETOWN.slug: _HAMILTON_MIDDLETOWN,
    _TROY_PIQUA.slug: _TROY_PIQUA,
    _SIDNEY.slug: _SIDNEY,
    _GREENVILLE.slug: _GREENVILLE,
    _WILMINGTON.slug: _WILMINGTON,
    _NEW_ALBANY.slug: _NEW_ALBANY,
    _COLUMBUS.slug: _COLUMBUS,
    _COSHOCTON.slug: _COSHOCTON,
    _PIKETON.slug: _PIKETON,
    _SANDUSKY.slug: _SANDUSKY,
    _WEST_UNION.slug: _WEST_UNION,
    _MANSFIELD.slug: _MANSFIELD,
    _BOWLING_GREEN.slug: _BOWLING_GREEN,
    _PORTSMOUTH.slug: _PORTSMOUTH,
    _WAPAKONETA.slug: _WAPAKONETA,
    _CLEVELAND.slug: _CLEVELAND,
    _AKRON.slug: _AKRON,
    _LORDSTOWN.slug: _LORDSTOWN,
    _YOUNGSTOWN.slug: _YOUNGSTOWN,
    _LANCASTER.slug: _LANCASTER,
    _ATHENS.slug: _ATHENS,
    _FREMONT.slug: _FREMONT,
    _TIFFIN.slug: _TIFFIN,
    _ASHVILLE.slug: _ASHVILLE,
    _CANTON.slug: _CANTON,
    _SHALERSVILLE.slug: _SHALERSVILLE,
    _FORT_RECOVERY.slug: _FORT_RECOVERY,
    _VIOLET_TOWNSHIP.slug: _VIOLET_TOWNSHIP,
    _CHILLICOTHE.slug: _CHILLICOTHE,
    _BUCYRUS.slug: _BUCYRUS,
    _LOGAN.slug: _LOGAN,
    _NEWARK.slug: _NEWARK,
    _ZANESVILLE.slug: _ZANESVILLE,
    _JOHNSTOWN.slug: _JOHNSTOWN,
    _LEBANON.slug: _LEBANON,
    _CINCINNATI.slug: _CINCINNATI,
    _JEFFERSONVILLE.slug: _JEFFERSONVILLE,
}

# The per-site output relpaths `watermark onboard` writes. Each must be unique to its site so
# onboarding never overwrites another site's committed data — a profile that copies Lima
# without slug-scoping these would otherwise clobber Lima's files (#326 hardening).
PER_SITE_OUTPUT_FIELDS: tuple[str, ...] = (
    "climatology_relpath",
    "corridor_ddf_relpath",
    "baseline_relpath",
    "rsei_relpath",
    "enclave_rsei_relpath",
    "consumer_energy_relpath",
    "demand_pressure_relpath",
    "grid_relpath",
    "federal_land_relpath",
)
