"""Ohio Department of Development — the local property-tax incentive registers (CRA / EZ / TIF).

Ohio's municipalities, townships and counties file their community reinvestment area (CRA)
agreements, enterprise zone (EZ) agreements and tax increment financing (TIF) projects with the
Department of Development, which publishes them as three Tableau workbooks linked from DataOhio.
There is no REST API. This module drives the same anonymous guest session a browser opens and
asks for the workbook's own **crosstab download** (the visualization's Options → Download
control), then reads the CSV it returns by **column header**.

Why not the plain ``<view>.csv`` URL? It exports whichever worksheet sorts first: a one-cell
"Data Date" for CRA, a one-cell record count for EZ. Only the TIF view happens to give rows.

Four source behaviours that return a plausible wrong answer rather than an error, each guarded:

* **An unknown filter name is ignored**, so a mistyped county filter returns the whole state. EZ's
  field really is named ``"County "`` with a trailing space. Every filtered pull checks that the
  rows that came back honour the filter.
* **The EZ view opens on report year 2021.** Agreements first reported later are simply missing.
  The list is pulled with the filter emptied, which selects every year.
* **EZ agreement terms sum across report years** unless exactly one is selected (a $4,000,000
  investment reads $44,000,000 over eleven years). Terms are pulled one report year at a time and
  the year the workbook says it applied is read back.
* **The CRA annual figures carry no year.** Each row's annual report year is recovered by asking
  which rows the workbook returns for each year.

Values are the source's own. A blank stays ``None`` and a zero stays ``0``. An exempted value is
an exempted value; the taxes "foregone" fields are what the local government filed, under the
state's own label, and nothing here converts one into the other.
"""

from __future__ import annotations

import csv
import io
import re
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from typing import Annotated, Any, Literal, TypeVar, cast

import httpx
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from watermark.config import Settings, get_settings
from watermark.connectors import CacheTrace, cached_get_traced
from watermark.sites import SITES, SiteProfile

CONNECTOR = "odod_local_incentives"

Register = Literal["cra", "ez", "tif"]


class OdodIncentivesError(RuntimeError):
    """The state's export is not what this connector asked for, so nothing is returned.

    Raised for a missing worksheet or column, a filter the workbook ignored, and a report year it
    did not apply. Each of those otherwise yields a full, well-formed, wrong table.
    """


# --- the three workbooks -------------------------------------------------------------------
class View(BaseModel):
    """One Tableau view and the worksheets read from it."""

    model_config = ConfigDict(frozen=True)

    workbook: str
    view: str
    landing_page: str


_LANDING = "https://data.ohio.gov/wps/portal/gov/data/view"
_CRA_PAGE = f"{_LANDING}/community-reinvestment-area-_cra_-company-tax-incentives"
_EZ_PAGE = f"{_LANDING}/enterprise-zone-_ez_-company-tax-incentives"
_TIF_PAGE = f"{_LANDING}/tax-increment-financing-_tif_-company-tax-incentives"

CRA_VIEW = View(
    workbook="DSA-LocalTaxIncentives-CRA_PROD", view="DSATaxIncentives-CRA", landing_page=_CRA_PAGE
)
EZ_VIEW = View(
    workbook="DSA-LocalTaxIncentives-EZPROD", view="DSATaxIncentives-EZ", landing_page=_EZ_PAGE
)
EZ_DETAIL_VIEW = View(
    workbook="DSA-LocalTaxIncentives-EZPROD",
    view="DSATaxIncentives-EZDrillThrough",
    landing_page=_EZ_PAGE,
)
TIF_VIEW = View(workbook="DSA-LocalTaxIncentives-TIF", view="DSATIF", landing_page=_TIF_PAGE)

_CRA_ROWS = "DSA Tax Incentives - CRA Drill Through-Export"
_CRA_DATE = "CRA Data Date"
_CRA_COUNT = "CRA Nbr of Records"
_EZ_ROWS = "DSA Tax Incentives - EZ-Export"
_EZ_DATE = "Data Date"
_EZ_COUNT = "#"
_EZ_TERMS = "DSA Tax Incentives - EZ Drill Through-Export"
_EZ_YEAR = "Report Year"
_EZ_TAX = "Tax Information"
_EZ_TIRC = "TIRC"
_TIF_ROWS = "DSA TIF-Export"
_TIF_DATE = "Refresh"
_TIF_MAP = "TIF Map"

