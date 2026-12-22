"""The Ohio SOS pull manifest (#1953): its rows carry their evidence, and it covers the record."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from watermark.config import get_settings
from watermark.documents.sos_manifest import (
    ManifestRow,
    PullManifest,
    check,
    load,
    scan,
)
from watermark.sites import SITES

SLUGS = frozenset(SITES)


def test_the_committed_manifest_covers_every_unresolved_sos_line() -> None:
    data_dir = get_settings().data_dir
    assert check(load(data_dir), data_dir, SLUGS) == []


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def _row(**kw: object) -> ManifestRow:
    base: dict[str, object] = {
        "id": "x",
        "name": "X LLC",
        "sites": ["lima"],
        "sources": ["extracted/lima/register.md:1"],
        "question": "agent?",
        "status": "unsearched",
    }
    base.update(kw)
    return ManifestRow.model_validate(base)


@pytest.mark.parametrize(
    "line",
    [
        "- Ohio SOS registration for X LLC `[open]`",
        "    ohio_sos_agent: null",
        "  sos_registrations_pulled: false",
        "note: ACCESS-BLOCKED — businesssearch.ohiosos.gov refuses scripted retrieval.",
        "| Ohio SoS: Thor SPEs | not pulled |",
    ],
)
def test_scan_finds_the_unresolved_shapes(tmp_path: Path, line: str) -> None:
    _write(tmp_path, "extracted/lima/register.md", f"intro\n{line}\n")
    assert [(u.path, u.line) for u in scan(tmp_path)] == [("extracted/lima/register.md", 2)]


@pytest.mark.parametrize(
    "line",
    [
        "Agent read off the Ohio SOS filing [verified].",  # resolved
        "The SSOs at outfall 004 are [open].",  # not the registry
        "ohio_sos_agent: Registered Agents Inc",
    ],
)
def test_scan_ignores_resolved_and_unrelated_lines(tmp_path: Path, line: str) -> None:
    _write(tmp_path, "extracted/lima/register.md", line + "\n")
    assert scan(tmp_path) == []


def test_scan_skips_the_collection_and_source_records(tmp_path: Path) -> None:
    line = "Ohio SOS pull [open]\n"
    _write(tmp_path, "documents/sos/README.md", line)
    _write(tmp_path, "extracted/sos/lima/1.sos.yaml", line)
    _write(tmp_path, "documents/lima/filename-map.yaml", line)
    _write(tmp_path, "documents/lima/README.md", line)
    assert [u.path for u in scan(tmp_path)] == ["documents/lima/README.md"]


def test_an_uncited_unresolved_line_fails_the_check(tmp_path: Path) -> None:
    _write(tmp_path, "extracted/lima/register.md", "Ohio SOS for X LLC [open]\n")
    _write(tmp_path, "extracted/lima/other.md", "Ohio SOS for Y LLC [open]\n")
    findings = check(PullManifest(entities=[_row()]), tmp_path, SLUGS)
    assert len(findings) == 1
    assert findings[0].startswith("extracted/lima/other.md:1: unresolved SOS line")


def test_an_exemption_covers_a_file_and_ratchets(tmp_path: Path) -> None:
    _write(tmp_path, "extracted/lima/register.md", "Ohio SOS for X LLC [open]\n")
    _write(tmp_path, "extracted/lima/legend.md", "nothing here\n")
    manifest = PullManifest.model_validate(
        {
            "entities": [],
            "exempt": [
                {"path": "extracted/lima/register.md", "reason": "a legend"},
                {"path": "extracted/lima/legend.md", "reason": "stale"},
            ],
        }
    )
    assert check(manifest, tmp_path, SLUGS) == [
        "exempt extracted/lima/legend.md: no unresolved SOS line remains; delete the exemption"
    ]


def test_a_row_must_cite_real_sources_and_registered_sites(tmp_path: Path) -> None:
    _write(tmp_path, "extracted/lima/register.md", "one line\n")
    row = _row(
        sites=["atlantis"],
        sources=["extracted/lima/register.md:9", "extracted/lima/gone.md"],
    )
    findings = check(PullManifest(entities=[row, row]), tmp_path, SLUGS)
    assert "x: duplicate id" in findings
    assert "x: unregistered site 'atlantis'" in findings
    assert "x: source extracted/lima/register.md:9 is past the end of the file" in findings
    assert "x: source extracted/lima/gone.md does not exist" in findings


def test_no_record_is_not_unsearched() -> None:
    with pytest.raises(ValidationError, match="searched_names"):
        _row(status="no-record", searched="2026-12-20", searched_by="requester")
    with pytest.raises(ValidationError, match="cannot carry a search"):
        _row(searched="2026-12-20")
    row = _row(
        status="no-record",
        searched="2026-12-20",
        searched_by="requester",
        searched_names=["X LLC", "X, LLC"],
    )
    assert row.status == "no-record"


def test_pulled_and_deferred_carry_their_evidence() -> None:
    with pytest.raises(ValidationError, match="shelf"):
        _row(status="pulled")
    with pytest.raises(ValidationError, match="blocked_by"):
        _row(status="deferred", reason="Indiana")
    assert _row(status="deferred", reason="Indiana", blocked_by=1452, sources=[]).blocked_by == 1452
