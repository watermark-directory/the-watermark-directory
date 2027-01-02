"""Tests for the ``impact-study`` feed (#1804, epic #1803 P1).

The projector tests are pure (no corpus load) — they pin the verdict rules (row counts +
content probes, never presence alone; ``na`` watch states for a facility-less site's
project-dependent chapters), the JS-parity formatting primitives (the shipped display
strings must be byte-identical to what ``web/packages/core/src/study.ts`` composes — the
frontend's ``study.parity.test.ts`` is the cross-language referee over every committed
bundle), the curated gap → lead joins (a dangling id fails the export loudly), and the
serialized camelCase shape the frontend renders verbatim. Integration tests read the shared
Lima bundle and assert the feed ships at the new contract with the expected verdicts.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast

import pytest

from watermark.config import Settings
from watermark.site.export import _collection_feed, _study_statuses
from watermark.site.facility import build_facility_feed
from watermark.site.feeds import ImpactStudyItem
from watermark.site.impact_study import (
    STUDY_GAP_LEADS,
    _fmt_mult,
    _fmt_ranged,
    _js_num,
    _js_round,
    _js_to_fixed,
    _stat_decimals,
    build_impact_study,
    dispersion_flags,
)
from watermark.site.readiness import State

_CV = "2.35.4"

_CHAPTER_IDS = [
    "method",
    "project",
    "assembly",
    "water-supply",
    "discharge",
    "heat",
    "groundwater",
    "stormwater",
    "air",
    "labor",
    "power",
    "fiscal",
    "governance",
    "balance",
    "missing",
]


def _facility(**extra: Any) -> dict[str, Any]:
    """A serialized FacilityItem row, minimal for the projector's reads."""
    return {
        "key": "campus-x",
        "name": "Campus X",
        "is_primary": True,
        "status": "investigation",
        "cooling_model": "evaporative_tower",
        "cooling_model_source": "assumption",
        "it_load_mw": 150.0,
        "it_load_low_mw": None,
        "it_load_high_mw": None,
        "air_permit_citation": None,
        "disclosed_investment_usd": None,
        **extra,
    }


def _scenario(name: str = "buildout", loss: float = 3.0, **extra: Any) -> dict[str, Any]:
    """A serialized ScenarioResult row, minimal for the projector's reads."""
    return {
        "scenario": {"name": name, "cooling_model": "evaporative_tower", "basis": None},
        "cooling_model": "evaporative_tower",
        "consumptive_loss": {
            "value": loss,
            "unit": "cfs",
            "source": "derived",
            "low": None,
            "high": None,
        },
        "receiving_7q10": {
            "value": 0.2,
            "unit": "cfs",
            "source": "document",
            "low": None,
            "high": None,
        },
        "receiving_water_name": "Test River",
        "assimilative": [],
        **extra,
    }


def _build(
    payloads: dict[str, Any],
    counts: dict[str, int],
    *,
    site: str = "testsite",
    facility_domain: State = "seeded",
) -> dict[str, Any]:
    """Run the projector and index the rows by chapter."""
    rows = build_impact_study(
        payloads, site=site, feed_counts=counts, facility_domain=facility_domain
    )
    assert [r.chapter for r in rows] == _CHAPTER_IDS  # 15 chapters, registry order, always
    return {r.chapter: r for r in rows}


# --- verdicts: row counts + probes, never presence alone -----------------------------------
def _ended_facility(status: str = "rejected") -> dict[str, Any]:
    return {
        "key": "campus",
        "name": "Campus",
        "is_primary": True,
        "status": status,
        "status_reached": "confirmed",
        "status_citation": "Res. 26-101",
        "it_load_mw": 250.0,
        "it_load_low_mw": 250.0,
        "it_load_high_mw": 300.0,
        "cooling_model": "evaporative_tower",
    }


@pytest.mark.parametrize("status", ["withdrawn", "rejected", "decommissioned"])
def test_an_ended_project_is_not_computed_and_says_why(status: str) -> None:
    """#2418: the study computes what a project would draw, and an ended one draws nothing."""
    by = _build({"facility": [_ended_facility(status)]}, {"facility": 1})
    reason = (
        f"The project was {status}: Res. 26-101. There is no load to compute this chapter "
        "for; what was proposed stays on the facility record."
    )
    for chapter in ("project", "water-supply", "heat", "air", "balance"):
        m = by[chapter].model
        assert m.status == "na", chapter
        # Not "No disclosed project": a rejected project is on the record.
        assert m.status_reasons == [reason], chapter
        assert m.stats == [] and m.gaps == []
    # No row is keyed to the ended facility, so the frontend's null match holds.
    assert all(r.facility_key is None for r in by.values())


def test_a_project_still_under_way_is_computed_as_before() -> None:
    row = _ended_facility("construction") | {"status_reached": None, "status_citation": None}
    by = _build({"facility": [row]}, {"facility": 1})
    assert by["project"].model.status != "na"
    assert any(s.label == "IT load" for s in by["project"].model.stats)


def test_facility_less_site_watches_instead_of_scolding() -> None:
    by = _build({}, {}, facility_domain="absent")
    # Project-dependent chapters are `na` (watch state) — never `gap` — and carry nothing.
    for chapter in (
        "water-supply",
        "heat",
        "groundwater",
        "stormwater",
        "air",
        "fiscal",
        "balance",
    ):
        m = by[chapter].model
        assert m.status == "na"
        assert m.stats == [] and m.gaps == []
    # The project chapter is the finding itself: a disclosed project is the missing record.
    assert by["project"].model.status == "gap"
    assert by["project"].model.gaps[0].missing_record.startswith("a disclosed project")
    # Every row keys site-level (facility_key null) so the frontend's null match holds.
    assert all(r.facility_key is None for r in by.values())


def test_present_but_empty_feed_is_not_on_the_record() -> None:
    # fort-wayne's case: `hydrology-scenarios` ships with 0 rows — the chapter must read
    # gap off the COUNT, not data off presence.
    payloads = {"facility": [_facility()], "hydrology-scenarios": []}
    counts = {"facility": 1, "hydrology-scenarios": 0}
    by = _build(payloads, counts)
    assert by["water-supply"].model.status == "gap"
    # ... and the discharge chapter carries only the baseline-burden caveat, no fabricated stat.
    assert by["discharge"].model.stats == []


