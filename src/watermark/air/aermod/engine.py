"""Run the EPA AERMOD dispersion engine, with graceful degradation.

Unlike SWMM (:mod:`watermark.hydrology.swmm.engine`), AERMOD is **not** a Python wheel:
EPA distributes it through SCRAM as a Fortran build (or source), so we locate the
executable on disk rather than ``import`` it. :func:`aermod_bin` resolves it
(``WATERMARK_AERMOD_BIN`` → the repository's own pinned build, ``.aermod/bin/aermod`` → ``aermod``
on ``PATH``), :func:`aermod_available` probes it, and :func:`run` executes it in a scratch dir.
If the binary is absent the run degrades to ``AermodResult(available=False)`` — exactly like
``SwmmResult(available=False)`` — so deck generation and output parsing stay testable without
the engine.

The bundle export never calls :func:`run`: a result computed at export time could not be
committed (CI has no engine), so the export reads **committed runs**
(:mod:`watermark.air.aermod.runs`), which ``watermark air run`` writes from :func:`execute`.

AERMOD is control-file driven: it reads ``aermod.inp`` from its working directory and
writes ``aermod.out`` plus any ``OU PLOTFILE`` outputs there. We parse the plotfiles (a
stable, columnar format) rather than the human-oriented ``aermod.out``. Provenance/pinning
of the binary itself is documented in ``docs/AERMOD.md``.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from watermark import config as _config
from watermark.air.aermod.model import CONC_UNIT
from watermark.config import Settings, get_settings
from watermark.logging import get_logger

log = get_logger(__name__)

# AERMOD's fixed control-file name (it reads ./aermod.inp from its working directory).
_CONTROL_NAME = "aermod.inp"
_OUTPUT_NAME = "aermod.out"
ENGINE_UNAVAILABLE_NOTE = "AERMOD engine unavailable (binary not located)"


@dataclass(frozen=True)
class ReceptorConc:
    """One receptor's modeled concentration for one averaging period / source group."""

    x_m: float
    y_m: float
    conc: float  # µg/m³
    ave_period: str  # the AERMOD AVE token: "1", "24", "ANNUAL", ...
    group: str  # source group id (usually "ALL")


@dataclass(frozen=True)
class AermodResult:
    """Parsed concentrations from one AERMOD run.

    Empty + ``available=False`` when the engine is missing (or the run produced no
    plotfile). ``max_conc`` maps each averaging period to its peak receptor value (µg/m³).
    """

    available: bool
    pollutant: str = ""
    unit: str = CONC_UNIT  # what the deck's SO EMISUNIT card asks for (model.EMISUNIT_*)
    receptors: tuple[ReceptorConc, ...] = ()
    max_conc: dict[str, float] = field(default_factory=dict)
    engine_version: str = ""
    note: str = ""
    # AERMOD's own verdict, from the ``aermod.out`` message summary (AQ-24) — ``None`` when the
    # run produced no summary to read.
    fatal_errors: int | None = None
    warnings: int | None = None


def aermod_bin(settings: Settings | None = None) -> Path | None:
    """Resolve the AERMOD executable, or ``None`` if it can't be found.

    Order: the ``WATERMARK_AERMOD_BIN`` setting (an explicit path) → this repository's own
    pinned build (``.aermod/bin/aermod``, installed by ``mise run aermod-build`` from the source
    pinned in ``.aermod.toml``) → ``aermod`` on ``PATH`` → nothing. The pinned build outranks
    ``PATH`` for the reason ``.yidam/bin`` does: a result is only reproducible against a stated
    engine, and whatever ``aermod`` another install left on ``PATH`` is not one. A configured
    path that doesn't exist resolves to ``None`` (and is logged), never a broken command handed
    to ``subprocess``.
    """
    settings = settings or get_settings()
    configured = settings.aermod_bin.strip()
    if configured:
        p = Path(configured)
        if p.is_file():
            return p
        log.info("aermod.bin_missing", configured=configured)
        return None
    pinned = _config.repo_aermod_dir() / "bin" / "aermod"
    if pinned.is_file():
        return pinned
    found = shutil.which("aermod")
    return Path(found) if found else None


def aermod_available(settings: Settings | None = None) -> bool:
    """True if an AERMOD executable can be located (and looks runnable)."""
    p = aermod_bin(settings)
    if p is None:
        return False
    return os.access(p, os.X_OK)


