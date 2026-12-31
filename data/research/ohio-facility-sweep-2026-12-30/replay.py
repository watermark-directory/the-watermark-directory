"""Python 3.11, Poppler. Pass the original Construction.pdf as the sole argument."""

import csv
import re
import runpy
import sys
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parent
RULES = {
    "advanced": r"battery|batteries|lithium|cathode|semiconductor|intel ohio|silicon|solar module|first solar|hdma|honda|general motors|ford motor|toyota|stellantis|ultium|ev plant|electric vehicle|aerospace|advanced manufactur|microchip|photovoltaic|ev hub|joby|anduril",
    "materials": r"steel|metallus|metals?|smelt\w*|alumin\w*|foundr\w*|chemicals?|petrochem\w*|pttgca?|polymer\w*|resin\w*|plastics?|refiner\w*|nucor|sherwin.williams|dupont|basf|dow chemical|fertilizer|ammonia|chlor.alkali|paint plant|cleveland.cliffs",
    "processing": r"dairy plant|superior dairy|kroger dairy|cooked meats|foods?|beverage\w*|nutrition\w*|paper|pulp|tissue|meats?|packing plant|processing plant|creamery|cheese|bakery|yogurt|dairy processing|brewery|brewing|distillery|bottling|flour mill|grain mill|feed mill|soybean|crush plant|first quality|nestle|abbott nutrition|kraft|heinz|pepsi\w*|coca.cola|smucker\w*|campbell soup|tyson|conagra|procter . gamble|georgia.pacific|sauder.s eggs",
    "livestock": r"dairy|dairies|cattle|hogs?|swine|poultry|chicken\w*|broiler\w*|layer houses?|eggs?|manure|feedlot|livestock|turkeys?|heifer\w*|sow|farrowing|pullet\w*|cooper farms|rose acre|versova|trillium farms|cal.maine|hickory pride|cafo",
    "energy": r"clinton battery|solar\w*|wind farm|wind energy|turbine\w*|sub.?station\w*|switchyard|transmission|pipeline\w*|compressor station|power plant|power station|power gen\w*|generating|energy (?:center|centre|storage|park|facility)|bess|battery storage|will.power|hydroelec\w*|biogas|digester\w*|renewable natural gas|ethanol|aes ohio generation|biodiesel|geothermal|nuclear|kv|[0-9]+\s?kv",
    "water": r"del.co water|water\s?(?:treatment|reclamation|plant|works|resource recovery|supply|lines?|mains?|towers?|storage|system|distribution|transmission|facilit\w*|tanks?|improvement\w*|reservoir)|drinking water|potable water|waste\s?water|sewage|sewers?|sewerage|sanitary|lift station|pump(?:ing)? station|well\s?field|desalination|csos?|wwt[fpc]|w[tr][fp]|wr[er]f|wpc[fp]|wrc|wrrf|awtf|awtp|stp",
    "restoration": r"wetland\w*|mitigation bank|stream (?:restoration|enhancement|rehabilitation|mitigation)|(?:creek|river|floodplain|habitat|ecological|watershed|marsh|riparian|lake|prairie|channel|ditch) restoration|replenish\w*|h2ohio|treatment train|nutrient reduction|two.stage ditch|flood storage basin|brook restoration|floodplain reconnection|dam removal|streambank|riverbank",
}
PATTERNS = {k: re.compile(r"\b(?:" + v + r")\b", re.I) for k, v in RULES.items()}


def hits(row):
    return {
        k: m.group()
        for k, pat in PATTERNS.items()
        if (m := pat.search(row[5]) or pat.search(row[3]))
    }