def test_optional_feed_alone_reads_baseline_partial() -> None:
    payloads = {"facility": [_facility()], "rsei": {"facilities": []}}
    counts = {"facility": 1, "rsei": 1}
    by = _build(payloads, counts)
    m = by["discharge"].model
    assert m.status == "partial"
    assert m.status_reasons == [
        "baseline context only — the project-side record has not been produced"
    ]


def test_any_required_alternative_suffices() -> None:
    payloads = {"facility": [_facility()], "dewatering": {"wells": []}}
    counts = {"facility": 1, "dewatering": 1}
    by = _build(payloads, counts)
    assert by["groundwater"].model.status == "data"


def test_cooling_probe_brackets_the_water_chapter() -> None:
    payloads = {
        "facility": [_facility(cooling_model="unknown")],
        "hydrology-scenarios": [_scenario()],
    }
    counts = {"facility": 1, "hydrology-scenarios": 1}
    by = _build(payloads, counts)
    m = by["water-supply"].model
    assert m.status == "partial"
    assert "cooling method undisclosed" in m.status_reasons[0]
    # The probe-level ask rides as a gap panel even though the chapter is not `gap`.
    assert any("bracketed range across candidate archetypes" in g.missing_record for g in m.gaps)


def test_power_withholds_the_screening_bracket_until_grounded() -> None:
    grid = {
        "utility_profile": {"utility": "Test Power", "retail_sales_gwh": {"value": 1000.0}},
        "ba_profile": {"ba": "PJM"},
        "load_share": None,
        "note": "",
    }
    payloads = {"facility": [_facility()], "grid": grid}
    counts = {"facility": 1, "grid": 1}
    by = _build(payloads, counts, facility_domain="seeded")
    m = by["power"].model
    assert m.status == "partial"
    assert "withheld until an instrument grounds it" in m.status_reasons[0]
    assert any("establishes the IT load" in g.missing_record for g in m.gaps)
    # A filed campus total does not create even a screening estimate of IT demand.
    unsized = {
        **_facility(),
        "it_load_mw": None,
        "it_load_grounding": None,
        "design_capacity": {"mw": 1300, "citation": "Application, block 19"},
    }
    filed = _build({**payloads, "facility": [unsized]}, counts, facility_domain="live")
    assert "IT demand is undisclosed" in filed["power"].model.status_reasons[0]
    assert filed["power"].model.gaps == m.gaps
    # A documented cooling design alone still leaves the load gap open.
    cooling_only = {
        **_facility(),
        "it_load_grounding": "screening",
        "cooling_model_source": "document",
    }
    by_design = _build({**payloads, "facility": [cooling_only]}, counts, facility_domain="live")
    assert by_design["power"].model.status == "partial"
    assert by_design["power"].model.gaps == m.gaps
    # A live (instrument-grounded) facility clears the probe.
    by_live = _build(payloads, counts, facility_domain="live")
    assert by_live["power"].model.status == "data"
    assert by_live["power"].model.gaps == []


@pytest.mark.parametrize("benchmark", [True, False])
def test_power_labels_a_county_benchmark_utility_as_one(benchmark: bool) -> None:
    """A county-benchmark utility (``ServingUtility.county_benchmark``, Springfield's DP&L) is a
    denominator, not the campus's supplier — both power stats say so; a site without the flag
    keeps the plain labels (``study.ts`` parity)."""
    share = {
        "campus_load_mw": {"value": 100.0},
        "annual_consumption_gwh": {"value": 700.0},
        "share_of_utility_pct": {"value": 5.0},
    }
    grid: dict[str, Any] = {
        "serving_utility": {"county_benchmark": True} if benchmark else {},
        "utility_profile": {"utility": "Test Power", "retail_sales_gwh": {"value": 14000.0}},
        "ba_profile": {"ba": "PJM"},
        "load_share": share,
        "note": "",
    }
    by = _build({"facility": [_facility()], "grid": grid}, {"facility": 1, "grid": 1})
    labels = [s.label for s in by["power"].model.stats]
    if benchmark:
        assert labels[:2] == [
            "County-benchmark utility",
            "Campus share of county-benchmark utility load",
        ]
    else:
        assert labels[:2] == ["Serving utility", "Campus share of utility load"]


def _two_campuses(**second: Any) -> tuple[dict[str, Any], dict[str, int]]:
    """A primary with every site-level screen on file, and a second live data center."""
    grid = {
        "utility_profile": {"utility": "Test Power", "retail_sales_gwh": {"value": 14000.0}},
        "ba_profile": {"ba": "PJM"},
        "load_share": {
            "campus_load_mw": {"value": 100.0},
            "annual_consumption_gwh": {"value": 700.0},
            "share_of_utility_pct": {"value": 5.0},
        },
        "note": "",
    }
    payloads: dict[str, Any] = {
        "facility": [
            _facility(),
            _facility(
                **{"key": "campus-y", "name": "Campus Y", "is_primary": False, "it_load_mw": None}
                | second
            ),
        ],
        "hydrology-scenarios": [_scenario()],
        "grid": grid,
        "dewatering": {"wells": []},
        "records": [{"rel": "a", "group": "deeds"}, {"rel": "b", "group": "incentive-package"}],
    }
    counts = {
        "facility": 2,
        "hydrology-scenarios": 1,
        "grid": 1,
        "dewatering": 1,
        "records": 2,
    }
    return payloads, counts


def test_a_second_campus_gets_its_own_rows_and_none_of_the_primarys_figures() -> None:
    """#1837: the site-level screens describe the primary, whatever else is on file."""
    payloads, counts = _two_campuses(cooling_model="unknown")
    rows = build_impact_study(payloads, site="testsite", feed_counts=counts, facility_domain="live")
    assert [(r.facility_key, r.chapter) for r in rows] == [
        (key, c) for key in ("campus-x", "campus-y") for c in _CHAPTER_IDS
    ]
    # The primary's study is what it is with no second campus beside it.
    alone = build_impact_study(
        payloads | {"facility": payloads["facility"][:1]},
        site="testsite",
        feed_counts=counts,
        facility_domain="live",
    )
    assert rows[:15] == alone
    first = {r.chapter: r.model for r in rows[:15]}
    second = {r.chapter: r.model for r in rows[15:]}
    assert first["groundwater"].status == "data"
    assert any("Campus share" in s.label for s in first["power"].stats)
    for chapter in ("water-supply", "discharge", "heat", "groundwater", "stormwater", "air"):
        assert second[chapter].status == "gap", chapter
        assert second[chapter].stats == []
    assert [s.label for s in second["power"].stats] == ["County-benchmark utility"]
    # The primary's `live` grade is not the second campus's.
    assert second["project"].status == "partial"
    assert second["assembly"].status == "partial"
    assert "not sort" in second["assembly"].status_reasons[0]
    # An incentive register is held for the place, so "none on the record" would be false.
    assert "not sorted by project" in second["fiscal"].gaps[0].missing_record
    for m in second.values():
        assert all(not g.missing_record.lower().startswith("no ") for g in m.gaps)


