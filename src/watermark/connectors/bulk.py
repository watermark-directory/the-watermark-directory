"""One shared store for national bulk ARCHIVES (EPA RSEI, ECHO Exporter, ICIS-NPDES).

These files are hundreds of megabytes each and identical for every site and every worktree, so
they live once under the caller's ``settings.bulk_cache_dir`` (the main checkout's git-ignored
``data/cache/bulk/``) rather than once per worktree. Every archive carries a JSON sidecar — the
URL, the server's ``Last-Modified``, ``retrieved_at``, the byte count and the sha256 — and is
used only while its bytes still hash to that sidecar, so the provenance published with anything
read from it is bound to the archive actually consumed.

Downloads are atomic (a unique temp file ``replace``d into place) and serialized by an
inter-process lock beside the archive: two worktrees onboarding sites at once fetch the file
once, and the second reuses the first's bytes. An archive already sitting at a source's old
per-worktree cache path is *adopted* (hard-linked where possible) instead of re-downloaded.

This is not :func:`watermark.connectors.cached_get`: that caches small JSON payloads with
committed fixtures for tests. A bulk archive has no fixture; tests build tiny stand-in zips.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import shutil
import tempfile
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, BinaryIO

from watermark.logging import get_logger

log = get_logger(__name__)


class BulkArchiveError(RuntimeError):
    """A cached archive no longer matches its sidecar, or cannot be obtained."""


@dataclass(frozen=True)
class Archive:
    """One bulk archive as consumed: an open handle on the bytes its sidecar VERIFIED.

    Read through ``handle``, never by reopening ``path``. A refresh in another process replaces
    the file at ``path`` (``os.replace`` installs a new file), but this handle keeps reading
    the generation that was hashed, so the rows consumed and the provenance published from
    ``record`` always describe the same bytes. Close it (or use the archive as a context
    manager) when the reads are done.
    """

    path: Path
    record: dict[str, Any]
    downloaded: bool  # fetched in this run, not reused from the cache
    handle: BinaryIO

    def close(self) -> None:
        self.handle.close()

    def __enter__(self) -> Archive:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


def archive_path(root: Path, source: str, name: str) -> Path:
    """Where ``source``'s archive ``name`` lives in the store rooted at ``root``.

    ``root`` is the caller's ``settings.bulk_cache_dir``: this module reads no configuration.
    """
    return root / source / name


def sidecar(path: Path) -> Path:
    return path.with_name(path.name + ".json")


def file_record(path: Path) -> dict[str, Any]:
    """The sidecar recorded when ``path`` was downloaded (or adopted)."""
    data: dict[str, Any] = json.loads(sidecar(path).read_text(encoding="utf-8"))
    return data


# (device, inode, size, mtime_ns) -> sha256. Hashing 800 MB costs seconds; a process that reads
# the same untouched archive for 30 sites should pay it once. A replaced file is a new inode and
# any in-place write changes size or mtime, so a stale entry can never vouch for new bytes.
_VERIFIED: dict[tuple[int, int, int, int], str] = {}


def _identity(st: os.stat_result) -> tuple[int, int, int, int]:
    return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns)


def _hash_handle(fh: BinaryIO) -> str:
    """The sha256 of the open file's bytes (memoized on its identity); leaves it at offset 0."""
    key = _identity(os.fstat(fh.fileno()))
    if key not in _VERIFIED:
        digest = hashlib.sha256()
        fh.seek(0)
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
        _VERIFIED[key] = digest.hexdigest()
    fh.seek(0)
    return _VERIFIED[key]


def sha256(path: Path) -> str:
    with path.open("rb") as fh:
        return _hash_handle(fh)


