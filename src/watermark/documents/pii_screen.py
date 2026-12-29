"""Record privacy screening evidence for manual document review.

The ledger never changes publication permissions. A baseline row records only an
inventory digest. A clean row means the detectors found nothing in readable text.
Routine contact findings are informational. Use the existing publication policy to
withhold documents or explicitly change a cleared boundary.

An entry's ``override`` (``publish`` | ``withhold`` with ``by``/``date``/``basis``) records a
person's decision over the detector — a false positive released, or a miss caught by eye.

**The ledger never carries the PII it found.** A finding records the page, the detector and a
count; the matched text is not written anywhere, or the record of a withhold would republish it.

Keep ordinary contact and roster signals for context. Only high-risk patterns
and gaps in readable evidence need individual review for changed publication inputs.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path, PurePosixPath
from typing import Any, Literal

import yaml

from watermark.logging import get_logger
from watermark.yamlio import safe_load

log = get_logger(__name__)

TOOL_VERSION = "2"
LEDGER_RELPATH = ("site", "pii-screen.yaml")

#: Stands in for the sha256 of a file whose bytes cannot be established (unreadable, or a mangled
#: Git-LFS pointer). It cannot satisfy a ledger check.
UNIDENTIFIED = "unidentified"

Result = Literal["baseline", "clean", "pii", "unreadable"]


# One page's OCR read for a PDF: ``(path, 0-based page) -> text``. Same seam as
# :data:`watermark.site.passages.OcrPage`, so tests run without tesseract.
OcrPage = Callable[[Path, int], str]
# One image file's OCR read.
OcrImage = Callable[[Path], str]

# A page with fewer than this many word characters after OCR is treated as unread.
_MIN_READABLE_CHARS = 20

_IMAGE_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff", ".webp"})
# Captured data and scripts: already text, with no document structure for `office` to unwrap.
_PLAIN_TEXT_SUFFIXES = frozenset({".json", ".js", ".vtt", ".csv", ".xml"})
_LEGACY_SUFFIXES = frozenset({".doc", ".dot", ".xls", ".rtf"})


# --------------------------------------------------------------------------------------------
# Detectors
# --------------------------------------------------------------------------------------------

_SSN_RE = re.compile(r"(?<![\d-])(\d{3})-(\d{2})-(\d{4})(?![\d-])")
# A form/document number that happens to fit the SSN shape: "EPA 4104 (720-05-3910)", "Form …".
_SSN_FORM_CONTEXT_RE = re.compile(r"(form|epa|permit|case|docket)[^\n]{0,14}$", re.I)
# A wrapped EPA form code or an incident reference with its literal I prefix.
_SSN_REFERENCE_RE = re.compile(
    r"\b(?:EPA[ \t]+[0-9]{4}[ \t]*\r?\n[ \t]*\(|Incident[ \t]*#[ \t]*I)\Z", re.I
)
_SSN_LABEL_RE = re.compile(r"\b(ssn|social\s+security|ss\s?#|soc\.?\s*sec)\b", re.I)


# Only labelled identifiers use the looser formats. Ordinary dates, docket numbers,
# separated table cells and four-digit account suffixes are common in public records.
_LABELLED_SSN_RE = re.compile(
    r"\b(?:ssn|social[ \t]+security|ss[ \t]*#|soc\.?[ \t]*sec\.?)"
    r"(?:[ \t]*(?:number|no\.?))?[ \t:#=-]*(\d{3})[ \t]?(\d{2})[ \t]?(\d{4})(?!\d)",
    re.I,
)
_ID_RE = re.compile(
    r"\b(?:passport|driver['\u2019]?s?[ \t]+licen[cs]e|personal[ \t]+tax[ \t]+id|itin)"
    r"(?:[ \t]+(?:number|no\.?))?[ \t:#=-]*(?=[A-Z0-9-]{6,20}\b)"
    r"(?=[A-Z0-9-]*\d{4})[A-Z0-9-]+\b",
    re.I,
)
_ACCOUNT_RE = re.compile(
    r"\b(?:(?:bank|savings|checking)[ \t]+account(?:[ \t]+(?:number|no\.?))?"
    r"|routing[ \t]+(?:number|no\.?)|(?:credit|debit)[ \t]+card(?:[ \t]+(?:number|no\.?))?)"
    r"[ \t:#=-]*\d(?:[ -]?\d){6,18}\b",
    re.I,
)
_MEDICAL_RE = re.compile(
    r"\b(?:medical[ \t]+record[ \t]+(?:number|no\.?)|patient[ \t]+id)[ \t:#=-]*"
    r"(?=[A-Z0-9-]*\d{4})[A-Z0-9-]{5,20}\b",
    re.I,
)
_PRIVATE_KEY_RE = re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----")
INFORMATIONAL = frozenset({"personal-email", "personal-phone", "residential-roster", "dob"})

_DOB_RE = re.compile(
    r"\b(d\.?\s?o\.?\s?b\.?|date\s+of\s+birth|birth\s?date|born\s+on)\b\W{0,6}"
    r"(\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}|[A-Z][a-z]{2,8}\.?\s+\d{1,2},?\s+\d{4})",
    re.I,
)

FREE_MAIL_DOMAINS: frozenset[str] = frozenset(
    {
        "gmail.com",
        "googlemail.com",
        "yahoo.com",
        "ymail.com",
        "rocketmail.com",
        "hotmail.com",
        "live.com",
        "msn.com",
        "outlook.com",
        "aol.com",
        "icloud.com",
        "me.com",
        "mac.com",
        "comcast.net",
        "att.net",
        "sbcglobal.net",
        "bellsouth.net",
        "verizon.net",
        "charter.net",
        "frontier.com",
        "frontiernet.net",
        "windstream.net",
        "woh.rr.com",
        "roadrunner.com",
        "protonmail.com",
        "proton.me",
        "gmx.com",
        "mail.com",
        "zoho.com",
        "earthlink.net",
        "juno.com",
        "netzero.net",
        "embarqmail.com",
        "centurylink.net",
        "wcoil.com",
        "bright.net",
        "watchtv.net",
        "fairpoint.net",
        "q.com",
        "cox.net",
    }
)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")

_PHONE = r"\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}"
_PERSONAL_PHONE_RE = re.compile(
    rf"\b(cell|mobile|home\s+phone|home\s*#|home:|personal\s+(?:phone|cell|number)|c:|m:)\W{{0,8}}{_PHONE}"
    rf"|{_PHONE}\W{{0,4}}\((?:cell|mobile|home|c|m)\)",
    re.I,
)

_ROSTER_HEADER_RE = re.compile(
    r"\bname\b.{0,40}\baddress\b.{0,40}\bcity\b.{0,40}\bzip\b", re.I | re.S
)
_STREET_SUFFIX = (
    r"(?:st|street|rd|road|ave|avenue|ln|lane|dr|drive|ct|court|blvd|cir|circle|pl|place|"
    r"pike|way|trl|trail|pkwy|hwy|ter|terrace)"
)
_STREET_RE = re.compile(
    rf"\b\d{{2,6}}\s+(?:[NSEW]\.?\s+)?[A-Za-z0-9][A-Za-z0-9.' ]{{1,30}}\s{_STREET_SUFFIX}\b\.?",
    re.I,
)
_OH_IN_ZIP_RE = re.compile(r"\b(?:OH|Ohio|IN|Indiana)\b\W{0,3}(4[3-7]\d{3})\b")
# A page carrying this many distinct street addresses beside a state ZIP is a residents' roster.
ROSTER_MIN_ADDRESSES = 3
# Words that mark an address as an institution's, not a resident's.
_INSTITUTIONAL_RE = re.compile(
    r"\b(epa|city\s+hall|village|township\s+hall|county|courthouse|department|agency|"
    r"inc\.?|llc|l\.l\.c\.|corp|company|engineers?|consultants?|attorneys?|law|plant|wwtp|"
    r"school|university|college|hospital|church|office|p\.?o\.?\s+box)\b",
    re.I,
)


@dataclass(frozen=True)
class Finding:
    """One detector hit: where, what kind, how many. **Never** the matched text."""

    page: int  # 1-based; 0 for a file with no page structure
    kind: str
    count: int

    def as_dict(self) -> dict[str, Any]:
        return {"page": self.page, "kind": self.kind, "count": self.count}


def _ssn_hits(text: str) -> int:
    hits = 0
    for m in _SSN_RE.finditer(text):
        area = int(m.group(1))
        if area == 0 or area == 666 or area >= 900 or m.group(2) == "00" or m.group(3) == "0000":
            continue
        before = text[max(0, m.start() - 40) : m.start()]
        if (
            _SSN_FORM_CONTEXT_RE.search(before) or _SSN_REFERENCE_RE.search(before)
        ) and not _SSN_LABEL_RE.search(before):
            continue
        hits += 1
    return hits + sum(
        1
        for m in _LABELLED_SSN_RE.finditer(text)
        if 0 < int(m[1]) < 900 and m[1] != "666" and m[2] != "00" and m[3] != "0000"
    )


def _email_hits(text: str) -> int:
    return sum(1 for m in _EMAIL_RE.finditer(text) if m.group(1).lower() in FREE_MAIL_DOMAINS)


def _roster_hits(text: str) -> int:
    if _ROSTER_HEADER_RE.search(text) and len(_STREET_RE.findall(text)) >= 1:
        return 1
    if not _OH_IN_ZIP_RE.search(text):
        return 0
    residential: set[str] = set()
    for line in text.splitlines():
        if _INSTITUTIONAL_RE.search(line):
            continue
        for m in _STREET_RE.finditer(line):
            residential.add(re.sub(r"\s+", " ", m.group(0).lower().rstrip(".")))
    return 1 if len(residential) >= ROSTER_MIN_ADDRESSES else 0


def detect(text: str, *, page: int = 0) -> list[Finding]:
    """Every citizen-PII detector over one page's text."""
    counts = {
        "ssn": _ssn_hits(text),
        "personal-id": len(_ID_RE.findall(text)),
        "financial": len(_ACCOUNT_RE.findall(text)),
        "medical-id": len(_MEDICAL_RE.findall(text)),
        "private-key": len(_PRIVATE_KEY_RE.findall(text)),
        "dob": len(_DOB_RE.findall(text)),
        "personal-email": _email_hits(text),
        "personal-phone": len(_PERSONAL_PHONE_RE.findall(text)),
        "residential-roster": _roster_hits(text),
    }
    return [Finding(page=page, kind=k, count=n) for k, n in counts.items() if n]


