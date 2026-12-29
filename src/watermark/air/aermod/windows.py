"""Residential 18-hour peak series derived from one constant-rate hourly POSTFILE.

Hour indices are zero-based from Jan 1 00:00 local standard time. Missing/calm
hours never constitute a zero observation. Peaks from gappy windows are lower
bounds, identified by the separate model quality mask.
"""

from __future__ import annotations

import re
import zlib
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
from typing import Literal

import numpy as np
from numpy.typing import NDArray
from pydantic import BaseModel, ConfigDict, Field

from watermark.air.aermod import runs
from watermark.air.aermod.engine import RawRun, parse_plotfile
from watermark.air.aermod.placement import AXIS_CASES, Placement, RowGeometry
from watermark.air.aermod.screening import ScreeningDeck
from watermark.air.model import Pollutant
from watermark.config import Settings

WIDTH = 18
SCALE = 100000
SERIES = "windows.deflate"
INDEX = "windows.json"


class WindowIndex(BaseModel):
    model_config = ConfigDict(extra="forbid")
    encoding: Literal["rle-peak-hour-v2"] = "rle-peak-hour-v2"
    year: int
    hours: int
    width: int = WIDTH
    scale: int = SCALE
    receptors: int
    starts: int
    complete: int
    calm: list[int]
    missing: list[int]
    post_sha256: str
    deck_sha256: str
    output_sha256: str
    quality_sha256: str
    series_sha256: str = Field(pattern="^[a-f0-9]{64}$")


class WindowData(BaseModel):
    model_config = ConfigDict(extra="forbid")
    index: WindowIndex
    run: runs.DispersionRun


class WindowRun(WindowData):
    halls: int


class PlacementRun(WindowData):
    case: Placement
    sources_m: list[tuple[float, float]]


class PlacementExperiment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    halls: int
    main_units: int
    hub_id: str
    north_m: float
    east_m: float
    cases: list[PlacementRun]
    row_geometry: RowGeometry | None = None
    plume_sha256: str | None = None


def window_root(settings: Settings, case: int | Placement) -> Path:
    root = settings.air_runs_dir or settings.data_dir / "scenarios"
    if isinstance(case, str):
        return root / "air-placement" / case
    return root / "air-windows" / (f"{case}-hall" if case else "uniform")


def hourly_deck(deck: ScreeningDeck) -> ScreeningDeck:
    """Keep every source and dwelling, switch from ranks to 1-hour output."""
    if not deck.discrete_only or not deck.met_stations:
        raise ValueError("Annual POSTFILE requires dwelling receptors and station metadata")
    text = re.sub(r"CO AVERTIME .*", "CO AVERTIME  1", deck.inp_text)
    text = text.replace("CO POLLUTID  NO2\n", "CO POLLUTID  NO2 H1H\n")
    text = text.split("OU STARTING")[0] + (
        "OU STARTING\nOU RECTABLE  ALLAVE  1ST\nOU PLOTFILE  1 ALL 1ST  peak.plt\n"
        "OU POSTFILE  1 ALL UNFORM hourly.bin\nOU FINISHED\n"
    )
    return replace(
        deck, inp_text=text, plotfiles={"1MAX": "peak.plt"}, ranks={"1MAX": 1}, years_averaged={}
    )


def quality_deck(deck: ScreeningDeck) -> str:
    """A one-receptor pass on the same met pair gets AERMOD's hour flags."""
    before, rest = deck.inp_text.split("RE STARTING")
    _, after = rest.split("RE FINISHED")
    x, y = deck.discrete_only[0]
    return (before + f"RE STARTING\nRE DISCCART {x} {y}\nRE FINISHED" + after).replace(
        "CO FINISHED", "CO ERRORFIL hours.log\nCO FINISHED"
    )


def hour_stamps(year: int) -> list[int]:
    """AERMOD's hourly stamps use hour ending 01..24 on the same day."""
    first = datetime(year, 1, 1)
    return [
        int((first + timedelta(days=d)).strftime("%Y%m%d")) * 100 + h
        for d in range((datetime(year + 1, 1, 1) - first).days)
        for h in range(1, 25)
    ]


def _flags(stamps: list[int], messages: str) -> tuple[list[int], list[int]]:
    hours = {stamp: i for i, stamp in enumerate(stamps)}

    def offsets(code: str) -> list[int]:
        return [
            hours[int(v)]
            for v in re.findall(rf"^MX {code} .*? (\d{{10}})\s*$", messages, re.MULTILINE)
        ]

    calm, missing = offsets("I440"), offsets("I460")
    if len(set(calm + missing)) != len(calm) + len(missing):
        raise ValueError("Duplicate weather flags")
    return calm, missing


def quality(stamps: list[int], messages: str, output: str) -> tuple[list[int], list[int]]:
    calm, missing = _flags(stamps, messages)
    for n, label in [
        (len(stamps), "Hours Were Processed"),
        (len(calm), "Calm Hours Identified"),
        (len(missing), "Missing Hours Identified"),
    ]:
        if not re.search(rf"A Total of\s+{n} {label}", output):
            raise ValueError(f"POSTFILE weather mismatch for {label}")
    return calm, missing


