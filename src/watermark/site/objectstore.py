"""Upload the source-document corpus into the R2 object store (epic #274, B3 / #279).

The bytes behind the ``/api/doc`` Pages Function (B2 / #278): ``watermark objectstore sync``
walks ``data/documents/**`` and PUTs each file into a Cloudflare R2 bucket
(S3-compatible), keyed by its ``data/documents`` rel. It is:

* **incremental** — skips an object whose remote size + ETag already match (so reruns
  upload nothing and only hash a file whose size already matches);
* **vault-aware** — the corpus lives in the artifact vault, so a working tree usually holds a few of
  its files (#2147). A document that has to be uploaded and is not here is planned as ``absent``, so
  the CLI can fetch it from the vault first; one whose object is already in the bucket at the
  recorded size needs no bytes at all;
* **honest about bytes it does not hold** — an unresolved Git-LFS pointer (a 130-byte stub) is
  reported and never uploaded;
* **type-stamping** — sets each object's ``Content-Type`` + ``media_type``/``render_class``
  metadata (from A1 / #275) so B2 serves the right type without re-sniffing.

The transport is a tiny SigV4-signed :mod:`httpx` client (no boto3 dependency); all the
upload-*decision* logic is pure and unit-tested against a fake store. Chain of custody:
this only reads source bytes — it never alters one.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Collection, Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol
from urllib.parse import quote

import httpx

from watermark.config import Settings
from watermark.connectors._sigv4 import sigv4_authorization
from watermark.logging import get_logger
from watermark.site.documents import (
    PublishAllowlist,
    _document_stat,
    build_documents,
    load_publish_allowlist,
)
from watermark.site.exhibits import export_exhibits, publishable_exhibit_sources

log = get_logger(__name__)

# sha256 of the empty string (the payload hash for a bodyless HEAD request).
_EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
# Over HTTPS, S3/R2 accept an unhashed payload — avoids hashing a 137 MB body twice.
_UNSIGNED_PAYLOAD = "UNSIGNED-PAYLOAD"
# How much of a body one socket write carries. The client's write timeout applies per write, and a
# `bytes` body is a single write, so a 232 MB file had one deadline for the whole transfer and hit
# it. In chunks, the timeout measures a stall rather than the size of the file.
_PUT_CHUNK = 1 << 20


class ObjectStoreUnconfiguredError(RuntimeError):
    """Raised when the R2 credentials/endpoint aren't set (WATERMARK_DOCUMENTS_OBJECT_STORE_*)."""


# --- the work list (pure) -----------------------------------------------------
@dataclass(frozen=True)
class SyncItem:
    """One source file queued for the object store; ``rel`` is also the R2 object key."""

    rel: str  # data/documents-relative path (the chain-of-custody name) == the R2 key
    path: Path
    size: int
    media_type: str
    render_class: str
    available: bool  # the real bytes are in this tree (not absent, not a Git-LFS pointer)


class UnknownDocumentError(ValueError):
    """Raised when a selected rel is not in the documents catalog. ``rels`` names each one."""

    def __init__(self, rels: list[str]) -> None:
        self.rels = rels
        super().__init__(f"not in the documents catalog: {', '.join(rels)}")


def bytes_are_here(path: Path) -> bool:
    """Whether this tree holds the file's real bytes.

    NOT ``DocumentEntry.available``: that asks whether *anything* holds the bytes, so it is true for
    a file only the vault record names and for an unresolved pointer. Both are right for a catalog
    and wrong for an upload, which can only send what it can read.
    """
    _, present, is_pointer = _document_stat(path)
    return present and not is_pointer


def corpus_items(
    documents_dir: Path,
    *,
    collection: str | None = None,
    rels: Collection[str] | None = None,
) -> list[SyncItem]:
    """Every catalogued source file as a :class:`SyncItem`, reusing the documents catalog.

    ``collection`` scopes to one ``data/documents/<slug>`` for a lighter dev loop; the
    default is the full corpus (the dev-full decision in epic #274). ``rels`` scopes to exactly
    those documents, and raises :class:`UnknownDocumentError` if the catalog lacks any of them: a
    mistyped name must not read as an upload that had nothing to do.
    """
    wanted = None if rels is None else set(rels)
    result = build_documents(documents_dir)
    items: list[SyncItem] = []
    for coll in result.collections:
        if collection is not None and coll.slug != collection:
            continue
        for e in coll.entries:
            if wanted is not None and e.rel not in wanted:
                continue
            path = documents_dir / e.rel
            items.append(
                SyncItem(
                    rel=e.rel,
                    path=path,
                    size=e.size_bytes,
                    media_type=e.media_type,
                    render_class=e.render_class,
                    available=bytes_are_here(path),
                )
            )
    if wanted is not None and (unknown := sorted(wanted - {i.rel for i in items})):
        raise UnknownDocumentError(unknown)
    return items


