"""The producer record on an extraction, and the list of those that have none (#2469).

A reviewed extraction may be re-run under a newer model, and a re-run is compared with what it
replaces. These tests hold the three things that comparison rests on: a new extraction says
what produced it, nothing is ever given a producer it did not record, and the committed files
that predate the field are listed as unrecorded by a list that cannot grow.

No network or API key: the Anthropic client and the PDF are fakes.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import yaml
from pydantic import ValidationError

from watermark import yamlio
from watermark.agent.extractor import StructuredExtractor
from watermark.config import Settings
from watermark.models import (
    Estimate,
    NpdesExtraction,
    NpdesPermit,
    PageExtraction,
    Producer,
)
from watermark.pipeline import producers
from watermark.pipeline.extract import (
    UnrecordedProducerError,
    extract_document,
    extract_opc_page,
    save_doc_extraction,
    save_extraction,
)
from watermark.pipeline.ingest import SourceDocument

_ESTIMATE = {
    "name": "Cole/Diller Roundabout",
    "sections": [{"name": "ROADWAY", "subtotal": 109307, "line_items": []}],
    "construction_subtotal": 1228174,
    "markups": [{"label": "Contingency", "rate": 0.25, "amount": 307044}],
    "total": 1535218,
    "confidence": "high",
}


class _Client:
    """Stand-in for ``anthropic.Anthropic`` whose response names ``response_model``."""

    def __init__(self, tool_input: dict[str, Any], response_model: str | None = None) -> None:
        block = SimpleNamespace(type="tool_use", name="record_extraction", input=tool_input)
        reply = SimpleNamespace(content=[block])
        if response_model is not None:
            reply.model = response_model

        class _Messages:
            def create(self, **kwargs: Any) -> Any:
                return reply

        self.messages = _Messages()


class _Pdf:
    page_count = 3

    def page_text(self, index: int) -> str:
        return "Tetra Tech Opinion of Probable Project Cost"

    def render_page_png(self, index: int, *, dpi: int | None = None) -> bytes:
        return b"\x89PNG-fake"

    def page_size_points(self, index: int) -> tuple[float, float]:
        return (612.0, 792.0)

    def close(self) -> None:
        pass


class _NamelessExtractor:
    """An injected extractor that names no model, as a test double or a caller's own might."""

    def extract(self, target: Any, **kwargs: Any) -> Any:
        return target.model_validate(_ESTIMATE)


def _doc() -> SourceDocument:
    return SourceDocument(
        path=Path("/data/documents/aedg/PRR-01-bundle.ocr.pdf"),
        doc_id="PRR-01-bundle-abcd1234",
        suffix=".pdf",
        size_bytes=1,
        collection="aedg",
    )


def _today() -> dt.date:
    return dt.datetime.now(dt.UTC).date()


# --- the extract stage records what produced a read --------------------------
def test_a_page_extraction_records_the_model_asked_for_and_the_run_date() -> None:
    extractor = StructuredExtractor(client=_Client(_ESTIMATE), model="model-asked-for")
    extraction = extract_opc_page(_doc(), 0, extractor=extractor, pdf=_Pdf())  # type: ignore[arg-type]

    assert extraction.producer is not None
    assert extraction.producer.model == "model-asked-for"
    assert extraction.producer.run_on == _today()
    # The fake response named no model, so there is nothing to set beside the one asked for.
    assert extraction.producer.response_model is None


def test_a_document_extraction_records_its_producer() -> None:
    extractor = StructuredExtractor(
        client=_Client({"permit_no": "2PH00006"}), model="model-asked-for"
    )
    extraction = extract_document(_doc(), kind="npdes", extractor=extractor, pdf=_Pdf())  # type: ignore[arg-type]

    assert extraction.producer == Producer(model="model-asked-for", run_on=_today())


def test_the_id_the_response_named_is_kept_only_where_it_differs() -> None:
    same = StructuredExtractor(client=_Client(_ESTIMATE, "alias"), model="alias")
    resolved = StructuredExtractor(client=_Client(_ESTIMATE, "alias-20260101"), model="alias")

    plain = extract_opc_page(_doc(), 0, extractor=same, pdf=_Pdf())  # type: ignore[arg-type]
    pinned = extract_opc_page(_doc(), 0, extractor=resolved, pdf=_Pdf())  # type: ignore[arg-type]

    assert plain.producer is not None and plain.producer.response_model is None
    assert pinned.producer is not None
    assert pinned.producer.model == "alias"  # what was asked for is never overwritten
    assert pinned.producer.response_model == "alias-20260101"