@contextmanager
def _locked(path: Path) -> Iterator[None]:
    """Hold an exclusive inter-process lock on ``path``'s archive for the block."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_name(path.name + ".lock").open("a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def _replace_atomic(dst: Path, fill: Callable[[Path], object]) -> None:
    """Write ``dst`` through a sibling temp file and ``os.replace`` it into place.

    ``fill(tmp_path)`` writes the content. An interruption leaves the old ``dst`` (or none),
    never a partial file a later run would take for a complete one.
    """
    dst.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=dst.parent, prefix=f"{dst.name}.", suffix=".part")
    os.close(fd)
    tmp = Path(tmp_name)
    try:
        fill(tmp)
        os.replace(tmp, dst)
    finally:
        tmp.unlink(missing_ok=True)


def _copy_atomic(src: Path, dst: Path) -> None:
    _replace_atomic(dst, lambda tmp: shutil.copy2(src, tmp))


def _write_sidecar(path: Path, meta: dict[str, Any]) -> None:
    text = json.dumps(meta, indent=2) + "\n"
    _replace_atomic(sidecar(path), lambda tmp: tmp.write_text(text, encoding="utf-8"))


def download(url: str, path: Path, *, timeout_s: float) -> None:
    """Stream ``url`` to ``path`` atomically and record its sidecar."""
    import httpx

    path.parent.mkdir(parents=True, exist_ok=True)
    log.info("bulk.download", url=url, dest=str(path))
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=f"{path.name}.", suffix=".part")
    tmp = Path(tmp_name)
    digest = hashlib.sha256()
    try:
        with (
            os.fdopen(fd, "wb") as out,
            httpx.stream("GET", url, timeout=timeout_s, follow_redirects=True) as resp,
        ):
            resp.raise_for_status()
            last_modified = resp.headers.get("last-modified")
            for chunk in resp.iter_bytes():
                out.write(chunk)
                digest.update(chunk)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    st = path.stat()
    _VERIFIED[_identity(st)] = digest.hexdigest()
    _write_sidecar(
        path,
        {
            "url": url,
            "last_modified": last_modified,
            "retrieved_at": datetime.now(UTC).isoformat(),
            "sha256": digest.hexdigest(),
            "bytes": st.st_size,
        },
    )


def _adopt_legacy(path: Path, legacy: Sequence[Path]) -> bool:
    """Bring an archive cached at an old per-worktree path into the store, without the network."""
    for old in legacy:
        if not (old.is_file() and old.stat().st_size > 0):
            continue
        # Sidecar first: an archive that lands without its record would be re-recorded (or
        # re-downloaded); a record without its archive is simply ignored by `ensure`.
        if sidecar(old).is_file():
            _copy_atomic(sidecar(old), sidecar(path))
        try:
            os.link(old, path)  # atomic: the name appears with all of its bytes
        except OSError:
            _copy_atomic(old, path)
        log.info("bulk.adopted_legacy", src=str(old), dest=str(path))
        return True
    return False


def _record_unrecorded(path: Path, url: str) -> None:
    """Write a sidecar for an archive cached before sidecars existed: hashed, marked adopted.

    Its server ``Last-Modified`` is unknowable after the fact, so it is recorded as null rather
    than guessed, and ``retrieved_at`` is the file's own mtime.
    """
    st = path.stat()
    _write_sidecar(
        path,
        {
            "url": url,
            "last_modified": None,
            "retrieved_at": datetime.fromtimestamp(st.st_mtime, UTC).isoformat(),
            "sha256": sha256(path),
            "bytes": st.st_size,
            "adopted": True,
        },
    )


def ensure(
    root: Path,
    *,
    source: str,
    name: str,
    url: str,
    offline: bool,
    timeout_s: float,
    refresh: bool = False,
    legacy_paths: Sequence[Path] = (),
    adopt_unrecorded: bool = False,
    offline_error: type[Exception] = FileNotFoundError,
) -> Archive:
    """The archive ``name`` of ``source``, verified against its sidecar; downloaded if needed.

    Resolution, under the archive's lock: the shared store → an old per-worktree copy at
    ``legacy_paths`` (adopted) → a download (refused ``offline``). ``refresh`` forces the
    download. An archive with no sidecar is re-downloaded, unless ``adopt_unrecorded`` lets a
    source whose cache never carried sidecars (RSEI) keep it and record one now. Raises
    :class:`BulkArchiveError` when the bytes no longer hash to the sidecar: a tampered or
    truncated archive is refused, never trusted.
    """
    path = archive_path(root, source, name)
    if refresh and offline:
        raise offline_error(f"cannot refresh bulk archive {source}/{name}: offline is set")
    downloaded = False
    with _locked(path):
        if not path.is_file() and not refresh:
            _adopt_legacy(path, legacy_paths)
        present = path.is_file() and path.stat().st_size > 0
        recorded = sidecar(path).is_file()
        if present and not recorded and adopt_unrecorded and not refresh:
            _record_unrecorded(path, url)
            recorded = True
        if refresh or not present or not recorded:
            if offline:
                raise offline_error(
                    f"bulk archive {source}/{name} is not cached at {path} and offline is set; "
                    "run online once to download it."
                )
            download(url, path, timeout_s=timeout_s)
            downloaded = True
        # Read the record and hash the bytes while still holding the lock, so a concurrent
        # refresh can't hand this reader one generation's sidecar and another's archive; the
        # handle opened here then keeps that generation after the lock is released.
        record = file_record(path)
        fh = path.open("rb")
        try:
            if _hash_handle(fh) != record.get("sha256"):
                raise BulkArchiveError(
                    f"{path} does not match its sidecar sha256; the cache pair is inconsistent. "
                    "Delete it (or refresh) to download it again."
                )
        except BaseException:
            fh.close()
            raise
    return Archive(path=path, record=record, downloaded=downloaded, handle=fh)
