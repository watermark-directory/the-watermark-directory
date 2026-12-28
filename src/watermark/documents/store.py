"""Ask the vault store about the committed record, and fetch from it (#2267, epic #2141).

The record (`data/*/*/vault.yaml`) names every vaulted byte by content address; the store
(`s3://watermark-documents/vault`, `.yidam/config.toml`'s lone `[vault.default]`) is supposed to hold
each one. Nothing checked that it did. #2267 found nine published PDFs whose record was committed
and whose bytes never reached the store, so chain of custody for them rested on one contributor's
disk, and a passage rebuild anywhere else silently dropped 48 passages.

Two questions, answered from the **committed record alone**:

* :func:`remote_check` — does the store hold every address the record routes to it? One HEAD per
  distinct address. ``watermark documents manifest --check --remote``.
* :func:`pull` — fetch what this machine's cache lacks. ``watermark documents pull``.

**Why BOSC needs its own pull.** ``yidam vault pull`` learns what to fetch from `.yidam/catalog/`,
which is *projected* by ``watermark corpus-mirror`` and git-ignored. On a fresh checkout that
directory does not exist, so ``pull`` answers "Nothing to pull" and ``status --remote`` answers
"The corpus names no artifacts" — both true of an empty catalog and both reading as success.
:func:`pull` reads `vault.yaml`, which is committed, so it cannot be a no-op for want of a
projection step. It writes the same ``<cache>/sha256/<aa>/<hex>`` layout yidam does (RFC-0023:
"No manifests in the store. No index objects. No `latest`."), so the two are interchangeable and
``watermark documents hydrate`` places the bytes either way.

**A fetched byte is verified before it is reachable.** The address is the identity: an entry whose
bytes do not hash to its path is a corruption nothing downstream could detect, so the body is
hashed while it streams into a temporary sibling and claimed with ``os.link`` only once the digest
and size match the record.

**`redistributable: false` is never asked about.** `corpus_catalog` routes such an artifact to
``vault: none`` and ``yidam vault push`` refuses it by design, so its absence from the store is the
intended state, not a gap. Those are counted as ``local-only``, separately, so the number is seen.
"""

from __future__ import annotations

import contextlib
import hashlib
import os
import tempfile
import tomllib
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from pydantic import BaseModel, ConfigDict

from watermark.documents.vault import (
    MANIFEST_NAME,
    VaultArtifact,
    _cache_address,
    cache_dir,
    cache_path,
    recorded_artifacts,
)

if TYPE_CHECKING:
    from watermark.config import Settings
    from watermark.site.objectstore import RemoteHead

#: The one vault this repository declares (`.yidam/config.toml`). A second one would need `holds`
#: on both — see that file — and this module would have to route by them.
VAULT_NAME = "default"


class VaultStore(Protocol):
    """The store surface this needs: HEAD to ask, a streamed GET to fetch."""

    def head(self, key: str) -> RemoteHead | None: ...
    def download(self, key: str, sink: Callable[[bytes], None]) -> bool: ...


@dataclass(frozen=True)
class VaultLocation:
    """Where `[vault.<name>]` keeps its bytes: ``s3://<bucket>/<prefix>`` at ``endpoint``."""

    bucket: str
    prefix: str
    endpoint: str
    region: str

    def key(self, sha256: str) -> str:
        """``<prefix>/sha256/<aa>/<64-hex>`` — the layout RFC-0023 fixes for store and cache alike."""
        tail = f"sha256/{sha256[:2]}/{sha256}"
        return f"{self.prefix}/{tail}" if self.prefix else tail


def vault_location(repo_root: Path, name: str = VAULT_NAME) -> VaultLocation:
    """Read `[vault.<name>]` from the committed `.yidam/config.toml`.

    Read from yidam's own file rather than restated as a setting, so this and ``yidam vault push``
    cannot disagree about which store "the vault" is.
    """
    config = tomllib.loads((repo_root / ".yidam" / "config.toml").read_text(encoding="utf-8"))
    vault = config["vault"][name]
    url = str(vault["url"])
    if not url.startswith("s3://"):
        raise ValueError(f"[vault.{name}] url {url!r} is not an s3:// store")
    bucket, _, prefix = url.removeprefix("s3://").partition("/")
    return VaultLocation(
        bucket=bucket,
        prefix=prefix.strip("/"),
        endpoint=str(vault.get("endpoint", "")),
        region=str(vault.get("region", "auto")),
    )


