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

import math
import os
import re
import shutil
import subprocess
import tempfile
from collections.abc import Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

from watermark import config as _config
from watermark.air.aermod.model import CONC_UNIT
from watermark.air.aermod.naaqs import ordinal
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
_EXECUTION_RE = re.compile(r"Message Summary\s*:\s*AERMOD Model Execution", re.IGNORECASE)
# One line of a message listing: `` RE W228     248       DISCAR: Default(s) Used …``.
_MESSAGE_RE = re.compile(r"^\s*([A-Z]{2})\s+(W\d{3})\s+\d+\s+(.*\S)\s*$")


def parse_message_summary(out_text: str) -> tuple[int, int] | None:
    """``(fatal_errors, warnings)`` from the ``aermod.out`` message summaries, or ``None``.

    AERMOD writes TWO summaries (``A Total of   N Fatal Error Message(s)`` / ``Warning
    Message(s)``): one after reading the deck (*Model Setup*) and one after the run (*Model
    Execution*). They are its authoritative statement of whether the run is usable; the exit
    code is not, since a run can exit 0 having reported fatal errors. A fatal error in either
    counts. A clean setup summary with no execution summary is a run that stopped part-way —
    ``None``, like no summary at all, because its completion is unconfirmed.
    """
    fatal: list[int] = []
    warnings: list[int] = []
    for m in _SUMMARY_RE.finditer(out_text):
        (fatal if m.group(2).lower() == "fatal error" else warnings).append(int(m.group(1)))
    if not fatal:
        return None
    if max(fatal) == 0 and not _EXECUTION_RE.search(out_text):
        return None
    return max(fatal), (warnings[-1] if warnings else 0)


@dataclass(frozen=True)
class MessageTally:
    """One AERMOD warning code as the run reported it: how often, and what it said first."""

    code: str  # e.g. ``W206``
    pathway: str  # the deck pathway it was raised on (``CO``, ``RE``, ``ME``, ``MX``…)
    count: int
    first: str  # the first message's text, whitespace collapsed


# One warning as AERMOD listed it: ``(pathway, code, text)``, the text with whitespace collapsed.
# The listing's third column (the deck line or the hour the message is about) is left out: it is
# where two executions of one deck with different receptor lists differ.
WarningMessage = tuple[str, str, str]


def parse_warning_messages(out_text: str) -> list[WarningMessage]:
    """Every warning in ``aermod.out``'s last message listing, one entry per message, in order.

    The listing is repeated under each summary; the last is the complete one.
    """
    start = out_text.rfind("WARNING MESSAGES")
    if start < 0:
        return []
    found: list[WarningMessage] = []
    for line in out_text[start:].splitlines()[1:]:
        m = _MESSAGE_RE.match(line)
        if m is None:
            if line.strip().startswith("***"):
                break  # the listing's closing rule
            continue
        found.append((m.group(1), m.group(2), " ".join(m.group(3).split())))
    return found


def tally_warnings(messages: list[WarningMessage]) -> list[MessageTally]:
    """``messages`` grouped by code: how often each was raised, and the first one's words."""
    found: dict[str, MessageTally] = {}
    for pathway, code, text in messages:
        seen = found.get(code)
        found[code] = (
            MessageTally(code=code, pathway=pathway, count=1, first=text)
            if seen is None
            else MessageTally(
                code=code, pathway=seen.pathway, count=seen.count + 1, first=seen.first
            )
        )
    return sorted(found.values(), key=lambda t: t.code)


def parse_warning_tally(out_text: str) -> list[MessageTally]:
    """Every warning in ``aermod.out``'s last message listing, grouped by code.

    A count alone hides what was warned about — a deck option AERMOD overrode reads the same as
    a default it filled in — so a committed run records the codes.
    """
    return tally_warnings(parse_warning_messages(out_text))


def parse_out_banner(out_text: str) -> str:
    """Pull the AERMOD version banner (e.g. ``VERSION 23132``) from ``aermod.out``."""
    for line in out_text.splitlines():
        s = line.strip()
        if "VERSION" in s and "AERMOD" in s.upper():
            return " ".join(s.split())
    return ""


class PlotfileError(ValueError):
    """A plotfile that cannot be a result: a non-finite value, or labels that are not the
    statistic it is being read as."""


@dataclass(frozen=True)
class PlotfileLabels:
    """What a plotfile says about itself, in AERMOD's own words — never taken from the deck."""

    model_options: tuple[str, ...]  # its ``MODELING OPTIONS USED`` line (``FLAT``, ``ARM2``…)
    statistic: str  # its ``PLOT FILE OF …`` line, whitespace collapsed
    averages: frozenset[str]  # every value of the AVE column (``1-HR``, ``ANNUAL``)
    ranks: frozenset[str]  # every value of the RANK column; an annual file has NUM YRS there


def read_plotfile_labels(text: str) -> PlotfileLabels:
    """The options, statistic, and AVE / RANK columns a plotfile carries."""
    options: tuple[str, ...] = ()
    statistic = ""
    averages: set[str] = set()
    ranks: set[str] = set()
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("*"):
            body = line.lstrip("* ")
            if body.upper().startswith("MODELING OPTIONS USED:"):
                options = tuple(body.split(":", 1)[1].split())
            elif body.upper().startswith("PLOT FILE OF"):
                statistic = " ".join(body.split())
            continue
        parts = line.split()
        if len(parts) >= 9:
            averages.add(parts[6])
            ranks.add(parts[8])
    return PlotfileLabels(
        model_options=options,
        statistic=statistic,
        averages=frozenset(averages),
        ranks=frozenset(ranks),
    )