def read_post(path: Path, stamps: list[int], n: int, group: bytes = b"ALL") -> NDArray[np.float64]:
    """Fortran sequential record: length, YYMMDDHH, period, group, doubles, length."""
    dtype = np.dtype(
        [
            ("length", "<i4"),
            ("stamp", "<i4"),
            ("ave", "<i4"),
            ("group", "S8"),
            ("values", "<f8", (n,)),
            ("end", "<i4"),
        ]
    )
    if path.stat().st_size != len(stamps) * dtype.itemsize:
        raise ValueError("Unexpected POSTFILE length")
    records = np.memmap(path, mode="r", dtype=dtype)
    expected = np.array(stamps) % 100000000
    if not (
        np.all(records["length"] == 16 + 8 * n)
        and np.all(records["end"] == 16 + 8 * n)
        and np.array_equal(records["stamp"], expected)
        and np.all(records["ave"] == 1)
        and np.all(records["group"] == group.ljust(8))
    ):
        raise ValueError("Invalid POSTFILE framing, time, period or group")
    values: NDArray[np.float64] = records["values"]
    if not np.isfinite(values).all() or (values < 0).any():
        raise ValueError("Invalid concentration in POSTFILE")
    return values


def rolling_peaks(
    values: NDArray[np.float64], invalid: list[int]
) -> tuple[NDArray[np.uint32], int]:
    """Encode the largest available hourly concentration at PLOTFILE precision."""
    good = np.ones(len(values), dtype=bool)
    good[invalid] = False
    complete = int(np.lib.stride_tricks.sliding_window_view(good, WIDTH).all(axis=1).sum())
    if np.any(values[~good] != 0):
        raise ValueError("Unusable hours contain nonzero model results")
    peaks = np.lib.stride_tricks.sliding_window_view(values, WIDTH, axis=0).max(axis=-1)
    if peaks.max() * SCALE > np.iinfo(np.uint32).max:
        raise ValueError("Concentration exceeds series format")
    return np.rint(peaks.T * SCALE).astype("<u4"), complete


def encode(peaks: NDArray[np.uint32], values: NDArray[np.float64]) -> bytes:
    """Store exact winning hours before rounding. The first tied maximum wins."""
    starts = peaks.shape[1]
    best = values[:starts].copy()
    offsets = np.zeros(best.shape, dtype=np.uint8)
    for k in range(1, WIDTH):
        candidate = values[k : k + starts]
        offsets[candidate > best] = k
        np.maximum(candidate, best, out=best)
    if not np.array_equal(np.rint(best.T * SCALE), peaks):
        raise ValueError("Hourly peak and window series disagree")
    hours = offsets.T + np.arange(starts, dtype=np.int32)
    hours[peaks == 0] = -1
    flat = peaks.ravel()
    changes = np.r_[True, np.diff(hours.ravel()) != 0]
    changes[::starts] = True
    changes[::255] |= flat[::255] == 0
    indices = np.flatnonzero(changes)
    lengths = np.diff(np.r_[indices, len(flat)]).astype("u1")
    delays = offsets.T.ravel()[indices]
    delays[flat[indices] == 0] = 255
    # Byte planes compress the high zero bytes of scaled concentrations.
    planes = flat[indices].astype("<u4").view("u1").reshape(-1, 4).T
    return zlib.compress(lengths.tobytes() + delays.tobytes() + planes.tobytes(), level=6)


def hourly_wind(settings: Settings, record: WindowData) -> list[tuple[float, float] | None]:
    """AERMET surface wind from degrees and m/s, on the POSTFILE clock."""
    index = record.index
    source = record.run.met.surface_file
    path = runs.met_dir(settings) / source.name
    if runs.sha256_file(path) != source.sha256:
        raise ValueError("Surface weather differs from hourly run")
    invalid = set(index.calm + index.missing)
    wind: list[tuple[float, float] | None] = []
    with path.open() as stream:
        next(stream)
        for i, (stamp, line) in enumerate(zip(hour_stamps(index.year), stream, strict=True)):
            fields = line.split()
            year, month, day, _, hour = map(int, fields[:5])
            if year * 1000000 + month * 10000 + day * 100 + hour != stamp:
                raise ValueError("AERMET clock differs from POSTFILE")
            speed, bearing = map(float, fields[15:17])
            if i in invalid:
                wind.append(None)
            elif 0 < speed < 999 and 0 <= bearing <= 360:
                wind.append((bearing, speed))
            else:
                raise ValueError("Invalid wind in usable hour")
    return wind