# The filter captions. EZ's county caption carries a trailing space in the source workbook.
_COUNTY = "County"
_EZ_COUNTY = "County "
_CRA_YEAR = "Annual Report Year"
_AGREEMENT = "Agreement Number"

CRA_FIRST_REPORT_YEAR = 2015
EZ_FIRST_REPORT_YEAR = 2006


# --- typed rows ----------------------------------------------------------------------------
_NUMBER = re.compile(r"^-?\$?-?\d[\d,]*(\.\d+)?%?$")
_US_DATE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")


def _text(value: Any) -> Any:
    if isinstance(value, str):
        return value.strip() or None
    return value


def _number(value: Any) -> Any:
    """A figure as published: blank is ``None``, zero is ``0``, anything unreadable is an error.

    The refusal matters: a value such as ``~5`` or ``N/A`` in a money column has to be seen by a
    person, not dropped to ``None`` and read later as "the state left it blank".
    """
    value = _text(value)
    if not isinstance(value, str):
        return value
    if not _NUMBER.match(value):
        raise ValueError(f"not a number as the register formats one: {value!r}")
    bare = value.replace("$", "").replace(",", "").rstrip("%")
    number = float(bare)
    return int(number) if number.is_integer() else number


def _date(value: Any) -> Any:
    """``M/D/YYYY`` to ISO; blank is ``None``."""
    value = _text(value)
    if not isinstance(value, str):
        return value
    match = _US_DATE.match(value)
    if match:
        month, day, year = match.groups()
        return f"{year}-{int(month):02d}-{int(day):02d}"
    if re.match(r"^\d{4}-\d{2}-\d{2}$", value):
        return value
    raise ValueError(f"not a date as the register formats one: {value!r}")


Text = Annotated[str | None, BeforeValidator(_text)]
Number = Annotated[int | float | None, BeforeValidator(_number)]
IsoDate = Annotated[str | None, BeforeValidator(_date)]


class _Row(BaseModel):
    """A register row: each field names its source column with ``validation_alias``."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)


def _col(header: str) -> Any:
    return Field(default=None, validation_alias=header)


class CraRow(_Row):
    """One CRA agreement. Header spellings ("Permenant", "Foregone") are the source's."""

    area_number: Text = _col("Area Number")
    agreement_number: Text = _col("Agreement Number")
    company_name: Text = _col("Company Name")
    county: Text = _col("County")
    local_jurisdiction: Text = _col("Local Jurisdiction")
    community_type: Text = _col("Community Type")
    school_district: Text = _col("School District")
    agreement_date: IsoDate = _col("Agreement Date")
    agreement_expiration_date: IsoDate = _col("Agreement Expiration Date")
    school_compensation_agreement: Text = _col("School_Compensation_Agreement__C")
    revenue_sharing: Text = _col("Revenue Sharing")
    status: Text = _col("Status")
    real_property_term: Number = _col("Real Property Term")
    investment_acquisition: Number = _col("Investment: Acquisition")
    investment_improvements: Number = _col("Investment: Improvements")
    investment_new_construction: Number = _col("Investment: New Construction")
    investment_machinery_equipment: Number = _col("Investment: Machinery and Equipment")
    investment_furniture_fixtures: Number = _col("Investment: Furniture and Fixtures")
    investment_inventory: Number = _col("Investment: Inventory")
    exemptions_improvements: Number = _col("Exemptions: Improvements")
    exemptions_new_construction: Number = _col("Exemptions: New Construction")
    employed_at_site: Number = _col("Employed at Site")
    employed_in_ohio: Number = _col("Employed in Ohio")
    new_full_time_permanent: Number = _col("New Full Time: Permenant")
    new_full_time_temporary: Number = _col("New Full Time: Temporary")
    new_part_time_permanent: Number = _col("New Part Time: Permenant")
    new_part_time_temporary: Number = _col("New Part Time: Temporary")
    jobs_retained: Number = _col("Jobs Retained")
    job_creation_period: Number = _col("Job Creation Period")
    payroll_new_full_time_permanent: Number = _col("New Full Time Permenant - Payroll")
    payroll_new_full_time_temporary: Number = _col("New Full Time Temporary - Payroll")
    payroll_new_part_time_permanent: Number = _col("New Part Time Permenant - Payroll")
    payroll_new_part_time_temporary: Number = _col("New Part Time Temporary - Payroll")
    payroll_retained: Number = _col("Retained Payroll")
    # The local government's annual report. The export states no year on these; see
    # ``annual_report_year``.
    reported_fte_at_site: Number = _col("Total Full Time Equivalent employees at the project site")
    reported_new_fte_in_ohio: Number = _col("New Full Time Equivalent employees in Ohio")
    reported_new_fte_jobs_created: Number = _col("New Full Time Equivalent jobs created")
    reported_fte_jobs_retained: Number = _col("Full Time Equivalent jobs retained")
    reported_new_fte_payroll: Number = _col("New Full Time Equivalent jobs - payroll")
    reported_investment_real_property: Number = _col("Project Investment - Real Property")
    reported_investment_eligible_for_exemption: Number = _col(
        "Real property investment eligible for exemption"
    )
    reported_investment_personal_property: Number = _col("Project Investment - Personal Property")
    real_property_taxes_paid_previous_year: Number = _col(
        "Real Property Taxes Paid - Previous Year"
    )
    real_property_taxes_foregone_previous_year: Number = _col(
        "Real Property Taxes Foregone - Previous Year"
    )
    personal_property_taxes_paid_previous_year: Number = _col(
        "Personal Property Taxes Paid - Previous Year"
    )
    real_property_taxes_paid_total: Number = _col("Real Property Taxes Paid - Total")
    real_property_taxes_foregone_total: Number = _col("Real Property Taxes Foregone - Total")
    personal_property_taxes_paid_total: Number = _col("Personal Property Taxes Paid - Total")

    @property
    def key(self) -> tuple[str | None, str | None, str | None]:
        """What identifies an agreement: the number alone repeats across areas."""
        return (self.area_number, self.agreement_number, self.company_name)