def engine_version(settings: Settings | None = None) -> str:
    """A provenance string for the located binary (its path), or ``""`` if absent.

    AERMOD has no ``--version`` flag; the version banner only appears in run output. The
    binary path is the stable provenance we can record without a run — :func:`run` upgrades
    this to the banner line when it parses ``aermod.out``.
    """
    p = aermod_bin(settings)
    return f"aermod ({p})" if p else ""


def _scratch_path(work: Path, name: str) -> Path:
    """Resolve a met-file ``name`` inside the scratch dir, rejecting any path escape.

    ``met_files`` keys become filenames in AERMOD's working directory; a name containing
    ``..`` or an absolute path would otherwise let ``work / name`` write outside the temp
    dir. Only safe, relative names are accepted.
    """
    dest = (work / name).resolve()
    if not dest.is_relative_to(work.resolve()):
        raise ValueError(f"unsafe met-file name escapes the scratch dir: {name!r}")
    return dest


_SUMMARY_RE = re.compile(r"A Total of\s+(\d+)\s+(Fatal Error|Warning) Message", re.IGNORECASE)


def parse_message_summary(out_text: str) -> tuple[int, int] | None:
    """``(fatal_errors, warnings)`` from the ``aermod.out`` message summary, or ``None``.

    AERMOD closes ``aermod.out`` with a *Message Summary* (``A Total of   N Fatal Error
    Message(s)`` / ``Warning Message(s)``) — its authoritative statement of whether the run is
    usable. The process exit code is not: a run can exit 0 having reported fatal errors.
    """
    counts: dict[str, int] = {}
    for m in _SUMMARY_RE.finditer(out_text):
        counts.setdefault(m.group(2).lower(), int(m.group(1)))
    if "fatal error" not in counts:
        return None
    return counts["fatal error"], counts.get("warning", 0)


def parse_out_banner(out_text: str) -> str:
    """Pull the AERMOD version banner (e.g. ``VERSION 23132``) from ``aermod.out``."""
    for line in out_text.splitlines():
        s = line.strip()
        if "VERSION" in s and "AERMOD" in s.upper():
            return " ".join(s.split())
    return ""


def parse_plotfile(text: str, *, ave_period: str, group: str = "ALL") -> list[ReceptorConc]:
    """Parse an AERMOD ``PLOTFILE`` into per-receptor concentrations.

    The plotfile is a fixed columnar text format: comment lines start with ``*``; each data
    row is ``X  Y  CONC  ZELEV  ZHILL  ZFLAG  AVE  GRP  NUM_HRS  NET_ID``. We read X, Y and
    the concentration (µg/m³) and tag them with the caller's averaging period / group (the
    AVE/GRP columns echo these but the filename is what selected the period).
    """
    out: list[ReceptorConc] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("*"):
            continue
        parts = line.split()
        if len(parts) < 3:
            continue
        try:
            x, y, conc = float(parts[0]), float(parts[1]), float(parts[2])
        except ValueError:
            continue  # a header row that slipped the '*' convention — skip it
        out.append(ReceptorConc(x_m=x, y_m=y, conc=conc, ave_period=ave_period, group=group))
    return out


@dataclass(frozen=True)
class RawRun:
    """What one AERMOD execution left behind, unparsed — the bytes a committed run is cut from.

    ``plotfile_texts`` holds only the plotfiles the run actually wrote. ``timed_out`` runs carry
    no output at all.
    """

    binary: Path
    returncode: int | None
    out_text: str = ""
    stderr: str = ""
    plotfile_texts: dict[str, str] = field(default_factory=dict)
    timed_out: bool = False


