"""Tests for settings loading and derived paths."""

from __future__ import annotations

from pathlib import Path

import pytest

from watermark.config import Settings, repo_fixtures_dir
from watermark.sites import SITES

from .conftest import _scrubbed_env_names


def test_defaults() -> None:
    settings = Settings()
    assert settings.model == "claude-opus-4-8"
    assert settings.max_turns == 20


def test_env_prefix_override(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setenv("WATERMARK_MODEL", "claude-sonnet-4-6")
    monkeypatch.setenv("WATERMARK_MAX_TURNS", "5")
    settings = Settings()
    assert settings.model == "claude-sonnet-4-6"
    assert settings.max_turns == 5


def test_derived_paths(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path)
    assert settings.documents_dir == tmp_path / "documents"
    assert settings.extracted_dir == tmp_path / "extracted"
    settings.ensure_dirs()
    assert settings.documents_dir.is_dir()
    assert settings.extracted_dir.is_dir()


def test_repo_fixtures_dir_anchored_to_repo_not_data_dir(tmp_path: Path) -> None:
    """#616: offline `--offline` fixture paths must resolve relative to the repo, not
    `data_dir.parent` — which breaks under a relocated WATERMARK_DATA_DIR (e.g. a tmp dir)."""
    relocated = Settings(data_dir=tmp_path)
    fixtures = repo_fixtures_dir("hydrology")
    # Anchored at the real repo tree (these are committed), independent of data_dir.
    assert fixtures.is_dir()
    assert tmp_path not in fixtures.parents
    # And the committed gis/poi fixtures resolve the same way.
    assert repo_fixtures_dir("gis").is_dir()
    assert repo_fixtures_dir("poi").is_dir()
    # The relocated settings didn't change where fixtures live.
    assert relocated.data_dir == tmp_path


def test_site_default_resolves_lima() -> None:
    # The per-site knobs resolve from the active (default Lima) site profile (#325).
    settings = Settings()
    assert settings.site == "lima"
    assert settings.nwis_sites == ["04187100", "04186500"]
    assert settings.nasa_power_lat == 40.74
    assert settings.rsei_fips == "39003"
    assert settings.econ_fips == "39003"
    assert settings.eia861_utility_number == 14006
    assert settings.hydro_utm_epsg == 32617


def test_env_overrides_site_profile(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    # An explicit env var still wins over the profile, but unrelated knobs stay profile-sourced.
    monkeypatch.setenv("WATERMARK_NWIS_SITES", '["99999999"]')
    settings = Settings()
    assert settings.nwis_sites == ["99999999"]
    assert settings.rsei_fips == "39003"  # untouched -> from the Lima profile


def test_profile_list_not_aliased_to_singleton() -> None:
    # #1366 finding 1: the resolved list must be a fresh per-instance copy, NOT the
    # frozen SITES["lima"] singleton's list — otherwise a connector doing
    # settings.nwis_sites.sort()/.append() silently mutates the module-level profile
    # for every later consumer (get_settings() is lru_cached, SITES is a singleton).
    settings = Settings()
    assert settings.nwis_sites == SITES["lima"].nwis_sites
    assert settings.nwis_sites is not SITES["lima"].nwis_sites
    before = list(SITES["lima"].nwis_sites)
    settings.nwis_sites.append("00000000")
    assert SITES["lima"].nwis_sites == before  # singleton untouched


def test_profile_fields_recorded_in_fields_set() -> None:
    # #1366 finding 2: profile-resolved knobs must land in model_fields_set so a
    # model_dump(exclude_unset=True) echo/snapshot reproduces the run instead of
    # silently dropping exactly the per-site knobs.
    settings = Settings()
    assert "nwis_sites" in settings.model_fields_set
    assert "rsei_fips" in settings.model_fields_set
    dumped = settings.model_dump(exclude_unset=True)
    assert dumped["nwis_sites"] == ["04187100", "04186500"]
    assert dumped["rsei_fips"] == "39003"


def test_unknown_site_is_a_hard_error(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setenv("WATERMARK_SITE", "atlantis")
    with pytest.raises(ValueError, match="unknown WATERMARK_SITE 'atlantis'"):
        Settings()


# --- the hermetic-settings fixture's name collection (conftest._scrubbed_env_names) ---------
# The fixture is session-scoped and autouse, so by the time any test runs it has already
# scrubbed this process. These exercise the helper it is built on, against a layout in
# ``tmp_path`` and an explicit ``environ``, so nothing here depends on the developer's own
# environment. Every value below is a stand-in; only names are ever compared.


def _linked_worktree(tmp_path: Path) -> tuple[Path, Path]:
    """A main checkout and a worktree nested under it, as `git worktree add` lays them out."""
    main = tmp_path / "main"
    # `_shared_checkout_root` only accepts a root that holds the corpus.
    (main / "data").mkdir(parents=True)
    gitdir = main / ".git" / "worktrees" / "wt"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n", encoding="utf-8")
    worktree = main / ".claude" / "worktrees" / "wt"
    worktree.mkdir(parents=True)
    (worktree / ".git").write_text(f"gitdir: {gitdir}\n", encoding="utf-8")
    return main, worktree


def test_a_worktree_scrubs_the_names_its_main_checkout_env_declares(tmp_path: Path) -> None:
    # mise walks up from a nested worktree and injects the MAIN checkout's `.env`; the worktree
    # has none of its own. Reading only the worktree's file scrubbed nothing, which left every
    # "this credential is absent" test red in a worktree and green in CI.
    main, worktree = _linked_worktree(tmp_path)
    (main / ".env").write_text(
        "# a comment, then a blank line\n\nDEPLOY_TOKEN=stand-in\nexport HUB_TOKEN = stand-in\n",
        encoding="utf-8",
    )
    assert not (worktree / ".env").exists()

    names = _scrubbed_env_names(worktree, environ={})

    assert {"DEPLOY_TOKEN", "HUB_TOKEN"} <= names
    assert "export HUB_TOKEN" not in names  # the `export ` prefix is syntax, not the name


def test_a_worktree_with_its_own_env_scrubs_both_files(tmp_path: Path) -> None:
    main, worktree = _linked_worktree(tmp_path)
    (main / ".env").write_text("FROM_MAIN=stand-in\n", encoding="utf-8")
    (worktree / ".env").write_text("FROM_WORKTREE=stand-in\n", encoding="utf-8")

    assert {"FROM_MAIN", "FROM_WORKTREE"} <= _scrubbed_env_names(worktree, environ={})
    # The main checkout is its own root: it never reads a worktree's file.
    main_names = _scrubbed_env_names(main, environ={})
    assert "FROM_MAIN" in main_names
    assert "FROM_WORKTREE" not in main_names


def test_everything_settings_reads_is_scrubbed_without_any_env_file(tmp_path: Path) -> None:
    # A shell `export` or a CI step's `env:` reaches `Settings` exactly as a `.env` does, and no
    # file names it. The prefix is matched as pydantic-settings matches it: case-insensitively.
    environ = {
        "WATERMARK_MODEL": "stand-in",
        "watermark_site": "stand-in",
        "WATERMARK_SITE_ADMIN_LIMA": "stand-in",  # read outside the model, same prefix
        "ANTHROPIC_API_KEY": "stand-in",
        "PATH": "/usr/bin",
        "XDG_CACHE_HOME": "/stand-in",
    }

    names = _scrubbed_env_names(tmp_path, environ=environ)

    assert {
        "WATERMARK_MODEL",
        "watermark_site",
        "WATERMARK_SITE_ADMIN_LIMA",
        "ANTHROPIC_API_KEY",
    } <= names
    # A declared alias is scrubbed whether or not it is set, so teardown removes a leaked one.
    assert {"AWS_REGION", "AWS_ACCESS_KEY_ID", "GITHUB_TOKEN"} <= names
    assert "PATH" not in names
    # An OS-wide convention other libraries resolve their caches from: left alone...
    assert "XDG_CACHE_HOME" not in names
    # ...unless a `.env` names it, which was scrubbed before this rule existed and still is.
    (tmp_path / ".env").write_text("XDG_CACHE_HOME=/stand-in\n", encoding="utf-8")
    assert "XDG_CACHE_HOME" in _scrubbed_env_names(tmp_path, environ=environ)