def test_a_second_campus_is_read_off_its_own_row() -> None:
    payloads, counts = _two_campuses(
        it_load_mw=80.0,
        it_load_grounding="permit",
        air_permit_citation="PTI P0",
        genset_count=12,
        cooling_model="closed_loop_dry",
    )
    rows = build_impact_study(
        payloads, site="testsite", feed_counts=counts, facility_domain="seeded"
    )
    second = {r.chapter: r.model for r in rows[15:]}
    assert second["project"].status == "data"
    assert second["project"].stats[0].value == "80"
    assert "cooling method is disclosed" in second["water-supply"].gaps[0].missing_record
    assert "dispersion screen" in second["air"].gaps[0].missing_record
    assert "has not been computed" in second["power"].status_reasons[0]


@pytest.mark.parametrize("grade", ["screening", "reference"])
def test_a_documented_cooling_method_does_not_ground_a_second_campus_load(grade: str) -> None:
    payloads, counts = _two_campuses(
        it_load_mw=80.0,
        it_load_grounding=grade,
        cooling_model="closed_loop_dry",
        cooling_model_source="document",
    )
    rows = build_impact_study(payloads, site="testsite", feed_counts=counts, facility_domain="live")
    project = {r.chapter: r.model for r in rows[15:]}["project"]
    assert project.status == "partial"
    load, cooling = project.stats
    assert load.source == "screening estimate"
    assert "no instrument grounds it" in (load.sub or "")
    assert cooling.evidence == "verified"


def test_a_filed_load_disclosure_grounds_a_second_campus_load() -> None:
    payloads, counts = _two_campuses(it_load_mw=80.0, it_load_grounding="disclosure")
    rows = build_impact_study(payloads, site="testsite", feed_counts=counts, facility_domain="live")
    project = {r.chapter: r.model for r in rows[15:]}["project"]
    assert project.status == "data"
    assert project.stats[0].source == "filed disclosure"


@pytest.mark.parametrize("method_open", [True, False])
def test_a_second_campus_states_the_intake_its_own_record_carries(method_open: bool) -> None:
    """The contract projection holds with or without the separate cooling disclosure."""
    items = build_facility_feed(Settings(site="sidney"))
    assert items is not None
    row = items[0].model_dump(mode="json") | {"is_primary": False}
    if method_open:
        row.update(
            cooling_model="unknown",
            cooling_model_source="assumption",
            cooling_model_citation="Open",
        )
    payloads, counts = _two_campuses(**row)
    rows = build_impact_study(payloads, site="testsite", feed_counts=counts, facility_domain="live")
    water = {r.chapter: r.model for r in rows[15:]}["water-supply"]
    assert water.status == "partial"
    assert "not screened" in water.status_reasons[0]
    (stat,) = water.stats
    assert (stat.value, stat.unit, stat.evidence) == ("0.013", "MGD", "verified")
    assert stat.source == row["makeup_citation"]
    if not method_open:
        assert not water.gaps
        return
    (gap,) = water.gaps
    assert "ties no" not in gap.missing_record and "neither" not in gap.missing_record
    assert "not the cooling method" in gap.missing_record


@pytest.mark.parametrize(
    "second",
    [{"status": "decommissioned"}, {"kind": "paper_mill"}, {"kind": "federal_installation"}],
)
def test_only_a_live_data_center_gets_a_second_study(second: dict[str, Any]) -> None:
    payloads, counts = _two_campuses(**second)
    rows = build_impact_study(payloads, site="testsite", feed_counts=counts, facility_domain="live")
    assert {r.facility_key for r in rows} == {"campus-x"}


def test_inquiry_reads_the_sites_own_study_only() -> None:
    """A second campus's gaps ship after the site's verdicts and must not overwrite them."""
    payloads, counts = _two_campuses()
    rows = build_impact_study(payloads, site="testsite", feed_counts=counts, facility_domain="live")
    feed = _collection_feed("impact-study", ImpactStudyItem, rows)
    assert _study_statuses([feed]) == {r.chapter: r.model.status for r in rows[:15]}


def test_balance_synthesizes_the_screened_chapters() -> None:
    payloads = {"facility": [_facility()], "hydrology-scenarios": [_scenario()]}
    counts = {"facility": 1, "hydrology-scenarios": 1}
    by = _build(payloads, counts)
    m = by["balance"].model
    assert m.status == "partial"
    assert m.status_reasons[0].startswith("synthesizes the screened chapters —")


# --- the gap grammar (the frontend guardrail, enforced at the producer) --------------------
def test_gap_copy_is_a_noun_phrase() -> None:
    by = _build({}, {}, facility_domain="absent")
    for row in by.values():
        for g in row.model.gaps:
            assert not g.missing_record.lower().startswith("no "), (
                f"{row.chapter}: gap copy must complete 'Computing it requires ___'"
            )


# --- curation: one board, one ask — a dangling join refuses the write ----------------------
def test_curated_leads_ride_the_gaps_and_validate_against_the_board() -> None:
    leads = [{"id": lid} for ids in STUDY_GAP_LEADS["lima"].values() for lid in ids]
    by = _build({"leads": leads}, {"leads": len(leads)}, site="lima", facility_domain="absent")
    fiscal = by["fiscal"]
    assert fiscal.model.status == "na"  # facility-less: fiscal watches; the joins still ship
    assert fiscal.lead_ids == ["PRR-04", "GH-35"]
    # An uncurated site ships clean rows — never a borrowed or fuzzy-matched join.
    assert _build({}, {}, site="findlay", facility_domain="absent")["fiscal"].lead_ids == []


