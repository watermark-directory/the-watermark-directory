"""#1952 — an Ohio SOS filing shelved under ``sos/<slug>/`` reaches that site's record and no other.

The convention is documented in ``data/documents/sos/README.md``. It adds no scope code: the
``*/<slug>`` rule from #1405 (``watermark.sites._eponymous_prefixes``) already claims
``sos/<slug>/``. This module proves the whole round trip end to end, at the layers that feed the
``entities`` / ``relationships`` feeds, so a later change to any one of them can't silently send
a peer's LLC graph back into Lima's Allen County record:

1. extract mirrors the site segment (``documents/sos/<slug>/x.pdf`` → ``extracted/sos/<slug>/``);
2. the corpus loader puts the filing in **that** site's ``filings`` and nobody else's;
3. the entity graph registers the filing's registrant and agent edge for that site only.

The filings here are **synthetic fixtures** written into ``tmp_path``. There is no real peer
SOS filing in the corpus yet (#1951 pins the route), and a fabricated one must never be
committed. The entity names say FIXTURE so nobody can mistake them for a record.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from watermark.config import Settings
from watermark.pipeline.corpus import load_corpus
from watermark.pipeline.entities._graph import build_entity_graph
from watermark.pipeline.extract import _collection_dir


def _filing(entity: str, doc_id: str, source_rel: str) -> dict[str, object]:
    """A minimal schema-valid ``SosExtraction`` payload (shape of the committed Lima filings)."""
    return {
        "doc_id": f"fixture-{doc_id}",
        "source_path": f"data/documents/{source_rel}",
        "kind": "sos",
        "pages_read": [0],
        "dpi": 200,
        "source_text_excerpt": "FIXTURE — not a record",
        "filing": {
            "confidence": "high",
            "warnings": [],
            "entity_name": entity,
            "filing_id": doc_id,
            "filing_type": "Registration of a Foreign Limited Liability Company",
            "entity_type": "foreign LLC",
            "jurisdiction": "Delaware",
            "filing_date": "2026-01-02",
            "effective_date": "2026-01-02",
            "registered_agent": f"{entity} AGENT SERVICES INC",
            "agent_address": "1 Fixture Way, Columbus, OH 43215",
            "organizer": None,
            "organizer_address": None,
            "principal_address": None,
            "officers": [],
        },
    }


# (shelf under data/extracted, entity name). The flat `permits/` row is the anti-pattern: it is
# what a peer filing shelved the legacy way would look like, and it must land in LIMA, which is
# exactly why new pulls must not go there.
_SHELVED = {
    "sos/van-wert/fixture-van-wert-llc-sos-209900000001.sos.yaml": "FIXTURE VAN WERT HOLDINGS LLC",
    "sos/lima/fixture-lima-llc-sos-209900000002.sos.yaml": "FIXTURE LIMA HOLDINGS LLC",
    "permits/fixture-flat-llc-sos-209900000003.sos.yaml": "FIXTURE FLAT SHELVED LLC",
}


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    root = tmp_path / "data"
    for i, (rel, entity) in enumerate(sorted(_SHELVED.items())):
        path = root / "extracted" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        source_rel = rel.removesuffix(".sos.yaml") + ".pdf"
        doc = _filing(entity, f"2099000000{i:02d}", source_rel)
        path.write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")
    return root


def _filed_entities(site: str, data_dir: Path) -> tuple[set[str], set[str]]:
    """(filing rels in the site's corpus, registrant names in the site's entity graph)."""
    settings = Settings(site=site, data_dir=data_dir)
    corpus = load_corpus(settings)
    assert not corpus.rejected, corpus.rejected  # a schema drift must fail here, not hide
    graph = build_entity_graph(corpus, settings=settings)
    registrants = {
        variant
        for e in graph.entities.values()
        if e.roles.get("registrant")
        for variant in e.variants
    }
    return {rel for rel, _ in corpus.filings}, registrants


def test_sos_slug_shelf_reaches_its_own_site_only(data_dir: Path) -> None:
    rels, names = _filed_entities("van-wert", data_dir)
    assert rels == {"sos/van-wert/fixture-van-wert-llc-sos-209900000001.sos.yaml"}
    assert names == {"FIXTURE VAN WERT HOLDINGS LLC"}


def test_lima_reads_its_own_and_legacy_shelves_but_not_a_peers(data_dir: Path) -> None:
    rels, names = _filed_entities("lima", data_dir)
    assert rels == {
        "sos/lima/fixture-lima-llc-sos-209900000002.sos.yaml",
        "permits/fixture-flat-llc-sos-209900000003.sos.yaml",
    }
    assert "FIXTURE VAN WERT HOLDINGS LLC" not in names


def test_an_unrelated_peer_sees_none_of_them(data_dir: Path) -> None:
    rels, names = _filed_entities("findlay", data_dir)
    assert rels == set()
    assert names == set()


def test_extract_mirrors_the_sos_site_segment(data_dir: Path) -> None:
    settings = Settings(site="van-wert", data_dir=data_dir)
    src = settings.documents_dir / "sos" / "van-wert" / "fixture-llc-sos-209900000001.pdf"
    assert _collection_dir(str(src), settings) == settings.extracted_dir / "sos" / "van-wert"
    # No site segment → flattened to the collection, i.e. Lima's reference record.
    flat = settings.documents_dir / "sos" / "fixture-llc-sos-209900000004.pdf"
    assert _collection_dir(str(flat), settings) == settings.extracted_dir / "sos"