class EzRow(_Row):
    """One enterprise zone agreement, as the register lists it."""

    zone_number: Text = _col("Zone Number")
    agreement_number: Text = _col("Agreement Number")
    company_name: Text = _col("Company Name")
    county: Text = _col("County ")
    organization: Text = _col("Organization")
    school_district: Text = _col("School District")
    agreement_date: IsoDate = _col("Agreement Date")


class EzTermsRow(_Row):
    """An EZ agreement's terms, as carried in one report year."""

    agreement_number: Text = _col("Agreement Number")
    school_district: Text = _col("School District")
    agreement_date: IsoDate = _col("Agreement Date")
    agreement_expiration_date: IsoDate = _col("Agreement Expiration Date")
    school_compensation_agreement: Text = _col("School  Compensation Agreement")
    revenue_sharing: Text = _col("Revenue Sharing")
    rate_real_property: Number = _col("Rate_Real_Property_Incentive__C")
    term_real_property: Number = _col("Term_Real_Property_Incentive__C")
    rate_investment_property: Number = _col("Rate_Investment_Property_Incentive__C")
    term_investment_property: Number = _col("Term_Investment_Property_Incentive__C")
    investment_acquisition: Number = _col("Investment_Acquisition__C")
    investment_improvement: Number = _col("Investment_Improvement__C")
    investment_new_construction: Number = _col("Investment_New_Construction__C")
    investment_machinery: Number = _col("Investment_Machinery__C")
    investment_furniture: Number = _col("Investment_Furniture__C")
    investment_inventory: Number = _col("Investment_Inventory__C")
    exemptions_improvement: Number = _col("Exemptions_Improvement__C")
    exemptions_new_construction: Number = _col("Exemptions_New_Construction__C")
    employed_at_site: Number = _col("Employed_At_Site__C")
    employed_in_ohio: Number = _col("Employed_In_Ohio__C")
    jobs_full_time_permanent: Number = _col("Jobs_Full_Time_Permenant__C")
    jobs_full_time_temporary: Number = _col("Jobs_Full_Time_Temporary__C")
    jobs_part_time_permanent: Number = _col("Jobs_Part_Time_Permenant__C")
    jobs_part_time_temporary: Number = _col("Jobs_Part_Time_Temporary__C")
    jobs_retained: Number = _col("Jobs_Retained__C")
    job_creation_period: Number = _col("Job_Creation_Period__C")
    payroll_full_time_permanent: Number = _col("Payroll_Full_Time_Permenant__C")
    payroll_full_time_temporary: Number = _col("Payroll_Full_Time_Temporary__C")