def publish(
    settings: Settings,
    case: int | Placement,
    pol: Pollutant,
    deck: ScreeningDeck,
    work: Path,
    raw: RawRun,
    flags: str,
) -> None:
    """Validate the hourly series against the independent first-high table, then publish."""
    if (
        not deck.met_stations
        or raw.returncode != 0
        or "AERMOD Finishes Successfully" not in raw.out_text
    ):
        raise ValueError("AERMOD did not complete")
    year = deck.met_stations.year
    stamps = hour_stamps(year)
    calm, missing = quality(stamps, flags, raw.out_text)
    post = work / "hourly.bin"
    values = read_post(post, stamps, len(deck.discrete_only))
    rows = parse_plotfile(raw.plotfile_texts["1MAX"], ave_period="1MAX")
    if tuple((r.x_m, r.y_m) for r in rows) != deck.discrete_only or not np.allclose(
        values.max(axis=0), [r.conc for r in rows], rtol=0, atol=0.0000051
    ):
        raise ValueError("Hourly maxima disagree with the dwelling peak table")
    peaks, complete = rolling_peaks(values, calm + missing)
    payload = encode(peaks, values)
    met = runs.met_dir(settings)
    prov = runs.load_met_provenance(met)
    if prov is None:
        raise ValueError("Missing AERMET provenance")
    for name in [deck.surface_file, deck.profile_file]:
        if runs.sha256_file(met / name) != runs.sha256_file(work / name):
            raise ValueError("Weather changed during run")
    run, directory = runs.write_committed_run(
        deck,
        raw,
        pollutant=pol,
        surface_path=work / deck.surface_file,
        profile_path=work / deck.profile_file,
        met=prov,
        regeneration=f"WATERMARK_SITE={settings.site} uv run python scripts/air_windows.py",
        settings=settings.model_copy(update={"air_runs_dir": window_root(settings, case)}),
    )
    index = WindowIndex(
        year=year,
        hours=len(values),
        receptors=len(rows),
        starts=peaks.shape[1],
        complete=complete,
        calm=calm,
        missing=missing,
        post_sha256=runs.sha256_file(post),
        deck_sha256=run.deck.sha256,
        output_sha256=run.output_sha256,
        quality_sha256=runs.sha256_bytes(flags.encode()),
        series_sha256=runs.sha256_bytes(payload),
    )
    (directory / SERIES).write_bytes(payload)
    (directory / "quality.txt").write_text(flags)
    (directory / INDEX).write_text(index.model_dump_json(indent=2) + "\n")


def current_windows(
    settings: Settings, case: int | Placement, pol: Pollutant, deck: ScreeningDeck
) -> WindowData | None:
    root = window_root(settings, case)
    directory = runs.run_dir(pol, settings.model_copy(update={"air_runs_dir": root}))
    if not (directory / INDEX).is_file():
        return None
    resolved = runs.resolve_committed_run(hourly_deck(deck), pol, settings, layout_root=root)
    run = resolved.record
    if not run or not resolved.result.available or run.met.year is None:
        return None
    index = WindowIndex.model_validate_json((directory / INDEX).read_bytes())
    stamps = hour_stamps(run.met.year)
    calm, missing = _flags(stamps, (directory / "quality.txt").read_text())
    valid = np.ones(len(stamps), dtype=bool)
    valid[calm + missing] = False
    if (
        index.hours != len(stamps)
        or (index.calm, index.missing) != (calm, missing)
        or index.complete
        != int(np.lib.stride_tricks.sliding_window_view(valid, WIDTH).all(axis=1).sum())
        or index.deck_sha256 != run.deck.sha256
        or index.output_sha256 != run.output_sha256
        or index.receptors != len(deck.discrete_only)
        or index.year != run.met.year
        or index.width != WIDTH
        or index.scale != SCALE
        or index.starts != index.hours - WIDTH + 1
        or runs.sha256_file(directory / "quality.txt") != index.quality_sha256
        or runs.sha256_file(directory / SERIES) != index.series_sha256
    ):
        raise ValueError("Window data do not match the committed run")
    return WindowData(index=index, run=run)


class PlumeIndex(BaseModel):
    parents: dict[str, str]
    sha256: str = Field(pattern="^[a-f0-9]{64}$")


def plume_asset(
    settings: Settings, pol: Pollutant, experiment: PlacementExperiment, assets: Path | None
) -> str | None:
    """Expose replays only alongside the exact annual series used for selection."""
    root = (
        (settings.air_runs_dir or settings.data_dir / "scenarios")
        / "air-plumes"
        / settings.site
        / pol.lower()
    )
    path = root / "index.json"
    if not path.exists() or not set(AXIS_CASES).issubset(r.case for r in experiment.cases):
        return None
    index = PlumeIndex.model_validate_json(path.read_bytes())
    parents = {
        k: runs.sha256_file(window_root(settings, k) / settings.site / pol.lower() / INDEX)
        for k in AXIS_CASES
    }
    if index.parents != parents:
        return None
    payload = (root / "plumes.deflate").read_bytes()
    if runs.sha256_bytes(payload) != index.sha256:
        raise ValueError("Plume replay checksum failed")
    if assets:
        assets.mkdir(exist_ok=True, parents=True)
        (assets / (index.sha256 + ".bin")).write_bytes(payload)
    return index.sha256