def test_unknown_curated_lead_fails_the_export() -> None:
    with pytest.raises(ValueError, match="not on the site's leads board"):
        build_impact_study(
            {"leads": [{"id": "SOMETHING-ELSE"}]},
            site="lima",
            feed_counts={"leads": 1},
            facility_domain="live",
        )


def test_gap_level_joins_attach_only_where_a_gap_has_none() -> None:
    leads = [{"id": lid} for ids in STUDY_GAP_LEADS["lima"].values() for lid in ids]
    payloads = {
        "leads": leads,
        "facility": [_facility(cooling_model="unknown")],
        "hydrology-scenarios": [_scenario()],
    }
    counts = {"leads": len(leads), "facility": 1, "hydrology-scenarios": 1}
    by = _build(payloads, counts, site="lima")
    gaps = by["water-supply"].model.gaps
    assert gaps and gaps[0].lead_ids == ["FORCEMAIN-MGD", "LIMA-WWTP-SHARE", "H1-DRAW"]


# --- JS-parity formatting primitives -------------------------------------------------------
def test_js_number_formatting() -> None:
    assert _js_num(6.0) == "6"  # JS `${6}` — integral floats print bare
    assert _js_num(0.2) == "0.2"
    assert _js_num(_js_round(0.128, 1)) == "0.1"
    assert _js_num(_js_round(347.9)) == "348"
    assert _js_round(2.5) == 3.0  # Math.round half-up, not banker's
    assert _js_to_fixed(5.64, 2) == "5.64"
    assert _js_to_fixed(0.25, 1) == "0.3"  # toFixed on the exact binary value
    # A ratio below 0.05 keeps two significant figures instead of flattening to "0.0x" (#1265).
    # These are the network's two real dilution ratios: Lima's tightest chronic screen and
    # Findlay's. Both published as "0.0x" before the vanish-guard, which reads as *no dilution
    # problem* rather than as the two most effluent-dominated reaches on the network.
    assert _fmt_mult(0.04308778944) == "0.043\u00d7"
    assert _fmt_mult(0.006987209098378379) == "0.0070\u00d7"
    assert _fmt_mult(0.0090484357824) == "0.0090\u00d7"
    # The sub-1 rule widened in #1267, and `_fmt_mult` shares it: a ratio in [0.05, 1) now keeps
    # two significant figures too. The ratio case wanted that already by the argument above.
    assert _fmt_mult(0.42010594704) == "0.42\u00d7"
    assert _fmt_mult(2.2159434569142853) == "2.2\u00d7"
    assert _fmt_mult(12.4) == "12\u00d7"
    assert _fmt_ranged(4.9, None, None, 1) == "4.9"
    assert _fmt_ranged(250.0, 200.0, 300.0, 1) == "250 ± ~50"  # symmetric band → ±
    assert _fmt_ranged(250.0, 240.0, 300.0, 1) == "250 (240\u2013300)"  # asymmetric → range


# --- serialization: the exact camelCase shape the frontend renders verbatim ----------------
def test_model_serializes_with_the_frontend_field_names() -> None:
    by = _build({}, {}, facility_domain="absent")
    row = by["project"].model_dump(mode="json", by_alias=True)
    assert set(row) == {"chapter", "facility_key", "lead_ids", "model"}
    model = row["model"]
    assert {"id", "facilityKey", "status", "statusReasons", "stats", "gaps", "caveats"} <= set(
        model
    )
    gap = model["gaps"][0]
    assert {"wouldScreen", "missingRecord", "producer"} <= set(gap)
    # Plain JSON round-trip — the model IS the frontend's `StudyChapterModel`.
    assert json.loads(json.dumps(row)) == row


# --- integration: the real Lima bundle -----------------------------------------------------
# `lima_bundle` is conftest's session-wide, cross-worker export (#1773) — this module reads
# one feed off it, so it must never pay for an export of its own.
def _impact_study(bundle: Path) -> list[dict[str, Any]]:
    manifest = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
    ref = next(f for f in manifest["feeds"] if f["name"] == "impact-study")
    assert ref["kind"] == "collection"
    return cast(
        "list[dict[str, Any]]", json.loads((bundle / ref["path"]).read_text(encoding="utf-8"))
    )