class EzAnnualReport(_Row):
    """One EZ agreement's annual report for one year. Labels are the source's ("forgone").

    ``cy`` and ``ytd`` are the source's own suffixes; it does not define them.
    """

    agreement_number: Text = None
    report_year: int
    tax_paid_cy_real_property: Number = _col("tax_paid_cy_real_property__c")
    tax_forgone_cy_real_property: Number = _col("tax_forgone_cy_real_property__c")
    tax_paid_ytd_real_property: Number = _col("tax_paid_ytd_real_property__c")
    tax_forgone_ytd_real_property: Number = _col("tax_forgone_ytd_real_property__c")
    tax_paid_cy_personal_property: Number = _col("tax_paid_cy_personal_property__c")
    tax_forgone_cy_personal_property: Number = _col("tax_forgone_cy_personal_property__c")
    tax_paid_ytd_personal_property: Number = _col("tax_paid_ytd_personal_property__c")
    tax_forgone_ytd_personal_property: Number = _col("tax_forgone_ytd_personal_property__c")
    project_investment_real_property: Number = _col("project_investment_real_property__c")
    total_investment_real_property: Number = _col("total_investment_real_property__c")
    project_investment_personal_property: Number = _col("project_investment_personal_property__c")
    total_investment_personal_property: Number = _col("total_investment_personal_property__c")
    site_employed: Number = _col("site_employed__c")
    ohio_employed: Number = _col("ohio_employed__c")
    agreement_ftp_created: Number = _col("agreement_ftp_created__c")
    agreement_ftp_payroll_created: Number = _col("agreement_ftp_payroll_created__c")
    agreement_ftp_payroll_retained: Number = _col("agreement_ftp_payroll_retained__c")
    agreement_ftp_retained: Number = _col("agreement_ftp_retained__c")
    tirc_recommendation: Text = _col("TIRC Recommendation")
    tirc_date: Text = _col("TIRC Date")


class TifRow(_Row):
    """One TIF project. The register carries no dollar figure of any kind."""

    project_name: Text = _col("Project Name")
    county: Text = _col("County")
    local_jurisdiction: Text = _col("Local Jurisdiction")
    school_district: Text = _col("School District")
    date: IsoDate = _col("Date")
    expiration_date: IsoDate = _col("Expiration Date")
    status: Text = _col("Status")
    type: Text = _col("Type")
    improvements: Text = _col("Improvements")
    tif_incentive_rate: Number = _col("TIF Incentive Rate")
    tif_incentive_term: Number = _col("TIF Incentive Term")
    parcel_tif: Text = _col("Parcel TIF")
    incentive_district_tif: Text = _col("Incentive District TIF")


RowT = TypeVar("RowT", bound=_Row)


class RegisterPull(BaseModel):
    """What one register returned, and the counts that say whether it returned everything."""

    model_config = ConfigDict(extra="forbid")

    register_name: Register
    data_date: str
    retrieved_at: str | None
    rows_returned: int
    counties_asked: list[str] | None = None  # None = the whole state
    workbook_count: int | None = None  # the workbook's own tally, where it shows one
    workbook_count_of: str | None = None
    comparable_count: int | None = None  # the same tally taken over the returned rows
    shortfall_by_county: dict[str, int] = Field(default_factory=dict)

    @property
    def shortfall(self) -> int | None:
        if self.workbook_count is None or self.comparable_count is None:
            return None
        return self.workbook_count - self.comparable_count


# --- the guest session ----------------------------------------------------------------------
_WINDOW = '{"w":1400,"h":1500}'


def _find(node: Any, key: str) -> Any:
    """First value under ``key`` anywhere in a command response (its nesting is not documented)."""
    if isinstance(node, dict):
        if key in node:
            return node[key]
        children: Iterable[Any] = node.values()
    elif isinstance(node, list):
        children = node
    else:
        return None
    for child in children:
        found = _find(child, key)
        if found is not None:
            return found
    return None


