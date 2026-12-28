"""Redacted public copies: the original is never published, and the copy really lost the content."""

from __future__ import annotations

import hashlib
import io
from pathlib import Path

import pypdf
import pytest
from PIL import Image, ImageDraw

from watermark.config import get_settings
from watermark.redacted_copies import (
    MANIFEST_RELPATH,
    Redaction,
    RedactionError,
    check,
    load_redactions,
    make_copy,
    redacted_rel,
    verify_copy,
)
from watermark.site.documents import PublishAllowlist, build_documents, export_documents
from watermark.site.documents import load_publish_allowlist as load_policy

SOURCE = "town/minutes/x.pdf"
COPY = "town/minutes-redacted/x.redacted.pdf"
BOX = (0.5, 0.25, 0.9, 0.35)


def _pdf(pages: int = 2, *, footer: str = "blue") -> bytes:
    """A scan-like PDF: one image per page, each with a mark inside ``BOX``."""
    images = []
    for i in range(pages):
        image = Image.new("RGB", (850, 1100), "white")
        draw = ImageDraw.Draw(image)
        draw.rectangle((500, 300, 700, 350), fill=(200, 30 * i, 30))
        draw.rectangle((100, 700, 300 + 50 * i, 760), fill=footer if i == 0 else "blue")
        images.append(image)
    out = io.BytesIO()
    images[0].save(out, format="PDF", save_all=True, append_images=images[1:], resolution=100)
    return out.getvalue()


def _entry(source: bytes, /, **over: object) -> Redaction:
    row = {
        "source": SOURCE,
        "copy": COPY,
        "source_title": "Minutes",
        "removed": "a street address",
        "reason": "It is probably a home.",
        "pages": [{"page": 2, "boxes": [BOX]}],
        "source_sha256": hashlib.sha256(source).hexdigest(),
        "review": {"by": "x", "date": "2026-12-24"},
    }
    return Redaction.model_validate(row | over)


def _manifest(path: Path, source: str = SOURCE) -> None:
    path.write_text(
        f"redactions:\n- source: {source}\n  copy: {redacted_rel(source)}\n"
        "  source_title: Minutes\n  removed: a street address\n  reason: Probably a home.\n"
        "  pages:\n  - {page: 2, boxes: [[0.5, 0.25, 0.9, 0.35]]}\n"
        f"  source_sha256: {'ab' * 32}\n  review: {{by: x}}\n",
        encoding="utf-8",
    )


# --- the gate -----------------------------------------------------------------------------------
def test_a_redacted_source_is_never_published_however_it_is_cleared(tmp_path: Path) -> None:
    policy = tmp_path / "published-documents.yaml"
    policy.write_text(
        f"collections:\n  - town\nglobs:\n  - 'town/*/*.pdf'\ndocuments:\n  - {SOURCE}\n",
        encoding="utf-8",
    )
    assert load_policy(policy, exhibit_sources=[SOURCE]).is_published(SOURCE)  # the control

    _manifest(tmp_path / "redactions.yaml")
    allowlist = load_policy(policy, exhibit_sources=[SOURCE])
    assert not allowlist.is_published(SOURCE)
    assert allowlist.is_published(COPY)


def test_a_copy_is_not_public_outside_a_cleared_boundary(tmp_path: Path) -> None:
    (tmp_path / "published-documents.yaml").write_text("collections: []\n", encoding="utf-8")
    _manifest(tmp_path / "redactions.yaml")
    assert not load_policy(tmp_path / "published-documents.yaml").is_published(COPY)


@pytest.mark.parametrize("text", ["", "redactions:\n", "redactions:\n- source: a/b/c.pdf\n", "[["])
def test_a_malformed_manifest_stops_the_build(tmp_path: Path, text: str) -> None:
    (tmp_path / "published-documents.yaml").write_text("collections: [town]\n", encoding="utf-8")
    (tmp_path / "redactions.yaml").write_text(text, encoding="utf-8")
    with pytest.raises(RedactionError):
        load_policy(tmp_path / "published-documents.yaml")


def test_a_repeated_key_cannot_empty_the_manifest(tmp_path: Path) -> None:
    manifest = tmp_path / "redactions.yaml"
    _manifest(manifest)
    text = manifest.read_text(encoding="utf-8")
    assert len(load_redactions(manifest)) == 1  # the control
    for repeated in (
        text + "redactions: []\n",
        text.replace("  reason:", "  reason: x\n  reason:"),
    ):
        manifest.write_text(repeated, encoding="utf-8")
        with pytest.raises(RedactionError, match="repeated"):
            load_redactions(manifest)


@pytest.mark.parametrize(
    "source", [f"./{SOURCE}", "town//minutes/x.pdf", f"/{SOURCE}", "a/../b/c/x.pdf"]
)
def test_a_source_the_gate_could_not_match_is_refused(source: str) -> None:
    with pytest.raises(ValueError, match="not a plain"):
        _entry(b"", source=source)


def test_both_halves_carry_the_label_in_the_feed(tmp_path: Path) -> None:
    source = _pdf()
    for rel in (SOURCE, COPY):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_bytes(source)
    allowlist = PublishAllowlist(collections=frozenset({"town"}), redactions=(_entry(source),))
    assert build_documents(tmp_path).collections
    (feed,) = export_documents(tmp_path, allowlist=allowlist, scope=None)
    by_rel = {e.rel: e for e in feed.entries}
    original, copy = by_rel[SOURCE], by_rel[COPY]
    assert original.redaction is not None and copy.redaction is not None
    assert (original.published, original.redaction.role, original.redaction.counterpart) == (
        False,
        "original",
        COPY,
    )
    assert (copy.published, copy.redaction.role, copy.redaction.counterpart) == (
        True,
        "copy",
        SOURCE,
    )


