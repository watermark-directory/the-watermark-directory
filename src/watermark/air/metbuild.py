"""Build a site's AERMET meteorology with the pinned EPA toolchain (``watermark air met``).

A committed AERMOD run (:mod:`watermark.air.aermod.runs`) reads a ``.sfc`` / ``.pfl`` pair. This
module is the one path that makes that pair, so that it is regenerable and every input to it is
named:

1. **Stage** the year's NOAA ISD surface observations and IGRA soundings for the stations in the
   site's ``met-stations.yaml`` (the existing connectors).
2. **AERMINUTE** folds the station's 1-minute ASOS winds into hourly averages (Appendix W
   8.4.2(a)); skipped when the site's inputs say not to use them.
3. **AERSURFACE** derives albedo, Bowen ratio and roughness from NLCD around the **met tower**.
4. **AERMET** (two stages, one runstream) writes ``<site>.sfc`` / ``<site>.pfl``.
5. The pair, each tool's control file and report, and ``met.yaml`` land in
   ``data/reference/air/<site>/met/``.

**What is a choice is read, never defaulted.** ``data/reference/air/<site>/met-inputs.yaml``
(:class:`MetInputs`) holds everything no NOAA record supplies: the tower's position, the
anemometer height, the ice-free-wind commission date, how the surface characteristics are
derived and each AERSURFACE setting under that, and the AERMET options. Each carries its
citation or its basis. Nothing here supplies one, so a site without the file cannot be built.

The binaries are this repository's own pinned build (``.aermod/bin``, ``mise run aermod-build``),
never whatever is on ``PATH``: the output is evidence only as the output of a named version.
"""

from __future__ import annotations

import datetime as dt
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

from watermark import config as _config
from watermark.air.aermod.runs import (
    MET_MANIFEST_NAME,
    FileIdentity,
    MetProvenance,
    SurfaceCharacteristics,
    met_dir,
    read_sfc_header,
    sha256_file,
)
from watermark.config import Settings
from watermark.logging import get_logger
from watermark.yamlio import safe_load

log = get_logger(__name__)

MET_INPUTS_NAME = "met-inputs.yaml"
# AERSURFACE's surface-characteristics table (its ``OU SFCCHAR``), which AERMET includes. Not
# ``aersurface.out``: AERSURFACE writes its own echo file under the control file's stem.
SFCCHAR_NAME = "aersurface-sfcchar.txt"
TOOLS = ("aerminute", "aersurface", "aermet")
_MONTHS = range(1, 13)
# AERSURFACE's own month-to-season default (User's Guide): meteorological seasons.
_SEASONS = {"SPRING": (3, 4, 5), "SUMMER": (6, 7, 8), "AUTUMN": (9, 10, 11)}
_WINTER = (12, 1, 2)


class MetBuildError(RuntimeError):
    """The meteorology was not built; the message says what is missing or what a tool reported."""


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Tower(_Strict):
    """Where the met tower stands — AERSURFACE's ``CENTERLL``. Roughness is read within 1 km of
    this point, so it has to be the instrument's position, not the airport's reference point."""

    latitude: float
    longitude: float
    datum: Literal["NAD83", "NAD27"] = "NAD83"
    citation: str


class Anemometer(_Strict):
    height_m: float
    citation: str


class IceFreeWind(_Strict):
    """When the station's sonic (ice-free wind) sensor was commissioned — AERMINUTE's
    ``IFWGROUP``. ``None`` means the station is not in the IFW group."""

    commissioned: dt.date | None
    citation: str


class SurfaceChoice(_Strict):
    """How AERMET's surface characteristics are derived, and every AERSURFACE setting under it."""

    method: Literal["aersurface-at-met-tower"]
    standing: str  # the evidence tag the method earns
    decided: str  # who chose the method, and when
    nlcd_year: int
    nlcd_archive: str  # the EPA-hosted regional archive the three rasters came out of
    roughness_radius_km: float
    sectors: int
    temporal: Literal["MONTHLY", "SEASONAL", "ANNUAL"]
    airport: bool
    airport_basis: str
    moisture: Literal["AVERAGE", "WET", "DRY"]
    moisture_basis: str
    snow: bool  # continuous winter snow cover
    snow_basis: str
    arid: bool
    arid_basis: str
    seasons_basis: str  # why the months sit in the seasons they do (AERSURFACE's default here)