def _export(
    view: View, filters: Mapping[str, str], sheets: Sequence[str], settings: Settings
) -> dict[str, Any]:
    """Open a guest session on ``view`` with ``filters`` and download the named worksheets."""
    base = settings.odod_tableau_base_url.rstrip("/")
    site = settings.odod_tableau_site
    params = {":embed": "y", ":showVizHome": "no", **filters}
    root = f"{base}/vizql/t/{site}/w/{view.workbook}/v/{view.view}"
    with httpx.Client(timeout=settings.econ_request_timeout_s, follow_redirects=True) as client:

        def post(path: str, **kwargs: Any) -> httpx.Response:
            resp = client.post(f"{root}/{path}", **kwargs)
            resp.raise_for_status()
            return resp

        def command(name: str, **fields: str) -> Any:
            form = {key: (None, value) for key, value in fields.items()}
            return post(f"sessions/{sid}/commands/tabsrv/{name}", files=form).json()

        landing = client.get(f"{base}/t/{site}/views/{view.workbook}/{view.view}", params=params)
        landing.raise_for_status()
        config = post(
            "startSession/viewing",
            params={**params, ":redirect": "auth"},
            headers={"Accept": "application/json"},
        ).json()
        sid = config["sessionid"]
        boot = {
            "sheet_id": config.get("sheetId") or view.view,
            "worksheetPortSize": _WINDOW,
            "dashboardPortSize": _WINDOW,
            "clientDimension": _WINDOW,
            "renderMapsClientSide": "true",
            "isBrowserRendering": "true",
            "browserRenderingThreshold": "100",
            "formatDataValueLocally": "false",
            "locale": "en_US",
            "language": "en",
            "verboseMode": "false",
            ":session_feature_flags": "{}",
            "keychain_version": "1",
        }
        # The filters travel in here. Without it the session opens on the workbook's defaults
        # and still answers, statewide.
        if config.get("showParams"):
            boot["showParams"] = config["showParams"]
        elif filters:
            raise OdodIncentivesError(f"{view.view}: the session carried no filter state")
        post(f"bootstrapSession/sessions/{sid}", data=boot)

        dialog = command("export-crosstab-server-dialog", thumbnailUris="{}")
        offered = {
            item["sheetName"]: item["sheetdocId"]
            for item in _find(dialog, "thumbnailSheetPickerItems") or []
        }
        out: dict[str, Any] = {}
        for sheet in sheets if offered else ():
            if sheet not in offered:
                raise OdodIncentivesError(
                    f"{view.view}: worksheet {sheet!r} is not offered; have {sorted(offered)}"
                )
            result = command(
                "export-crosstab-to-csvserver",
                sheetdocId=offered[sheet],
                useTabs="false",
                sendNotifications="true",
            )
            key = _find(result, "resultKey")
            if not key:
                raise OdodIncentivesError(f"{view.view}: export of {sheet!r} returned no file")
            download = client.get(
                f"{root}/tempfile/sessions/{sid}/",
                params={"key": key, "keepfile": "yes", "attachment": "yes"},
            )
            download.raise_for_status()
            text = download.content.decode("utf-8-sig")
            out[sheet] = list(csv.reader(io.StringIO(text, newline="")))
    return {"sheets": out}


def _pull(
    view: View, filters: Mapping[str, str], sheets: Sequence[str], settings: Settings
) -> tuple[dict[str, list[list[str]]], CacheTrace]:
    """The named worksheets, through the shared cache. An empty selection is an empty dict."""
    params = {
        "connector": CONNECTOR,
        "workbook": view.workbook,
        "view": view.view,
        "filters": dict(filters),
        "sheets": list(sheets),
    }
    payload, trace = cached_get_traced(
        CONNECTOR,
        params,
        lambda: _export(view, filters, sheets, settings),
        cache_dir=settings.econ_cache_dir,
        offline=settings.econ_offline,
        fixtures_dir=settings.econ_fixtures_dir,
    )
    found = cast("dict[str, list[list[str]]]", payload["sheets"])
    if not found and not filters:
        raise OdodIncentivesError(f"{view.view}: the unfiltered view offered no worksheet")
    return found, trace


# --- reading a worksheet ---------------------------------------------------------------------
def _records(model: type[RowT], table: list[list[str]]) -> list[RowT]:
    """Rows as ``model``, selected by header name. A column the source dropped is an error."""
    if not table:
        return []
    header, *body = table
    wanted = {
        str(field.validation_alias)
        for field in model.model_fields.values()
        if field.validation_alias is not None
    }
    missing = sorted(wanted - set(header))
    if missing:
        raise OdodIncentivesError(f"{model.__name__}: the export has no column {missing}")
    index = {name: header.index(name) for name in wanted}
    return [
        model.model_validate({name: row[at] for name, at in index.items()}) for row in body if row
    ]