def _readable(text: str) -> bool:
    return sum(ch.isalnum() for ch in text) >= _MIN_READABLE_CHARS


# --------------------------------------------------------------------------------------------
# Reading a document
# --------------------------------------------------------------------------------------------


@dataclass
class ScreenOutcome:
    result: Result
    method: str
    pages: int
    unread_pages: list[int] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)


def _default_ocr_page(path: Path, page_idx: int) -> str:
    from watermark.site.passages import ocr_page_text

    return ocr_page_text(path, page_idx)


def _default_ocr_image(path: Path) -> str:
    from watermark.civic.indexer import OcrUnavailableError

    try:
        import pytesseract
        from PIL import Image
    except ImportError as exc:  # pragma: no cover - exercised only without the dep
        raise OcrUnavailableError("pytesseract is not installed") from exc
    try:
        return str(pytesseract.image_to_string(Image.open(path))).strip()
    except pytesseract.TesseractNotFoundError as exc:
        raise OcrUnavailableError("the tesseract binary is not on PATH") from exc


def _sidecar_text(path: Path, documents_dir: Path) -> str | None:
    """The committed ``<dir>-text/`` sidecar for a legacy binary, if it transcribes these bytes.

    ``None`` when there is no sidecar, and when ``text-sidecars.yaml`` pins it to other source
    bytes (or its own text has been edited since). Screening stale text would record the NEW hash
    as clean without anyone having read the new file.
    """
    from watermark.text_sidecars import load_manifest, sidecar_for_source

    try:
        rel = PurePosixPath(path.relative_to(documents_dir).as_posix())
    except ValueError:
        return None
    sidecar = sidecar_for_source(rel, documents_dir)
    if sidecar is None:
        return None
    # The tree root is the ancestor of ``rel`` whose ``-text`` sibling holds the sidecar.
    depth = next(i for i, (a, b) in enumerate(zip(rel.parts, sidecar.parts, strict=True)) if a != b)
    manifest = load_manifest(documents_dir, PurePosixPath(*rel.parts[: depth + 1]))
    entry = next((e for e in manifest.files if e.source == str(rel)), None) if manifest else None
    target = documents_dir / sidecar
    if (
        entry is None
        or entry.source_sha256 != sha256_of(path)
        or (entry.sidecar_sha256 is not None and entry.sidecar_sha256 != sha256_of(target))
    ):
        log.warning("pii_screen.stale_sidecar", source=str(rel), sidecar=str(sidecar))
        return None
    return target.read_text(encoding="utf-8", errors="replace")


