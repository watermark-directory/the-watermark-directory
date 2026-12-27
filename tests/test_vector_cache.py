"""The bundle's embedding-vector cache: it saves encoding, and never changes what is encoded."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from watermark.site import embeddings
from watermark.site.vector_cache import encode_cached


class _Encoder:
    """A deterministic stand-in for the model that records what it was asked to encode."""

    def __init__(self) -> None:
        self.calls: list[list[str]] = []

    def __call__(self, texts: list[str]) -> np.ndarray:
        self.calls.append(list(texts))
        rows = [np.frombuffer(hashlib.sha256(t.encode()).digest(), dtype=np.uint8) for t in texts]
        return np.stack(rows).astype(np.float32) / 7


def _run(texts: list[str], path: Path, fingerprint: str = "m@1") -> tuple[list[list[float]], int]:
    encoder = _Encoder()
    out = encode_cached(texts, encoder, fingerprint=fingerprint, path=path)
    assert len(encoder.calls) <= 1
    return [v.tolist() for v in out], sum(len(c) for c in encoder.calls)


def test_a_repeat_run_encodes_nothing_and_returns_the_same_vectors(tmp_path: Path) -> None:
    path = tmp_path / "lima" / "passages.npz"
    first, encoded = _run(["a", "b", "c"], path)
    assert encoded == 3
    before = path.stat().st_mtime_ns
    again, encoded = _run(["a", "b", "c"], path)
    assert encoded == 0
    assert again == first == _Encoder()(["a", "b", "c"]).tolist()
    assert path.stat().st_mtime_ns == before  # nothing new, so nothing for CI to save


def test_only_changed_text_is_encoded_and_vectors_follow_their_text(tmp_path: Path) -> None:
    path = tmp_path / "v.npz"
    _run(["a", "b", "c"], path)
    encoder = _Encoder()
    out = encode_cached(["c", "new", "a"], encoder, fingerprint="m@1", path=path)
    assert encoder.calls == [["new"]]
    assert np.array_equal(np.stack(out), _Encoder()(["c", "new", "a"]))


def test_repeated_text_is_encoded_once(tmp_path: Path) -> None:
    out, encoded = _run(["a", "a", "b"], tmp_path / "v.npz")
    assert encoded == 2
    assert out[0] == out[1]


def test_text_no_longer_exported_is_dropped(tmp_path: Path) -> None:
    path = tmp_path / "v.npz"
    _run(["a", "b"], path)
    _run(["a"], path)
    assert _run(["a", "b"], path)[1] == 1


def test_another_model_misses_everything(tmp_path: Path) -> None:
    path = tmp_path / "v.npz"
    _run(["a", "b"], path)
    assert _run(["a", "b"], path, fingerprint="m@2")[1] == 2


def test_equal_contents_are_equal_bytes(tmp_path: Path) -> None:
    """`pages.yml` keys the saved cache on these bytes."""
    _run(["a", "b"], tmp_path / "1.npz")
    _run(["b", "a"], tmp_path / "2.npz")
    assert (tmp_path / "1.npz").read_bytes() == (tmp_path / "2.npz").read_bytes()


@pytest.mark.parametrize("damage", ["garbage", "truncated", "wrong-layout"])
def test_an_unreadable_cache_is_a_miss_and_is_replaced(tmp_path: Path, damage: str) -> None:
    path = tmp_path / "v.npz"
    good, _ = _run(["a", "b"], path)
    if damage == "garbage":
        path.write_bytes(b"not a cache")
    elif damage == "truncated":
        path.write_bytes(path.read_bytes()[:-40])
    else:
        with path.open("wb") as f:
            np.savez(f, keys=np.zeros((2, 3), np.uint8), vectors=np.zeros((2, 32), np.float32))
    assert _run(["a", "b"], path) == (good, 2)
    assert _run(["a", "b"], path) == (good, 0)


def test_an_unwritable_cache_does_not_fail_the_export(tmp_path: Path) -> None:
    (tmp_path / "blocked").write_text("a file where the directory should go")
    assert _run(["a"], tmp_path / "blocked" / "v.npz")[1] == 1


def test_a_cached_bundle_never_loads_the_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    feeds = tmp_path / "feeds"
    feeds.mkdir()
    rows = [{"id": f"d#p{i}", "text": f"page {i}"} for i in range(3)]
    (feeds / "passages.ndjson").write_text("".join(json.dumps(r) + "\n" for r in rows))
    cache = tmp_path / "cache.npz"

    monkeypatch.setattr(embeddings, "_encode_texts", _Encoder())
    first = embeddings.build_passage_embeddings(tmp_path, cache)
    assert [r["id"] for r in first] == ["d#p0", "d#p1", "d#p2"]

    def boom() -> None:
        raise AssertionError("the model was loaded for text already embedded")

    monkeypatch.undo()
    monkeypatch.setattr(embeddings, "_get_model", boom)
    assert embeddings.build_passage_embeddings(tmp_path, cache) == first


def test_the_deploy_persists_the_directory_the_exporter_writes() -> None:
    from watermark.config import Settings

    repo = Path(__file__).resolve().parents[1]
    settings = Settings(data_dir=repo / "data", shared_cache_root=repo / "data" / "cache")
    rel = settings.embedding_cache_dir.relative_to(repo).as_posix()
    workflow = (repo / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8")
    assert workflow.count(f"path: {rel}\n") == 2  # restore and save