class AermetChoice(_Strict):
    adj_ustar: bool
    adj_ustar_basis: str
    one_minute_winds: bool
    thresh_1min_m_s: float | None = None
    one_minute_basis: str


class MetInputs(_Strict):
    """``met-inputs.yaml`` — the modelling inputs to one site's meteorology, each with its basis."""

    site: str
    year: int
    tower: Tower
    anemometer: Anemometer
    ifw: IceFreeWind
    surface_characteristics: SurfaceChoice
    aermet: AermetChoice
    notes: list[str] = Field(default_factory=list)


class NlcdRasters(_Strict):
    land_cover: Path
    impervious: Path
    canopy: Path


class BuiltMet(_Strict):
    directory: Path
    surface_file: Path
    profile_file: Path
    hours: int
    sfc_header: str
    aermet_version: str
    one_minute_hours: int | None  # hours AERMINUTE supplied a wind for, when it ran
    warnings: dict[str, int]


def met_inputs_path(settings: Settings) -> Path:
    return met_dir(settings).parent / MET_INPUTS_NAME


def load_met_inputs(settings: Settings) -> MetInputs:
    path = met_inputs_path(settings)
    if not path.is_file():
        raise MetBuildError(
            f"no {path.relative_to(settings.data_dir)}: the site states no met tower position, "
            "anemometer height or surface-characteristics method, and none is assumed"
        )
    inputs = MetInputs.model_validate(safe_load(path.read_text(encoding="utf-8")))
    if inputs.site != settings.site:
        raise MetBuildError(f"{path.name} is for site {inputs.site!r}, not {settings.site!r}")
    return inputs


def tool(name: str) -> Path:
    """The pinned build of an EPA tool, or a refusal naming how to get it."""
    path = _config.repo_aermod_dir() / "bin" / name
    if not path.is_file():
        raise MetBuildError(
            f"no pinned build of {name} at {path} — run `mise run aermod-build` (pin: .aermod.toml)"
        )
    return path


def tool_builds() -> dict[str, dict[str, str]]:
    """What ``mise run aermod-build`` recorded for each tool this module runs."""
    path = _config.repo_aermod_dir() / "build.json"
    if not path.is_file():
        raise MetBuildError(f"no {path}: the toolchain build left no record of what it built")
    record: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    missing = [name for name in TOOLS if name not in record]
    if missing:
        raise MetBuildError(f"{path.name} records no build of {missing}")
    return {name: {k: str(v) for k, v in record[name].items()} for name in TOOLS}


def find_nlcd(directory: Path, year: int) -> NlcdRasters:
    """The land-cover, impervious and canopy GeoTIFFs for ``year`` under ``directory``.

    Matched on the words EPA's regional archives use in their file names; exactly one of each,
    because picking between two would be choosing the land cover a result rests on.
    """
    tifs = sorted(p for p in directory.rglob("*.tif") if str(year) in p.name)

    def one(kind: str, *words: str) -> Path:
        hits = [p for p in tifs if any(w in p.name.lower() for w in words)]
        if len(hits) != 1:
            raise MetBuildError(
                f"expected one NLCD {year} {kind} GeoTIFF under {directory}, found "
                f"{[p.name for p in hits] or 'none'}"
            )
        return hits[0]

    return NlcdRasters(
        land_cover=one("land cover", "land_cover", "landcover"),
        impervious=one("impervious", "impervious"),
        canopy=one("tree canopy", "canopy", "tcc"),
    )


