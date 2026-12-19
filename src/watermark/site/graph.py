"""Export the cross-document layer (timeline + entity graph) as typed bundle feeds.

Reuses the structured returns of :func:`watermark.pipeline.timeline.build_timeline` and
:func:`watermark.pipeline.entities.build_entity_graph` and emits the :mod:`watermark.site.feeds`
models the Astro frontend reads. (The legacy markdown ``render_*`` peers were removed at
the SSG-cutover cleanup, #603 — ``export.py`` was already the only live path.)
"""

from __future__ import annotations

from watermark.pipeline.entities import EntityGraph
from watermark.pipeline.timeline import TimelineEvent
from watermark.site.feeds import (
    Citation,
    EntityNode,
    RelationshipEdge,
    RenderClass,
    TimelineEntry,
)
from watermark.site.records import normalize_source_rel, page_locator


def export_timeline(
    events: list[TimelineEvent],
    *,
    doc_index: dict[str, tuple[RenderClass, bool]] | None = None,
) -> list[TimelineEntry]:
    """Export the assembled chronology as :class:`TimelineEntry` items (data peer of render).

    A row's citation is the records feed's citation for the same artifact: ``source`` is the
    reviewed extraction, ``page``/``pages`` the 1-based locator lifted from the pages the
    artifact's envelope declares it read, and ``source_doc_rel`` the document itself — joined
    through ``doc_index`` on the same terms as a record (#276), so it is set only when the
    declared ``source_path`` resolves to a catalogued file and never names a document the
    bundle cannot serve. An event whose builder carries no envelope locator (``source_doc``
    empty, ``source_pages`` empty) gets none of the three: nothing is derived here.

    The pages are the pages the READ consulted, as on a record — a superset of wherever the
    one dated fact sits, and never narrowed to a single page the envelope did not name.
    """
    out: list[TimelineEntry] = []
    for e in events:
        page, pages = page_locator(e.source_pages)
        src_rel = normalize_source_rel(e.source_doc)
        catalogued = doc_index is not None and src_rel is not None and src_rel in doc_index
        out.append(
            TimelineEntry(
                date=e.date,
                category=e.category,
                title=e.title,
                ref=e.ref,
                parties=list(e.parties),
                detail=e.detail,
                source=e.source,
                also_sources=list(e.also_sources),
                source_doc_rel=src_rel if catalogued else None,
                citation=Citation(source=e.source, source_kind="document", page=page, pages=pages),
            )
        )
    return out


def export_entities(graph: EntityGraph) -> list[EntityNode]:
    """Export resolved entities as :class:`EntityNode` items (sets → sorted lists)."""
    return [
        EntityNode(
            key=ent.key,
            display=ent.display,
            kind=ent.kind,
            classification=ent.classification,
            relation_class=ent.relation_class,
            relation_basis=ent.relation_basis,
            variants=sorted(ent.variants),
            signals=sorted(ent.signals),
            roles=dict(ent.roles.most_common()),
            parcels=sorted(ent.parcels),
            addresses=sorted(ent.addresses),
            sources=sorted(ent.sources),
            lei=ent.lei,
            uei=ent.uei,
            federal_obligations=ent.federal_obligations,
        )
        for ent in sorted(graph.entities.values(), key=lambda e: (e.kind, e.key))
    ]


def export_relationships(graph: EntityGraph) -> list[RelationshipEdge]:
    """Export graph edges as :class:`RelationshipEdge` items (``""`` overlay → ``None``)."""
    return [
        RelationshipEdge(
            src=r.src,
            rel=r.rel,
            dst=r.dst,
            date=r.date,
            ref=r.ref,
            source=r.source,
            relation_class=r.relation_class or None,
            relation_basis=r.relation_basis or None,
        )
        for r in graph.relationships
    ]
