"""The committed CRA / EZ / TIF dataset, and the reviewed match of site instruments to its rows.

:mod:`watermark.economics.connectors.odod_local_incentives` reads the state's registers. This
module scopes them to the network's counties, checks the reviewed match file against the pull, and
writes ``data/reference/odd-local-incentives/``.

The match file (``site-instruments.yaml``) is hand-authored: which row, if any, is a site's own
instrument is a judgement about names, dates and areas. It is re-tested on every pull. A
``matched`` entry whose row vanished or moved **refuses the write**; a ``not_found`` entry whose
search now returns something is reported for review and does not block, because the state catching
up is news and not a fault.
"""

from __future__ import annotations

import csv
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Literal, TypeVar

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from watermark.config import Settings, get_settings
from watermark.economics.connectors import odod_local_incentives as odod
from watermark.economics.connectors.odod_local_incentives import (
    CraRow,
    EzAnnualReport,
    EzRow,
    EzTermsRow,
    Register,
    RegisterPull,
    TifRow,
)
from watermark.yamlio import safe_load

DATASET_DIR = "odd-local-incentives"
MATCH_FILE = "site-instruments.yaml"

RowT = TypeVar("RowT", bound=CraRow | EzRow | TifRow)

MatchStatus = Literal["matched", "not_found", "not_expected", "outside_register"]


class MatchError(RuntimeError):
    """A reviewed match no longer describes the register."""


class InstrumentMatch(BaseModel):
    """One site instrument and what the state register says about it."""

    model_config = ConfigDict(extra="forbid")

    site: str
    instrument: str  # the id or title the site's own register uses
    instrument_file: str  # relative to data/
    register_name: Register | None = Field(default=None, alias="register")
    status: MatchStatus
    # matched: the row's identifying fields, exactly as the register prints them
    row: dict[str, str | int | float] = Field(default_factory=dict)
    matched_on: str | None = None
    # not_found: what was searched for. A name is searched statewide unless the party also holds
    # agreements elsewhere (Amazon), in which case only ``county`` can say anything.
    search_text: list[str] = Field(default_factory=list)
    search_scope: Literal["statewide", "county"] = "statewide"
    search_area: str | None = None
    area_rows_at_review: int | None = None
    county: str | None = None
    basis: str

    @model_validator(mode="after")
    def _shape(self) -> InstrumentMatch:
        if self.status == "matched" and not (self.row and self.matched_on and self.register_name):
            raise ValueError(f"{self.site}/{self.instrument}: a match names its row and its key")
        if self.status == "not_found" and not (
            self.register_name and self.county and (self.search_text or self.search_area)
        ):
            raise ValueError(f"{self.site}/{self.instrument}: a miss names what was searched")
        if (self.search_area is None) != (self.area_rows_at_review is None):
            raise ValueError(f"{self.site}/{self.instrument}: an area search records its row count")
        return self


class Registers(BaseModel):
    """One complete pull, before scoping."""

    model_config = ConfigDict(extra="forbid")

    cra: list[CraRow]
    cra_years: list[int | None]  # parallel to ``cra``
    ez: list[EzRow]
    ez_terms: list[tuple[int, EzTermsRow]]
    ez_reports: list[EzAnnualReport]
    tif: list[TifRow]
    pulls: dict[Register, RegisterPull]