def test_the_producer_is_what_the_extractor_was_given_not_the_configured_default() -> None:
    settings = Settings(extract_model="configured-default")
    extractor = StructuredExtractor(client=_Client(_ESTIMATE), model="override", settings=settings)
    extraction = extract_opc_page(
        _doc(),
        0,
        extractor=extractor,
        pdf=_Pdf(),  # type: ignore[arg-type]
        settings=settings,
    )
    assert extraction.producer is not None and extraction.producer.model == "override"


# --- nothing is given a producer it did not record ---------------------------
def test_an_extractor_that_names_no_model_yields_no_producer() -> None:
    settings = Settings(extract_model="configured-default")
    extraction = extract_opc_page(
        _doc(),
        0,
        extractor=_NamelessExtractor(),  # type: ignore[arg-type]
        pdf=_Pdf(),  # type: ignore[arg-type]
        settings=settings,
    )
    # Not "configured-default": that is what would have been asked for, not what was.
    assert extraction.producer is None


def test_saving_a_page_extraction_with_no_producer_is_refused(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path)
    extraction = PageExtraction(
        doc_id="d",
        source_path="/x",
        page_index=0,
        pdf_page=1,
        dpi=300,
        estimate=Estimate.model_validate(_ESTIMATE),
    )
    with pytest.raises(UnrecordedProducerError, match="records no producer"):
        save_extraction(extraction, settings=settings)
    assert not list(settings.extracted_dir.rglob("*.yaml"))


def test_saving_a_document_extraction_with_no_producer_is_refused(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path)
    extraction = NpdesExtraction(
        doc_id="d", source_path="/x/p.pdf", kind="npdes", dpi=150, permit=NpdesPermit()
    )
    with pytest.raises(UnrecordedProducerError):
        save_doc_extraction(extraction, settings=settings)
    assert not list(settings.extracted_dir.rglob("*.yaml"))


def test_a_saved_extraction_carries_its_producer_and_reads_back(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path)
    extraction = NpdesExtraction(
        doc_id="d",
        source_path="/x/p.pdf",
        kind="npdes",
        dpi=150,
        permit=NpdesPermit(permit_no="2PH00006"),
        producer=Producer(
            model="alias", response_model="alias-20260101", run_on=dt.date(2026, 12, 24)
        ),
    )
    path = save_doc_extraction(extraction, settings=settings)

    written = yamlio.safe_load(path.read_text(encoding="utf-8"))
    assert written["producer"] == {
        "model": "alias",
        "response_model": "alias-20260101",
        "run_on": dt.date(2026, 12, 24),
    }
    assert NpdesExtraction.model_validate(written).producer == extraction.producer


def test_a_committed_extraction_without_the_field_loads_as_unrecorded() -> None:
    old = {"doc_id": "d", "source_path": "/x/p.pdf", "kind": "npdes", "dpi": 150, "permit": {}}
    assert NpdesExtraction.model_validate(old).producer is None


def test_a_producer_block_refuses_a_key_it_does_not_define() -> None:
    with pytest.raises(ValidationError):
        Producer.model_validate({"modle": "x", "run_on": "2026-12-24"})
    with pytest.raises(ValidationError):
        Producer.model_validate({"model": "x", "run_on": "2026-12-24", "note": "?"})
    with pytest.raises(ValidationError):
        Producer.model_validate({"model": "", "run_on": "2026-12-24"})


# --- the unrecorded list, reconciled in both directions ----------------------
_ENVELOPE = {"doc_id": "d", "source_path": "data/documents/x.pdf", "kind": "npdes", "dpi": 150}


def _tree(tmp_path: Path, files: dict[str, Any], listed: list[str] | None) -> Settings:
    settings = Settings(data_dir=tmp_path)
    for rel, data in files.items():
        path = settings.extracted_dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump(data), encoding="utf-8")
    if listed is not None:
        producers.manifest_path(settings).write_text(
            yaml.safe_dump({"unrecorded": listed}), encoding="utf-8"
        )
    return settings


