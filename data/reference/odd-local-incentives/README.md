# Ohio local property-tax incentive registers (CRA, enterprise zone, TIF)

What Ohio's local governments have filed with the **Ohio Department of Development** about three
property-tax instruments: community reinvestment area (CRA) agreements, enterprise zone (EZ)
agreements, and tax increment financing (TIF) projects. Scoped to the counties that hold a site on
this network. Regenerate with `watermark local-incentives`.

These are local instruments. The State's own awards (job-creation credits, the data-center sales-tax
exemption) are a different export, in [`../odd/`](../odd/README.md).

**An exempted value is an exempted value.** Nothing here converts one into tax forgone. Where a file
carries a tax paid or forgone figure, the local government filed it and the State published it under
that label.

The three registers also carry the impact study's **fiscal baseline** (#2419,
`watermark.site.study_baseline`): how many deals of each kind are on file for a site's county,
shown for the place whether or not a project is disclosed there. It is keyed on the county FIPS
code in [`pull.yaml`](pull.yaml), counts rows, and prints no dollar figure.

## Files

| File | One row is | Rows |
|---|---|---|
| [`cra.csv`](cra.csv) | a CRA agreement, with its terms and last annual report | 612 |
| [`ez.csv`](ez.csv) | an EZ agreement, as the register lists it | 447 |
| [`ez-terms.csv`](ez-terms.csv) | an EZ agreement's rate, term, investment and jobs, from its latest report year | 436 |
| [`ez-annual-reports.csv`](ez-annual-reports.csv) | one year's report on an EZ agreement matched to a network site | 2 |
| [`tif.csv`](tif.csv) | a TIF project | 1,809 |
| [`pull.yaml`](pull.yaml) | what was pulled, the completeness counts, and rows per county | n/a |
| [`site-instruments.yaml`](site-instruments.yaml) | the reviewed match of each site's instrument to a row (hand-authored) | 12 |

Blank means the source is blank. `0` means the source says zero. Dates are rewritten as ISO and
money is stripped of `$` and commas; nothing else is changed. Column names are the source's headers
in lower case with its typos fixed; the header each one is read from is its `validation_alias` in
`watermark.economics.connectors.odod_local_incentives`.

## Source and route

The registers are Tableau workbooks on the State's public server, linked from three DataOhio pages.

