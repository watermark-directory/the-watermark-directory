"""Offline search pilot. No uploader, remote binding or default publication expansion.

The pilot requires a previously served feed, the current download gate, vault hashes,
and an explicit per-page digest inventory. Any missing or changed selection blocks replay.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from watermark.site.feeds import PassageItem

if TYPE_CHECKING:
    from watermark.config import Settings
    from watermark.documents.vault import VaultArtifact


SCHEMA_RELPATH = ("web", "d1", "passages", "schema.sql")
# D1 rejects a statement over 100 KB; leave room for the INSERT prefix and multi-byte text.
MAX_STATEMENT_BYTES = 90_000

_COLUMNS = (
    "id",
    "vec_id",
    "document_id",
    "collection",
    "title",
    "page",
    "section",
    "method",
    "text",
)


def vec_id(passage_id: str) -> str:
    """The Vectorize key for a passage: hex sha1 of its id (40 chars, under the 64-byte cap)."""
    return hashlib.sha1(passage_id.encode("utf-8"), usedforsecurity=False).hexdigest()


def doc_key(document_id: str) -> str:
    """The Vectorize metadata key a ``document_ids`` filter matches: hex sha1 of the rel."""
    return hashlib.sha1(document_id.encode("utf-8"), usedforsecurity=False).hexdigest()


def _sql_literal(value: Any) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, int):
        return str(value)
    return "'" + str(value).replace("'", "''") + "'"


def _row_values(p: PassageItem) -> str:
    data = p.model_dump(mode="json", by_alias=True)
    values = {
        "id": data["id"],
        "vec_id": vec_id(data["id"]),
        "document_id": data["document_id"],
        "collection": data["collection"],
        "title": data["title"],
        "page": int(data["page"]),
        "section": data.get("section"),
        "method": data.get("method") or "pdf_text",
        "text": data["text"],
    }
    return "(" + ", ".join(_sql_literal(values[c]) for c in _COLUMNS) + ")"


def insert_statements(
    passages: Iterable[PassageItem], *, max_bytes: int = MAX_STATEMENT_BYTES
) -> Iterator[str]:
    """Multi-row ``INSERT`` statements, each under ``max_bytes`` (UTF-8)."""
    prefix = f"INSERT INTO passages ({', '.join(_COLUMNS)}) VALUES\n"
    batch: list[str] = []
    size = len(prefix.encode("utf-8"))
    for p in passages:
        row = _row_values(p)
        row_bytes = len(row.encode("utf-8")) + 2
        if batch and size + row_bytes > max_bytes:
            yield prefix + ",\n".join(batch) + ";"
            batch, size = [], len(prefix.encode("utf-8"))
        if len(prefix.encode("utf-8")) + row_bytes > max_bytes:
            raise ValueError("Single passage exceeds the statement budget")
        batch.append(row)
        size += row_bytes
    if batch:
        yield prefix + ",\n".join(batch) + ";"


def build_sql(schema: str, passages: Iterable[PassageItem]) -> str:
    """The full reload script: schema, clear, insert, rebuild the FTS index."""
    parts = [
        schema.strip(),
        "INSERT INTO passages_fts (passages_fts) VALUES ('delete-all');",
        "DELETE FROM passages;",
        *insert_statements(passages),
        "INSERT INTO passages_fts (passages_fts) VALUES ('rebuild');",
    ]
    return "\n".join(parts) + "\n"


@dataclass(frozen=True)
class PilotPage:
    source_sha256: str
    page_sha256: str


def page_digest(row: PassageItem) -> str:
    raw = json.dumps(row.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def select_pilot(
    rows: Iterable[PassageItem],
    *,
    inventory: Mapping[str, PilotPage],
    published: set[str],
    gate: set[str],
    vault: Mapping[str, VaultArtifact],
) -> list[PassageItem]:
    """Intersect an explicit pilot selection with current policy and immutable source metadata."""
    if not inventory:
        raise ValueError("Empty pilot inventory")
    selected: dict[str, PassageItem] = {}
    for row in rows:
        pin = inventory.get(row.id)
        if pin is None:
            continue
        rel = row.document_id
        artifact = vault.get(rel)
        if (
            row.id in selected
            or row.id != f"{rel}#p{row.page}"
            or rel not in published
            or rel not in gate
            or artifact is None
            or not artifact.redistributable
            or artifact.sha256 != pin.source_sha256
            or page_digest(row) != pin.page_sha256
        ):
            raise ValueError("Duplicate, withdrawn or changed pilot passage")
        selected[row.id] = row
    if selected.keys() != inventory.keys():
        raise ValueError("Missing pilot passage")
    return [selected[k] for k in sorted(selected)]


def pilot_passages(
    settings: Settings, inventory: Mapping[str, PilotPage], gate: set[str]
) -> list[PassageItem]:
    from watermark.site.documents import _recorded_artifacts
    from watermark.site.passages import load_committed_passages, published_pdf_rels

    return select_pilot(
        load_committed_passages(settings),
        inventory=inventory,
        published=set(published_pdf_rels(settings)),
        gate=gate,
        vault=_recorded_artifacts(settings.documents_dir),
    )


BGE_MODEL = "@cf/baai/bge-small-en-v1.5"
BGE_POOLING = "mean"
BGE_PROFILE = f"{BGE_MODEL}:{BGE_POOLING}:384"
BgeEncoder = Callable[[str, list[str], str], list[list[float]]]


def write_vectors(
    passages: list[PassageItem],
    path: Path,
    cache_file: Path | None = None,
    *,
    embed: BgeEncoder,
) -> int:
    """Build BGE vectors with an explicitly supplied encoder. Never reuse MiniLM vectors.

    The caller supplies a batch adapter accepting model, texts and pooling. Only pass
    reviewed pilot rows. There is no default network client or automatic upload.
    """
    from watermark.site.vector_cache import encode_cached

    def encode(texts: list[str]) -> list[list[float]]:
        result = []
        for start in range(0, len(texts), 16):
            batch = texts[start : start + 16]
            vectors = embed(BGE_MODEL, batch, BGE_POOLING)
            if len(vectors) != len(batch):
                raise ValueError("BGE response count mismatch")
            for vector in vectors:
                norm = math.hypot(*vector)
                if len(vector) != 384 or not math.isfinite(norm) or norm == 0:
                    raise ValueError("Invalid BGE embedding")
                result.append([value / norm for value in vector])
        return result

    texts = [p.text for p in passages]
    values = (
        encode(texts)
        if cache_file is None
        else [
            v.tolist()
            for v in encode_cached(texts, encode, fingerprint=BGE_PROFILE, path=cache_file)
        ]
    )
    with path.open("w", encoding="utf-8") as fh:
        for p, vector in zip(passages, values, strict=True):
            record = {
                "id": vec_id(p.id),
                "values": vector,
                "metadata": {"doc_key": doc_key(p.document_id), "profile": BGE_PROFILE},
            }
            fh.write(json.dumps(record, separators=(",", ":"), allow_nan=False) + "\n")
    return len(values)


def pilot_fingerprint(
    settings: Settings,
    inventory: Mapping[str, PilotPage],
    gate: set[str],
    schema: str,
    sql: bytes,
    vectors: Path,
) -> str:
    """Identify a local candidate for independent review. Never grants release approval."""
    rows = pilot_passages(settings, inventory, gate)
    if sql != build_sql(schema, rows).encode():
        raise ValueError("SQL differs from the selected passages")
    pins = {key: [pin.source_sha256, pin.page_sha256] for key, pin in inventory.items()}
    context = json.dumps(
        {"profile": BGE_PROFILE, "pages": pins, "gate": sorted(gate)}, sort_keys=True
    )
    digest = hashlib.sha256(b"watermark-search-pilot-v2")
    digest.update(hashlib.sha256(context.encode()).digest())
    digest.update(hashlib.sha256(sql).digest())
    with vectors.open("rb") as stream:
        for row, line in zip(rows, stream, strict=True):
            record = json.loads(line)
            if not isinstance(record, dict) or set(record) != {"id", "values", "metadata"}:
                raise ValueError("Unexpected vector fields")
            values = record["values"]
            if (
                record["id"] != vec_id(row.id)
                or record["metadata"]
                != {"doc_key": doc_key(row.document_id), "profile": BGE_PROFILE}
                or not isinstance(values, list)
                or len(values) != 384
                or not all(type(x) in (int, float) and math.isfinite(x) for x in values)
                or not math.isclose(math.hypot(*values), 1.0, abs_tol=1e-5)
            ):
                raise ValueError("Vector differs from pilot scope or model format")
            digest.update(line)
    return digest.hexdigest()