def store_from_settings(settings: Settings, location: VaultLocation) -> VaultStore:
    """The R2 client for the vault. Credentials are the R2 token `objectstore` already uses.

    ``yidam`` reads the same token under ``YIDAM_VAULT_DEFAULT_*`` (docs/artifact-vault.md); here it
    comes through `Settings`, per the repo's config rule.
    """
    from watermark.site.objectstore import R2Store

    return R2Store(
        account_id=settings.documents_object_store_account_id,
        bucket=location.bucket,
        access_key_id=settings.documents_object_store_access_key_id,
        secret_access_key=settings.documents_object_store_secret_access_key,
        endpoint=location.endpoint or settings.documents_object_store_endpoint,
        region=location.region,
    )


def _routed(
    artifacts: Iterable[VaultArtifact],
) -> tuple[dict[str, list[VaultArtifact]], list[VaultArtifact]]:
    """``(sha256 -> the artifacts naming it, local-only artifacts)``.

    Grouped by address because the store is: 476 files are byte-duplicates, and asking once per
    address is both cheaper and the honest unit — a missing blob is missing for every rel naming it.
    """
    by_address: dict[str, list[VaultArtifact]] = {}
    local_only: list[VaultArtifact] = []
    for artifact in artifacts:
        if artifact.redistributable:
            by_address.setdefault(artifact.sha256, []).append(artifact)
        else:
            local_only.append(artifact)
    return by_address, local_only


class StoreFinding(BaseModel):
    """One recorded address the store does not hold as recorded."""

    model_config = ConfigDict(extra="forbid")

    # absent-from-store | size-mismatch | store-error
    kind: str
    sha256: str
    rels: list[str]
    detail: str = ""


class RemoteReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    addresses: int  # distinct addresses asked about
    local_only: int  # redistributable: false artifacts — routed nowhere, deliberately not asked
    findings: list[StoreFinding]


def remote_check(
    data_dir: Path,
    store: VaultStore,
    location: VaultLocation,
    *,
    rels: Iterable[str] | None = None,
    workers: int = 16,
) -> RemoteReport:
    """HEAD every distinct address the record routes to the store; report what it lacks.

    A size disagreement is reported too: the key *asserts* a digest, and an object of the wrong
    length under it cannot be the recorded bytes. (Its digest is not re-checked — that would mean
    downloading 3.6 GB; :func:`pull` verifies every byte it actually fetches.)

    An error answering one HEAD is a ``store-error`` finding, never a pass. A check that skipped
    what it could not ask would report a clean store for the reason it is meant to catch.
    """
    artifacts = recorded_artifacts(data_dir)
    if rels is not None:
        wanted = set(rels)
        artifacts = {rel: a for rel, a in artifacts.items() if rel in wanted}
    by_address, local_only = _routed(artifacts.values())

    def ask(sha256: str) -> StoreFinding | None:
        names = sorted(a.rel for a in by_address[sha256])
        expected = by_address[sha256][0].bytes
        try:
            head = store.head(location.key(sha256))
        except Exception as exc:  # every failure is a finding, never a pass
            return StoreFinding(kind="store-error", sha256=sha256, rels=names, detail=str(exc))
        if head is None:
            return StoreFinding(kind="absent-from-store", sha256=sha256, rels=names)
        if head.size != expected:
            return StoreFinding(
                kind="size-mismatch",
                sha256=sha256,
                rels=names,
                detail=f"records {expected} bytes, store holds {head.size}",
            )
        return None

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        answers = list(pool.map(ask, sorted(by_address)))
    findings = sorted((f for f in answers if f is not None), key=lambda f: (f.kind, f.rels))
    return RemoteReport(addresses=len(by_address), local_only=len(local_only), findings=findings)


class PullOutcome(BaseModel):
    """What the pull did, or would do, for one address (or one name that has none)."""

    model_config = ConfigDict(extra="forbid")

    # cached | fetched | would-fetch | absent-from-store | corrupt | store-error | local-only
    # | unrecorded
    action: str
    sha256: str  # empty only when ``unrecorded``: no record, so no address
    rels: list[str]
    detail: str = ""