def _outcome_from_pages(pages: list[str], method: str) -> ScreenOutcome:
    findings: list[Finding] = []
    unread: list[int] = []
    for i, text in enumerate(pages, start=1):
        hits = detect(text, page=i)
        findings.extend(hits)
        if not hits and not _readable(text):
            unread.append(i)
    if findings:
        result: Result = "pii"
    elif unread or not pages:
        result = "unreadable"
    else:
        result = "clean"
    return ScreenOutcome(
        result=result, method=method, pages=len(pages), unread_pages=unread, findings=findings
    )


def screen_file(
    path: Path,
    *,
    documents_dir: Path | None = None,
    ocr_page: OcrPage | None = None,
    ocr_image: OcrImage | None = None,
) -> ScreenOutcome:
    """Screen one source file for citizen PII.

    PDFs are read page by page from the text layer, with OCR for any page whose layer is empty or
    broken. Office/HTML/text formats use :mod:`watermark.documents.office`; captured data and
    scripts (``.json``, ``.js``, ``.vtt``, …) are read as they are; legacy binaries use their
    committed text sidecar; images are OCR'd. Anything else (audio, video, archives) is
    ``unreadable`` — withheld until a person screens it.
    """
    from watermark.documents.office import NATIVE_TEXT_SUFFIXES, detect_suffix, read_native_text

    suffix = detect_suffix(path)
    if suffix == ".pdf":
        return _screen_pdf(path, ocr_page or _default_ocr_page)
    if suffix in NATIVE_TEXT_SUFFIXES:
        text, method = read_native_text(path, suffix=suffix)
        return _outcome_from_pages([text], f"native-{method}")
    if suffix in _PLAIN_TEXT_SUFFIXES:
        text = path.read_text(encoding="utf-8", errors="replace")
        return _outcome_from_pages([text], "plain-text")
    if suffix in _LEGACY_SUFFIXES:
        sidecar = _sidecar_text(path, documents_dir) if documents_dir is not None else None
        if sidecar is None:
            return ScreenOutcome(result="unreadable", method="no-sidecar", pages=0)
        return _outcome_from_pages([sidecar], "sidecar")
    if suffix in _IMAGE_SUFFIXES:
        from watermark.civic.indexer import OcrUnavailableError

        try:
            text = (ocr_image or _default_ocr_image)(path)
        except OcrUnavailableError:
            return ScreenOutcome(
                result="unreadable", method="ocr-unavailable", pages=1, unread_pages=[1]
            )
        return _outcome_from_pages([text], "image-ocr")
    return ScreenOutcome(result="unreadable", method=f"no-reader{suffix or ''}", pages=0)