def test_the_audit_sorts_every_render_extraction_into_one_state(tmp_path: Path) -> None:
    recorded = {**_ENVELOPE, "producer": {"model": "m", "run_on": "2026-12-24"}}
    settings = _tree(
        tmp_path,
        {
            "oepa/recorded.npdes.yaml": recorded,
            "oepa/listed.npdes.yaml": _ENVELOPE,
            "oepa/new-and-silent.npdes.yaml": _ENVELOPE,
            "oepa/rerun.npdes.yaml": recorded,
            "oepa/broken.npdes.yaml": {**_ENVELOPE, "producer": {"model": "m"}},
            # Hand-authored: not model output, never asked for a producer.
            "sidney/regulatory-watch.yaml": {"meta": {"checked_on": "2026-12-18"}},
            "commissioners/minutes/filename-map.yaml": {"aliases": []},
        },
        listed=["oepa/listed.npdes.yaml", "oepa/rerun.npdes.yaml", "oepa/removed.npdes.yaml"],
    )
    result = producers.audit(settings)

    assert sorted(result.recorded) == ["oepa/recorded.npdes.yaml", "oepa/rerun.npdes.yaml"]
    assert result.by_model() == {"m": 2}
    assert result.unrecorded == ["oepa/listed.npdes.yaml"]
    assert result.unlisted == ["oepa/new-and-silent.npdes.yaml"]
    # Recorded since it was listed, or no longer there: either way the entry is deleted.
    assert result.stale == ["oepa/removed.npdes.yaml", "oepa/rerun.npdes.yaml"]
    assert list(result.malformed) == ["oepa/broken.npdes.yaml"]
    assert "run_on" in result.malformed["oepa/broken.npdes.yaml"]
    assert not result.ok


def test_an_opc_page_extraction_is_in_scope_though_it_has_no_kind(tmp_path: Path) -> None:
    page = {"doc_id": "d", "source_path": "x", "page_index": 0, "pdf_page": 1, "dpi": 300}
    settings = _tree(tmp_path, {"aedg/sheet.p1.opc.yaml": page}, listed=[])
    assert producers.audit(settings).unlisted == ["aedg/sheet.p1.opc.yaml"]


def test_a_null_producer_is_unrecorded_not_recorded(tmp_path: Path) -> None:
    settings = _tree(tmp_path, {"oepa/a.npdes.yaml": {**_ENVELOPE, "producer": None}}, listed=[])
    result = producers.audit(settings)
    assert result.unlisted == ["oepa/a.npdes.yaml"] and not result.recorded


def test_a_path_listed_twice_is_refused(tmp_path: Path) -> None:
    settings = _tree(tmp_path, {}, listed=["a.yaml", "a.yaml"])
    with pytest.raises(ValueError, match="listed twice"):
        producers.load_unrecorded(settings)


# --- the committed corpus ----------------------------------------------------
def test_every_committed_extraction_records_a_producer_or_is_listed_unrecorded() -> None:
    """The gate. A new extraction with no producer fails here; so does an entry left behind.

    Fix a finding at its source. Do not add a path to ``data/producer-unrecorded.yaml`` and do
    not write a ``producer`` block by hand from the configured default: the list only shrinks,
    and a producer is written by what produced the file.
    """
    result = producers.audit(Settings())

    assert not result.unlisted, (
        "render extractions with no producer that are not on the unrecorded list "
        f"(the extract stage writes one; nothing is added to the list): {result.unlisted}"
    )
    assert not result.stale, (
        "listed as unrecorded, but the file now records a producer or is gone. Delete the "
        f"entry and lower UNRECORDED_CEILING: {result.stale}"
    )
    assert not result.malformed, f"producer blocks that do not validate: {result.malformed}"
    assert len(result.unrecorded) <= producers.UNRECORDED_CEILING, (
        f"the unrecorded list has grown to {len(result.unrecorded)} "
        f"(ceiling {producers.UNRECORDED_CEILING}); nothing is ever added to it"
    )


def test_the_ceiling_is_the_count_not_a_margin() -> None:
    """Lowered with every entry that leaves, so the room to add one back never opens."""
    assert len(producers.load_unrecorded(Settings())) == producers.UNRECORDED_CEILING
