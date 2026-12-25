"""Asking the vault store about the committed record, and pulling from it (#2267).

#2267: nine published PDFs had a committed `vault.yaml` record and no bytes in the store, and
nothing could notice. These tests run against an in-memory store, so they need no network and no
credentials. The real store was asked once by hand (see the PR) and its answer is not a fixture.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from pathlib import Path

import pytest
import yaml

from watermark.documents import store as store_mod
from watermark.documents.store import (
    VaultLocation,
    pull,
    remote_check,
    vault_location,
)
from watermark.documents.vault import build, cache_path, write
from watermark.site.objectstore import RemoteHead

REPO_ROOT = Path(__file__).resolve().parents[1]
LOCATION = VaultLocation(bucket="b", prefix="vault", endpoint="", region="auto")

_A = b"%PDF-1.4\nfirst\n"
_B = b"%PDF-1.4\nsecond, longer\n"


def _sha(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


class FakeStore:
    """An in-memory vault keyed exactly as R2 is: ``<prefix>/sha256/<aa>/<hex>``."""

    def __init__(self, objects: dict[str, bytes] | None = None, fail: set[str] | None = None):
        self.objects = objects or {}
        self.fail = fail or set()
        self.heads: list[str] = []

    def head(self, key: str) -> RemoteHead | None:
        self.heads.append(key)
        if key in self.fail:
            raise RuntimeError("HTTP 403")
        body = self.objects.get(key)
        return None if body is None else RemoteHead(size=len(body), etag="")

    def download(self, key: str, sink: Callable[[bytes], None]) -> bool:
        if key in self.fail:
            raise RuntimeError("HTTP 403")
        body = self.objects.get(key)
        if body is None:
            return False
        for i in range(0, len(body), 4):  # several chunks, so hashing must be incremental
            sink(body[i : i + 4])
        return True


@pytest.fixture
def recorded(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    """A record naming three files (two of them byte-duplicates), with no bytes on disk."""
    data_dir = tmp_path / "data"
    files = {
        "documents/aedg/a.pdf": _A,
        "documents/aedg/copy-of-a.pdf": _A,
        "documents/oepa/b.pdf": _B,
    }
    for rel, payload in files.items():
        (data_dir / rel).parent.mkdir(parents=True, exist_ok=True)
        (data_dir / rel).write_bytes(payload)
    write(data_dir, build(data_dir, tmp_path, rels=list(files)))
    for rel in files:
        (data_dir / rel).unlink()
    cache = tmp_path / "cache"
    monkeypatch.setattr(store_mod, "cache_dir", lambda _s=None: cache)
    return data_dir, cache


def _full_store() -> FakeStore:
    return FakeStore({LOCATION.key(_sha(p)): p for p in (_A, _B)})


# --- the location ---------------------------------------------------------------


def test_the_location_is_read_from_yidams_own_config() -> None:
    """Not restated as a setting: this and `yidam vault push` must name the same store."""
    location = vault_location(REPO_ROOT)
    assert (location.bucket, location.prefix) == ("watermark-documents", "vault")
    sha = "ab" + "0" * 62
    assert location.key(sha) == f"vault/sha256/ab/{sha}"


# --- remote_check ---------------------------------------------------------------


def test_a_store_holding_every_address_is_clean_and_asked_once_per_address(
    recorded: tuple[Path, Path],
) -> None:
    data_dir, _ = recorded
    store = _full_store()
    report = remote_check(data_dir, store, LOCATION)
    assert report.findings == []
    # Three rels, two addresses: the duplicate is one blob and is asked about once.
    assert report.addresses == 2
    assert len(store.heads) == 2


def test_an_address_the_store_lacks_is_reported_with_every_rel_naming_it(
    recorded: tuple[Path, Path],
) -> None:
    """The #2267 state: recorded, committed, and held by no store."""
    data_dir, _ = recorded
    store = FakeStore({LOCATION.key(_sha(_B)): _B})
    [finding] = remote_check(data_dir, store, LOCATION).findings
    assert finding.kind == "absent-from-store"
    assert finding.sha256 == _sha(_A)
    assert finding.rels == ["documents/aedg/a.pdf", "documents/aedg/copy-of-a.pdf"]


def test_an_object_of_the_wrong_length_is_not_the_recorded_bytes(
    recorded: tuple[Path, Path],
) -> None:
    data_dir, _ = recorded
    store = _full_store()
    store.objects[LOCATION.key(_sha(_B))] = b"short"
    [finding] = remote_check(data_dir, store, LOCATION).findings
    assert finding.kind == "size-mismatch"


def test_a_failed_question_is_a_finding_never_a_pass(recorded: tuple[Path, Path]) -> None:
    """A check that skipped what it could not ask would report clean for the reason it exists."""
    data_dir, _ = recorded
    store = _full_store()
    store.fail.add(LOCATION.key(_sha(_A)))
    [finding] = remote_check(data_dir, store, LOCATION).findings
    assert finding.kind == "store-error"
    assert "403" in finding.detail