def _cell(sheets: dict[str, list[list[str]]], sheet: str) -> str:
    """A one-cell worksheet's value."""
    table = sheets.get(sheet) or []
    values = [cell.strip() for row in table for cell in row if cell.strip()]
    if len(values) != 1:
        raise OdodIncentivesError(f"worksheet {sheet!r} is not a single value: {values[:5]}")
    return values[0]


def _pairs(table: list[list[str]]) -> dict[str, str]:
    """A label/value worksheet (``Tax Information``, ``Report Year``) as a dict."""
    return {row[0].strip(): row[1] for row in table if len(row) >= 2 and row[0].strip()}


def _require_counties(rows: Iterable[CraRow | EzRow | TifRow], counties: Sequence[str]) -> None:
    """Refuse a county-filtered pull whose rows are not all from those counties."""
    strays = sorted({row.county or "(blank)" for row in rows} - set(counties))
    if strays:
        raise OdodIncentivesError(
            f"asked for {sorted(counties)} but rows came back for {strays}: the workbook "
            "ignored the county filter"
        )


def _county_filter(caption: str, counties: Sequence[str] | None) -> dict[str, str]:
    return {caption: ",".join(counties)} if counties else {}


# --- the three registers ---------------------------------------------------------------------
def fetch_cra(
    *, counties: Sequence[str] | None = None, settings: Settings | None = None
) -> tuple[list[CraRow], RegisterPull]:
    """Every CRA agreement on the register (or in ``counties``), one row per agreement."""
    settings = settings or get_settings()
    sheets, trace = _pull(
        CRA_VIEW,
        _county_filter(_COUNTY, counties),
        (_CRA_ROWS, _CRA_DATE, _CRA_COUNT),
        settings,
    )
    rows = _records(CraRow, sheets.get(_CRA_ROWS, []))
    if counties:
        _require_counties(rows, counties)
    repeated = [key for key, n in Counter(row.key for row in rows).items() if n > 1]
    if repeated:
        raise OdodIncentivesError(f"CRA agreements are no longer unique: {repeated[:3]}")
    return rows, RegisterPull(
        register_name="cra",
        data_date=_date(_cell(sheets, _CRA_DATE)) if sheets else "",
        retrieved_at=trace.fetched_at,
        rows_returned=len(rows),
        counties_asked=list(counties) if counties else None,
        workbook_count=int(_cell(sheets, _CRA_COUNT).replace(",", "")) if sheets else 0,
        workbook_count_of="distinct agreement numbers",
        comparable_count=len({row.agreement_number for row in rows}),
    )


def fetch_cra_report_years(
    years: Sequence[int],
    *,
    counties: Sequence[str] | None = None,
    settings: Settings | None = None,
) -> dict[tuple[str | None, str | None, str | None], int]:
    """Which annual report year the workbook files each CRA agreement's figures under.

    An agreement missing from the result carries no year at the source. One appearing under two
    years means the filter was ignored (every year would then return every row), so it refuses.
    """
    settings = settings or get_settings()

    def one(year: int) -> list[CraRow]:
        filters = {**_county_filter(_COUNTY, counties), _CRA_YEAR: str(year)}
        sheets, _ = _pull(CRA_VIEW, filters, (_CRA_ROWS,), settings)
        return _records(CraRow, sheets.get(_CRA_ROWS, []))

    out: dict[tuple[str | None, str | None, str | None], int] = {}
    with ThreadPoolExecutor(settings.odod_max_sessions) as pool:
        for year, rows in zip(years, pool.map(one, years), strict=True):
            for row in rows:
                if row.key in out:
                    raise OdodIncentivesError(
                        f"CRA agreement {row.key} came back for report years {out[row.key]} and "
                        f"{year}: the workbook ignored the report-year filter"
                    )
                out[row.key] = year
    return out


