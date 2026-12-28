"""Guard the production-only private account binding and Pages environment parity."""

import tomllib
from pathlib import Path
from uuid import UUID

ROOT = Path(__file__).resolve().parents[1]


def test_private_account_binding_is_scoped_to_production() -> None:
    settings = tomllib.loads((ROOT / "web/wrangler.toml").read_text())
    production = settings["env"]["production"]
    for key in ("vars", "kv_namespaces", "r2_buckets"):
        assert production[key] == settings[key], f"Pages production {key} drift"
    (app,) = [b for b in production["d1_databases"] if b["binding"] == "APP_DB"]
    assert app["database_name"] == "watermark-app"
    assert UUID(app["database_id"]).int
    assert app["migrations_dir"] == "d1/app/migrations"
    assert not app.get("remote")
    for scope in [settings, settings["env"].get("preview", {})]:
        for binding in scope.get("d1_databases", []):
            assert binding["database_id"] != app["database_id"]
            assert binding.get("preview_database_id") != app["database_id"]
