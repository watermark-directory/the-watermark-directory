"""The citizen-PII screen: detectors, reader, ledger."""

from __future__ import annotations

from pathlib import Path

import pytest

from watermark.documents import pii_screen as ps


def _kinds(text: str) -> set[str]:
    return {f.kind for f in ps.detect(text)}


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        ("Incident# 123-45-6789", "ssn"),
        ("Incident# I123-45-6789\nSSN: 123-45-6789", "ssn"),
        ("SSN: EPA 1234\n(123-45-6789)", "ssn"),
        ("Applicant SSN: 123-45-6789", "ssn"),
        ("Name: J. Doe  DOB: 04/12/1961", "dob"),
        ("Date of Birth March 3, 1970", "dob"),
        ("contact me at jdoe1961@gmail.com", "personal-email"),
        ("Cell: (419) 555-0134", "personal-phone"),
        ("419-555-0134 (mobile)", "personal-phone"),
        (
            "Name Address City State Zip\nJane Roe 1192 Maple Ln Van Wert OH 45891",
            "residential-roster",
        ),
        (
            "Jane Roe 1192 Maple Ln\nJohn Poe 121 E 2nd St\nAnn Moe 1017 Birch Dr\nVan Wert, OH 45891",
            "residential-roster",
        ),
    ],
)
def test_each_detector_fires(text: str, kind: str) -> None:
    assert kind in _kinds(text)


@pytest.mark.parametrize(
    "text",
    [
        "EPA Form 4104 (720-05-3910)",  # a form number in the SSN shape
        "EPA 1234 \n(123-45-6789)",
        "Incident# I123-45-6789",
        "Permit No. 123-45-6789",
        "Questions? email jane.smith@epa.ohio.gov or call 614-555-0100",  # institutional
        "Lima City Council met; Mayor Sharetta Smith presided.",  # names are not PII here
        (
            "Ohio EPA 50 W Town St\nCity Hall 50 Town Square Dr\nCounty Courthouse 301 Main St\n"
            "Columbus, OH 43215"
        ),  # institutional addresses
        "Two residents: 12 Elm St and 14 Oak St, Lima OH 45801",  # below the roster floor
    ],
)
def test_institutional_and_public_record_content_is_not_flagged(text: str) -> None:
    assert _kinds(text) == set()


def test_findings_never_carry_the_matched_text() -> None:
    findings = ps.detect("SSN 123-45-6789, jdoe@gmail.com", page=3)
    rendered = repr([f.as_dict() for f in findings])
    assert "123-45-6789" not in rendered
    assert "jdoe" not in rendered
    assert {f.page for f in findings} == {3}


def test_blank_or_unreadable_text_is_not_clean(tmp_path: Path) -> None:
    blank = tmp_path / "scan.txt"
    blank.write_text("   \n", encoding="utf-8")
    assert ps.screen_file(blank).result == "unreadable"
    audio = tmp_path / "hearing.mp3"
    audio.write_bytes(b"ID3\x00")
    assert ps.screen_file(audio).result == "unreadable"


def test_native_text_screens_clean_and_pii(tmp_path: Path) -> None:
    clean = tmp_path / "minutes.txt"
    clean.write_text("The board approved the resolution by a vote of 3-0.", encoding="utf-8")
    assert ps.screen_file(clean).result == "clean"
    pii = tmp_path / "letter.txt"
    pii.write_text("Please reply to my personal address, sam.resident@yahoo.com.", encoding="utf-8")
    out = ps.screen_file(pii)
    assert out.result == "pii"
    assert out.findings[0].kind == "personal-email"


def _image_pdf(path: Path, pages: int) -> None:
    import pypdfium2 as pdfium

    doc = pdfium.PdfDocument.new()
    for _ in range(pages):
        doc.new_page(612, 792)
    doc.save(str(path))
    doc.close()


def test_captured_data_formats_are_read_as_text(tmp_path: Path) -> None:
    clean = tmp_path / "docket.json"
    clean.write_text('{"docket": "EPA-HQ-OW-2025-0654", "title": "Notice of availability"}')
    assert ps.screen_file(clean).result == "clean"
    dirty = tmp_path / "webinar.vtt"
    dirty.write_text("00:01.000 --> 00:04.000\nwrite to me at jane.q.public@gmail.com any time\n")
    assert ps.screen_file(dirty).result == "pii"


def test_image_only_pdf_pages_go_to_ocr(tmp_path: Path) -> None:
    pdf = tmp_path / "scan.pdf"
    _image_pdf(pdf, 2)
    reads = {0: "Regular meeting of the township trustees, all present.", 1: "DOB: 1/2/1955"}
    out = ps.screen_file(pdf, ocr_page=lambda _p, i: reads[i])
    assert out.result == "pii"
    assert out.method == "pdf-text+ocr"
    assert [f.page for f in out.findings] == [2]


