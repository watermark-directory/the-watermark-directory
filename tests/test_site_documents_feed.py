"""Feed-level tests for source-document rendering (epic #274, phase A).

A1 (#275): ``media_type`` / ``render_class`` are derived from the *real* file — a
content sniff of the leading bytes, trusted over the extension on disagreement, with an
office override table. A2 (#276): a record joins to its real source document only when
that document is actually catalogued (a stale ``source_path`` yields no link).
"""

from __future__ import annotations

from pathlib import Path
from unittest import mock

import pytest

from watermark.site.documents import (
    PublishAllowlist,
    PublishScope,
    _document_stat,
    _lfs_pointer_size,
    build_doc_index,
    build_documents,
    export_documents,
    load_publish_allowlist,
)
from watermark.site.records import export_records, normalize_source_rel


def _entries(documents_dir: Path) -> dict[str, tuple[str, str, bool]]:
    """rel -> (media_type, render_class, available) for a built catalog."""
    result = build_documents(documents_dir)
    return {
        e.rel: (e.media_type, e.render_class, e.available)
        for c in result.collections
        for e in c.entries
    }


def test_render_class_sniff_overrides_a_mislabeled_extension(tmp_path: Path) -> None:
    docs = tmp_path / "documents"
    # A PDF mislabeled .txt — the sniff must win (degraded/mislabeled corpus files).
    (docs / "recorder").mkdir(parents=True)
    (docs / "recorder" / "scan.txt").write_bytes(b"%PDF-1.5\n%\xe2\xe3\xcf\xd3\n")
    (docs / "recorder" / "photo.bin").write_bytes(b"\xff\xd8\xff\xe0\x00\x10JFIF")
    (docs / "recorder" / "real.txt").write_text("plain notes", encoding="utf-8")

    got = _entries(docs)
    assert got["recorder/scan.txt"][:2] == ("application/pdf", "pdf")
    assert got["recorder/photo.bin"][:2] == ("image/jpeg", "image")
    assert got["recorder/real.txt"][:2] == ("text/plain", "text")


def test_file_directly_under_documents_dir_is_not_a_single_file_collection(
    tmp_path: Path,
) -> None:
    """#617: a file dropped directly under documents_dir has no collection — it must be
    skipped, not turned into a single-file 'collection' named after the file."""
    docs = tmp_path / "documents"
    (docs / "recorder").mkdir(parents=True)
    (docs / "recorder" / "deed.pdf").write_bytes(b"%PDF-1.5\n")
    (docs / "stray.pdf").write_bytes(b"%PDF-1.5\n")  # no collection subdir

    result = build_documents(docs)
    slugs = {c.slug for c in result.collections}
    assert slugs == {"recorder"}
    assert "stray" not in slugs
    assert "stray.pdf" not in slugs


