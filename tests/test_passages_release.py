"""The Pages release must match reviewed artifacts and use isolated database bindings."""

import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DB = "12345678-1234-1234-1234-123456789abc"


def release(tmp_path: Path, config: str) -> subprocess.CompletedProcess[str]:
    cfg = tmp_path / "web/wrangler.toml"
    cfg.write_text(config)
    return subprocess.run(
        [sys.executable, str(ROOT / "deploy/check_passages.py"), str(cfg), str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.fixture
def candidate(tmp_path: Path) -> str:
    (tmp_path / "passages.sql").write_text("SELECT 1;")
    (tmp_path / "passage-vectors.ndjson").write_text("{}")
    (tmp_path / "web").mkdir()
    policy = tmp_path / "data/site"
    policy.mkdir(parents=True)
    for name in ("published-documents.yaml", "pii-screen.yaml"):
        (policy / name).write_text("{}")
    return (
        (ROOT / "web/wrangler.toml").read_text()
        + f"""
[env.production.ai]
binding = "AI"

[[env.production.d1_databases]]
binding = "PASSAGES_DB"
database_name = "watermark-passages"
database_id = "{DB}"

[[env.production.vectorize]]
binding = "PASSAGES_INDEX"
index_name = "watermark-passages"
"""
    )


def test_release_is_bound_to_contents_and_database(tmp_path: Path, candidate: str) -> None:
    result = release(tmp_path, candidate)
    assert result.returncode == 0, result.stderr
    assert len(result.stdout.strip()) == 64
    other = release(tmp_path, candidate.replace(DB, "a" + DB[1:]))
    assert other.returncode == 0 and other.stdout != result.stdout
    for path in (
        "passages.sql",
        "passage-vectors.ndjson",
        "data/site/pii-screen.yaml",
        "data/site/published-documents.yaml",
    ):
        original = (tmp_path / path).read_bytes()
        (tmp_path / path).write_bytes(original + b" ")
        changed = release(tmp_path, candidate)
        assert changed.returncode == 0 and changed.stdout != result.stdout
        (tmp_path / path).write_bytes(original)
    (tmp_path / "passage-vectors.ndjson").write_text("")
    assert release(tmp_path, candidate).returncode != 0


def test_rejects_unconfigured_and_private_database(tmp_path: Path, candidate: str) -> None:
    assert release(tmp_path, candidate.replace(DB, "<unset>")).returncode != 0
    production = tomllib.loads(candidate)["env"]["production"]
    app = next(b for b in production["d1_databases"] if b["binding"] == "APP_DB")
    shared = candidate.replace(DB, app["database_id"])
    assert "must be isolated" in release(tmp_path, shared).stderr
    for invalid in (
        candidate.replace("watermark-passages", "watermark-app"),
        candidate.replace("env.production.vectorize", "env.preview.vectorize"),
        candidate.replace("env.production.ai", "env.preview.ai"),
        candidate.replace("env.production.d1_databases", "d1_databases"),
    ):
        assert release(tmp_path, invalid).returncode != 0
