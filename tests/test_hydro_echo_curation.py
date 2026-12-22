"""Curated receiving-water overlay (#1698) — the non-destructive ECHO refresh path.

The regression this guards: a raw `watermark npdes --basin maumee` re-pull used to clobber
the hand-edited receiving waters for Lima WWTP and Van Wert WWTP, dropping both back to
`no_receiving_water` and taking the basin's two starkest effluent-dominance findings with
them. The overlay must survive a re-pull, and must REFUSE the write rather than silently
override ECHO when it has moved.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

from watermark.config import Settings
from watermark.hydrology.connectors import echo, echo_curation
from watermark.yamlio import safe_load

from .conftest import REPO_ROOT

# The Auglaize (04100007) is where every committed Maumee correction lives.
_HUC = "04100007"
_OTHER_HUC = "04100008"
# What a pull ASKED ECHO for — distinct from what came back (see `curate`).
_SCOPE = frozenset({_HUC})


def _facility(**over: Any) -> echo.Facility:
    """A minimal ECHO row: everything null but identity, as ECHO actually returns it."""
    base: dict[str, Any] = {
        "name": "LIMA WWTP",
        "frs_registry_id": "110000760659",
        "npdes_id": "OH0026069",
        "npdes_ids_all": "OH0026069",
        "facility_type": "POTW",
        "facility_type_code": None,
        "permit_type": "NPDES Individual Permit",
        "design_flow_mgd": 18.5,
        "receiving_water": None,
        "huc8": _HUC,
        "huc12": None,
        "latitude": None,
        "longitude": None,
        "county": "ALLEN",
        "federal_agency": None,
        "compliance_status": None,
        "informal_enf_count": None,
        "formal_enf_count": None,
        "queried_huc8": _HUC,
    }
    return echo.Facility(**{**base, **over})


def _overlay_doc(**over: Any) -> dict[str, Any]:
    correction: dict[str, Any] = {
        "npdes_id": "OH0026069",
        "frs_registry_id": "110000760659",
        "facility": "LIMA WWTP",
        "huc8": _HUC,
        "receiving_water": "Ottawa River",
        "echo_value": None,
        "mode": "field",
        "issue": 1536,
        "citation": "Ohio EPA NPDES permit 2PE00000*OD cover page",
        "caveat": "receiving_water was null for OH0026069 in ECHO; corrected per permit.",
    }
    return {
        "meta": {
            "subject": "test overlay",
            "basin": "maumee",
            "rationale": "test",
        },
        "corrections": [{**correction, **over}],
    }


def _settings_with(tmp_path: Path, doc: dict[str, Any] | None) -> Settings:
    """Settings rooted at a tmp data dir, optionally carrying a Maumee overlay."""
    if doc is not None:
        path = tmp_path / "reference" / "echo" / "curation" / "maumee-wwtp.receiving-water.yaml"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")
    return Settings(data_dir=tmp_path)


# --- the committed Maumee overlay -----------------------------------------------------


def test_committed_overlay_survives_a_repull() -> None:
    """The whole point: a fresh pull carrying ECHO's nulls still emits the curated water."""
    settings = Settings(data_dir=REPO_ROOT / "data")
    facilities = [
        _facility(),
        _facility(
            name="VAN WERT WWTP",
            frs_registry_id="110006645176",
            npdes_id="OH0027910",
            npdes_ids_all="OH0027910",
            design_flow_mgd=4.0,
            county="VAN WERT",
        ),
        _facility(
            name="CITY OF VAN WERT",
            frs_registry_id="110008587421",
            npdes_id="OH0135569",
            npdes_ids_all="OH0135569",
            facility_type="NON-POTW",
            design_flow_mgd=None,
            county="VAN WERT",
        ),
        # The Blanchard's anchor POTW (#1460 / closing #352) — a second subbasin in the same
        # pull, so this also exercises a multi-HUC scope rather than the Auglaize alone.
        _facility(
            name="CITY OF FINDLAY WATER POLLUTION CONTROL CENTER",
            frs_registry_id="110064593177",
            npdes_id="OH0025135",
            npdes_ids_all="OH0025135",
            design_flow_mgd=15.0,
            county="HANCOCK",
            huc8=_OTHER_HUC,
            queried_huc8=_OTHER_HUC,
        ),
    ]
    curation = echo_curation.curate(
        facilities,
        echo.MAUMEE,
        queried_huc8s=frozenset({_HUC, _OTHER_HUC}),
        settings=settings,
    )
    outcomes = {a.correction.npdes_id: a.outcome for a in curation.applied}
    assert outcomes == {
        "OH0025135": "applied",
        "OH0026069": "applied",
        "OH0027910": "applied",
        "OH0135569": "documented",
    }
    # `field` corrections land on the model, so the connector's derived flags follow.
    assert facilities[0].receiving_water == "Ottawa River"
    assert facilities[1].receiving_water == "Town Creek"
    # The `caveat` correction leaves ECHO's value strictly alone (#379).
    assert facilities[2].receiving_water is None
    assert facilities[3].receiving_water == "Blanchard River"


