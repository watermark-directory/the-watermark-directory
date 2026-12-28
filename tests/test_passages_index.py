"""The D1 + Vectorize load files for search_passages."""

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


def test_unchanged_passages_are_not_encoded_again(tmp_path: Path) -> None:
    from watermark.site.passages_index import BGE_PROFILE, doc_key, write_vectors

    calls: list[int] = []

    def fake(model: str, texts: list[str], pooling: str) -> list[list[float]]:
        assert (model, pooling) == ("@cf/baai/bge-small-en-v1.5", "mean")
        calls.append(len(texts))
        return [[2.0] + [0.0] * 383 for _ in texts]

    cache, out = tmp_path / "cache.npz", tmp_path / "v.ndjson"
    rows = [_p("oepa/a.pdf", 1, "one"), _p("oepa/a.pdf", 2, "two")]
    assert write_vectors(rows, out, cache, embed=fake) == 2
    write_vectors([*rows, _p("oepa/b.pdf", 1, "three")], out, cache, embed=fake)
    assert calls == [2, 1]
    records = [json.loads(line) for line in out.read_text().splitlines()]
    assert records[0]["values"][0] == 1.0
    assert doc_key("oepa/a.pdf") == "37d55f2576684c479c546e4264e21c7d6ec5b356"
    assert records[2]["metadata"] == {"doc_key": doc_key("oepa/b.pdf"), "profile": BGE_PROFILE}
    with pytest.raises(ValueError, match="count"):
        write_vectors(rows, out, embed=lambda *_: [])
    with pytest.raises(ValueError, match="Invalid"):
        write_vectors(rows, out, embed=lambda *_: [[0.0] * 384] * 2)


def test_pilot_requires_exact_page_source_gate_and_redistribution() -> None:
    from watermark.documents.vault import VaultArtifact
    from watermark.site.passages_index import PilotPage, page_digest, select_pilot

    row = _p("example/a.pdf", 1, "sample")
    extra = _p("example/a.pdf", 2, "outside selected page")
    source = VaultArtifact(
        rel="documents/example/a.pdf",
        sha256="a" * 64,
        bytes=5,
        redistributable=True,
        media_type="application/pdf",
    )
    pin = PilotPage(source.sha256, page_digest(row))
    allowed = {row.document_id}

    def select(
        rows: list[PassageItem],
        *,
        gate: bool = True,
        public: bool = True,
        record: VaultArtifact = source,
    ) -> list[PassageItem]:
        return select_pilot(
            rows,
            inventory={row.id: pin},
            published=allowed if public else set(),
            gate=allowed if gate else set(),
            vault={row.document_id: record},
        )

    assert select([row, extra]) == [row]
    for candidates in ([extra], [row, row], [row.model_copy(update={"text": "changed"})]):
        with pytest.raises(ValueError):
            select(candidates)
    with pytest.raises(ValueError):
        select([row], gate=False)
    with pytest.raises(ValueError):
        select([row], public=False)
    with pytest.raises(ValueError):
        select([row], record=source.model_copy(update={"redistributable": False}))
    with pytest.raises(ValueError):
        select([row], record=source.model_copy(update={"sha256": "b" * 64}))
    with pytest.raises(ValueError):
        select_pilot([row], inventory={}, published=allowed, gate=allowed, vault={})
    with pytest.raises(ValueError):
        list(insert_statements([row], max_bytes=10))


def test_review_fingerprint_pins_sql_scope_and_vector_payload(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from watermark.config import get_settings
    from watermark.site import passages_index as index

    row = _p("docs/a.pdf", 1, "one")
    pins = {row.id: index.PilotPage("a" * 64, index.page_digest(row))}
    gate = {row.document_id}
    monkeypatch.setattr(index, "pilot_passages", lambda *_: [row])
    sql = build_sql(SCHEMA, [row]).encode()
    path = tmp_path / "vectors.ndjson"
    record = {
        "id": vec_id(row.id),
        "metadata": {"doc_key": index.doc_key(row.document_id), "profile": index.BGE_PROFILE},
        "values": [1.0] + [0.0] * 383,
    }
    line = json.dumps(record) + "\n"
    path.write_text(line)

    def check(payload: bytes = sql) -> str:
        return index.pilot_fingerprint(get_settings(), pins, gate, SCHEMA, payload, path)

    original = check()
    assert len(original) == 64
    with pytest.raises(ValueError):
        check(sql + b"DELETE FROM passages;")
    gate.add("docs/b.pdf")
    assert check() != original
    gate.remove("docs/b.pdf")
    path.write_text(json.dumps({**record, "values": [-1.0] + [0.0] * 383}))
    assert check() != original
    for bad in [
        "",
        line * 2,
        json.dumps({**record, "id": "foreign"}),
        json.dumps({**record, "metadata": {"doc_key": index.doc_key(row.document_id)}}),
        json.dumps({**record, "values": [0] * 384}),
        json.dumps({**record, "values": [float("nan")] * 384}),
        json.dumps({**record, "extra": "unreviewed"}),
    ]:
        path.write_text(bad)
        with pytest.raises(ValueError):
            check()