def test_a_non_redistributable_artifact_is_counted_and_never_asked(
    recorded: tuple[Path, Path],
) -> None:
    """`redistributable: false` routes to no store by design, so its absence is not a gap."""
    data_dir, _ = recorded
    path = data_dir / "documents/oepa/vault.yaml"
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    raw["artifacts"][0]["redistributable"] = False
    path.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")

    store = FakeStore({LOCATION.key(_sha(_A)): _A})  # B is absent, and that is correct
    report = remote_check(data_dir, store, LOCATION)
    assert report.findings == []
    assert report.local_only == 1
    assert LOCATION.key(_sha(_B)) not in store.heads


def test_rels_narrows_what_is_asked(recorded: tuple[Path, Path]) -> None:
    data_dir, _ = recorded
    store = FakeStore()
    report = remote_check(data_dir, store, LOCATION, rels=["documents/oepa/b.pdf"])
    assert [f.rels for f in report.findings] == [["documents/oepa/b.pdf"]]


# --- pull -----------------------------------------------------------------------


def test_pull_fills_an_empty_cache_from_the_record_alone(recorded: tuple[Path, Path]) -> None:
    """The whole reason it exists: `yidam vault pull` needs a projected catalog; this does not."""
    data_dir, cache = recorded
    outcomes = pull(data_dir, _full_store(), LOCATION)
    assert sorted(o.action for o in outcomes) == ["fetched", "fetched"]
    for payload in (_A, _B):
        assert cache_path(cache, _sha(payload)).read_bytes() == payload
    assert not list(cache.rglob("*.part"))

    again = pull(data_dir, _full_store(), LOCATION)
    assert {o.action for o in again} == {"cached"}


def test_a_store_object_that_does_not_hash_to_its_key_is_never_placed(
    recorded: tuple[Path, Path],
) -> None:
    """Same length, different bytes: only the digest can tell, so the digest is checked."""
    data_dir, cache = recorded
    store = _full_store()
    store.objects[LOCATION.key(_sha(_A))] = _A[:-1] + b"?"
    by_sha = {o.sha256: o for o in pull(data_dir, store, LOCATION)}
    assert by_sha[_sha(_A)].action == "corrupt"
    assert not cache_path(cache, _sha(_A)).exists()
    assert not list(cache.rglob("*.part"))
    assert by_sha[_sha(_B)].action == "fetched"


def test_an_absent_object_is_reported_and_leaves_nothing(recorded: tuple[Path, Path]) -> None:
    data_dir, cache = recorded
    store = FakeStore({LOCATION.key(_sha(_B)): _B})
    by_sha = {o.sha256: o for o in pull(data_dir, store, LOCATION)}
    assert by_sha[_sha(_A)].action == "absent-from-store"
    assert by_sha[_sha(_A)].rels == ["documents/aedg/a.pdf", "documents/aedg/copy-of-a.pdf"]
    assert not cache_path(cache, _sha(_A)).exists()


def test_a_wrong_cache_entry_is_reported_and_never_overwritten(
    recorded: tuple[Path, Path],
) -> None:
    data_dir, cache = recorded
    wrong = cache_path(cache, _sha(_A))
    wrong.parent.mkdir(parents=True)
    wrong.write_bytes(b"not a")
    by_sha = {o.sha256: o for o in pull(data_dir, _full_store(), LOCATION)}
    assert by_sha[_sha(_A)].action == "corrupt"
    assert wrong.read_bytes() == b"not a"


def test_a_name_no_manifest_records_is_reported_not_dropped(recorded: tuple[Path, Path]) -> None:
    """The bare form (no `documents/`) matched nothing and vanished, so the pull looked complete."""
    data_dir, _ = recorded
    outcomes = pull(data_dir, _full_store(), LOCATION, rels=["documents/oepa/b.pdf", "oepa/b.pdf"])
    assert [(o.action, o.rels) for o in outcomes] == [
        ("fetched", ["documents/oepa/b.pdf"]),
        ("unrecorded", ["oepa/b.pdf"]),
    ]


def test_cli_pull_exits_1_on_an_unrecorded_name(
    recorded: tuple[Path, Path], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from typer.testing import CliRunner

    from watermark.cli import app
    from watermark.config import Settings

    data_dir, _ = recorded
    monkeypatch.setattr("watermark.cli.documents.get_settings", lambda: Settings(data_dir=data_dir))
    monkeypatch.setattr("watermark.documents.store.vault_location", lambda _root: LOCATION)
    listing = tmp_path / "paths.txt"
    listing.write_text("oepa/b.pdf\n", encoding="utf-8")
    result = CliRunner().invoke(app, ["documents", "pull", "--check", "--paths-from", str(listing)])
    assert result.exit_code == 1, result.output
    assert "unrecorded oepa/b.pdf" in result.output


def test_check_fetches_nothing_and_needs_no_store(recorded: tuple[Path, Path]) -> None:
    data_dir, cache = recorded
    outcomes = pull(data_dir, None, LOCATION, check=True)
    assert {o.action for o in outcomes} == {"would-fetch"}
    assert not cache.exists()