def test_committed_inventory_carries_the_curated_provenance() -> None:
    """The committed refresh output advertises the curation instead of hiding it."""
    potw = yaml.safe_load(
        (REPO_ROOT / "data" / "reference" / "echo" / "maumee-wwtp.potw.yaml").read_text()
    )
    lima = next(f for f in potw["facilities"] if f["npdes_id"] == "OH0026069")
    assert lima["receiving_water"] == "Ottawa River"
    assert lima["receiving_water_source"] == "curated"
    assert lima["receiving_water_echo"] is None  # ECHO's own value, preserved verbatim
    assert "2PE00000" in lima["receiving_water_citation"]
    assert lima["ottawa_discharge"] is True  # derived from the curated value

    findlay = next(f for f in potw["facilities"] if f["npdes_id"] == "OH0025135")
    assert findlay["receiving_water"] == "Blanchard River"
    assert findlay["receiving_water_source"] == "curated"
    assert findlay["receiving_water_echo"] is None
    assert "2PD00008" in findlay["receiving_water_citation"]
    # A Blanchard plant is NOT an Ottawa discharger — the curated value drives the flag both ways.
    assert findlay["ottawa_discharge"] is False

    block = potw["meta"]["receiving_water_curation"]
    assert block["overlay"] == "reference/echo/curation/maumee-wwtp.receiving-water.yaml"
    # The POTW-only file must not advertise the non-POTW OH0135569 correction it lacks.
    assert {c["npdes_id"] for c in block["corrections"]} == {
        "OH0025135",
        "OH0026069",
        "OH0027910",
    }

    all_doc = yaml.safe_load(
        (REPO_ROOT / "data" / "reference" / "echo" / "maumee-wwtp.all-npdes.yaml").read_text()
    )
    wtp = next(f for f in all_doc["facilities"] if f["npdes_id"] == "OH0135569")
    assert wtp["receiving_water"] is None  # `mode: caveat` — the field still mirrors ECHO
    assert wtp["receiving_water_documented"] == "LOWER TOWN CREEK"


# --- outcomes -------------------------------------------------------------------------


def test_absent_overlay_is_not_an_error(tmp_path: Path) -> None:
    # Most basins have nothing to correct; that must pull exactly as before.
    curation = echo_curation.curate(
        [_facility()],
        echo.MAUMEE,
        queried_huc8s=_SCOPE,
        settings=_settings_with(tmp_path, None),
    )
    assert curation.relpath is None and curation.applied == []


def test_conflict_refuses_the_write(tmp_path: Path) -> None:
    # ECHO now names a DIFFERENT water than the reviewed document. Overriding that
    # silently would bury a real disagreement, so the pull must stop.
    settings = _settings_with(tmp_path, _overlay_doc())
    fac = _facility(receiving_water="AUGLAIZE RIVER")
    with pytest.raises(echo_curation.CurationError, match="conflict"):
        echo_curation.curate([fac], echo.MAUMEE, queried_huc8s=_SCOPE, settings=settings)
    assert fac.receiving_water == "AUGLAIZE RIVER"  # untouched


def test_superseded_defers_to_echo(tmp_path: Path) -> None:
    # ECHO caught up and supplies the same water: the entry is redundant, not wrong.
    settings = _settings_with(tmp_path, _overlay_doc())
    fac = _facility(receiving_water="ottawa  river")  # matched case/whitespace-insensitively
    curation = echo_curation.curate([fac], echo.MAUMEE, queried_huc8s=_SCOPE, settings=settings)
    assert [a.outcome for a in curation.applied] == ["superseded"]
    assert fac.receiving_water == "ottawa  river"  # ECHO's own value stands
    assert curation.by_frs() == {}  # so the row carries no curation provenance


