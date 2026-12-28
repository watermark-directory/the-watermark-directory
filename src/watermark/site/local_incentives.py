"""The ``local-incentives`` feed: what the State's registers say about a site's own instruments.

Projects the reviewed matches in ``data/reference/odd-local-incentives/site-instruments.yaml``
and the committed CSVs they point into. Reads committed files only, pulls nothing, and computes
no figure: a rate, a term and a tax amount are the register's, and a blank stays null.
"""

from __future__ import annotations

import csv
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Literal, TypeVar

from pydantic import BaseModel

from watermark.config import Settings, get_settings
from watermark.economics.connectors.odod_local_incentives import (
    CraRow,
    EzAnnualReport,
    EzRow,
    EzTermsRow,
    TifRow,
)
from watermark.economics.local_incentives import (
    DATASET_DIR,
    MATCH_FILE,
    InstrumentMatch,
    MatchError,
    dataset_dir,
    load_matches,
    one_row,
)
from watermark.site.feeds import (
    Citation,
    FiledTaxFigure,
    IncentiveAnnualReport,
    LocalIncentiveItem,
)
from watermark.yamlio import safe_load

RowT = TypeVar("RowT", bound=BaseModel)
_Property = Literal["real", "personal"]
_Measure = Literal["paid", "forgone"]
_Column = Literal["cy", "ytd", "previous year", "total"]
_FigureField = tuple[str, _Property, _Measure, _Column]

_EZ_FIGURES: tuple[_FigureField, ...] = (
    ("tax_paid_cy_real_property", "real", "paid", "cy"),
    ("tax_paid_ytd_real_property", "real", "paid", "ytd"),
    ("tax_forgone_cy_real_property", "real", "forgone", "cy"),
    ("tax_forgone_ytd_real_property", "real", "forgone", "ytd"),
    ("tax_paid_cy_personal_property", "personal", "paid", "cy"),
    ("tax_paid_ytd_personal_property", "personal", "paid", "ytd"),
    ("tax_forgone_cy_personal_property", "personal", "forgone", "cy"),
    ("tax_forgone_ytd_personal_property", "personal", "forgone", "ytd"),
)
_CRA_FIGURES: tuple[_FigureField, ...] = (
    ("real_property_taxes_paid_previous_year", "real", "paid", "previous year"),
    ("real_property_taxes_paid_total", "real", "paid", "total"),
    ("real_property_taxes_foregone_previous_year", "real", "forgone", "previous year"),
    ("real_property_taxes_foregone_total", "real", "forgone", "total"),
    ("personal_property_taxes_paid_previous_year", "personal", "paid", "previous year"),
    ("personal_property_taxes_paid_total", "personal", "paid", "total"),
)

# How a register's TERM entry states a first tax year ("the first day of tax year 2026"). Matched
# whole: a calendar date, a limit or a sentence about a tax year is not a stated first year.
_FIRST_TAX_YEAR = re.compile(r"(?:the first day of )?tax year (\d{4})")

_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")

_FILED_NOTE = (
    "The local government's filing as the Ohio Department of Development publishes it. Which row "
    f"is this site's instrument is a review, recorded in data/reference/{DATASET_DIR}/{MATCH_FILE}."
)


def _read(path: Path, model: type[RowT]) -> list[tuple[RowT, dict[str, str]]]:
    """A committed CSV as typed rows, each beside its raw cells (for columns the model omits)."""
    with path.open(encoding="utf-8", newline="") as handle:
        return [
            (model.model_validate({k: v for k, v in raw.items() if k in model.model_fields}), raw)
            for raw in csv.DictReader(handle)
        ]


def _figures(row: BaseModel, fields: Sequence[_FigureField]) -> list[FiledTaxFigure]:
    return [
        FiledTaxFigure(property=prop, measure=measure, column=column, amount_usd=getattr(row, name))
        for name, prop, measure, column in fields
    ]


def _own_entry(match: InstrumentMatch, settings: Settings) -> dict[str, Any]:
    """The instrument's entry in the site's own register; empty where that file lists none by id."""
    path = settings.data_dir / match.instrument_file
    doc = safe_load(path.read_text(encoding="utf-8")) if path.is_file() else None
    instruments = doc.get("incentive_instruments") if isinstance(doc, dict) else None
    for entry in instruments if isinstance(instruments, list) else []:
        if entry.get("id") == match.instrument:
            return dict(entry)
    return {}


def _first_tax_year(match: InstrumentMatch, settings: Settings) -> tuple[int, str] | None:
    """The first tax year the site's own instrument states for its exemption, and its cite.

    Read off the instrument's ``[verified]`` ``TERM`` entry (``begins:``) in the site's register,
    never off the State's: no register column carries it.
    """
    entry = _own_entry(match, settings)
    for term in entry.get("terms") or []:
        if term.get("id") != "TERM" or term.get("tag") != "[verified]":
            continue
        stated = _FIRST_TAX_YEAR.fullmatch(str(term.get("begins", "")).strip())
        if stated:
            cite = ", ".join(str(p) for p in (entry.get("adopting_act"), term.get("cite")) if p)
            return int(stated.group(1)), cite
    return None


