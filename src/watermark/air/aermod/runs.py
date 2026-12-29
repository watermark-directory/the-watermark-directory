"""Committed AERMOD runs — the only dispersion result a published bundle can carry.

``watermark export`` used to compute the ``air-dispersion`` feeds by calling the engine. The
engine is an operator-built Fortran binary that CI and the exporting machines do not have, and
every bundle is exported fresh on those machines, so a result computed at export time could
never be published: every row in the network read ``available: false``. A result has to be an **artifact** instead — written once on a machine that
has the engine, committed, and read by every export after it (the pattern of the Tier-0
``data/scenarios/*.scenario.yaml``).

One run is one directory, ``data/scenarios/air-dispersion/<site>/<pollutant>/``:

* ``run.yaml`` — the manifest (:class:`CommittedRun`): the version banner AERMOD printed, the
  hash of the binary and what it was built from, the hash of the deck it ran, the met pair's
  identity (stations, year, hashes, the AERMET version in the ``.sfc`` header, and how the
  surface characteristics were chosen), AERMOD's own message summary, and the date.
* ``aermod.inp`` — the deck it ran, verbatim.
* ``<ave>.plt`` — AERMOD's own ``PLOTFILE`` per averaging period, verbatim. The export parses
  these with the same :func:`watermark.air.aermod.engine.parse_plotfile` a live run uses, so a
  committed run and a live one cannot be read differently.

A run may be made as **several executions**, each over a subset of the deck's receptors
(:mod:`watermark.air.aermod.split`). The artifact is the same three things: the unsplit deck and
one plotfile per period, whose data rows are the parts' own rows in the unsplit order. The
manifest's ``parts`` says how it was made, and is empty for one execution.

**A run never outlives its inputs.** The export rebuilds the deck from the current permit, fleet,
profile, parcels, station record and NAAQS forms and compares its hash with the manifest's. A
mismatch makes the run **stale**: the row keeps the run's provenance and says why, but publishes
no concentration (``available: false``, no screens), and the study's air chapter falls back to
``partial`` on its own. Nothing is refused — an upstream correction must not need an engine to
land — but nothing computed from superseded inputs is ever shown as current.

The published configuration is fixed in one place (:func:`published_deck`): the writer and both
feeds build the same deck, so "current" means the same thing to all three.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import lzma
import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

import yaml
from pydantic import BaseModel, ConfigDict, Field

from watermark import config as _config
from watermark.air.aermod.engine import (
    AermodResult,
    MessageTally,
    PlotfileError,
    PlotfileLabels,
    RawRun,
    parse_message_summary,
    parse_out_banner,
    parse_plotfile,
    parse_warning_messages,
    plotfile_label_problems,
    read_plotfile_labels,
    tally_warnings,
)
from watermark.air.aermod.naaqs import naaqs_for, naaqs_periods
from watermark.air.aermod.screening import ScreeningDeck, build_screening_run
from watermark.air.aermod.split import (
    SplitError,
    SplitRun,
    merge_plotfiles,
    merge_warning_messages,
    plan_split,
)
from watermark.air.model import FactorBasis, LoadRegime, Pollutant
from watermark.config import Settings, get_settings
from watermark.logging import get_logger
from watermark.yamlio import safe_load

log = get_logger(__name__)

RUNS_RELDIR = Path("scenarios") / "air-dispersion"
MET_RELDIR = Path("reference") / "air"
MANIFEST_NAME = "run.yaml"
DECK_NAME = "aermod.inp"
MET_MANIFEST_NAME = "met.yaml"

# The published screening configuration: ±2.5 km at 100 m (51 x 51), the permit load-point rate,
# ARM2. Both feeds and the run writer read it from here.
PUBLISHED_GRID_HALF_EXTENT_M = 2500.0
PUBLISHED_GRID_SPACING_M = 100.0
# The pollutants the bundle publishes a run for: NOx (1-hr + annual NO2 NAAQS) and CO (1-hr + 8-hr),
# the two the permits cap.
PUBLISHED_POLLUTANTS: tuple[Pollutant, ...] = ("NOx", "CO")
PUBLISHED_BASIS: FactorBasis = "permit"
PUBLISHED_LOAD_REGIME: LoadRegime = "load"

NO_RUN_NOTE = (
    "No AERMOD run is committed for this site and pollutant, so no concentration is modeled. "
    "The deck and the NAAQS basis are on the record."
)


class RunRefusedError(ValueError):
    """An execution that cannot stand as a committed run — nothing was written."""


class FileIdentity(BaseModel):
    """A file named by its content: what was read or written, never where it sat."""

    model_config = ConfigDict(extra="forbid")

    name: str
    sha256: str
    bytes: int


class PlotfileIdentity(FileIdentity):
    averaging_period: str  # the AERMOD AVE token the deck asked this plotfile for
    receptors: int  # data rows AERMOD wrote
    # The file's own ``PLOT FILE OF …`` header line — AERMOD's statement of the statistic. A
    # record for the reader; what is CHECKED is the file itself, never this copy.
    statistic: str = ""


class WarningTally(BaseModel):
    """One AERMOD warning code as the run reported it (``aermod.out`` is not committed)."""

    model_config = ConfigDict(extra="forbid")

    code: str
    pathway: str
    count: int
    first: str  # the first message of that code, as AERMOD printed it


class RunPart(BaseModel):
    """One execution of a run that was made as several, each over a subset of the receptors.

    None of a part's own files is committed. What is kept is enough to say which execution it
    was: the deck it ran (re-derivable from the committed deck by
    :func:`watermark.air.aermod.split.plan_split`, which is how staleness checks it) and the
    hashes of what it wrote.
    """

    model_config = ConfigDict(extra="forbid")

    receptors: int  # the receptors this part's deck holds, and the rows of each of its plotfiles
    deck_sha256: str  # the part's own aermod.inp: the committed deck with a narrower RE pathway
    output_sha256: str  # the part's own aermod.out
    warnings: int  # the part's own message-summary count
    # The plotfiles this part wrote, by averaging period: sha256 of each, as AERMOD left it.
    plotfiles: dict[str, str] = Field(default_factory=dict)


class SurfaceCharacteristics(BaseModel):
    """How AERMET's METPREP was given albedo, Bowen ratio and surface roughness.

    A modelling choice with evidentiary weight, so it is stated by whoever made the met and
    carried verbatim: ``method`` names the tool or table, ``standing`` is the evidence tag the
    choice earns (``[derived]`` / ``[reference]`` / ``[inference]``), ``citation`` is where the
    values can be read.
    """

    model_config = ConfigDict(extra="forbid")

    method: str
    standing: str
    citation: str
    detail: str = ""


class MetProvenance(BaseModel):
    """``met.yaml`` — what the modeller records beside an AERMET ``.sfc`` / ``.pfl`` pair.

    A run is refused without it: a concentration computed from meteorology nobody can describe
    is not a result this repository can publish.
    """

    model_config = ConfigDict(extra="forbid")

    surface_characteristics: SurfaceCharacteristics
    aermet_version: str = ""  # overrides the ``.sfc`` header's stamp only when that is unreadable
    aermet_source: str = ""  # what the AERMET binary was built from (the pinned source)
    inputs: list[FileIdentity] = Field(default_factory=list)  # raw surface / upper-air files
    notes: list[str] = Field(default_factory=list)


class RunMet(BaseModel):
    """The meteorology one run read, by identity."""

    model_config = ConfigDict(extra="forbid")

    year: int | None  # the deck's ME SURFDATA year (the station record's)
    surface_wban: str
    upperair_wmo: str
    surface_file: FileIdentity  # AERMET's .sfc
    profile_file: FileIdentity  # AERMET's .pfl
    sfc_header: str  # the .sfc file's first line, verbatim (stations, version, options)
    aermet_version: str
    aermet_source: str = ""
    surface_characteristics: SurfaceCharacteristics
    inputs: list[FileIdentity] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class EngineIdentity(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: str  # the banner line AERMOD printed in aermod.out
    binary_sha256: str
    # What the binary was built from, when it is this repository's pinned build
    # (``.aermod/build.json``, written by ``mise run aermod-build``); empty for any other binary.
    build: dict[str, str] = Field(default_factory=dict)


class CommittedRun(BaseModel):
    """``run.yaml`` — one AERMOD run for one site and pollutant, self-describing."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1] = 1
    site: str
    pollutant: str
    factors_basis: FactorBasis
    load_regime: LoadRegime | Literal["hourly"]
    no2_conversion: str | None = None
    # Both read from AERMOD's own ``MODELING OPTIONS USED`` line, never from the deck: a deck
    # can ask for an option the engine overrides (FLAT under DFAULT, W206).
    terrain: str = "FLAT"
    model_options: list[str] = Field(default_factory=list)
    run_date: dt.date
    engine: EngineIdentity
    deck: FileIdentity  # the committed aermod.inp; its sha256 is what staleness is judged by
    met: RunMet
    plotfiles: list[PlotfileIdentity]
    fatal_errors: int
    # AERMOD's message-summary count. For a run made in parts, the count one execution of the
    # whole deck reports, worked out from the parts' listings: a message every part repeats is
    # counted once per occurrence in the part that has most of it, and an RE-pathway message
    # (about one receptor line, which one part holds) is summed. Each part's own count is in
    # ``parts``.
    warnings: int
    warning_tally: list[WarningTally] = Field(default_factory=list)  # ``warnings``, by code
    # aermod.out, which is not committed (megabytes of receptor tables). For a run made in
    # parts: the parts' aermod.out texts concatenated in part order.
    output_sha256: str
    # How the run was executed: empty for one execution of the deck. Otherwise one entry per
    # execution, in part order, each over a subset of the deck's receptors; the committed
    # plotfiles then hold the parts' own data rows in the unsplit deck's order, under part 1's
    # header with the receptor total restated — the one number no single execution printed.
    parts: list[RunPart] = Field(default_factory=list)
    # True ONLY for a test fixture. Honoured from an explicit ``air_runs_dir`` override, never
    # from the repository's own data tree, and a repo test forbids committing one.
    synthetic: bool = False


