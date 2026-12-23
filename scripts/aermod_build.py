"""Build the pinned EPA AERMOD toolchain from published source into ``.aermod/`` (git-ignored).

``mise run aermod-build`` runs this. It is the air model's ``yidam-build``: the pin is
``.aermod.toml``, the build lands in ``.aermod/bin/`` (never a shared location), and nothing is
vendored. EPA distributes AERMOD, AERMET, AERSURFACE and AERMINUTE as Fortran source on SCRAM,
under **unversioned** file names it overwrites at each release, so a URL alone pins nothing: each
component is pinned by the sha256 of its source zip and by the version stamp the source must
carry.

Per component, in order:

1. fetch the zip to ``.aermod/src/`` (reused when its hash already matches);
2. check its sha256 against the pin. A pin with **no** sha256 yet is a first fetch: the hash is
   printed for a person to review and record, and nothing is built. A hash that differs from a
   recorded one is EPA having replaced the file — a re-pin, to be made deliberately;
3. unpack into a fresh ``.aermod/build/<name>/`` and confirm the pinned version stamp is in the
   source;
4. compile in the order EPA's own gfortran batch file lists (or the pin's ``sources``), with the
   component's pinned flags (EPA's own, less ``-static``), and link ``.aermod/bin/<name>``;
5. record what was built in ``.aermod/build.json`` — the block a committed AERMOD run copies into
   its manifest (``watermark.air.aermod.runs``), so a published concentration names its engine.

Stdlib only, so it runs before ``uv sync``. Needs ``gfortran`` on ``PATH`` (Homebrew: ``gcc``).
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tomllib
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
PIN = REPO_ROOT / ".aermod.toml"
HOME = REPO_ROOT / ".aermod"
_FORTRAN = re.compile(r"[\w.\-]+\.(?:f90|for|f)\b", re.IGNORECASE)


class BuildError(RuntimeError):
    """The build stopped; the message says what a person has to decide or fix."""


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_pin() -> dict[str, Any]:
    if not PIN.is_file():
        raise BuildError(f"no {PIN.name} — this repo records no AERMOD toolchain pin")
    with PIN.open("rb") as fh:
        return tomllib.load(fh)


def fetch(name: str, spec: dict[str, Any]) -> Path:
    """The component's source zip under ``.aermod/src/``, downloaded unless already pinned-good."""
    url = str(spec["url"])
    want = str(spec.get("sha256", "")).strip()
    dest = HOME / "src" / f"{name}-{spec['version']}.zip"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not (dest.is_file() and want and sha256_file(dest) == want):
        print(f"[{name}] fetching {url}")
        request = urllib.request.Request(url, headers={"User-Agent": "aermod-build"})
        with urllib.request.urlopen(request, timeout=300) as resp, dest.open("wb") as out:
            shutil.copyfileobj(resp, out)
    got, size = sha256_file(dest), dest.stat().st_size
    if not want:
        raise BuildError(
            f"[{name}] {PIN.name} records no sha256 for this source yet. Fetched {dest.name}: "
            f'{size} bytes, sha256 {got}. Review it, then record `sha256 = "{got}"` under '
            f"[{name}] and re-run. Nothing was built."
        )
    if got != want:
        raise BuildError(
            f"[{name}] {url} is not the pinned source: sha256 {got} ({size} bytes), pin {want}. "
            "EPA overwrites these files at each release — re-pin deliberately (version, sha256, "
            "bytes) rather than building whatever is there."
        )
    return dest


def unpack(name: str, archive: Path) -> Path:
    """Extract into a fresh ``.aermod/build/<name>/``; refuse any member that escapes it."""
    dest = HOME / "build" / name
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    root = dest.resolve()
    with zipfile.ZipFile(archive) as zf:
        for member in zf.infolist():
            target = (dest / member.filename).resolve()
            if not target.is_relative_to(root):
                raise BuildError(
                    f"[{name}] archive member escapes the build dir: {member.filename}"
                )
        zf.extractall(dest)
    return dest


def _find(tree: Path, filename: str) -> Path | None:
    hits = [p for p in tree.rglob("*") if p.is_file() and p.name.lower() == filename.lower()]
    return sorted(hits, key=lambda p: len(p.parts))[0] if hits else None