def fetch_ez(
    *, counties: Sequence[str] | None = None, settings: Settings | None = None
) -> tuple[list[EzRow], RegisterPull]:
    """Every EZ agreement on the register, across all report years.

    The completeness tally comes from the newest report year, because the workbook's own ``#``
    counts agreement-years when several are selected and agreements when one is.
    """
    settings = settings or get_settings()
    base = _county_filter(_EZ_COUNTY, counties)
    sheets, trace = _pull(EZ_VIEW, {**base, _EZ_YEAR: ""}, (_EZ_ROWS, _EZ_DATE), settings)
    rows = _ez_rows(sheets)
    if counties:
        _require_counties(rows, counties)
    data_date = _date(_cell(sheets, _EZ_DATE)) if sheets else ""
    count: int | None = None
    comparable: int | None = None
    if data_date:
        year = data_date[:4]
        newest, _ = _pull(EZ_VIEW, {**base, _EZ_YEAR: year}, (_EZ_ROWS, _EZ_COUNT), settings)
        if newest:
            count = int(_cell(newest, _EZ_COUNT).replace(",", ""))
            comparable = len(_ez_rows(newest))
    return rows, RegisterPull(
        register_name="ez",
        data_date=data_date,
        retrieved_at=trace.fetched_at,
        rows_returned=len(rows),
        counties_asked=list(counties) if counties else None,
        workbook_count=count,
        workbook_count_of=f"agreements in report year {data_date[:4]}" if count else None,
        comparable_count=comparable,
    )


def _ez_rows(sheets: dict[str, list[list[str]]]) -> list[EzRow]:
    """The EZ list without the "Grand Total" line the crosstab prints as its first row."""
    table = sheets.get(_EZ_ROWS, [])
    if table:
        table = [table[0], *(row for row in table[1:] if row and row[0] != "Grand Total")]
    return _records(EzRow, table)


def _applied_year(sheets: dict[str, list[list[str]]], year: int) -> None:
    """Confirm the workbook reports on ``year`` alone (its header row prints the years shown)."""
    table = sheets.get(_EZ_YEAR, [])
    shown = [cell.strip() for cell in (table[1] if len(table) > 1 else []) if cell.strip()]
    if shown != [str(year)]:
        raise OdodIncentivesError(
            f"asked for EZ report year {year}, the workbook shows {shown}: its terms would be "
            "summed over years"
        )


def fetch_ez_terms(
    agreement_numbers: Sequence[str], years: Sequence[int], *, settings: Settings | None = None
) -> list[tuple[int, EzTermsRow]]:
    """Each agreement's terms from its **latest** report year, as ``(report_year, terms)``."""
    settings = settings or get_settings()
    wanted = sorted(set(agreement_numbers))
    if not wanted:
        return []
    newest_first = sorted(years, reverse=True)

    def one(year: int) -> list[EzTermsRow]:
        filters = {_AGREEMENT: ",".join(wanted), _EZ_YEAR: str(year)}
        sheets, _ = _pull(EZ_DETAIL_VIEW, filters, (_EZ_TERMS, _EZ_YEAR), settings)
        if not sheets:
            return []
        _applied_year(sheets, year)
        rows = _records(EzTermsRow, sheets.get(_EZ_TERMS, []))
        strays = {row.agreement_number for row in rows} - set(wanted)
        if strays:
            raise OdodIncentivesError(
                f"unrequested EZ agreements came back: {sorted(map(str, strays))[:3]}"
            )
        return rows

    latest: dict[str | None, list[tuple[int, EzTermsRow]]] = {}
    with ThreadPoolExecutor(settings.odod_max_sessions) as pool:
        for year, rows in zip(newest_first, pool.map(one, newest_first), strict=True):
            for number in {row.agreement_number for row in rows} - set(latest):
                latest[number] = [(year, row) for row in rows if row.agreement_number == number]
    return [item for number in sorted(latest, key=str) for item in latest[number]]