def execute(
    inp_text: str,
    *,
    plotfiles: dict[str, str],
    met_files: dict[str, str] | None = None,
    met_paths: dict[str, Path] | None = None,
    timeout_s: int = 600,
    settings: Settings | None = None,
) -> RawRun | None:
    """Run an AERMOD deck in a scratch dir and return its raw outputs, or ``None`` with no engine.

    ``met_files`` maps a filename (as named in the deck's ``ME`` pathway) to text contents;
    ``met_paths`` maps one to a file on disk, copied byte-for-byte (a real AERMET pair is
    megabytes, and its bytes are what a committed run records the hash of).
    """
    settings = settings or get_settings()
    binary = aermod_bin(settings)
    if binary is None:
        return None
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / _CONTROL_NAME).write_text(inp_text, encoding="utf-8")
        for name, content in (met_files or {}).items():
            _scratch_path(work, name).write_text(content, encoding="utf-8")
        for name, src in (met_paths or {}).items():
            shutil.copyfile(src, _scratch_path(work, name))
        try:
            proc = subprocess.run(
                [str(binary)],
                cwd=work,
                capture_output=True,
                timeout=timeout_s,
                text=True,
            )
        except subprocess.TimeoutExpired:
            log.info("aermod.run_failed", timeout_s=timeout_s)
            return RawRun(binary=binary, returncode=None, timed_out=True)
        out_text = (
            (work / _OUTPUT_NAME).read_text(encoding="utf-8", errors="replace")
            if (work / _OUTPUT_NAME).is_file()
            else proc.stdout
        )
        texts = {
            ave: (work / fname).read_text(encoding="utf-8", errors="replace")
            for ave, fname in plotfiles.items()
            if (work / fname).is_file()
        }
    return RawRun(
        binary=binary,
        returncode=proc.returncode,
        out_text=out_text,
        stderr=proc.stderr,
        plotfile_texts=texts,
    )


def result_from_raw(
    raw: RawRun,
    *,
    pollutant: str = "",
    group: str = "ALL",
    timeout_s: int = 600,
    settings: Settings | None = None,
) -> AermodResult:
    """Read one execution's outputs into an :class:`AermodResult` (AERMOD's verdict first)."""
    if raw.timed_out:
        return AermodResult(
            available=True,
            pollutant=pollutant,
            engine_version=engine_version(settings),
            note=f"AERMOD timed out after {timeout_s}s",
        )
    version = parse_out_banner(raw.out_text) or engine_version(settings)
    if raw.returncode != 0:
        log.info("aermod.run_failed", returncode=raw.returncode)
        return AermodResult(
            available=True,
            pollutant=pollutant,
            engine_version=version,
            note=f"AERMOD exited {raw.returncode}: {raw.stderr.strip()[:200]}",
        )

    # Trust AERMOD's message summary, not the exit code (AQ-24): a fatal error or a missing
    # summary means the plotfiles (if any) are not a usable result.
    summary = parse_message_summary(raw.out_text)
    if summary is None or summary[0] > 0:
        fatal = summary[0] if summary else None
        log.info("aermod.run_failed", fatal_errors=fatal, summary=summary is not None)
        return AermodResult(
            available=True,
            pollutant=pollutant,
            engine_version=version,
            fatal_errors=fatal,
            warnings=summary[1] if summary else None,
            note=(
                f"AERMOD reported {fatal} fatal error(s) — see aermod.out"
                if summary
                else "AERMOD wrote no message summary — the run's completion is unconfirmed"
            ),
        )
    fatal_errors, warnings = summary

    receptors: list[ReceptorConc] = []
    max_conc: dict[str, float] = {}
    for ave, text in raw.plotfile_texts.items():
        recs = parse_plotfile(text, ave_period=ave, group=group)
        receptors.extend(recs)
        if recs:
            max_conc[ave] = max(r.conc for r in recs)

    return AermodResult(
        available=True,
        pollutant=pollutant,
        receptors=tuple(receptors),
        max_conc=max_conc,
        engine_version=version,
        fatal_errors=fatal_errors,
        warnings=warnings,
        note="; ".join(
            n
            for n in (
                "" if receptors else "run completed but produced no plotfile receptors",
                f"AERMOD reported {warnings} warning(s) — see aermod.out" if warnings else "",
            )
            if n
        ),
    )


def run(
    inp_text: str,
    *,
    met_files: dict[str, str],
    plotfiles: dict[str, str],
    pollutant: str = "",
    group: str = "ALL",
    timeout_s: int = 600,
    settings: Settings | None = None,
) -> AermodResult:
    """Run an AERMOD deck in a scratch dir and parse its plotfiles.

    ``met_files`` maps a filename (as named in the deck's ``ME`` pathway) to its text
    contents (the canned AERMET surface/profile files); ``plotfiles`` maps each averaging-
    period token to the ``OU PLOTFILE`` filename the deck declared. Returns
    ``AermodResult(available=False)`` if the engine can't be located.
    """
    settings = settings or get_settings()
    raw = execute(
        inp_text,
        met_files=met_files,
        plotfiles=plotfiles,
        timeout_s=timeout_s,
        settings=settings,
    )
    if raw is None:
        return AermodResult(available=False, note=ENGINE_UNAVAILABLE_NOTE)
    return result_from_raw(
        raw, pollutant=pollutant, group=group, timeout_s=timeout_s, settings=settings
    )
