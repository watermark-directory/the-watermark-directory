"""The Ohio SOS pull manifest — every entity awaiting a Secretary of State filing (#1953, epic #1950).

The Ohio SOS business search refuses scripted clients (#1951), so its filings are pulled by hand,
in batched browser sessions, and entities awaiting one sit scattered across a dozen sites'
registers. ``data/documents/sos/pull-manifest.yaml`` is their union: one row per entity, with the
names it is recorded under, where it came from, what the pull must answer, and where it stands.

Four states, and the manifest never collapses two of them:

* ``unsearched`` — nobody has run the search. The default, and **not** evidence of absence.
* ``pulled`` — the filings are shelved under ``data/documents/sos/<slug>/`` (``shelf`` names the
  ``filename-map.yaml``).
* ``no-record`` — a search ran and found nothing. It carries the date, who searched, and **every
  name searched**, because a miss on one spelling says nothing about another.
* ``deferred`` — deliberately not pulled, with the reason and the blocking issue in the row.

:func:`check` is the coverage gate. It scans the committed record for **unresolved SOS lines** —
a line naming the SOS that also carries ``[open]`` / ``ACCESS-BLOCKED`` / ``unsearched`` / ``not
pulled``, an ``ohio_sos_agent: null``, a ``sos_registrations_pulled: false`` — and fails on any
file carrying one that no manifest row cites and no exemption explains. The match is per line, so
a sentence that names the SOS on one line and its ``[open]`` on the next is not seen; the gate
catches the common shape, not every shape.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from watermark.yamlio import safe_load

MANIFEST_RELPATH = "documents/sos/pull-manifest.yaml"
"""The manifest, relative to ``settings.data_dir``."""

Status = Literal["unsearched", "pulled", "no-record", "deferred"]

# A line names the SOS business registry …
_SOS_TERM = re.compile(r"\bSOS\b|\bSoS\b|Secretary of State|ohiosos")
# … and says the registry has not answered.
_UNRESOLVED = re.compile(r"\[open\]|ACCESS-BLOCKED|\bunsearched\b|\bnot pulled\b")
# Structured fields that mean the same thing without saying "SOS" and "[open]" on one line.
_UNRESOLVED_KEY = re.compile(r"\bohio_sos_agent:\s*null\b|\bsos_registrations_pulled:\s*false\b")

_SCAN_SUFFIXES = frozenset({".md", ".yaml", ".yml"})


class ManifestRow(BaseModel):
    """One entity awaiting (or past) an Ohio SOS pull."""

    model_config = ConfigDict(extra="forbid")

    id: str
    name: str = Field(description="The entity as an instrument or register names it.")
    variants: list[str] = Field(default_factory=list)
    sites: list[str]
    issue: list[int] = Field(default_factory=list)
    sources: list[str] = Field(
        default_factory=list,
        description="Where the name came from: a data-dir-relative path, optionally ':line'.",
    )
    question: str | None = None
    status: Status
    # no-record
    searched: date | None = None
    searched_by: str | None = None
    searched_names: list[str] = Field(default_factory=list)
    # pulled
    shelf: str | None = None
    fetched: date | None = None
    # deferred
    reason: str | None = None
    blocked_by: int | None = None
    note: str | None = None

    @model_validator(mode="after")
    def _status_carries_its_evidence(self) -> ManifestRow:
        if self.status == "no-record":
            if self.searched is None or not self.searched_by or not self.searched_names:
                raise ValueError(
                    f"{self.id}: a no-record row needs searched, searched_by and searched_names "
                    "(a miss on one spelling is not a miss on another)"
                )
        elif self.status == "pulled":
            if not self.shelf:
                raise ValueError(f"{self.id}: a pulled row needs shelf (its filename-map.yaml)")
        elif self.status == "deferred":
            if not self.reason or self.blocked_by is None:
                raise ValueError(f"{self.id}: a deferred row needs reason and blocked_by")
        elif self.searched is not None or self.searched_names:
            raise ValueError(f"{self.id}: an unsearched row cannot carry a search")
        if self.status != "deferred" and not self.sources:
            raise ValueError(f"{self.id}: a row needs at least one source")
        return self


class Exemption(BaseModel):
    """A file whose SOS lines are not a pull this manifest owns, and why."""

    model_config = ConfigDict(extra="forbid")

    path: str
    reason: str


class PullManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    meta: dict[str, object] = Field(default_factory=dict)
    entities: list[ManifestRow]
    exempt: list[Exemption] = Field(default_factory=list)


@dataclass(frozen=True)
class UnresolvedLine:
    path: str  # data-dir relative
    line: int
    text: str


def load(data_dir: Path) -> PullManifest:
    return PullManifest.model_validate(safe_load((data_dir / MANIFEST_RELPATH).read_text()))


def _scan_roots(data_dir: Path) -> list[Path]:
    return [data_dir / "extracted", data_dir / "site", data_dir / "documents"]


def _scannable(path: Path, data_dir: Path) -> bool:
    if path.suffix not in _SCAN_SUFFIXES or not path.is_file():
        return False
    rel = path.relative_to(data_dir).as_posix()
    # The collection itself: its route statement, shelves and extractions are resolved records.
    if rel.startswith(("documents/sos/", "extracted/sos/")):
        return False
    # Under documents/ only the human-written notes are scanned, never source bytes or records.
    return not (rel.startswith("documents/") and path.name != "README.md")


def scan(data_dir: Path) -> list[UnresolvedLine]:
    """Every committed line that carries an unresolved SOS pull."""
    found: list[UnresolvedLine] = []
    for root in _scan_roots(data_dir):
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*")):
            if not _scannable(path, data_dir):
                continue
            rel = path.relative_to(data_dir).as_posix()
            for n, text in enumerate(path.read_text(errors="replace").splitlines(), start=1):
                if _UNRESOLVED_KEY.search(text) or (
                    _SOS_TERM.search(text) and _UNRESOLVED.search(text)
                ):
                    found.append(UnresolvedLine(rel, n, text.strip()))
    return found


def _source_path(source: str) -> tuple[str, int | None]:
    path, sep, line = source.rpartition(":")
    if sep and line.isdigit():
        return path, int(line)
    return source, None


def check(manifest: PullManifest, data_dir: Path, site_slugs: frozenset[str]) -> list[str]:
    """Findings that make the manifest untrustworthy; empty means it is complete and consistent."""
    findings: list[str] = []
    seen: set[str] = set()
    cited: set[str] = set()
    for row in manifest.entities:
        if row.id in seen:
            findings.append(f"{row.id}: duplicate id")
        seen.add(row.id)
        findings.extend(
            f"{row.id}: unregistered site {s!r}" for s in row.sites if s not in site_slugs
        )
        for source in row.sources:
            rel, line = _source_path(source)
            path = data_dir / rel
            if not path.is_file():
                findings.append(f"{row.id}: source {source} does not exist")
                continue
            cited.add(rel)
            if line is not None and line > len(path.read_text(errors="replace").splitlines()):
                findings.append(f"{row.id}: source {source} is past the end of the file")
        if row.shelf and not (data_dir / row.shelf).is_file():
            findings.append(f"{row.id}: shelf {row.shelf} does not exist")

    exempt = {e.path for e in manifest.exempt}
    unresolved = scan(data_dir)
    flagged = {u.path for u in unresolved}
    findings.extend(
        f"{u.path}:{u.line}: unresolved SOS line that no manifest row cites — add the entity to "
        f"{MANIFEST_RELPATH} (or exempt the file, with a reason): {u.text[:120]}"
        for u in unresolved
        if u.path not in cited and u.path not in exempt
    )
    # The exemption list ratchets: an exemption whose file no longer trips the scan is deleted.
    findings.extend(
        f"exempt {path}: no unresolved SOS line remains; delete the exemption"
        for path in sorted(exempt - flagged)
    )
    return findings


def counts(manifest: PullManifest) -> dict[Status, int]:
    out: dict[Status, int] = {"unsearched": 0, "pulled": 0, "no-record": 0, "deferred": 0}
    for row in manifest.entities:
        out[row.status] += 1
    return out
