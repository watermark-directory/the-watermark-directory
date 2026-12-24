"""Which committed extractions say what produced them, and which do not (#2469).

A reviewed extraction may be re-run under a newer model. A re-run is compared with the file it
replaces, and that comparison needs to know what produced the file being replaced. Since #2469
the extract stage writes a ``producer`` block (model id + run date) on every extraction it
makes. Everything committed before that carries none.

**Those are marked, not backfilled.** ``data/producer-unrecorded.yaml`` lists each one by
path. It sits beside ``data/sites.yaml``, outside ``data/extracted/``, so that no corpus
loader, records feed or retrieval index reads a list of filenames as a record.

"Unrecorded" is the whole of what it says. No model id is attached, because none was written
down when the file was made, and the default that happens to be configured today is not
evidence of what ran then. Some of the listed files were never model output at all: a person
read a clean text layer, wrote the render envelope by hand, and says so in a ``method`` key.
The list does not sort those out. It records one fact, that the ``producer`` field is empty.

**The list only shrinks.** There is deliberately no command that regenerates it: a generator
would bless whatever is on disk, and a new extraction with no producer is the state this exists
to end. An entry leaves when its file is re-run (the new file carries a producer) or removed.
:func:`audit` is the check, in both directions, in the idiom of ``corpus_peers.KNOWN_UNSOURCED``:

* a render extraction with no producer that is **not** listed is ``unlisted``;
* a listed file that now **has** a producer, or is gone, is ``stale`` and its entry is deleted;
* a ``producer`` block that does not validate is ``malformed``, never quietly "unrecorded".

Only render extractions are in scope: files carrying the envelope the extract stage writes
(:data:`~watermark.models.RENDER_ENVELOPE_KEYS`, or an OPC page's). Registers, ledgers, watches,
filename maps and declared transcriptions are hand-authored, are not model output, and are
never asked for a producer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from watermark.config import Settings, get_settings
from watermark.models import RENDER_ENVELOPE_KEYS, Producer
from watermark.yamlio import safe_load

MANIFEST_NAME = "producer-unrecorded.yaml"

# How many extractions had no recorded producer when the list was frozen (2026-12-24, #2469).
# A ceiling, lowered as entries leave. It is what stops the list from being grown by hand: a
# rename keeps the count, a new unrecorded file does not.
UNRECORDED_CEILING = 270

# The keys an OPC page extraction is written with (``PageExtraction``). It has no ``kind``, so
# ``RENDER_ENVELOPE_KEYS`` alone would miss it.
PAGE_ENVELOPE_KEYS = frozenset({"doc_id", "source_path", "page_index", "pdf_page", "dpi"})


def is_render_extraction(data: Any) -> bool:
    """Whether ``data`` carries the envelope the extract stage writes."""
    return isinstance(data, dict) and (
        RENDER_ENVELOPE_KEYS.issubset(data) or PAGE_ENVELOPE_KEYS.issubset(data)
    )


@dataclass(frozen=True)
class ProducerAudit:
    """Every render extraction under ``data/extracted``, sorted by what it says of its producer."""

    recorded: dict[str, Producer] = field(default_factory=dict)
    unrecorded: list[str] = field(default_factory=list)  # listed, and still without one
    unlisted: list[str] = field(default_factory=list)  # no producer, and not on the list
    stale: list[str] = field(default_factory=list)  # listed, but recorded now, or gone
    malformed: dict[str, str] = field(default_factory=dict)  # a producer block that won't load

    @property
    def over_ceiling(self) -> bool:
        return len(self.unrecorded) > UNRECORDED_CEILING

    @property
    def ok(self) -> bool:
        return not (self.unlisted or self.stale or self.malformed or self.over_ceiling)

    def by_model(self) -> dict[str, int]:
        """Recorded extractions counted by the model id that was asked for."""
        counts: dict[str, int] = {}
        for producer in self.recorded.values():
            counts[producer.model] = counts.get(producer.model, 0) + 1
        return dict(sorted(counts.items()))


def manifest_path(settings: Settings | None = None) -> Path:
    return (settings or get_settings()).data_dir / MANIFEST_NAME


def load_unrecorded(settings: Settings | None = None) -> list[str]:
    """The listed paths, relative to ``data/extracted``. Empty when there is no list."""
    path = manifest_path(settings)
    if not path.is_file():
        return []
    data = safe_load(path.read_text(encoding="utf-8")) or {}
    listed = data.get("unrecorded") if isinstance(data, dict) else None
    if not isinstance(listed, list) or not all(isinstance(p, str) for p in listed):
        raise ValueError(f"{path}: `unrecorded` must be a list of paths")
    if len(set(listed)) != len(listed):
        raise ValueError(f"{path}: a path is listed twice")
    return listed


def _extraction_files(root: Path) -> list[Path]:
    return sorted({*root.rglob("*.yaml"), *root.rglob("*.yml")})


def audit(settings: Settings | None = None) -> ProducerAudit:
    """Read every committed extraction and reconcile it against the unrecorded list."""
    settings = settings or get_settings()
    root = settings.extracted_dir
    listed = set(load_unrecorded(settings))

    recorded: dict[str, Producer] = {}
    unrecorded: list[str] = []
    unlisted: list[str] = []
    malformed: dict[str, str] = {}
    seen: set[str] = set()

    for path in _extraction_files(root):
        rel = path.relative_to(root).as_posix()
        try:
            data = safe_load(path.read_text(encoding="utf-8"))
        except yaml.YAMLError:
            continue  # a file that does not parse is another test's finding, not this one's
        if not is_render_extraction(data):
            continue
        seen.add(rel)
        block = data.get("producer")
        if block is None:
            (unrecorded if rel in listed else unlisted).append(rel)
            continue
        try:
            recorded[rel] = Producer.model_validate(block)
        except ValidationError as exc:
            malformed[rel] = "; ".join(
                f"{'.'.join(str(p) for p in e['loc']) or 'producer'}: {e['msg']}"
                for e in exc.errors()
            )

    # Listed, but the file now carries a producer, is gone, or is no longer a render extraction.
    stale = sorted(rel for rel in listed if rel in recorded or rel not in seen)
    return ProducerAudit(
        recorded=recorded,
        unrecorded=unrecorded,
        unlisted=unlisted,
        stale=stale,
        malformed=malformed,
    )