class DispersionRun(CommittedRun):
    """A committed run as a feed row publishes it: the manifest plus where it stands today."""

    state: Literal["current", "stale"]
    reasons: list[str] = Field(default_factory=list)  # why it is stale; empty when current
    artifact: str  # the run directory, relative to the data dir


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _identity(path: Path, name: str | None = None) -> FileIdentity:
    return FileIdentity(name=name or path.name, sha256=sha256_file(path), bytes=path.stat().st_size)


def runs_root(settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    return settings.air_runs_dir or settings.data_dir / RUNS_RELDIR


def run_dir(pollutant: str, settings: Settings | None = None) -> Path:
    """Where the active site's committed run for ``pollutant`` lives (existing or not)."""
    settings = settings or get_settings()
    return runs_root(settings) / settings.site / pollutant.lower()


def met_dir(settings: Settings | None = None) -> Path:
    """Where the active site's AERMET output pair and its ``met.yaml`` are kept."""
    settings = settings or get_settings()
    return settings.data_dir / MET_RELDIR / settings.site / "met"


def published_deck(pollutant: Pollutant, settings: Settings | None = None) -> ScreeningDeck | None:
    """The one deck the bundle publishes results for, or ``None`` when nothing can be modeled.

    The fleet at the permit's load-point rate, every NAAQS averaging period the pollutant has,
    flat terrain, the published grid. A committed run is current only against this deck.
    """
    settings = settings or get_settings()
    periods = naaqs_periods(pollutant, settings=settings)
    if not periods:
        return None
    return build_screening_run(
        pollutant=pollutant,
        basis=PUBLISHED_BASIS,
        load_regime=PUBLISHED_LOAD_REGIME,
        averaging_periods=periods,
        grid_half_extent_m=PUBLISHED_GRID_HALF_EXTENT_M,
        grid_spacing_m=PUBLISHED_GRID_SPACING_M,
        settings=settings,
    )


def deck_sha256(deck: ScreeningDeck) -> str:
    return sha256_bytes(deck.inp_text.encode("utf-8"))


def expected_receptors(deck: ScreeningDeck) -> int | None:
    """Rows per FLAT plotfile for a discrete network or a grid with boundary points."""
    if deck.discrete_only:
        return len(deck.discrete_only)
    if deck.grid is None or deck.terrain is not None:
        return None
    return deck.grid.nx * deck.grid.ny + len(deck.fenceline)


_SFC_VERSION_RE = re.compile(r"VERSION:\s*(\S+)")
_SFC_ID_RE = re.compile(r"(UA|SF)_ID:\s*(\d+)")


def read_sfc_header(path: Path) -> tuple[str, str, dict[str, str]]:
    """``(first line, AERMET version stamp, {"UA": id, "SF": id})`` from an AERMET ``.sfc``.

    The header is AERMET's own statement of what it processed
    (``… UA_ID: 72426 SF_ID: 4850 … VERSION: 24142 …``); AERMOD checks the ids against the
    deck's ``ME`` pathway, and so does :func:`write_committed_run`.
    """
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        line = fh.readline().rstrip("\n")
    version = m.group(1) if (m := _SFC_VERSION_RE.search(line)) else ""
    ids: dict[str, str] = dict(_SFC_ID_RE.findall(line))
    return " ".join(line.split()), version, ids


def load_met_provenance(directory: Path) -> MetProvenance | None:
    path = directory / MET_MANIFEST_NAME
    if not path.is_file():
        return None
    return MetProvenance.model_validate(safe_load(path.read_text(encoding="utf-8")))


def _engine_build(binary: Path) -> dict[str, str]:
    """The pinned build's own record, when ``binary`` is that build."""
    home = _config.repo_aermod_dir()
    record = home / "build.json"
    if not record.is_file() or not binary.resolve().is_relative_to(home.resolve()):
        return {}
    try:
        data = json.loads(record.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    block = data.get("aermod") if isinstance(data, dict) else None
    return {str(k): str(v) for k, v in block.items()} if isinstance(block, dict) else {}


def deck_terrain(deck: ScreeningDeck) -> str:
    """The terrain option the deck asks AERMOD for."""
    return "FLAT" if deck.terrain is None else "ELEV"


def options_terrain(options: list[str] | tuple[str, ...]) -> str:
    """The terrain option in a ``MODELING OPTIONS USED`` line, or ``""`` when it names none."""
    found = [o for o in options if o in ("FLAT", "ELEV")]
    return found[0] if len(found) == 1 else ""


def plotfile_problems(
    text: str, *, pollutant: Pollutant, ave: str, deck: ScreeningDeck, settings: Settings
) -> tuple[PlotfileLabels, list[str]]:
    """What a plotfile says of itself, and every way that is not what ``deck`` asks ``ave`` for.

    The file's own AVE / RANK columns and header decide the statistic, and its own options line
    decides the terrain — so neither a relabelled manifest nor an option AERMOD overrode can
    publish a value under a description the engine did not produce. A non-finite concentration
    is a problem too: it must never reach a comparison with a standard.
    """
    labels = read_plotfile_labels(text)
    rank = deck.ranks.get(ave)
    duration = "1" if ave in ("1MAX", "EVENT") else ave
    std = naaqs_for(pollutant, duration, settings=settings)
    problems = plotfile_label_problems(
        labels,
        ave_period=duration,
        rank=rank,
        daily_max=bool(
            "CO POLLUTID  NO2 H1H" not in deck.inp_text
            and std is not None
            and std.daily_max
            and rank is not None
        ),
    )
    ran = options_terrain(labels.model_options)
    if ran != deck_terrain(deck):
        problems.append(
            f"AERMOD states it ran {' '.join(labels.model_options) or 'no stated options'}, "
            f"which is not the {deck_terrain(deck)} terrain the deck asks for"
        )
    try:
        parse_plotfile(text, ave_period=ave)
    except PlotfileError as exc:
        problems.append(str(exc))
    return labels, problems


def engine_pin_drift(run: CommittedRun) -> str | None:
    """How the build that made ``run`` differs from the one ``.aermod.toml`` pins today, if it does.

    Not a staleness reason: a run made by an older pinned build is still that engine's true
    result, and its manifest says which engine. But the pin is this repository's statement of
    where its results come from, so ``air run --check`` reports the difference. ``None`` when
    they agree, or when either side is unstated (an unpinned binary, a checkout with no pin).
    """
    import tomllib

    pin_file = _config.repo_aermod_pin()
    made_from = run.engine.build.get("source_sha256", "")
    if not made_from or not pin_file.is_file():
        return None
    pin = tomllib.loads(pin_file.read_text(encoding="utf-8")).get("aermod", {})
    pinned = str(pin.get("sha256", ""))
    if not pinned or pinned == made_from:
        return None
    return (
        f"made by AERMOD {run.engine.build.get('version', '?')} (source sha256 "
        f"{made_from[:12]}); .aermod.toml now pins {pin.get('version', '?')} ({pinned[:12]})"
    )


def parts_problems(
    parts: Sequence[RunPart], deck_text: str, *, periods: list[str], discrete_only: bool = False
) -> list[str]:
    """Every way ``parts`` is not the split of ``deck_text`` into that many executions.

    The part decks are not committed, so they are cut again from the committed deck and compared
    by hash: a manifest can only name executions of decks this deck generates.
    """
    n = len(parts)
    try:
        plan = plan_split(deck_text, n, discrete_only=discrete_only)
    except SplitError as exc:
        return [
            f"the manifest records a run made in {n} part(s), which is not a split of the "
            f"committed deck: {exc}"
        ]
    problems: list[str] = []
    for k, (part, inp_text, coords) in enumerate(
        zip(parts, plan.inp_texts, plan.coords, strict=True), start=1
    ):
        derived = sha256_bytes(inp_text.encode("utf-8"))
        if part.deck_sha256 != derived:
            problems.append(
                f"part {k} of {n} ran a deck (sha256 {part.deck_sha256[:12]}) that is not that "
                f"part of the committed deck's split ({derived[:12]})"
            )
        if part.receptors != len(coords):
            problems.append(
                f"part {k} of {n} records {part.receptors} receptors; that part of the committed "
                f"deck's split holds {len(coords)}"
            )
        if sorted(part.plotfiles) != periods:
            problems.append(
                f"part {k} of {n} records plotfiles for averaging periods "
                f"{sorted(part.plotfiles)}; the deck asks for {periods}"
            )
    return problems


def _same_station(header_id: str | None, deck_id: str) -> bool:
    if header_id is None or not deck_id.strip("0"):
        return True  # nothing to compare: the header did not parse, or the deck names no station
    return header_id.lstrip("0") == deck_id.lstrip("0")


@dataclass(frozen=True)
class _Executed:
    """What one execution, or the parts of a split run put back together, hands the writer."""

    binary: Path
    banner: str
    warnings: int
    tally: list[MessageTally]
    plotfile_texts: dict[str, str]
    output_sha256: str
    parts: list[RunPart]


def _clean_execution(raw: RawRun, who: str = "") -> tuple[int, str]:
    """``(warnings, banner)`` of an execution AERMOD reported clean; any other is refused."""
    if raw.timed_out:
        raise RunRefusedError(f"{who}AERMOD timed out — no result to commit")
    if raw.returncode != 0:
        raise RunRefusedError(f"{who}AERMOD exited {raw.returncode}: {raw.stderr.strip()[:200]}")
    summary = parse_message_summary(raw.out_text)
    if summary is None:
        raise RunRefusedError(
            f"{who}aermod.out carries no message summary — completion is unconfirmed"
        )
    fatal, warnings = summary
    if fatal:
        raise RunRefusedError(f"{who}AERMOD reported {fatal} fatal error(s) — see aermod.out")
    banner = parse_out_banner(raw.out_text)
    if not banner:
        raise RunRefusedError(
            f"{who}aermod.out carries no version banner — the engine is unidentified"
        )
    return warnings, banner


def _one_execution(raw: RawRun) -> _Executed:
    warnings, banner = _clean_execution(raw)
    return _Executed(
        binary=raw.binary,
        banner=banner,
        warnings=warnings,
        tally=tally_warnings(parse_warning_messages(raw.out_text)),
        plotfile_texts=dict(raw.plotfile_texts),
        output_sha256=sha256_bytes(raw.out_text.encode("utf-8")),
        parts=[],
    )


def _split_execution(deck: ScreeningDeck, split: SplitRun) -> _Executed:
    """The parts of a split run as the one result they add up to; refuse it if they do not.

    Each part passes the checks one execution passes, and is named when it does not. The merged
    plotfiles then go through the same label, receptor-count and finite-value checks as a single
    execution's, in :func:`write_committed_run`.
    """
    plan, raws = split.plan, split.parts
    n = plan.parts
    if plan.inp_text != deck.inp_text:
        raise RunRefusedError("the split was planned for another deck than the one being committed")
    if len(raws) != n:
        raise RunRefusedError(f"{len(raws)} executions for a split into {n} parts")
    checked = [_clean_execution(raw, f"part {k} of {n}: ") for k, raw in enumerate(raws, start=1)]
    if len({raw.binary for raw in raws}) != 1:
        raise RunRefusedError("the parts were not all run by the same AERMOD binary")
    merged: dict[str, str] = {}
    for ave in deck.plotfiles:
        texts: list[str] = []
        for k, raw in enumerate(raws, start=1):
            text = raw.plotfile_texts.get(ave)
            if text is None:
                raise RunRefusedError(
                    f"part {k} of {n}: AERMOD wrote no plotfile for averaging period {ave}"
                )
            texts.append(text)
        try:
            merged[ave] = merge_plotfiles(plan, texts)
        except SplitError as exc:
            raise RunRefusedError(
                f"the parts' {ave} plotfiles do not add up to one result: {exc}"
            ) from exc
    listings = [parse_warning_messages(raw.out_text) for raw in raws]
    for k, (listing, (warnings, _)) in enumerate(zip(listings, checked, strict=True), start=1):
        if len(listing) != warnings:
            raise RunRefusedError(
                f"part {k} of {n}: aermod.out lists {len(listing)} warning(s) where its summary "
                f"counts {warnings}, so the whole deck's warnings cannot be worked out from the "
                "parts — run it as one execution (--parts 1)"
            )
    messages = merge_warning_messages(listings)
    return _Executed(
        binary=raws[0].binary,
        banner=checked[0][1],
        warnings=len(messages),
        tally=tally_warnings(messages),
        plotfile_texts=merged,
        output_sha256=sha256_bytes("".join(raw.out_text for raw in raws).encode("utf-8")),
        parts=[
            RunPart(
                receptors=len(coords),
                deck_sha256=sha256_bytes(inp_text.encode("utf-8")),
                output_sha256=sha256_bytes(raw.out_text.encode("utf-8")),
                warnings=warnings,
                plotfiles={
                    ave: sha256_bytes(raw.plotfile_texts[ave].encode("utf-8"))
                    for ave in deck.plotfiles
                },
            )
            for raw, inp_text, coords, (warnings, _) in zip(
                raws, plan.inp_texts, plan.coords, checked, strict=True
            )
        ],
    )


def write_committed_run(
    deck: ScreeningDeck,
    raw: RawRun | SplitRun,
    *,
    pollutant: Pollutant,
    surface_path: Path,
    profile_path: Path,
    met: MetProvenance,
    run_date: dt.date | None = None,
    synthetic: bool = False,
    regeneration: str | None = None,
    settings: Settings | None = None,
) -> tuple[CommittedRun, Path]:
    """Cut a committed run from one execution of ``deck``, or from the parts of a split one.

    Refused (:class:`RunRefusedError`, nothing written): a non-zero exit, no message summary, a
    fatal error, a missing or short plotfile, a plotfile whose own labels are not the statistic
    or the terrain the deck asks for, a non-finite concentration, an unreadable version banner,
    or a met file whose header names other stations than the deck does.

    A :class:`~watermark.air.aermod.split.SplitRun` is held to the same list part by part, with
    the part named, and is refused as well when its parts do not add up to the deck: a part that
    wrote other rows than its receptors, or a different header from the others. What is written
    is the same artifact either way — the unsplit deck and one plotfile per period.
    """
    settings = settings or get_settings()
    done = _split_execution(deck, raw) if isinstance(raw, SplitRun) else _one_execution(raw)
    banner, warnings = done.banner, done.warnings
    want = expected_receptors(deck)
    plot_rows: dict[str, int] = {}
    plot_labels: dict[str, PlotfileLabels] = {}
    for ave in deck.plotfiles:
        text = done.plotfile_texts.get(ave)
        if text is None:
            raise RunRefusedError(f"AERMOD wrote no plotfile for averaging period {ave}")
        labels, problems = plotfile_problems(
            text, pollutant=pollutant, ave=ave, deck=deck, settings=settings
        )
        if problems:
            raise RunRefusedError(f"the {ave} plotfile is not a result: {'; '.join(problems)}")
        plot_labels[ave] = labels
        rows = len(parse_plotfile(text, ave_period=ave))
        if rows == 0 or (want is not None and rows != want):
            raise RunRefusedError(f"the {ave} plotfile holds {rows} receptors; the deck has {want}")
        plot_rows[ave] = rows
    option_sets = {labels.model_options for labels in plot_labels.values()}
    if len(option_sets) != 1:
        raise RunRefusedError(f"the plotfiles state different model options: {option_sets}")
    model_options = list(next(iter(option_sets)))

    sfc_header, sfc_version, ids = read_sfc_header(surface_path)
    stations = deck.met_stations
    wban = stations.surface.wban if stations is not None else ""
    wmo = stations.upperair.wmo if stations is not None else ""
    if not _same_station(ids.get("SF"), wban) or not _same_station(ids.get("UA"), wmo):
        raise RunRefusedError(
            f"{surface_path.name} was processed for stations {ids}, but the deck's ME pathway "
            f"names surface {wban} / upper air {wmo}"
        )
    aermet_version = sfc_version or met.aermet_version
    if not aermet_version:
        raise RunRefusedError(
            f"{surface_path.name} carries no AERMET version stamp and met.yaml states none"
        )

    out = run_dir(pollutant, settings)
    out.mkdir(parents=True, exist_ok=True)
    for stale in out.glob("*.plt"):
        stale.unlink()
    deck_bytes = deck.inp_text.encode("utf-8")
    (out / DECK_NAME).write_bytes(deck_bytes)
    plotfiles: list[PlotfileIdentity] = []
    for ave, fname in deck.plotfiles.items():
        data = done.plotfile_texts[ave].encode("utf-8")
        (out / fname).write_bytes(data)
        plotfiles.append(
            PlotfileIdentity(
                name=fname,
                sha256=sha256_bytes(data),
                bytes=len(data),
                averaging_period=ave,
                receptors=plot_rows[ave],
                statistic=plot_labels[ave].statistic,
            )
        )
    run = CommittedRun(
        site=settings.site,
        pollutant=pollutant,
        factors_basis=PUBLISHED_BASIS,
        load_regime="hourly" if "SO HOUREMIS " in deck.inp_text else PUBLISHED_LOAD_REGIME,
        no2_conversion=deck.no2_conversion,
        terrain=options_terrain(model_options),
        model_options=model_options,
        run_date=run_date or dt.datetime.now(dt.UTC).date(),
        engine=EngineIdentity(
            version=banner,
            binary_sha256=sha256_file(done.binary) if done.binary.is_file() else "",
            build=_engine_build(done.binary),
        ),
        deck=FileIdentity(name=DECK_NAME, sha256=sha256_bytes(deck_bytes), bytes=len(deck_bytes)),
        met=RunMet(
            year=stations.year if stations is not None else None,
            surface_wban=wban,
            upperair_wmo=wmo,
            surface_file=_identity(surface_path, deck.surface_file),
            profile_file=_identity(profile_path, deck.profile_file),
            sfc_header=sfc_header,
            aermet_version=aermet_version,
            aermet_source=met.aermet_source,
            surface_characteristics=met.surface_characteristics,
            inputs=met.inputs,
            notes=met.notes,
        ),
        plotfiles=plotfiles,
        fatal_errors=0,  # a fatal error in any execution was refused above
        warnings=warnings,
        warning_tally=[
            WarningTally(code=t.code, pathway=t.pathway, count=t.count, first=t.first)
            for t in done.tally
        ],
        output_sha256=done.output_sha256,
        parts=done.parts,
        synthetic=synthetic,
    )
    command = regeneration or f"watermark --site {settings.site} air run --pollutant {pollutant}"
    header = (
        f"# AERMOD run for {settings.site} {pollutant} — written by "
        f"`{command}`.\n"
        "# Regenerate; never hand-edit. The export publishes it only while aermod.inp still "
        "matches\n# the deck the current permit, fleet and profile generate.\n"
    )
    if run.parts:
        header += (
            f"# Made as {len(run.parts)} executions, each over a subset of the deck's receptors "
            "(`parts`, below).\n# The plotfiles hold the parts' own rows in the unsplit order; "
            "the receptor total in their\n# header is restated for the whole deck, and is the one "
            "number no single execution printed.\n"
        )
    (out / MANIFEST_NAME).write_text(
        header + yaml.safe_dump(run.model_dump(mode="json"), sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    log.info("aermod.run.wrote", path=str(out), site=settings.site, pollutant=pollutant)
    return run, out


def load_committed_run(
    pollutant: str, settings: Settings | None = None
) -> tuple[CommittedRun, Path] | None:
    """The active site's committed run for ``pollutant`` and its directory, or ``None``."""
    settings = settings or get_settings()
    directory = run_dir(pollutant, settings)
    manifest = directory / MANIFEST_NAME
    if not manifest.is_file():
        return None
    run = CommittedRun.model_validate(safe_load(manifest.read_text(encoding="utf-8")))
    return run, directory


def plot_bytes(path: Path) -> bytes:
    """Read a local raw result or its lossless, offline schedule input."""
    if not path.exists() and "air-schedules" in path.parts:
        packed = path.with_suffix(".plt.xz")
        if packed.is_file():
            return lzma.decompress(packed.read_bytes())
    return path.read_bytes()


def stale_reasons(
    run: CommittedRun,
    directory: Path,
    deck: ScreeningDeck,
    *,
    pollutant: str,
    settings: Settings | None = None,
) -> list[str]:
    """Every reason ``run`` cannot be published against ``deck`` today; empty means current."""
    settings = settings or get_settings()
    reasons: list[str] = []
    if run.synthetic and settings.air_runs_dir is None:
        reasons.append(
            "the run is marked synthetic — a test fixture, which cannot stand as a site's result"
        )
    if run.site != settings.site or run.pollutant != pollutant:
        reasons.append(
            f"the manifest describes {run.site} {run.pollutant}, not {settings.site} {pollutant}"
        )
    current = deck_sha256(deck)
    if run.deck.sha256 != current:
        reasons.append(
            f"the deck this run executed (sha256 {run.deck.sha256[:12]}) is no longer the deck "
            "the current permit, fleet, profile, parcels, station record and NAAQS forms "
            f"generate ({current[:12]})"
        )
    deck_file = directory / run.deck.name
    if not deck_file.is_file() or sha256_file(deck_file) != run.deck.sha256:
        reasons.append(f"the committed {run.deck.name} does not match the hash recorded for it")
    elif run.parts:
        reasons += parts_problems(
            run.parts,
            deck_file.read_text(encoding="utf-8"),
            periods=sorted(deck.plotfiles),
            discrete_only=bool(deck.discrete_only),
        )
    recorded = {p.averaging_period: p for p in run.plotfiles}
    if set(recorded) != set(deck.plotfiles):
        reasons.append(
            f"the run holds averaging periods {sorted(recorded)}; the deck asks for "
            f"{sorted(deck.plotfiles)}"
        )
    want = expected_receptors(deck)
    for ident in recorded.values():
        path = directory / ident.name
        try:
            raw = plot_bytes(path)
        except (FileNotFoundError, lzma.LZMAError):
            raw = b""
        if not raw or sha256_bytes(raw) != ident.sha256:
            reasons.append(f"plotfile {ident.name} does not match the hash recorded for it")
        elif want is not None and ident.receptors != want:
            reasons.append(
                f"plotfile {ident.name} holds {ident.receptors} receptors; the deck has {want}"
            )
        else:
            # The file answers for itself: its own columns and header, not the manifest's label.
            labels, problems = plotfile_problems(
                raw.decode("utf-8"),
                pollutant=cast("Pollutant", pollutant),
                ave=ident.averaging_period,
                deck=deck,
                settings=settings,
            )
            reasons += [f"plotfile {ident.name}: {p}" for p in problems]
            if not problems and list(labels.model_options) != run.model_options:
                reasons.append(
                    f"plotfile {ident.name} states AERMOD ran "
                    f"{' '.join(labels.model_options)}; the manifest records "
                    f"{' '.join(run.model_options) or 'no options'}"
                )
    if run.terrain != deck_terrain(deck):
        reasons.append(
            f"the manifest records {run.terrain or 'no'} terrain; the deck asks for "
            f"{deck_terrain(deck)}"
        )
    # The met pair is checked only where it is kept: a checkout without the files still reads
    # the run's identity of them, but a regenerated pair on disk supersedes the run.
    kept = met_dir(settings)
    for met_file in (run.met.surface_file, run.met.profile_file):
        path = kept / met_file.name
        if path.is_file() and sha256_file(path) != met_file.sha256:
            reasons.append(
                f"{met_file.name} under {MET_RELDIR / settings.site / 'met'} is not the file this "
                "run read (the meteorology was regenerated after the run)"
            )
    return reasons


@dataclass(frozen=True)
class ResolvedRun:
    """What the export gets for one deck: a result to screen (or none) and the run's record."""

    result: AermodResult
    record: DispersionRun | None = None


def resolve_committed_run(
    deck: ScreeningDeck,
    pollutant: Pollutant,
    settings: Settings | None = None,
    *,
    layout_root: Path | None = None,
) -> ResolvedRun:
    """The committed run for ``deck`` as an :class:`AermodResult` — never a live execution.

    No run → ``available=False`` and no record. A stale run → ``available=False`` and a record
    saying why. A current run → its plotfiles parsed exactly as a live run's are.
    """
    settings = settings or get_settings()
    # A separate sensitivity run tree changes the lookup, never the synthetic-data guard.
    lookup = (
        settings
        if layout_root is None
        else settings.model_copy(update={"air_runs_dir": layout_root})
    )
    found = load_committed_run(pollutant, lookup)
    if found is None:
        return ResolvedRun(result=AermodResult(available=False, note=NO_RUN_NOTE))
    run, directory = found
    try:
        artifact = directory.relative_to(settings.data_dir).as_posix()
    except ValueError:  # an overridden runs dir outside the data tree
        artifact = directory.relative_to(runs_root(lookup)).as_posix()
    reasons = stale_reasons(run, directory, deck, pollutant=pollutant, settings=settings)
    record = DispersionRun(
        **run.model_dump(),
        state="stale" if reasons else "current",
        reasons=reasons,
        artifact=artifact,
    )
    if reasons:
        log.warning(
            "aermod.run.stale", site=settings.site, pollutant=pollutant, reasons=len(reasons)
        )
        return ResolvedRun(
            result=AermodResult(
                available=False,
                pollutant=pollutant,
                engine_version=run.engine.version,
                note=(
                    f"The AERMOD run committed on {run.run_date.isoformat()} is STALE and is not "
                    f"published: {'; '.join(reasons)}. Re-run `watermark --site {settings.site} "
                    f"air run --pollutant {pollutant}` on a machine with the engine."
                ),
            ),
            record=record,
        )
    receptors = [
        rec
        for ident in run.plotfiles
        for rec in parse_plotfile(
            plot_bytes(directory / ident.name).decode("utf-8"),
            ave_period=ident.averaging_period,
        )
    ]
    max_conc: dict[str, float] = {}
    for rec in receptors:
        max_conc[rec.ave_period] = max(max_conc.get(rec.ave_period, rec.conc), rec.conc)
    return ResolvedRun(
        result=AermodResult(
            available=True,
            pollutant=pollutant,
            receptors=tuple(receptors),
            max_conc=max_conc,
            engine_version=run.engine.version,
            fatal_errors=run.fatal_errors,
            warnings=run.warnings,
            note=(f"AERMOD reported {run.warnings} warning(s) on this run" if run.warnings else ""),
        ),
        record=record,
    )
