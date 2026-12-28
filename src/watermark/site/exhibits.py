"""Publish a curated set of source PDFs as downloadable exhibits.

Reads ``data/site/exhibits.yaml`` (a hand-curated allowlist), copies each
standalone PDF into ``<web>/exhibits/``, and for a ``pages`` range slices just
those pages out of a large bundle with :mod:`pypdf` so the full (often >100 MB)
document is never republished. Source PDFs live under ``data/documents`` and are
held in the artifact vault (#2147) — :func:`build_exhibits` needs the real bytes and reports a
missing file as *unavailable* rather than aborting; :func:`export_exhibits` reads the committed
record and does not.
"""

from __future__ import annotations

import shutil
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from watermark.logging import get_logger
from watermark.site.feeds import ExhibitItem
from watermark.yamlio import safe_load

log = get_logger(__name__)


@dataclass
class Exhibit:
    slug: str
    title: str
    caption: str
    source: str  # relative to data/documents
    pages: str | None  # "317-327", 0-based inclusive, or None for the whole file
    available: bool
    out_name: str | None  # filename under exhibits/, when available


def _parse_range(spec: str) -> tuple[int, int]:
    """Parse a ``"a-b"`` (or ``"a"``) 0-based inclusive page range."""
    if "-" in spec:
        lo, hi = spec.split("-", 1)
        return int(lo), int(hi)
    n = int(spec)
    return n, n


def _slice_pdf(src: Path, dst: Path, pages: str) -> None:
    """Write ``dst`` containing only ``pages`` (0-based inclusive) of ``src``."""
    from pypdf import PdfReader, PdfWriter

    reader = PdfReader(str(src))
    writer = PdfWriter()
    lo, hi = _parse_range(pages)
    last = len(reader.pages) - 1
    for i in range(max(lo, 0), min(hi, last) + 1):
        writer.add_page(reader.pages[i])
    with dst.open("wb") as fh:
        writer.write(fh)


def build_exhibits(manifest_path: Path, documents_dir: Path, exhibits_dir: Path) -> list[Exhibit]:
    """Copy/slice every manifest exhibit into ``exhibits_dir``; return their status."""
    if not manifest_path.exists():
        log.info("site.exhibits.no_manifest", path=str(manifest_path))
        return []
    raw = safe_load(manifest_path.read_text(encoding="utf-8")) or {}
    entries: list[dict[str, Any]] = raw.get("exhibits") or []

    exhibits_dir.mkdir(parents=True, exist_ok=True)
    results: list[Exhibit] = []
    for entry in entries:
        slug = str(entry["slug"])
        source = str(entry["source"])
        pages = entry.get("pages")
        pages = str(pages) if pages is not None else None
        src = documents_dir / source
        available = src.is_file()
        out_name: str | None = None
        if available:
            out_name = f"{slug}.pdf"
            dst = exhibits_dir / out_name
            try:
                if pages:
                    _slice_pdf(src, dst, pages)
                else:
                    shutil.copy2(src, dst)
            except Exception as exc:  # a corrupt/locked source must not kill the build
                log.warning("site.exhibits.copy_failed", slug=slug, error=str(exc).splitlines()[0])
                available, out_name = False, None
        else:
            log.warning("site.exhibits.missing", slug=slug, source=source)
        results.append(
            Exhibit(
                slug=slug,
                title=str(entry.get("title", slug)),
                caption=str(entry.get("caption", "")),
                source=source,
                pages=pages,
                available=available,
                out_name=out_name,
            )
        )
    log.info(
        "site.exhibits.built",
        total=len(results),
        available=sum(1 for e in results if e.available),
    )
    return results


def export_exhibits(manifest_path: Path, documents_dir: Path) -> list[ExhibitItem]:
    """Export the curated exhibit allowlist as :class:`ExhibitItem` items.

    The data peer of :func:`build_exhibits` — same ``data/site/exhibits.yaml`` allowlist,
    but read-only: it reports each exhibit's metadata and whether its source is available,
    without copying or slicing any PDF (no side effects for the bundle).

    ``available`` asks the same three witnesses as the documents feed
    (:func:`watermark.site.documents._document_stat`): the bytes on this disk, a Git-LFS
    pointer, or the committed ``vault.yaml`` record (#2147). It used to ask only the first, so
    on a checkout that had not run ``watermark documents hydrate`` every exhibit read
    "source not materialized" while the documents feed listed the same source as available —
    the export answered differently depending on what happened to be on the disk.
    """
    from watermark.site.documents import _document_stat, _recorded_artifacts

    if not manifest_path.exists():
        return []
    raw = safe_load(manifest_path.read_text(encoding="utf-8")) or {}
    entries: list[dict[str, Any]] = raw.get("exhibits") or []
    recorded = _recorded_artifacts(documents_dir)
    items: list[ExhibitItem] = []
    for entry in entries:
        source = str(entry["source"])
        pages = entry.get("pages")
        artifact = recorded.get(source)
        _, available, _ = _document_stat(
            documents_dir / source, artifact.bytes if artifact is not None else None
        )
        items.append(
            ExhibitItem(
                slug=str(entry["slug"]),
                title=str(entry.get("title", entry["slug"])),
                caption=str(entry.get("caption", "")),
                source=source,
                pages=str(pages) if pages is not None else None,
                available=available,
            )
        )
    return items


def publishable_exhibit_sources(items: Iterable[ExhibitItem]) -> list[str]:
    """Exhibit source rels eligible for the publish-allowlist auto-include (#1301).

    A curated exhibit auto-publishes its ``source`` document — but **only when the exhibit
    is the whole file**. A **page-sliced** exhibit (``pages`` set) publishes just its
    derivative slice (``exhibits/<slug>.pdf``, carved precisely so "the full document is
    never republished"); auto-including its full ``source`` rel would republish the entire
    bundle via ``/api/doc``, defeating the slice — e.g. the AEDG ``PRR-01-bundle.ocr.pdf``,
    whose pp. 91-295 are private-party deeds/closings. A sliced source that *should* be
    served whole is added to ``published-documents.yaml`` explicitly, behind a recorded
    publication review — never silently through the slice.
    """
    return [it.source for it in items if it.pages is None]
