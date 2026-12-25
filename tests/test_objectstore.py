"""Tests for the source-document object-store sync (epic #274, B3 / #279).

The transport (SigV4 + httpx) is validated against the published AWS reference vector;
all the upload-decision logic (rel→key, incremental skip, LFS skip, dry-run) is exercised
against an in-memory fake store — hermetic, no network.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import httpx
import pytest
from click.testing import Result
from typer.testing import CliRunner

from watermark.cli import app
from watermark.config import Settings
from watermark.site.objectstore import (
    ObjectStoreUnconfiguredError,
    R2Store,
    RemoteHead,
    SyncItem,
    corpus_items,
    md5_hex,
    plan_sync,
    publish_policy,
    run_sync,
    sigv4_authorization,
    store_from_settings,
)
from watermark.yamlio import safe_load

REPO_ROOT = Path(__file__).resolve().parents[1]


class _FakeClient:
    """Records the request httpx would have sent; returns a canned response."""

    def __init__(self, response: httpx.Response) -> None:
        self.response = response
        self.calls: list[dict[str, object]] = []

    def request(
        self,
        method: str,
        url: str,
        *,
        headers: dict[str, str],
        content: Iterable[bytes] | None = None,
    ) -> httpx.Response:
        body = None if content is None else b"".join(content)
        self.calls.append({"method": method, "url": url, "headers": headers, "content": body})
        # raise_for_status() needs the originating request attached.
        self.response.request = httpx.Request(method, url)
        return self.response


def _store(client: _FakeClient) -> R2Store:
    return R2Store(
        account_id="acct123",
        bucket="bkt",
        access_key_id="AK",
        secret_access_key="SK",
        client=client,  # type: ignore[arg-type]
    )


def test_head_404_is_absent_not_an_error() -> None:
    store = _store(_FakeClient(httpx.Response(404)))
    assert store.head("x/y.pdf") is None


def test_head_200_parses_size_and_unquoted_etag() -> None:
    resp = httpx.Response(200, headers={"content-length": "1234", "etag": '"abc123"'})
    store = _store(_FakeClient(resp))
    head = store.head("x/y.pdf")
    assert head == RemoteHead(size=1234, etag="abc123")


def test_head_missing_content_length_defaults_to_zero() -> None:
    store = _store(_FakeClient(httpx.Response(200, headers={"etag": '"e"'})))
    assert store.head("k") == RemoteHead(size=0, etag="e")


def test_head_other_error_raises() -> None:
    store = _store(_FakeClient(httpx.Response(500)))
    with pytest.raises(httpx.HTTPStatusError):
        store.head("k")


def test_put_rewrites_metadata_underscores_and_sends_body() -> None:
    client = _FakeClient(httpx.Response(200))
    store = _store(client)
    store.put(
        "x/y.pdf", b"PDFBYTES", content_type="application/pdf", metadata={"sha_256": "deadbeef"}
    )
    call = client.calls[-1]
    assert call["method"] == "PUT"
    assert call["content"] == b"PDFBYTES"
    headers = call["headers"]
    assert isinstance(headers, dict)
    assert headers["content-type"] == "application/pdf"
    # underscores → hyphens for proxy safety, x-amz-meta- prefix.
    assert headers["x-amz-meta-sha-256"] == "deadbeef"


def test_put_raises_on_error_status() -> None:
    store = _store(_FakeClient(httpx.Response(403)))
    with pytest.raises(httpx.HTTPStatusError):
        store.put("k", b"b", content_type="text/plain", metadata={})


# --- SigV4 against the AWS reference vector -----------------------------------
def test_sigv4_matches_aws_reference_vector() -> None:
    """The documented AWS "GET Object" SigV4 example must produce its published signature."""
    empty = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    auth = sigv4_authorization(
        method="GET",
        canonical_uri="/test.txt",
        canonical_querystring="",
        headers={
            "host": "examplebucket.s3.amazonaws.com",
            "range": "bytes=0-9",
            "x-amz-content-sha256": empty,
            "x-amz-date": "20130524T000000Z",
        },
        payload_hash=empty,
        access_key="AKIAIOSFODNN7EXAMPLE",
        secret_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
        amzdate="20130524T000000Z",
        datestamp="20130524",
        region="us-east-1",
        service="s3",
    )
    assert "Signature=f0e8bdb87c964420e857bd35b5d6ed310bd44f0170aba48dd91039c6036bdb41" in auth
    assert "SignedHeaders=host;range;x-amz-content-sha256;x-amz-date" in auth


# --- the work list ------------------------------------------------------------
def test_corpus_items_maps_rel_to_key_and_media_type(tmp_path: Path) -> None:
    docs = tmp_path / "documents"
    (docs / "recorder").mkdir(parents=True)
    (docs / "aedg").mkdir(parents=True)
    (docs / "recorder" / "deed.pdf").write_bytes(b"%PDF-1.4 body")
    (docs / "aedg" / "page.html").write_text("<html></html>", encoding="utf-8")

    items = {i.rel: i for i in corpus_items(docs)}
    assert items["recorder/deed.pdf"].media_type == "application/pdf"
    assert items["recorder/deed.pdf"].render_class == "pdf"
    assert items["aedg/page.html"].render_class == "html"
    assert items["recorder/deed.pdf"].path == docs / "recorder" / "deed.pdf"

    # --collection scopes to one slug.
    scoped = corpus_items(docs, collection="recorder")
    assert {i.rel for i in scoped} == {"recorder/deed.pdf"}


# --- the sync plan (incremental + LFS) ----------------------------------------
class _FakeStore:
    def __init__(self, heads: dict[str, RemoteHead]) -> None:
        self.heads = heads
        self.puts: list[tuple[str, str, dict[str, str], int]] = []

    def head(self, key: str) -> RemoteHead | None:
        return self.heads.get(key)

    def put(self, key: str, body: bytes, *, content_type: str, metadata: dict[str, str]) -> None:
        self.puts.append((key, content_type, metadata, len(body)))


def _item(tmp: Path, rel: str, body: bytes, *, available: bool = True) -> SyncItem:
    path = tmp / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    return SyncItem(
        rel=rel,
        path=path,
        size=len(body),
        media_type="application/pdf",
        render_class="pdf",
        available=available,
    )


def test_plan_sync_skips_unchanged_and_lfs(tmp_path: Path) -> None:
    current = _item(tmp_path, "a.pdf", b"%PDF-aaaa")
    changed = _item(tmp_path, "b.pdf", b"%PDF-bbbb")  # remote exists but differs
    fresh = _item(tmp_path, "c.pdf", b"%PDF-cccc")  # not in remote
    pointer = _item(tmp_path, "d.pdf", b"version https://git-lfs...", available=False)

    store = _FakeStore(
        {
            "a.pdf": RemoteHead(size=current.size, etag=md5_hex(current.path)),
            "b.pdf": RemoteHead(size=999, etag="deadbeef"),
        }
    )
    plan = plan_sync([current, changed, fresh, pointer], store)
    assert {i.rel for i in plan.unchanged} == {"a.pdf"}
    assert {i.rel for i in plan.upload} == {"b.pdf", "c.pdf"}
    assert {i.rel for i in plan.lfs_skipped} == {"d.pdf"}


def test_run_sync_dry_run_uploads_nothing(tmp_path: Path) -> None:
    items = [_item(tmp_path, "a.pdf", b"%PDF-a"), _item(tmp_path, "b.pdf", b"%PDF-b")]
    store = _FakeStore({})
    plan, result = run_sync(items, store, dry_run=True)
    assert store.puts == []
    assert result.uploaded == 0
    assert {i.rel for i in plan.upload} == {"a.pdf", "b.pdf"}  # planned, not done


def test_run_sync_uploads_changed_and_stamps_metadata(tmp_path: Path) -> None:
    items = [_item(tmp_path, "a.pdf", b"%PDF-a"), _item(tmp_path, "b.pdf", b"%PDF-b")]
    store = _FakeStore({"a.pdf": RemoteHead(size=items[0].size, etag=md5_hex(items[0].path))})
    plan, result = run_sync(items, store)
    assert result.uploaded == 1
    assert len(plan.unchanged) == 1
    key, content_type, metadata, nbytes = store.puts[0]
    assert key == "b.pdf"
    assert content_type == "application/pdf"
    assert metadata == {"media_type": "application/pdf", "render_class": "pdf"}
    assert nbytes == items[1].size


# --- store factory / config ---------------------------------------------------
def test_store_from_settings_requires_credentials(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path)  # no object-store creds
    try:
        store_from_settings(settings, target="remote")
    except ObjectStoreUnconfiguredError:
        pass
    else:  # pragma: no cover
        raise AssertionError("expected ObjectStoreUnconfiguredError")


def test_store_from_settings_selects_bucket_by_target(tmp_path: Path) -> None:
    settings = Settings(
        data_dir=tmp_path,
        documents_object_store_account_id="acct123",
        documents_object_store_access_key_id="AK",
        documents_object_store_secret_access_key="SK",
        documents_object_store_bucket="prod-bkt",
        documents_object_store_dev_bucket="dev-bkt",
    )
    remote = store_from_settings(settings, target="remote")
    local = store_from_settings(settings, target="local")
    assert remote._url("x/y.pdf").endswith("/prod-bkt/x/y.pdf")
    assert local._url("x/y.pdf").endswith("/dev-bkt/x/y.pdf")
    assert "acct123.r2.cloudflarestorage.com" in remote._url("k")


# --- bytes that are not on this disk (#2147) ----------------------------------
def test_plan_sync_plans_a_file_that_is_not_on_disk_instead_of_crashing(tmp_path: Path) -> None:
    """Regression: hashing a file only the vault holds raised FileNotFoundError mid-run."""
    needed = _item(tmp_path, "needed.pdf", b"%PDF-needed")
    stale = _item(tmp_path, "stale.pdf", b"%PDF-stale")
    held = _item(tmp_path, "held.pdf", b"%PDF-held")
    for item in (needed, stale, held):
        item.path.unlink()
    store = _FakeStore(
        {
            "held.pdf": RemoteHead(size=held.size, etag="cannot-be-compared"),
            "stale.pdf": RemoteHead(size=1, etag="older"),
        }
    )
    plan, result = run_sync([needed, stale, held], store)
    assert {i.rel for i in plan.absent} == {"needed.pdf", "stale.pdf"}
    assert {i.rel for i in plan.unchanged} == {"held.pdf"}
    assert (result.uploaded, store.puts) == (0, [])


def test_run_sync_carries_on_past_a_failed_upload_and_reports_it(tmp_path: Path) -> None:
    class _OneBadKey(_FakeStore):
        def put(
            self, key: str, body: bytes, *, content_type: str, metadata: dict[str, str]
        ) -> None:
            if key == "a.pdf":
                raise httpx.WriteTimeout("timed out")
            super().put(key, body, content_type=content_type, metadata=metadata)

    store = _OneBadKey({})
    items = [_item(tmp_path, "a.pdf", b"%PDF-a"), _item(tmp_path, "b.pdf", b"%PDF-b")]
    _, result = run_sync(items, store)
    assert [key for key, *_ in store.puts] == ["b.pdf"]
    assert result.uploaded == 1
    assert [(it.rel, why) for it, why in result.failed] == [("a.pdf", "WriteTimeout: timed out")]


# --- the wire -----------------------------------------------------------------
def test_head_asks_for_the_stored_bytes_so_a_web_page_keeps_its_size() -> None:
    client = _FakeClient(httpx.Response(200, headers={"content-length": "9", "etag": '"e"'}))
    _store(client).head("page.html")
    headers = client.calls[-1]["headers"]
    assert isinstance(headers, dict)
    assert headers["accept-encoding"] == "identity"
    # Added after signing: a header R2's edge may rewrite must not be part of the signature.
    assert "accept-encoding" not in headers["authorization"]


def test_put_sends_a_large_body_in_pieces_with_its_length_stated() -> None:
    seen: list[tuple[httpx.Headers, int, bytes]] = []

    class _Wire(httpx.BaseTransport):  # MockTransport joins the body before the handler sees it
        def handle_request(self, request: httpx.Request) -> httpx.Response:
            assert isinstance(request.stream, httpx.SyncByteStream)
            pieces = list(request.stream)
            seen.append((request.headers, len(pieces), b"".join(pieces)))
            return httpx.Response(200)

    body = bytes(range(256)) * 10_000  # 2.56 MB
    store = R2Store(
        account_id="acct123",
        bucket="bkt",
        access_key_id="AK",
        secret_access_key="SK",
        client=httpx.Client(transport=_Wire()),
    )
    store.put("big.pdf", body, content_type="application/pdf", metadata={})
    headers, pieces, sent = seen[0]
    assert sent == body
    assert pieces == 3
    assert headers["content-length"] == str(len(body))
    assert "transfer-encoding" not in headers  # S3 refuses a chunked PUT


# --- the command --------------------------------------------------------------
_ORIGINAL = "town/minutes.pdf"
_COPY = "town-redacted/minutes.redacted.pdf"


class _Policy:
    """Everything under ``town*`` is cleared; the original behind the copy is not."""

    redactions = (type("R", (), {"source": _ORIGINAL})(),)

    def is_published(self, rel: str) -> bool:
        return rel.startswith("town") and rel != _ORIGINAL


def _run(
    monkeypatch: pytest.MonkeyPatch, items: list[SyncItem], store: _FakeStore, *args: str
) -> Result:
    from watermark.site import objectstore

    monkeypatch.setattr(objectstore, "corpus_items", lambda *_a, **_k: items)
    monkeypatch.setattr(objectstore, "store_from_settings", lambda *_a, **_k: store)
    monkeypatch.setattr(objectstore, "publish_policy", lambda *_a: _Policy())
    return CliRunner().invoke(app, ["objectstore", *args])


def test_sync_never_uploads_the_original_behind_a_redacted_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    items = [_item(tmp_path, r, b"%PDF") for r in (_ORIGINAL, _COPY, "other/private.pdf")]
    for target in ("local", "remote"):
        store = _FakeStore({})
        result = _run(monkeypatch, items, store, "sync", "--target", target)
        assert result.exit_code == 0, result.output
        assert [key for key, *_ in store.puts] == [_COPY, "other/private.pdf"]
        assert "held back" in result.output

    store = _FakeStore({})
    _run(monkeypatch, items, store, "sync", "--target", "remote", "--published")
    assert [key for key, *_ in store.puts] == [_COPY]


def test_sync_fetches_what_it_needs_and_fails_on_what_it_cannot_get(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from watermark.cli import objectstore as cli

    items = [_item(tmp_path, r, b"%PDF") for r in ("town/a.pdf", "town/b.pdf")]
    for item in items:
        item.path.unlink()
    asked: list[str] = []

    def fetch(_settings: object, absent: list[SyncItem]) -> None:
        asked.extend(i.rel for i in absent)
        absent[0].path.write_bytes(b"%PDF")  # the vault holds a.pdf only

    monkeypatch.setattr(cli, "_fetch_from_vault", fetch)

    store = _FakeStore({})
    dry = _run(monkeypatch, items, store, "sync", "--dry-run")
    assert (dry.exit_code, asked, store.puts) == (0, [], [])

    result = _run(monkeypatch, items, store, "sync")
    assert asked == ["town/a.pdf", "town/b.pdf"]
    assert [key for key, *_ in store.puts] == ["town/a.pdf"]
    assert result.exit_code == 1
    assert "town/b.pdf" in result.output


def test_preflight_stops_a_build_that_offers_what_the_bucket_lacks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    items = [_item(tmp_path, r, b"%PDF") for r in ("town/a.pdf", "town/b.pdf")]
    gate = tmp_path / "gate.json"
    gate.write_text('{"rels": ["town/a.pdf", "town/b.pdf"]}', encoding="utf-8")
    a = RemoteHead(size=items[0].size, etag="e")

    missing = _run(
        monkeypatch, items, _FakeStore({"town/a.pdf": a}), "preflight", "--gate", str(gate)
    )
    assert missing.exit_code == 1
    assert "town/b.pdf" in missing.output
    assert "--published" in missing.output  # the command that fixes it

    full = _FakeStore({"town/a.pdf": a, "town/b.pdf": a})
    assert _run(monkeypatch, items, full, "preflight", "--gate", str(gate)).exit_code == 0

    absent = _run(monkeypatch, items, full, "preflight", "--gate", str(tmp_path / "no.json"))
    assert absent.exit_code == 1


def test_preflight_without_credentials_is_a_failure_not_a_skip(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from watermark.cli import objectstore as cli

    gate = tmp_path / "gate.json"
    gate.write_text('{"rels": ["town/a.pdf"]}', encoding="utf-8")
    unset = Settings(
        data_dir=tmp_path,
        documents_object_store_account_id="",
        documents_object_store_access_key_id="",
        documents_object_store_secret_access_key="",
    )
    monkeypatch.setattr(cli, "get_settings", lambda: unset)
    result = CliRunner().invoke(app, ["objectstore", "preflight", "--gate", str(gate)])
    assert result.exit_code == 1
    assert "not a pass" in result.output


def test_the_deploy_runs_the_preflight_before_wrangler() -> None:
    workflow = safe_load((REPO_ROOT / ".github/workflows/pages.yml").read_text(encoding="utf-8"))
    runs = [step.get("run", "") for step in workflow["jobs"]["deploy"]["steps"]]
    check = next(i for i, run in enumerate(runs) if "objectstore preflight" in run)
    deploy = next(i for i, run in enumerate(runs) if "wrangler pages deploy" in run)
    assert check < deploy
    step = workflow["jobs"]["deploy"]["steps"][check]
    assert "continue-on-error" not in step and "if" not in step


def test_publish_policy_clears_every_sites_exhibits(tmp_path: Path) -> None:
    site = tmp_path / "site"
    for sub, rel in (("", "aedg/lima.pdf"), ("fort-wayne", "fw/campus.pdf")):
        (tmp_path / "documents" / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / "documents" / rel).write_bytes(b"%PDF-1.4")
        (site / sub).mkdir(parents=True, exist_ok=True)
        (site / sub / "exhibits.yaml").write_text(
            f"exhibits:\n  - slug: {Path(rel).stem}\n    title: T\n    source: {rel}\n",
            encoding="utf-8",
        )
    policy = publish_policy(Settings(data_dir=tmp_path))
    assert policy.is_published("aedg/lima.pdf")
    assert policy.is_published("fw/campus.pdf")
    assert not policy.is_published("fw/other.pdf")


def test_sync_asks_the_bucket_about_a_file_on_disk_only_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class _Counting(_FakeStore):
        def __init__(self) -> None:
            super().__init__({})
            self.asked: list[str] = []

        def head(self, key: str) -> RemoteHead | None:
            self.asked.append(key)
            return super().head(key)

    items = [_item(tmp_path, r, b"%PDF") for r in ("town/a.pdf", "town/b.pdf")]
    store = _Counting()
    assert _run(monkeypatch, items, store, "sync").exit_code == 0
    assert store.asked == ["town/a.pdf", "town/b.pdf"]


def test_the_vault_fetch_works_with_a_relocated_data_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The vault is declared in the repo's `.yidam/config.toml`, wherever the data lives."""
    from watermark.cli import objectstore as cli
    from watermark.documents import store as vault_store
    from watermark.documents import vault

    pulled: list[tuple[Path, str, list[str]]] = []

    def pull(
        data_dir: Path,
        _store: object,
        location: vault_store.VaultLocation,
        *,
        rels: list[str],
        settings: Settings,
    ) -> list[object]:
        pulled.append((data_dir, location.bucket, rels))
        return []

    monkeypatch.setattr(vault_store, "store_from_settings", lambda *_a: _FakeStore({}))
    monkeypatch.setattr(vault_store, "pull", pull)
    monkeypatch.setattr(vault, "hydrate", lambda *_a, **_k: [])
    elsewhere = Settings(data_dir=tmp_path / "corpus")  # no .yidam/ beside it
    cli._fetch_from_vault(elsewhere, [_item(tmp_path, "town/a.pdf", b"%PDF")])
    assert pulled == [(tmp_path / "corpus", "watermark-documents", ["documents/town/a.pdf"])]
