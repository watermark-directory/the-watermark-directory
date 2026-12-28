"""Reader for the USGS published low-flow statistics for Ohio stream gages.

The source is appendix 1, table 1.1 of USGS Scientific Investigations Report 2024-5075
(VonIns and Koltun, 2024), committed as the publisher's own CSV under
``data/reference/usgs/low-flow/``. It is a static published document, so there is no
connector and nothing here fetches: this module only reads the committed bytes.

The file is laid out for print, not for a parser. Each gage is a block: one header cell
holding the gage number, its name, the water years behind the statistics and three summary
flows, then four periods (the April-March climatic year and three seasons), each with one row
per averaging length. This reader keeps the **April-March** period only, and keeps every
figure as the publisher's own string, so ``0.00`` and ``1,370`` come through as printed.

The reader is strict. The bytes are pinned by sha256 in that folder's README, so a row it
cannot place is a change to the source, and it raises instead of guessing.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from pathlib import Path

__all__ = ["ANNUAL_PERIOD", "REPORT", "GageLowFlow", "read_published_low_flow", "table_path"]

REPORT = "USGS Scientific Investigations Report 2024-5075"
# The publisher's file is Windows-1252: its dashes are single bytes that are not valid UTF-8.
_ENCODING = "cp1252"
_EM_DASH = "\u2014"
_EN_DASH = "\u2013"
ANNUAL_PERIOD = f"April{_EN_DASH}March"

_WIDTH = 20
_PREAMBLE_ROWS = 4  # the title, the headnote and the two column-header rows
_DAYS_COLUMN = 14
_RECURRENCE_YEARS = (2, 5, 10, 20, 50)  # columns 15-19, as the table's second header row
_AVERAGING_DAYS = ("1", "7", "30", "90")

# "04192500—Maumee River near Defiance OH—Statistics based on water years: 1979-2020"
# One gage is printed with a spaced en dash after its number; two carry 15-digit numbers.
_HEADER = re.compile(
    rf"^(?P<gage>\d{{8,15}})\s*[{_EM_DASH}{_EN_DASH}]\s*(?P<name>.+?)\s*{_EM_DASH}\s*"
    r"Statistics based on water years:\s*(?P<years>.+?)\s*\n"
    rf"Harmonic mean flow:\s*(?P<harmonic>\S+) ft3/s\s*{_EM_DASH}\s*"
    rf"Average streamflow:\s*(?P<average>\S+) ft3/s\s*{_EM_DASH}\s*"
    r"Minimum daily streamflow:\s*(?P<minimum>\S+) ft3/s\s*$"
)
_PERIOD = re.compile(rf"^[A-Z][a-z]+{_EN_DASH}[A-Z][a-z]+$")


@dataclass(frozen=True)
class GageLowFlow:
    """One gage's published statistics for the April-March year, figures as printed."""

    gage: str
    name: str
    water_years: str
    harmonic_mean_cfs: str
    average_cfs: str
    minimum_daily_cfs: str
    # averaging days ("1", "7", "30", "90") -> recurrence years (2, 5, 10, 20, 50) -> cfs
    low_flow_cfs: dict[str, dict[int, str]]

    def low_flow(self, days: int, recurrence_years: int) -> str | None:
        """The lowest ``days``-day average flow expected once in ``recurrence_years``."""
        return self.low_flow_cfs.get(str(days), {}).get(recurrence_years)


def table_path(data_dir: Path) -> Path:
    return data_dir / "reference" / "usgs" / "low-flow" / "sir20245075_app1_table1.1.csv"


def read_published_low_flow(path: Path) -> dict[str, GageLowFlow]:
    """Every gage in the table, keyed by its USGS number."""
    text = path.read_bytes().decode(_ENCODING)
    gages: dict[str, GageLowFlow] = {}
    current: GageLowFlow | None = None
    period: str | None = None
    for number, row in enumerate(csv.reader(io.StringIO(text, newline="")), start=1):
        if len(row) != _WIDTH:
            raise ValueError(f"{path.name} row {number}: {len(row)} cells, expected {_WIDTH}")
        first = row[0].strip()
        if "Statistics based on water years" in first:
            match = _HEADER.match(first)
            if match is None:
                raise ValueError(f"{path.name} row {number}: unreadable gage header {first!r}")
            current = GageLowFlow(
                gage=match["gage"],
                name=match["name"],
                water_years=match["years"],
                harmonic_mean_cfs=match["harmonic"],
                average_cfs=match["average"],
                minimum_daily_cfs=match["minimum"],
                low_flow_cfs={},
            )
            if current.gage in gages:
                raise ValueError(f"{path.name} row {number}: gage {current.gage} appears twice")
            gages[current.gage] = current
            period = None
            continue
        if number <= _PREAMBLE_ROWS:
            continue
        if current is None:
            raise ValueError(f"{path.name} row {number}: statistics before any gage header")
        if first:
            if _PERIOD.match(first) is None:
                raise ValueError(f"{path.name} row {number}: unexpected row label {first!r}")
            period = first
        days = row[_DAYS_COLUMN].strip()
        if period is None or days not in _AVERAGING_DAYS:
            raise ValueError(f"{path.name} row {number}: a statistics row with no period or days")
        if period == ANNUAL_PERIOD:
            current.low_flow_cfs[days] = {
                years: row[_DAYS_COLUMN + 1 + i].strip()
                for i, years in enumerate(_RECURRENCE_YEARS)
            }
    if not gages:
        raise ValueError(f"{path.name}: no gage found")
    return gages
