"""Publish, audit and hydrate reviewed AERMOD objects independently of Astro."""

from __future__ import annotations

import argparse
import hashlib
import json
import lzma
import zlib
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from watermark.air.aermod import windows
from watermark.config import Settings, get_settings
from watermark.site.objectstore import R2Store
from watermark.sites import get_profile


class Object(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    index_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    size: int = Field(gt=0)
    encoding: Literal["rle-peak-hour-v2", "plume-json-v1"]

    @property
    def key(self) -> str:
        return f"v1/objects/sha256/{self.sha256[:2]}/{self.sha256}.bin"

    def verify(self, data: bytes) -> None:
        if len(data) != self.size or hashlib.sha256(data).hexdigest() != self.sha256:
            raise ValueError(f"Wrong simulation bytes for {self.key}")


class Manifest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: Literal[1] = 1
    site: str
    objects: dict[str, Object]


def manifest_path(root: Path, site: str) -> Path:
    return root / "simulation-manifests" / f"{site}.json"


def indexes(root: Path, site: str) -> list[Path]:
    return sorted(
        p
        for pattern in (
            f"air-placement/*/{site}/*/windows.json",
            f"air-windows/*/{site}/*/windows.json",
            f"air-plumes/{site}/*/index.json",
        )
        for p in root.glob(pattern)
    )


def inventory(root: Path, site: str, *, record: bool = False) -> Manifest:
    """Derive paths from known run directories, never from downloaded object names."""
    get_profile(site)
    path = manifest_path(root, site)
    expected = None if record else Manifest.model_validate_json(path.read_bytes())
    objects: dict[str, Object] = {}
    for index in indexes(root, site):
        raw = index.read_bytes()
        plume = index.name == "index.json"
        digest = (
            windows.PlumeIndex.model_validate_json(raw).sha256
            if plume
            else windows.WindowIndex.model_validate_json(raw).series_sha256
        )
        payload = index.with_name("plumes.deflate" if plume else windows.SERIES)
        rel = payload.relative_to(root).as_posix()
        if expected and rel not in expected.objects:
            raise ValueError(f"Unregistered simulation {rel}")
        obj = Object(
            sha256=digest,
            index_sha256=hashlib.sha256(raw).hexdigest(),
            size=expected.objects[rel].size if expected else payload.stat().st_size,
            encoding="plume-json-v1" if plume else "rle-peak-hour-v2",
        )
        if record or payload.exists():
            data = payload.read_bytes()
            obj.verify(data)
            if record:
                decoded = zlib.decompress(data)
                if plume:
                    if json.loads(decoded)["parents"] != json.loads(raw)["parents"]:
                        raise ValueError(f"Wrong plume parents for {rel}")
                elif not decoded or len(decoded) % 6:
                    raise ValueError(f"Invalid RLE planes for {rel}")
        objects[rel] = obj
    result = Manifest(site=site, objects=objects)
    if not objects or (expected and result != expected):
        raise ValueError(f"Simulation inventory mismatch for {site}")
    return result


def transfer(store: R2Store, root: Path, manifest: Manifest, action: str) -> None:
    for rel, obj in manifest.objects.items():
        dest = root / rel
        if action == "hydrate" and dest.exists():
            obj.verify(dest.read_bytes())
            continue
        head = store.head(obj.key)
        if action == "publish" and head is None:
            data = dest.read_bytes()
            obj.verify(data)
            store.put(
                obj.key,
                data,
                content_type="application/octet-stream",
                metadata={"sha256": obj.sha256},
            )
            head = store.head(obj.key)
        if not head or head.size != obj.size or head.sha256 != obj.sha256:
            raise ValueError(f"Missing or invalid remote metadata for {obj.key}")
        if action == "preflight":
            continue
        data_buf = bytearray()
        if not store.download(obj.key, data_buf.extend):
            raise ValueError(f"Missing {obj.key}")
        body = bytes(data_buf)
        obj.verify(body)
        if action == "hydrate":
            with dest.open("xb") as f:
                f.write(body)


def check_fields(settings: Settings, manifest: Manifest) -> None:
    from watermark.site.export import _dispersion_field

    used: set[str] = set()
    for field in _dispersion_field(settings) or []:
        for schedule in field.schedules:
            runs = [schedule.run, schedule.residential_run]
            for layout in schedule.layouts:
                runs.extend((layout.run, layout.residential_run))
            for run in runs:
                if run and run.state != "current":
                    raise ValueError(f"Stale schedule inputs for {run.artifact}")
        used.update(w.index.series_sha256 for w in field.windows)
        if field.placement:
            used.update(w.index.series_sha256 for w in field.placement.cases)
            if field.placement.plume_sha256:
                used.add(field.placement.plume_sha256)
    if used != {obj.sha256 for obj in manifest.objects.values()}:
        raise ValueError(f"Stale or unreachable simulation records for {manifest.site}")


def check_dist(root: Path, dist: Path) -> None:
    """Check the actual client references against the per-site release records."""
    if not dist.is_dir():
        raise ValueError("Missing deployment")
    if any(p.suffix in {".deflate", ".bin", ".plt", ".xz"} for p in dist.rglob("*")):
        raise ValueError("Unexpected simulation payload in static files")
    seen: set[tuple[str, str]] = set()
    for feed in dist.glob("network/*/feeds/air/dispersion.json"):
        for field in json.loads(feed.read_bytes()):
            site = field["site"]
            if site != feed.parents[2].name:
                raise ValueError(f"Wrong site in {feed}")
            placement = field.get("placement") or {}
            runs = field.get("windows", []) + placement.get("cases", [])
            seen.update((site, w["index"]["series_sha256"]) for w in runs)
            if placement.get("plume_sha256"):
                seen.add((site, placement["plume_sha256"]))
    expected = {
        (p.stem, obj.sha256)
        for p in (root / "simulation-manifests").glob("*.json")
        for obj in inventory(root, p.stem).objects.values()
    }
    if seen != expected:
        raise ValueError("Built simulation references differ from the release manifests")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=["record", "check", "publish", "audit", "hydrate", "preflight"]
    )
    parser.add_argument("--site")
    parser.add_argument("--dist", type=Path)
    args = parser.parse_args()
    settings = get_settings()
    root = settings.data_dir / "scenarios"
    if args.dist:
        check_dist(root, args.dist)
    sites = (
        [args.site]
        if args.site
        else sorted(
            {p.parent.parent.name for p in root.glob("air-*/*/*/*/windows.json")}
            | {p.stem for p in (root / "simulation-manifests").glob("*.json")}
            | {p.parent.parent.name for p in root.glob("air-plumes/*/*/index.json")}
        )
    )
    if not sites:
        parser.error("No simulation indexes")
    for site in sites:
        current = Settings(site=site)
        recording = args.action == "record"
        manifest = inventory(root, site, record=recording)
        if recording:
            for path in (root / "air-schedules").glob(f"*/*/*/{site}/*/*.plt"):
                path.with_suffix(".plt.xz").write_bytes(lzma.compress(path.read_bytes(), preset=2))
        if args.action != "preflight":
            check_fields(current, manifest)
        if recording:
            path = manifest_path(root, site)
            path.parent.mkdir(exist_ok=True)
            path.write_text(manifest.model_dump_json(indent=2) + "\n")
        elif args.action != "check":
            if not settings.simulations_access_key_id or not settings.simulations_secret_access_key:
                parser.error("Set WATERMARK_SIMULATIONS_* R2 credentials")
            store = R2Store(
                account_id=settings.simulations_account_id,
                bucket=settings.simulations_bucket,
                endpoint=settings.simulations_endpoint,
                access_key_id=settings.simulations_access_key_id,
                secret_access_key=settings.simulations_secret_access_key,
            )
            transfer(store, root, manifest, args.action)
        print(f"{site}: {args.action} {len(manifest.objects)} objects")


if __name__ == "__main__":
    main()
