"""Replay both isolated layouts at the peak hours of the largest NS advantages."""

import base64
import json
import shutil
import subprocess
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from watermark.air.aermod import engine, runs, windows
from watermark.air.aermod.layouts import hall_scenarios
from watermark.air.aermod.placement import AXIS_CASES, placement_design
from watermark.air.residential import receptor_inventory, residential_deck
from watermark.config import get_settings


def maxima(idx, packed):
    valid = np.ones(idx.hours, dtype=bool)
    valid[idx.calm + idx.missing] = False
    full = np.lib.stride_tricks.sliding_window_view(valid, idx.width).all(axis=1)
    planes = np.frombuffer(zlib.decompress(packed), dtype="u1").reshape(6, -1)
    counts, delay = planes[:2]
    values = np.repeat(planes[2:].T.copy().view("<u4").ravel(), counts).reshape(
        idx.receptors, idx.starts
    )
    first = np.cumsum(counts, dtype=np.int64) - counts
    hours = np.repeat(first % idx.starts + delay, counts).reshape(values.shape)
    peaks = values[:, full].max(axis=1)
    return peaks / idx.scale, [
        np.unique(hours[i, full & (row == peaks[i])]).tolist() for i, row in enumerate(values)
    ]


def replay(deck, stamp, groups, grid, met, binary):
    x, y, n, m, step = grid
    time = f"{stamp % 100000000:08d}"
    start = " ".join(time[i : i + 2] for i in range(0, 8, 2))
    text = deck.inp_text.replace(
        "ME FINISHED", f"ME STARTEND {start} {start}\nME FINISHED"
    ).replace(
        "RE FINISHED",
        f"RE GRIDCART PLUME STA\nRE GRIDCART PLUME XYINC {x} {n} {step} {y} {m} {step}\nRE GRIDCART PLUME END\nRE FINISHED",
    )
    for i, group in enumerate(groups):
        text = text.replace("SO FINISHED", f"SO SRCGROUP R{i} {group}\nSO FINISHED").replace(
            "OU FINISHED", f"OU POSTFILE 1 R{i} UNFORM r{i}.bin\nOU FINISHED"
        )
    with TemporaryDirectory() as tmp:
        p = Path(tmp)
        for name in (deck.surface_file, deck.profile_file):
            shutil.copyfile(met / name, p / name)
        (p / "aermod.inp").write_text(text)
        subprocess.run([binary], cwd=p, stdout=subprocess.DEVNULL, check=True)
        if "AERMOD Finishes Successfully" not in (p / "aermod.out").read_text():
            raise ValueError((p / "aermod.out").read_text()[-1200:])
        size = text.count("RE DISCCART") + n * m
        total = windows.read_post(p / "hourly.bin", [stamp], size)[0]
        rows = np.stack(
            [
                windows.read_post(p / f"r{i}.bin", [stamp], size, f"R{i}".encode())[0]
                for i in range(len(groups))
            ]
        )
        np.testing.assert_allclose(rows.sum(axis=0), total, rtol=1e-9, atol=1e-9)
        return rows, runs.sha256_bytes(text.encode())


def build(settings, pol):
    base = runs.published_deck(pol, settings)
    design = placement_design(base, hall_scenarios(settings)[-1].deck(base))
    inv = receptor_inventory(settings, base)
    binary = engine.aermod_bin(settings).resolve()
    met = runs.met_dir(settings)
    decks = {}
    peaks = {}
    hours = {}
    parents = {}
    for case in AXIS_CASES:
        deck = residential_deck(settings, design.deck(case), inv)
        record = windows.current_windows(settings, case, pol, deck)
        if not record or record.run.engine.binary_sha256 != runs.sha256_file(binary):
            raise ValueError(f"Missing matched parent or binary for {case}")
        idx = record.index
        root = windows.window_root(settings, case) / settings.site / pol.lower()
        decks[case] = windows.hourly_deck(deck)
        parents[case] = runs.sha256_file(root / windows.INDEX)
        peaks[case], hours[case] = maxima(idx, (root / windows.SERIES).read_bytes())
    stamps = windows.hour_stamps(idx.year)
    gap = (peaks["ew"] - peaks["ns"] + peaks["north-ew"] - peaks["north-ns"]) / 2
    tail = np.argsort(-gap, kind="stable")[:25]
    xy = np.array(
        [
            list(map(float, line.split()[2:4]))
            for line in deck.inp_text.splitlines()
            if line.startswith("RE DISCCART")
        ]
    )
    step = 20
    extent = np.vstack([xy[tail], *[[[s.x_m, s.y_m] for s in d.sources] for d in decks.values()]])
    lo = np.floor(extent.min(axis=0) / step).astype(int) - 10
    hi = np.ceil(extent.max(axis=0) / step).astype(int) + 10
    grid = [*(lo * step).tolist(), *(hi - lo + 1).tolist(), step]
    per = design.geometry().per_row
    ids = [s.src_id for s in deck.sources]
    groups = [f"{ids[j]}-{ids[j + per - 1]}" for j in range(0, len(ids) - 1, per)] + [ids[-1]]
    if len(groups) != 4:
        raise ValueError("Expected three rows and one hub")
    jobs = []
    for prefix in ("", "north-"):
        pair = [prefix + "ew", prefix + "ns"]
        times = sorted({h for k in pair for i in tail for h in hours[k][i]})
        jobs.extend((k, h) for h in times for k in pair)

    def run(job):
        k, h = job
        rows, digest = replay(decks[k], stamps[h], groups, grid, met, binary)
        homes = rows[:, : len(xy)]
        for i in tail:
            if h in hours[k][i]:
                np.testing.assert_allclose(homes[:, i].sum(), peaks[k][i], atol=0.000006, rtol=0)
        raster = rows[:, len(xy) :]
        scale = raster.max() / 255
        return {
            "case": k,
            "hour": h,
            "deck": digest,
            "homes": homes[:, tail].T.round(6).tolist(),
            "scale": scale,
            "pixels": base64.b64encode(np.rint(raster / scale).astype("u1").tobytes()).decode(),
        }

    print(pol, len(jobs), grid, flush=True)
    with ThreadPoolExecutor(5) as pool:
        frames = list(pool.map(run, jobs))
    output = {
        "grid": grid,
        "groups": groups,
        "indices": tail.tolist(),
        "xy": xy[tail].tolist(),
        "frames": frames,
        "hours": {k: [v[i] for i in tail] for k, v in hours.items()},
        "parents": parents,
    }
    dest = settings.air_runs_dir or settings.data_dir / "scenarios"
    path = dest / "air-plumes" / settings.site / pol.lower()
    path.mkdir(parents=True, exist_ok=True)
    payload = zlib.compress(json.dumps(output, separators=(",", ":")).encode(), 9)
    (path / "plumes.deflate").write_bytes(payload)
    (path / "index.json").write_text(
        json.dumps({"parents": parents, "sha256": runs.sha256_bytes(payload)}, indent=2) + "\n"
    )
    print(pol, len(payload), flush=True)


if __name__ == "__main__":
    for pol in runs.PUBLISHED_POLLUTANTS:
        build(get_settings(), pol)
