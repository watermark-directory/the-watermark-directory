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

A prose line is covered only by content: a row citing **its file** names the entity on it in
full (its ``name``, a ``variant`` or a ``mention``, compared without case or punctuation, and not
as the prefix of a longer name like ``… II`` or ``… Services``), or pins the line by its own text
in ``covers`` (a wrapped sentence whose entity is on the line above). A ``path:line`` citation covers
only a structured field (``ohio_sos_agent: null``), which names no entity, so a new entity
inserted above a cited line never inherits the citation. Coverage is per line, not per file, so a second entity's
``[open]`` in an already-cited file still fails; the name match keeps that from turning every
edit above a cited line into a failure. A line naming no entity (``ohio_sos_agent: null``)
needs its own ``path:line`` citation, or a file-level exemption.
"""

from __future__ import annotations

import posixpath
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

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
# The same fields standing alone on their line (a YAML comment may follow): the only lines a
# `path:line` citation can cover, because nothing else on them can name an entity.
_STANDALONE_KEY = re.compile(
    r"^\s*(?:-\s+)?(?:ohio_sos_agent:\s*null|sos_registrations_pulled:\s*false)\s*(?:#(?P<c>.*))?$"
)
# The only words such a comment may carry and still name nothing. An allowlist, not a guess at
# what a name looks like: any other word (``# SOS for yttrium partners``) means the line is prose.
_COMMENT_WORDS = frozenset(
    {"open", "sos", "registered", "agent", "not", "pulled", "yet", "pending", "access",
     "blocked", "recorded", "above", "with", "its", "lead", "unread"}
)  # fmt: skip


def _standalone_field(text: str) -> bool:
    """A structured field alone on its line, with at most a comment that names nothing."""
    m = _STANDALONE_KEY.match(text)
    if m is None:
        return False
    words = _WORD.findall(m.group("c") or "")
    return all(w.lower() in _COMMENT_WORDS for w in words)


_SCAN_SUFFIXES = frozenset({".md", ".yaml", ".yml"})


class Cover(BaseModel):
    """One unresolved prose line a row accounts for, pinned by its text rather than its number."""

    model_config = ConfigDict(extra="forbid")

    path: str
    text: str

    @field_validator("text")
    @classmethod
    def _text_is_said(cls, value: str) -> str:
        if len(value.strip()) < 20:
            raise ValueError("a cover needs at least 20 characters of the line's text")
        return value


class ManifestRow(BaseModel):
    """One entity awaiting (or past) an Ohio SOS pull."""

    model_config = ConfigDict(extra="forbid")

    id: str
    name: str = Field(description="The entity as an instrument or register names it.")
    variants: list[str] = Field(default_factory=list)
    mentions: list[str] = Field(
        default_factory=list,
        description="How a line refers to the entity without naming it (an acronym, a role); "
        "matched like a name.",
    )
    covers: list[Cover] = Field(
        default_factory=list,
        description="Prose lines about this entity that name nothing (wrapped sentences), pinned "
        "by their text so the coverage moves with the line and passes to no other line.",
    )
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
    extractions: list[str] = Field(
        default_factory=list,
        description="The pulled filings' extractions, relative to data/extracted. Each must be in "
        "the corpus scope of every site in `sites`: a filing shelved under one site reaches "
        "another only through that site's `corpus_relpaths`.",
    )
    # deferred
    reason: str | None = None
    blocked_by: int | None = None
    note: str | None = None

    @model_validator(mode="after")
    def _status_carries_its_evidence(self) -> ManifestRow:
        if self.status == "no-record":
            if (
                self.searched is None
                or not (self.searched_by or "").strip()
                or not self.searched_names
                or any(not n.strip() for n in self.searched_names)
            ):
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

    @field_validator("reason")
    @classmethod
    def _reason_is_said(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("an exemption needs a reason")
        return value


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


def _norm(rel: str) -> str:
    """One data-dir-relative spelling of a path, so citations and scan results compare equal."""
    return posixpath.normpath(rel.replace("\\", "/"))


def _source_path(source: str) -> tuple[str, int | None]:
    path, sep, line = source.rpartition(":")
    if sep and line.isdigit():
        return _norm(path), int(line)
    return _norm(source), None


_SUFFIX = re.compile(r"\s+(llc|inc|ltd|co|corp|company|corporation|limited)$")


def _key(name: str) -> str:
    """An entity name reduced for matching: lower case, words only, no trailing corporate form."""
    words = re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()
    return _SUFFIX.sub("", words)


# Tokens that end a name rather than extend it.
_CORPORATE_TOKENS = frozenset(
    {"llc", "l", "inc", "ltd", "co", "corp", "corporation", "company", "limited", "lp", "llp"}
)
# Punctuation between a name and the next word ends the name: "… Liames. The filing …".
_NAME_BREAK = re.compile(r"[.,;:()\[\]|`'\"/\u2013\u2014]")
_WORD = re.compile(r"[A-Za-z0-9]+")
# Words that end a name when they follow it: verbs and connectives, never a noun a name could
# carry. Closed on purpose: a word missing here only means that line needs a `covers` pin.
_NAME_ENDERS = frozenset(
    {
        "is", "was", "are", "were", "be", "been", "has", "have", "had", "stays", "stayed",
        "remains", "remained", "holds", "held", "owns", "owned", "filed", "registered",
        "and", "or", "nor", "but", "as", "in", "on", "at", "to", "for", "by", "with", "from",
        "which", "who", "whose", "that", "still", "not", "also", "its", "s",
    }
)  # fmt: skip


def _ends_the_name(text: str, end: int, nxt: re.Match[str] | None) -> bool:
    """Whether the name matched up to ``end`` is complete, not the start of a longer name."""
    if nxt is None or _NAME_BREAK.search(text, end, nxt.start()):
        return True
    word = nxt.group().lower()
    if word in _CORPORATE_TOKENS:
        return True
    # Only a closed set of words can follow a complete name. Anything else ("Xenon Holdings
    # Services", "… II", "… services [open]") may be more of the name, and an ambiguous boundary
    # is not evidence: that line is pinned with `covers` instead.
    if word not in _NAME_ENDERS:
        return False
    # Even a connecting word can sit inside a name ("Xenon Holdings and Services LLC"): if a
    # corporate form follows it within the same clause, the boundary is ambiguous too.
    brk = _NAME_BREAK.search(text, nxt.start())
    clause = text[nxt.end() : brk.start() if brk else len(text)]
    return not any(w.lower() in _CORPORATE_TOKENS for w in _WORD.findall(clause))


def _phrase_at(text: str, words: list[re.Match[str]], key: list[str]) -> bool:
    for i in range(len(words) - len(key) + 1):
        if [w.group().lower() for w in words[i : i + len(key)]] == key:
            nxt = words[i + len(key)] if i + len(key) < len(words) else None
            if _ends_the_name(text, words[i + len(key) - 1].end(), nxt):
                return True
    return False


def _names_entity(text: str, row: ManifestRow) -> bool:
    """Whether ``text`` names ``row``'s entity in full — a prefix of a longer name does not count.

    A name or variant matches without case, punctuation or a trailing corporate form, and only if
    the next word ends it: a corporate form, punctuation, or a lower-case word. A capitalized word
    or a numeral after it continues the name into a different entity. A ``mention`` (an acronym,
    a role) matches the same way.
    """
    words = list(_WORD.finditer(text))
    for name in (row.name, *row.variants, *row.mentions):
        key = _key(re.sub(r"\(.*?\)", "", name)).split()
        if len(" ".join(key)) >= 3 and _phrase_at(text, words, key):
            return True
    return False


def _covered(
    u: UnresolvedLine,
    cited_lines: set[tuple[str, int]],
    rows_citing: dict[str, list[ManifestRow]],
) -> bool:
    """Whether a manifest row accounts for an unresolved line.

    Prose is covered only by **content**: a row citing the file names the line's entity (name,
    variant or mention), or pins the line's own text in ``covers``. A ``path:line`` citation covers only a structured field
    (``ohio_sos_agent: null``), which cannot name an entity; a citation to prose could otherwise
    pass to a new entity inserted above it, and no rule reliably tells a prose line that names no
    entity from one naming an entity nobody has listed.
    """
    rows = rows_citing.get(u.path, ())
    if any(_names_entity(u.text, row) for row in rows):
        return True
    if any(
        _norm(c.path) == u.path and c.text.strip() in u.text for row in rows for c in row.covers
    ):
        return True
    return (u.path, u.line) in cited_lines and _standalone_field(u.text)


def check(manifest: PullManifest, data_dir: Path, site_slugs: frozenset[str]) -> list[str]:
    """Findings that make the manifest untrustworthy; empty means it is complete and consistent."""
    from watermark.pipeline.corpus import relpath_in_scope
    from watermark.sites import SITES, effective_corpus_scope

    findings: list[str] = []
    seen: set[str] = set()
    cited_lines: set[tuple[str, int]] = set()
    rows_citing: dict[str, list[ManifestRow]] = {}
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
            rows_citing.setdefault(rel, []).append(row)
            if line is not None:
                cited_lines.add((rel, line))
                if line > len(path.read_text(errors="replace").splitlines()):
                    findings.append(f"{row.id}: source {source} is past the end of the file")
        if row.shelf and not (data_dir / row.shelf).is_file():
            findings.append(f"{row.id}: shelf {row.shelf} does not exist")
        for extraction in row.extractions:
            rel = _norm(extraction)
            if not (data_dir / "extracted" / rel).is_file():
                findings.append(f"{row.id}: extraction {extraction} does not exist")
                continue
            findings.extend(
                f"{row.id}: extraction {extraction} is outside {site}'s corpus scope — add it to "
                f"that site's corpus_relpaths"
                for site in row.sites
                if site in SITES and not relpath_in_scope(rel, effective_corpus_scope(SITES[site]))
            )

    exempt = {_norm(e.path) for e in manifest.exempt}
    unresolved = scan(data_dir)
    flagged = {u.path for u in unresolved}
    findings.extend(
        f"{u.path}:{u.line}: unresolved SOS line that no manifest row covers — cite the line, or "
        f"name its entity in a row citing the file (or exempt the file, with a reason), in "
        f"{MANIFEST_RELPATH}: {u.text[:120]}"
        for u in unresolved
        if u.path not in exempt and not _covered(u, cited_lines, rows_citing)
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