def test_stale_entry_refuses_the_write(tmp_path: Path) -> None:
    # The facility is gone from a pull that DID cover its subbasin — a terminated or
    # re-keyed permit is a reviewable event, not a silent drop.
    settings = _settings_with(tmp_path, _overlay_doc())
    other = _facility(frs_registry_id="999", npdes_id="OH9999999", npdes_ids_all="OH9999999")
    with pytest.raises(echo_curation.CurationError, match="stale"):
        echo_curation.curate([other], echo.MAUMEE, queried_huc8s=_SCOPE, settings=settings)


def test_out_of_scope_pull_is_not_stale(tmp_path: Path) -> None:
    # A single-HUC pull must not be blocked by corrections belonging to other subbasins.
    settings = _settings_with(tmp_path, _overlay_doc())
    elsewhere = _facility(
        frs_registry_id="999",
        npdes_id="OH9999999",
        npdes_ids_all="OH9999999",
        huc8=_OTHER_HUC,
        queried_huc8=_OTHER_HUC,
    )
    curation = echo_curation.curate(
        [elsewhere], echo.MAUMEE, queried_huc8s=frozenset({_OTHER_HUC}), settings=settings
    )
    assert [a.outcome for a in curation.applied] == ["out_of_scope"]
    assert curation.by_frs() == {}


def test_empty_huc_response_is_stale_not_out_of_scope(tmp_path: Path) -> None:
    # A queried subbasin that came back EMPTY leaves no trace on the facility list, so scope
    # must come from what the pull asked for. Inferring it from the rows would call this
    # out_of_scope and let the write proceed — the silent drop the overlay exists to prevent.
    settings = _settings_with(tmp_path, _overlay_doc())
    with pytest.raises(echo_curation.CurationError, match="stale"):
        echo_curation.curate([], echo.MAUMEE, queried_huc8s=_SCOPE, settings=settings)


def test_duplicate_frs_corrections_are_rejected(tmp_path: Path) -> None:
    # Two entries for one facility race: both reconcile against the same row and the last
    # `field` write silently wins. Refuse at load, not at some arbitrary winner.
    doc = _overlay_doc()
    doc["corrections"].append({**doc["corrections"][0], "npdes_id": "OH0000002"})
    with pytest.raises(echo_curation.CurationError, match="duplicate"):
        echo_curation.load_overlay(echo.MAUMEE, settings=_settings_with(tmp_path, doc))


def test_curated_row_reports_this_pulls_echo_value(tmp_path: Path) -> None:
    # `echo_value` and the live value match only after normalization, so the emitted
    # `receiving_water_echo` must be what THIS pull returned, not the overlay's copy.
    settings = _settings_with(tmp_path, _overlay_doc(echo_value="TOWN CREEK"))
    fac = _facility(receiving_water="town  creek")
    curation = echo_curation.curate([fac], echo.MAUMEE, queried_huc8s=_SCOPE, settings=settings)
    entry = curation.by_frs()[fac.frs_registry_id or ""]
    assert entry.outcome == "applied"
    assert echo_curation.record_fields(entry)["receiving_water_echo"] == "town  creek"


def test_renamed_facility_still_matches(tmp_path: Path) -> None:
    # ECHO renames facilities routinely ("SHAWNEE NO 2 WWTP" -> "SHAWNEE II WWTP"); the FRS
    # id is the identity assertion, so a rename must not fail the pull.
    settings = _settings_with(tmp_path, _overlay_doc())
    fac = _facility(name="CITY OF LIMA WASTEWATER TREATMENT PLANT")
    curation = echo_curation.curate([fac], echo.MAUMEE, queried_huc8s=_SCOPE, settings=settings)
    assert [a.outcome for a in curation.applied] == ["applied"]
    assert fac.receiving_water == "Ottawa River"


def test_overlay_declaring_another_basin_is_rejected(tmp_path: Path) -> None:
    # A misfiled overlay would attach a citation to the wrong facility.
    doc = _overlay_doc()
    doc["meta"]["basin"] = "scioto"
    with pytest.raises(echo_curation.CurationError, match="declares basin"):
        echo_curation.load_overlay(echo.MAUMEE, settings=_settings_with(tmp_path, doc))


# --- end-to-end through the writer ----------------------------------------------------


