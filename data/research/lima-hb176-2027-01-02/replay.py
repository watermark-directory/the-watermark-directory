"""Rebuild the pilot CSVs from the manifest and reviewed records, offline."""

import csv
from decimal import Decimal
from pathlib import Path

from watermark.yamlio import safe_load

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main() -> None:
    manifest = safe_load((HERE / "manifest.yaml").read_text())
    paths = {k: ROOT / v for k, v in manifest["sources"].items()}
    for path in paths.values():
        if not path.is_file():
            raise FileNotFoundError(path)
    cra = safe_load(paths["cra"].read_text())
    years = cra["abatement"]["term_years"]
    rate = manifest["law"]["minimum_usd_per_peak_mw_year"]
    with (HERE / "relief.csv").open("w", newline="") as output:
        rows = csv.writer(output, lineterminator="\n")
        rows.writerow(
            [
                "case",
                "assumed_peak_mw",
                "usd_per_mw_year",
                "annual_usd",
                "years",
                "nominal_usd",
            ]
        )
        for scenario in manifest["scenarios"]:
            mw = scenario["peak_mw_if_assumed"]
            annual = mw * rate
            rows.writerow([scenario["case"], mw, rate, annual, years, annual * years])

    flows: dict[tuple[int, int], Decimal] = {}
    years_seen = (2025, 2026)
    for year in years_seen:
        plant = safe_load(paths[f"plant_{year}"].read_text())
        assert plant["permit"]["npdes_id"] == "OH0023841"
        for row in plant["flow_monthly"]:
            if row["stat_base"] != "MO AVG" or row["value_mgd"] is None:
                continue
            date = row["period_end"]
            key = year, int(date[5:7])
            assert date.startswith(f"{year}-") and key not in flows
            flows[key] = Decimal(str(row["value_mgd"]))
    with (HERE / "plant-flow.csv").open("w", newline="") as output:
        rows = csv.writer(output, lineterminator="\n")
        rows.writerow(["month", "OH0023841_2025_mo_avg_mgd", "OH0023841_2026_mo_avg_mgd"])
        months = range(1, 13)
        matched = [m for m in months if all((y, m) in flows for y in years_seen)]
        for month in months:
            rows.writerow([month, *(flows.get((y, month)) for y in years_seen)])
        if not matched:
            raise ValueError("No matched plant months")
        means = [sum(flows[y, m] for m in matched) / len(matched) for y in years_seen]
        rows.writerow([f"matched_mean_n={len(matched)}", *means])


if __name__ == "__main__":
    main()
