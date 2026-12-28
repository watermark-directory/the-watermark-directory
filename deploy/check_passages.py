"""Print the fingerprint of a staged passage release for the Pages deployment gate."""

import hashlib
import sys
import tomllib
from pathlib import Path
from uuid import UUID


def fingerprint(config: Path, artifacts: Path) -> str:
    settings = tomllib.loads(config.read_text())
    bindings = settings["env"]["production"]
    if bindings.get("ai", {}).get("binding") != "AI":
        raise ValueError("Require the production Workers AI binding")
    databases = bindings["d1_databases"]
    (app,) = [db for db in databases if db["binding"] == "APP_DB"]
    if app["database_name"] != "watermark-app":
        raise ValueError("Unexpected account database")
    (search,) = [db for db in databases if db["binding"] == "PASSAGES_DB"]
    (index,) = [v for v in bindings["vectorize"] if v["binding"] == "PASSAGES_INDEX"]
    identifier = UUID(search["database_id"])
    name = search["database_name"]
    if not identifier.int or name != "watermark-passages" or index["index_name"] != name:
        raise ValueError("Expected a matching Watermark passage database and vector index")
    for db in databases:
        if db is not search and (
            UUID(db["database_id"]) == identifier or db["database_name"] == name
        ):
            raise ValueError("The passage database must be isolated")
    digest = hashlib.sha256(f"{identifier}/{name}".encode())
    policy = config.resolve().parents[1] / "data/site"
    for path in (
        artifacts / "passages.sql",
        artifacts / "passage-vectors.ndjson",
        policy / "published-documents.yaml",
        policy / "pii-screen.yaml",
    ):
        if not path.stat().st_size:
            raise ValueError(f"Empty artifact: {path}")
        with path.open("rb") as stream:
            digest.update(hashlib.file_digest(stream, "sha256").digest())
    return digest.hexdigest()


if __name__ == "__main__":
    print(fingerprint(Path(sys.argv[1]), Path(sys.argv[2])))