def _huc_result(facilities: list[echo.Facility]) -> echo.HucResult:
    return echo.HucResult(
        huc8=_HUC,
        name="Auglaize",
        query_id="1",
        reported_count=len(facilities),
        stats={},
        facilities=facilities,
    )


def test_write_inventory_emits_curation(tmp_path: Path) -> None:
    out = tmp_path / "out"
    settings = _settings_with(tmp_path, _overlay_doc())
    paths = echo.write_inventory(
        [_huc_result([_facility()])], out, basin=echo.MAUMEE, settings=settings
    )
    doc = yaml.safe_load(paths["potw"].read_text())
    row = doc["facilities"][0]
    assert row["receiving_water"] == "Ottawa River"
    assert row["receiving_water_source"] == "curated"
    assert row["ottawa_discharge"] is True
    # The reviewed prose rides on the overlay entry, not on hand-edited output.
    assert _overlay_doc()["corrections"][0]["caveat"] in doc["meta"]["caveats"]
    assert doc["meta"]["receiving_water_curation"]["corrections"][0]["outcome"] == "applied"


def test_write_inventory_refuses_on_conflict(tmp_path: Path) -> None:
    # Nothing may be written when the overlay doesn't reconcile — a half-reviewed
    # inventory is worse than no refresh at all.
    out = tmp_path / "out"
    settings = _settings_with(tmp_path, _overlay_doc())
    results = [_huc_result([_facility(receiving_water="AUGLAIZE RIVER")])]
    with pytest.raises(echo_curation.CurationError):
        echo.write_inventory(results, out, basin=echo.MAUMEE, settings=settings)
    assert not out.exists()


def test_caveat_mode_records_without_touching_the_field(tmp_path: Path) -> None:
    settings = _settings_with(tmp_path, _overlay_doc(mode="caveat"))
    paths = echo.write_inventory(
        [_huc_result([_facility()])], tmp_path / "out", basin=echo.MAUMEE, settings=settings
    )
    row = yaml.safe_load(paths["potw"].read_text())["facilities"][0]
    assert row["receiving_water"] is None  # ECHO's value, verbatim
    assert row["receiving_water_documented"] == "Ottawa River"
    assert row["ottawa_discharge"] is False  # the derived flag follows ECHO, not the note


# --- design-flow corrections (#2371) --------------------------------------------------


def _flow_doc(**over: Any) -> dict[str, Any]:
    correction: dict[str, Any] = {
        "npdes_id": "OH0026069",
        "frs_registry_id": "110000760659",
        "facility": "LIMA WWTP",
        "huc8": _HUC,
        "design_flow_mgd": 9.0,
        "echo_value": 18.5,
        "issue": 2371,
        "citation": "permit cover page",
        "caveat": "design_flow_mgd is 18.5 in ECHO; corrected to 9.0 per permit.",
    }
    doc = _overlay_doc()
    doc["corrections"] = []
    doc["design_flow_corrections"] = [{**correction, **over}]
    return doc


def test_committed_design_flow_corrections_survive_a_repull() -> None:
    settings = Settings(data_dir=REPO_ROOT / "data")
    huc = "04100009"
    facilities = [
        _facility(
            name="DEFIANCE WWTP",
            frs_registry_id="110000544082",
            npdes_id="OH0024899",
            npdes_ids_all="OH0024899",
            design_flow_mgd=12.0,
            receiving_water="MAUMEE RIVER",
            huc8=huc,
            queried_huc8=huc,
        ),
        _facility(
            name="TOLEDO BAY VIEW PARK WWTP",
            frs_registry_id="110000556577",
            npdes_id="OH0027740",
            npdes_ids_all="OH0027740",
            design_flow_mgd=None,
            receiving_water="MAUMEE RIVER",
            huc8=huc,
            queried_huc8=huc,
        ),
    ]
    curation = echo_curation.curate(
        facilities, echo.MAUMEE, queried_huc8s=frozenset({huc}), settings=settings
    )
    assert {f.correction.npdes_id: f.outcome for f in curation.design_flows} == {
        "OH0024899": "applied",
        "OH0027740": "applied",
    }
    assert [f.design_flow_mgd for f in facilities] == [6.0, 130.0]