def publish_policy(settings: Settings) -> PublishAllowlist:
    """The publish policy across the **network**: the allowlist plus every site's exhibits.

    An export builds this for one site at a time and the deployed gate is the union over sites, so
    the uploader needs the union too. A site's exhibits live in ``data/site/exhibits.yaml`` (Lima)
    or ``data/site/<slug>/exhibits.yaml``.
    """
    site_dir = settings.data_dir / "site"
    sources: set[str] = set()
    for manifest in [site_dir / "exhibits.yaml", *sorted(site_dir.glob("*/exhibits.yaml"))]:
        if manifest.is_file():
            exhibits = export_exhibits(manifest, settings.documents_dir)
            sources.update(publishable_exhibit_sources(exhibits))
    return load_publish_allowlist(site_dir / "published-documents.yaml", exhibit_sources=sources)


# --- store protocol + sync plan ----------------------------------------------
@dataclass(frozen=True)
class RemoteHead:
    """What a HEAD reveals about an existing object."""

    size: int
    etag: str  # the ETag, quotes stripped (== the body MD5 for a single-part PUT)


class ObjectStore(Protocol):
    """The minimal store surface the sync logic needs (HEAD to compare, PUT to upload)."""

    def head(self, key: str) -> RemoteHead | None: ...
    def put(
        self, key: str, body: bytes, *, content_type: str, metadata: dict[str, str]
    ) -> None: ...


@dataclass
class SyncPlan:
    """What a sync would do: upload these, skip those (current / LFS pointer / not in this tree).

    ``absent`` items need uploading and are not on this disk: the committed vault record names
    them, so the catalog knows their size, but the bytes have to be fetched before they can go.
    """

    upload: list[SyncItem] = field(default_factory=list)
    absent: list[SyncItem] = field(default_factory=list)
    unchanged: list[SyncItem] = field(default_factory=list)
    lfs_skipped: list[SyncItem] = field(default_factory=list)

    @property
    def upload_bytes(self) -> int:
        return sum(i.size for i in self.upload)


def md5_hex(path: Path) -> str:
    """Streaming MD5 of a file (matches an R2 single-part-PUT ETag)."""
    digest = hashlib.md5()  # matches the S3 ETag (not a security hash)
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def plan_sync(
    items: list[SyncItem],
    store: ObjectStore,
    *,
    hasher: Callable[[Path], str] = md5_hex,
) -> SyncPlan:
    """Decide what to upload: skip what this tree cannot read, skip objects already current.

    The local hash is computed only when a remote object of the *same size* already
    exists (Python short-circuits ``and``), so a no-change rerun never hashes a file
    whose size already differs — and an empty bucket never hashes at all.

    A file that is not on disk cannot be hashed. If the bucket holds an object of the recorded
    size it counts as unchanged, since there is nothing here to compare it with and nothing here
    to replace it with; otherwise it is ``absent``.
    """
    plan = SyncPlan()
    for it in items:
        on_disk = it.path.is_file()
        if on_disk and not it.available:
            plan.lfs_skipped.append(it)
            continue
        head = store.head(it.rel)
        same_size = head is not None and head.size == it.size
        if not on_disk:
            (plan.unchanged if same_size else plan.absent).append(it)
            continue
        if head is not None and same_size and head.etag == hasher(it.path):
            plan.unchanged.append(it)
            continue
        plan.upload.append(it)
    return plan


@dataclass
class SyncResult:
    uploaded: int
    unchanged: int
    lfs_skipped: int
    absent: int
    uploaded_bytes: int
    failed: list[tuple[SyncItem, str]] = field(default_factory=list)  # (item, why)


def run_sync(
    items: list[SyncItem],
    store: ObjectStore,
    *,
    dry_run: bool = False,
    on_upload: Callable[[SyncItem], None] | None = None,
    hasher: Callable[[Path], str] = md5_hex,
) -> tuple[SyncPlan, SyncResult]:
    """Plan, then (unless ``dry_run``) upload the changed files, stamping type metadata.

    One file that will not upload does not cost the rest of the queue: it is recorded in
    ``failed`` and the run goes on. The caller must treat a non-empty ``failed`` as a failure.
    """
    plan = plan_sync(items, store, hasher=hasher)
    uploaded = 0
    uploaded_bytes = 0
    failed: list[tuple[SyncItem, str]] = []
    if not dry_run:
        for it in plan.upload:
            try:
                store.put(
                    it.rel,
                    it.path.read_bytes(),
                    content_type=it.media_type,
                    metadata={"media_type": it.media_type, "render_class": it.render_class},
                )
            except (httpx.HTTPError, OSError) as exc:
                log.warning("objectstore.upload_failed", rel=it.rel, error=str(exc))
                failed.append((it, f"{type(exc).__name__}: {exc}"))
                continue
            uploaded += 1
            uploaded_bytes += it.size
            if on_upload is not None:
                on_upload(it)
    return plan, SyncResult(
        uploaded=uploaded,
        unchanged=len(plan.unchanged),
        lfs_skipped=len(plan.lfs_skipped),
        absent=len(plan.absent),
        uploaded_bytes=uploaded_bytes,
        failed=failed,
    )