# --- the copy -----------------------------------------------------------------------------------
def test_the_copy_drops_the_original_page_and_keeps_the_rest() -> None:
    source = _pdf(3)
    copy = make_copy(source, _entry(source))
    before, after = pypdf.PdfReader(io.BytesIO(source)), pypdf.PdfReader(io.BytesIO(copy))
    assert len(after.pages) == 3
    assert after.pages[0].images[0].data == before.pages[0].images[0].data
    assert before.pages[1].images[0].data not in copy
    assert "REDACTED COPY" in (after.metadata or {})["/Title"]


def test_a_box_drawn_over_the_page_is_refused() -> None:
    """The classic failure: it looks redacted, and the content is still in the file."""
    source = _pdf()
    writer = pypdf.PdfWriter(clone_from=io.BytesIO(source))
    overlay = Image.new("RGB", (850, 1100), "black")
    buffer = io.BytesIO()
    overlay.save(buffer, format="PDF", resolution=100)
    writer.pages[1].merge_page(pypdf.PdfReader(io.BytesIO(buffer.getvalue())).pages[0])
    out = io.BytesIO()
    writer.write(out)
    with pytest.raises(RedactionError, match="still in the file"):
        verify_copy(source, out.getvalue(), _entry(source))


def test_an_orphaned_original_page_is_refused() -> None:
    source = _pdf()
    entry = _entry(source)
    writer = pypdf.PdfWriter(clone_from=io.BytesIO(make_copy(source, entry)))
    leaked = pypdf.PdfReader(io.BytesIO(source)).pages[1]["/Resources"]["/XObject"]  # type: ignore[index]
    for ref in leaked.values():
        writer._add_object(ref.get_object().clone(writer))
    out = io.BytesIO()
    writer.write(out)
    with pytest.raises(RedactionError, match="still in the file"):
        verify_copy(source, out.getvalue(), entry)


def _shared_resources(*, page_one_draws_it: bool) -> bytes:
    """Two pages sharing one ``/XObject`` dictionary, as many PDF writers lay them out."""
    from pypdf.generic import DictionaryObject, NameObject, StreamObject

    writer = pypdf.PdfWriter(clone_from=io.BytesIO(_pdf()))
    images = [next(iter(p["/Resources"]["/XObject"].values())) for p in writer.pages]  # type: ignore[index]
    shared = DictionaryObject(
        {
            NameObject("/XObject"): DictionaryObject(
                {NameObject(f"/I{i}"): image.indirect_reference for i, image in enumerate(images)}
            )
        }
    )
    for i, page in enumerate(writer.pages):
        draw = StreamObject()
        extra = b" q 50 0 0 50 0 0 cm /I1 Do Q" if i == 0 and page_one_draws_it else b""
        draw.set_data(b"q 612 0 0 792 0 0 cm /I%d Do Q" % i + extra)
        page[NameObject("/Resources")] = shared
        page[NameObject("/Contents")] = writer._add_object(draw)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def test_a_redacted_image_listed_by_a_kept_page_is_refused() -> None:
    source = _shared_resources(page_one_draws_it=False)
    with pytest.raises(RedactionError, match="still in the file"):
        make_copy(source, _entry(source))
    # An image the kept page really draws is part of that page, not a leak from the other one.
    source = _shared_resources(page_one_draws_it=True)
    make_copy(source, _entry(source))


def test_a_missed_box_or_a_changed_page_is_refused() -> None:
    source = _pdf()
    copy = make_copy(source, _entry(source))
    elsewhere = _entry(source, pages=[{"page": 2, "boxes": [(0.1, 0.8, 0.4, 0.9)]}])
    with pytest.raises(RedactionError, match="not blacked out"):
        verify_copy(source, copy, elsewhere)
    with pytest.raises(RedactionError, match="page 1 changed"):
        verify_copy(_pdf(footer="green"), copy, _entry(source))


def test_a_copy_is_only_made_from_the_bytes_the_entry_names() -> None:
    with pytest.raises(RedactionError, match="not the ones"):
        make_copy(_pdf(3), _entry(_pdf()))


def test_a_page_listed_twice_is_refused() -> None:
    with pytest.raises(ValueError, match="listed twice"):
        _entry(b"", pages=[{"page": 2, "boxes": [BOX]}, {"page": 2, "boxes": [(0, 0, 0.1, 0.1)]}])


def test_an_entry_must_place_the_copy_beside_its_source() -> None:
    with pytest.raises(ValueError, match="copy must be"):
        _entry(b"", copy="town/minutes/x.redacted.pdf")
    with pytest.raises(ValueError, match="directly in its collection"):
        redacted_rel("town/x.pdf")


# --- the committed corpus -----------------------------------------------------------------------
def test_the_committed_redactions_hold() -> None:
    data_dir = get_settings().data_dir
    assert check(data_dir) == []
    entries = load_redactions(data_dir / MANIFEST_RELPATH)
    assert entries
    allowlist = load_policy(data_dir / "site" / "published-documents.yaml")
    for entry in entries:
        assert not allowlist.is_published(entry.source)
        assert allowlist.is_published(entry.copy_rel)
