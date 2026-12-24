"""Redacted public copies of source documents.

A source document that cannot be published as received stays withheld, and until now that was the
only alternative to publishing it. This module adds the third disposition the publication review
always allowed (``docs/legal/document-publication-review.md``): a clearly labelled redacted *copy*.

``data/site/redactions.yaml`` declares each one: the source, the page areas blacked out, what was
removed and why. Three rules follow from an entry being there:

* **The source is never published.** :func:`load_redactions` feeds the publish policy, which refuses
  every redacted source ahead of any clearance, so a copy and its original cannot both be public. An
  unreadable manifest raises instead of loading as empty, because empty is the direction that
  publishes the original.
* **The copy is derived, and lives outside the as-received tree.** It goes in a ``<dir>-redacted/``
  sibling, the ``-text`` convention of :mod:`watermark.text_sidecars`. No source byte is written.
* **A redacted page is a flat image.** A box drawn over a PDF page leaves what is under it in the
  file. Here the page is rendered, the areas are painted out of the raster, and the original page
  object is not carried over. :func:`verify_copy` checks the finished bytes for that.
"""

from __future__ import annotations

import hashlib
import io
import textwrap
from collections.abc import Iterator, Sequence
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from watermark.yamlio import safe_load

if TYPE_CHECKING:
    from PIL import Image

MANIFEST_RELPATH = "site/redactions.yaml"
REDACTED_DIR_SUFFIX = "-redacted"
REDACTED_NAME_MARK = ".redacted"

_DPI = 200
_POINTS_PER_INCH = 72.0

#: A page area as fractions of the page: left, top, right, bottom, from the top-left corner.
Box = tuple[float, float, float, float]


class RedactionError(ValueError):
    """The manifest cannot be trusted, or a copy still carries what it should have lost."""


class RedactedPage(BaseModel):
    """The areas blacked out on one page."""

    model_config = ConfigDict(extra="forbid")

    page: int = Field(ge=1)  # 1-based, as a reader counts
    boxes: list[Box] = Field(min_length=1)

    @field_validator("boxes")
    @classmethod
    def _inside_the_page(cls, boxes: list[Box]) -> list[Box]:
        for x0, y0, x1, y1 in boxes:
            if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
                raise ValueError(f"box {(x0, y0, x1, y1)} is not a left, top, right, bottom area")
        return boxes


class Redaction(BaseModel):
    """One source document and the redacted copy published in its place."""

    model_config = ConfigDict(extra="forbid")

    source: str  # data/documents-relative; withheld for as long as this entry exists
    copy_rel: str = Field(alias="copy")
    source_title: str  # what the original is, for the notice printed on the copy
    removed: str  # what was blacked out, by kind; never the content itself
    reason: str
    pages: list[RedactedPage] = Field(min_length=1)
    source_sha256: str
    copy_sha256: str | None = None  # null until the copy is made
    review: dict[str, Any]  # who decided to publish it, and when

    @field_validator("source")
    @classmethod
    def _is_the_catalogued_rel(cls, source: str) -> str:
        # The publish gate compares this string with the catalog's rel, so `./a/b/c.pdf` would
        # name the right file and withhold nothing.
        path = PurePosixPath(source)
        if path.is_absolute() or ".." in path.parts or str(path) != source:
            raise ValueError(f"{source!r} is not a plain data/documents-relative path")
        return source

    @field_validator("pages")
    @classmethod
    def _one_row_per_page(cls, pages: list[RedactedPage]) -> list[RedactedPage]:
        numbers = [page.page for page in pages]
        if len(set(numbers)) != len(numbers):
            raise ValueError("a page is listed twice; put all of its boxes in one row")
        return pages

    @model_validator(mode="after")
    def _copy_is_beside_its_source(self) -> Redaction:
        if self.copy_rel != redacted_rel(self.source):
            raise ValueError(f"copy must be {redacted_rel(self.source)!r}, not {self.copy_rel!r}")
        return self


