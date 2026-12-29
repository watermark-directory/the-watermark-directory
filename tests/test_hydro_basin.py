"""Basin-wide low-flow assimilative screen over the ECHO Maumee POTW inventory.

Hermetic: the screen reads only committed reference data (the cited + derived 7Q10
tables and the ECHO POTW inventory) — no network.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from watermark.config import Settings
from watermark.hydrology import basin
from watermark.hydrology.connectors._cache import HydroOfflineError
from watermark.sites import active_profile
from watermark.yamlio import safe_load

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def data_settings() -> Settings:
    return Settings(data_dir=REPO_ROOT / "data")


def test_derived_low_flows_loaded(data_settings: Settings) -> None:
    derived = basin.load_derived_low_flows(settings=data_settings)
    maumee = derived[basin._norm("maumee river")]
    assert maumee.source == "derived"
    assert maumee.unit == "cfs"
    assert maumee.value == pytest.approx(114.15, abs=0.5)  # USGS 04193500 LP3 7Q10
    # Every St. Joseph surface form resolves to the same derived value.
    sj = {basin._norm(a) for a in ("st joseph river", "st joseph r", "st. joseph river")}
    assert sj <= set(derived)
    assert len({derived[k].value for k in sj}) == 1


def test_basin_screen_coverage(data_settings: Settings) -> None:
    screen = basin.check_basin_assimilative(settings=data_settings)
    c = screen.coverage
    # 130 since the #1698 whole-basin refresh: ECHO added Toledo Bay View Park WWTP
    # (OH0027740) to the Lower Maumee POTW set.
    assert c.total == 130
    # 9 since #1536: the Lima WWTP (OH0026069) now carries a document-cited receiving
    # water (Ottawa River, from permit 2PE00000), so it moves out of no_receiving_water
    # and screens (28.62 cfs into the Ottawa's 0.2 cfs 7Q10 — a fresh violation). The
    # curated receiving-water overlay re-applies that correction (and Van Wert's) on every
    # pull, so a refresh can no longer silently drop either back to no_receiving_water.
    # 10 since #1460 (closing #352): the Findlay WPCC (OH0025135, the Blanchard's 15 MGD
    # anchor POTW) gains its own overlay correction from NPDES fact sheet 2PD00008, so it
    # too leaves no_receiving_water and screens — a fourth violation.
    # 11 since #408: Bryan WWTP (OH0020532) screens on its fact sheet's Prairie Creek 7Q10
    # (0.17 cfs, permit-bound), leaving no_7q10 — a fifth violation (0.035:1).
    assert c.screened == len(screen.checks) == 11
    # Honest coverage: most of the basin is unscreenable, surfaced explicitly. 77 after the
    # #1698 refresh — ECHO dropped the receiving water it used to carry for Harrison Lake
    # State Park (re-keyed to a general permit) and Miller City HS, and the new Toledo row
    # has none; 76 after the Findlay correction moved one row out of the bucket. 80 at the
    # 2026-12-11 refresh (#2070): ECHO itself now returns no receiving water for Pettisville,
    # Harrod, Oakwood, Grand Rapids and the Kunkle maintenance building, net of Toledo Bay View
    # regaining Maumee River once the dedup stopped keeping ECHO's first row (#2243).
    assert c.no_receiving_water == 80
    assert c.screened + c.no_receiving_water + c.no_7q10 + c.no_design_flow == c.total
    # The cited Lima-loop violation (American Bath -> Pike Run) is still caught.
    cited = [ch for ch in screen.checks if ch.design_low_flow.source == "document"]
    assert any("PIKE RUN" in ch.receiving_water.upper() for ch in cited)
    assert c.violations >= 1
    # Mainstem dischargers screen via derived 7Q10 (e.g. Decatur -> St. Marys); Defiance left
    # this set for its permit-bound value in #2371.
    derived = [ch for ch in screen.checks if ch.design_low_flow.source == "derived"]
    assert len(derived) >= 5
    assert all(ch.discharge.source == "reference" for ch in screen.checks)


def test_great_miami_mainstems_derived(data_settings: Settings) -> None:
    # The Great Miami basin's mainstem 7Q10s share the one derived table, keyed by name.
    derived = basin.load_derived_low_flows(settings=data_settings)
    mad = derived[basin._norm("mad river")]
    assert mad.source == "derived"
    assert mad.value == pytest.approx(166.55, abs=0.5)  # USGS 03269500 (Springfield reach) LP3 7Q10
    gm = derived[basin._norm("great miami river")]
    assert gm.value == pytest.approx(407.67, abs=0.5)  # USGS 03274000 (Hamilton, mouth-ward)


def test_scioto_mainstems_derived(data_settings: Settings) -> None:
    # The Scioto basin's mainstem 7Q10s share the one derived table, keyed by name.
    derived = basin.load_derived_low_flows(settings=data_settings)
    scioto = derived[basin._norm("scioto river")]
    assert scioto.source == "derived"
    assert scioto.value == pytest.approx(
        515.73, abs=1.0
    )  # USGS 03234500 (Higby, mouth-ward) LP3 7Q10
    bw = derived[basin._norm("big walnut creek")]
    assert bw.value == pytest.approx(
        35.43, abs=0.5
    )  # USGS 03229500 (Rees) — the New Albany receiving water
    assert derived[basin._norm("olentangy river")].value == pytest.approx(13.53, abs=0.5)


def test_basin_screen_follows_active_basin(data_settings: Settings) -> None:
    # A Great Miami site screens the Great Miami inventory, never the Maumee one.
    springfield = Settings(data_dir=REPO_ROOT / "data", site="springfield")
    screen = basin.check_basin_assimilative(settings=springfield)
    c = screen.coverage
    assert c.total == 81  # the committed great-miami POTW inventory
    # 17 since #1120: the Hamilton WRF (OH0025445, 32 MGD) reads "GREAT MIAMI RIVER, TWO MILE
    # CREEK" in ECHO — two different waters, and nothing in ECHO says which carries the design
    # flow — so `_match_low_flow` refuses it instead of crediting the larger of the two.
    # 19 since #464: the Dayton WRF (OH0024881) and Tri-Cities North (OH0049646) take "Great Miami
    # River" from their own permits through the great-miami curation overlay (ECHO: null).
    assert c.screened == len(screen.checks) == 19
    assert c.screened + c.no_receiving_water + c.no_7q10 + c.no_design_flow == c.total
    # Screened denominators are Great Miami basin streams only — no Maumee stream leaks in.
    # Greenville Creek + Stillwater River added when Darke County gages (03264000/03265000)
    # were registered in _MAINSTEM_GAGES (#512). Loramie Creek added for Sidney onboarding
    # (#508), enabling Botkins WWTP (OH0022217) to be screened against the Lockington gage.
    # (Normalize whitespace: ECHO uses "Mad  River".)
    waters = {" ".join(ch.receiving_water.upper().split()) for ch in screen.checks}
    assert waters <= {
        "MAD RIVER",
        "GREAT MIAMI RIVER",
        "GREENVILLE CREEK",
        "STILLWATER RIVER",
        "LORAMIE CREEK",
    }
    # Every denominator is the derived at-gage screening proxy EXCEPT the Sidney WWTP, which is
    # the basin's one permit-scoped cited value (#1992). Before it was bound, this line read
    # `all(... == "derived")` — which recorded that no cited Great Miami value existed, not that
    # none should. Sidney's outfall now resolves through `permits:` to Ohio EPA's own figure.
    by_source = {ch.discharger: ch.design_low_flow.source for ch in screen.checks}
    assert by_source["SIDNEY WWTP"] == "document"
    assert all(src == "derived" for name, src in by_source.items() if name != "SIDNEY WWTP")
    # And the cited value is the one the regulator computed AT that outfall — 24.0 cfs (fact
    # sheet 1PD00009, Table 14) against the 10.83 cfs design flow — not the 407.67 cfs derived
    # Hamilton mainstem proxy, which would have overstated available dilution by 17x and read
    # `ok` instead of `tight`. This is the #1458 failure mode; assert the band, not just the source.
    sidney = next(ch for ch in screen.checks if ch.discharger == "SIDNEY WWTP")
    assert sidney.design_low_flow.value == pytest.approx(24.0)
    assert sidney.dilution_ratio == pytest.approx(2.216, abs=0.01)
    assert sidney.flag == "tight"
    # The bare river name still belongs to the derived proxy — a permit-scoped value must never
    # leak into the name-keyed lookup every OTHER discharger on this river reads.
    assert basin.build_low_flow_lookup(settings=springfield)[
        basin._norm("great miami river")
    ].value == pytest.approx(407.67)
    # The City of Springfield WWTP is in the inventory but ECHO has no receiving water for it,
    # so it is reported unscreened (omit, don't guess) — not silently dropped.
    assert c.no_receiving_water >= 1


def test_headwaters_confluence_derived(data_settings: Settings) -> None:
    # The synthesized Maumee-at-Fort-Wayne 7Q10 (#358) = St. Joseph-near-FW + St. Marys-near-FW.
    derived = basin.load_derived_low_flows(settings=data_settings)
    hw = derived[basin._norm("maumee river at fort wayne")]
    assert hw.source == "derived"
    assert hw.confidence == "low"  # sum-of-tributaries is a conservative inference
    assert hw.value == pytest.approx(69.71, abs=0.5)  # 04180500 (54.06) + 04182000 (15.65)
    # All point-specific aliases resolve to the same value...
    for alias in (
        "maumee river at fort wayne",
        "maumee river (fort wayne headwaters)",
        "maumee river headwaters",
    ):
        assert derived[basin._norm(alias)].value == pytest.approx(69.71, abs=0.5)
    # ...and the bare "maumee river" is UNCHANGED — still the lower-basin Waterville proxy,
    # not shadowed by the Fort Wayne headwaters value.
    assert derived[basin._norm("maumee river")].value == pytest.approx(114.15, abs=0.5)


def test_fort_wayne_wwtp_unscreened_by_discipline(data_settings: Settings) -> None:
    # The Fort Wayne WWTP discharges to "Baldwin Ditch, Maumee R …" — an ungaged ditch AND a
    # gaged mainstem, with nothing in ECHO saying which carries the 74 MGD. It is correctly left
    # unscreened (omit, don't guess): the headwaters 7Q10 is a documented at-mainstem proxy,
    # never auto-credited to a Baldwin Ditch discharger.
    lookup = basin.ScreenLowFlows(by_name=basin.load_derived_low_flows(settings=data_settings))
    fac = {
        "name": "FORT WAYNE WWTP",
        "npdes_id": "IN0032191",
        "receiving_water": "BALDWIN DITCH, MAUMEE R TO ST MARYS RIVER, MAUMEE RIVER",
        "design_flow_mgd": 74.0,
    }
    check, status = basin.screen_facility(fac, lookup)
    assert check is None
    assert status == "no_7q10"


def test_screen_omits_tributary_compounds(data_settings: Settings) -> None:
    # A receiving water naming TWO different waters is refused, whichever order they are in:
    # ECHO's field is a permit-level aggregate over every outfall, so it does not say which
    # water carries the design flow, and crediting the larger would overstate dilution into a
    # false "ok". Reading only the first form made the guard an accident of list order (#1120).
    lookup = basin.load_derived_low_flows(settings=data_settings)
    assert basin._match_low_flow("Baldwin Ditch, Maumee River", lookup) is None
    assert basin._match_low_flow("Maumee River, Baldwin Ditch", lookup) is None
    assert basin._match_low_flow("Maumee River", lookup) is not None
    # One water under two surface forms still matches — but only because BOTH forms are
    # registered aliases of that gage, which is the only reviewed way to say they are one water.
    assert basin._match_low_flow("ST JOSEPH R, ST JOSEPH RIVER", lookup) is not None
    assert basin._match_low_flow("AUGLAIZE RIVER, AUGLAZE RIVER", lookup) is not None
    # An unregistered second form is, by construction, a second water.
    assert basin._match_low_flow("MAUMEE RIVER, MAUMEE RIVER (LOWER)", lookup) is None


def test_west_union_screens_the_ohio_brush_creek_inventory() -> None:
    # #1120: west-union is the first direct-to-Ohio site, screening HUC-8 05090201 — a two-bank
    # Ohio River corridor unit, not a watershed. Pinned because a typo in the basin slug, the
    # HUC-8 or the file_stem does not raise: `_inventory_path` falls back to a conventional name
    # and an absent file screens an empty set, silently reverting this to 0/0.
    west_union = Settings(data_dir=REPO_ROOT / "data", site="west-union")
    screen = basin.check_basin_assimilative(settings=west_union)
    c = screen.coverage
    assert c.total == 23  # the committed ohio-brush-creek POTW inventory
    # 4 since the 2026-12-11 refresh (#2070): ECHO now gives Maysville STP (KY0020257)
    # "LIMESTONE CREEK, OHIO RIVER", two waters, which is refused rather than resolved (#1120).
    assert c.screened == len(screen.checks) == 4
    # 12 / 7 since that refresh: Eastern Regional STP's primary row is now its individual permit
    # KY0105031 (#2243), which names Brush Creek, a water with no 7Q10 here.
    assert c.no_receiving_water == 12  # ECHO carries no CWPStateWaterBodyName
    assert c.no_7q10 == 7
    assert c.no_design_flow == 0
    assert c.screened + c.no_receiving_water + c.no_7q10 + c.no_design_flow == c.total
    # Every screened row is on the Ohio River mainstem itself; no sibling tributary of Ohio
    # Brush Creek borrows a denominator it has no claim to.
    assert {ch.receiving_water.upper() for ch in screen.checks} == {"OHIO RIVER"}
    assert all(ch.flag == "ok" for ch in screen.checks)
    # New Richmond WWTP (OH0021156, 1.1 MGD) reads "OHIO RIVER, TWELVE MILE CREEK" — two waters,
    # so it is refused rather than credited with the Ohio's 9,463 cfs at 5,560:1.
    assert "NEW RICHMOND WWTP" not in {ch.discharger for ch in screen.checks}
    # The West Union WWTP itself is unscreened: ECHO has no receiving water for it.
    assert "WEST UNION WWTP" not in {ch.discharger for ch in screen.checks}


def test_portsmouth_screens_its_own_unit_and_borrows_no_ohio_river_denominator() -> None:
    # #2256: portsmouth drains to HUC-8 05090103 above the Scioto confluence, not to the Scioto.
    # Its unit's frontage runs ACROSS the Greenup Dam gage, so the dam's derived 7Q10 (scoped to
    # ohio-brush-creek) never serves it by name. Only PERMIT-bound values screen here: West
    # Portsmouth on the regulator's Q7,10 of 0.0 cfs for Hygean Run, and the Ohio River plants on
    # the 7Q10 Ohio EPA and Kentucky cite, 10,000 cfs above the dam and 10,600 below (#2369).
    portsmouth = Settings(data_dir=REPO_ROOT / "data", site="portsmouth")
    screen = basin.check_basin_assimilative(settings=portsmouth)
    c = screen.coverage
    assert c.total == 30  # the committed little-scioto-tygarts POTW inventory
    assert c.screened == len(screen.checks) == 11
    assert c.no_7q10 == 18
    assert c.no_receiving_water == 1  # French Landing; Ironton and Lawson Run are curated
    by_plant = {ch.discharger: ch for ch in screen.checks}
    above_dam = {
        "ASHLAND STP",
        "GREENUP COUNTY ENVIRONMENTAL COMMISSION WASTEWATER TREATMENT PLANT",
        "SOUTH POINT WWTP",
        "IRONTON WWTP",
        "GREENUP JOINT SEWER AGENCY",
        "COAL GROVE WWTP",
        "WORTHINGTON WWTP",
    }
    below_dam = {"PORTSMOUTH LAWSON RUN WWTP", "SCIOTOVILLE WWTP", "SOUTH SHORE STP"}
    assert set(by_plant) == above_dam | below_dam | {"WEST PORTSMOUTH WWTP"}
    assert all(ch.design_low_flow.source == "document" for ch in screen.checks)
    assert {by_plant[p].design_low_flow.value for p in above_dam} == {10000.0}
    # Only a plant whose OWN fact sheet states the figure may print it as cited at its outfall.
    own_river_sheet = {
        "IRONTON WWTP",
        "PORTSMOUTH LAWSON RUN WWTP",
        # Kentucky's own fact sheets
        "ASHLAND STP",
        "GREENUP COUNTY ENVIRONMENTAL COMMISSION WASTEWATER TREATMENT PLANT",
        "GREENUP JOINT SEWER AGENCY",
        "WORTHINGTON WWTP",
        "SOUTH SHORE STP",
    }
    own_sheet = own_river_sheet | {"WEST PORTSMOUTH WWTP"}
    assert {p for p, ch in by_plant.items() if "cited AT THIS OUTFALL" in ch.detail} == own_sheet
    assert {p for p, ch in by_plant.items() if "cited for this REACH" in ch.detail} == (
        set(by_plant) - own_sheet
    )
    assert {by_plant[p].design_low_flow.value for p in below_dam} == {10600.0}
    assert all(by_plant[p].flag == "ok" for p in above_dam | below_dam)
    # A plant bound by its position on the reach never reads as its own permit's figure.
    for plant in above_dam | below_dam:
        want = "high" if plant in own_river_sheet else "medium"
        assert by_plant[plant].design_low_flow.confidence == want
    west = by_plant["WEST PORTSMOUTH WWTP"]
    assert west.design_low_flow.value == 0.0
    assert west.flag == "violation"
    # The permit bindings never leak to the river's bare name: New Boston, also on the Ohio but
    # bound to nothing, stays unscreened.
    assert "NEW BOSTON WWTP" not in by_plant
    assert basin._norm("ohio river") not in basin.build_low_flow_lookup(settings=portsmouth)
    assert basin._norm("ohio river") not in basin.load_derived_low_flows(settings=portsmouth)


def test_ohio_river_denominator_is_scoped_to_its_own_basin(data_settings: Settings) -> None:
    # The Greenup Dam gage is conservative only for the HUC-8 whose river frontage lies below
    # it. "OHIO RIVER" is a receiving water in every Ohio tributary basin's inventory, at
    # reaches hundreds of river miles apart, so the entry declares `basins:` and the shared
    # derived table serves it to that basin alone (#1120).
    west_union = Settings(data_dir=REPO_ROOT / "data", site="west-union")
    ohio = basin.load_derived_low_flows(settings=west_union)[basin._norm("ohio river")]
    assert ohio.source == "derived"
    assert ohio.value == pytest.approx(9463.62, abs=1.0)  # USGS 03216600 LP3 7Q10
    # `data_settings` is Lima — a Maumee site, which must not see it at all.
    assert basin._norm("ohio river") not in basin.load_derived_low_flows(settings=data_settings)
    # An unscoped entry is still shared, so the scoping is opt-in, not a per-basin partition.
    assert basin._norm("maumee river") in basin.load_derived_low_flows(settings=data_settings)


def test_gage_note_reaches_the_file_the_screen_reads(data_settings: Settings) -> None:
    # A gage's note states why THIS gage and what the choice costs; the screen reads the derived
    # file, never the curated table, so the note is copied across with the cited blocks (#1120).
    import yaml as _yaml

    path = REPO_ROOT / "data" / "reference" / "hydrology" / "low-flow-7q10.derived.yaml"
    streams = _yaml.safe_load(path.read_text(encoding="utf-8"))["streams"]
    curated = basin.load_mainstem_gages(settings=data_settings)
    for river, spec in curated.items():
        if spec.note is None or river.lower() not in streams:
            continue
        assert streams[river.lower()]["note"] == spec.note
    assert "NAVIGATION-REGULATED" in streams["ohio river"]["note"]
    assert streams["ohio river"]["basins"] == ["ohio-brush-creek"]


def test_gage_schema_rejects_malformed_reference_data() -> None:
    # The curated gage table is schema-validated at load, so a YAML edit that guts a
    # gage/confluence fails fast rather than screening against silently-wrong data.
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        basin.MainstemGage.model_validate({"gage": "04193500", "aliases": []})  # no alias
    with pytest.raises(ValidationError):
        basin.MainstemGage.model_validate({"gaeg": "04193500", "aliases": ["x"]})  # typo key
    with pytest.raises(ValidationError):
        # a confluence reduced to a single tributary is meaningless
        basin.HeadwatersConfluence.model_validate(
            {"components": [{"gage": "04180500", "label": "St. Joseph"}], "aliases": ["x"]}
        )
    with pytest.raises(ValidationError):
        # a top-level table missing the mainstems section is not a silently-empty screen
        basin._GageTable.model_validate({"headwaters_confluences": {}})


def test_gage_table_rejects_empty_sections() -> None:
    # A truncated mainstem-gages.yaml that keeps the keys but empties a section must fail
    # fast, not load into a silently-partial (or empty) basin screen.
    from pydantic import ValidationError

    good_main = {"maumee river": {"gage": "04193500", "aliases": ["maumee river"]}}
    good_conf = {
        "maumee headwaters": {
            "components": [
                {"gage": "04180500", "label": "St. Joseph"},
                {"gage": "04182000", "label": "St. Marys"},
            ],
            "aliases": ["maumee river at fort wayne"],
        }
    }
    # A fully-populated table is accepted (the baseline for the negatives below).
    basin._GageTable.model_validate({"mainstems": good_main, "headwaters_confluences": good_conf})

    with pytest.raises(ValidationError):  # empty mainstems -> useless screen
        basin._GageTable.model_validate({"mainstems": {}, "headwaters_confluences": good_conf})
    with pytest.raises(ValidationError):  # empty confluences
        basin._GageTable.model_validate({"mainstems": good_main, "headwaters_confluences": {}})
    with pytest.raises(ValidationError):  # both empty
        basin._GageTable.model_validate({"mainstems": {}, "headwaters_confluences": {}})


# --- the cited denominator layer (#1458) -----------------------------------------------------
def test_fact_sheet_low_flow_is_permit_scoped_not_river_scoped(data_settings: Settings) -> None:
    """One river, two binding denominators — bound by permit, never by name.

    Ohio EPA computes the design low flow AT THE OUTFALL, so the Blanchard carries 0.21 cfs at
    Findlay's RM 56.42 and 7.78 cfs at Ottawa's RM 22.1. Name-keying cannot hold both (``_normalize``
    strips ``at …`` on purpose), and whichever won would silently become the other plant's
    denominator.
    """
    by_permit = basin.load_permit_low_flows(settings=data_settings)
    assert by_permit["oh0025135"].value == pytest.approx(0.21)
    assert by_permit["oh0026921"].value == pytest.approx(7.78)
    # The Ohio EPA permit number reaches the same entry, with its issuance suffix stripped: the
    # design low flow is a property of the outfall, not of which renewal is current.
    assert by_permit["2pd00008"].value == pytest.approx(0.21)
    assert basin.normalize_permit("2PD00008*VD") == "2pd00008"
    # Neither reach entry leaks into the name-keyed lookup as "blanchard river" — that key still
    # belongs to the derived at-gage proxy, which is what any OTHER Blanchard discharger gets.
    by_name = basin.build_low_flow_lookup(settings=data_settings)
    assert by_name[basin._norm("blanchard river")].source == "derived"


def test_findlay_screens_on_its_own_outfall_not_the_gage_below_it(data_settings: Settings) -> None:
    """The reconciliation itself (#1458), pinned end to end.

    USGS 04189000 sits DOWNSTREAM of outfall 2PD00008001, so screening the Findlay WPCC against
    its LP3 7Q10 put the plant's own effluent into its own denominator. The permit-scoped cited
    value must win, and the check must say so.
    """
    lookup = basin.build_screen_lookup(settings=data_settings)
    fac = {
        "name": "CITY OF FINDLAY WATER POLLUTION CONTROL CENTER",
        "npdes_id": "OH0025135",
        "receiving_water": "Blanchard River",
        "design_flow_mgd": 15.0,
    }
    check, status = basin.screen_facility(fac, lookup)
    assert status == "screened" and check is not None
    assert check.design_low_flow.value == pytest.approx(0.21)  # NOT the derived 8.67
    assert check.dilution_ratio == pytest.approx(0.009, abs=0.001)
    assert check.flag == "violation"
    assert "cited AT THIS OUTFALL" in check.detail
    # A different Blanchard discharger with no fact sheet of its own still falls back to the
    # derived proxy — the permit-scoped value is not a river-wide override.
    other = dict(fac, name="MILLER CITY HS WWTP", npdes_id="OH0126535")
    other_check, other_status = basin.screen_facility(other, lookup)
    assert other_status == "screened" and other_check is not None
    assert other_check.design_low_flow.value == pytest.approx(8.67, abs=0.01)


def test_regulated_gage_carries_its_caveat_into_the_committed_derived_entry(
    data_settings: Settings,
) -> None:
    """A demoted denominator has to SAY it is demoted, and survive the next regen saying it.

    The `published` / `regulation` / `cross_check_gages` blocks are authored in the curated
    ``mainstem-gages.yaml`` and copied forward by the derivation, so a hand-edit of the generated
    file would be reverted. This asserts the committed file matches what the emitter would produce
    **in both directions** — no annotation missing, none left over from an earlier curation that
    the reference table no longer declares — which is the property that makes those blocks
    trustworthy.
    """
    import yaml

    spec = basin.load_mainstem_gages(settings=data_settings)["Blanchard River"]
    assert spec.regulation is not None and spec.regulation.status == "regulated"
    assert "Findlay Reservoir" in (spec.regulation.remark or "")
    assert spec.published is not None and spec.published.seven_q10_cfs == pytest.approx(2.7)

    emitted = basin._cited_annotations(spec)
    assert emitted["confidence"] == "low"  # regulated ⇒ demoted from the default `medium`

    path = data_settings.reference_dir / "hydrology" / "low-flow-7q10.derived.yaml"
    committed = (yaml.safe_load(path.read_text(encoding="utf-8")) or {})["streams"][
        "blanchard river"
    ]
    # `confidence` is a base key the overlay REPLACES, so it is compared by value below rather
    # than counted here; the rest exist only because the curated table declares them.
    annotation_keys = {"published", "regulation", "cross_check_gages", "confidence_reason"}
    assert annotation_keys & committed.keys() == annotation_keys & emitted.keys(), (
        "committed derived entry has annotations mainstem-gages.yaml no longer declares "
        "(or is missing ones it does) — re-emit it through write_derived_low_flows"
    )
    for key, value in emitted.items():
        assert committed[key] == value, (
            f"committed derived entry drifted from mainstem-gages.yaml: {key}"
        )

    # The published counterweight and the unregulated cross-checks are what make the demotion
    # legible rather than an assertion: 0-0.03 cfs where the Blanchard is not regulated.
    unregulated = {
        g["gage"]: g["seven_q10_cfs"]
        for g in emitted["cross_check_gages"]
        if g.get("regulation") == "unregulated"
    }
    assert unregulated == {"04188337": 0.03, "04188496": 0.0}


def test_a_permit_cannot_have_two_design_low_flows(tmp_path: Path) -> None:
    # Two entries claiming one permit would make the screened denominator depend on YAML order.
    import yaml

    ref = tmp_path / "reference" / "hydrology"
    ref.mkdir(parents=True)
    (ref / "low-flow-7q10.yaml").write_text(
        yaml.safe_dump(
            {
                "streams": {
                    "a reach": {"seven_q10_cfs": 1.0, "permits": ["OH0000001"]},
                    "b reach": {"seven_q10_cfs": 2.0, "permits": ["OH0000001*UD"]},
                }
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="claimed by two entries"):
        basin.load_permit_low_flows(settings=Settings(data_dir=tmp_path))


# ── Site-gauge derivation (#458 / #464 / #469) ───────────────────────────────────────────────
# The basin derivation is driven by the curated mainstem table; this axis is driven by the
# gauges a registered site declares. Hermetic: the LP3 fit is stubbed, so no NWIS record (live
# or fixture) is read — what is under test is which gauges are asked for and what is recorded.


def _stub_lff(
    site_no: str, *, q7: float, years: int, start: str = "1980-01-01", end: str = "2024-12-31"
) -> SimpleNamespace:
    stat = SimpleNamespace(lp3_cfs=SimpleNamespace(value=q7))
    return SimpleNamespace(
        site_no=site_no,
        site_name=f"Gauge {site_no}",
        period_start=start,
        period_end=end,
        complete_years=years,
        stat=lambda label: stat if label == "7Q10" else None,
    )


def test_site_low_flows_are_driven_by_the_profiles_own_gauges(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    xenia = Settings(data_dir=REPO_ROOT / "data", site="xenia")
    asked: list[str] = []

    def fake(*, site_no: str, **_: Any) -> SimpleNamespace:
        asked.append(site_no)
        if site_no == "03242050":  # the short Spring Valley record
            return _stub_lff(site_no, q7=86.7, years=3, end="1983-09-29")
        return _stub_lff(site_no, q7=10.096, years=44)

    monkeypatch.setattr(basin, "compute_low_flow_frequency", fake)
    result = basin.derive_site_low_flows(settings=xenia)

    # Exactly the profile's gauges, in the profile's order — not the curated mainstem table.
    assert asked == list(active_profile(xenia).nwis_sites)
    assert result["site"] == "xenia"
    assert set(result["gages"]) == {"03240000", "03241500"}
    entry = result["gages"]["03241500"]
    assert entry["seven_q10_cfs"] == 10.1
    assert entry["source"] == "derived"
    assert entry["period"] == "1980-01-01..2024-12-31"
    assert entry["complete_years"] == 44
    # A gauge the basin screen also uses names its screen key; one it does not, does not.
    assert result["gages"]["03240000"]["basin_screen_key"] == "Little Miami River near Oldtown"
    assert "basin_screen_key" not in entry
    # A short record is a recorded gap with its reason — and NO number, though one was computed.
    short = result["omitted"]["03242050"]
    assert short["complete_years"] == 3
    assert "20-year floor" in short["reason"]
    assert "seven_q10_cfs" not in short


def test_site_low_flows_record_an_unusable_gauge_and_raise_on_an_offline_gap(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    hm = Settings(data_dir=REPO_ROOT / "data", site="hamilton-middletown")

    def broken(*, site_no: str, **_: Any) -> SimpleNamespace:
        if site_no == "03272100":
            raise ValueError("no daily values")
        return _stub_lff(site_no, q7=0.0, years=44)

    monkeypatch.setattr(basin, "compute_low_flow_frequency", broken)
    result = basin.derive_site_low_flows(settings=hm)
    assert result["gages"] == {}
    assert "no daily values" in result["omitted"]["03272100"]["reason"]
    assert "zero or undefined" in result["omitted"]["03274000"]["reason"]

    def offline(**_: Any) -> SimpleNamespace:
        raise HydroOfflineError("no fixture")

    # A missing fixture is an infrastructure gap, never recorded as "this gauge has no record".
    monkeypatch.setattr(basin, "compute_low_flow_frequency", offline)
    with pytest.raises(HydroOfflineError):
        basin.derive_site_low_flows(settings=hm)


def test_site_low_flows_round_trip_to_a_slug_scoped_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        basin,
        "compute_low_flow_frequency",
        lambda *, site_no, **_: _stub_lff(site_no, q7=50.0, years=30),
    )
    derive_from = Settings(data_dir=REPO_ROOT / "data", site="wpafb")  # reads mainstem-gages.yaml
    write_to = Settings(data_dir=tmp_path, site="wpafb")
    path = basin.write_site_low_flows(
        basin.derive_site_low_flows(settings=derive_from), settings=write_to
    )
    assert path == tmp_path / "reference/hydrology/wpafb/low-flow-7q10.site-gages.derived.yaml"
    loaded = basin.load_site_low_flows(settings=write_to)
    assert set(loaded) == set(active_profile(write_to).nwis_sites)
    assert all(
        v.source == "derived" and v.unit == "cfs" and v.value == 50.0 for v in loaded.values()
    )
    # Another site's file is a different file: nothing is read across slugs.
    assert basin.load_site_low_flows(settings=Settings(data_dir=tmp_path, site="xenia")) == {}


@pytest.mark.parametrize(
    ("slug", "expected", "omitted"),
    [
        ("xenia", {"03240000": 10.1, "03241500": 2.16}, {"03242050"}),
        ("wpafb", {"03270000": 178.05, "03270500": 217.77, "03263000": 67.88}, set()),
        ("hamilton-middletown", {"03274000": 407.67, "03272100": 361.58}, set()),
    ],
)
def test_committed_site_gauge_low_flows(
    slug: str, expected: dict[str, float], omitted: set[str]
) -> None:
    settings = Settings(data_dir=REPO_ROOT / "data", site=slug)
    loaded = basin.load_site_low_flows(settings=settings)
    assert {g: v.value for g, v in loaded.items()} == pytest.approx(expected, abs=0.5)
    doc = safe_load(basin.site_gage_low_flows_path(settings).read_text(encoding="utf-8"))
    assert set(doc["omitted"]) == omitted
    # Every registered gauge is accounted for: a value or a stated reason, never silence.
    assert set(doc["gages"]) | set(doc["omitted"]) == set(active_profile(settings).nwis_sites)
    # Where a gauge also backs the basin screen, the two committed files state the same figure.
    shared = basin.load_derived_low_flows(settings=settings)
    for entry in doc["gages"].values():
        if key := entry.get("basin_screen_key"):
            assert shared[basin._norm(key)].value == entry["seven_q10_cfs"]
    # At-gauge values never leak into the screen's lookups (no aliases, a separate file).
    assert not any("site-gages" in (v.citation or "") for v in shared.values())


def test_xenia_ford_road_low_flow_is_permit_bound_and_cited(data_settings: Settings) -> None:
    by_permit = basin.load_permit_low_flows(settings=data_settings)
    ford = by_permit[basin.normalize_permit("OH0028193")]
    assert ford == by_permit[basin.normalize_permit("1PD00015*OD")]
    assert ford.value == 11.50
    assert ford.source == "document"
    assert "Table 12" in (ford.citation or "")
    # Permit-scoped: the river-wide Little Miami key stays the derived mainstem proxy.
    river = basin.build_low_flow_lookup(settings=data_settings)[basin._norm("little miami river")]
    assert river.source == "derived"


def test_bryan_prairie_creek_low_flow_is_its_fact_sheets_own(data_settings: Settings) -> None:
    """#408: the bound 7Q10 is the value transcribed from the fact sheet, not a second copy."""
    by_permit = basin.load_permit_low_flows(settings=data_settings)
    prairie = by_permit[basin.normalize_permit("OH0020532")]
    assert prairie == by_permit[basin.normalize_permit("2PD00018")]
    extraction = safe_load(
        (REPO_ROOT / "data/extracted/oepa/bryan/2PD00018.npdes.yaml").read_text(encoding="utf-8")
    )
    flows = extraction["fact_sheet"]["stream_design_flows"]
    assert prairie.value == flows["seven_q10_cfs"] == 0.17
    assert "Table 11" in (prairie.citation or "")
    # ECHO's design flow agrees with the fact sheet's, which is what makes the binding safe.
    potw = basin.load_dischargers(settings=Settings(data_dir=REPO_ROOT / "data", site="bryan"))
    row = next(f for f in potw if f["npdes_id"] == "OH0020532")
    assert row["design_flow_mgd"] == flows["discharger_flows"]["bryan_wwtp_mgd"]
    check, status = basin.screen_facility(row, basin.build_screen_lookup(settings=data_settings))
    assert status == "screened" and check is not None and check.flag == "violation"


def test_plant_receiving_waters_are_grounded_on_committed_permits() -> None:
    for slug, fid, relpath in [
        ("xenia", "xenia-ford-road-wwtp", "oepa/xenia/1PD00015.npdes.yaml"),
        ("hamilton-middletown", "hamilton-wrf", "oepa/hamilton-middletown/1PE00002.npdes.yaml"),
        ("hamilton-middletown", "middletown-wwtp", "oepa/hamilton-middletown/1PE00003.npdes.yaml"),
        ("wpafb", "dayton-wrf", "oepa/wpafb/1PF00000.npdes.yaml"),
        ("wpafb", "tri-cities-north", "oepa/wpafb/1PD00020.npdes.yaml"),
    ]:
        settings = Settings(data_dir=REPO_ROOT / "data", site=slug)
        water, citation = active_profile(settings).plant_receiving[fid]
        assert relpath in citation
        extraction = (REPO_ROOT / "data/extracted" / relpath).read_text(encoding="utf-8")
        assert f"receiving_water: {water}" in extraction


# ── Outfalls the regulator does not size by a stream low flow (#2371) ───────────────────────


def test_a_mixing_zone_outfall_is_not_screened_on_an_upstream_proxy(
    data_settings: Settings,
) -> None:
    """Toledo Bay View: no name-keyed 7Q10 may stand in for a mixing-zone study.

    Once its 130 MGD design flow is on the record, the bare "Maumee River" receiving water would
    match the Waterville gage proxy and score the plant 0.57:1 — a violation by a measure Ohio
    EPA does not apply at RM 1.0. It must report ``no_7q10`` instead, while Defiance, on the
    same river name, screens on its own permit-bound value.
    """
    lookup = basin.build_screen_lookup(settings=data_settings)
    assert "oh0027740" in lookup.no_stream_low_flow
    bay_view = {"npdes_id": "OH0027740", "receiving_water": "MAUMEE RIVER", "design_flow_mgd": 130}
    assert basin.screen_facility(bay_view, lookup) == (None, "no_7q10")

    defiance = {"npdes_id": "OH0024899", "receiving_water": "MAUMEE RIVER", "design_flow_mgd": 6.0}
    check, status = basin.screen_facility(defiance, lookup)
    assert status == "screened" and check is not None
    assert check.dilution_ratio == pytest.approx(10.136, abs=1e-3)
    assert "cited AT THIS OUTFALL" in check.detail


@pytest.mark.parametrize(
    ("entry", "message"),
    [
        ({"seven_q10_cfs": 1.0, "permits": ["OH0000001"], "binding": "rech"}, "must be `outfall`"),
        ({"seven_q10_cfs": 1.0, "binding": "reach"}, "needs a `permits` list"),
    ],
)
def test_a_malformed_reach_binding_is_refused(
    tmp_path: Path, entry: dict[str, object], message: str
) -> None:
    import yaml

    ref = tmp_path / "reference" / "hydrology"
    ref.mkdir(parents=True)
    (ref / "low-flow-7q10.yaml").write_text(
        yaml.safe_dump({"streams": {"a reach": entry}}), encoding="utf-8"
    )
    with pytest.raises(ValueError, match=message):
        basin.build_screen_lookup(settings=Settings(data_dir=tmp_path))


def test_a_permit_cannot_be_bound_and_declared_without_a_low_flow(tmp_path: Path) -> None:
    import yaml

    ref = tmp_path / "reference" / "hydrology"
    ref.mkdir(parents=True)
    (ref / "low-flow-7q10.yaml").write_text(
        yaml.safe_dump(
            {
                "streams": {"a reach": {"seven_q10_cfs": 1.0, "permits": ["OH0000001"]}},
                "no_stream_low_flow": {
                    "a mouth": {"permits": ["OH0000001*UD"], "citation": "fact sheet"}
                },
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="both bound"):
        basin.build_screen_lookup(settings=Settings(data_dir=tmp_path))