def plotfile_label_problems(
    labels: PlotfileLabels, *, ave_period: str, rank: int | None, daily_max: bool = False
) -> list[str]:
    """Why a plotfile is not the statistic ``ave_period`` / ``rank`` names; empty when it is.

    The file's own columns decide, so relabelling a file (in a manifest, or by renaming it)
    cannot turn an annual mean into a 1-hour value. ``rank`` is ``None`` for an annual or
    period mean, which carries no rank.
    """
    want_ave = f"{ave_period}-HR" if ave_period.isdigit() else ave_period
    problems: list[str] = []
    if labels.averages != {want_ave}:
        problems.append(
            f"its AVE column reads {sorted(labels.averages) or 'nothing'}, not {want_ave}"
        )
    if rank is not None:
        want_rank = ordinal(rank)
        if labels.ranks != {want_rank}:
            problems.append(
                f"its RANK column reads {sorted(labels.ranks) or 'nothing'}, not {want_rank}"
            )
        if daily_max != ("MAX DAILY" in labels.statistic.upper()):
            problems.append(
                f"its header reads '{labels.statistic}', which "
                + ("is not" if daily_max else "is")
                + " a daily-maximum statistic"
            )
    return problems


def parse_plotfile(text: str, *, ave_period: str, group: str = "ALL") -> list[ReceptorConc]:
    """Parse an AERMOD ``PLOTFILE`` into per-receptor concentrations.

    The plotfile is a fixed columnar text format: comment lines start with ``*``; each data
    row is ``X  Y  CONC  ZELEV  ZHILL  ZFLAG  AVE  GRP  NUM_HRS  NET_ID``. We read X, Y and
    the concentration (µg/m³) and tag them with the caller's averaging period / group (the
    AVE/GRP columns echo these; :func:`plotfile_label_problems` checks them).

    A non-finite value raises :class:`PlotfileError`. ``NaN > standard`` is ``False``, so a NaN
    that reached a comparison would read as "not over" — it must never get that far.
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
        if not (math.isfinite(x) and math.isfinite(y) and math.isfinite(conc)):
            raise PlotfileError(
                f"the {ave_period} plotfile holds a non-finite value at row {len(out) + 1} "
                f"({parts[0]}, {parts[1]}, {parts[2]})"
            )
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


@contextmanager
def met_snapshot(met_paths: dict[str, Path] | None) -> Iterator[dict[str, Path]]:
    """One private copy of each met file, held for as long as the ``with`` block runs.

    Nothing coordinates a run with ``watermark air met``, which replaces a site's met pair in
    place. Whatever has to read **one generation** of the files therefore reads this copy and
    never the originals again: every part of a split run, and the committed run's record of what
    the engine read. A snapshot taken while a replacement is half written holds those bytes, and
    the run recorded from it reads stale against the finished files, which is the true answer.
    """
    with tempfile.TemporaryDirectory() as tmp:
        held = Path(tmp)
        snapshot: dict[str, Path] = {}
        for name, src in (met_paths or {}).items():
            snapshot[name] = _scratch_path(held, name)
            shutil.copyfile(src, snapshot[name])
        yield snapshot


def execute_parts(
    inp_texts: Sequence[str],
    *,
    plotfiles: dict[str, str],
    met_files: dict[str, str] | None = None,
    met_paths: dict[str, Path] | None = None,
    timeout_s: int = 600,
    settings: Settings | None = None,
) -> list[RawRun] | None:
    """Run several decks side by side, one :func:`execute` each; ``None`` with no engine.

    AERMOD is single-threaded, so the decks of one receptor split
    (:mod:`watermark.air.aermod.split`) each take a core. Every execution has its own scratch
    directory; ``timeout_s`` applies to each. The result is in the order of ``inp_texts``.

    The met files are copied **once**, before any execution starts (:func:`met_snapshot`), and
    every part reads that copy. Each part copying the originals as it started would let a
    replacement landing between two of those copies give the parts different meteorology, and
    the merged rows would then come from two generations with nothing in them to show it.
    """
    settings = settings or get_settings()
    if aermod_bin(settings) is None:
        return None
    if not inp_texts:
        return []

    with met_snapshot(met_paths) as held:

        def one(inp_text: str) -> RawRun | None:
            return execute(
                inp_text,
                plotfiles=plotfiles,
                met_files=met_files,
                met_paths=held,
                timeout_s=timeout_s,
                settings=settings,
            )

        with ThreadPoolExecutor(max_workers=len(inp_texts)) as pool:
            raws = list(pool.map(one, inp_texts))
    done = [raw for raw in raws if raw is not None]
    return done if len(done) == len(raws) else None  # the binary vanished under a part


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
    try:
        for ave, text in raw.plotfile_texts.items():
            recs = parse_plotfile(text, ave_period=ave, group=group)
            receptors.extend(recs)
            if recs:
                max_conc[ave] = max(r.conc for r in recs)
    except PlotfileError as exc:
        # A non-finite value is no result at all: nothing of this run is screened.
        log.info("aermod.run_failed", reason=str(exc))
        return AermodResult(
            available=True,
            pollutant=pollutant,
            engine_version=version,
            fatal_errors=fatal_errors,
            warnings=warnings,
            note=f"AERMOD's output is not a usable result: {exc}",
        )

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
