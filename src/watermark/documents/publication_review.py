"""Review publication deltas without changing exposure or logging matched values."""

from __future__ import annotations

import hashlib
import json
import subprocess
from collections.abc import Mapping
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from watermark.documents import pii_screen as ps
from watermark.site.documents import PublishAllowlist, load_publish_allowlist
from watermark.site.exhibits import export_exhibits, publishable_exhibit_sources

Row = Mapping[str, Any]


def review_id(row: Row) -> str:
    """Pin an exceptional decision to these bytes AND this set of findings."""
    evidence = {
        k: row.get(k)
        for k in ("sha256", "result", "tool_version", "method", "pages", "unread_pages", "findings")
    }
    return hashlib.sha256(json.dumps(evidence, sort_keys=True).encode()).hexdigest()


def exceptions(row: Row) -> list[str]:
    """Report categories only. An unrecognised detector is not implicitly routine."""
    result = row.get("result")
    if result == "baseline" or row.get("tool_version") != ps.TOOL_VERSION:
        return ["screen-required"]
    findings = row.get("findings", [])
    if not isinstance(findings, list) or any(not isinstance(f, dict) for f in findings):
        return ["invalid-evidence"]
    if result not in {"clean", "pii", "unreadable"} or (result == "pii") != bool(findings):
        return ["invalid-evidence"]
    if any(not isinstance(f.get("kind"), str) or not f["kind"] for f in findings):
        return ["invalid-evidence"]
    kinds = {str(f.get("kind")) for f in findings} - ps.INFORMATIONAL
    reasons = {
        k
        if k in {"ssn", "personal-id", "financial", "medical-id", "private-key"}
        else "unknown-finding"
        for k in kinds
    }
    if result == "unreadable" or row.get("unread_pages") or not row.get("pages"):
        reasons.add("reading-gap")
    return sorted(reasons)


def review_delta(
    previous: Row, current: Row, before: PublishAllowlist, after: PublishAllowlist
) -> dict[str, list[str]]:
    """A disposition never grants publication. Existing policy exclusions always win."""
    issues: dict[str, list[str]] = {}
    for rel, row in current.items():
        if not after.is_published(rel):
            continue
        old = previous.get(rel)
        if old == row and before.is_published(rel):
            continue
        reasons = exceptions(row)
        decision = row.get("override") or {}
        if decision.get("result") == "withhold":
            issues[rel] = ["withhold-conflict"]
        elif reasons:
            reviewed = (
                decision.get("result") == "publish"
                and all(str(decision.get(k) or "").strip() for k in ("by", "date", "basis"))
                and decision.get("review_id") == review_id(row)
                and not {"invalid-evidence", "screen-required"}.intersection(reasons)
            )
            if not reviewed:
                issues[rel] = reasons
    return issues


def _policy(site: Path, docs: Path) -> PublishAllowlist:
    items = export_exhibits(site / "exhibits.yaml", docs)
    return load_publish_allowlist(
        site / "published-documents.yaml", exhibit_sources=publishable_exhibit_sources(items)
    )


def _git(root: Path, *args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=root, check=True, stdout=subprocess.PIPE).stdout


def _text_risks(text: str) -> list[str]:
    return sorted({f.kind for f in ps.detect(text)} - ps.INFORMATIONAL)


def changed_text(root: Path, commit: str, newly_public: set[str]) -> dict[str, list[str]]:
    """Scan changed tracked transcripts and added passage rows, even outside the catalog."""
    issues: dict[str, list[str]] = {}
    prefix = "data/documents/"
    files = (
        _git(
            root,
            "diff",
            "--no-renames",
            "--name-only",
            "--diff-filter=AM",
            "-z",
            commit,
            "--",
            prefix,
        )
        .decode()
        .split("\0")
    )
    files.extend(
        _git(root, "ls-files", "--others", "--exclude-standard", "-z", "--", prefix)
        .decode()
        .split("\0")
    )
    for path in files:
        if not (path.endswith(".txt") and any(s.endswith("-text") for s in Path(path).parts)):
            continue
        if (root / path).is_symlink():
            issues[path] = ["invalid-evidence"]
            continue
        if hits := _text_risks((root / path).read_text(encoding="utf-8", errors="replace")):
            issues[path] = hits
    passages = "data/site/passages.ndjson"
    diff = _git(
        root, "diff", "--no-ext-diff", "--no-textconv", "--text", "-U0", commit, "--", passages
    )

    def inspect(line: bytes, *, added: bool) -> None:
        row = json.loads(line)
        if not added and row.get("document_id") not in newly_public:
            return
        if hits := _text_risks(
            "\n".join(str(row.get(k) or "") for k in ("title", "section", "text"))
        ):
            issues[f"{passages}#{row['id']}"] = hits

    for line in diff.split(b"\n"):
        if line.startswith(b"+") and not line.startswith(b"+++ "):
            inspect(line[1:], added=True)
    if newly_public and (root / passages).exists():
        with (root / passages).open("rb") as stream:
            for line in stream:
                inspect(line, added=False)
    return issues


def check(data: Path, base: str) -> dict[str, list[str]]:
    """Snapshot only the four policy inputs. A missing Git object must fail the check."""
    root = data.parent
    commit = (
        _git(root, "rev-parse", "--verify", "--end-of-options", base + "^{commit}").decode().strip()
    )
    site = data / "site"
    docs = data / "documents"
    with TemporaryDirectory() as tmp:
        previous = Path(tmp)
        for name in (
            "pii-screen.yaml",
            "published-documents.yaml",
            "exhibits.yaml",
            "redactions.yaml",
        ):
            (previous / name).write_bytes(_git(root, "show", f"{commit}:data/site/{name}"))
        rows = ps.load_raw(site / "pii-screen.yaml")["documents"]
        before = _policy(previous, docs)
        after = _policy(site, docs)
        issues = review_delta(
            ps.load_raw(previous / "pii-screen.yaml")["documents"],
            rows,
            before,
            after,
        )
    newly_public = {rel for rel in rows if after.is_published(rel) and not before.is_published(rel)}
    issues.update(changed_text(root, commit, newly_public))
    return issues
