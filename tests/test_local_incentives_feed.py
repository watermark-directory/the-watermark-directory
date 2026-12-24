"""The ``local-incentives`` feed and the fiscal verdict that reads it (contract 2.20.0).

The rule is held to the fixture ``study.test.ts`` also reads. The projection is tested over the
committed State dataset, and the export over the shared site bundles.
"""

from __future__ import annotations

import csv
import json
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml

from watermark.config import Settings
from watermark.economics.local_incentives import DATASET_DIR, MatchError, load_matches
from watermark.site.feeds import LocalIncentiveItem
from watermark.site.impact_study import fiscal_verdict
from watermark.site.local_incentives import export_local_incentives

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA = REPO_ROOT / "data"
_CASES = json.loads(
    (REPO_ROOT / "web/packages/core/src/study.fiscalRegister.fixture.json").read_text(
        encoding="utf-8"
    )
)["cases"]


def _items(site: str, data_dir: Path = DATA) -> list[LocalIncentiveItem]:
    return export_local_incentives(Settings(data_dir=data_dir, site=site))


@pytest.mark.parametrize("case", _CASES, ids=lambda c: c["name"])
def test_the_fiscal_verdict_follows_the_shared_fixture(case: dict[str, Any]) -> None:
    status, reasons = fiscal_verdict(case["standing"], case["rows"])
    assert status == case["status"]
    assert reasons == case["reasons"]


def test_the_fixture_rows_are_shaped_like_the_feed() -> None:
    for case in _CASES:
        for row in case["rows"]:
            LocalIncentiveItem.model_validate(
                {**{("register_kind" if k == "register" else k): v for k, v in row.items()}}
                | {"citation": {}}
            )


def test_springfield_carries_every_report_as_filed_and_keeps_a_blank_blank() -> None:
    (item,) = _items("springfield")
    assert (item.instrument, item.register_kind, item.status) == (
        "CITY-ENTERPRISE-ZONE-AGREEMENT",
        "ez",
        "matched",
    )
    assert (item.agreement_number, item.rate_pct, item.term_years) == ("046-24-001", 100, 15)
    assert item.register_data_date == "2026-12-23"
    assert item.exemption_first_tax_year is None  # [open] on the site's own register
    by_year = {r.report_year: r.figures for r in item.reports}
    assert list(by_year) == [2025, 2026]
    filed = {(f.measure, f.column): f.amount_usd for f in by_year[2025] if f.property == "real"}
    assert filed == {
        ("paid", "cy"): 90671,
        ("paid", "ytd"): 90671,
        ("forgone", "cy"): 0,
        ("forgone", "ytd"): 0,
    }
    assert {f.amount_usd for f in by_year[2026]} == {None}
    # The source prints 180,000 employed at this site; the feed carries no headcount at all.
    assert "180000" not in item.model_dump_json() and "employed" not in item.model_dump_json()


def test_a_tif_row_carries_terms_and_no_report() -> None:
    wilmington = {i.instrument: i for i in _items("wilmington")}
    tif = wilmington["SOUTHWEST-CONNECTOR-TIF-NO-1"]
    assert (tif.rate_pct, tif.term_years, tif.reports) == (100, 30, [])
    # The one first tax year any committed instrument in the match file states.
    assert tif.exemption_first_tax_year == 2026
    assert tif.exemption_first_tax_year_cite == "Ord. O-25-78, Section 1, p. 1"
    assert wilmington["PROPOSED-CRA-AGREEMENT"].status == "not_expected"


def test_every_reviewed_entry_ships_as_a_reference_and_no_site_ships_anothers() -> None:
    matches = load_matches(DATA / "reference" / DATASET_DIR / "site-instruments.yaml")
    for site in sorted({m.site for m in matches}):
        items = _items(site)
        assert [i.instrument for i in items] == [m.instrument for m in matches if m.site == site]
        # A filing the State republishes is not a record this project read: never `verified`.
        assert {i.citation.source_kind for i in items} == {"reference"}
        assert not any(i.citation.verified for i in items)
    assert _items("van-wert") == []


def test_a_miss_carries_what_was_searched_and_nothing_else_does() -> None:
    def searched(item: LocalIncentiveItem) -> tuple[Any, ...]:
        return (item.search_area, item.search_text, item.search_scope, item.search_county)

    (lima,) = _items("lima")
    assert searched(lima) == ("003-99003-396", ["bistrozzi"], "statewide", "Allen")
    (sidney,) = _items("sidney")
    assert searched(sidney) == ("149-72424-06", ["amazon"], "county", "Shelby")
    # Allen County has rows newer than the agreement; Sidney's register gives no date by id.
    assert (lima.county_newest_date, lima.instrument_adopted) == ("2025-12-15", "2025-07-10")
    assert (sidney.county_newest_date, sidney.instrument_adopted) == ("2026-02-25", None)
    # The site's record states no area number, so its own miss is the weaker one.
    assert _items("bowling-green")[0].search_area is None
    for site in ("springfield", "wilmington", "urbana", "fort-wayne"):
        assert {searched(i) for i in _items(site)} == {(None, None, None, None)}

    row = sidney.model_dump(exclude={"citation"}) | {"citation": {}}
    LocalIncentiveItem.model_validate(row)
    with pytest.raises(ValueError, match="a miss names what was searched"):
        LocalIncentiveItem.model_validate(row | {"search_area": None, "search_text": None})
    with pytest.raises(ValueError, match="names where it searched"):
        LocalIncentiveItem.model_validate(row | {"search_county": None})