def test_a_text_sidecar_tree_is_not_catalogued_as_source_documents(tmp_path: Path) -> None:
    """#1757: a ``-text`` sibling holds machine transcriptions of the legacy binaries beside it.

    The public catalog lists *records*, so 628 derived .txt files must not inflate it — the .DOC
    is the document; its sidecar is a reading aid.
    """
    docs = tmp_path / "documents"
    (docs / "legal" / "production").mkdir(parents=True)
    (docs / "legal" / "production" / "Letter.DOC").write_bytes(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1")
    (docs / "legal" / "production-text").mkdir(parents=True)
    (docs / "legal" / "production-text" / "Letter.DOC.txt").write_text("body", encoding="utf-8")

    assert set(_entries(docs)) == {"legal/production/Letter.DOC"}


def test_a_folder_merely_named_text_is_still_catalogued(tmp_path: Path) -> None:
    # Only a de-suffixed sibling DIRECTORY makes a `-text` folder a sidecar tree; an as-received
    # folder that happens to be named that way stays part of the corpus.
    docs = tmp_path / "documents"
    (docs / "legal" / "exhibit-text").mkdir(parents=True)
    (docs / "legal" / "exhibit-text" / "note.txt").write_text("body", encoding="utf-8")

    assert set(_entries(docs)) == {"legal/exhibit-text/note.txt"}


def test_office_override_table(tmp_path: Path) -> None:
    docs = tmp_path / "documents"
    (docs / "plans").mkdir(parents=True)
    # Office files are zip/OLE containers — no positive sniff, so the extension governs.
    (docs / "plans" / "drawing.odg").write_bytes(b"PK\x03\x04zipzip")
    (docs / "plans" / "report.docx").write_bytes(b"PK\x03\x04zipzip")
    (docs / "plans" / "legacy.doc").write_bytes(b"\xd0\xcf\x11\xe0OLE")

    got = _entries(docs)
    assert got["plans/drawing.odg"][1] == "office"
    assert got["plans/report.docx"][1] == "office"
    assert got["plans/legacy.doc"][1] == "office"
    assert got["plans/drawing.odg"][0] == "application/vnd.oasis.opendocument.graphics"


def test_lfs_pointer_is_available_with_size_from_the_pointer(tmp_path: Path) -> None:
    docs = tmp_path / "documents"
    (docs / "aedg").mkdir(parents=True)
    # An unpulled Git-LFS pointer stands in for bytes that live in LFS/R2 and are served
    # from the object store, not the build tree (#1347) — so the doc is *available*, with
    # the true size read from the pointer text. Sniffing the pointer text would mis-class
    # it, so the real extension governs the render class instead.
    pointer = "version https://git-lfs.github.com/spec/v1\noid sha256:abc\nsize 143327\n"
    (docs / "aedg" / "PRR.pdf").write_text(pointer, encoding="utf-8")

    entry = next(
        e for c in build_documents(docs).collections for e in c.entries if e.rel == "aedg/PRR.pdf"
    )
    assert (entry.media_type, entry.render_class) == ("application/pdf", "pdf")
    assert entry.available is True
    assert entry.size_bytes == 143327  # from the pointer, not the ~130-byte pointer file


def test_lfs_pointer_size_parses_and_rejects_non_pointers() -> None:
    assert _lfs_pointer_size(b"version https://git-lfs.github.com/spec/v1\nsize 42\n") == 42
    assert _lfs_pointer_size(b"%PDF-1.7\n...real bytes...") is None
    # Malformed size line -> not a usable pointer size.
    assert _lfs_pointer_size(b"version https://git-lfs.github.com/spec/v1\nsize nope\n") is None


def test_document_stat_missing_file_is_absent(tmp_path: Path) -> None:
    size, available, is_pointer = _document_stat(tmp_path / "nope.pdf")
    assert (size, available, is_pointer) == (0, False, False)


def testnormalize_source_rel_shapes() -> None:
    # Absolute machine path with the legacy shawnee-smart-systems prefix.
    abs_path = (
        "/Users/cparent/Code/shawnee-smart-systems/bosc/data/documents/"
        "recorder/bistrozzi-deeds/202508130008300.pdf"
    )
    assert normalize_source_rel(abs_path) == "recorder/bistrozzi-deeds/202508130008300.pdf"
    # Repo-relative, both with and without the data/ prefix.
    assert normalize_source_rel("data/documents/aedg/PRR-01-bundle.ocr.pdf") == (
        "aedg/PRR-01-bundle.ocr.pdf"
    )
    assert normalize_source_rel("documents/plans/bistrozzi-plans/LMA1A.odg") == (
        "plans/bistrozzi-plans/LMA1A.odg"
    )
    # A directory reference and a non-corpus path resolve to nothing.
    assert normalize_source_rel("data/documents/aedg/data-center-updates/") is None
    assert normalize_source_rel("/tmp/somewhere/else.pdf") is None
    assert normalize_source_rel(None) is None


def test_export_records_joins_to_the_real_source_document(tmp_path: Path) -> None:
    extracted = tmp_path / "extracted"
    (extracted / "recorder").mkdir(parents=True)
    (extracted / "permits").mkdir(parents=True)
    # A deed with an absolute source_path that resolves to a catalogued file.
    (extracted / "recorder" / "a.deed.yaml").write_text(
        "deed:\n  instrument_no: '202508130008300'\n"
        "source_path: /Users/x/shawnee-smart-systems/bosc/data/documents/"
        "recorder/bistrozzi-deeds/202508130008300.pdf\n",
        encoding="utf-8",
    )
    # A record whose source_path points at a file NOT in the catalog -> no link.
    (extracted / "permits" / "b.epa.yaml").write_text(
        "action:\n  permit_no: X\nsource_path: data/documents/permits/missing/ghost.pdf\n",
        encoding="utf-8",
    )
    # A connector-only record with no source_path at all.
    (extracted / "permits" / "c.permit.yaml").write_text(
        "permit:\n  permit_no: 2PH00006\n", encoding="utf-8"
    )

    doc_index = {"recorder/bistrozzi-deeds/202508130008300.pdf": ("pdf", True)}
    by_rel = {r.rel: r for r in export_records(extracted, doc_index=doc_index)}

    joined = by_rel["recorder/a.deed.yaml"]
    assert joined.source_doc_rel == "recorder/bistrozzi-deeds/202508130008300.pdf"
    assert joined.source_doc_render_class == "pdf"
    assert joined.source_doc_published is True

    for rel in ("permits/b.epa.yaml", "permits/c.permit.yaml"):
        rec = by_rel[rel]
        assert rec.source_doc_rel is None
        assert rec.source_doc_render_class is None
        assert rec.source_doc_published is False


def test_publish_allowlist_is_default_deny_plus_exhibits(tmp_path: Path) -> None:
    # Missing file -> nothing public EXCEPT the auto-included exhibits (default-deny).
    al = load_publish_allowlist(tmp_path / "nope.yaml", exhibit_sources=["aedg/exhibit.pdf"])
    assert al.is_published("aedg/exhibit.pdf")  # exhibit auto-included
    assert not al.is_published("recorder/secret.pdf")

    allow = tmp_path / "published-documents.yaml"
    allow.write_text(
        "collections:\n  - aedg\nglobs:\n  - 'permits/*/*.pdf'\ndocuments:\n  - recorder/one.pdf\n",
        encoding="utf-8",
    )
    al2 = load_publish_allowlist(allow, exhibit_sources=["legal/x.pdf"])
    assert al2.is_published("aedg/anything.pdf")  # whole collection
    assert al2.is_published("permits/bistrozzi-permits/4132514.pdf")  # glob
    assert al2.is_published("recorder/one.pdf")  # exact
    assert al2.is_published("legal/x.pdf")  # exhibit auto-included
    assert not al2.is_published("recorder/two.pdf")  # not in any cleared boundary


def test_publish_withhold_carves_out_within_cleared_scope() -> None:
    # Publishable-by-default within a cleared collection, minus the declarative withhold.
    al = PublishAllowlist(
        collections=frozenset({"aedg"}),
        documents=frozenset({"legal/exhibit.pdf"}),  # e.g. an auto-included exhibit
        withhold=PublishScope(
            documents=frozenset({"aedg/PRR-01-bundle/cbi-page.pdf", "legal/exhibit.pdf"}),
            globs=("aedg/*/*.secret.html",),
        ),
    )
    assert al.is_published("aedg/data-center-updates/index.html")  # cleared, not withheld
    assert not al.is_published("aedg/PRR-01-bundle/cbi-page.pdf")  # withheld exact rel
    assert not al.is_published("aedg/x/y.secret.html")  # withheld glob
    assert not al.is_published("legal/exhibit.pdf")  # withhold WINS over the exhibit
    assert not al.is_published("recorder/two.pdf")  # still never public (uncleared)


def test_load_publish_allowlist_parses_withhold(tmp_path: Path) -> None:
    allow = tmp_path / "published-documents.yaml"
    allow.write_text(
        "collections:\n  - aedg\n"
        "withhold:\n  documents:\n    - aedg/cbi.pdf\n  globs:\n    - 'aedg/*.secret.html'\n",
        encoding="utf-8",
    )
    al = load_publish_allowlist(allow)
    assert al.is_published("aedg/ok.pdf")  # cleared collection, not withheld
    assert not al.is_published("aedg/cbi.pdf")  # withheld document
    assert not al.is_published("aedg/leak.secret.html")  # withheld glob

    # A bare list under `withhold:` is shorthand for exact `documents` rels.
    allow.write_text("collections:\n  - aedg\nwithhold:\n  - aedg/cbi.pdf\n", encoding="utf-8")
    al2 = load_publish_allowlist(allow)
    assert al2.is_published("aedg/ok.pdf")
    assert not al2.is_published("aedg/cbi.pdf")


def test_the_committed_policy_lists_no_wildcard_as_an_exact_document() -> None:
    # `documents:` is matched exactly, so a wildcard there matches nothing. Under `withhold:` that
    # fails OPEN: the files publish and the rule still reads as if it held them (#2370).
    policy = Path(__file__).resolve().parents[1] / "data/site/published-documents.yaml"
    al = load_publish_allowlist(policy)
    for scope in (al.withhold.documents, al.documents):
        assert [rel for rel in scope if any(c in rel for c in "*?[")] == []


def test_load_publish_allowlist_warns_on_scalar_withhold(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A scalar `withhold:` silently no-ops (the file stays PUBLIC) — the fail-unsafe
    # direction. It must be surfaced, not swallowed, and never char-exploded.
    import watermark.site.documents as documents_mod

    warnings: list[tuple[str, dict[str, object]]] = []
    monkeypatch.setattr(
        documents_mod.log, "warning", lambda event, **kw: warnings.append((event, kw))
    )
    allow = tmp_path / "published-documents.yaml"
    allow.write_text("collections:\n  - aedg\nwithhold: aedg/cbi.pdf\n", encoding="utf-8")
    al = load_publish_allowlist(allow)
    assert al.withhold == PublishScope()  # scalar skipped -> nothing withheld
    assert al.is_published("aedg/anything.pdf")  # cleared collection still resolves
    assert any(ev == "site.documents.bad_allowlist" for ev, _ in warnings)


def test_parse_scope_skips_scalar_mapping_values(tmp_path: Path) -> None:
    # `collections: oepa` (scalar where a list belongs) must NOT clear collections o/e/p/a.
    allow = tmp_path / "published-documents.yaml"
    allow.write_text("collections: oepa\n", encoding="utf-8")
    al = load_publish_allowlist(allow)
    assert not al.is_published("o/whatever.pdf")
    assert not al.is_published("oepa/x.pdf")  # scalar skipped -> nothing cleared


def test_publishable_exhibit_sources_excludes_sliced_bundles() -> None:
    # A page-sliced exhibit publishes only its derivative slice — its full source bundle
    # must NOT be auto-included in the allowlist (else /api/doc would republish the whole
    # document the slice was carved out of). Whole-file exhibits still auto-include. #1301
    from watermark.site.exhibits import publishable_exhibit_sources
    from watermark.site.feeds import ExhibitItem

    whole = ExhibitItem(slug="nda", title="NDA", source="legal/nda.pdf", available=True)
    sliced = ExhibitItem(
        slug="opc",
        title="OPC",
        source="aedg/PRR-01-bundle.ocr.pdf",
        pages="317-327",
        available=True,
    )
    sources = publishable_exhibit_sources([whole, sliced])
    assert sources == ["legal/nda.pdf"]
    assert "aedg/PRR-01-bundle.ocr.pdf" not in sources


def test_build_doc_index_reads_published_from_entries(tmp_path: Path) -> None:
    docs = tmp_path / "documents"
    (docs / "aedg").mkdir(parents=True)
    (docs / "aedg" / "a.pdf").write_bytes(b"%PDF-1.4")
    (docs / "aedg" / "b.html").write_text("<html></html>", encoding="utf-8")
    allowlist = PublishAllowlist(documents=frozenset({"aedg/a.pdf"}))
    collections = export_documents(docs, allowlist=allowlist)
    index = build_doc_index(collections)
    assert index["aedg/a.pdf"] == ("pdf", True)
    assert index["aedg/b.html"] == ("html", False)


def _vault_manifest(
    docs: Path,
    collection: str,
    entries: list[tuple[str, int]],
    *,
    media_types: dict[str, str] | None = None,
) -> None:
    """A committed `vault.yaml` under `docs/<collection>/`, recording rels data_dir-relatively.

    Every artifact records `application/pdf` unless `media_types` names it.
    """
    import yaml

    path = docs / collection / "vault.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        yaml.safe_dump(
            {
                "meta": {
                    "collection": f"{docs.name}/{collection}",
                    "policy": "x",
                    "generated_at": "2026-09-04T00:00:00+00:00",
                    "generated_by": "test",
                    "counts": {
                        "artifacts": len(entries),
                        "bytes": sum(b for _, b in entries),
                        "distinct_addresses": len(entries),
                    },
                },
                "artifacts": [
                    {
                        "rel": f"{docs.name}/{collection}/{name}",
                        "sha256": f"{i:064x}",
                        "bytes": size,
                        "media_type": (media_types or {}).get(name, "application/pdf"),
                        "redistributable": True,
                    }
                    for i, (name, size) in enumerate(entries)
                ],
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )


def _append_artifact(docs: Path, collection: str, name: str, size: int, *, at_root: bool) -> None:
    """Add one more artifact to a written manifest — `at_root` makes it collection-less."""
    import yaml

    path = docs / collection / "vault.yaml"
    doc = yaml.safe_load(path.read_text())
    rel = f"{docs.name}/{name}" if at_root else f"{docs.name}/{collection}/{name}"
    doc["artifacts"].append(
        {
            "rel": rel,
            "sha256": "f" * 64,
            "bytes": size,
            "media_type": "application/pdf",
            "redistributable": True,
        }
    )
    path.write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")


def test_a_sidecar_tree_is_not_catalogued_when_its_source_is_only_in_the_record(
    tmp_path: Path,
) -> None:
    """A sidecar is a reading aid, never a citable document — on every checkout (#1757, #2147).

    The exclusion once asked only the disk whether the ``-text`` tree's source directory existed.
    After the vault untrack an un-hydrated checkout has no source directory, so the derived
    ``.txt`` files were catalogued as documents there and not on a hydrated one: a fresh Lima
    export grew by 11 sidecar entries depending on whether ``documents hydrate`` had run.
    """
    docs = tmp_path / "documents"
    _vault_manifest(docs, "lima", [("meetings/2023.01.11 Agenda.doc", 1024)])
    tree = docs / "lima" / "meetings-text"
    tree.mkdir(parents=True)
    (tree / "2023.01.11 Agenda.doc.txt").write_text("agenda", encoding="utf-8")
    (tree / "text-sidecars.yaml").write_text("meta: {}", encoding="utf-8")
    assert not (docs / "lima" / "meetings").exists()  # un-hydrated

    assert set(_entries(docs)) == {"lima/meetings/2023.01.11 Agenda.doc"}


def test_a_document_only_the_vault_record_names_is_catalogued(tmp_path: Path) -> None:
    """#2147: after the untrack a fresh checkout holds no source bytes — not even a pointer.

    The walk alone stopped being able to see that a document exists, and the feed collapsed from
    3,845 entries across 31 collections to 202 across 8 (measured on the real corpus). That would
    have deployed a site with almost no documents and had `bundle-freshness.yml` open a PR deleting
    3,643 rows.
    """
    docs = tmp_path / "documents"
    _vault_manifest(docs, "aedg", [("vaulted.pdf", 4096)])

    result = build_documents(docs)

    entries = {e.rel: e for coll in result.collections for e in coll.entries}
    assert list(entries) == ["aedg/vaulted.pdf"]
    entry = entries["aedg/vaulted.pdf"]
    assert entry.available is True  # its bytes are in the vault, not the build tree
    assert entry.size_bytes == 4096  # the recorded size, since nothing here can be stat'd
    assert entry.media_type == "application/pdf"
    assert entry.name == "vaulted.pdf"


def test_an_extensionless_source_types_the_same_hydrated_or_not(tmp_path: Path) -> None:
    """The record answers for the type when the bytes are absent, and agrees with the sniff.

    `Flow Calculations American-Bath feb 6, 2008` carries no extension. On a hydrated tree its
    `%PDF` sniffs as a PDF; on a fresh checkout there was nothing to sniff, the extension table
    said `octet-stream`, and the committed `documents.json` flipped two rows to `other`.
    """
    name = "Flow Calculations American-Bath feb 6, 2008"
    blob = "Natale-like OLE file"
    media = {name: "application/pdf", blob: "application/octet-stream"}

    def typed(docs: Path) -> dict[str, tuple[str, str]]:
        return {
            e.name: (e.media_type, e.render_class)
            for coll in build_documents(docs).collections
            for e in coll.entries
        }

    bare = tmp_path / "bare" / "documents"
    _vault_manifest(bare, "legal", [(name, 435_451), (blob, 10)], media_types=media)

    hydrated = tmp_path / "hydrated" / "documents"
    _vault_manifest(hydrated, "legal", [(name, 435_451), (blob, 10)], media_types=media)
    (hydrated / "legal" / name).write_bytes(b"%PDF-1.5\r%\xe2\xe3")
    (hydrated / "legal" / blob).write_bytes(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1")

    assert (
        typed(bare)
        == typed(hydrated)
        == {
            name: ("application/pdf", "pdf"),
            blob: ("application/octet-stream", "other"),
        }
    )


def test_real_bytes_win_over_the_record(tmp_path: Path) -> None:
    """The manifest is the third witness, never an override of the first."""
    docs = tmp_path / "documents"
    (docs / "aedg").mkdir(parents=True)
    (docs / "aedg" / "here.pdf").write_bytes(b"%PDF-1.4 real bytes")
    _vault_manifest(docs, "aedg", [("here.pdf", 999_999)])

    entry = next(e for coll in build_documents(docs).collections for e in coll.entries)
    assert entry.size_bytes == len(b"%PDF-1.4 real bytes") != 999_999
    assert entry.available is True


def test_a_file_nothing_records_and_nothing_holds_is_unavailable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`available` still has a false case: a document no witness can answer for.

    The unreadability is injected rather than produced with `chmod(0o000)`: root ignores the mode
    (many CI containers run as root) and some filesystems ignore `chmod` outright, so the real
    thing would have made this pass for the wrong reason or fail for an unrelated one.
    """
    docs = tmp_path / "documents"
    (docs / "aedg").mkdir(parents=True)
    unreadable = docs / "aedg" / "unreadable.pdf"
    unreadable.write_bytes(b"%PDF-x")

    real_open = Path.open

    def deny(self: Path, *args: object, **kwargs: object) -> object:
        if self == unreadable:
            raise PermissionError(13, "Permission denied")
        return real_open(self, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(Path, "open", deny)

    entry = next(e for coll in build_documents(docs).collections for e in coll.entries)
    assert entry.available is False
    assert entry.size_bytes == 0
    assert entry.download_url is None


def test_the_record_cannot_smuggle_past_the_catalogue_filters(tmp_path: Path) -> None:
    """The eligibility predicate applies to the MANIFEST too, not only to the walk (#2147).

    Filtering one witness and not the other would make the feed's contents depend on whether a
    file's bytes happen to be local — the same divergence the third witness exists to end. The two
    agree today (nothing in `_SKIP_*` is vaultable); this is what keeps them agreeing.
    """
    docs = tmp_path / "documents"
    (docs / "aedg" / "scan-text").mkdir(parents=True)
    (docs / "aedg" / "scan").mkdir(parents=True)  # the sidecar tree's real source sibling
    _vault_manifest(
        docs,
        "aedg",
        [
            ("real.pdf", 10),  # eligible
            ("README.md", 11),  # _SKIP_NAMES
            ("MANIFEST.yaml", 12),  # _SKIP_NAMES
            ("notes.md", 13),  # _SKIP_SUFFIXES
            ("scan-text/doc.doc.txt", 14),  # inside a sidecar tree
        ],
    )
    # A rel with no collection component, which cannot be filed under one.
    _append_artifact(docs, "aedg", "loose.pdf", 15, at_root=True)

    rels = [e.rel for coll in build_documents(docs).collections for e in coll.entries]

    assert rels == ["aedg/real.pdf"]


def test_an_exhibit_whose_source_only_the_record_names_is_available(tmp_path: Path) -> None:
    """`exhibits.json` asks the same three witnesses as `documents.json` (#2147).

    It asked only the disk, so a fresh `watermark export` flipped every Lima exhibit to "source not
    materialized" while the documents feed listed the same sources as available.
    """
    import yaml

    from watermark.site.exhibits import export_exhibits

    docs = tmp_path / "documents"
    _vault_manifest(docs, "legal", [("NDA.pdf", 2048)])
    (docs / "legal" / "here.pdf").write_bytes(b"%PDF-1.4 local")
    manifest = tmp_path / "exhibits.yaml"
    manifest.write_text(
        yaml.safe_dump(
            {
                "exhibits": [
                    {"slug": "vaulted", "source": "legal/NDA.pdf"},
                    {"slug": "local", "source": "legal/here.pdf", "pages": "0-1"},
                    {"slug": "nowhere", "source": "legal/missing.pdf"},
                ]
            }
        ),
        encoding="utf-8",
    )

    available = {it.slug: it.available for it in export_exhibits(manifest, docs)}
    assert available == {"vaulted": True, "local": True, "nowhere": False}


# --- publish-by-default (2026-12-17): withhold only new documents with detected citizen PII ---


def _write_default_publish(tmp_path: Path, ledger: str, withhold: str = "") -> Path:
    allow = tmp_path / "published-documents.yaml"
    allow.write_text("default: publish\n" + withhold, encoding="utf-8")
    (tmp_path / "pii-screen.yaml").write_text(ledger, encoding="utf-8")
    return allow


_LEDGER = """\
documents:
  a/baseline.pdf: {sha256: aaa, result: baseline}
  a/clean.pdf: {sha256: bbb, result: clean}
  a/pii.pdf: {sha256: ccc, result: pii}
  a/unread.pdf: {sha256: ddd, result: unreadable}
  a/released.pdf:
    sha256: eee
    result: pii
    override: {result: publish, by: op, date: 2026-12-17, basis: false-positive}
  a/caught.pdf:
    sha256: fff
    result: clean
    override: {result: withhold, by: op, date: 2026-12-17, basis: missed-by-detector}
"""


def test_default_publish_follows_the_pii_ledger(tmp_path: Path) -> None:
    al = load_publish_allowlist(_write_default_publish(tmp_path, _LEDGER))
    assert al.default_publish
    assert al.is_published("a/baseline.pdf", "aaa")  # the cutover corpus publishes
    assert al.is_published("a/clean.pdf", "bbb")  # screened, nothing found
    assert not al.is_published("a/pii.pdf", "ccc")  # new + citizen PII detected
    assert not al.is_published("a/unread.pdf", "ddd")  # unread is not clean
    assert al.is_published("a/released.pdf", "eee")  # a person released a false positive
    assert not al.is_published("a/caught.pdf", "fff")  # a person caught a miss


def test_default_publish_holds_back_unscreened_and_changed_bytes(tmp_path: Path) -> None:
    al = load_publish_allowlist(_write_default_publish(tmp_path, _LEDGER))
    assert not al.is_published("a/brand-new.pdf", "zzz")  # no entry: unscreened, waits
    assert not al.is_published("a/baseline.pdf", "changed")  # new bytes are a new document
    assert al.is_published("a/baseline.pdf", None)  # bytes unknown: the entry decides


def test_default_publish_withhold_still_wins(tmp_path: Path) -> None:
    allow = _write_default_publish(tmp_path, _LEDGER, "withhold:\n  - a/baseline.pdf\n")
    al = load_publish_allowlist(allow)
    assert not al.is_published("a/baseline.pdf", "aaa")
    assert al.is_published("a/clean.pdf", "bbb")


def test_default_publish_without_a_ledger_publishes_nothing(tmp_path: Path) -> None:
    allow = tmp_path / "published-documents.yaml"
    allow.write_text("default: publish\n", encoding="utf-8")
    al = load_publish_allowlist(allow)
    assert not al.is_published("a/anything.pdf", "aaa")  # fail-safe, never fail-open


def test_the_committed_policy_publishes_every_screened_document() -> None:
    from watermark.documents.pii_screen import load_ledger

    repo = Path(__file__).resolve().parents[1]
    site = repo / "data" / "site"
    al = load_publish_allowlist(site / "published-documents.yaml")
    assert al.default_publish
    ledger = load_ledger(site / "pii-screen.yaml")
    held = [
        rel
        for rel, entry in ledger.entries.items()
        if entry.publishable and not al.is_published(rel, entry.sha256)
    ]
    # A document the ledger clears stays private only by a person's decision: a withhold rule, or a
    # redacted copy published in its place.
    explicit = set(al.withhold.documents) | {r.source for r in al.redactions}
    assert set(held) <= explicit
    # And every such rule names a document the corpus holds; a typo'd rel would fail open.
    assert explicit <= set(ledger.entries)


def test_current_sha_reads_a_pointer_and_survives_an_unreadable_file(tmp_path: Path) -> None:
    from watermark.documents.pii_screen import UNIDENTIFIED
    from watermark.site.documents import _current_sha

    pointer = tmp_path / "new.pdf"
    pointer.write_text(
        f"version https://git-lfs.github.com/spec/v1\noid sha256:{'a' * 64}\nsize 12\n"
    )
    assert _current_sha(pointer, None) == "a" * 64  # the content's identity, not None
    locked = tmp_path / "locked.txt"
    locked.write_text("x")
    with mock.patch.object(Path, "open", side_effect=PermissionError):
        assert _current_sha(locked, None) == UNIDENTIFIED