def aerminute_control(
    one_minute_files: list[str], *, year: int, ifw: IceFreeWind, surface_file: str, stem: str
) -> str:
    """AERMINUTE's ``aerminute.inp``. The hourly ISHD file is named so AERMINUTE can compare
    its averages with the standard observations (its ``COMPFILE``); it does not alter them."""
    if ifw.commissioned is None:
        ifw_line = "IFWGROUP  N"
    else:
        d = ifw.commissioned
        ifw_line = f"IFWGROUP  Y  {d.month:02d} {d.day:02d} {d.year}"
    return "\n".join(
        [
            f"STARTEND  01 {year}  12 {year}",
            ifw_line,
            "",
            "DATAFILE STARTING",
            *one_minute_files,
            "DATAFILE FINISHED",
            "",
            "SURFDATA STARTING",
            surface_file,
            "SURFDATA FINISHED",
            "",
            "OUTFILES STARTING",
            f"HOURFILE  {stem}_hourly.dat",
            f"SUMMFILE  {stem}_summary.csv",
            f"COMPFILE  {stem}_compare.csv",
            "OUTFILES FINISHED",
            "",
        ]
    )


def aersurface_control(inputs: MetInputs, rasters: dict[str, str], *, out_name: str) -> str:
    """AERSURFACE's control file: roughness by sector within the radius of the tower (``ZORAD``),
    Bowen ratio and albedo over its fixed 10 km square, from the three NLCD rasters."""
    sc = inputs.surface_characteristics
    width = 360.0 / sc.sectors
    y = sc.nlcd_year
    winter = "WINTERWS" if sc.snow else "WINTERNS"
    seasons: list[str] = []
    if sc.temporal != "SEASONAL":  # SEASON assigns months; a SEASONAL run needs no assignment
        seasons = [
            f"   SEASON     {winter}  {' '.join(str(m) for m in _WINTER)}",
            *(
                f"   SEASON     {name}    {' '.join(str(m) for m in months)}"
                for name, months in _SEASONS.items()
            ),
        ]
    return "\n".join(
        [
            "CO STARTING",
            f"   TITLEONE   {inputs.site} met tower, {inputs.year} meteorology",
            f"   TITLETWO   NLCD {y}; generated by `watermark air met`",
            "   OPTIONS    PRIMARY  ZORAD",
            f"   CENTERLL   {inputs.tower.latitude:.6f}  {inputs.tower.longitude:.6f}"
            f"  {inputs.tower.datum}",
            f"   DATAFILE   NLCD{y}  {rasters['land_cover']}",
            f"   DATAFILE   MPRV{y}  {rasters['impervious']}",
            f"   DATAFILE   CNPY{y}  {rasters['canopy']}",
            f"   ZORADIUS   {sc.roughness_radius_km:g}",
            f"   CLIMATE    {sc.moisture}  {'SNOW' if sc.snow else 'NOSNOW'}"
            f"  {'ARID' if sc.arid else 'NONARID'}",
            f"   FREQ_SECT  {sc.temporal}  {sc.sectors}  {'AP' if sc.airport else 'NONAP'}",
            *(
                f"   SECTOR     {i + 1:>2}  {i * width:6.2f}  {(i + 1) * width:6.2f}"
                for i in range(sc.sectors)
            ),
            *seasons,
            "   RUNORNOT   RUN",
            "CO FINISHED",
            "",
            "OU STARTING",
            f"   SFCCHAR    {out_name}",
            "OU FINISHED",
            "",
        ]
    )


def surface_characteristics(inputs: MetInputs) -> SurfaceCharacteristics:
    """The statement a run built on this meteorology repeats in its caveats."""
    sc = inputs.surface_characteristics
    return SurfaceCharacteristics(
        method="AERSURFACE at the met tower (EPA AERSURFACE over NLCD "
        f"{sc.nlcd_year} land cover, impervious surface and tree canopy)",
        standing=sc.standing,
        citation=f"data/reference/air/{inputs.site}/met/{SFCCHAR_NAME} "
        f"(tower {inputs.tower.latitude:.5f}, {inputs.tower.longitude:.5f}; {sc.decided})",
        detail=(
            f"Roughness within {sc.roughness_radius_km:g} km of the tower in {sc.sectors} sectors, "
            f"{sc.temporal.lower()}; Bowen ratio and albedo over AERSURFACE's 10 km square. "
            f"Developed land read as {'airport' if sc.airport else 'non-airport'} "
            f"({sc.airport_basis}); surface moisture {sc.moisture} ({sc.moisture_basis}); "
            f"{'continuous' if sc.snow else 'no continuous'} winter snow cover ({sc.snow_basis}); "
            f"{'arid' if sc.arid else 'non-arid'} ({sc.arid_basis}). Months are assigned to "
            f"seasons as AERSURFACE defaults them ({sc.seasons_basis})."
        ),
    )


