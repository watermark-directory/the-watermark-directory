"""Load the passage index into Cloudflare D1 (FTS5) and Vectorize for ``search_passages``.

Publish-by-default (2026-12-17) made the passage index too large to rank inside a Worker: Lima's
12,373 passages measured ~175 MB of isolate heap for the text alone against a 128 MB cap. So
``search_passages`` ranks in D1's FTS5 and in Vectorize when those bindings exist
(``web/functions/api/_lib/passagesD1.ts``), and this module writes what they load:

* ``passages.sql`` — the committed schema (``web/d1/passages/schema.sql``) followed by a full
  reload: clear the FTS index and the table, insert every row in statements kept under D1's
  100 KB statement limit, then rebuild the FTS index. Applied with
  ``wrangler d1 execute <db> --remote --file passages.sql``.
* ``passage-vectors.ndjson`` — one Vectorize record per passage,
  ``{"id": vec_id, "values": [...384], "metadata": {"doc_key": ...}}``, encoded with the same
  all-MiniLM-L6-v2 the Worker embeds queries with. Applied with
  ``node web/scripts/sync-vectorize.mjs <index> passage-vectors.ndjson``, which upserts it and
  deletes the vectors it no longer holds.

The source is the committed corpus-global artifact (``data/site/passages.ndjson``), **filtered to
the documents the publish policy clears right now** — so a document withheld after the artifact
was built never reaches the public store, whatever the artifact still holds.

``vec_id`` is the hex sha1 of the passage id: Vectorize ids are capped at 64 bytes and a passage
id (``<rel>#p<n>``) is not. ``doc_key`` is the same hash of the document id, for the same kind of
reason: Vectorize filters on only the first 64 bytes of a metadata string, and many rels share
that much. The Worker still joins every match back to D1 and drops one with no row, so a vector
that outlives its passage is never served.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import TYPE_CHECKING, Any

from watermark.logging import get_logger

if TYPE_CHECKING:
    from watermark.config import Settings
    from watermark.site.feeds import PassageItem

log = get_logger(__name__)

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


def published_passages(settings: Settings) -> list[PassageItem]:
    """The committed passages whose document the publish policy clears now."""
    from watermark.site.passages import load_committed_passages, published_pdf_rels

    published = set(published_pdf_rels(settings))
    rows = load_committed_passages(settings)
    kept = [p for p in rows if p.document_id in published]
    log.info("passages_index.selected", passages=len(kept), dropped=len(rows) - len(kept))
    return kept


def write_vectors(passages: list[PassageItem], path: Path, cache_file: Path | None = None) -> int:
    """Encode every passage not in ``cache_file``, write the Vectorize NDJSON, return the count."""
    from watermark.site.embeddings import _encode_rows

    encoded = _encode_rows([{"id": p.id, "text": p.text} for p in passages], cache_file)
    by_id = {p.id: p for p in passages}
    with path.open("w", encoding="utf-8") as fh:
        for row in encoded:
            p = by_id[row["id"]]
            record = {
                "id": vec_id(p.id),
                "values": row["embedding"],
                "metadata": {"doc_key": doc_key(p.document_id)},
            }
            fh.write(json.dumps(record, separators=(",", ":")) + "\n")
    return len(encoded)


def write_index(
    settings: Settings, out_dir: Path, *, vectors: bool = True
) -> tuple[Path, Path | None, int]:
    """Write ``passages.sql`` (and ``passage-vectors.ndjson`` unless ``vectors=False``)."""
    repo_root = settings.data_dir.parent
    schema = repo_root.joinpath(*SCHEMA_RELPATH).read_text(encoding="utf-8")
    passages = published_passages(settings)
    out_dir.mkdir(parents=True, exist_ok=True)
    sql_path = out_dir / "passages.sql"
    sql_path.write_text(build_sql(schema, passages), encoding="utf-8")
    vec_path: Path | None = None
    if vectors:
        vec_path = out_dir / "passage-vectors.ndjson"
        # Its own file, not a site's `passage-embeddings.npz`: a cache file is rewritten to hold
        # exactly what its caller used, so two callers on one path would evict each other.
        write_vectors(passages, vec_path, settings.embedding_cache_dir / "passages-index.npz")
    return sql_path, vec_path, len(passages)