def _fetch(store: VaultStore, key: str, target: Path, sha256: str, size: int) -> PullOutcome | str:
    """Stream *key* into a temporary sibling of *target*; claim *target* only if it verifies.

    Returns the action name on success, or a failure outcome (rels filled in by the caller).
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=target.parent, prefix=".pull-", suffix=".part")
    tmp = Path(tmp_name)
    digest = hashlib.sha256()
    written = 0
    try:
        with open(fd, "wb") as out:

            def sink(chunk: bytes) -> None:
                nonlocal written
                digest.update(chunk)
                written += len(chunk)
                out.write(chunk)

            found = store.download(key, sink)
        if not found:
            return PullOutcome(action="absent-from-store", sha256=sha256, rels=[])
        if digest.hexdigest() != sha256 or written != size:
            return PullOutcome(
                action="corrupt",
                sha256=sha256,
                rels=[],
                detail=f"store object hashes to {digest.hexdigest()[:12]}… ({written} bytes); "
                f"nothing written",
            )
        tmp.chmod(0o644)
        # Another process may have claimed it since our cache look. Whatever is there is answered
        # by the next `hydrate`, which verifies cache entries before placing them.
        with contextlib.suppress(FileExistsError):
            os.link(tmp, target)
        return "fetched"
    finally:
        tmp.unlink(missing_ok=True)


def pull(
    data_dir: Path,
    store: VaultStore | None,
    location: VaultLocation,
    *,
    rels: Iterable[str] | None = None,
    settings: Settings | None = None,
    check: bool = False,
    workers: int = 8,
) -> list[PullOutcome]:
    """Fill this machine's vault cache with every recorded address it lacks.

    An address already in the cache is ``cached`` only if its bytes hash to it — a wrong entry is
    reported ``corrupt`` and left alone, since this never overwrites a cache entry. With
    ``check=True`` (or no *store*) nothing is fetched: an uncached address is ``would-fetch`` without asking the
    store (``manifest --check --remote`` is the question for the store).

    A name in *rels* that no manifest records is ``unrecorded``, never dropped: a mistyped name must
    not read as a pull that had nothing to do.
    """
    artifacts = recorded_artifacts(data_dir)
    unrecorded: list[str] = []
    if rels is not None:
        wanted = set(rels)
        unrecorded = sorted(wanted - artifacts.keys())
        artifacts = {rel: a for rel, a in artifacts.items() if rel in wanted}
    by_address, local_only = _routed(artifacts.values())
    cache = cache_dir(settings)

    def one(sha256: str) -> PullOutcome:
        names = sorted(a.rel for a in by_address[sha256])
        size = by_address[sha256][0].bytes
        target = cache_path(cache, sha256)
        if target.exists():
            if _cache_address(target) == (sha256, size):
                return PullOutcome(action="cached", sha256=sha256, rels=names)
            return PullOutcome(
                action="corrupt",
                sha256=sha256,
                rels=names,
                detail=f"cache entry {target} does not hash to its address; left alone",
            )
        if check or store is None:
            return PullOutcome(action="would-fetch", sha256=sha256, rels=names)
        try:
            result = _fetch(store, location.key(sha256), target, sha256, size)
        except Exception as exc:  # reported, never swallowed into a pass
            return PullOutcome(action="store-error", sha256=sha256, rels=names, detail=str(exc))
        if isinstance(result, str):
            return PullOutcome(action=result, sha256=sha256, rels=names)
        return result.model_copy(update={"rels": names})

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        outcomes = list(pool.map(one, sorted(by_address)))
    outcomes.extend(
        PullOutcome(
            action="local-only",
            sha256=a.sha256,
            rels=[a.rel],
            detail="redistributable: false — routed to no store",
        )
        for a in sorted(local_only, key=lambda a: a.rel)
    )
    outcomes.extend(
        PullOutcome(
            action="unrecorded", sha256="", rels=[rel], detail=f"named by no {MANIFEST_NAME}"
        )
        for rel in unrecorded
    )
    return outcomes