def _screen_pdf(path: Path, ocr_page: OcrPage) -> ScreenOutcome:
    from watermark.civic.indexer import OcrUnavailableError
    from watermark.documents.pdf import PdfDocument
    from watermark.site.passages import has_broken_text_layer

    doc = PdfDocument(path)
    try:
        try:
            n = doc.page_count
        except Exception:
            return ScreenOutcome(result="unreadable", method="pdf-unopenable", pages=0)
        pages: list[str] = []
        ocr_used = False
        for i in range(n):
            try:
                text = doc.page_text(i) or ""
            except Exception:
                text = ""
            if not _readable(text) or has_broken_text_layer(text):
                try:
                    text = ocr_page(path, i)
                    ocr_used = True
                except OcrUnavailableError:
                    text = ""
            pages.append(text)
    finally:
        doc.close()
    return _outcome_from_pages(pages, "pdf-text+ocr" if ocr_used else "pdf-text")


# --------------------------------------------------------------------------------------------
# The ledger
# --------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class LedgerEntry:
    sha256: str
    result: Result
    override: str | None = None  # "publish" | "withhold"


@dataclass(frozen=True)
class PiiLedger:
    """``data/site/pii-screen.yaml`` as a lookup: ``documents``-relative rel → entry."""

    entries: Mapping[str, LedgerEntry] = field(default_factory=dict)


def ledger_path(data_dir: Path) -> Path:
    return data_dir.joinpath(*LEDGER_RELPATH)