def test_feed_emitted_at_contract_version(lima_bundle: Path) -> None:
    manifest = json.loads((lima_bundle / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["contract_version"] == _CV
    rows = _impact_study(lima_bundle)
    assert [r["chapter"] for r in rows] == _CHAPTER_IDS


def test_a_groundwater_verdict_never_rests_on_another_states_wells(
    site_bundle: Callable[[str], Path],
) -> None:
    # Fort Wayne is in Allen County, INDIANA. Found by county name it read Lima's Allen County,
    # OHIO well census, shipped Lima's limestone aquifer as a `drawdown` feed and read `data` on
    # it. The well logs are Ohio DNR's, so Fort Wayne has no groundwater screen and says so.
    fort_wayne = site_bundle("fort-wayne")
    feeds = {f["name"] for f in json.loads((fort_wayne / "manifest.json").read_text())["feeds"]}
    assert not {"drawdown", "dewatering"} & feeds
    groundwater = next(r for r in _impact_study(fort_wayne) if r["chapter"] == "groundwater")
    assert groundwater["model"]["status"] == "gap"
    assert groundwater["model"]["stats"] == []


def test_the_shipped_feed_carries_the_place_baseline_beside_the_model(lima_bundle: Path) -> None:
    """#2419 on a real export: the air chapter ships its place baseline next to an untouched
    screen, and no other chapter grows a key (their rows stay byte-identical)."""
    by = {r["chapter"]: r for r in _impact_study(lima_bundle)}
    air = by["air"]
    assert air["model"]["status"] == "data"  # Lima's dispersion screen is what it was
    baseline = air["baseline"]
    assert baseline["status"] == "partial"
    assert baseline["sources"] and "Allen County" in baseline["sources"][0]
    assert all(s["evidence"] == "verified" for s in baseline["stats"])  # the air block
    assert [c for c, r in by.items() if "baseline" in r] == [
        "water-supply",
        "heat",
        "groundwater",
        "stormwater",
        "air",
        "fiscal",
    ]
    deals = by["fiscal"]["baseline"]
    assert deals["status"] == "partial" and len(deals["stats"]) == 3
    assert deals["table"]["rows"][0][0] == "Community reinvestment area"
    flow = by["heat"]["baseline"]
    assert flow["status"] == "partial"
    assert flow["table"]["rows"][0][0] == "Ottawa River at Lima OH (04187100)"
    rain = by["stormwater"]["baseline"]
    assert rain["status"] == "partial" and rain["table"]["rows"][-1][0] == "24 hours"
    ground = by["groundwater"]["baseline"]
    assert ground["status"] == "partial" and ground["table"]["rows"][0][0] == "Limestone"
    assert {s["evidence"] for s in ground["stats"]} == {"verified", "inference"}
    water = by["water-supply"]["baseline"]
    assert water["status"] == "partial" and "Allen County, OH" in water["sources"][0]
    assert water["table"]["rows"][0][0] == "LIMA CITY PWS-AUGLAIZE"


def test_lima_reads_data_dominant_with_fiscal_the_one_partial(lima_bundle: Path) -> None:
    rows = _impact_study(lima_bundle)
    statuses = {r["chapter"]: r["model"]["status"] for r in rows}
    # `gap` -> `partial` when Lima's incentive register landed (`lima/incentive-instruments.yaml`,
    # an `incentive-package` row): the executed CRA agreement and the roadwork agreement are on
    # the record, the accounting is not. No chapter on the reference build reads `gap` now.
    assert statuses["fiscal"] == "partial"
    assert "gap" not in statuses.values()
    # The two corpus-keyed chapters (#1969) read `data` on the reference build: Lima's records
    # feed carries 6 `deeds` rows and a `local-legislation` row beside 46 meetings.
    assert statuses["assembly"] == "data"
    assert statuses["governance"] == "data"
    # Air is `data` only while Lima's committed dispersion run is current; with none, or a stale
    # one, the deck and the inventory still ship and the chapter is `partial`. The balance
    # chapter synthesizes the screened chapters, so it moves with it.
    feed = json.loads((lima_bundle / "feeds" / "air-dispersion.json").read_text())
    ran = any(r["available"] and r["screens"] for r in feed)
    expected = "data" if ran else "partial"
    assert (statuses["air"], statuses["balance"]) == (expected, expected)
    assert sum(1 for s in statuses.values() if s == "data") == (14 if ran else 12)
    # The reference build's rows are facility-keyed to the primary campus.
    assert {r["facility_key"] for r in rows} == {"project-bosc"}
    assert all(r["model"]["facilityKey"] == r["facility_key"] for r in rows)


def test_lima_fiscal_keeps_its_curated_joins_at_partial(lima_bundle: Path) -> None:
    rows = _impact_study(lima_bundle)
    fiscal = next(r for r in rows if r["chapter"] == "fiscal")
    # The row-level joins ship at any verdict. The chapter-level gap panel is composed only when
    # the chapter IS the finding (`gap`), so at `partial` there is no panel for them to ride.
    assert fiscal["lead_ids"] == ["PRR-04", "GH-35"]
    assert fiscal["model"]["gaps"] == []


def test_a_fiscal_gap_carries_the_curated_joins_on_its_panel(
    site_bundle: Callable[[str], Path],
) -> None:
    """Van Wert has no incentive instrument to register, so its fiscal chapter is still the gap."""
    rows = _impact_study(site_bundle("van-wert"))
    fiscal = next(r for r in rows if r["chapter"] == "fiscal")
    assert fiscal["model"]["status"] == "gap"
    assert fiscal["lead_ids"] == ["DEVELOPMENT-AGREEMENT"]
    assert fiscal["model"]["gaps"][0]["leadIds"] == ["DEVELOPMENT-AGREEMENT"]


def test_a_real_figure_never_renders_as_zero() -> None:
    """One decimal at or above 1, two significant figures below — the peer of `statDecimals`.

    Two findings shaped this, and both are about a design low flow being a sub-1 number that one
    decimal cannot carry.

    A value that VANISHED (#1995): Sidney's contracted cooling draw is 0.0146 cfs (3.44M gal/yr,
    stated in an executed service agreement) and its headline stat read "0 cfs", which a reader
    takes as *no draw* rather than *a very small one*.

    A value that merely SHIFTED (#1267), live in three committed bundles: Van Wert's Town Creek
    7Q10 is 0.16 cfs and published as "0.2" — off by 25% on the denominator its whole
    effluent-dominance finding rests on. It never rounded to zero, so the first guard never fired.

    Hence one rule for the whole sub-1 range rather than a patch per symptom. Four committed
    stats moved when this landed, three of them the receiving low flow itself.
    """
    assert _stat_decimals(24.0) == 1
    assert _stat_decimals(1.0) == 1
    assert _stat_decimals(6.19) == 1  # Van Wert's design discharge
    # Below 1, two significant figures (#1267). The old rule only caught a value that ROUNDED TO
    # ZERO, so Van Wert's 0.16 cfs Town Creek 7Q10 published as "0.2" — off by 25% on the
    # denominator its whole effluent-dominance finding rests on. Findlay's 0.21 shifted the same way.
    assert _stat_decimals(0.16) == 2  # Van Wert — the case that forced the widening
    assert _stat_decimals(0.21) == 2  # Findlay
    assert _stat_decimals(0.2) == 2
    # Two SIGNIFICANT FIGURES, not two decimals: the count tracks the leading zeros, so a value an
    # order of magnitude smaller gets an order of magnitude more places ("0.050").
    assert _stat_decimals(0.05) == 3
    assert _stat_decimals(0.0) == 1  # a real zero stays a zero
    assert _stat_decimals(None) == 1
    assert _stat_decimals(0.0146) == 3
    assert _stat_decimals(-0.0146) == 3
    assert _stat_decimals(0.00061) == 5
    assert _fmt_ranged(0.0146, None, None, _stat_decimals(0.0146), "cfs") == "0.015 cfs"
    assert _fmt_ranged(4.85, None, None, _stat_decimals(4.85), "cfs") == "4.9 cfs"


# --- the campus floodplain finding in `stormwater` (#2373) ---------------------------------
def _floodzone(inside: list[str], nearby: list[str]) -> dict[str, Any]:
    """A serialized `campus-floodzone` feed payload."""
    return {
        "footprint": "parcel-assemblage.geojson",
        "in_parcels_zones": inside,
        "nearby_buffer_m": 50,
        "nearby_zones": nearby,
        "firm": "39001C_STUDY1",
        "citation": "FEMA NFHL intersected with the recorded parcel footprints.",
        "source_path": "data/reference/hydrology/testsite/campus-floodzone.yaml",
    }


def test_stormwater_carries_an_sfha_parcel_intersection_as_a_cited_caveat() -> None:
    payloads = {"facility": [_facility()], "campus-floodzone": _floodzone(["AE"], ["AE"])}
    by = _build(payloads, {"facility": 1, "campus-floodzone": 1})
    m = by["stormwater"].model
    # Baseline context alone: the `discharge` rule, never `data` — it screens no runoff.
    assert m.status == "partial"
    assert m.status_reasons == [
        "baseline context only — the project-side record has not been produced"
    ]
    assert m.stats == []  # reference-register context rides in caveats, never a stat
    finding = m.caveats[0]
    assert "recorded campus parcels intersect the FEMA Special Flood Hazard Area (Zone AE)" in (
        finding
    )
    # A PARCEL overlay — never a building-footprint claim.
    assert "parcel overlay, not a building footprint" in finding
    assert "data/reference/hydrology/testsite/campus-floodzone.yaml" in finding
    assert "39001C_STUDY1" in finding
    assert m.caveats[1].startswith("Only the floodplain overlay of the campus parcels")


def test_stormwater_states_a_clean_parcel_screen_and_keeps_its_data_verdict() -> None:
    payloads = {
        "facility": [_facility()],
        "reach-network": [{"id": "r1"}],
        "campus-floodzone": _floodzone([], []),
    }
    by = _build(payloads, {"facility": 1, "reach-network": 1, "campus-floodzone": 1})
    m = by["stormwater"].model
    assert m.status == "data"  # the finding never demotes a screened chapter
    assert m.caveats == [
        "Floodplain [reference]: the recorded campus parcels intersect no FEMA Special Flood "
        "Hazard Area, and none lies within 50 m of them. This is a parcel overlay, not a "
        "building footprint — the parcels are the whole recorded assemblage, and no site plan on "
        "the record places a structure on them. Source: 39001C_STUDY1; finding committed at "
        "data/reference/hydrology/testsite/campus-floodzone.yaml."
    ]


def test_stormwater_names_a_nearby_zone_without_claiming_an_intersection() -> None:
    payloads = {"facility": [_facility()], "campus-floodzone": _floodzone([], ["AE (FLOODWAY)"])}
    by = _build(payloads, {"facility": 1, "campus-floodzone": 1})
    finding = by["stormwater"].model.caveats[0]
    assert (
        "intersect no FEMA Special Flood Hazard Area, but Zone AE (FLOODWAY) lies within 50 m"
        in (finding)
    )


def test_stormwater_without_a_finding_is_unchanged() -> None:
    by = _build({"facility": [_facility()]}, {"facility": 1})
    m = by["stormwater"].model
    assert m.status == "gap"
    assert m.caveats == [] and m.stats == []
    # ... and a facility-less site stays a watch state even with a finding on file.
    by = _build({"campus-floodzone": _floodzone(["AE"], [])}, {"campus-floodzone": 1})
    assert by["stormwater"].model.status == "na"
    assert by["stormwater"].model.caveats == []


# --- the air chapter's three states (#1998) ------------------------------------------------
_FINAL = "the final air permit naming the generator fleet is already on the record."
_DRAFT = "a DRAFT air permit naming the generator fleet is already on the record"
_PENDING = "an air-permit application is on the record here"
_NOTHING = "an air-permit application for this project's backup generators — none is on the record."

_FLEET = {"air_permit_citation": "Permit X", "genset_count": 10, "genset_rating_basis": "disclosed"}


def _filing(action: str, permit: str = "P1", group: str = "permits-epa") -> dict[str, Any]:
    fields = {"program": "Air Permit-to-Install", "action": action, "permit_no": permit}
    return {"rel": f"x/{permit}.{action}.yaml", "group": group, "fields": fields}


def _air_gap(records: list[dict[str, Any]], **facility: Any) -> Any:
    payloads = {"facility": [_facility(**facility)], "records": records}
    model = _build(payloads, {"facility": 1, "records": len(records)})["air"].model
    assert model.status == "gap"  # the verdict never moves: no dispersion screen exists
    assert model.status_reasons == [model.gaps[0].missing_record]
    return model.gaps[0]


def test_air_gap_nothing_filed() -> None:
    assert _air_gap([]).missing_record == _NOTHING
    fields = {"program": "Surface Water Permit-to-Install", "action": "application"}
    water = {"rel": "x/w.yaml", "group": "permits-epa", "fields": fields}
    assert _air_gap([water]).missing_record == _NOTHING


@pytest.mark.parametrize("group", ["permits-epa", "permits-idem"])
def test_air_gap_application_pending(group: str) -> None:
    gap = _air_gap([_filing("application", group=group)])
    assert _PENDING in gap.missing_record
    assert gap.producer is not None and "Ohio" not in gap.producer


def test_air_gap_an_issued_permit_is_not_a_pending_application() -> None:
    """Bowling Green: a FINAL air permit for another emitter, none for the campus's gensets."""
    records = [_filing("application"), _filing("draft"), _filing("final permit issued")]
    assert _air_gap(records).missing_record == _NOTHING
    # ...and it does not mask a second permit that is still pending.
    assert _PENDING in _air_gap([*records, _filing("application", "P2")]).missing_record


@pytest.mark.parametrize(
    ("basis", "expected"),
    [("draft_pending", _DRAFT), ("disclosed", _FINAL), ("draft_only", _FINAL), ("derived", _FINAL)],
)
def test_air_gap_permit_names_the_fleet(basis: str, expected: str) -> None:
    # Off the facility row alone: no permit record, so no custodian spelling can matter.
    gap = _air_gap([], **{**_FLEET, "genset_rating_basis": basis})
    assert expected in gap.missing_record
    assert "has not been run for this site" in gap.missing_record
    assert gap.producer is not None and "not a records request" in gap.producer


def test_air_gap_a_citation_without_a_fleet_names_no_fleet() -> None:
    assert _air_gap([], air_permit_citation="Permit X").missing_record == _NOTHING


@pytest.mark.parametrize(
    ("site", "expected"),
    [
        # Portsmouth left this list when its permit was wired: its chapter is never a gap
        # (test_air_follows_the_committed_run_on_the_exported_bundles).
        ("sandusky", _FINAL),
        ("fort-wayne", _FINAL),
        ("springfield", _FINAL),
        ("sidney", _DRAFT),
        ("bowling-green", _NOTHING),
    ],
)
def test_air_gap_matches_the_committed_record(
    site_bundle: Callable[[str], Path], site: str, expected: str
) -> None:
    feeds = site_bundle(site) / "feeds"
    payloads = {
        name: json.loads((feeds / f"{name}.json").read_text())
        for name in ("facility", "records", "leads")
    }
    counts = {name: len(rows) for name, rows in payloads.items()}
    model = _build(payloads, counts, site=site)["air"].model
    assert model.status == "gap"
    assert expected in model.status_reasons[0]


# --- fiscal: the sentence follows what the register HOLDS, never the row's existence ---------
_FISCAL_EXECUTED = "the incentive instruments are on the record, but the accounting is not"
_FISCAL_AUTHORIZED = (
    "the acts that authorize the incentives are on the record, but no executed agreement is"
)
_FISCAL_UNADOPTED = "only as a proposed or unexecuted text"
_FISCAL_NOTHING = "no fiscal accounting and no incentive instrument is on the record"


def _register(*held: str) -> dict[str, Any]:
    """An `incentive-package` row whose register lists one instrument per ``held`` value."""
    return {
        "group": "incentive-package",
        "fields": {
            "incentive_instruments": [{"id": f"I{i}", "held": h} for i, h in enumerate(held)]
        },
    }


def _fiscal(records: list[dict[str, Any]], **facility: Any) -> Any:
    payloads = {"facility": [_facility(**facility)], "records": records}
    return _build(payloads, {"facility": 1, "records": len(records)})["fiscal"].model


@pytest.mark.parametrize(
    ("records", "status", "reason"),
    [
        # No register at all: the designed gap.
        ([], "gap", _FISCAL_NOTHING),
        ([{"group": "agreements"}], "gap", _FISCAL_NOTHING),
        # A register that holds an instrument's TEXT only as a draft or a form shows no incentive
        # granted — the row exists and the chapter is still the finding.
        ([_register("proposed-text", "unexecuted-form")], "gap", _FISCAL_UNADOPTED),
        ([_register("bill-as-introduced", "recital-only", "not-held")], "gap", _FISCAL_UNADOPTED),
        # A register that names instruments and holds NONE of their text must not be described
        # as holding a proposed one: it reads exactly as a site with no register does.
        ([_register("not-held")], "gap", _FISCAL_NOTHING),
        ([_register("recital-only", "not-held")], "gap", _FISCAL_NOTHING),
        ([_register("not-held"), _register("proposed-text")], "gap", _FISCAL_UNADOPTED),
        # The act is on the record (signed, or adopted per the body's minutes); the agreement
        # it authorizes is not.
        ([_register("authorizing-act-only", "not-held")], "partial", _FISCAL_AUTHORIZED),
        ([_register("signed-ordinance", "proposed-text")], "partial", _FISCAL_AUTHORIZED),
        ([_register("signed-resolution")], "partial", _FISCAL_AUTHORIZED),
        # One executed agreement is enough, in any register, beside anything else.
        ([_register("authorizing-act-only", "executed")], "partial", _FISCAL_EXECUTED),
        ([_register("proposed-text"), _register("executed")], "partial", _FISCAL_EXECUTED),
        # The older whole-document register (Sidney) carries no per-instrument list.
        (
            [{"group": "incentive-package", "fields": {"development_agreement": {}}}],
            "partial",
            _FISCAL_EXECUTED,
        ),
        ([{"group": "incentive-package"}], "partial", _FISCAL_EXECUTED),
        # ...unless it states its standing once, as `instruments_held` (Urbana: the ordinances
        # are on the record, the one agreement only as a draft exhibit).
        (
            [
                {
                    "group": "incentive-package",
                    "fields": {"instruments_held": "authorizing-act-only"},
                }
            ],
            "partial",
            _FISCAL_AUTHORIZED,
        ),
        (
            [{"group": "incentive-package", "fields": {"instruments_held": "proposed-text"}}],
            "gap",
            _FISCAL_UNADOPTED,
        ),
        (
            [{"group": "incentive-package", "fields": {"instruments_held": "who knows"}}],
            "gap",
            _FISCAL_NOTHING,
        ),
    ],
)
def test_fiscal_sentence_follows_what_the_register_holds(
    records: list[dict[str, Any]], status: str, reason: str
) -> None:
    model = _fiscal(records)
    assert model.status == status
    assert len(model.status_reasons) == 1
    assert reason in model.status_reasons[0]


def test_fiscal_a_held_value_outside_the_vocabulary_never_flatters() -> None:
    """A typo'd standing must not promote a draft to an agreement, or an absence to a draft."""
    model = _fiscal([_register("Executed", "signed")])
    assert model.status == "gap"
    assert _FISCAL_NOTHING in model.status_reasons[0]


@pytest.mark.parametrize(
    ("records", "says", "never_says"),
    [
        ([_register("executed")], "The incentive instruments ARE on the record", "as a recital"),
        (
            [_register("authorizing-act-only")],
            "the executed agreement that would fix the trade's terms is not",
            "ARE on the record",
        ),
        ([_register("proposed-text")], "not an instrument", "ARE on the record"),
        ([_register("not-held")], "not an instrument", "ARE on the record"),
        ([], "not an instrument", "ARE on the record"),
    ],
)
def test_fiscal_caveat_is_gated_on_the_same_standing_as_the_verdict(
    records: list[dict[str, Any]], says: str, never_says: str
) -> None:
    """The caveat one line under the verdict must not claim what the verdict said is missing."""
    caveats = " ".join(_fiscal(records, disclosed_investment_usd=1.0e9).caveats)
    assert "$1.0B" in caveats
    assert says in caveats
    assert never_says not in caveats


def test_small_investment_disclosure_preserves_the_committed_amount() -> None:
    caveats = " ".join(_fiscal([], disclosed_investment_usd=60_000_000).caveats)
    assert "$60,000,000" in caveats


@pytest.mark.parametrize(
    ("site", "status", "reason"),
    [
        # Executed agreements are in the corpus.
        ("lima", "partial", _FISCAL_EXECUTED),
        ("troy-piqua", "partial", _FISCAL_EXECUTED),
        (
            "sidney",
            "partial",
            _FISCAL_EXECUTED,
        ),  # five resolutions, each with its executed agreement
        # Signed legislation, no executed agreement.
        ("wilmington", "partial", _FISCAL_AUTHORIZED),
        ("springfield", "partial", _FISCAL_AUTHORIZED),
        # Adoption on the body's minutes only.
        ("sandusky", "partial", _FISCAL_AUTHORIZED),
        ("bowling-green", "partial", _FISCAL_AUTHORIZED),
        ("fort-wayne", "partial", _FISCAL_AUTHORIZED),
        # Two ordinances on the minutes; the one agreement is a draft attached to its ordinance.
        ("urbana", "partial", _FISCAL_AUTHORIZED),
        # No instrument obtainable: still the designed gap.
        ("van-wert", "gap", _FISCAL_NOTHING),
        ("west-union", "gap", _FISCAL_NOTHING),
        ("findlay", "gap", _FISCAL_NOTHING),
        ("portsmouth", "gap", _FISCAL_NOTHING),
        ("wpafb", "gap", _FISCAL_NOTHING),
    ],
)
def test_fiscal_sentence_is_true_of_each_committed_register(
    site_bundle: Callable[[str], Path], site: str, status: str, reason: str
) -> None:
    rows = _impact_study(site_bundle(site))
    model = next(r for r in rows if r["chapter"] == "fiscal")["model"]
    assert model["status"] == status
    assert reason in model["statusReasons"][0]


def test_fiscal_caveat_does_not_deny_a_filed_figure_the_verdict_states() -> None:
    """At `data` the disclosed-investment caveat must not say the accounting is missing."""
    report = {
        "report_year": 2028,
        "figures": [
            {"property": "real", "measure": "forgone", "column": "cy", "amount_usd": 412500}
        ],
    }
    row = {
        "register": "ez",
        "status": "matched",
        "matched_on": "company name and date",
        "register_data_date": "2026-12-23",
        "reports": [report],
    }
    payloads = {
        "facility": [_facility(disclosed_investment_usd=1.0e9)],
        "records": [_register("executed")],
        "local-incentives": [row],
    }
    counts = {"facility": 1, "records": 1, "local-incentives": 1}
    by = _build(payloads, counts)
    model = by["fiscal"].model
    assert model.status == "data"
    assert len(model.caveats) == 1
    assert "separate from the tax paid and tax forgone filed with the State" in model.caveats[0]
    assert "accounting" not in " ".join([*model.status_reasons, *model.caveats])
    # The balance chapter still leaves fiscal out, at `data` as at `partial`.
    without = _build(
        {k: v for k, v in payloads.items() if k != "local-incentives"},
        {"facility": 1, "records": 1},
    )
    assert by["balance"].model == without["balance"].model


# --- the air chapter is `data` only on a dispersion RUN ---------------------------------------
_NOT_RUN = "the dispersion engine has not been run — no concentration is published"


def _air_status(rows: list[dict[str, Any]], *, scenarios: int = 0) -> Any:
    payloads = {"facility": [_facility(**_FLEET)], "air-dispersion": rows}
    counts = {"facility": 1, "air-dispersion": len(rows), "air-scenarios": scenarios}
    return _build(payloads, counts)["air"].model


def test_air_reads_data_only_when_every_pollutant_has_a_run() -> None:
    """One current pollutant must not stand for the site: the withheld one may be the one over."""
    nox = {"pollutant": "NOx", "available": True, "screens": [{"averaging_period": "1"}]}
    co = {"pollutant": "CO", "available": True, "screens": [{"averaging_period": "1"}]}
    model = _air_status([nox, co], scenarios=3)
    assert (model.status, model.status_reasons) == ("data", [])

    stale_nox = {"pollutant": "NOx", "available": False, "screens": [], "run": {"state": "stale"}}
    mixed = _air_status([stale_nox, co], scenarios=3)
    assert mixed.status == "partial"
    assert mixed.status_reasons == [
        "the NOx run is stale: the inputs changed after modeling, so the concentrations are "
        "withheld until a re-run",
        "the published screen covers only CO, which says nothing about the rest",
    ]
    never_co = {"pollutant": "CO", "available": False, "screens": []}
    assert _air_status([nox, never_co], scenarios=3).status_reasons == [
        "the CO run is not committed, so no concentration is published",
        "the published screen covers only NOx, which says nothing about the rest",
    ]


def test_air_deck_without_a_run_is_partial_and_says_what_is_on_the_record() -> None:
    deck = {"pollutant": "NOx", "available": False, "screens": [], "any_naaqs_exceeded": None}
    with_inventory = _air_status([deck], scenarios=3)
    assert with_inventory.status == "partial"
    assert with_inventory.status_reasons == [
        "the permit-basis emissions inventory and the dispersion model deck are on the record, "
        f"but {_NOT_RUN}"
    ]
    # The inventory is named only where the air-scenarios feed carries it.
    assert _air_status([deck]).status_reasons == [
        f"the dispersion model deck is on the record, but {_NOT_RUN}"
    ]


def test_air_row_marked_available_with_no_screen_is_not_a_run() -> None:
    assert _air_status([{"available": True, "screens": []}]).status == "partial"
    assert _air_status([{"available": False, "screens": [{}]}]).status == "partial"


@pytest.mark.parametrize("site", ["lima", "portsmouth"])
def test_air_follows_the_committed_run_on_the_exported_bundles(
    site_bundle: Callable[[str], Path], site: str
) -> None:
    """Both sites carry a committed run. The chapter is `data` exactly while every pollutant
    publishes screened concentrations, and falls back to `partial` when a run is absent or
    stale — so this holds on either side of a permit correction made without an engine."""
    feeds = site_bundle(site) / "feeds"
    rows = json.loads((feeds / "air-dispersion.json").read_text())
    assert rows
    # A row never publishes half a result: screens exist exactly when the run is current.
    for row in rows:
        assert bool(row["available"]) == bool(row["screens"])
        assert row["available"] == ((row.get("run") or {}).get("state") == "current")
    shipped = {r["chapter"]: r for r in json.loads((feeds / "impact-study.json").read_text())}
    air = shipped["air"]["model"]
    if all(r["available"] for r in rows):
        assert air["status"] == "data" and air["statusReasons"] == []
    else:
        # Every pollutant the site screens must have a current run; the reasons say which lack one.
        assert air["status"] == "partial"
        assert air["statusReasons"] == dispersion_flags(rows, has_inventory=True)