def _matched_fields(match: InstrumentMatch, root: Path) -> dict[str, Any]:
    """The matched row's identity, terms and reports, from the committed CSVs."""
    if match.register_name == "tif":
        tif = one_row([row for row, _ in _read(root / "tif.csv", TifRow)], match)
        return {
            "listed_name": tif.project_name,
            "listed_date": tif.date,
            "rate_pct": tif.tif_incentive_rate,
            "term_years": tif.tif_incentive_term,
        }
    if match.register_name == "cra":
        rows = _read(root / "cra.csv", CraRow)
        cra = one_row([row for row, _ in rows], match)
        year = next(raw["annual_report_year"] for row, raw in rows if row is cra)
        figures = _figures(cra, _CRA_FIGURES)
        filed = year or any(f.amount_usd is not None for f in figures)
        return {
            "listed_name": cra.company_name,
            "agreement_number": cra.agreement_number,
            "listed_date": cra.agreement_date,
            "term_years": cra.real_property_term,
            "reports": [
                IncentiveAnnualReport(report_year=int(year) if year else None, figures=figures)
            ]
            if filed
            else [],
        }
    ez_rows = [row for row, _ in _read(root / "ez.csv", EzRow)]
    ez = one_row(ez_rows, match)
    number = ez.agreement_number
    if sum(row.agreement_number == number for row in ez_rows) != 1:
        # The register reuses some numbers, and terms and reports are keyed on the number alone.
        raise MatchError(
            f"{match.site}: {match.instrument} is matched to {number}, a number the register gives "
            "to more than one row, so its terms and reports cannot be told apart"
        )
    terms = [
        row for row, _ in _read(root / "ez-terms.csv", EzTermsRow) if row.agreement_number == number
    ]
    reports = [
        row
        for row, _ in _read(root / "ez-annual-reports.csv", EzAnnualReport)
        if row.agreement_number == number
    ]
    return {
        "listed_name": ez.company_name,
        "agreement_number": number,
        "listed_date": ez.agreement_date,
        "rate_pct": terms[0].rate_real_property if len(terms) == 1 else None,
        "term_years": terms[0].term_real_property if len(terms) == 1 else None,
        "reports": [
            IncentiveAnnualReport(report_year=row.report_year, figures=_figures(row, _EZ_FIGURES))
            for row in sorted(reports, key=lambda r: r.report_year)
        ],
    }


def _county_newest_date(match: InstrumentMatch, root: Path) -> str | None:
    """The latest date on a row placed in the miss's county: how recent that county's rows are."""
    if match.register_name == "tif":
        dated = [(row.date, raw) for row, raw in _read(root / "tif.csv", TifRow)]
    elif match.register_name == "cra":
        dated = [(row.agreement_date, raw) for row, raw in _read(root / "cra.csv", CraRow)]
    else:
        dated = [(row.agreement_date, raw) for row, raw in _read(root / "ez.csv", EzRow)]
    return max((d for d, raw in dated if d and raw["network_county"] == match.county), default=None)


def _searched_fields(match: InstrumentMatch, root: Path, settings: Settings) -> dict[str, Any]:
    """What a miss was searched for, and where (see ``economics.local_incentives.search_hits``)."""
    adopted = str(_own_entry(match, settings).get("adopted", ""))
    return {
        "search_area": match.search_area,
        "search_text": match.search_text or None,
        "search_scope": match.search_scope,
        "search_county": match.county,
        "county_newest_date": _county_newest_date(match, root),
        "instrument_adopted": adopted if _ISO_DATE.fullmatch(adopted) else None,
    }


def _item(
    match: InstrumentMatch, root: Path, registers: dict[str, Any], settings: Settings
) -> LocalIncentiveItem:
    name = match.register_name
    pulled = registers[name] if name else {}
    first = _first_tax_year(match, settings) if match.status == "matched" else None
    return LocalIncentiveItem(
        instrument=match.instrument,
        register_kind=name,
        status=match.status,
        matched_on=match.matched_on,
        register_data_date=pulled.get("source_data_date"),
        exemption_first_tax_year=first[0] if first else None,
        exemption_first_tax_year_cite=first[1] if first else None,
        source_url=pulled.get("landing_page"),
        citation=Citation(
            source=f"data/reference/{DATASET_DIR}/{f'{name}.csv' if name else MATCH_FILE}",
            source_kind="reference",
            note=_FILED_NOTE,
        ),
        **(_matched_fields(match, root) if match.status == "matched" else {}),
        **(_searched_fields(match, root, settings) if match.status == "not_found" else {}),
    )


def export_local_incentives(settings: Settings | None = None) -> list[LocalIncentiveItem]:
    """The active site's reviewed instruments, in the match file's order; empty when it has none."""
    settings = settings or get_settings()
    root = dataset_dir(settings)
    if not root.is_dir():
        return []
    matches = [m for m in load_matches(root / MATCH_FILE) if m.site == settings.site]
    if not matches:
        return []
    registers = safe_load((root / "pull.yaml").read_text(encoding="utf-8"))["registers"]
    return [_item(match, root, registers, settings) for match in matches]