def fetch_ez_annual_reports(
    agreement_number: str, years: Sequence[int], *, settings: Settings | None = None
) -> list[EzAnnualReport]:
    """One agreement's annual reports: taxes paid and forgone as filed, year by year.

    Asked for a single agreement because these worksheets aggregate over whatever is selected.
    A year the register has no report for is left out; a report with blank figures is kept.
    """
    settings = settings or get_settings()
    out: list[EzAnnualReport] = []
    for year in sorted(years):
        filters = {_AGREEMENT: agreement_number, _EZ_YEAR: str(year)}
        sheets, _ = _pull(
            EZ_DETAIL_VIEW, filters, (_EZ_TAX, _EZ_YEAR, _EZ_TIRC, _EZ_TERMS), settings
        )
        if not sheets:
            continue
        _applied_year(sheets, year)
        numbers = [row.agreement_number for row in _records(EzTermsRow, sheets[_EZ_TERMS])]
        if numbers != [agreement_number]:
            raise OdodIncentivesError(
                f"EZ annual report for {agreement_number} covers {numbers}: figures would be summed"
            )
        figures = {**_pairs(sheets[_EZ_TAX]), **_pairs(sheets[_EZ_YEAR])}
        tirc = sheets[_EZ_TIRC]
        if len(tirc) > 1:
            figures |= dict(zip(tirc[0], tirc[1], strict=False))
        out.append(_annual_report(agreement_number, year, figures))
    return out


def _annual_report(number: str, year: int, figures: Mapping[str, str]) -> EzAnnualReport:
    aliases = {
        str(field.validation_alias)
        for field in EzAnnualReport.model_fields.values()
        if field.validation_alias is not None
    }
    missing = sorted(aliases - set(figures) - {"TIRC Recommendation", "TIRC Date"})
    if missing:
        raise OdodIncentivesError(f"the EZ annual report has no line {missing}")
    return EzAnnualReport.model_validate(
        {
            "agreement_number": number,
            "report_year": year,
            **{key: value for key, value in figures.items() if key in aliases},
        }
    )


def fetch_tif(
    *, counties: Sequence[str] | None = None, settings: Settings | None = None
) -> tuple[list[TifRow], RegisterPull]:
    """Every TIF project on the register. The tally is the workbook's own county map."""
    settings = settings or get_settings()
    sheets, trace = _pull(
        TIF_VIEW,
        _county_filter(_COUNTY, counties),
        (_TIF_ROWS, _TIF_DATE, _TIF_MAP),
        settings,
    )
    rows = _records(TifRow, sheets.get(_TIF_ROWS, []))
    if counties:
        _require_counties(rows, counties)
    tally = {
        row[0].strip(): int(row[1].replace(",", ""))
        for row in sheets.get(_TIF_MAP, [])[1:]
        if len(row) > 1
    }
    exported = Counter(row.county or "" for row in rows)
    return rows, RegisterPull(
        register_name="tif",
        data_date=_date(_cell(sheets, _TIF_DATE)) if sheets else "",
        retrieved_at=trace.fetched_at,
        rows_returned=len(rows),
        counties_asked=list(counties) if counties else None,
        workbook_count=sum(tally.values()),
        workbook_count_of="projects on the workbook's county map",
        comparable_count=len(rows),
        shortfall_by_county={
            name or "(blank)": n - exported[name]
            for name, n in tally.items()
            if n != exported[name]
        },
    )


# --- scope: the network's counties -----------------------------------------------------------
_OHIO_FIPS = "39"
CountyBasis = Literal["county", "area-number-prefix", "none"]


def network_counties(
    profiles: Mapping[str, SiteProfile] | None = None,
) -> dict[str, dict[str, Any]]:
    """The Ohio counties holding a registered site: ``{county: {"fips": .., "sites": [..]}}``.

    Read off ``watermark.sites.SITES``, so registering a site widens the committed dataset on its
    next regeneration with no edit here.
    """
    out: dict[str, dict[str, Any]] = {}
    for slug, profile in (profiles or SITES).items():
        if not profile.rsei_fips.startswith(_OHIO_FIPS):
            continue
        name = profile.county_name.split(" County")[0].strip()
        entry = out.setdefault(name, {"fips": profile.rsei_fips, "sites": []})
        entry["sites"].append(slug)
    return dict(sorted(out.items()))


def place_row(
    row: CraRow | EzRow | TifRow, counties: Mapping[str, Mapping[str, Any]]
) -> tuple[str | None, CountyBasis]:
    """The network county a row belongs to, and what says so.

    Some rows carry no county. A CRA area number starts with its county's three-digit code, which
    places those; a TIF row has nothing equivalent and stays unplaced.
    """
    if row.county:
        return (row.county if row.county in counties else None, "county")
    if isinstance(row, CraRow) and row.area_number:
        prefix = _OHIO_FIPS + row.area_number[:3]
        for name, entry in counties.items():
            if entry["fips"] == prefix:
                return name, "area-number-prefix"
        return None, "area-number-prefix"
    return None, "none"
