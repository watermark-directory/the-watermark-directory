"""Write district monthly average observations to stdout using the ECHO connector."""

import csv
import sys
from contextlib import redirect_stdout
from typing import TextIO

from watermark.hydrology.connectors.echo_dmr import fetch_effluent_chart


def main(output_stream: TextIO) -> None:
    output = csv.writer(output_stream, lineterminator="\n")
    output.writerow(
        [
            "period_end",
            "station",
            "parameter",
            "unit",
            "value",
            "qualifier",
            "limit",
            "no_data_code",
            "echo_exceedance_pct",
        ]
    )
    observations = {}
    for code in ("50050", "00600", "00665", "00610"):
        chart = fetch_effluent_chart(
            "OH0036196", start_date="2024-01-01", end_date="2026-12-30", parameter_code=code
        )
        for series in chart.series(code):
            if (
                series.outfall not in {"001", "002"}
                or series.monitoring_location != "Effluent Gross"
            ):
                continue
            for row in series.rows:
                if row.stat_base != "MO AVG" or row.std_unit != (
                    "MGD" if code == "50050" else "mg/L"
                ):
                    continue
                key = (row.period_end, series.outfall, code)
                assert row.period_end and key not in observations, key
                assert row.limit is None or row.limit_unit == row.std_unit, row
                observations[key] = (
                    row.std_unit,
                    row.std_value,
                    row.qualifier,
                    row.limit,
                    row.nodi,
                    row.exceedance_pct,
                )
    assert observations
    for key in sorted(observations):
        output.writerow([*key, *observations[key]])


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        main(sys.__stdout__)