# Retain discarded signals for audit. These are snapshot-specific judgments.
DROP = {
    "advanced": {
        "dealer or service name only": "3GC16998 3GC13467 1GC10359 2GC08860 3GC14982 2GC08328 3GC14966 0GC04826 4GC11458 2GC08087 4GC08686 4GC11282",
        "Battery Park or storage lead": "2GC08353 1GC11141",
    },
    "materials": {"real estate or contractor name": "4GC10697 3GC13119 3GC16079 3GC14695 3GC17159"},
    "processing": {
        "retail, distribution, equipment or solar signal only": "0GC04263 2GC07605 1GC09376 0GC04515 2GC08932 4GC11088 4GC10239 3GC16871 4GC11379 3GC14945 3GC15835 2GC08385"
    },
    "livestock": {
        "processor, former site or ambiguous applicant": "3GC16512 3GC16917 1GC11003 2GC07793 2GC06910 4GC08628"
    },
    "energy": {
        "First Solar brand or water conveyance": "2GC07411 2GC07041 2GC07275 2GC07328 4GC09433"
    },
    "restoration": {"road filing explicitly negates impacts": "0GC04454"},
}


def screen(row, raw):
    discard = {
        k: reason
        for k, rules in DROP.items()
        for reason, roots in rules.items()
        if row[2].split("*")[0] in roots.split()
    }
    if "livestock" in raw and re.search(
        "United Dairy Farmers|Dairy Queen", row[3] + " " + row[5], re.I
    ):
        discard["livestock"] = "retail"
    assert discard.keys() <= raw.keys(), row[2]
    return [k for k in raw if k not in discard], discard


def write(name, header, lines):
    with (OUT / name).open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(lines)


def main():
    base = runpy.run_path(str(OUT.parent / "ohio-construction-sweep-2026-12-30" / "replay.py"))
    rows = base["parse"](base["extract"](sys.argv[1], base["MAIN"], "-bbox"))
    assert len(rows) == len({r[2] for r in rows}) == 8761
    lines = re.findall(
        r"^([A-Za-z ]+?) +([0-9]GC[A-Z0-9]{5}\*[A-Z]{2}) +.*? +(\d+/\d+/\d+) +(\d+\.\d{4}) *$",
        base["extract"](sys.argv[1], base["MAIN"], "-layout"),
        re.M,
    )
    with (OUT / "review.tsv").open(encoding="utf-8") as f:
        review = list(csv.DictReader(f, delimiter="\t"))
    by_id = {}
    for item in review:
        for permit in item["permits"].split():
            assert permit not in by_id
            by_id[permit] = item
    counts = {}
    out = []
    for row, (prefix, permit, date, acres) in zip(rows, lines, strict=True):
        pg, county, pid, company, _, facility, address, issued, size = row
        assert county.startswith(prefix.replace(" ", "")) and (pid, issued, size) == (
            permit,
            date,
            acres,
        )
        county = {"VanWert": "Van Wert"}.get(county, county.title())
        c = counts.setdefault(county, Counter())
        c["total"] += 1
        raw = hits(row)
        tags, dropped = screen(row, raw)
        if not raw:
            continue
        c["matched"] += 1
        c["retained"] += bool(tags)
        c.update(tags)
        item = by_id.pop(pid, {})
        if item:
            assert item["category"] in tags, pid
            c["reviewed"] += 1
        out.append(
            [
                county,
                pid,
                issued,
                company,
                facility,
                address,
                size,
                " ".join(tags),
                item.get("group", ""),
                " | ".join(f"{k}={v}" for k, v in raw.items()),
                " | ".join(f"{k}={v}" for k, v in dropped.items()),
                pg,
                base["URL"] + "#page=" + pg,
            ]
        )
    assert not by_id and len(counts) == 88
    write(
        "permits.csv",
        [
            "county",
            "permit",
            "issued",
            "company",
            "facility",
            "location",
            "disturbed_acres",
            "categories",
            "review_group",
            "signals",
            "discarded",
            "page",
            "source",
        ],
        out,
    )
    fields = ["total", "matched", "retained", "reviewed", *RULES]
    write(
        "counties.csv",
        ["county", *fields],
        ([k, *[c[f] for f in fields]] for k, c in sorted(counts.items())),
    )
    print(sum(counts.values(), Counter()), len(review))
    print({f: sum(bool(c[f]) for c in counts.values()) for f in fields})


if __name__ == "__main__":
    main()
