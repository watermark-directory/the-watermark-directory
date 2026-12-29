"""Hourly output integrity, completeness and dwelling-major rolling maxima."""

import struct
import zlib
from pathlib import Path

import numpy as np
import pytest

from watermark.air.aermod.windows import encode, hour_stamps, quality, read_post, rolling_peaks


def test_hour_ending_and_weather() -> None:
    stamps = hour_stamps(2023)
    assert len(stamps) == 8760 and stamps[-1] == 2023123124
    assert stamps[23:25] == [2023010124, 2023010201]
    messages = "MX I440 calm 2023010124\nMX I460 missing 2023010201\n"
    report = "A Total of 8760 Hours Were Processed\nA Total of 1 Calm Hours Identified\nA Total of 1 Missing Hours Identified"
    assert quality(stamps, messages, report) == ([23], [24])
    with pytest.raises(ValueError, match="Duplicate"):
        quality(stamps, messages * 2, report)
    with pytest.raises(ValueError, match="mismatch"):
        quality(stamps, messages, "")


def test_unformatted_records(tmp_path: Path) -> None:
    path = tmp_path / "hourly.bin"
    data = struct.pack("<iii8s2di", 32, 23010101, 1, b"ALL     ", 1.25, 8, 32)
    path.write_bytes(data)
    assert read_post(path, [2023010101], 2).tolist() == [[1.25, 8]]
    with pytest.raises(ValueError, match="framing"):
        read_post(path, [2023010102], 2)
    path.write_bytes(data.replace(b"ALL", b"R0 "))
    with pytest.raises(ValueError, match="framing"):
        read_post(path, [2023010101], 2)
    assert read_post(path, [2023010101], 2, b"R0").tolist() == [[1.25, 8]]
    path.write_bytes(data[:-1])
    with pytest.raises(ValueError, match="length"):
        read_post(path, [2023010101], 2)


def test_rolling_and_compression() -> None:
    hours = np.zeros((20, 2))
    hours[0, 0] = 4
    hours[1, :] = 1
    hours[-1, 1] = 2
    peaks, complete = rolling_peaks(hours, [18])
    assert complete == 1
    assert peaks.tolist() == [[400000, 100000, 0], [100000, 100000, 200000]]
    encoded = zlib.decompress(encode(peaks, hours))
    planes = np.frombuffer(encoded, dtype="u1").reshape(6, -1)
    assert planes[0].tolist() == [1, 1, 1, 2, 1]
    assert planes[1].tolist() == [0, 0, 255, 1, 17]
    assert planes[2:].T.copy().view("<u4").ravel().tolist() == [400000, 100000, 0, 100000, 200000]
    with pytest.raises(ValueError, match="nonzero"):
        rolling_peaks(hours, [0])


def test_committed_windows_match_independent_outage_runs(hydrated_simulations: None) -> None:
    """Check each stored start with a corresponding isolated outage deck."""
    from datetime import datetime
    from io import BytesIO

    from watermark.air.aermod.layouts import hall_scenarios
    from watermark.air.aermod.runs import PUBLISHED_POLLUTANTS, plot_bytes
    from watermark.air.aermod.schedules import schedule_dates, schedule_root
    from watermark.air.aermod.windows import INDEX, SERIES, WindowIndex, window_root
    from watermark.config import Settings

    settings = Settings(site="lima", data_dir=Path(__file__).resolve().parents[1] / "data")
    for halls in [0, *(len(s.halls) for s in hall_scenarios(settings))]:
        for pol in PUBLISHED_POLLUTANTS:
            suffix = Path(settings.site) / pol.lower()
            root = window_root(settings, halls) / suffix
            idx = WindowIndex.model_validate_json((root / INDEX).read_bytes())
            raw = zlib.decompress((root / SERIES).read_bytes())
            planes = np.frombuffer(raw, dtype="u1").reshape(6, -1)
            counts, delays = planes[:2]
            peaks = planes[2:].T.copy().view("<u4").ravel()
            assert np.all((peaks == 0) == (delays == 255))
            assert np.all(
                (counts <= delays.astype(int) + 1) & ((delays < idx.width) | (delays == 255))
            )
            series = np.repeat(peaks, counts).reshape(idx.receptors, idx.starts)
            first = np.cumsum(counts, dtype=np.int64) - counts
            times = np.repeat(first % idx.starts + delays, counts).reshape(
                idx.receptors, idx.starts
            )
            stamps = np.asarray(hour_stamps(idx.year)) % 100000000
            coordinates = np.loadtxt(root / "peak.plt", comments="*", usecols=(0, 1))
            for schedule, day in schedule_dates(settings).items():
                if not day or not schedule.startswith("event-"):
                    continue
                start = (datetime.fromisoformat(day) - datetime(idx.year, 1, 1)).days * 24 + 12
                assert not set(idx.calm + idx.missing).intersection(range(start, start + idx.width))
                event = schedule_root(settings, schedule, halls, True) / suffix / "event.plt"
                result = np.loadtxt(BytesIO(plot_bytes(event)), comments="*", usecols=(0, 1, 2))
                np.testing.assert_array_equal(coordinates, result[:, :2])
                dated = series[:, start] > 0
                endings = np.loadtxt(
                    BytesIO(plot_bytes(event)), comments="*", usecols=(-1,), dtype=np.int64
                )
                np.testing.assert_array_equal(stamps[times[dated, start]], endings[dated])
                np.testing.assert_allclose(
                    series[:, start] / idx.scale, result[:, 2], rtol=0, atol=1 / idx.scale
                )


def test_plume_replay_integrity(hydrated_simulations: None) -> None:
    import base64
    import json

    from watermark.air.aermod import runs, windows
    from watermark.air.aermod.placement import AXIS_CASES
    from watermark.config import get_settings

    settings = get_settings()
    root = settings.air_runs_dir or settings.data_dir / "scenarios"
    for path in (root / "air-plumes" / settings.site).glob("*/index.json"):
        index = windows.PlumeIndex.model_validate_json(path.read_bytes())
        payload = (path.parent / "plumes.deflate").read_bytes()
        assert runs.sha256_bytes(payload) == index.sha256
        data = json.loads(zlib.decompress(payload))
        assert data["parents"] == index.parents
        assert set(index.parents) == set(AXIS_CASES)
        _, _, nx, ny, _ = data["grid"]
        pairs = {(frame["case"], frame["hour"]) for frame in data["frames"]}
        for case in AXIS_CASES:
            directory = windows.window_root(settings, case) / settings.site / path.parent.name
            assert runs.sha256_file(directory / windows.INDEX) == index.parents[case]
            for hours in data["hours"][case]:
                assert hours and all((case, hour) in pairs for hour in hours)
        for frame in data["frames"]:
            key = frame["case"]
            other = key[:-2] + ("ns" if key.endswith("ew") else "ew")
            assert (other, frame["hour"]) in pairs
            assert len(base64.b64decode(frame["pixels"])) == nx * ny * 4
            assert np.shape(frame["homes"]) == (len(data["indices"]), 4)