def _run(binary: Path, args: list[str], *, cwd: Path, timeout_s: int, stdin: str = "") -> str:
    try:
        proc = subprocess.run(
            [str(binary), *args],
            cwd=cwd,
            input=stdin,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout_s,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise MetBuildError(f"{binary.name} did not finish within {timeout_s} s") from exc
    if proc.returncode != 0:
        tail = "\n".join((proc.stdout + proc.stderr).splitlines()[-15:])
        raise MetBuildError(f"{binary.name} exited {proc.returncode}:\n{tail}")
    return proc.stdout + proc.stderr


def _identity(path: Path, name: str | None = None) -> FileIdentity:
    return FileIdentity(name=name or path.name, sha256=sha256_file(path), bytes=path.stat().st_size)


def _message_counts(text: str) -> dict[str, int]:
    """AERMET message file → ``{code: count}`` for warnings and errors (``W43``, ``E72``, …)."""
    counts: dict[str, int] = {}
    for line in text.splitlines():
        for token in line.split()[:4]:
            if len(token) == 3 and token[0] in "WE" and token[1:].isdigit():
                counts[token] = counts.get(token, 0) + 1
                break
    return dict(sorted(counts.items()))


def build_met(
    settings: Settings,
    *,
    work_dir: Path,
    asos_dir: Path | None,
    nlcd_dir: Path,
    timeout_s: int = 3600,
) -> BuiltMet:
    """Run AERMINUTE, AERSURFACE and AERMET for the active site and commit-ready the output.

    ``work_dir`` is scratch (git-ignored cache); every tool runs inside it on relative file
    names, so the control files that get committed name no machine. Returns what was written to
    ``data/reference/air/<site>/met/``.
    """
    from watermark.air.connectors import aermet, igra, isd
    from watermark.air.connectors.stations import igra_station
    from watermark.air.met_stations import load_met_station_record

    inputs = load_met_inputs(settings)
    record = load_met_station_record(settings)
    if record is None:
        raise MetBuildError("no met-stations.yaml for this site — run `watermark air stations`")
    if record.year != inputs.year:
        raise MetBuildError(
            f"{MET_INPUTS_NAME} is for {inputs.year}; the station record is for {record.year}"
        )
    binaries = {name: tool(name) for name in TOOLS}
    builds = tool_builds()
    site = settings.site
    work_dir.mkdir(parents=True, exist_ok=True)
    provenance_inputs: list[FileIdentity] = []

    # 1. Stage the NOAA observations.
    surface = isd.fetch_surface(year=inputs.year, settings=settings)
    upper = igra.fetch_upperair(year=inputs.year, settings=settings)
    ua_row = igra_station(upper.station_id, settings)
    zone = aermet.resolve_met_timezone(settings)

    # 2. AERMINUTE.
    asos1min: str | None = None
    one_minute_hours: int | None = None
    if inputs.aermet.one_minute_winds:
        if asos_dir is None:
            raise MetBuildError(f"{MET_INPUTS_NAME} uses 1-minute winds; pass their directory")
        minute_files = sorted(asos_dir.glob(f"*{inputs.year}[01][0-9].dat"))
        if len(minute_files) != 12:
            raise MetBuildError(
                f"expected 12 monthly 1-minute ASOS files for {inputs.year} in {asos_dir}, "
                f"found {len(minute_files)}"
            )
        for f in minute_files:
            shutil.copyfile(f, work_dir / f.name)
            provenance_inputs.append(_identity(f))
        staged_surface = work_dir / f"{surface.station_id}.ishd"
        staged_surface.write_text(surface.raw_ishd, encoding="latin-1")
        (work_dir / "aerminute.inp").write_text(
            aerminute_control(
                [f.name for f in minute_files],
                year=inputs.year,
                ifw=inputs.ifw,
                surface_file=staged_surface.name,
                stem="aerminute",
            ),
            encoding="ascii",
        )
        # AERMINUTE takes no argument: it asks for the control file's name on stdin.
        _run(binaries["aerminute"], [], cwd=work_dir, timeout_s=timeout_s, stdin="aerminute.inp\n")
        hourly = work_dir / "aerminute_hourly.dat"
        if not hourly.is_file() or hourly.stat().st_size == 0:
            raise MetBuildError("AERMINUTE wrote no hourly wind file — see aerminute.log")
        asos1min = hourly.name
        one_minute_hours = sum(1 for _ in hourly.open(encoding="latin-1")) - 1  # less header
        provenance_inputs.append(_identity(hourly))

    # 3. AERSURFACE at the tower. The rasters are symlinked under short relative names.
    rasters = find_nlcd(nlcd_dir, inputs.surface_characteristics.nlcd_year)
    links: dict[str, str] = {}
    for kind, source in rasters.model_dump().items():
        link = work_dir / f"nlcd_{inputs.surface_characteristics.nlcd_year}_{kind}.tif"
        link.unlink(missing_ok=True)
        link.symlink_to(Path(source).resolve())
        links[kind] = link.name
        provenance_inputs.append(_identity(Path(source)))
    (work_dir / "aersurface.inp").write_text(
        aersurface_control(inputs, links, out_name=SFCCHAR_NAME), encoding="ascii"
    )
    for stale in (SFCCHAR_NAME, "aersurface.out", "aersurface.log"):
        (work_dir / stale).unlink(missing_ok=True)
    _run(binaries["aersurface"], ["aersurface.inp"], cwd=work_dir, timeout_s=timeout_s)
    aersurf = work_dir / SFCCHAR_NAME
    if not aersurf.is_file() or "SITE_CHAR" not in aersurf.read_text(errors="replace"):
        raise MetBuildError("AERSURFACE wrote no SITE_CHAR table — see aersurface.log")

    # 4. AERMET, both stages.
    for stale in (f"{site}.sfc", f"{site}.pfl"):
        (work_dir / stale).unlink(missing_ok=True)
    staged = aermet.write_aermet_inputs(
        surface,
        upper,
        out_dir=work_dir,
        site_label=site,
        timezone=zone,
        upperair_elevation_m=ua_row.elevation_m if ua_row else None,
        metprep=aermet.MetPrep(
            aersurf_file=aersurf.name,
            nws_wind_height_m=inputs.anemometer.height_m,
            adj_ustar=inputs.aermet.adj_ustar,
            asos1min_file=asos1min,
            thresh_1min_m_s=inputs.aermet.thresh_1min_m_s,
            sfc_name=f"{site}.sfc",
            pfl_name=f"{site}.pfl",
        ),
    )
    provenance_inputs[:0] = [
        _identity(Path(staged.surface_path)),
        _identity(Path(staged.upperair_path)),
    ]
    _run(binaries["aermet"], ["aermet.inp"], cwd=work_dir, timeout_s=timeout_s)
    sfc, pfl = work_dir / f"{site}.sfc", work_dir / f"{site}.pfl"
    messages = (work_dir / "aermet_messages.txt").read_text(errors="replace")
    counts = _message_counts(messages)
    errors = {k: v for k, v in counts.items() if k.startswith("E")}
    if asos1min and "W56" in counts:
        # AERMET's "DO NOT PROCESS 1-MINUTE DATA": it ran, and dropped the winds it was given.
        raise MetBuildError(
            "AERMET did not process the 1-minute winds (W56) — a met file that claims them "
            f"without using them is not written; see {work_dir / 'aermet_messages.txt'}"
        )
    if errors or not sfc.is_file() or not pfl.is_file() or sfc.stat().st_size == 0:
        raise MetBuildError(
            f"AERMET wrote no usable {sfc.name}/{pfl.name} (errors: {errors or 'none listed'}) — "
            f"see {work_dir / 'aermet_report.txt'}"
        )
    header_line, version, ids = read_sfc_header(sfc)
    want = {"SF": record.surface.wban, "UA": record.upperair.wmo}
    if any(ids.get(k, "").lstrip("0") != v.lstrip("0") for k, v in want.items()):
        raise MetBuildError(
            f"AERMET's {sfc.name} names stations {ids}, not the record's {want}: {header_line}"
        )
    hours = sum(1 for _ in sfc.open(encoding="latin-1")) - 1

    # 5. Commit-ready output.
    out = met_dir(settings)
    out.mkdir(parents=True, exist_ok=True)
    keep = [
        sfc.name,
        pfl.name,
        "aermet.inp",
        "aermet_report.txt",
        "aersurface.inp",
        SFCCHAR_NAME,
        *(["aerminute.inp"] if asos1min else []),
    ]
    for name in keep:
        shutil.copyfile(work_dir / name, out / name)
    manifest = MetProvenance(
        surface_characteristics=surface_characteristics(inputs),
        aermet_version=version,
        aermet_source=(
            f"{builds['aermet']['source_url']} (sha256 {builds['aermet']['source_sha256']}), "
            f"built {builds['aermet']['built']} with {builds['aermet']['compiler']}"
        ),
        inputs=[*provenance_inputs, _identity(aersurf)],
        notes=[
            *inputs.notes,
            f"Anemometer height {inputs.anemometer.height_m:g} m ({inputs.anemometer.citation}).",
            (
                f"1-minute ASOS winds folded in by AERMINUTE {builds['aerminute']['version']} "
                f"(threshold {inputs.aermet.thresh_1min_m_s:g} m/s; "
                f"{inputs.aermet.one_minute_basis}); ice-free wind sensor "
                + (
                    f"commissioned {inputs.ifw.commissioned.isoformat()}"
                    if inputs.ifw.commissioned
                    else "not installed"
                )
                + f" ({inputs.ifw.citation})."
                if asos1min
                else f"No 1-minute ASOS winds ({inputs.aermet.one_minute_basis})."
            ),
            (
                f"Stable-boundary-layer friction velocity adjusted (METHOD STABLEBL ADJ_U*): "
                f"{inputs.aermet.adj_ustar_basis}."
                if inputs.aermet.adj_ustar
                else f"No ADJ_U* ({inputs.aermet.adj_ustar_basis})."
            ),
            "Tools: "
            + "; ".join(
                f"{name} {builds[name]['version']} (source sha256 "
                f"{builds[name]['source_sha256'][:12]}, binary sha256 "
                f"{builds[name]['binary_sha256'][:12]})"
                for name in TOOLS
            )
            + f"; {builds['aermet']['compiler']}.",
            f"AERMET messages: {counts or 'none'}.",
        ],
    )
    text = (
        f"# How {site}.sfc / {site}.pfl were made — written by `watermark --site {site} air met`.\n"
        "# Regenerate; never hand-edit. A committed AERMOD run records these files' hashes.\n"
        + yaml.safe_dump(manifest.model_dump(mode="json"), sort_keys=False, width=100)
    )
    (out / MET_MANIFEST_NAME).write_text(text, encoding="utf-8")
    log.info("air.met.built", site=site, hours=hours, dir=str(out))
    return BuiltMet(
        directory=out,
        surface_file=out / sfc.name,
        profile_file=out / pfl.name,
        hours=hours,
        sfc_header=header_line,
        aermet_version=version,
        one_minute_hours=one_minute_hours,
        warnings=counts,
    )


__all__ = [
    "MET_INPUTS_NAME",
    "BuiltMet",
    "MetBuildError",
    "MetInputs",
    "aerminute_control",
    "aersurface_control",
    "build_met",
    "find_nlcd",
    "load_met_inputs",
    "met_inputs_path",
    "surface_characteristics",
    "tool",
    "tool_builds",
]
