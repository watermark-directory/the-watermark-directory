"""The shared bulk-archive store, the ECHO request budget, and RSEI's one-pass reduction."""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from watermark import rsei
from watermark.config import Settings, _shared_checkout_root
from watermark.connectors import _ratelimit, bulk

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURE = REPO_ROOT / "tests" / "fixtures" / "rsei" / "RSEIv2312_Public_Release_Data.zip"


# --- shared root ----------------------------------------------------------------------------


def test_a_relocated_data_dir_keeps_its_own_shared_cache(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path / "data")
    assert settings.bulk_cache_dir == tmp_path / "data" / "cache" / "bulk"


def test_an_explicit_shared_root_wins(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path / "data", shared_cache_root=tmp_path / "shared")
    assert settings.bulk_cache_dir == tmp_path / "shared" / "bulk"


def test_a_worktree_resolves_to_its_main_checkout(tmp_path: Path) -> None:
    main = tmp_path / "main"
    (main / "data").mkdir(parents=True)
    gitdir = main / ".git" / "worktrees" / "wt"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    wt = main / ".claude" / "worktrees" / "wt"
    wt.mkdir(parents=True)
    (wt / ".git").write_text(f"gitdir: {gitdir}\n")
    assert _shared_checkout_root(wt) == main.resolve()
    assert _shared_checkout_root(main) == main  # a plain checkout is its own root


# --- bulk store -----------------------------------------------------------------------------


def _ensure(root: Path, **kw: object) -> bulk.Archive:
    args: dict[str, object] = {
        "source": "src",
        "name": "a.zip",
        "url": "https://example.invalid/a.zip",
        "offline": True,
        "timeout_s": 1.0,
    }
    args.update(kw)
    return bulk.ensure(root, **args)  # type: ignore[arg-type]


def test_a_legacy_per_worktree_copy_is_adopted_not_downloaded(tmp_path: Path) -> None:
    legacy = tmp_path / "old" / "a.zip"
    legacy.parent.mkdir()
    legacy.write_bytes(b"archive-bytes")
    arc = _ensure(tmp_path / "store", legacy_paths=(legacy,), adopt_unrecorded=True)
    assert arc.path == tmp_path / "store" / "src" / "a.zip"
    assert arc.path.read_bytes() == b"archive-bytes"
    assert not arc.downloaded
    assert arc.record["adopted"] is True
    assert arc.record["last_modified"] is None  # unknowable after the fact: never guessed
    assert arc.record["url"] == "https://example.invalid/a.zip"


def test_an_unrecorded_archive_is_not_adopted_unless_the_source_allows_it(
    tmp_path: Path,
) -> None:
    path = bulk.archive_path(tmp_path, "src", "a.zip")
    path.parent.mkdir(parents=True)
    path.write_bytes(b"x")
    with pytest.raises(FileNotFoundError, match="offline"):
        _ensure(tmp_path)  # ECHO's rule: no sidecar -> fetch again (refused offline)


def test_a_tampered_archive_is_refused(tmp_path: Path) -> None:
    path = bulk.archive_path(tmp_path, "src", "a.zip")
    path.parent.mkdir(parents=True)
    path.write_bytes(b"x")
    _ensure(tmp_path, adopt_unrecorded=True)
    time.sleep(0.01)  # a new mtime, so the memoized hash cannot be reused
    path.write_bytes(b"y")
    with pytest.raises(bulk.BulkArchiveError, match="sha256"):
        _ensure(tmp_path, adopt_unrecorded=True)


def test_refresh_is_refused_offline(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="refresh"):
        _ensure(tmp_path, refresh=True)


# --- ECHO budget ----------------------------------------------------------------------------


def test_the_budget_waits_once_the_window_is_full(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clock = [1000.0]
    slept: list[float] = []
    monkeypatch.setattr(_ratelimit.time, "time", lambda: clock[0])

    def sleep(s: float) -> None:
        slept.append(s)
        clock[0] += s

    monkeypatch.setattr(_ratelimit.time, "sleep", sleep)
    budget = tmp_path / "echo.budget"
    for _ in range(3):
        assert _ratelimit.acquire(budget, limit=3, window_s=60) == 0.0
    waited = _ratelimit.acquire(budget, limit=3, window_s=60)
    assert waited == pytest.approx(60.5)  # until the oldest slot ages out
    assert len(json.loads(budget.read_text())) == 1  # all three aged out together


def test_a_disabled_or_corrupt_budget_never_blocks(tmp_path: Path) -> None:
    budget = tmp_path / "echo.budget"
    assert _ratelimit.acquire(budget, limit=0) == 0.0
    budget.write_text("not json")
    assert _ratelimit.acquire(budget, limit=1) == 0.0


def test_retry_after_is_honoured_and_capped() -> None:
    assert _ratelimit.retry_after_s({"retry-after": "30"}, 5.0, ceiling=900) == 30.0
    assert _ratelimit.retry_after_s({"retry-after": "7200"}, 5.0, ceiling=900) == 900.0
    assert _ratelimit.retry_after_s({}, 5.0, ceiling=900) == 5.0
    assert _ratelimit.retry_after_s(None, 5.0, ceiling=900) == 5.0


# --- RSEI one pass --------------------------------------------------------------------------


def test_one_pass_over_many_targets_equals_each_built_alone(tmp_path: Path) -> None:
    """Reading the tables once for several reductions changes the cost, never a number."""
    settings = Settings(data_dir=tmp_path / "data", rsei_offline=True)
    dest = rsei.archive_path(settings)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(FIXTURE.read_bytes())

    alone = rsei.build_inventory(settings, fips="39003", county_name="Allen County, OH")
    some_id = alone.facilities[0].facility_id
    subset_alone = rsei.build_inventory(
        settings, fips="39003", county_name="Allen County, OH", facility_ids=[some_id]
    )
    county, subset, empty = rsei.build_inventories(
        settings,
        [
            rsei.CountyTarget("39003", "Allen County, OH"),
            rsei.CountyTarget("39003", "Allen County, OH", frozenset({some_id})),
            rsei.CountyTarget("99999", "Nowhere"),
        ],
    )
    assert county == alone
    assert subset == subset_alone
    assert empty.facilities == []
