"""The D1 + Vectorize load files for search_passages (publish-by-default, 2026-12-17)."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

from watermark.site.feeds import PassageItem
from watermark.site.passages_index import (
    SCHEMA_RELPATH,
    build_sql,
    insert_statements,
    vec_id,
)

REPO = Path(__file__).resolve().parents[1]
SCHEMA = REPO.joinpath(*SCHEMA_RELPATH).read_text(encoding="utf-8")


def _p(doc: str, page: int, text: str) -> PassageItem:
    return PassageItem(
        id=f"{doc}#p{page}",
        document_id=doc,
        collection=doc.split("/", 1)[0],
        title=doc.rsplit("/", 1)[-1],
        page=page,
        section=None,
        text=text,
    )


def test_vec_id_fits_vectorize_and_is_stable() -> None:
    long_id = "oepa/" + "x" * 200 + ".pdf#p12"
    assert len(vec_id(long_id)) == 40
    assert vec_id(long_id) == vec_id(long_id)
    assert vec_id("a#p1") != vec_id("a#p2")


def test_statements_stay_under_the_d1_limit_and_keep_every_row() -> None:
    rows = [_p("oepa/a.pdf", i, "phosphorus 'quoted' " + "y" * 500) for i in range(200)]
    statements = list(insert_statements(rows, max_bytes=10_000))
    assert len(statements) > 1
    assert all(len(s.encode("utf-8")) <= 10_000 for s in statements)
    assert sum(s.count("#p") for s in statements) == 200


def test_the_script_loads_into_sqlite_and_fts_ranks() -> None:
    rows = [
        _p("oepa/2PE00000.pdf", 12, "total phosphorus effluent limit; O'Brien's note"),
        _p("aedg/PRR-01.pdf", 318, "roundabout earthwork subtotal"),
    ]
    db = sqlite3.connect(":memory:")
    db.executescript(build_sql(SCHEMA, rows))
    db.executescript(build_sql(SCHEMA, rows[:1]))  # a reload replaces, never appends
    assert db.execute("SELECT count(*) FROM passages").fetchone() == (1,)
    hit = db.execute(
        "SELECT p.id, p.vec_id FROM passages_fts JOIN passages p ON p.rowid = passages_fts.rowid "
        "WHERE passages_fts MATCH ? ORDER BY bm25(passages_fts)",
        ('"phosphorus"',),
    ).fetchone()
    assert hit == ("oepa/2PE00000.pdf#p12", vec_id("oepa/2PE00000.pdf#p12"))
    assert db.execute("SELECT text FROM passages").fetchone()[0].endswith("O'Brien's note")
    assert db.execute(
        "SELECT count(*) FROM passages_fts WHERE passages_fts MATCH '\"roundabout\"'"
    ).fetchone() == (0,)


def test_unchanged_passages_are_not_encoded_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import numpy as np

    from watermark.site import embeddings
    from watermark.site.passages_index import doc_key, write_vectors

    calls: list[int] = []

    def fake(texts: list[str]) -> object:
        calls.append(len(texts))
        return np.ones((len(texts), 384), dtype=np.float32)

    monkeypatch.setattr(embeddings, "_encode_texts", fake)
    cache, out = tmp_path / "cache.npz", tmp_path / "v.ndjson"
    rows = [_p("oepa/a.pdf", 1, "one"), _p("oepa/a.pdf", 2, "two")]
    assert write_vectors(rows, out, cache) == 2
    write_vectors([*rows, _p("oepa/b.pdf", 1, "three")], out, cache)
    assert calls == [2, 1]
    records = [json.loads(line) for line in out.read_text().splitlines()]
    # Pinned in web/functions/_test/passagesD1.test.ts too: the Worker computes the same key.
    assert doc_key("oepa/a.pdf") == "37d55f2576684c479c546e4264e21c7d6ec5b356"
    assert records[2]["metadata"] == {"doc_key": doc_key("oepa/b.pdf")}
