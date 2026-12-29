"""The release boundary works without contacting R2 or running the engine."""

import hashlib
import json
import zlib
from pathlib import Path
from unittest.mock import Mock

import pytest

from watermark.simulations import check_dist, inventory, manifest_path, transfer
from watermark.site.objectstore import R2Store, RemoteHead
from watermark.sites import REFERENCE_SITE


def _release(root: Path) -> Path:
    directory = root / "air-plumes" / REFERENCE_SITE / "co"
    directory.mkdir(parents=True)
    path = directory / "plumes.deflate"
    data = zlib.compress(b'{"parents": {}}')
    path.write_bytes(data)
    digest = hashlib.sha256(data).hexdigest()
    (directory / "index.json").write_text(json.dumps({"parents": {}, "sha256": digest}))
    manifest = inventory(root, REFERENCE_SITE, record=True)
    record = manifest_path(root, REFERENCE_SITE)
    record.parent.mkdir()
    record.write_text(manifest.model_dump_json())
    return path


def test_offline_manifest_and_dist(tmp_path: Path) -> None:
    payload = _release(tmp_path)
    digest = hashlib.sha256(payload.read_bytes()).hexdigest()
    payload.unlink()
    manifest = inventory(tmp_path, REFERENCE_SITE)
    obj = next(iter(manifest.objects.values()))
    assert obj.key == f"v1/objects/sha256/{digest[:2]}/{digest}.bin"
    dist = tmp_path / "dist"
    feed = dist / "network" / REFERENCE_SITE / "feeds/air/dispersion.json"
    feed.parent.mkdir(parents=True)
    feed.write_text(json.dumps([{"site": REFERENCE_SITE, "placement": {"plume_sha256": digest}}]))
    check_dist(tmp_path, dist)
    feed.write_text("[]")
    with pytest.raises(ValueError, match="references"):
        check_dist(tmp_path, dist)
    index = payload.with_name("index.json")
    index.write_text(index.read_text() + "\n")
    with pytest.raises(ValueError, match="inventory"):
        inventory(tmp_path, REFERENCE_SITE)


def test_publish_is_incremental_and_hydration_refuses_corruption(tmp_path: Path) -> None:
    payload = _release(tmp_path)
    body = payload.read_bytes()
    manifest = inventory(tmp_path, REFERENCE_SITE)
    obj = next(iter(manifest.objects.values()))
    store = Mock(spec=R2Store)
    head = RemoteHead(obj.size, "etag", obj.sha256)
    store.head.side_effect = [None, head, head]
    store.download.side_effect = lambda _, sink: sink(body) or True
    transfer(store, tmp_path, manifest, "publish")
    transfer(store, tmp_path, manifest, "publish")
    store.put.assert_called_once_with(
        obj.key, body, content_type="application/octet-stream", metadata={"sha256": obj.sha256}
    )
    payload.unlink()
    store.head.side_effect = None
    store.head.return_value = head
    store.download.side_effect = lambda _, sink: sink(b"corrupt") or True
    with pytest.raises(ValueError, match="Wrong simulation"):
        transfer(store, tmp_path, manifest, "hydrate")
    assert not payload.exists()
    store.download.side_effect = lambda _, sink: sink(body) or True
    transfer(store, tmp_path, manifest, "hydrate")
    assert payload.read_bytes() == body
    payload.write_bytes(b"local change")
    with pytest.raises(ValueError, match="Wrong simulation"):
        transfer(store, tmp_path, manifest, "hydrate")
    assert payload.read_bytes() == b"local change"
    store.head.return_value = None
    with pytest.raises(ValueError, match="metadata"):
        transfer(store, tmp_path, manifest, "preflight")