def redacted_rel(source_rel: str) -> str:
    """``a/minutes/x.pdf`` -> ``a/minutes-redacted/x.redacted.pdf``."""
    source = PurePosixPath(source_rel)
    parent = source.parent
    if len(parent.parts) < 2:
        # A first-level directory IS a collection, so its sibling would be a new, uncleared one.
        raise ValueError(f"{source_rel!r} sits directly in its collection")
    name = f"{source.stem}{REDACTED_NAME_MARK}{source.suffix}"
    return str(parent.with_name(parent.name + REDACTED_DIR_SUFFIX) / name)


def _refuse_repeated_keys(node: yaml.Node | None) -> None:
    """YAML keeps the last of two equal keys, so a second ``redactions:`` would drop the first."""
    if isinstance(node, yaml.MappingNode):
        keys = [key.value for key, _ in node.value]
        if len(set(keys)) != len(keys):
            raise ValueError(f"a key is repeated{node.start_mark}")
        for _, value in node.value:
            _refuse_repeated_keys(value)
    elif isinstance(node, yaml.SequenceNode):
        for value in node.value:
            _refuse_repeated_keys(value)


def load_redactions(path: Path) -> list[Redaction]:
    """The declared redactions, or ``[]`` when there is no manifest. Raises on a malformed one."""
    if not path.is_file():
        return []
    try:
        text = path.read_text(encoding="utf-8")
        _refuse_repeated_keys(yaml.compose(text, Loader=yaml.SafeLoader))
        data = safe_load(text)
        items = [Redaction.model_validate(row) for row in data["redactions"]]
    except Exception as exc:
        raise RedactionError(f"{path}: {exc}") from exc
    sources = [item.source for item in items]
    if len(set(sources)) != len(sources):
        raise RedactionError(f"{path}: a source is listed twice")
    return items


# --- making a copy ------------------------------------------------------------------------------
def _notice(redaction: Redaction) -> str:
    where = ", ".join(str(page.page) for page in redaction.pages)
    return (
        f"REDACTED COPY. Watermark Directory blacked out {redaction.removed} on page {where}. "
        f"The redaction is ours, not the issuing agency's. Original: {redaction.source_title}, "
        f"SHA-256 {redaction.source_sha256}."
    )


def _render(pdf: bytes, index: int) -> Image.Image:
    import pypdfium2 as pdfium

    document = pdfium.PdfDocument(pdf)
    try:
        image: Image.Image = document[index].render(scale=_DPI / _POINTS_PER_INCH).to_pil()
        return image.convert("RGB")
    finally:
        document.close()


def _pixels(box: Box, size: tuple[int, int]) -> tuple[int, int, int, int]:
    width, height = size
    return (
        round(box[0] * width),
        round(box[1] * height),
        round(box[2] * width),
        round(box[3] * height),
    )