def dataset_dir(settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    return settings.reference_dir / DATASET_DIR


def load_matches(path: Path) -> list[InstrumentMatch]:
    """The reviewed matches. A missing or empty file is an error: it would check nothing."""
    if not path.is_file():
        raise MatchError(f"the reviewed match file is missing: {path}")
    doc = safe_load(path.read_text(encoding="utf-8"))
    entries = doc.get("matches") if isinstance(doc, dict) else None
    if not isinstance(entries, list) or not entries:
        raise MatchError(f"the reviewed match file lists no `matches`: {path}")
    return [InstrumentMatch.model_validate(item) for item in entries]


def pull_registers(
    matches: Sequence[InstrumentMatch],
    *,
    counties: Sequence[str] | None = None,
    settings: Settings | None = None,
) -> Registers:
    """Pull all three registers, whole by default.

    ``counties`` narrows the request at the source; the committed dataset never uses it, because
    a county filter drops the rows the state filed with no county.
    """
    settings = settings or get_settings()
    network = odod.network_counties()
    cra, cra_pull = odod.fetch_cra(counties=counties, settings=settings)
    ez, ez_pull = odod.fetch_ez(counties=counties, settings=settings)
    tif, tif_pull = odod.fetch_tif(counties=counties, settings=settings)
    for pull in (cra_pull, ez_pull, tif_pull):
        if not pull.rows_returned and not counties:
            raise odod.OdodIncentivesError(f"the {pull.register_name} register came back empty")

    report_years = odod.fetch_cra_report_years(
        _years(odod.CRA_FIRST_REPORT_YEAR, cra_pull),
        counties=counties,
        settings=settings,
    )
    ez_years = _years(odod.EZ_FIRST_REPORT_YEAR, ez_pull)
    in_scope = [r.agreement_number for r in ez if r.agreement_number and _scoped(r, network)]
    terms = odod.fetch_ez_terms(in_scope, ez_years, settings=settings)

    dates = {r.agreement_number: r.agreement_date for r in ez}
    reports: list[EzAnnualReport] = []
    for number in sorted(_matched_ez_agreements(matches)):
        signed = int((dates.get(number) or str(odod.EZ_FIRST_REPORT_YEAR))[:4])
        reports += odod.fetch_ez_annual_reports(
            number, [year for year in ez_years if year >= signed], settings=settings
        )
    return Registers(
        cra=cra,
        cra_years=[report_years.get(row.key) for row in cra],
        ez=ez,
        ez_terms=terms,
        ez_reports=reports,
        tif=tif,
        pulls={"cra": cra_pull, "ez": ez_pull, "tif": tif_pull},
    )


def _years(first: int, pull: RegisterPull) -> list[int]:
    """Every report year from the register's first through its own data date."""
    return list(range(first, int(pull.data_date[:4] or first) + 1))


def _scoped(row: CraRow | EzRow | TifRow, network: Mapping[str, Any]) -> bool:
    """In the committed dataset: a network county's row, or one that no field can place."""
    county, basis = odod.place_row(row, network)
    return county is not None or basis == "none"


def _matched_ez_agreements(matches: Sequence[InstrumentMatch]) -> set[str]:
    return {
        str(m.row["agreement_number"])
        for m in matches
        if m.status == "matched" and m.register_name == "ez" and "agreement_number" in m.row
    }


# --- checking the reviewed matches ------------------------------------------------------------
def _rows(registers: Registers, name: Register) -> Sequence[CraRow | EzRow | TifRow]:
    if name == "cra":
        return registers.cra
    return registers.ez if name == "ez" else registers.tif


def _name_of(row: CraRow | EzRow | TifRow) -> str:
    return (row.project_name if isinstance(row, TifRow) else row.company_name) or ""


def find_row(registers: Registers, match: InstrumentMatch) -> CraRow | EzRow | TifRow:
    """The one register row a ``matched`` entry names. Any other count is an error."""
    assert match.register_name is not None
    return one_row(_rows(registers, match.register_name), match)


def one_row(rows: Sequence[RowT], match: InstrumentMatch) -> RowT:
    """The one row of ``rows`` that ``match.row`` identifies, from a pull or the committed CSV."""
    hits = [
        row
        for row in rows
        if all(getattr(row, field) == value for field, value in match.row.items())
    ]
    if len(hits) != 1:
        raise MatchError(
            f"{match.site}: {match.instrument} was matched to one {match.register_name} row, "
            f"{match.row}; this pull has {len(hits)}. Re-review {MATCH_FILE}."
        )
    return hits[0]


def search_hits(registers: Registers, match: InstrumentMatch) -> list[CraRow | EzRow | TifRow]:
    """Rows a ``not_found`` entry's name search returns now."""
    assert match.register_name is not None
    network = odod.network_counties()
    needles = [text.lower() for text in match.search_text]
    hits = []
    for row in _rows(registers, match.register_name):
        if not any(needle in _name_of(row).lower() for needle in needles):
            continue
        county, basis = odod.place_row(row, network)
        # A row no field can place is kept: it could be this county's.
        if match.search_scope == "county" and basis != "none" and county != match.county:
            continue
        hits.append(row)
    return hits


def _county_reports(registers: Registers, match: InstrumentMatch) -> bool:
    """Whether the register holds any row for the county a miss is about."""
    assert match.register_name is not None
    network = odod.network_counties()
    return any(
        odod.place_row(row, network)[0] == match.county
        for row in _rows(registers, match.register_name)
    )


def area_rows(registers: Registers, area_number: str) -> list[CraRow]:
    return [row for row in registers.cra if row.area_number == area_number]


def check_matches(registers: Registers, matches: Sequence[InstrumentMatch]) -> list[str]:
    """Re-test every reviewed entry. Raises on a lost match; returns the misses to re-review."""
    news: list[str] = []
    for match in matches:
        if match.status == "matched":
            find_row(registers, match)
        elif match.status == "not_found":
            if not _county_reports(registers, match):
                news.append(
                    f"{match.site}: the {match.register_name} register now holds no row for "
                    f"{match.county} County, so finding nothing there no longer says anything"
                )
            for row in search_hits(registers, match):
                news.append(
                    f"{match.site}: {match.instrument} was not on the register at review; "
                    f"a row now matches the search: {_name_of(row)!r}"
                )
            if match.search_area is not None:
                now = len(area_rows(registers, match.search_area))
                if now != match.area_rows_at_review:
                    news.append(
                        f"{match.site}: area {match.search_area} had "
                        f"{match.area_rows_at_review} rows at review and has {now} now"
                    )
    return news


# --- writing --------------------------------------------------------------------------------
_SCOPE_COLUMNS = ("network_county", "county_basis")


def _write_csv(path: Path, columns: Sequence[str], rows: Sequence[Mapping[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(columns), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: "" if v is None else v for k, v in row.items()})


def _scoped_dicts(
    rows: Sequence[CraRow | EzRow | TifRow],
    network: Mapping[str, Any],
    extra: Sequence[Mapping[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for i, row in enumerate(rows):
        if not _scoped(row, network):
            continue
        county, basis = odod.place_row(row, network)
        out.append(
            {
                "network_county": county,
                "county_basis": basis,
                **row.model_dump(),
                **(extra[i] if extra else {}),
            }
        )
    return out


def _sorted(rows: list[dict[str, Any]], *keys: str) -> list[dict[str, Any]]:
    """By ``keys``, then by the whole row, so the source's own order never reaches the file."""

    def token(value: Any) -> str:
        return "" if value is None else str(value)  # as ``_write_csv`` prints it: 0 is not blank

    return sorted(rows, key=lambda r: tuple(map(token, (*(r[k] for k in keys), *r.values()))))


def write_dataset(registers: Registers, out_dir: Path) -> list[Path]:
    """Write the scoped CSVs and the pull record. Deterministic for a given pull."""
    network = odod.network_counties()
    out_dir.mkdir(parents=True, exist_ok=True)

    cra = _sorted(
        _scoped_dicts(
            registers.cra, network, [{"annual_report_year": y} for y in registers.cra_years]
        ),
        "network_county",
        "area_number",
        "agreement_number",
        "company_name",
    )
    ez = _sorted(
        _scoped_dicts(registers.ez, network),
        "network_county",
        "agreement_number",
        "company_name",
        "organization",
    )
    tif = _sorted(
        _scoped_dicts(registers.tif, network),
        "network_county",
        "project_name",
        "date",
        "local_jurisdiction",
        "school_district",
        "expiration_date",
    )
    terms = _sorted(
        [{"report_year": year, **row.model_dump()} for year, row in registers.ez_terms],
        "agreement_number",
        "agreement_date",
        "school_district",
    )
    reports = [row.model_dump() for row in registers.ez_reports]

    tables: list[tuple[str, list[str], list[dict[str, Any]]]] = [
        ("cra.csv", [*_SCOPE_COLUMNS, *CraRow.model_fields, "annual_report_year"], cra),
        ("ez.csv", [*_SCOPE_COLUMNS, *EzRow.model_fields], ez),
        ("ez-terms.csv", ["report_year", *EzTermsRow.model_fields], terms),
        ("ez-annual-reports.csv", list(EzAnnualReport.model_fields), reports),
        ("tif.csv", [*_SCOPE_COLUMNS, *TifRow.model_fields], tif),
    ]
    paths = []
    for name, columns, rows in tables:
        _write_csv(out_dir / name, columns, rows)
        paths.append(out_dir / name)

    record = out_dir / "pull.yaml"
    record.write_text(
        yaml.safe_dump(
            _pull_record(registers, network, {"cra": cra, "ez": ez, "tif": tif}),
            sort_keys=False,
            allow_unicode=True,
            width=100,
        ),
        encoding="utf-8",
    )
    return [*paths, record]


def _pull_record(
    registers: Registers,
    network: Mapping[str, Mapping[str, Any]],
    scoped: Mapping[Register, list[dict[str, Any]]],
) -> dict[str, Any]:
    """What was pulled, whether it was complete, and how many rows each county holds."""
    views = {"cra": odod.CRA_VIEW, "ez": odod.EZ_VIEW, "tif": odod.TIF_VIEW}
    by_county = {name: Counter(r["network_county"] for r in rows) for name, rows in scoped.items()}
    return {
        "subject": "Ohio Department of Development local tax-incentive registers, network counties",
        "generated_by": "watermark local-incentives",
        "registers": {
            name: {
                "landing_page": views[name].landing_page,
                "workbook": views[name].workbook,
                "source_data_date": pull.data_date,
                "retrieved": (pull.retrieved_at or "")[:10] or None,
                "rows_statewide": pull.rows_returned,
                "workbook_count": pull.workbook_count,
                "workbook_count_of": pull.workbook_count_of,
                "comparable_count": pull.comparable_count,
                "shortfall": pull.shortfall,
                **(
                    {"shortfall_by_county": pull.shortfall_by_county}
                    if pull.shortfall_by_county
                    else {}
                ),
                "rows_committed": len(scoped[name]),
                "rows_without_a_county": sum(1 for r in scoped[name] if not r["network_county"]),
            }
            for name, pull in registers.pulls.items()
        },
        "cra_annual_report_years": {
            str(year or "not stated"): n
            for year, n in sorted(Counter(registers.cra_years).items(), key=lambda kv: kv[0] or 0)
        },
        # Every network county is listed, zeros included: a zero is what makes "nothing on the
        # register for this county" a statement about the register.
        "counties": {
            county: {
                "fips": entry["fips"],
                "sites": entry["sites"],
                **{name: counts[county] for name, counts in by_county.items()},
            }
            for county, entry in network.items()
        },
    }