def test_committed_inventory_carries_the_curated_design_flows() -> None:
    potw = yaml.safe_load(
        (REPO_ROOT / "data" / "reference" / "echo" / "maumee-wwtp.potw.yaml").read_text()
    )
    rows = {r["npdes_id"]: r for r in potw["facilities"]}
    assert rows["OH0024899"]["design_flow_mgd"] == 6.0
    assert rows["OH0024899"]["design_flow_echo"] == 12.0
    assert rows["OH0027740"]["design_flow_mgd"] == 130.0
    assert rows["OH0027740"]["design_flow_echo"] is None
    assert rows["OH0027740"]["design_flow_source"] == "curated"
    block = potw["meta"]["design_flow_curation"]["corrections"]
    assert {c["npdes_id"] for c in block} == {"OH0024899", "OH0027740"}


def test_write_inventory_emits_the_design_flow(tmp_path: Path) -> None:
    settings = _settings_with(tmp_path, _flow_doc())
    paths = echo.write_inventory(
        [_huc_result([_facility()])], tmp_path / "out", basin=echo.MAUMEE, settings=settings
    )
    doc = yaml.safe_load(paths["potw"].read_text())
    row = doc["facilities"][0]
    assert row["design_flow_mgd"] == 9.0
    assert row["design_flow_missing"] is False
    assert row["design_flow_echo"] == 18.5
    assert row["design_flow_citation"] == "permit cover page"
    assert doc["meta"]["design_flow_curation"]["corrections"][0]["outcome"] == "applied"
    assert _flow_doc()["design_flow_corrections"][0]["caveat"] in doc["meta"]["caveats"]


def test_a_moved_design_flow_refuses_the_write(tmp_path: Path) -> None:
    out = tmp_path / "out"
    settings = _settings_with(tmp_path, _flow_doc())
    results = [_huc_result([_facility(design_flow_mgd=20.0)])]
    with pytest.raises(echo_curation.CurationError, match="design-flow conflict"):
        echo.write_inventory(results, out, basin=echo.MAUMEE, settings=settings)
    assert not out.exists()


def test_a_caught_up_design_flow_is_superseded(tmp_path: Path) -> None:
    settings = _settings_with(tmp_path, _flow_doc())
    fac = _facility(design_flow_mgd=9.0)
    curation = echo_curation.curate([fac], echo.MAUMEE, queried_huc8s=_SCOPE, settings=settings)
    assert curation.design_flows[0].outcome == "superseded"
    assert curation.design_flow_by_frs() == {}
    assert fac.design_flow_mgd == 9.0


def test_a_vanished_design_flow_facility_is_stale(tmp_path: Path) -> None:
    settings = _settings_with(tmp_path, _flow_doc())
    with pytest.raises(echo_curation.CurationError, match="stale design flow"):
        echo_curation.curate([], echo.MAUMEE, queried_huc8s=_SCOPE, settings=settings)


def test_one_facility_may_carry_one_correction_of_each_kind(tmp_path: Path) -> None:
    doc = _flow_doc()
    doc["corrections"] = _overlay_doc()["corrections"]
    settings = _settings_with(tmp_path, doc)
    fac = _facility()
    curation = echo_curation.curate([fac], echo.MAUMEE, queried_huc8s=_SCOPE, settings=settings)
    assert (fac.receiving_water, fac.design_flow_mgd) == ("Ottawa River", 9.0)
    assert len(curation.by_frs()) == len(curation.design_flow_by_frs()) == 1

    doc["design_flow_corrections"] *= 2
    settings = _settings_with(tmp_path, doc)
    with pytest.raises(echo_curation.CurationError, match="duplicate design-flow"):
        echo_curation.load_overlay(echo.MAUMEE, settings=settings)