| Register | Workbook / view | Data date | Rows statewide |
|---|---|---|---|
| [CRA](https://data.ohio.gov/wps/portal/gov/data/view/community-reinvestment-area-_cra_-company-tax-incentives) | `DSA-LocalTaxIncentives-CRA_PROD` / `DSATaxIncentives-CRA` | 2026-12-17 | 1,219 |
| [EZ](https://data.ohio.gov/wps/portal/gov/data/view/enterprise-zone-_ez_-company-tax-incentives) | `DSA-LocalTaxIncentives-EZPROD` / `DSATaxIncentives-EZ` and `…-EZDrillThrough` | 2026-12-23 | 765 |
| [TIF](https://data.ohio.gov/wps/portal/gov/data/view/tax-increment-financing-_tif_-company-tax-incentives) | `DSA-LocalTaxIncentives-TIF` / `DSATIF` | 2026-12-23 | 2,828 |

There is no API. The connector opens the anonymous guest session a browser would and asks for the
workbook's own crosstab download, the control the DataOhio pages point guests to.

The shorter route, `<view>.csv`, exports whichever worksheet sorts first, and was checked first:

| URL | What comes back |
|---|---|
| `DSATaxIncentives-CRA.csv` | one cell: the data date |
| `DSATaxIncentives-CRADrillThrough.csv` | 1,219 agreements, names and dates only, no figures |
| `DSATaxIncentives-EZ.csv` | one cell: 516, the record count for report year 2021 |
| `DSATaxIncentives-EZDrillThrough.csv` | blank |
| `DSATIF.csv` | all 2,828 TIF rows |

### Four ways the source gives a wrong answer without an error

Each is checked on every pull, and a failed check stops it.

1. **A filter name the workbook does not know is ignored**, and the whole state comes back. County
   filters do work on all three, but the EZ field is named `County` with a trailing space.
2. **The EZ view opens on report year 2021.** It shows 516 agreements; all years together hold 765.
   Springfield's 2024 agreement is not in the default view.
3. **EZ terms add up across report years** unless one year is selected. Agreement 003-17-01 reads
   $44,000,000 over eleven years and $4,000,000 in any one of them.
4. **CRA annual figures carry no year.** `annual_report_year` is recovered by asking for each year
   in turn. Statewide, 944 rows answer to **2022**, 3 to 2025 and 272 to none. Every CRA tax
   figure in this folder is therefore a 2022 report, whatever today's date is.

### Is the pull complete?

| Register | Workbook's own count | Same count over the rows pulled |
|---|---|---|
| CRA | 379 distinct agreement numbers | 379 |
| EZ | 739 agreements in report year 2026 | 739 |
| TIF | 2,836 projects on the county map | 2,828 |

The CRA count is over agreement numbers, which repeat between areas, so it would not notice one lost
row with a shared number; the separate drill-through view returns the same 1,219. The eight missing
TIF projects are in Ashtabula, Clermont, Hamilton, Summit and Van Wert counties. They are probably
rows with identical display fields that the crosstab merges [inference]. Summit and Van Wert are
network counties, so "no such TIF" cannot be read as firmly there.

## Scope

The registers are pulled statewide and then cut to the Ohio counties of the sites registered in
`watermark.sites.SITES`, by each profile's `county_name` and `rsei_fips`. **Registering a site
widens this folder on its next regeneration, with no code change.** Fort Wayne is in Indiana and
contributes no county.

`network_county` is the county a row was filed under here, and `county_basis` says why:

- `county`: the source names it.
- `area-number-prefix`: the source left the county blank and the CRA area number starts with that
  county's three-digit code. Ten rows.
- `none`: a TIF row with no county. Nothing on it can place it, so all 16 are kept, unplaced.

[`pull.yaml`](pull.yaml) lists every network county, including those with zero rows.

## What the registers do not publish

- **CRA exemption percentage.** The workbook shows it one agreement at a time and leaves it out of
  the export. `real_property_term` is there; the rate is not.
- **Any dollar figure for a TIF.** Rate, term, dates, status and purpose only.
- **An ordinance or resolution number.** Some TIF names include one.
- **CRA areas as such.** The CRA register lists agreements. A designated area with none, or a
  pre-July-1994 area whose exemptions are claimed by application, does not appear.
- **When a local government filed**, or whether a missing instrument is late, exempt from filing or
  refused.
- **A data dictionary.** `cy` and `ytd` in the EZ tax fields are the source's undefined suffixes.
  The source prints `site_employed` for Springfield's agreement as 180,000 beside a 100-job
  commitment; it is kept as printed and should not be used as a headcount.

An EZ `agreement_number` is not unique. Fifteen repeat in `ez.csv`: some list one agreement twice
under different organizations, others give one number to two companies. Join to `ez-terms.csv` on
number, date and school district, and treat the terms of a repeated number as possibly summed.

## What they say about the network's campuses

Reviewed 2026-12-23. Evidence and searches are in [`site-instruments.yaml`](site-instruments.yaml).

| Site | Instrument | On the register? |
|---|---|---|
| springfield | Enterprise zone agreement, Ord. 24-341 | **Yes**: EZ `046-24-001`, on company, city and date. 100% for 15 years. 2025 report: $90,671 real property tax paid, $0 forgone |
| wilmington | Southwest Connector TIF No. 1, Ord. O-25-78 | **Yes**, on name, date, rate and term. 100% for 30 years |
| sandusky | Perkins Township TIF, Res. 2023-214 | **Yes**, on party name and date (weaker). 100% for 30 years |
| lima | County CRA agreement, area 003-99003-396 | No row for the area or the company |
| bowling-green | County CRA agreement, Res. 23-01249 | No row for the company; no area number to search |
| sidney | CRA agreement, Res. 80-25 | No row; its area lists three other companies |
| troy-piqua | TIF, Ord. O-18-25 | No row |
| urbana | CRA area only, no agreement | Not expected |
| fort-wayne | Indiana abatement | Not covered |

"No row" is a fact about the register on its data date. Why a row is absent is `[open]`.

<!-- catalog:begin (generated by `watermark catalog render`; do not edit inside) -->

**Cataloged datasets** — generated from `data/catalog/reference/`; run `watermark catalog render --apply` after editing an entry.

### `odd-local-incentives` — Ohio Department of Development — Local Tax-Incentive Registers (CRA / Enterprise Zone / TIF), network counties

Source: Ohio Department of Development — Community Reinvestment Area, Enterprise Zone and Tax Increment Financing registers, public DataOhio Tableau workbooks (site DOPPUB) · License: Public records (Ohio state government open data) · Access: public · Site scope: state:OH · Refresh: on-demand, last 2026-12-23

Regenerate: `watermark local-incentives`

| file | type | lfs |
| --- | --- | --- |
| `reference/odd-local-incentives/cra.csv` | text/csv | no |
| `reference/odd-local-incentives/ez.csv` | text/csv | no |
| `reference/odd-local-incentives/ez-terms.csv` | text/csv | no |
| `reference/odd-local-incentives/ez-annual-reports.csv` | text/csv | no |
| `reference/odd-local-incentives/tif.csv` | text/csv | no |
| `reference/odd-local-incentives/pull.yaml` | application/x-yaml | no |

### `odd-local-incentives-matches` — Reviewed match of network incentive instruments to Ohio's CRA / EZ / TIF registers

Source: Hand-reviewed comparison of each site's committed incentive-instrument record with the Ohio Department of Development registers · License: Project-authored; cites public records · Access: public · Site scope: state:OH · Refresh: on-demand, last 2026-12-23

| file | type | lfs |
| --- | --- | --- |
| `reference/odd-local-incentives/site-instruments.yaml` | application/x-yaml | no |

<!-- catalog:end -->
