"""Run with Python 3.11 and Poppler: python replay.py Construction.pdf Copermittee.pdf."""

import bisect
import csv
import hashlib
import html
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

OUT = Path(__file__).parent
MAIN = "c075a4b8ca232fe6bbf381789fe3224643a83e72147980721b1f48ea1e03a27b"
CO = "57e7440fcf5e2cba1e88c5f3d163b20087a0413af819d7d5755b69f1ac2f37e1"
URL = "https://dam.assets.ohio.gov/image/upload/epa.ohio.gov/Public/DSW/Construction.pdf"
SCREEN = re.compile(
    r"\bdata\b|datacent|\barkon\b|cipher digital|bitdeer|microsoft|stack infra|"
    r"will.power|^meta |^sidecat|cologix|cyrusone|\bQTS\b|\bCMH01\b|google|\bamazon\b|"
    r"^burr computer|VDC OH|Crown 56|Prologis Mila|Ruble|Penguin|Magellan|Klondike|"
    r"Dazzler|Accordion|MDG Canton|Gold Jacket|Project Shelby|Proschel|project thor|"
    r"EDCCMH|\bMeta\b|Socrates|Apollo Power|Project Sloane|CMH 70|Bridging Power|CADC|"
    r"Buck Canyon|Foxconn|Intel Ohio|Intel Site Tree|CMH Airfield|cloudhq|vadata|"
    r"edgeconnex|crypto|bitcoin|colocation|hyperscale|coreweave|digital realty|equinix|"
    r"databank|server farm|powerconnex|digital infrastructure|\bAWS\b",
    re.I,
)


def extract(path: str, digest: str, mode: str) -> str:
    if hashlib.sha256(Path(path).read_bytes()).hexdigest() != digest:
        raise ValueError(
            "Different report edition. Re-review matches before updating the snapshot."
        )
    return subprocess.check_output(["pdftotext", mode, path, "-"]).decode()


def parse(raw: str) -> list[list[str]]:
    rows: list[list[str]] = []
    for pg, page in enumerate(raw.split("<page ")[1:], 1):
        words = sorted(
            (round(float(y), 1), float(x), html.unescape(w))
            for x, y, w in re.findall(
                r'<word xMin="([.0-9]+)" yMin="([.0-9]+)" [^>]*>(.*?)</word>', page
            )
        )
        # Only the first line of a wrapped county shares a baseline with a permit ID.
        starts = {y for y, x, w in words if 97 < x < 100 and w != "Permit"}
        for y, x, w in words:
            if x < 50 and y in starts:
                rows.append([str(pg)] + [""] * 8)
            if not rows or rows[-1][0] != str(pg):
                continue
            # Dates are right-aligned and can start inside the address column.
            i = (
                7
                if x > 610 and re.fullmatch(r"\d+/\d+/\d+", w)
                else bisect.bisect([96, 170, 287, 407, 511, 655, 707], x) + 1
            )
            rows[-1][i] = (rows[-1][i] + ("" if i == 1 else " ") + w).strip()
    return rows


def main() -> None:
    rows = parse(extract(sys.argv[1], MAIN, "-bbox"))
    co = Counter(
        re.findall(r"\b[0-9]GC[A-Z0-9]{5}\*[A-Z]{2}\b", extract(sys.argv[2], CO, "-layout"))
    )
    assert len(rows) == len({r[2] for r in rows}) == 8761 and sum(co.values()) == 2043
    # Independently compare every identifier, date and disturbance against layout text.
    lines = re.findall(
        r"^([A-Za-z ]+?) +([0-9]GC[A-Z0-9]{5}\*[A-Z]{2}) +.*? +(\d+/\d+/\d+) +(\d+\.\d{4}) *$",
        extract(sys.argv[1], MAIN, "-layout"),
        re.M,
    )
    for row, (prefix, permit, date, acres) in zip(rows, lines, strict=True):
        assert row[1].startswith(prefix.replace(" ", ""))
        assert row[2] == permit and row[7:] == [date, acres], permit
    choices = {}
    with (OUT / "decisions.tsv").open(encoding="utf-8") as f:
        for item in csv.DictReader(f, delimiter="\t"):
            for root in item["permit_roots"].split():
                assert root not in choices
                choices[root] = item
    totals: Counter[str] = Counter()
    selected: Counter[str] = Counter()
    results = []
    for pg, county, p, app, _, facility, address, date, acres in rows:
        county = county.title().replace("Vanwert", "Van Wert")
        totals[county] += 1
        root = p.split("*")[0]
        assert re.fullmatch(r"\dGC[A-Z0-9]{5}\*[A-Z]{2}", p)
        assert re.fullmatch(r"\d+\.\d{4}", acres)
        day = datetime.strptime(date, "%m/%d/%Y").date().isoformat()
        if not SCREEN.search(f"{app} {facility}"):
            continue
        m = choices.pop(root)
        selected[county] += 1
        company = "(individual omitted)" if root in {"0GC04922", "0GC05082"} else app
        results.append(
            [
                m["category"],
                m["project"],
                county,
                p,
                day,
                company,
                facility,
                address,
                acres,
                co[p],
                m["register"],
                m["assessment"],
                pg,
                f"{URL}#page={pg}",
            ]
        )
    assert not choices and len(totals) == 88, choices
    with (OUT / "permits.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "category",
                "project",
                "county",
                "permit",
                "issue_date",
                "applicant",
                "facility",
                "facility_location",
                "disturbed_acres",
                "exact_copermittee_rows",
                "register",
                "assessment",
                "page",
                "source",
            ]
        )
        writer.writerows(results)
    with (OUT / "counties.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["county", "all_permits", "screened_in", "gap_rows", "lead_rows"])
        for c in sorted(totals):
            counts = Counter(r[0] for r in results if r[2] == c)
            writer.writerow([c, totals[c], selected[c], counts["Gap"], counts["Lead"]])
    print(len(results), len(selected), Counter(r[0] for r in results))
    print(
        "Literal facility names",
        sum(bool(re.search(r"data[ -]?cent(?:er|re)", r[5], re.I)) for r in rows),
    )


if __name__ == "__main__":
    main()