def test_middletown_works_receivers_are_documented_not_written(tmp_path: Path) -> None:
    """#2372: an industrial discharger to three waters keeps ECHO's null beside its receivers.

    Writing "Great Miami River" into the field would let a screen read the six Dicks Creek
    outfalls as mainstem discharges, and the permit states no design flow to correct, so the
    entry is `caveat` mode and the inventory's `design_flow_mgd` stays null.
    """
    settings = Settings(data_dir=REPO_ROOT / "data")
    works = _facility(
        name="AK STEEL CORPORATION MIDDLETOWN WORKS",
        frs_registry_id="110000392557",
        npdes_id="OH0009997",
        npdes_ids_all="OH0009997,OH0141038",
        facility_type="NON-POTW",
        design_flow_mgd=None,
        county="BUTLER",
        huc8="05080002",
        queried_huc8="05080002",
    )
    # Every 05080002 correction needs its row in the pull, or it reads as stale (#464 added Dayton).
    dayton = _facility(
        name="DAYTON WWTP",
        frs_registry_id="110002321069",
        npdes_id="OH0024881",
        npdes_ids_all="OH0024881",
        design_flow_mgd=72.0,
        county="MONTGOMERY",
        huc8="05080002",
        queried_huc8="05080002",
    )
    curation = echo_curation.curate(
        [works, dayton], echo.GREAT_MIAMI, queried_huc8s=frozenset({"05080002"}), settings=settings
    )
    assert works.receiving_water is None
    (entry,) = [a for a in curation.applied if a.correction.npdes_id == "OH0009997"]
    assert entry.outcome == "documented"
    fields = echo_curation.record_fields(entry)
    assert fields["receiving_water_documented"] == (
        "Great Miami River, Dicks Creek, North Branch Dicks Creek"
    )
    assert "1ID00001" in fields["receiving_water_citation"]
    assert curation.design_flows == []

    # The committed inventory carries exactly that, and nothing invented beside it.
    inventory = safe_load(
        (REPO_ROOT / "data/reference/echo/great-miami-wwtp.all-npdes.yaml").read_text("utf-8")
    )
    row = next(r for r in inventory["facilities"] if r["npdes_id"] == "OH0009997")
    assert row["receiving_water"] is None and row["design_flow_mgd"] is None
    assert row["receiving_water_documented"] == fields["receiving_water_documented"]
    extraction = (
        REPO_ROOT / "data/extracted/oepa/hamilton-middletown/1ID00001.npdes.yaml"
    ).read_text(encoding="utf-8")
    assert f"receiving_water: {row['receiving_water_documented']}" in extraction


def test_dayton_metro_plants_take_their_receiving_water_from_their_permits() -> None:
    """#464: ECHO's nulls for the Dayton WRF and Tri-Cities North are filled from their permits.

    Both are `field` corrections (each permit names one water), so both leave no_receiving_water
    and screen; ECHO's null stays on the record as receiving_water_echo.
    """
    settings = Settings(data_dir=REPO_ROOT / "data")
    plants = {
        "OH0024881": ("110002321069", "DAYTON WWTP", 72.0, "05080002", "1PF00000"),
        "OH0049646": (
            "110000570757",
            "TRI-CITIES NORTH REGIONAL WW AUTHORITY",
            11.2,
            "05080001",
            "1PD00020",
        ),
    }
    facilities = [
        _facility(
            name=name,
            frs_registry_id=frs,
            npdes_id=npdes,
            npdes_ids_all=npdes,
            design_flow_mgd=flow,
            county="MONTGOMERY",
            huc8=huc,
            queried_huc8=huc,
        )
        for npdes, (frs, name, flow, huc, _) in plants.items()
    ]
    # A pull covering 05080002 must also carry Middletown Works, or its entry reads as stale.
    middletown_works = _facility(
        name="AK STEEL CORPORATION MIDDLETOWN WORKS",
        frs_registry_id="110000392557",
        npdes_id="OH0009997",
        npdes_ids_all="OH0009997",
        facility_type="NON-POTW",
        design_flow_mgd=None,
        county="BUTLER",
        huc8="05080002",
        queried_huc8="05080002",
    )
    curation = echo_curation.curate(
        [*facilities, middletown_works],
        echo.GREAT_MIAMI,
        queried_huc8s=frozenset({"05080001", "05080002"}),
        settings=settings,
    )
    by_npdes = {a.correction.npdes_id: a for a in curation.applied}
    assert {f.receiving_water for f in facilities} == {"Great Miami River"}
    inventory = safe_load(
        (REPO_ROOT / "data/reference/echo/great-miami-wwtp.potw.yaml").read_text("utf-8")
    )
    rows = {r["npdes_id"]: r for r in inventory["facilities"]}
    for npdes, (_, _, flow, _, permit) in plants.items():
        assert by_npdes[npdes].outcome == "applied"
        assert permit in by_npdes[npdes].correction.citation
        row = rows[npdes]
        assert row["receiving_water"] == "Great Miami River"
        assert row["receiving_water_echo"] is None and row["receiving_water_source"] == "curated"
        assert row["design_flow_mgd"] == flow  # the permit's design flow agrees with ECHO's