def source_order(name: str, spec: dict[str, Any], tree: Path) -> list[Path]:
    """The Fortran files to compile, in dependency order.

    The pin's ``sources`` wins. Otherwise the order is read from EPA's own gfortran batch file
    in the zip (``batch``, a glob) — the first appearance of each ``.f``/``.f90`` name — so the
    list tracks the release instead of a copy kept here.
    """
    listed = [str(s) for s in spec.get("sources", [])]
    origin = f"{PIN.name} [{name}] sources"
    if not listed:
        pattern = str(spec.get("batch", "gfortran*.bat"))
        batches = sorted(tree.rglob(pattern), key=lambda p: (len(p.parts), p.name))
        if not batches:
            fortran = sorted(
                p.relative_to(tree).as_posix()
                for p in tree.rglob("*")
                if p.suffix.lower() in (".f", ".f90")
            )
            raise BuildError(
                f"[{name}] no batch file matching {pattern!r} in the source zip, and {PIN.name} "
                f"lists no `sources`. Fortran files present: {fortran}"
            )
        origin = batches[0].relative_to(tree).as_posix()
        seen: set[str] = set()
        for match in _FORTRAN.findall(batches[0].read_text(encoding="utf-8", errors="replace")):
            if match.lower() not in seen:
                seen.add(match.lower())
                listed.append(match)
    paths: list[Path] = []
    for item in listed:
        found = _find(tree, Path(item).name)
        if found is None:
            raise BuildError(f"[{name}] {origin} names {item}, which is not in the source zip")
        paths.append(found)
    if not paths:
        raise BuildError(f"[{name}] {origin} lists no Fortran sources")
    print(f"[{name}] {len(paths)} sources, order from {origin}")
    return paths


def check_version(name: str, spec: dict[str, Any], sources: list[Path]) -> None:
    stamp = str(spec["version"])
    if not any(stamp in p.read_text(encoding="utf-8", errors="replace") for p in sources):
        raise BuildError(
            f"[{name}] the pinned version stamp {stamp} appears nowhere in the source — the zip "
            "is not the release the pin names"
        )


def compile_and_link(name: str, flags: list[str], sources: list[Path]) -> Path:
    gfortran = shutil.which("gfortran")
    if gfortran is None:
        raise BuildError("gfortran is not on PATH (macOS: `brew install gcc`)")
    work = sources[0].parent
    objects: list[str] = []
    for src in sources:
        obj = f"{src.stem}.o"
        subprocess.run([gfortran, *flags, "-c", str(src), "-o", obj], cwd=work, check=True)
        objects.append(obj)
    out = HOME / "bin" / name
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([gfortran, *flags, "-o", str(out), *objects], cwd=work, check=True)
    out.chmod(0o755)
    return out


def compiler_version() -> str:
    proc = subprocess.run(["gfortran", "--version"], capture_output=True, text=True, check=True)
    return proc.stdout.splitlines()[0].strip()


def build(name: str, spec: dict[str, Any], flags: list[str]) -> dict[str, str]:
    archive = fetch(name, spec)
    tree = unpack(name, archive)
    sources = source_order(name, spec, tree)
    check_version(name, spec, sources)
    binary = compile_and_link(name, flags, sources)
    print(f"[{name}] built {binary.relative_to(REPO_ROOT)}")
    return {
        "version": str(spec["version"]),
        "source_url": str(spec["url"]),
        "source_sha256": sha256_file(archive),
        "source_bytes": str(archive.stat().st_size),
        "compiler": compiler_version(),
        "flags": " ".join(flags),
        "binary_sha256": sha256_file(binary),
        "built": dt.datetime.now(dt.UTC).date().isoformat(),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "components",
        nargs="*",
        help="Components to build (default: every one the pin marks `build = true`).",
    )
    args = parser.parse_args(argv)
    try:
        pin = load_pin()
        flags = [str(f) for f in pin.get("build", {}).get("flags", [])]
        # A component is a table with source to compile; `[aermod_test_cases]` (an archive
        # `aermod_validate.py` reads) has a url and nothing to build.
        known = {
            k: v for k, v in pin.items() if isinstance(v, dict) and "url" in v and "version" in v
        }
        wanted = args.components or [k for k, v in known.items() if v.get("build", False)]
        unknown = [c for c in wanted if c not in known]
        if unknown:
            raise BuildError(f"not in {PIN.name}: {unknown} (known: {sorted(known)})")
        record_path = HOME / "build.json"
        record: dict[str, Any] = (
            json.loads(record_path.read_text(encoding="utf-8")) if record_path.is_file() else {}
        )
        for name in wanted:
            spec = known[name]
            record[name] = build(name, spec, [str(f) for f in spec.get("flags", flags)])
            HOME.mkdir(parents=True, exist_ok=True)
            record_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    except BuildError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except subprocess.CalledProcessError as exc:
        print(f"ERROR: {' '.join(map(str, exc.cmd))} exited {exc.returncode}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