# --- SigV4-signed R2 transport ------------------------------------------------
# The signer itself is neutral machinery, hoisted to watermark.connectors._sigv4 (#1079)
# and re-exported here for the existing objectstore callers/tests.


class R2Store:
    """A minimal SigV4-signed S3 client for one R2 bucket — HEAD + PUT only."""

    def __init__(
        self,
        *,
        account_id: str,
        bucket: str,
        access_key_id: str,
        secret_access_key: str,
        endpoint: str = "",
        region: str = "auto",
        client: httpx.Client | None = None,
    ) -> None:
        if not (access_key_id and secret_access_key and (endpoint or account_id)):
            raise ObjectStoreUnconfiguredError(
                "R2 object store is not configured — set WATERMARK_DOCUMENTS_OBJECT_STORE_* "
                "(account id + S3 access key id/secret). See docs/object-store.md."
            )
        self._endpoint = (endpoint or f"https://{account_id}.r2.cloudflarestorage.com").rstrip("/")
        self._bucket = bucket
        self._host = httpx.URL(self._endpoint).host
        self._access_key = access_key_id
        self._secret = secret_access_key
        self._region = region
        self._client = client or httpx.Client(timeout=300.0)

    def _key_path(self, key: str) -> str:
        return quote(key, safe="/")

    def _url(self, key: str) -> str:
        return f"{self._endpoint}/{self._bucket}/{self._key_path(key)}"

    def _auth_headers(
        self, method: str, key: str, payload_hash: str, extra: dict[str, str]
    ) -> dict[str, str]:
        now = datetime.now(UTC)
        amzdate = now.strftime("%Y%m%dT%H%M%SZ")
        headers = {
            "host": self._host,
            "x-amz-content-sha256": payload_hash,
            "x-amz-date": amzdate,
            **extra,
        }
        auth = sigv4_authorization(
            method=method,
            canonical_uri=f"/{self._bucket}/{self._key_path(key)}",
            canonical_querystring="",
            headers=headers,
            payload_hash=payload_hash,
            access_key=self._access_key,
            secret_key=self._secret,
            amzdate=amzdate,
            datestamp=amzdate[:8],
            region=self._region,
        )
        return {**headers, "authorization": auth}

    def head(self, key: str) -> RemoteHead | None:
        headers = self._auth_headers("HEAD", key, _EMPTY_SHA256, {})
        # Cloudflare compresses text for a client that accepts it, and a compressed reply carries
        # neither the object's length nor its strong ETag: every HTML object then reads as changed.
        headers["accept-encoding"] = "identity"
        resp = self._client.request("HEAD", self._url(key), headers=headers)
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        return RemoteHead(
            size=int(resp.headers.get("content-length", "0")),
            etag=resp.headers.get("etag", "").strip('"'),
        )

    def download(self, key: str, sink: Callable[[bytes], None]) -> bool:
        """Stream the object at *key* into *sink*, chunk by chunk; ``False`` if it is absent.

        Streamed rather than returned whole: the largest corpus object is 137 MB, and the vault
        pull (`watermark.documents.store`) hashes while it writes so it never holds a copy.
        """
        headers = self._auth_headers("GET", key, _EMPTY_SHA256, {})
        with self._client.stream("GET", self._url(key), headers=headers) as resp:
            if resp.status_code == 404:
                return False
            resp.raise_for_status()
            for chunk in resp.iter_bytes(1 << 20):
                sink(chunk)
        return True

    def put(self, key: str, body: bytes, *, content_type: str, metadata: dict[str, str]) -> None:
        extra = {"content-type": content_type}
        # S3 user metadata: x-amz-meta-* headers; underscores → hyphens for proxy safety.
        for k, v in metadata.items():
            extra[f"x-amz-meta-{k.replace('_', '-')}"] = v
        headers = self._auth_headers("PUT", key, _UNSIGNED_PAYLOAD, extra)
        # Stated, because a streamed body would otherwise go out `Transfer-Encoding: chunked`,
        # which S3 refuses.
        headers["content-length"] = str(len(body))
        resp = self._client.request("PUT", self._url(key), headers=headers, content=_chunks(body))
        resp.raise_for_status()


def _chunks(body: bytes) -> Iterator[bytes]:
    view = memoryview(body)
    for start in range(0, len(view), _PUT_CHUNK):
        yield bytes(view[start : start + _PUT_CHUNK])


def store_from_settings(settings: Settings, *, target: str) -> R2Store:
    """Build the R2 client for ``--target {local,remote}`` (dev vs prod bucket)."""
    bucket = (
        settings.documents_object_store_bucket
        if target == "remote"
        else settings.documents_object_store_dev_bucket
    )
    return R2Store(
        account_id=settings.documents_object_store_account_id,
        bucket=bucket,
        access_key_id=settings.documents_object_store_access_key_id,
        secret_access_key=settings.documents_object_store_secret_access_key,
        endpoint=settings.documents_object_store_endpoint,
    )
