"""Site graph/timeline feed exporters (#620): sets→sorted lists, ``""``→None, Counter→dict."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from watermark.pipeline.entities import Entity, EntityGraph, Relationship
from watermark.pipeline.timeline import TimelineEvent
from watermark.site.graph import export_entities, export_relationships, export_timeline


def test_export_timeline_carries_fields_and_a_document_citation() -> None:
    events = [
        TimelineEvent(
            date="2025-08-13",
            category="deed_recorded",
            title="Seven-parcel deed recorded",
            source="recorder/deed.yaml",
            ref="instr-8300",
            parties=("Bistrozzi LLC",),
            detail="340.2 ac",
            also_sources=("auditor/transfer.yaml",),
        )
    ]
    out = export_timeline(events)
    assert len(out) == 1
    e = out[0]
    assert e.title == "Seven-parcel deed recorded"
    assert e.ref == "instr-8300"
    assert e.parties == ["Bistrozzi LLC"]  # tuple → list
    assert e.also_sources == ["auditor/transfer.yaml"]
    assert e.citation.source == "recorder/deed.yaml"
    assert e.citation.source_kind == "document"


def _order_event(**kw: object) -> TimelineEvent:
    return TimelineEvent(
        date="2026-07-16",
        category="enforcement_order",
        title="Ohio EPA NOV — City of Lima",
        source="oepa/lima/edoc-4192703.order.yaml",
        **kw,  # type: ignore[arg-type]
    )


_DOC = "oepa/lima/edoc-4192703.pdf"


def test_export_timeline_cites_the_document_and_a_one_based_page_list() -> None:
    """The locator the envelope declared reaches the citation, lifted exactly as a record's is."""
    (row,) = export_timeline(
        [_order_event(source_doc=f"data/documents/{_DOC}", source_pages=(0, 3))],
        doc_index={_DOC: ("pdf", True)},
    )
    assert row.citation.source == "oepa/lima/edoc-4192703.order.yaml"
    assert row.source_doc_rel == _DOC
    assert row.citation.page == 1
    assert row.citation.pages == [1, 4]  # a list — never "1-4", which claims two unread pages


def test_export_timeline_single_page_read_is_one_page_and_no_span() -> None:
    (row,) = export_timeline(
        [_order_event(source_doc=f"data/documents/{_DOC}", source_pages=(1,))],
        doc_index={_DOC: ("pdf", True)},
    )
    assert (row.citation.page, row.citation.pages) == (2, None)


def test_export_timeline_never_invents_a_page_for_a_pageless_source() -> None:
    """`pages_read: []` (a native Word letter) names the document and no page at all."""
    doc = "oepa/lima/letter.doc"
    (row,) = export_timeline(
        [_order_event(source_doc=f"data/documents/{doc}", source_pages=())],
        doc_index={doc: ("office", False)},
    )
    assert row.source_doc_rel == doc
    assert (row.citation.page, row.citation.pages) == (None, None)


def test_export_timeline_names_no_document_the_catalog_does_not_hold() -> None:
    """The records-feed discipline (#276): an uncatalogued source is not offered as a document.

    The page locator still rides — it is the envelope's declaration, not a catalog join.
    """
    event = _order_event(source_doc=f"data/documents/{_DOC}", source_pages=(0,))
    for index in (None, {}, {"oepa/lima/other.pdf": ("pdf", True)}):
        (row,) = export_timeline([event], doc_index=index)  # type: ignore[arg-type]
        assert row.source_doc_rel is None
        assert row.citation.page == 1


def test_export_timeline_leaves_an_envelope_less_event_unlocated() -> None:
    (row,) = export_timeline([_order_event()], doc_index={_DOC: ("pdf", True)})
    assert row.source_doc_rel is None
    assert (row.citation.page, row.citation.pages) == (None, None)


def test_the_lima_bundle_locates_its_enforcement_orders(lima_bundle: Path) -> None:
    """End to end on the shared export: no order row is a bare extraction path any more."""
    rows = json.loads((lima_bundle / "feeds" / "timeline.json").read_text(encoding="utf-8"))
    docs = {
        e["rel"]
        for c in json.loads((lima_bundle / "feeds" / "documents.json").read_text(encoding="utf-8"))
        for e in c["entries"]
    }
    orders = [r for r in rows if r["category"] == "enforcement_order"]
    assert orders
    for r in orders:
        assert r["source_doc_rel"] in docs, r["source"]
    assert any(r["citation"]["pages"] for r in orders)  # a multi-page read stays a list
    assert any(r["citation"]["page"] is None for r in orders)  # and the pageless one stays bare


def test_export_entities_sorts_sets_and_keeps_role_counts() -> None:
    g = EntityGraph()
    g.entities["GOOGLE"] = Entity(
        key="GOOGLE",
        kind="corporate",
        classification="operator",
        variants={"Google LLC", "Google"},
        signals={"offtaker", "anchor"},
        roles=Counter({"applicant": 2, "grantee": 1}),
        parcels={"P2", "P1"},
        sources={"s2", "s1"},
    )
    g.entities["TRUST"] = Entity(key="TRUST", kind="trust", classification="seller")
    out = export_entities(g)
    # Sorted by (kind, key): corporate GOOGLE before trust TRUST.
    assert [n.key for n in out] == ["GOOGLE", "TRUST"]
    node = out[0]
    assert node.variants == ["Google", "Google LLC"]  # set → sorted list
    assert node.signals == ["anchor", "offtaker"]
    assert node.parcels == ["P1", "P2"]
    assert node.sources == ["s1", "s2"]
    assert node.roles == {"applicant": 2, "grantee": 1}  # Counter → dict, most_common order


def test_export_relationships_blanks_overlay_to_none() -> None:
    g = EntityGraph()
    g.relationships.append(
        Relationship(
            src="A", rel="owned_by", dst="GOOGLE", source="s1"
        )  # relation_class="" default
    )
    g.relationships.append(
        Relationship(
            src="B",
            rel="operates",
            dst="C",
            source="s2",
            relation_class="adverse",
            relation_basis="cited",
        )
    )
    out = export_relationships(g)
    assert out[0].relation_class is None and out[0].relation_basis is None  # "" → None
    assert out[1].relation_class == "adverse" and out[1].relation_basis == "cited"
