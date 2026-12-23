"""Check the pinned AERMOD build against EPA's published test cases (``mise run aermod-validate``).

EPA distributes AERMOD as source plus a Windows executable built with Intel Fortran, and a
test-case archive holding the inputs and the outputs *that* executable produced. This repository
builds the same source with gfortran on another architecture, so "is it the same model" is a
question with a measurable answer: run EPA's inputs through ``.aermod/bin/aermod`` and compare
every ``PLOTFILE`` it writes, receptor by receptor, with the one EPA shipped.

The comparison is on the concentration column, as a relative difference, because two compilers
agree to rounding rather than to the byte. The result is written into ``.aermod/build.json``
under ``aermod.validation``; a committed AERMOD run copies that block into its manifest, so a
published concentration says how closely its engine reproduces EPA's.

The archive is ~490 MB and is fetched only here, to ``.aermod/testcases/`` (git-ignored), pinned
by ``[aermod_test_cases]`` in ``.aermod.toml`` like the source zips. Stdlib only.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import shutil
import subprocess
import sys
import tomllib
import urllib.request
import zipfile
from pathlib import Path

from aermod_build import HOME, PIN, BuildError, sha256_file

CASES = HOME / "testcases"


def fetch(spec: dict[str, object]) -> Path:
    url, want = str(spec["url"]), str(spec.get("sha256", "")).strip()
    dest = CASES / Path(url).name
    dest.parent.mkdir(parents=True, exist_ok=True)
    # A download that stopped part-way must not be mistaken for the archive on the next run: it
    # is written beside the destination and renamed only once complete, and a file whose size is
    # not the pinned one (left by an older version of this script) is fetched again.
    want_bytes = int(str(spec.get("bytes", 0) or 0))
    if dest.is_file() and want_bytes and dest.stat().st_size != want_bytes:
        print(f"{dest.name} is {dest.stat().st_size} bytes, pin {want_bytes}: fetching again")
        dest.unlink()
    if not dest.is_file():  # ~490 MB: a complete file is never re-fetched to re-check a hash
        print(f"fetching {url}")
        part = dest.with_name(dest.name + ".part")
        request = urllib.request.Request(url, headers={"User-Agent": "aermod-build"})
        with urllib.request.urlopen(request, timeout=600) as resp, part.open("wb") as out:
            shutil.copyfileobj(resp, out)
        part.replace(dest)
    got = sha256_file(dest)
    if not want:
        raise BuildError(
            f"{PIN.name} [aermod_test_cases] records no sha256 yet. {dest.name}: "
            f'{dest.stat().st_size} bytes, sha256 {got}. Record `sha256 = "{got}"` and re-run.'
        )
    if got != want:
        raise BuildError(f"{dest.name} is not the pinned archive: sha256 {got}, pin {want}")
    return dest


def unpack(archive: Path, suite: str) -> Path:
    """Extract one suite's inputs, meteorology and reference plotfiles (not its 9 GB of postfiles)."""
    root = CASES / suite
    if root.exists():
        shutil.rmtree(root)
    keep = (f"{suite}/inputs/", f"{suite}/meteorology/", f"{suite}/plotfiles/")
    with zipfile.ZipFile(archive) as zf:
        members = [m for m in zf.namelist() if m.startswith(keep) and not m.endswith("/")]
        if not members:
            raise BuildError(f"{archive.name} holds no suite named {suite}")
        resolved = CASES.resolve()
        for m in members:
            if not (CASES / m).resolve().is_relative_to(resolved):
                raise BuildError(f"archive member escapes the test dir: {m}")
        zf.extractall(CASES, members)
    (root / "plotfiles").rename(root / "plotfiles_epa")
    for name in ("plotfiles", "postfiles", "Outputs"):
        (root / name).mkdir()
    return root