def load_raw(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    data = safe_load(path.read_text(encoding="utf-8")) or {}
    return data if isinstance(data, dict) else {}


def load_ledger(path: Path) -> PiiLedger:
    raw = load_raw(path).get("documents") or {}
    entries: dict[str, LedgerEntry] = {}
    if isinstance(raw, Mapping):
        for rel, row in raw.items():
            if not isinstance(row, Mapping) or "sha256" not in row or "result" not in row:
                log.warning("pii_screen.bad_entry", rel=str(rel))
                continue
            override = row.get("override")
            override_result = override.get("result") if isinstance(override, Mapping) else None
            entries[str(rel)] = LedgerEntry(
                sha256=str(row["sha256"]),
                result=row["result"],
                override=str(override_result) if override_result else None,
            )
    return PiiLedger(entries=entries)


_HEADER = """\
# Privacy screening inventory for manual review. No entry grants or removes access.
# Generated by watermark documents pii-screen. Baseline records have not been screened.
# See docs/legal/document-publication-review.md for the separate publication decision.
# Findings store detector counts, never matching text. Overrides apply only to unchanged bytes.
"""


def write_ledger(path: Path, data: Mapping[str, Any]) -> None:
    body = yaml.safe_dump(dict(data), sort_keys=False, allow_unicode=True, width=100)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_HEADER + body, encoding="utf-8")


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def current_addresses(documents_dir: Path) -> dict[str, str]:
    """``documents``-relative rel → sha256 for every catalogued document.

    Vaulted files answer from the committed ``vault.yaml`` record (no bytes needed); git-tracked
    files (``.txt``/``.htm``/``.md``…) are hashed from disk, or :data:`UNIDENTIFIED` when they
    cannot be read. The set is exactly the document
    catalog's, so the ledger and the publish flag key the same rels.
    """
    from watermark.documents.vault import content_address
    from watermark.site.documents import _catalogued, _recorded_artifacts

    recorded = _recorded_artifacts(documents_dir)
    out = {
        rel: artifact.sha256
        for rel, artifact in recorded.items()
        if _catalogued(Path(rel), documents_dir)
    }
    for path in documents_dir.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(documents_dir)
        if str(rel) in recorded or not _catalogued(rel, documents_dir):
            continue
        address = content_address(path)
        out[str(rel)] = address[0] if address else UNIDENTIFIED
    return out


def entry_dict(sha256: str, outcome: ScreenOutcome, *, today: date) -> dict[str, Any]:
    row: dict[str, Any] = {
        "sha256": sha256,
        "result": outcome.result,
        "method": outcome.method,
        "pages": outcome.pages,
        "screened_at": today.isoformat(),
        "tool_version": TOOL_VERSION,
    }
    if outcome.unread_pages:
        row["unread_pages"] = outcome.unread_pages
    if outcome.findings:
        row["findings"] = [f.as_dict() for f in outcome.findings]
    return row


def unscreened(addresses: Mapping[str, str], ledger: PiiLedger) -> list[str]:
    """Rels with no ledger entry at their current bytes, sorted."""
    return sorted(
        rel
        for rel, sha in addresses.items()
        if sha == UNIDENTIFIED
        or (e := ledger.entries.get(rel)) is None
        or e.sha256 != sha
        or e.result not in {"baseline", "clean", "pii", "unreadable"}
    )


def merge_entries(
    existing: Mapping[str, Any], updates: Mapping[str, dict[str, Any]], *, keep: Iterable[str]
) -> dict[str, Any]:
    """Merge new rows over the existing ledger, preserving hand-written ``override`` blocks.

    An override is kept only while the bytes it was written against are unchanged. Rels not in
    ``keep`` (no longer catalogued) are dropped.
    """
    keep_set = set(keep)
    merged: dict[str, Any] = {}
    old_docs = existing.get("documents") or {}
    for rel in sorted(keep_set):
        if rel in updates:
            row = dict(updates[rel])
            old = old_docs.get(rel) if isinstance(old_docs, Mapping) else None
            if (
                isinstance(old, Mapping)
                and old.get("override")
                and old.get("sha256") == row["sha256"]
            ):
                row["override"] = old["override"]
            merged[rel] = row
        elif isinstance(old_docs, Mapping) and rel in old_docs:
            merged[rel] = old_docs[rel]
    return merged