def test_a_page_ocr_cannot_read_makes_the_document_unreadable(tmp_path: Path) -> None:
    pdf = tmp_path / "handwritten.pdf"
    _image_pdf(pdf, 2)
    reads = {0: "Regular meeting of the township trustees, all present.", 1: "~' fi'("}
    out = ps.screen_file(pdf, ocr_page=lambda _p, i: reads[i])
    assert out.result == "unreadable"
    assert out.unread_pages == [2]


def test_merge_preserves_overrides_only_for_the_same_bytes() -> None:
    existing = {
        "documents": {
            "a.pdf": {"sha256": "x", "result": "pii", "override": {"result": "publish"}},
            "b.pdf": {"sha256": "y", "result": "pii", "override": {"result": "publish"}},
            "gone.pdf": {"sha256": "z", "result": "baseline"},
        }
    }
    updates = {
        "a.pdf": {"sha256": "x", "result": "pii"},
        "b.pdf": {"sha256": "y2", "result": "pii"},
    }
    merged = ps.merge_entries(existing, updates, keep={"a.pdf", "b.pdf"})
    assert merged["a.pdf"]["override"] == {"result": "publish"}
    assert "override" not in merged["b.pdf"]  # new bytes: the old decision does not carry
    assert "gone.pdf" not in merged


def test_unscreened_lists_new_and_changed_documents() -> None:
    ledger = ps.PiiLedger(entries={"a.pdf": ps.LedgerEntry(sha256="x", result="baseline")})
    assert ps.unscreened({"a.pdf": "x", "b.pdf": "y"}, ledger) == ["b.pdf"]
    assert ps.unscreened({"a.pdf": "changed"}, ledger) == ["a.pdf"]


def _legacy_doc(tmp_path: Path, *, source_sha: str | None = None) -> Path:
    """``town/minutes/a.doc`` with a clean sidecar and the manifest binding the two."""
    from watermark.text_sidecars import SidecarEntry, SidecarManifest, SidecarMeta, _write_manifest

    source = tmp_path / "town" / "minutes" / "a.doc"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"\xd0\xcf\x11\xe0 the received bytes")
    sidecar = tmp_path / "town" / "minutes-text" / "a.doc.txt"
    sidecar.parent.mkdir()
    sidecar.write_text("The board approved the minutes of the previous regular meeting.")
    entry = SidecarEntry(
        source="town/minutes/a.doc",
        sidecar="town/minutes-text/a.doc.txt",
        source_sha256=source_sha or ps.sha256_of(source),
        source_bytes=source.stat().st_size,
        chars=60,
        converter="test",
        sidecar_sha256=ps.sha256_of(sidecar),
    )
    meta = SidecarMeta(
        source_dir="town/minutes",
        sidecar_dir="town/minutes-text",
        policy="test",
        converter_version="test",
        generated_at="2026-12-27T00:00:00Z",
        generated_by="test",
        counts={},
    )
    _write_manifest(
        sidecar.parent / "text-sidecars.yaml", SidecarManifest(meta=meta, files=[entry])
    )
    return source


def test_a_sidecar_is_read_only_when_it_transcribes_these_bytes(tmp_path: Path) -> None:
    current = _legacy_doc(tmp_path / "current")
    assert ps.screen_file(current, documents_dir=tmp_path / "current").result == "clean"
    stale = _legacy_doc(tmp_path / "stale", source_sha="0" * 64)
    assert ps.screen_file(stale, documents_dir=tmp_path / "stale").result == "unreadable"


def test_an_unidentified_file_is_never_cleared() -> None:
    ledger = ps.PiiLedger({"a/x.txt": ps.LedgerEntry(sha256=ps.UNIDENTIFIED, result="clean")})
    assert ps.unscreened({"a/x.txt": ps.UNIDENTIFIED}, ledger) == ["a/x.txt"]


def test_review_evidence_does_not_expand_publication(tmp_path: Path) -> None:
    from watermark.site.documents import load_publish_allowlist

    policy = tmp_path / "published-documents.yaml"
    policy.write_text("documents: [docs/allowed.pdf]\nwithhold:\n  documents: [docs/blocked.pdf]\n")
    entries = {
        f"docs/{name}.pdf": {
            "sha256": "a" * 64,
            "result": result,
            "override": {"result": "publish"},
        }
        for name, result in [("baseline", "baseline"), ("clean", "clean"), ("blocked", "pii")]
    }
    ps.write_ledger(tmp_path / "pii-screen.yaml", {"documents": entries})
    scope = load_publish_allowlist(policy, exhibit_sources=["docs/blocked.pdf"])
    assert scope.is_published("docs/allowed.pdf")
    assert not any(scope.is_published(rel) for rel in entries)