def run_case(binary: Path, inputs: Path, case: Path, timeout_s: int) -> tuple[str, str]:
    out = inputs.parent / "Outputs" / f"{case.stem}.out"
    try:
        proc = subprocess.run(
            [str(binary), case.name, str(out)],
            cwd=inputs,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout_s,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return case.name, f"timed out after {timeout_s} s"
    return case.name, "" if proc.returncode == 0 else f"exit {proc.returncode}"


def concentrations(path: Path) -> list[tuple[str, str, float]]:
    """``(x, y, conc)`` rows of an AERMOD ``PLOTFILE`` (``*`` lines are its header)."""
    rows: list[tuple[str, str, float]] = []
    for line in path.read_text(encoding="latin-1").splitlines():
        if not line.strip() or line.lstrip().startswith("*"):
            continue
        x, y, conc = line.split()[:3]
        rows.append((x, y, float(conc)))
    return rows


def compare(root: Path) -> dict[str, object]:
    ours_dir, epa_dir = root / "plotfiles", root / "plotfiles_epa"
    epa = {p.name.upper(): p for p in epa_dir.iterdir() if p.is_file()}
    ours = {p.name.upper(): p for p in ours_dir.iterdir() if p.is_file()}
    values = identical = files_identical = 0
    worst, worst_at = 0.0, ""
    mismatched: list[str] = []
    for name, ref in sorted(epa.items()):
        if name not in ours:
            mismatched.append(f"{name}: not produced")
            continue
        a, b = concentrations(ours[name]), concentrations(ref)
        if [(x, y) for x, y, _ in a] != [(x, y) for x, y, _ in b]:
            mismatched.append(f"{name}: receptor rows differ")
            continue
        same = True
        for (x, y, ca), (_, _, cb) in zip(a, b, strict=True):
            values += 1
            if ca == cb:
                identical += 1
                continue
            same = False
            rel = abs(ca - cb) / max(abs(cb), 1e-30)
            if rel > worst:
                worst, worst_at = rel, f"{name} ({x}, {y}): {ca:g} vs EPA {cb:g}"
        files_identical += same
    return {
        "plotfiles_epa": len(epa),
        "plotfiles_compared": len(epa) - len(mismatched),
        "plotfiles_identical": files_identical,
        "values_compared": values,
        "values_identical": identical,
        "max_relative_difference": worst,
        "max_relative_difference_at": worst_at,
        "not_comparable": mismatched,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--jobs", type=int, default=8)
    parser.add_argument("--timeout", type=int, default=7200, help="Seconds per test case.")
    args = parser.parse_args(argv)
    try:
        with PIN.open("rb") as fh:
            pin = tomllib.load(fh)
        spec = pin.get("aermod_test_cases")
        if not isinstance(spec, dict):
            raise BuildError(f"{PIN.name} has no [aermod_test_cases]")
        binary = HOME / "bin" / "aermod"
        record_path = HOME / "build.json"
        if not binary.is_file() or not record_path.is_file():
            raise BuildError("no pinned AERMOD build — run `mise run aermod-build` first")
        archive = fetch(spec)
        root = unpack(archive, str(spec["suite"]))
        cases = sorted((root / "inputs").glob("*.inp"))
        print(f"running {len(cases)} test cases, {args.jobs} at a time")
        failed: dict[str, str] = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
            futures = [
                pool.submit(run_case, binary, root / "inputs", c, args.timeout) for c in cases
            ]
            for future in concurrent.futures.as_completed(futures):
                name, problem = future.result()
                if problem:
                    failed[name] = problem
                print(f"  {name}: {problem or 'ran'}")
        shutil.rmtree(root / "postfiles")  # gigabytes nobody compares
        result = compare(root)
        result.update(
            archive_url=str(spec["url"]),
            archive_sha256=sha256_file(archive),
            suite=str(spec["suite"]),
            cases_run=len(cases),
            cases_failed=failed,
        )
        record = json.loads(record_path.read_text(encoding="utf-8"))
        result["binary_sha256"] = record["aermod"]["binary_sha256"]
        (HOME / "validation.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        record["aermod"]["validation"] = (
            f"EPA test cases ({spec['suite']}, archive sha256 {result['archive_sha256'][:12]}): "
            f"{result['plotfiles_compared']} of {result['plotfiles_epa']} plotfiles compared, "
            f"{result['values_identical']} of {result['values_compared']} receptor values "
            f"identical to EPA's as printed, largest relative difference "
            f"{result['max_relative_difference']:.2e}; {len(failed)} of {len(cases)} cases "
            "did not complete"
        )
        record_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result, indent=2))
    except BuildError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
