"""Adams County has one campus and two historical steam stations."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from watermark.config import Settings
from watermark.models import NpdesFactSheetRecord
from watermark.pipeline.corpus import DECLINED, _classify, load_corpus
from watermark.pipeline.entities import build_entity_graph
from watermark.pipeline.timeline import build_timeline
from watermark.site.facility import build_facility_feed
from watermark.site.records import load_records
from watermark.sites import (
    FacilityKind,
    FacilityLifecycle,
    SiteFacility,
    active_profile,
    effective_corpus_scope,
    get_profile,
)
from watermark.yamlio import safe_load


def test_stations_match_their_own_discharge_records() -> None:
    profile = get_profile("west-union")
    campus, *stations, plant = profile.facilities
    assert plant.works is not None
    assert profile.campus is campus
    assert campus.key == "buck-canyon"
    assert profile.has_facility_power_basis
    extracted = Path(__file__).resolve().parents[1] / "data/extracted"
    for facility, permit in zip(stations, ("OH0004316", "OH0060046"), strict=True):
        assert facility.kind is FacilityKind.STEAM_ELECTRIC_STATION
        assert facility.is_instrument_grounded
        station = facility.station
        assert station is not None
        record = safe_load((extracted / station.record_relpath).read_text())
        assert facility.name == record["facility_name"]
        assert facility.operator == record["applicant"]
        assert station.record_relpath in (facility.operator_citation or "")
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
    assert [row.key for row in rows] == [
        "buck-canyon",
        "stuart-station",
        "killen-station",
        "npdes-oh0028088",
    ]
    assert rows[0].is_primary
    for row in rows[1:]:
        assert not row.is_primary
        assert row.parcels_relpath is row.footprint_relpath is None
        assert row.it_load_mw is row.genset_count is None
        assert row.cooling_model == "off"


STATION_RECORDS = {
    "oepa/west-union/OH0004316.station.yaml": ("0IB00049", "2011-12-14", "2012-01-14"),
    "oepa/west-union/OH0060046.station.yaml": ("0IB00022", "2019-08-13", "2019-09-13"),
}


def test_every_published_west_union_permit_reaches_the_corpus() -> None:
    """The cross-site guard reads selectable sites only, and West Union is not one yet."""
    settings = Settings(site="west-union")
    corpus = load_corpus(settings)
    published = {
        r.rel
        for r in load_records(
            settings.extracted_dir, scope=effective_corpus_scope(active_profile(settings))
        )
        if r.group == "permits-npdes"
    }
    claimed = {
        rel
        for bucket in (corpus.permits, corpus.dmr_records, corpus.general_permits)
        for rel, _ in bucket
    }
    assert set(STATION_RECORDS) <= published
    assert not published - claimed
    assert not corpus.rejected


def test_station_records_reach_the_timeline_and_the_entity_graph() -> None:
    settings = Settings(site="west-union")
    corpus = load_corpus(settings)
    events = build_timeline(corpus, include_curated=False, settings=settings)
    graph = build_entity_graph(corpus, settings=settings)
    for rel, (permit_base, notice, comment_end) in STATION_RECORDS.items():
        dated = {e.category: e for e in events if e.source == rel}
        assert dated["npdes_public_notice"].date == notice
        assert dated["npdes_comment_deadline"].date == comment_end
        sheet = f"data/documents/oepa/west-union/{permit_base}.fs.pdf"
        assert all((e.source_doc, e.source_pages) == (sheet, (0,)) for e in dated.values())
        edges = {r.rel for r in graph.relationships if r.source == rel}
        assert edges == {"operates", "discharges_to"}
        assert f"npdes:{permit_base}" in graph.entities


def test_a_fact_sheet_record_is_claimed_by_kind_and_must_pin_its_source() -> None:
    extracted = Path(__file__).resolve().parents[1] / "data/extracted"
    record = safe_load((extracted / next(iter(STATION_RECORDS))).read_text())
    assert _classify(record) == "npdes_fact_sheet"
    assert _classify({**record, "meta": {**record["meta"], "kind": "meeting-index"}}) == DECLINED
    for key, bad in (("sha256", "unknown"), ("path", "notes/0IB00049.fs.pdf")):
        sheet = {**record["meta"]["fact_sheet"], key: bad}
        with pytest.raises(ValidationError, match=key):
            NpdesFactSheetRecord.model_validate(
                {**record, "meta": {**record["meta"], "fact_sheet": sheet}}
            )


def test_station_records_pin_the_vaulted_bytes() -> None:
    root = Path(__file__).resolve().parents[1]
    vault = safe_load((root / "data/documents/oepa/vault.yaml").read_text())
    held = {f"data/{a['rel']}": a["sha256"] for a in vault["artifacts"]}
    for rel in STATION_RECORDS:
        sheet = safe_load((root / "data/extracted" / rel).read_text())["meta"]["fact_sheet"]
        assert held[sheet["path"]] == sheet["sha256"]


def test_redacted_epa_copies_belong_to_adams_county() -> None:
    rel = "oepa/west-union-redacted/edoc-1663359.redacted.pdf"
    assert effective_corpus_scope(get_profile("west-union")).contains(rel)
    assert not effective_corpus_scope(get_profile("lima")).contains(rel)
