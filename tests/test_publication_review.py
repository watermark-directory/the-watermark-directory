"""Synthetic publication batches. No source bytes or network required."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from watermark.documents import pii_screen as ps
from watermark.documents import publication_review as pr
from watermark.site.documents import PublishAllowlist, PublishScope

REL = "records/meeting.pdf"
SCOPE = PublishAllowlist(collections=frozenset({"records"}))
PRIVATE = PublishAllowlist()


def screen(text: str) -> dict[str, Any]:
    return {
        "sha256": "a" * 64,
        "tool_version": ps.TOOL_VERSION,
        "pages": 1,
        "result": "pii" if ps.detect(text) else "clean",
        "findings": [f.as_dict() for f in ps.detect(text, page=1)],
    }


@pytest.mark.parametrize(
    "text",
    [
        "Meeting minutes signed by Jane Smith, 12 Example St",
        "Name Address City State Zip\nJane Roe 1192 Maple Ln Van Wert OH 45891",
        "Cell: (419) 555-0134 or example@gmail.com",
        "Checking account (1234). Bank account ending in 1234.",
        "Results 123 456 7890, EPA Form 4104 (720-05-3910)",
    ],
)
def test_routine_records_do_not_require_individual_signoff(text: str) -> None:
    assert not pr.review_delta({}, {REL: screen(text)}, PRIVATE, SCOPE)


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        ("SSN: 123-45-6789", "ssn"),
        ("Number: 123-45-6789", "ssn"),
        ("Medical record number: 12345678", "medical-id"),
        ("-----BEGIN " + "PRIVATE KEY-----", "private-key"),
        ("Social Security number: 123456789", "ssn"),
        ("SSN 123 45 6789", "ssn"),
        ("Passport number: X1234567", "personal-id"),
        ("Driver's license # AB123456", "personal-id"),
        ("Checking account number: 123456789", "financial"),
        ("Credit card: 4111 1111 1111 1111", "financial"),
    ],
)
def test_sensitive_findings_need_a_specific_decision(text: str, kind: str) -> None:
    row = screen(text)
    issues = pr.review_delta({}, {REL: row}, PRIVATE, SCOPE)
    assert issues == {REL: [kind]}
    assert text not in str(row)
    row["override"] = {
        "by": "reviewer",
        "date": "2026-01-01",
        "result": "publish",
        "basis": "verified fixture",
    }
    assert pr.review_delta({}, {REL: row}, PRIVATE, SCOPE)
    row["override"]["review_id"] = pr.review_id(row)
    assert not pr.review_delta({}, {REL: row}, PRIVATE, SCOPE)
    row["sha256"] = "b" * 64
    assert pr.review_delta({}, {REL: row}, PRIVATE, SCOPE)
    row["sha256"] = "a" * 64
    row["findings"][0]["page"] = 2
    assert pr.review_delta({}, {REL: row}, PRIVATE, SCOPE)


def test_existing_scope_is_reused_but_expansion_requires_evidence() -> None:
    old = {REL: {"result": "baseline", "sha256": "a" * 64}}
    assert not pr.review_delta(old, old, SCOPE, SCOPE)
    assert pr.review_delta(old, old, PRIVATE, SCOPE) == {REL: ["screen-required"]}
    assert pr.review_delta(old, {REL: screen("SSN: 123-45-6789")}, SCOPE, SCOPE)
    withheld = PublishAllowlist(
        collections=SCOPE.collections, withhold=PublishScope(documents=frozenset({REL}))
    )
    assert not pr.review_delta({}, old, PRIVATE, withheld)
    assert pr.review_delta(old, old, withheld, SCOPE)


def test_gaps_conflicts_and_invalid_evidence() -> None:
    row = screen("Routine minutes")
    assert pr.exceptions({**row, "unread_pages": [2]}) == ["reading-gap"]
    assert pr.exceptions({**row, "result": "unreadable"}) == ["reading-gap"]
    assert pr.exceptions({**row, "result": "pii"}) == ["invalid-evidence"]
    assert pr.exceptions({**row, "tool_version": "1"}) == ["screen-required"]
    row["override"] = {"result": "withhold"}
    assert pr.review_delta({}, {REL: row}, PRIVATE, SCOPE) == {REL: ["withhold-conflict"]}


def test_git_delta_includes_exhibits_sidecars_and_passages(tmp_path: Path) -> None:
    def git(*args: str) -> None:
        subprocess.run(
            ["git", "-c", "user.name=Example", "-c", "user.email=test@example.org", *args],
            cwd=tmp_path,
            check=True,
        )

    data = tmp_path / "data"
    site = data / "site"
    side = data / "documents/records-text/meeting.txt"
    site.mkdir(parents=True)
    side.parent.mkdir(parents=True)
    side.write_text("Meeting record")
    (site / "pii-screen.yaml").write_text(
        json.dumps({"documents": {REL: {"result": "baseline", "sha256": "a" * 64}}})
    )
    for filename in ("published-documents", "redactions", "exhibits"):
        (site / f"{filename}.yaml").write_text(
            "redactions: []" if filename == "redactions" else "{}"
        )
    passages = site / "passages.ndjson"
    passages.write_text(
        json.dumps({"id": "old", "document_id": REL, "text": "SSN: 123-45-6789"}) + "\n"
    )
    git("init", "-q")
    git("add", "data")
    git("commit", "-qm", "base")
    assert pr.check(data, "HEAD") == {}
    (site / "exhibits.yaml").write_text(f"exhibits:\n- slug: test\n  source: {REL}\n  pages: '1'\n")
    assert pr.check(data, "HEAD") == {}
    (site / "exhibits.yaml").write_text(f"exhibits:\n- slug: test\n  source: {REL}\n")
    assert pr.check(data, "HEAD") == {
        REL: ["screen-required"],
        "data/site/passages.ndjson#old": ["ssn"],
    }
    side.write_text("SSN: 123-45-6789")
    with passages.open("a") as f:
        f.write(json.dumps({"id": "new", "text": "Bank account 123456789"}) + "\n")
    issues = pr.check(data, "HEAD")
    assert issues == {
        REL: ["screen-required"],
        "data/documents/records-text/meeting.txt": ["ssn"],
        "data/site/passages.ndjson#old": ["ssn"],
        "data/site/passages.ndjson#new": ["financial"],
    }


def test_ci_summary_does_not_disclose_paths_or_matches(monkeypatch: pytest.MonkeyPatch) -> None:
    from typer.testing import CliRunner

    from watermark.cli import app

    def findings(data: Path, base: str) -> dict[str, list[str]]:
        return {"sensitive-name.txt": ["financial"]}

    monkeypatch.setattr(pr, "check", findings)
    result = CliRunner().invoke(app, ["documents", "review-exceptions", "--base", "HEAD"])
    assert result.exit_code == 1
    assert "financial" in result.stdout
    assert "sensitive-name" not in result.stdout
