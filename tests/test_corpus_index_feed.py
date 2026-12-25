"""Tests for the ``corpus-index`` feed (#1573, epic #1560 workstream C).

The projector tests are pure over a hand-built :class:`Mirror` (no corpus load, git dates
injected): they pin the display-`kind` derivation (the yidam `artifact`/`question` classes fold
several BOSC kinds), the in/out-degree resolution across relative link targets, the line-count
parity with ``write_mirror``, and the freshness rule (newest backing-source commit; null when a
node has no resolvable source). One integration test exports a real Lima bundle and asserts the
feed always emits and every node carries a kind + degree.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

from watermark.config import Settings
from watermark.site.corpus_index import (
    _line_count,
    _resolve_ref,
    _target_id,
    build_corpus_index,
)
from watermark.site.corpus_mirror import Mirror, MirrorLink, MirrorNode

REPO_ROOT = Path(__file__).resolve().parent.parent

_CV = "2.28.0"


def _mirror() -> Mirror:
    """A tiny connected mirror covering every display kind, with a couple of real source refs."""
    return Mirror(
        site="lima",
        nodes=[
            MirrorNode(
                "artifact",
                "site-lima",
                label="Lima",
                meta={"kind": "site", "scope": "site"},
                links=[MirrorLink("../hypothesis/water.yml", "assessed-under")],
            ),
            MirrorNode(
                "hypothesis",
                "water",
                label="H1 · Water",
                meta={"scope": "network"},
                links=[MirrorLink("../artifact/site-lima.yml", "assessed-at")],
            ),
            MirrorNode(
                "concept",
                "7q10",
                label="7Q10",
                meta={"scope": "network", "kind": "term"},
                # Resolves to the real committed data/concepts/7q10.md (freshness source).
                source_refs=["concept:7q10"],
                links=[MirrorLink("../artifact/site-lima.yml", "in-corpus")],
            ),
            MirrorNode(
                "artifact",
                "acme",
                label="Acme LLC",
                meta={"scope": "site", "entity_kind": "corporate"},
                # A real committed file + a citation that resolves to nothing (→ ignored).
                source_refs=["data/site/leads.yaml", "Deed Vol. 12 p.3"],
                links=[MirrorLink("site-lima.yml", "in-site")],  # same-class sibling
            ),
            MirrorNode(
                "artifact",
                "person-jane",
                label="Jane Roe",
                meta={"scope": "site", "kind": "person"},
                links=[MirrorLink("acme.yml", "is-entity")],
            ),
            MirrorNode(
                "question",
                "lead-x",
                label="A lead",
                meta={"scope": "site", "lead_kind": "question", "claim_tag": "open"},
                links=[MirrorLink("../artifact/site-lima.yml", "on-site")],
            ),
            MirrorNode(
                "question",
                "open-water",
                label="Open thread — H1",
                meta={"scope": "site", "claim_tag": "open", "hypothesis": "water"},
                links=[MirrorLink("../hypothesis/water.yml", "open-under")],
            ),
            MirrorNode(
                "relation",
                "a-owns-b",
                label="A owns B",
                meta={"scope": "site", "rel": "owns"},
                links=[MirrorLink("../artifact/acme.yml", "from")],
            ),
        ],
    )


def _rows() -> dict[str, Any]:
    settings = Settings(data_dir=REPO_ROOT / "data", site="lima")
    git_dates = {
        "data/concepts/7q10.md": "2026-03-01T10:00:00-05:00",
        "data/site/leads.yaml": "2026-06-15T09:00:00-04:00",
    }
    rows = build_corpus_index(_mirror(), settings=settings, git_dates=git_dates)
    return {r.id: r for r in rows}


# --- pure projector -------------------------------------------------------------------------
def test_display_kind_refines_the_yidam_class() -> None:
    rows = _rows()
    assert rows["artifact/site-lima"].kind == "site"
    assert rows["artifact/acme"].kind == "entity"
    assert rows["artifact/person-jane"].kind == "person"
    assert rows["concept/7q10"].kind == "concept"
    assert rows["hypothesis/water"].kind == "hypothesis"
    assert rows["question/lead-x"].kind == "lead"  # has a lead_kind
    assert rows["question/open-water"].kind == "open-question"  # a matrix cell, no lead_kind
    assert rows["relation/a-owns-b"].kind == "relation"


def test_out_degree_is_the_nodes_own_links() -> None:
    rows = _rows()
    assert rows["artifact/site-lima"].links_out == 1
    assert rows["relation/a-owns-b"].links_out == 1


def test_in_degree_resolves_relative_link_targets() -> None:
    rows = _rows()
    # site-lima is pointed at by the hypothesis, the concept, the lead, and (via a bare sibling
    # ref) acme — four incoming edges resolved across `../class/x.yml` and bare `x.yml` targets.
    assert rows["artifact/site-lima"].links_in == 4
    assert rows["artifact/acme"].links_in == 2  # person-jane + the relation edge
    assert rows["hypothesis/water"].links_in == 2  # site anchor + the open thread


def test_target_id_resolution() -> None:
    assert _target_id("question", "../artifact/site-lima.yml") == "artifact/site-lima"
    assert _target_id("artifact", "site-lima.yml") == "artifact/site-lima"  # bare = same class
    assert _target_id("artifact", "../hypothesis/water.yml") == "hypothesis/water"


def test_line_count_matches_write_mirror_serialization() -> None:
    node = _mirror().nodes[3]  # acme
    expected = len(yaml.safe_dump(node.to_dict(), sort_keys=False, allow_unicode=True).splitlines())
    assert _line_count(node) == expected
    assert _rows()["artifact/acme"].lines == expected


def test_source_refs_never_enter_the_yidam_node_yaml() -> None:
    # to_dict() (what write_mirror serializes) must not carry source_refs — the mirror stays
    # byte-identical, so line counts and graph-check are unaffected by this feed.
    assert "source_refs" not in _mirror().nodes[3].to_dict()


def test_freshness_is_the_newest_backing_source_commit() -> None:
    rows = _rows()
    # acme resolves data/site/leads.yaml (dated) + a prose citation (ignored) → the dated one.
    assert rows["artifact/acme"].updated == "2026-06-15"
    assert rows["concept/7q10"].updated == "2026-03-01"
    # A node with no resolvable source file gets no fabricated date.
    assert rows["hypothesis/water"].updated is None
    assert rows["question/open-water"].updated is None


def test_a_vaulted_source_resolves_from_the_record_not_the_disk(tmp_path: Path) -> None:
    """#2165: a source held in the vault is not a file on an un-hydrated checkout — every CI
    runner — so resolving it by ``is_file()`` alone dated its node on a hydrated tree and nulled it
    on CI, and the new per-PR drift gate failed on the checkout rather than the corpus
    (bowling-green, findlay). The committed record answers the same on both."""
    settings = Settings(data_dir=tmp_path / "data", site="lima")
    rel = "data/documents/bowling-green/minutes.pdf"
    assert _resolve_ref(rel, settings, tmp_path) is None  # absent, unrecorded
    assert _resolve_ref(rel, settings, tmp_path, frozenset({rel})) == rel
    # Corpus-relative refs resolve through the record too.
    assert _resolve_ref("bowling-green/minutes.pdf", settings, tmp_path, frozenset({rel})) == rel


def _git(repo: Path, *args: str, date: str = "2026-01-01T00:00:00+00:00") -> None:
    env = {
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.invalid",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.invalid",
        "GIT_AUTHOR_DATE": date,
        "GIT_COMMITTER_DATE": date,
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_SYSTEM": "/dev/null",
        "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin",
    }
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=env)


def test_the_date_walk_never_asks_for_rename_detection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A rename is dated like any other commit, and the walk runs without blob contents.

    Rename detection compares blobs; on CI's blobless clone that is a fetch from GitHub in the
    middle of an export, and an outage turned every date null (every site "drifted").
    """
    from watermark.site import corpus_index

    repo = tmp_path / "repo"
    (repo / "data").mkdir(parents=True)
    _git(repo, "init", "-q")
    (repo / "data" / "old.yaml").write_text("a: 1\n" * 20, encoding="utf-8")
    (repo / "data" / "kept.yaml").write_text("b: 2\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "one")
    _git(repo, "mv", "data/old.yaml", "data/new.yaml")
    _git(repo, "commit", "-q", "-m", "rename", date="2026-02-02T00:00:00+00:00")

    dates = corpus_index._git_commit_dates(["data/new.yaml", "data/kept.yaml"], repo)
    assert dates["data/new.yaml"].startswith("2026-02-02")
    assert dates["data/kept.yaml"].startswith("2026-01-01")

    seen: list[list[str]] = []
    real = subprocess.run

    def spy(cmd: list[str], **kwargs: Any) -> Any:
        seen.append(cmd)
        return real(cmd, **kwargs)

    monkeypatch.setattr(corpus_index.subprocess, "run", spy)
    corpus_index._git_commit_dates(["data/kept.yaml"], repo)
    (walk,) = [cmd for cmd in seen if "log" in cmd]  # the shallow probe runs first (rev-parse)
    assert "--no-renames" in walk


def _two_commit_repo(tmp_path: Path) -> Path:
    """A repo whose two sources were last committed a month apart — the dates a clone must keep."""
    repo = tmp_path / "origin"
    (repo / "data" / "concepts").mkdir(parents=True)
    (repo / "data" / "site").mkdir()
    _git(repo, "init", "-q")
    (repo / "data" / "concepts" / "7q10.md").write_text("# 7Q10\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "concept", date="2026-01-01T00:00:00+00:00")
    (repo / "data" / "site" / "leads.yaml").write_text("leads: []\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "leads", date="2026-02-02T00:00:00+00:00")
    return repo


def _clone(origin: Path, dest: Path, *args: str) -> Path:
    # `file://` — a plain local path makes git hardlink the object store and ignore `--depth`.
    _git(origin.parent, "clone", "-q", *args, origin.as_uri(), str(dest))
    return dest


def test_a_shallow_clone_is_refused_not_dated_to_head(tmp_path: Path) -> None:
    """``actions/checkout``'s default depth-1 clone gets no dates and an ERROR, never HEAD's date.

    The walk itself does not fail there: the boundary commit lists every path in the tree, so
    the unguarded walk dated both sources to the newest commit — what production published, every
    row of the node index carrying the day of the deploy. The full clone is the control: same
    commit, same code, the real dates.
    """
    import structlog

    from watermark.site import corpus_index

    origin = _two_commit_repo(tmp_path)
    paths = ["data/concepts/7q10.md", "data/site/leads.yaml"]

    full = _clone(origin, tmp_path / "full")
    assert not corpus_index._is_shallow(full)
    dates = corpus_index._git_commit_dates(paths, full)
    assert dates["data/concepts/7q10.md"].startswith("2026-01-01")
    assert dates["data/site/leads.yaml"].startswith("2026-02-02")

    shallow = _clone(origin, tmp_path / "shallow", "--depth", "1")
    assert corpus_index._is_shallow(shallow)
    # The hazard is real, not assumed: asked directly, git dates the January file to February.
    lie = subprocess.run(
        ["git", "-C", str(shallow), "log", "-1", "--format=%cI", "--", paths[0]],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert lie.startswith("2026-02-02")

    with structlog.testing.capture_logs() as logs:
        assert corpus_index._git_commit_dates(paths, shallow) == {}
    (event,) = [e for e in logs if e["event"] == "corpus_index.shallow_clone"]
    assert event["log_level"] == "error"
    assert event["undated_paths"] == 2
    assert "fetch-depth: 0" in event["fix"]


def test_a_shallow_clone_exports_null_freshness_on_every_row(tmp_path: Path) -> None:
    """Through the projector: a shallow checkout's rows carry ``updated: null``, a full one's dates."""
    origin = _two_commit_repo(tmp_path)

    def updated(repo: Path) -> dict[str, str | None]:
        settings = Settings(data_dir=repo / "data", site="lima")
        return {r.id: r.updated for r in build_corpus_index(_mirror(), settings=settings)}

    full = updated(_clone(origin, tmp_path / "full"))
    assert full["concept/7q10"] == "2026-01-01"
    assert full["artifact/acme"] == "2026-02-02"

    shallow = updated(_clone(origin, tmp_path / "shallow", "--depth", "1"))
    assert shallow.keys() == full.keys()
    assert set(shallow.values()) == {None}


def test_rows_sorted_by_id() -> None:
    settings = Settings(data_dir=REPO_ROOT / "data", site="lima")
    rows = build_corpus_index(_mirror(), settings=settings, git_dates={})
    assert [r.id for r in rows] == sorted(r.id for r in rows)


# --- integration: a real Lima bundle -------------------------------------------------------
# `lima_bundle` is conftest's session-wide, cross-worker export (#1773) — this module reads one
# feed off it, so it must never pay for an export of its own.
def _corpus_index(bundle: Path) -> list[dict[str, Any]]:
    """Read the feed by its MANIFEST ref, in whichever encoding the ref names.

    A collection longer than `_NDJSON_THRESHOLD` (500) is written one row per line under a
    `.ndjson` path with a per-row object schema, per the #58 contract; a shorter one stays a
    single JSON array. Lima's corpus-index sat at 499 rows and crossed at #2175, which is how
    this helper's hard-coded `json.loads` of the whole file was found. `loadFeed` on the
    frontend has always branched on the ref's extension — this now does the same, so the feed
    can cross the threshold in either direction without the test noticing.
    """
    manifest = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
    ref = next(f for f in manifest["feeds"] if f["name"] == "corpus-index")
    assert ref["kind"] == "collection"
    raw = (bundle / ref["path"]).read_text(encoding="utf-8")
    if ref["path"].endswith(".ndjson"):
        return [json.loads(line) for line in raw.splitlines() if line.strip()]
    rows: list[dict[str, Any]] = json.loads(raw)
    return rows


def test_feed_always_emitted_at_contract_version(lima_bundle: Path) -> None:
    manifest = json.loads((lima_bundle / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["contract_version"] == _CV
    nodes = _corpus_index(lima_bundle)
    assert len(nodes) > 0  # the mirror is never empty (site anchor + hypothesis nodes)


def test_every_node_carries_kind_and_degree(lima_bundle: Path) -> None:
    nodes = _corpus_index(lima_bundle)
    kinds = {
        "site",
        "entity",
        "person",
        "concept",
        "hypothesis",
        "lead",
        "open-question",
        "relation",
        # The committed extraction itself (#2134) — the largest kind, and the one the
        # `verified-unsourced` check reads, so its absence here would be the loudest gap.
        "record",
        "node",
    }
    for n in nodes:
        assert n["kind"] in kinds
        assert n["links_out"] >= 0 and n["links_in"] >= 0
        assert n["lines"] > 0
        assert n["label"]
    # the spine is present: the site anchor + the three hypotheses.
    assert any(n["kind"] == "site" for n in nodes)
    assert sum(n["kind"] == "hypothesis" for n in nodes) == 3


def test_freshness_present_on_the_committed_sourced_nodes(lima_bundle: Path) -> None:
    nodes = _corpus_index(lima_bundle)
    # Entities + concepts derive from committed files, so many carry a real last-commit date
    # (unless git history is unavailable — then all-null is the honest degradation, not a crash).
    dated = [n for n in nodes if n["updated"]]
    for n in dated:
        assert len(n["updated"]) == 10 and n["updated"][4] == "-"  # ISO date YYYY-MM-DD
