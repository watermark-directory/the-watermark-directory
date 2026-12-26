"""The peer-site corpus gate (#2137) — its verdict logic, and negative controls against the binary.

The binary-backed tests skip without a usable ``yidam``; the CI ``corpus`` job runs this file
explicitly beside the gate, so they are live there.
"""

from __future__ import annotations

import shutil
import uuid
from pathlib import Path

import pytest

from watermark.config import Settings
from watermark.site import corpus_peers, yidam_cli

REPO_ROOT = Path(__file__).resolve().parents[1]
needs_binary = pytest.mark.skipif(
    not yidam_cli.usable(), reason="no yidam binary that speaks --format json"
)


def _base() -> Settings:
    return Settings(site="lima", data_dir=REPO_ROOT / "data")


def test_a_node_key_strips_the_corpus_prefix_suffix_and_line() -> None:
    assert corpus_peers._node_key(".yidam/corpus/question/lead-ohd000001.yml") == (
        "question/lead-ohd000001"
    )
    assert corpus_peers._node_key(".yidam/corpus/hypothesis/surveillance.yml:9") == (
        "hypothesis/surveillance"
    )


def test_every_known_gap_names_a_registered_site() -> None:
    from watermark.sites import SITES

    assert set(corpus_peers.KNOWN_UNSOURCED) <= set(SITES)


def test_the_default_scope_is_every_registered_site(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Not only the selectable ones: #2137's last four gaps sat on unpublished sites."""
    from watermark.sites import SITES

    seen: list[str] = []
    monkeypatch.setattr(corpus_peers, "check_site", lambda slug, *_: seen.append(slug))
    corpus_peers.check_sites(tmp_path)
    assert seen == list(SITES)


@needs_binary
def test_a_parallel_sweep_returns_the_verdicts_a_serial_one_does_in_the_same_order(
    tmp_path: Path,
) -> None:
    """`workers` may only change how long the sweep takes — never what it says or in what order.

    The CI gate prints verdicts in registry order and a reader diffs one run against the last,
    so a pool that returned them as they finished would make every run look like a change.
    Two sites are enough to cross the process boundary, which is also what proves a verdict
    survives being pickled back.
    """
    slugs = ["van-wert", "troy-piqua"]
    serial = corpus_peers.check_sites(tmp_path / "serial", slugs, _base())
    pooled = corpus_peers.check_sites(tmp_path / "pooled", slugs, _base(), workers=2)

    def summary(verdicts: list[corpus_peers.PeerVerdict]) -> list[tuple[object, ...]]:
        return [
            (
                v.site,
                v.passed,
                v.graph_check.summary(),
                [(e.node, e.detail) for e in v.errors],
                v.unexpected_unsourced,
                v.stale_known,
            )
            for v in verdicts
        ]

    assert [v.site for v in pooled] == slugs
    assert summary(pooled) == summary(serial)


def test_an_unknown_slug_is_refused_before_anything_is_deleted(tmp_path: Path) -> None:
    """The slug becomes a path that is rmtree'd, so it is validated first."""
    keep = tmp_path / "keep"
    keep.mkdir()
    (keep / "evidence.txt").write_text("x", encoding="utf-8")
    with pytest.raises(ValueError):
        corpus_peers.check_site("../keep", tmp_path / "work", _base())
    assert (keep / "evidence.txt").is_file()


@needs_binary
def test_an_uncited_verified_claim_fails_and_a_stale_gap_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Positive control, then both ratchet directions, over a peer with a [verified] lead.

    Troy-Piqua's OHD000001 lead asserts `[verified]` and cites two sources: the coverage record and,
    since 2026-12-26, the City's signed water agreement. Stripping both citations from the projected
    node must make the binary see it, and the gate fail.
    """
    verdict = corpus_peers.check_site("troy-piqua", tmp_path, _base())
    assert verdict.passed, (verdict.errors, verdict.unexpected_unsourced, verdict.stale_known)

    real = corpus_peers.regenerate_mirror

    def uncited(settings: Settings, *, corpus_dir: Path, check: bool) -> object:
        result = real(settings, corpus_dir=corpus_dir, check=check)
        node = corpus_dir / "question" / "lead-ohd000001.yml"
        text = node.read_text(encoding="utf-8")
        for source in ("oepa-ohd000001-coverage", "troy-piqua-city-commission-instruments"):
            cite = f"- target: ../../catalog/{source}.md\n  relationship: rests-on\n"
            assert cite in text
            text = text.replace(cite, "")
        assert "relationship: rests-on" not in text
        node.write_text(text, encoding="utf-8")
        return result

    monkeypatch.setattr(corpus_peers, "regenerate_mirror", uncited)
    unlisted = corpus_peers.check_site("troy-piqua", tmp_path, _base())
    assert unlisted.unexpected_unsourced == ["question/lead-ohd000001"]
    assert not unlisted.passed
    monkeypatch.setattr(corpus_peers, "regenerate_mirror", real)

    # Listed but not firing, an entry is stale, so the list cannot over-excuse.
    monkeypatch.setitem(
        corpus_peers.KNOWN_UNSOURCED, "troy-piqua", frozenset({"question/lead-not-a-node"})
    )
    stale = corpus_peers.check_site("troy-piqua", tmp_path, _base())
    assert stale.stale_known == ["question/lead-not-a-node"]
    assert not stale.passed


@needs_binary
def test_a_workdir_inside_the_repository_is_refused() -> None:
    """The binary resolves its root upward, and inside this repo would report on Lima's mirror.

    Written into the repo deliberately (an ignored path under `.yidam/`), because that is the
    case that happened: eight "peers" all reporting Lima's instance count, every one clean.
    """
    workdir = REPO_ROOT / ".yidam" / f"peers-test-{uuid.uuid4().hex[:8]}"
    try:
        with pytest.raises(RuntimeError, match="outside the repository"):
            corpus_peers.check_site("van-wert", workdir, _base())
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