def _copy(tmp_path: Path, site: str) -> Path:
    shutil.copytree(DATA / "reference" / DATASET_DIR, tmp_path / "reference" / DATASET_DIR)
    shutil.copytree(DATA / "extracted" / site, tmp_path / "extracted" / site)
    return tmp_path


def test_a_qualifying_report_in_the_dataset_moves_the_verdict(tmp_path: Path) -> None:
    """The rule fires from the committed files alone, with no code change."""
    root = _copy(tmp_path, "springfield")
    path = root / "reference" / DATASET_DIR / "ez-annual-reports.csv"
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    rows[1] |= {"tax_paid_cy_real_property": "90671", "tax_forgone_cy_real_property": "5000"}
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    def verdict(data_dir: Path) -> str:
        items = _items("springfield", data_dir)
        dumped = [i.model_dump(mode="json", by_alias=True) for i in items]
        return fiscal_verdict("authorized", dumped)[0]

    assert verdict(DATA) == "partial"
    assert verdict(root) == "data"


def test_a_first_tax_year_recorded_on_the_sites_register_is_read(tmp_path: Path) -> None:
    root = _copy(tmp_path, "springfield")
    path = root / "extracted" / "springfield" / "incentive-instruments.yaml"
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    term = {"id": "TERM", "tag": "[verified]", "begins": "tax year 2025", "cite": "p. 9"}
    doc["incentive_instruments"][0]["terms"].append(term)
    path.write_text(yaml.safe_dump(doc), encoding="utf-8")
    (item,) = _items("springfield", root)
    assert item.exemption_first_tax_year == 2025
    assert item.exemption_first_tax_year_cite == "Ord. 24-341, p. 9"

    # Press and calendar dates are not an instrument stating a first tax year.
    for unread in ({"tag": "[reference]"}, {"begins": "2025-01-01"}):
        doc["incentive_instruments"][0]["terms"][-1] = term | unread
        path.write_text(yaml.safe_dump(doc), encoding="utf-8")
        assert _items("springfield", root)[0].exemption_first_tax_year is None


def test_a_match_that_names_no_single_row_refuses_the_export(tmp_path: Path) -> None:
    root = _copy(tmp_path, "springfield")
    path = root / "reference" / DATASET_DIR / "ez.csv"
    text = path.read_text(encoding="utf-8")
    row = next(line for line in text.splitlines() if "046-24-001" in line)
    # The number given to a second company: its terms and reports can no longer be told apart.
    path.write_text(text + row.replace("CMH01 Holdings Inc.", "Another Co.") + "\n", "utf-8")
    with pytest.raises(MatchError, match="more than one row"):
        _items("springfield", root)
    path.write_text(text.replace(row + "\n", ""), encoding="utf-8")
    with pytest.raises(MatchError, match="this pull has 0"):
        _items("springfield", root)


@pytest.mark.parametrize(
    ("site", "says"),
    [
        ("springfield", "$90,671 real property tax paid and $0 real property tax forgone"),
        ("wilmington", "at an incentive rate of 100% for 30 years"),
        ("sandusky", "on party name and date (a weaker key)"),
        ("lima", "searched statewide by area number 003-99003-396 and by company name; why"),
        ("bowling-green", "searched statewide by company name only; why it is absent is [open]"),
        ("sidney", "area number 149-72424-06 and, within Shelby County only, by company name; why"),
        (
            "troy-piqua",
            "searched statewide by project name only; the newest row there for Miami County is dated "
            "2025-10-06, before the TIF's adoption on 2025-11-03; why it is absent is [open]",
        ),
        ("urbana", None),
        ("fort-wayne", None),
        ("van-wert", None),
    ],
)
def test_the_exported_chapter_carries_the_register_and_stays_short_of_data(
    site_bundle: Callable[[str], Path], site: str, says: str | None
) -> None:
    feeds = site_bundle(site) / "feeds"
    rows = json.loads((feeds / "impact-study.json").read_text(encoding="utf-8"))
    model = next(r for r in rows if r["chapter"] == "fiscal")["model"]
    assert model["status"] != "data"
    assert len(model["statusReasons"]) == (1 if says is None else 2)
    if says is not None:
        assert says in model["statusReasons"][1]
    assert (feeds / "local-incentives.json").is_file() == (site != "van-wert")