def _redacted_page_pdf(source: bytes, page: RedactedPage, notice: str) -> bytes:
    from PIL import Image, ImageDraw, ImageFont

    raster = _render(source, page.page - 1)
    draw = ImageDraw.Draw(raster)
    for box in page.boxes:
        draw.rectangle(_pixels(box, raster.size), fill="black")
    # The notice goes in a strip added below the page, so it can never cover part of the record.
    font = ImageFont.load_default(size=24)
    lines = textwrap.wrap(notice, width=max(20, raster.width // 14))
    strip = 32 * len(lines) + 40
    out = Image.new("RGB", (raster.width, raster.height + strip), "white")
    out.paste(raster, (0, 0))
    draw = ImageDraw.Draw(out)
    draw.line((0, raster.height, raster.width, raster.height), fill="black", width=3)
    for i, line in enumerate(lines):
        draw.text((40, raster.height + 20 + 32 * i), line, fill="black", font=font)
    buffer = io.BytesIO()
    out.save(buffer, format="PDF", resolution=_DPI, quality=90)
    return buffer.getvalue()


def make_copy(source: bytes, redaction: Redaction) -> bytes:
    """The redacted copy of *source*, checked by :func:`verify_copy` before it is returned."""
    import pypdf

    if hashlib.sha256(source).hexdigest() != redaction.source_sha256:
        raise RedactionError(f"{redaction.source}: the bytes are not the ones the entry names")
    reader = pypdf.PdfReader(io.BytesIO(source))
    redacted = {page.page: page for page in redaction.pages}
    if max(redacted) > len(reader.pages):
        raise RedactionError(
            f"{redaction.source} has {len(reader.pages)} pages, not {max(redacted)}"
        )
    writer = pypdf.PdfWriter()
    for number, page in enumerate(reader.pages, start=1):
        if number in redacted:
            flat = _redacted_page_pdf(source, redacted[number], _notice(redaction))
            writer.add_page(pypdf.PdfReader(io.BytesIO(flat)).pages[0])
        else:
            writer.add_page(page)
    writer.add_metadata(
        {"/Title": f"REDACTED COPY: {redaction.source_title}", "/Subject": _notice(redaction)}
    )
    buffer = io.BytesIO()
    writer.write(buffer)
    copy = buffer.getvalue()
    verify_copy(source, copy, redaction)
    return copy


# --- checking one -------------------------------------------------------------------------------
def _streams(root: Any) -> Iterator[Any]:
    """Every stream object reachable from *root*, not following a page's parent."""
    from pypdf.generic import ArrayObject, DictionaryObject, IndirectObject, StreamObject

    seen: set[int] = set()
    stack = [root]
    while stack:
        item = stack.pop()
        if isinstance(item, IndirectObject):
            if item.idnum in seen:
                continue
            seen.add(item.idnum)
            item = item.get_object()
        if isinstance(item, StreamObject):
            yield item
        if isinstance(item, DictionaryObject):
            stack.extend(v for k, v in dict.items(item) if k not in ("/Parent", "/P"))
        elif isinstance(item, ArrayObject):
            stack.extend(list.__iter__(item))


def _painted(container: Any, content: Any) -> Iterator[Any]:
    """The image and form streams that *content* draws, with whatever each of those needs."""
    from pypdf.generic import ContentStream

    if content is None:
        return
    resources = container.get("/Resources")
    xobjects = resources.get_object().get("/XObject") if resources is not None else None
    if xobjects is None:
        return
    names = {args[0] for args, op in ContentStream(content, None).operations if op == b"Do"}
    for name in names & set(xobjects.get_object()):
        drawn = xobjects.get_object()[name].get_object()
        if drawn.get("/Subtype") == "/Form":
            yield drawn
            yield from _painted(drawn, drawn)
        else:
            yield from _streams(drawn)


def _kept_data(page: Any) -> set[bytes]:
    """The stream data a page left as it was may bring with it.

    Pages often share one resource dictionary, so a page can list an image it never draws. An image
    or form counts only if this page draws it: otherwise a redacted page's scan would pass as part
    of its neighbour.
    """
    listed = (s for s in _streams(page) if s.get("/Subtype") not in ("/Image", "/Form"))
    return {bytes(s._data) for s in (*listed, *_painted(page, page.get_contents()))}


def verify_copy(source: bytes, copy: bytes, redaction: Redaction) -> None:
    """Raise unless *copy* lost the redacted areas and kept every other page as it was."""
    import pypdf
    from PIL import ImageChops

    original = pypdf.PdfReader(io.BytesIO(source))
    result = pypdf.PdfReader(io.BytesIO(copy))
    if len(original.pages) != len(result.pages):
        raise RedactionError(f"{redaction.copy_rel}: the page count changed")
    redacted = {page.page: page for page in redaction.pages}

    lost: set[bytes] = set()
    kept: set[bytes] = set()
    for number, page in enumerate(original.pages, start=1):
        if number in redacted:
            lost.update(bytes(stream._data) for stream in _streams(page))
        else:
            kept |= _kept_data(page)
    # Every object in the file, reachable or not: an orphan is still there to be recovered.
    carried = {
        bytes(obj._data)
        for ref in _object_numbers(result)
        if (obj := result.get_object(ref)) is not None and hasattr(obj, "_data")
    }
    if carried & (lost - kept):
        raise RedactionError(
            f"{redaction.copy_rel}: data from a redacted page is still in the file"
        )

    for number in range(1, len(result.pages) + 1):
        if number not in redacted:
            if ImageChops.difference(
                _render(source, number - 1), _render(copy, number - 1)
            ).getbbox():
                raise RedactionError(f"{redaction.copy_rel}: page {number} changed")
            continue
        page = result.pages[number - 1]
        if (page.extract_text() or "").strip() or "/Annots" in page or len(page.images) != 1:
            raise RedactionError(f"{redaction.copy_rel}: page {number} is not a flat image")
        size = _render(source, number - 1).size
        raster = _render(copy, number - 1)
        for box in redacted[number].boxes:
            x0, y0, x1, y1 = _pixels(box, size)
            # Inset by the few pixels JPEG blurs across the edge of the box.
            area = raster.crop((x0 + 4, y0 + 4, x1 - 4, y1 - 4)).convert("L")
            brightest = area.getextrema()[1]
            if not isinstance(brightest, (int, float)) or brightest > 24:
                raise RedactionError(f"{redaction.copy_rel}: page {number} is not blacked out")


def _object_numbers(reader: Any) -> Iterator[Any]:
    from pypdf.generic import IndirectObject

    numbers = {n for generation in reader.xref.values() for n in generation}
    numbers |= set(reader.xref_objStm)
    for number in sorted(numbers):
        if number:
            yield IndirectObject(number, 0, reader)


# --- the committed record -----------------------------------------------------------------------
def check(data_dir: Path) -> list[str]:
    """Problems with the manifest, read against the vault record. Bytes are checked if present."""
    from watermark.documents.vault import recorded_artifacts

    items = load_redactions(data_dir / MANIFEST_RELPATH)
    recorded = recorded_artifacts(data_dir)
    findings: list[str] = []
    for item in items:
        for rel, sha in ((item.source, item.source_sha256), (item.copy_rel, item.copy_sha256)):
            artifact = recorded.get(f"documents/{rel}")
            if artifact is None:
                findings.append(f"{rel}: not in the vault record")
            elif artifact.sha256 != sha:
                findings.append(f"{rel}: the vault record holds different bytes")
        source, copy = (data_dir / "documents" / rel for rel in (item.source, item.copy_rel))
        if source.is_file() and copy.is_file():
            try:
                verify_copy(source.read_bytes(), copy.read_bytes(), item)
            except RedactionError as exc:
                findings.append(str(exc))
    # The gate is keyed on the rel, so the same bytes filed under a second name would slip past it.
    withheld = {f"documents/{item.source}" for item in items}
    originals = {item.source_sha256 for item in items}
    findings += [
        f"{rel}: holds the bytes of a redacted source under a name no entry withholds"
        for rel, artifact in sorted(recorded.items())
        if artifact.sha256 in originals and rel not in withheld
    ]
    declared = {f"documents/{item.copy_rel}" for item in items}
    findings += [
        f"{rel}: named as a redacted copy, but no entry in {MANIFEST_RELPATH} declares it"
        for rel in sorted(set(recorded) - declared)
        if REDACTED_NAME_MARK + "." in PurePosixPath(rel).name
        and PurePosixPath(rel).parent.name.endswith(REDACTED_DIR_SUFFIX)
    ]
    return findings


def write_missing(data_dir: Path, items: Sequence[Redaction]) -> list[tuple[Redaction, str]]:
    """Make every copy whose entry records no ``copy_sha256`` yet. Never replaces a file."""
    made: list[tuple[Redaction, str]] = []
    for item in items:
        if item.copy_sha256 is not None:
            continue
        target = data_dir / "documents" / item.copy_rel
        if target.exists():
            raise RedactionError(f"{item.copy_rel} already exists; remove it to make it again")
        copy = make_copy((data_dir / "documents" / item.source).read_bytes(), item)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(copy)
        made.append((item, hashlib.sha256(copy).hexdigest()))
    return made
