"""The study's PLACE BASELINES (#2419) — what the record says about a place, project or not.

Seven of the study's fifteen chapters are project screens: with no disclosed project they read
``na`` and say nothing. That is honest about the screen, and it left the study silent about the
place, which has a water supply, a receiving stream and an air shed whatever is proposed there.
A baseline answers the other question each of those chapters was asking: what is the state of
this place now, from records that exist regardless of any project?

Three rules, each enforced here or in the model and not left to convention:

- **A baseline never reads the facility.** :func:`build_study_baselines` takes the bundle's
  feed payloads, with ``facility`` removed, and the site's :class:`PlaceRecords`: committed
  records keyed to the place that are not bundle feeds. It is the same for a site with a
  project, a site without one, and a site whose project ended. A composer that reached for
  the ``facility`` feed would be a project screen under another name, and a test builds every
  baseline with that feed present and absent and requires the two to be equal.
- **A baseline never moves a verdict.** It rides beside the chapter model on the
  ``impact-study`` row (:class:`~watermark.site.feeds.StudyBaseline`). The chapter's status,
  the ``na`` watch state and the ``inquiry`` readiness domain read the model alone.
- **No fabricated baseline.** A chapter gets a block only once a baseline is DEFINED for it
  here. A defined baseline whose record is thin at a site is a ``gap`` in the three-line gap
  grammar. A chapter with no definition ships no block: that absence means "not built yet",
  and must never be dressed as a gap, because several of the records a later baseline will
  read are already committed and simply not wired in. Saying they are missing would be false.

Composed in Python only, like :mod:`watermark.site.study_modules`. There is no ``study.ts``
mirror; the frontend renders the block as shipped.

Six baselines are defined today.

``air`` reads the county's Toxics Release Inventory rows in the ``rsei`` feed. It replaces a
render-time read of the same feed that the frontend's Watch panel made for itself, which showed
only where no project was disclosed and carried no tag or citation of its own.

``water-supply`` reads the county's entries in Ohio's register of large water withdrawals
(``data/reference/ohio-water-withdrawal/<county>.yaml``): who is registered to take water from
the ground and the streams, and what they reported taking. ⚠️ The register is keyed by state
AND county. Fort Wayne sits in Allen County, Indiana, whose name resolves to the same file as
Allen County, Ohio; :func:`load_place_records` refuses a register whose state is not the
site's, and a test pins that Fort Wayne reads a gap and never Lima's county.

``groundwater`` reads the county's census of logged water wells
(``data/reference/ohio-waterwells/<county>.csv``): how many wells are on file, how deep they
go, where the water stood when each was finished, and which aquifer materials they tap. The
same state gate applies, and a census whose rows name any other county is treated as absent.
Its counts are ``[verified]`` and its medians ``[inference]``, the tag
:mod:`watermark.hydrology.aquifer` gives the same statistic: a log states one well on one day,
and a median across decades of them characterizes a water table that no log states.

``stormwater`` reads the rain the place gets: NOAA's Atlas 14 design-storm table and NASA
POWER's climate average, each a point query at the site's own registered coordinate
(``corridor_ddf_relpath`` / ``climatology_relpath``). Both are federal products keyed by
latitude and longitude, so there is no state gate; the guard is the point itself. A file whose
recorded point is not the site's is treated as absent. A site with the average and no storm
table says so beside the figure it has.

``heat`` reads how low the streams here run: USGS's published low-flow statistics (SIR
2024-5075, appendix 1, table 1.1) for the stream gages registered on the site's profile. The
key is the gage number, which no two streams share, so there is no name to confuse. The report
covers Ohio gages, and not all of them: a registered gage it leaves out is named in a caveat,
and a site none of whose gages it lists reads a gap that says so. The figures are the
publisher's own strings.

``fiscal`` reads the local property-tax deals already filed for the county: the Ohio
Department of Development's community reinvestment area, enterprise zone and tax increment
financing registers (``data/reference/odd-local-incentives/``). The key is the county's FIPS
code as the pull record states it, never the county's name, so Fort Wayne cannot read Allen
County, Ohio. It counts deals and prints no dollar figure: that folder's README is plain that
an exempted value is not tax forgone. A county the registers hold nothing for reads zero, which
is a finding about what was filed, with caveats for what a filing register cannot show.
"""

from __future__ import annotations

import csv
import io
import math
import statistics
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from watermark.hydrology.connectors.ohio_water_withdrawal import county_slug
from watermark.hydrology.published_low_flow import (
    GageLowFlow,
    read_published_low_flow,
    table_path,
)
from watermark.site.feeds import (
    StudyBaseline,
    StudyBaselineColumn,
    StudyBaselineTable,
    StudyGap,
    StudyStat,
)
from watermark.sites import SiteProfile
from watermark.yamlio import safe_load

_EN_DASH = "\u2013"
_OHIO_FIPS = "39"


@dataclass(frozen=True)
class CountyIncentives:
    """One county's rows in the State's three local property-tax registers, cells verbatim."""

    county: str
    cra: tuple[Mapping[str, str], ...]
    ez: tuple[Mapping[str, str], ...]
    tif: tuple[Mapping[str, str], ...]
    # register key -> the State's own data date for it
    data_dates: Mapping[str, str]
    # TIF projects the State's map counts for this county beyond what its export returned.
    tif_shortfall: int = 0
    # TIF rows statewide that name no county, so are filed under none.
    tif_unplaced: int = 0

    def rows(self, register: str) -> tuple[Mapping[str, str], ...]:
        return {"cra": self.cra, "ez": self.ez, "tif": self.tif}[register]


@dataclass(frozen=True)
class PlaceRecords:
    """The committed, place-keyed records a baseline reads that are not bundle feeds.

    Loaded once per export by :func:`load_place_records`. It carries no field of the site's
    facility, by construction: what a project is or is not has no bearing on a baseline.
    """

    county_name: str = ""  # as the profile cites it ("Allen County, OH")
    state_fips: str = ""  # two digits ("39" is Ohio); "" when the caller has no site
    # The county's Ohio DNR water-withdrawal register, as committed (`meta` + `facilities`).
    # None where it is not committed, and for every site outside Ohio.
    withdrawals: Mapping[str, Any] | None = None
    # The county's Ohio DNR water-well log census, one mapping per CSV row, cells verbatim.
    # None where it is not committed, and for every site outside Ohio.
    wells: tuple[Mapping[str, str], ...] | None = None
    # NOAA Atlas 14 design-storm depths at the site's design point. None where not committed.
    design_storms: Mapping[str, Any] | None = None
    # NASA POWER climate averages at the site's climate point. None where not committed.
    climate: Mapping[str, Any] | None = None
    # The USGS stream gages registered on the site's profile, in profile order.
    gages: tuple[str, ...] = ()
    # USGS's published low-flow statistics for those of the gages its Ohio report lists, in
    # the same order. None where the report is not committed, and for every site outside Ohio.
    low_flows: tuple[GageLowFlow, ...] | None = None
    # The county's rows in Ohio's local property-tax registers. None where the county is not in
    # the pull, which is every site outside Ohio.
    incentives: CountyIncentives | None = None

    @property
    def county(self) -> str:
        """The bare county name ("Allen")."""
        return self.county_name.split(" County")[0].strip()


def load_place_records(profile: SiteProfile, data_dir: Path) -> PlaceRecords:
    """Read the place-keyed records committed for ``profile``'s county.

    The withdrawal register is Ohio's, filed by county name. A county name is not unique
    across states, so the file is read only for an Ohio site, and only when the register's own
    ``meta`` names the same county in Ohio. A register that disagrees is treated as absent.
    """
    state_fips = (profile.rsei_fips or "")[:2]
    storms = _read_point_file(
        data_dir, profile.corridor_ddf_relpath, profile.design_lat, profile.design_lon
    )
    climate = _read_point_file(
        data_dir, profile.climatology_relpath, profile.nasa_power_lat, profile.nasa_power_lon
    )
    gages = tuple(g for g in profile.nwis_sites if g.isdigit())
    incentives = _read_incentives(
        data_dir / "reference" / "odd-local-incentives", profile.rsei_fips or ""
    )
    if state_fips != _OHIO_FIPS:
        return PlaceRecords(
            county_name=profile.county_name,
            state_fips=state_fips,
            design_storms=storms,
            climate=climate,
            gages=gages,
            incentives=incentives,
        )
    slug = county_slug(profile.county_name)
    reference = data_dir / "reference"
    return PlaceRecords(
        county_name=profile.county_name,
        state_fips=state_fips,
        design_storms=storms,
        climate=climate,
        gages=gages,
        low_flows=_read_low_flows(table_path(data_dir), gages),
        incentives=incentives,
        withdrawals=_read_withdrawals(reference / "ohio-water-withdrawal" / f"{slug}.yaml", slug),
        wells=_read_wells(reference / "ohio-waterwells" / f"{slug}.csv", slug),
    )


# How far a file's recorded point may sit from the site's registered one and still be read as
# the site's: about a kilometre, which absorbs the rounding the two are written with.
_POINT_TOLERANCE_DEG = 0.01


def _read_point_file(
    data_dir: Path, relpath: str | None, lat: float | None, lon: float | None
) -> Mapping[str, Any] | None:
    """A point-query dataset, or None when absent or recorded for some other point."""
    if not relpath or lat is None or lon is None:
        return None
    path = data_dir / relpath
    if not path.is_file():
        return None
    doc = safe_load(path.read_text(encoding="utf-8"))
    meta = doc.get("meta") if isinstance(doc, Mapping) else None
    point = meta.get("point") if isinstance(meta, Mapping) else None
    if not isinstance(point, Mapping):
        return None
    at_lat, at_lon = point.get("latitude"), point.get("longitude")
    if not isinstance(at_lat, int | float) or not isinstance(at_lon, int | float):
        return None
    if abs(at_lat - lat) > _POINT_TOLERANCE_DEG or abs(at_lon - lon) > _POINT_TOLERANCE_DEG:
        return None
    return dict(doc)


def _read_incentives(folder: Path, fips: str) -> CountyIncentives | None:
    """The county's rows in the three registers, or None when the pull does not hold it.

    The pull record names every county it covers with its FIPS code, and that code is the key.
    A register whose rows for the county do not add up to the pull record's own count is out of
    step with it, and the whole county is treated as absent.
    """
    record = folder / "pull.yaml"
    if not fips or not record.is_file():
        return None
    pull = safe_load(record.read_text(encoding="utf-8"))
    counties = pull.get("counties") if isinstance(pull, Mapping) else None
    if not isinstance(counties, Mapping):
        return None
    named = [
        (str(name), entry)
        for name, entry in counties.items()
        if isinstance(entry, Mapping) and str(entry.get("fips") or "") == fips
    ]
    if len(named) != 1:
        return None
    county, counts = named[0]
    registers = pull.get("registers")
    registers = registers if isinstance(registers, Mapping) else {}
    filed: dict[str, tuple[Mapping[str, str], ...]] = {}
    dates: dict[str, str] = {}
    for key in ("cra", "ez", "tif"):
        path = folder / f"{key}.csv"
        if not path.is_file():
            return None
        rows = tuple(
            r
            for r in csv.DictReader(io.StringIO(path.read_text(encoding="utf-8")))
            if (r.get("network_county") or "") == county
        )
        if len(rows) != counts.get(key):
            return None
        filed[key] = rows
        meta = registers.get(key)
        if isinstance(meta, Mapping) and meta.get("source_data_date"):
            dates[key] = str(meta["source_data_date"])
    tif = registers.get("tif")
    tif = tif if isinstance(tif, Mapping) else {}
    shortfall = tif.get("shortfall_by_county")
    return CountyIncentives(
        county=county,
        cra=filed["cra"],
        ez=filed["ez"],
        tif=filed["tif"],
        data_dates=dates,
        tif_shortfall=int(shortfall.get(county, 0)) if isinstance(shortfall, Mapping) else 0,
        tif_unplaced=int(tif.get("rows_without_a_county") or 0),
    )


def _read_low_flows(path: Path, gages: tuple[str, ...]) -> tuple[GageLowFlow, ...] | None:
    """The published statistics for those of ``gages`` the report lists, or None if absent."""
    if not path.is_file():
        return None
    published = read_published_low_flow(path)
    return tuple(published[g] for g in gages if g in published)


def _read_withdrawals(path: Path, slug: str) -> Mapping[str, Any] | None:
    """An Ohio county's withdrawal register, or None when absent or filed for another county."""
    if not path.is_file():
        return None
    doc = safe_load(path.read_text(encoding="utf-8"))
    meta = doc.get("meta") if isinstance(doc, Mapping) else None
    if (
        not isinstance(meta, Mapping)
        or str(meta.get("state") or "") != "OH"
        or county_slug(str(meta.get("county") or "")) != slug
    ):
        return None
    return dict(doc)


def _read_wells(path: Path, slug: str) -> tuple[Mapping[str, str], ...] | None:
    """An Ohio county's well-log census, or None when absent, empty or not wholly that county's.

    Every row carries its own ``county``. A census in which any row names another county is
    refused whole: a file that is partly someone else's cannot describe this place.
    """
    if not path.is_file():
        return None
    rows = tuple(csv.DictReader(io.StringIO(path.read_text(encoding="utf-8"))))
    if not rows or any(county_slug(str(r.get("county") or "")) != slug for r in rows):
        return None
    return rows


# How many of the largest reporters the supporting table lists.
_TOP_REPORTERS = 5


def _num(v: object) -> float:
    return float(v) if isinstance(v, int | float) and math.isfinite(v) else 0.0


def _lb(n: float) -> str:
    """Pounds to the whole pound, half-up, with thousands separators."""
    return f"{math.floor(n + 0.5):,}"


def _air_pounds(facility: Mapping[str, Any]) -> float:
    media = facility.get("pounds_by_media")
    return _num(media.get("air")) if isinstance(media, Mapping) else 0.0


_AIR_TITLE = "What is already released to air here"
_AIR_DEK = (
    "The reported toxic air releases in this county, from the federal inventory. A new source "
    "lands on top of these."
)
_AIR_GAP = StudyGap(
    would_screen="what is already released to air in this county, before any new source.",
    missing_record=(
        "the county's Toxics Release Inventory rows (EPA RSEI), which this site's bundle "
        "does not carry"
    ),
    producer="EPA, which publishes the RSEI public data set by county",
)
_AIR_CAVEATS = (
    "These are reported pounds. They are not a concentration, and they are not the dispersion "
    "screen this chapter runs for a project's generators.",
    "Only facilities that report to the Toxics Release Inventory are counted. Smaller sources "
    "and pollutants outside the inventory are not here.",
    "The pounds are summed over every year a facility reported, so a plant that has since cut "
    "its releases or closed still counts in full.",
)
# Why this baseline is `partial` and not `data`: a statement about its own scope, true of
# every site by construction, and not a claim about what other records may exist.
_AIR_SCOPE = (
    "toxic releases only — this baseline reads the Toxics Release Inventory and no ambient "
    "air-quality measurement"
)


def _air_baseline(payloads: Mapping[str, Any], records: PlaceRecords) -> StudyBaseline:
    """The county's reported toxic air releases, from the ``rsei`` feed."""
    rsei = payloads.get("rsei")
    facilities = rsei.get("facilities") if isinstance(rsei, Mapping) else None
    if not isinstance(rsei, Mapping) or not facilities:
        return StudyBaseline(
            title=_AIR_TITLE,
            dek=_AIR_DEK,
            status="gap",
            status_reasons=[_AIR_GAP.missing_record],
            gaps=[_AIR_GAP],
        )

    meta = rsei.get("meta")
    source = str((meta.get("source") if isinstance(meta, Mapping) else None) or "EPA RSEI")
    county = str(rsei.get("county_name") or "")
    reporters = sorted(
        (f for f in facilities if _air_pounds(f) > 0),
        key=lambda f: (-_air_pounds(f), str(f.get("name") or "")),
    )
    total = sum(_air_pounds(f) for f in reporters)
    years = [
        int(y)
        for f in reporters
        for y in (f.get("first_year"), f.get("last_year"))
        if isinstance(y, int) and y > 0
    ]
    span = f"{min(years)}{_EN_DASH}{max(years)}" if years else None

    stats = [
        StudyStat(
            label="Facilities reporting air releases",
            value=str(len(reporters)),
            unit=f"of {len(facilities)} TRI reporters",
            evidence="verified",
            basis="grounded",
            sub=county or None,
            source=source,
        )
    ]
    table = None
    if reporters:
        # Two figures, both counts. The largest reporter is named in the table's first row and
        # not as a third headline: a headline is a number, and a plant's name is not one.
        stats.append(
            StudyStat(
                label="Reported air releases",
                value=_lb(total),
                unit="lb",
                evidence="verified",
                basis="grounded",
                sub=f"summed over reporting years {span}" if span else None,
                source=source,
            )
        )
        shown = reporters[:_TOP_REPORTERS]
        table = StudyBaselineTable(
            caption=(
                f"The {len(shown)} largest of {len(reporters)} air reporters"
                if len(reporters) > len(shown)
                else f"All {len(reporters)} air reporters"
                if len(reporters) > 1
                else "The one air reporter"
            ),
            columns=[
                StudyBaselineColumn(label="Facility"),
                StudyBaselineColumn(label="City"),
                StudyBaselineColumn(label="Air releases (lb)", numeric=True),
            ],
            rows=[
                [str(f.get("name") or "—"), str(f.get("city") or "—"), _lb(_air_pounds(f))]
                for f in shown
            ],
        )

    return StudyBaseline(
        title=_AIR_TITLE,
        dek=_AIR_DEK,
        status="partial",
        status_reasons=[_AIR_SCOPE],
        stats=stats,
        table=table,
        caveats=list(_AIR_CAVEATS),
        sources=[f"{source} — {county}" if county else source],
    )


# --- water supply: the county's registered withdrawals -------------------------------------

# How many of the largest withdrawers the supporting table lists.
_TOP_WITHDRAWERS = 5
# A reporting year counts as filed once this share of the prior years' registrants have
# reported for it. Below it the year is still being filed, and its total would understate.
_FILED_SHARE = 0.75

_WATER_TITLE = "What is already taken from the ground and the streams here"
_WATER_DEK = (
    "The large water withdrawals registered in this county and what each reported taking. A "
    "new user draws on the same sources."
)
_WATER_SOURCE = "Ohio DNR Water Withdrawal Facilities Registration Program"
_WATER_CAVEATS = (
    "Only a facility able to withdraw more than 100,000 gallons a day has to register. "
    "Household wells and other small withdrawals are not counted.",
    "A withdrawal is not consumption. The register also records water returned to its "
    "source, and this baseline does not net that out.",
    "The total adds each registration's own report. A system with more than one registered "
    "intake files for each, and the register does not say whether water moves between them.",
    "The figures are county-wide and self-reported. A customer on a public water system is "
    "inside that system's total, not listed under its own name.",
)
_WATER_SCOPE = (
    "withdrawals only — this baseline reads what is taken from the ground and the streams, "
    "and no measure of what those sources can yield"
)
_WATER_WOULD_SCREEN = (
    "what is already withdrawn from the ground and the streams in this county, before any new user."
)


def _mg(n: float) -> str:
    """Million gallons to the tenth, with thousands separators."""
    return f"{n:,.1f}"


def _year_totals(facility: Mapping[str, Any], series: str) -> dict[int, float]:
    """One facility's reported totals by year for ``series``; a blank report is not a zero."""
    out: dict[int, float] = {}
    for row in facility.get(series) or []:
        if not isinstance(row, Mapping):
            continue
        year, total = row.get("year"), row.get("total_mg")
        if isinstance(year, int) and isinstance(total, int | float) and math.isfinite(total):
            out[year] = out.get(year, 0.0) + float(total)
    return out


def _filed_year(reporting: Mapping[int, int]) -> int | None:
    """The latest year most registrants have filed for (``reporting``: year → facilities)."""
    for year in sorted(reporting, reverse=True):
        prior = max(reporting.get(year - 1, 0), reporting.get(year - 2, 0))
        if reporting[year] >= _FILED_SHARE * prior:
            return year
    return None


def _source_words(ground: float, surface: float) -> str:
    if ground > 0 and surface > 0:
        return "ground and surface"
    return "surface" if surface > 0 else "ground"


def _water_gap(records: PlaceRecords) -> StudyBaseline:
    if records.state_fips == _OHIO_FIPS:
        gap = StudyGap(
            would_screen=_WATER_WOULD_SCREEN,
            missing_record=(
                "the county's entries in Ohio's register of large water withdrawals, which "
                "have not been pulled into this site's record"
            ),
            # Reader copy: the pull command lives in the reference README, not on the page.
            producer="Ohio DNR, Division of Water Resources, which publishes the register",
        )
    else:
        gap = StudyGap(
            would_screen=_WATER_WOULD_SCREEN,
            missing_record=(
                "a state register of large water withdrawals for this county; the one this "
                "baseline reads covers Ohio only"
            ),
            producer="the state agency that registers water withdrawals here",
        )
    return StudyBaseline(
        title=_WATER_TITLE,
        dek=_WATER_DEK,
        status="gap",
        status_reasons=[gap.missing_record],
        gaps=[gap],
    )


def _water_baseline(payloads: Mapping[str, Any], records: PlaceRecords) -> StudyBaseline:
    """The county's registered water withdrawals, from Ohio DNR's register."""
    doc = records.withdrawals
    facilities = [f for f in (doc or {}).get("facilities") or [] if isinstance(f, Mapping)]
    if not facilities:
        return _water_gap(records)

    county = records.county_name or f"{records.county} County, OH"
    active = sum(1 for f in facilities if f.get("status") == "Active")
    stats = [
        StudyStat(
            label="Facilities registered to withdraw water",
            value=str(active),
            unit=f"active, of {len(facilities)} registered",
            evidence="verified",
            basis="grounded",
            sub=county,
            source=_WATER_SOURCE,
        )
    ]

    # (ground, surface) reported by each facility, by year.
    ground = [_year_totals(f, "ground_water") for f in facilities]
    surface = [_year_totals(f, "surface_water") for f in facilities]
    reporting: dict[int, int] = {}
    for g, s in zip(ground, surface, strict=True):
        for reported in set(g) | set(s):
            reporting[reported] = reporting.get(reported, 0) + 1
    year = _filed_year(reporting)

    table = None
    if year is not None:
        rows = [
            (f, g.get(year, 0.0), s.get(year, 0.0))
            for f, g, s in zip(facilities, ground, surface, strict=True)
            if year in g or year in s
        ]
        total_ground = sum(g for _, g, _ in rows)
        total_surface = sum(s for _, _, s in rows)
        stats.append(
            StudyStat(
                label=f"Reported withdrawal, {year}",
                value=_mg(total_ground + total_surface),
                unit="million gal",
                evidence="verified",
                basis="grounded",
                sub=(
                    f"ground {_mg(total_ground)} · surface {_mg(total_surface)} · "
                    f"{len(rows)} {'facility' if len(rows) == 1 else 'facilities'} reporting"
                ),
                source=_WATER_SOURCE,
            )
        )
        public = [(g, s) for f, g, s in rows if f.get("primary_use_type") == "Public"]
        if public:
            public_ground = sum(g for g, _ in public)
            public_surface = sum(s for _, s in public)
            stats.append(
                StudyStat(
                    label=f"Public water systems, {year}",
                    value=_mg(public_ground + public_surface),
                    unit="million gal",
                    evidence="verified",
                    basis="grounded",
                    sub=(
                        f"{len(public)} {'system' if len(public) == 1 else 'systems'} · "
                        f"ground {_mg(public_ground)} · surface {_mg(public_surface)}"
                    ),
                    source=_WATER_SOURCE,
                )
            )
        withdrawers = sorted(
            ((f, g, s) for f, g, s in rows if g + s > 0),
            key=lambda r: (-(r[1] + r[2]), str(r[0].get("name") or "")),
        )
        shown = withdrawers[:_TOP_WITHDRAWERS]
        if shown:
            table = StudyBaselineTable(
                caption=(
                    f"The {len(shown)} largest of {len(withdrawers)} withdrawals reported "
                    f"for {year}"
                    if len(withdrawers) > len(shown)
                    else f"Every withdrawal reported for {year}"
                ),
                columns=[
                    StudyBaselineColumn(label="Registration"),
                    StudyBaselineColumn(label="Use"),
                    StudyBaselineColumn(label="Source"),
                    StudyBaselineColumn(label=f"Withdrawn {year} (million gal)", numeric=True),
                ],
                rows=[
                    [
                        str(f.get("name") or "—"),
                        str(f.get("primary_use_type") or "—"),
                        _source_words(g, s),
                        _mg(g + s),
                    ]
                    for f, g, s in shown
                ],
            )

    return StudyBaseline(
        title=_WATER_TITLE,
        dek=_WATER_DEK,
        status="partial",
        status_reasons=[_WATER_SCOPE],
        stats=stats,
        table=table,
        caveats=list(_WATER_CAVEATS),
        sources=[
            "Ohio DNR, Division of Water Resources — Water Withdrawal Facilities Registration "
            f"Program (R.C. 1521.16) — {county}"
        ],
    )


# --- groundwater: the county's logged water wells ------------------------------------------

# How many of the most-tapped aquifer materials the supporting table lists.
_TOP_AQUIFERS = 5

# A lone log this far outside every other is left out of the date span the baseline prints.
# The two ends differ because the logs do. Before Ohio required logs, a county's earliest ones
# are scattered: up to 21 years separate the first log from the second in the 38 committed
# counties, so the early bound is a wide one. The recent end of a register is continuous up to
# its last refresh, so a single log more than a year past the one before it stands alone.
# The census carries both kinds: 1199 at Defiance, 2098 and 2099 at Montgomery and Stark, and
# one log each at Auglaize and Portage dated more than a year after its county's census stops.
_EARLY_GAP_DAYS = 50 * 365
_LATE_GAP_DAYS = 365
# Below this many dated logs there is no body for a log to stand outside.
_SPAN_BODY = 10

_WELLS_TITLE = "What the well logs say about the ground here"
_WELLS_DEK = (
    "The water wells drilled in this county and what each driller recorded: how deep, into "
    "what, and where the water stood. A new well field draws on the same ground."
)
_WELLS_SOURCE = "Ohio DNR water-well log database"
_WELLS_CAVEATS = (
    "Each log is one driller's record on the day a well was finished. It is not a measurement "
    "of today's water table.",
    "The figures are what the logs state. A log with a blank depth, water level or aquifer is "
    "left out of that figure, not counted as zero.",
    "The logs give a rest level and a test yield but no pumping level, so they do not show "
    "how far a well draws down the water around it.",
    "The census is county-wide. It says nothing about any one parcel.",
)
_WELLS_SCOPE = (
    "well logs only — this baseline reads what was recorded when each well was finished, and "
    "no repeat measurement of the water table"
)
_WELLS_WOULD_SCREEN = (
    "how deep the wells in this county go and where the water stood in them, before any new "
    "well field."
)


def _cell(row: Mapping[str, str], key: str) -> float | None:
    """A numeric CSV cell, or None for a blank or unreadable one."""
    try:
        value = float((row.get(key) or "").strip())
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def _log_date(row: Mapping[str, str]) -> date | None:
    """The log's completion date, or None for a blank or unreadable one."""
    try:
        return date.fromisoformat((row.get("completion_date") or "").strip()[:10])
    except ValueError:
        return None


def _dated_span(wells: tuple[Mapping[str, str], ...]) -> tuple[list[date], list[date]]:
    """(the dated logs the span runs over, the lone logs left out of it), each in date order.

    A left-out log is still a well: it stays in every count. Only the span drops it, and the
    span says so, naming the year, so the rule cannot hide a log it was wrong about.
    """
    dates = sorted(d for w in wells if (d := _log_date(w)) is not None)
    left_out: list[date] = []
    while len(dates) > _SPAN_BODY and (dates[1] - dates[0]).days > _EARLY_GAP_DAYS:
        left_out.append(dates.pop(0))
    while len(dates) > _SPAN_BODY and (dates[-1] - dates[-2]).days > _LATE_GAP_DAYS:
        left_out.append(dates.pop())
    return dates, sorted(left_out)


def _span_words(wells: tuple[Mapping[str, str], ...]) -> str | None:
    dates, left_out = _dated_span(wells)
    if not dates:
        return None
    words = f"logs dated {dates[0].year}{_EN_DASH}{dates[-1].year}"
    if left_out:
        years = ", ".join(str(d.year) for d in left_out)
        words += f" ({len(left_out)} dated {years} left out)"
    return words


def _ft(n: float) -> str:
    """Feet, whole where it is whole, else to the tenth."""
    return f"{n:,.0f}" if n == int(n) else f"{n:,.1f}"


def _middle(values: list[float]) -> tuple[float, float, float]:
    """(p25, median, p75), linearly interpolated: the method `hydrology.aquifer` uses."""
    if len(values) == 1:
        return values[0], values[0], values[0]
    low, mid, high = statistics.quantiles(values, n=4, method="inclusive")
    return low, mid, high


def _median_stat(label: str, values: list[float]) -> StudyStat:
    low, mid, high = _middle(values)
    return StudyStat(
        label=label,
        value=_ft(mid),
        unit="ft, median",
        # A median across the logs is a characterization no single log states.
        evidence="inference",
        sub=f"middle half {_ft(low)}{_EN_DASH}{_ft(high)} ft · {len(values):,} logs",
        source=_WELLS_SOURCE,
    )


def _wells_gap(records: PlaceRecords) -> StudyBaseline:
    if records.state_fips == _OHIO_FIPS:
        gap = StudyGap(
            would_screen=_WELLS_WOULD_SCREEN,
            missing_record=(
                "the county's entries in Ohio's water-well log database, which have not been "
                "pulled into this site's record"
            ),
            producer="Ohio DNR, Division of Water Resources, which publishes the well logs",
        )
    else:
        gap = StudyGap(
            would_screen=_WELLS_WOULD_SCREEN,
            missing_record=(
                "a state census of water-well logs for this county; the one this baseline "
                "reads covers Ohio only"
            ),
            producer="the state agency that keeps water-well logs here",
        )
    return StudyBaseline(
        title=_WELLS_TITLE,
        dek=_WELLS_DEK,
        status="gap",
        status_reasons=[gap.missing_record],
        gaps=[gap],
    )


def _wells_baseline(payloads: Mapping[str, Any], records: PlaceRecords) -> StudyBaseline:
    """The county's logged water wells, from Ohio DNR's well-log census."""
    wells = records.wells
    if not wells:
        return _wells_gap(records)

    county = records.county_name or f"{records.county} County, OH"
    domestic = sum(1 for w in wells if (w.get("well_use") or "").strip().upper() == "DOMESTIC")
    span = _span_words(wells)
    stats = [
        StudyStat(
            label="Water wells on file",
            value=f"{len(wells):,}",
            unit="well logs",
            evidence="verified",
            basis="grounded",
            sub=" · ".join(p for p in (f"{domestic:,} domestic", county, span) if p),
            source=_WELLS_SOURCE,
        )
    ]
    levels = [v for w in wells if (v := _cell(w, "static_water_level_ft")) is not None]
    # A total depth of zero is a non-standard log (a dry hole, a sealing), not a zero-foot well.
    depths = [v for w in wells if (v := _cell(w, "total_depth_ft")) is not None and v > 0]
    if levels:
        stats.append(_median_stat("Depth to water when the well was finished", levels))
    if depths:
        stats.append(_median_stat("Depth of the well", depths))

    by_material: dict[str, list[Mapping[str, str]]] = {}
    for w in wells:
        material = (w.get("aquifer_type") or "").strip().upper()
        if material:
            by_material.setdefault(material, []).append(w)
    ranked = sorted(by_material.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    shown = ranked[:_TOP_AQUIFERS]
    table = None
    if shown:
        rows = []
        for material, tapped in shown:
            tapped_levels = [
                v for w in tapped if (v := _cell(w, "static_water_level_ft")) is not None
            ]
            rows.append(
                [
                    material.capitalize(),
                    f"{len(tapped):,}",
                    _ft(_middle(tapped_levels)[1]) if tapped_levels else "—",
                ]
            )
        table = StudyBaselineTable(
            caption=(
                f"The {len(shown)} most-tapped of {len(ranked)} aquifer materials named on the logs"
                if len(ranked) > len(shown)
                else "Every aquifer material named on the logs"
            ),
            columns=[
                StudyBaselineColumn(label="Aquifer material"),
                StudyBaselineColumn(label="Wells", numeric=True),
                StudyBaselineColumn(label="Median depth to water (ft)", numeric=True),
            ],
            rows=rows,
        )

    return StudyBaseline(
        title=_WELLS_TITLE,
        dek=_WELLS_DEK,
        status="partial",
        status_reasons=[_WELLS_SCOPE],
        stats=stats,
        table=table,
        caveats=list(_WELLS_CAVEATS),
        sources=[
            "Ohio DNR, Division of Water Resources — water-well log database "
            f"(R.C. 1521.05) — {county}"
        ],
    )


# --- stormwater: the rain this place gets --------------------------------------------------

_RAIN_TITLE = "How hard it rains here"
_RAIN_DEK = (
    "The storms this place should expect, from NOAA's rainfall estimates, and the "
    "precipitation it gets in an average year. Whatever is built here has to manage the "
    "same storms."
)
_RAIN_SCOPE = (
    "rainfall only — this baseline reads how much rain falls, and no measure of where it "
    "runs once it lands"
)
_RAIN_CAVEAT_ESTIMATE = (
    "The storm depths are NOAA's statistical estimates for one point. They are not a record "
    "of storms that happened here, and NOAA publishes a range around each that this table "
    "leaves out."
)
_RAIN_CAVEAT_AVERAGE = (
    "\u201cOnce in 100 years\u201d is an average. A storm that size can come in back-to-back years."
)
_RAIN_CAVEAT_NORMAL = (
    "The yearly figure is NASA's gridded estimate for the area around this point, not a rain "
    "gauge, and this site's file does not record which years it averages."
)
_RAIN_CAVEAT_RUNOFF = (
    "How much of the rain runs off depends on soil and ground cover, which this section does "
    "not read."
)
_STORM_GAP = StudyGap(
    would_screen=(
        "the storm depths NOAA estimates for this place, by how long a storm lasts and how "
        "often one that size comes."
    ),
    missing_record=(
        "NOAA's design-storm table for this site's point, which has not been pulled into "
        "this site's record"
    ),
    producer="NOAA, which publishes the Atlas 14 rainfall estimates",
)
_NORMAL_GAP = StudyGap(
    would_screen="the precipitation this place gets in an average year.",
    missing_record=(
        "NASA's climate averages for this site's point, which have not been pulled into "
        "this site's record"
    ),
    producer="NASA, which publishes the POWER climate data",
)

# The storm the headline figures read, and the two return periods that bracket it: the
# ordinary large storm and the rare one. The table carries every duration and period on file.
_HEADLINE_DURATION = "24-hr"
_HEADLINE_PERIODS = (2, 100)
_DURATION_WORDS = {"60-min": "1 hour", "6-hr": "6 hours", "12-hr": "12 hours", "24-hr": "24 hours"}
_MM_PER_INCH = 25.4
_DAYS_PER_YEAR = 365.25


def _point_words(doc: Mapping[str, Any]) -> str:
    point = doc["meta"]["point"]
    return f"{float(point['latitude']):.3f}, {float(point['longitude']):.3f}"


def _depth(depths: Mapping[str, Any], duration: str, period: int) -> float | None:
    """One design-storm depth in inches, or None where the table has no such cell."""
    row = depths.get(duration)
    value = row.get(str(period), row.get(period)) if isinstance(row, Mapping) else None
    return float(value) if isinstance(value, int | float) and math.isfinite(value) else None


def _storm_table(doc: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """The site's design-storm table, or None when it cannot carry the headline storm."""
    ddf = doc.get("ddf") if doc else None
    if not isinstance(ddf, Mapping) or not isinstance(ddf.get("depths_in"), Mapping):
        return None
    depths = ddf["depths_in"]
    if not any(_depth(depths, _HEADLINE_DURATION, p) is not None for p in _HEADLINE_PERIODS):
        return None
    return {
        "durations": [str(d) for d in ddf.get("durations") or [] if str(d) in depths],
        "periods": [int(p) for p in ddf.get("return_periods") or []],
        "depths": depths,
    }


def _annual_precip(doc: Mapping[str, Any] | None) -> float | None:
    """NASA POWER's annual-average corrected precipitation in mm a day, or None."""
    climatology = doc.get("climatology") if doc else None
    parameters = climatology.get("parameters") if isinstance(climatology, Mapping) else None
    for p in parameters or []:
        if isinstance(p, Mapping) and p.get("parameter") == "PRECTOTCORR":
            value = p.get("annual")
            if p.get("units") == "mm/day" and isinstance(value, int | float) and value > 0:
                return float(value)
    return None


def _rain_baseline(payloads: Mapping[str, Any], records: PlaceRecords) -> StudyBaseline:
    """The rain this place gets: NOAA's design storms and NASA's climate average."""
    storms = _storm_table(records.design_storms)
    annual = _annual_precip(records.climate)
    if storms is None and annual is None:
        return StudyBaseline(
            title=_RAIN_TITLE,
            dek=_RAIN_DEK,
            status="gap",
            status_reasons=[_STORM_GAP.missing_record, _NORMAL_GAP.missing_record],
            gaps=[_STORM_GAP, _NORMAL_GAP],
        )

    stats: list[StudyStat] = []
    sources: list[str] = []
    caveats: list[str] = []
    reasons = [_RAIN_SCOPE]
    gaps: list[StudyGap] = []
    table = None
    if storms is not None and records.design_storms is not None:
        at = _point_words(records.design_storms)
        for period in _HEADLINE_PERIODS:
            depth = _depth(storms["depths"], _HEADLINE_DURATION, period)
            if depth is not None:
                stats.append(
                    StudyStat(
                        label=f"24-hour storm, once in {period} years",
                        value=f"{depth:.2f}",
                        unit="in",
                        evidence="verified",
                        basis="grounded",
                        sub=f"NOAA's estimate at {at}",
                        source="NOAA Atlas 14",
                    )
                )
        table = StudyBaselineTable(
            caption=(
                "Rain depth in inches, by how long the storm lasts and how often one that "
                "size comes"
            ),
            columns=[
                StudyBaselineColumn(label="Storm lasts"),
                *(
                    StudyBaselineColumn(label=f"Once in {p} years", numeric=True)
                    for p in storms["periods"]
                ),
            ],
            rows=[
                [
                    _DURATION_WORDS.get(duration, duration),
                    *(
                        f"{d:.2f}"
                        if (d := _depth(storms["depths"], duration, p)) is not None
                        else "—"
                        for p in storms["periods"]
                    ),
                ]
                for duration in storms["durations"]
            ],
        )
        sources.append(f"NOAA Atlas 14 — precipitation-frequency estimates, point query at {at}")
        caveats += [_RAIN_CAVEAT_ESTIMATE, _RAIN_CAVEAT_AVERAGE]
    else:
        gaps.append(_STORM_GAP)
        reasons.append(_STORM_GAP.missing_record)

    if annual is not None and records.climate is not None:
        at = _point_words(records.climate)
        stats.append(
            StudyStat(
                label="Precipitation in an average year",
                value=f"{annual * _DAYS_PER_YEAR / _MM_PER_INCH:.0f}",
                unit="in",
                evidence="verified",
                basis="grounded",
                sub=f"from {annual:g} mm a day · NASA's estimate at {at}",
                source="NASA POWER",
            )
        )
        sources.append(f"NASA POWER — climate averages, point query at {at}")
        caveats.append(_RAIN_CAVEAT_NORMAL)
    caveats.append(_RAIN_CAVEAT_RUNOFF)

    return StudyBaseline(
        title=_RAIN_TITLE,
        dek=_RAIN_DEK,
        status="partial",
        status_reasons=reasons,
        stats=stats,
        table=table,
        gaps=gaps,
        caveats=caveats,
        sources=sources,
    )


# --- heat: how low the stream runs ---------------------------------------------------------

_FLOW_TITLE = "How low the river runs here"
_FLOW_DEK = (
    "Heat sent to a stream is judged against the stream at its lowest. These are the low "
    "flows USGS has published for the stream gages tied to this site."
)
_FLOW_SOURCE = "USGS SIR 2024-5075"
_FLOW_SCOPE = (
    "low flow only — this baseline reads how little water the stream carries, and no "
    "measure of how warm it runs"
)
_FLOW_WOULD_SCREEN = (
    "how little water the streams here carry at their lowest, which is what any heat sent "
    "to them is judged against."
)
_FLOW_PRODUCER = "USGS, which publishes low-flow statistics for Ohio stream gages"
_FLOW_CAVEATS = (
    "These are USGS's published statistics for each gage's own years of record. A gage with "
    "a short or broken record describes those years only.",
    "Ohio EPA's permit fact sheets use their own low-flow figures for the same streams. The "
    "two can differ because the years differ, and neither corrects the other.",
    "A gage measures the stream where it stands. Flow at another point on the same stream "
    "is different.",
    "Upstream dams and withdrawals shape the low flow at some gages. USGS marks which in a "
    "table this section does not read.",
)
# The statistic a thermal screen divides by, and the two beside it in the table.
_LOW_FLOW_DAYS = (1, 7, 30)
_LOW_FLOW_YEARS = 10


def _flow_gap(missing_record: str, producer: str = _FLOW_PRODUCER) -> StudyBaseline:
    gap = StudyGap(
        would_screen=_FLOW_WOULD_SCREEN, missing_record=missing_record, producer=producer
    )
    return StudyBaseline(
        title=_FLOW_TITLE,
        dek=_FLOW_DEK,
        status="gap",
        status_reasons=[missing_record],
        gaps=[gap],
    )


def _gage_words(gages: tuple[str, ...]) -> str:
    return ", ".join(gages)


def _low_flow_baseline(payloads: Mapping[str, Any], records: PlaceRecords) -> StudyBaseline:
    """The published low flows at the site's own stream gages."""
    if not records.gages:
        return _flow_gap(
            "a stream gage tied to this site, which its record does not have yet",
            "USGS, which runs the stream gages",
        )
    if records.state_fips != _OHIO_FIPS:
        return _flow_gap(
            "published low-flow statistics for this site's stream gages; the USGS report "
            "this baseline reads covers Ohio only",
            "USGS, which publishes low-flow statistics by state",
        )
    if records.low_flows is None:
        return _flow_gap(
            "the USGS low-flow report for Ohio, which has not been pulled into this site's record"
        )
    if not records.low_flows:
        return _flow_gap(
            f"published low-flow statistics for this site's stream gages "
            f"({_gage_words(records.gages)}); the USGS report this baseline reads lists none "
            "of them"
        )

    lead = records.low_flows[0]
    at = f"{lead.name} · water years {lead.water_years}"
    stats = [
        StudyStat(
            label=f"Lowest {days}-day flow, once in {_LOW_FLOW_YEARS} years",
            value=value,
            unit="cfs",
            evidence="verified",
            basis="grounded",
            sub=at,
            source=_FLOW_SOURCE,
        )
        for days in (7, 1)
        if (value := lead.low_flow(days, _LOW_FLOW_YEARS))
    ]
    stats.append(
        StudyStat(
            label="Average flow",
            value=lead.average_cfs,
            unit="cfs",
            evidence="verified",
            basis="grounded",
            sub=at,
            source=_FLOW_SOURCE,
        )
    )
    table = StudyBaselineTable(
        caption=(
            "Published flows at this site's stream gages, in cubic feet per second. Each low "
            f"flow is the lowest expected once in {_LOW_FLOW_YEARS} years."
        ),
        columns=[
            StudyBaselineColumn(label="Stream gage"),
            StudyBaselineColumn(label="Water years"),
            *(
                StudyBaselineColumn(label=f"{days}-day low", numeric=True)
                for days in _LOW_FLOW_DAYS
            ),
            StudyBaselineColumn(label="Average", numeric=True),
        ],
        rows=[
            [
                f"{g.name} ({g.gage})",
                g.water_years,
                *(g.low_flow(days, _LOW_FLOW_YEARS) or "—" for days in _LOW_FLOW_DAYS),
                g.average_cfs,
            ]
            for g in records.low_flows
        ],
    )
    found = {g.gage for g in records.low_flows}
    absent = tuple(g for g in records.gages if g not in found)
    caveats = list(_FLOW_CAVEATS)
    if absent:
        caveats.insert(
            0,
            f"{len(absent)} of the {len(records.gages)} gages tied to this site "
            f"{'is' if len(absent) == 1 else 'are'} not in the report: {_gage_words(absent)}. "
            "A gage's absence says nothing about the stream.",
        )
    return StudyBaseline(
        title=_FLOW_TITLE,
        dek=_FLOW_DEK,
        status="partial",
        status_reasons=[_FLOW_SCOPE],
        stats=stats,
        table=table,
        caveats=caveats,
        sources=[
            "USGS Scientific Investigations Report 2024-5075 — low-flow statistics for Ohio "
            f"streamflow gages, water years 1975{_EN_DASH}2020, appendix 1, table 1.1"
        ],
    )


# --- fiscal: the local tax deals already on file -------------------------------------------

_DEALS_TITLE = "The tax deals already on file in this county"
_DEALS_DEK = (
    "Three kinds of local property-tax deal that Ohio's local governments file with the "
    "State. Community reinvestment area and enterprise zone agreements exempt new investment "
    "from tax. Tax increment financing (TIF) redirects it. A new deal joins these."
)
_DEALS_SOURCE = "Ohio Department of Development"
_DEALS_SCOPE = (
    "counts only — this baseline reads how many deals are on file, and no figure for the "
    "tax they exempt"
)
_DEALS_WOULD_SCREEN = (
    "how many local property-tax deals are already on file in this county, before any new one."
)
_DEALS_CAVEAT_FILED = (
    "These registers hold what local governments filed with the State. A deal that was never "
    "filed is not here, and the registers do not say which are missing."
)
_DEALS_CAVEAT_SIZE = (
    "A count of deals says nothing about their size. The registers publish no dollar figure "
    "for a TIF, and an exempted value is not the tax forgone."
)
_DEALS_CAVEAT_AREAS = (
    "The community reinvestment area register lists agreements, not areas. An area with no "
    "agreement, or an older one where owners claim the exemption by application, does not "
    "appear."
)
# register key -> (stat label, the column its agreement date sits in)
_REGISTERS = {
    "cra": ("Community reinvestment area agreements", "agreement_date"),
    "ez": ("Enterprise zone agreements", "agreement_date"),
    "tif": ("Tax increment financing projects", "date"),
}
_REGISTER_WORDS = {
    "cra": "Community reinvestment area",
    "ez": "Enterprise zone",
    "tif": "Tax increment financing",
}


def _deals_gap(records: PlaceRecords) -> StudyBaseline:
    if records.state_fips == _OHIO_FIPS:
        gap = StudyGap(
            would_screen=_DEALS_WOULD_SCREEN,
            missing_record=(
                "the county's entries in Ohio's registers of local property-tax deals, which "
                "have not been pulled into this site's record"
            ),
            producer="the Ohio Department of Development, which publishes the registers",
        )
    else:
        gap = StudyGap(
            would_screen=_DEALS_WOULD_SCREEN,
            missing_record=(
                "a state register of local property-tax deals for this county; the ones this "
                "baseline reads cover Ohio only"
            ),
            producer="the state agency that registers local tax deals here",
        )
    return StudyBaseline(
        title=_DEALS_TITLE,
        dek=_DEALS_DEK,
        status="gap",
        status_reasons=[gap.missing_record],
        gaps=[gap],
    )


def _active(rows: tuple[Mapping[str, str], ...]) -> int | None:
    """How many rows the register marks Active, or None where it carries no status at all."""
    if not any("status" in r for r in rows):
        return None
    return sum(1 for r in rows if (r.get("status") or "").strip().lower() == "active")


def _year_span(rows: tuple[Mapping[str, str], ...], column: str) -> tuple[str, str]:
    """(earliest, latest) agreement year, each a dash where no row carries a date."""
    years = sorted(y for r in rows if (y := (r.get(column) or "").strip()[:4]).isdigit())
    return (years[0], years[-1]) if years else ("—", "—")


def _deals_baseline(payloads: Mapping[str, Any], records: PlaceRecords) -> StudyBaseline:
    """The local property-tax deals filed for the county, from the State's three registers."""
    deals = records.incentives
    if deals is None:
        return _deals_gap(records)

    place = f"{deals.county} County, OH"
    stats: list[StudyStat] = []
    rows: list[list[str]] = []
    for key, (label, date_column) in _REGISTERS.items():
        filed = deals.rows(key)
        active = _active(filed)
        sub = place if active is None or not filed else f"{active:,} marked active · {place}"
        stats.append(
            StudyStat(
                label=label,
                value=f"{len(filed):,}",
                unit="on the register",
                evidence="verified",
                basis="grounded",
                sub=sub,
                source=_DEALS_SOURCE,
            )
        )
        earliest, latest = _year_span(filed, date_column)
        rows.append(
            [
                _REGISTER_WORDS[key],
                f"{len(filed):,}",
                "—" if active is None else f"{active:,}",
                earliest,
                latest,
                deals.data_dates.get(key, "—"),
            ]
        )

    caveats = [_DEALS_CAVEAT_FILED, _DEALS_CAVEAT_SIZE, _DEALS_CAVEAT_AREAS]
    numbers = [n for r in deals.ez if (n := (r.get("agreement_number") or "").strip())]
    repeated = len(numbers) - len(set(numbers))
    if repeated:
        caveats.append(
            f"The enterprise zone list repeats {repeated} agreement "
            f"{'number' if repeated == 1 else 'numbers'} here. Some are one agreement listed "
            "twice, so the count may run high."
        )
    if deals.tif_shortfall:
        caveats.append(
            f"The State's own map counts {deals.tif_shortfall} more TIF "
            f"{'project' if deals.tif_shortfall == 1 else 'projects'} in this county than its "
            "export returned."
        )
    if deals.tif_unplaced:
        caveats.append(
            f"{deals.tif_unplaced} TIF projects on the register name no county. They are "
            "counted in no county, and one could belong here."
        )
    return StudyBaseline(
        title=_DEALS_TITLE,
        dek=_DEALS_DEK,
        status="partial",
        status_reasons=[_DEALS_SCOPE],
        stats=stats,
        table=StudyBaselineTable(
            caption=(
                "What each register holds for this county. The enterprise zone list carries "
                "no status."
            ),
            columns=[
                StudyBaselineColumn(label="Register"),
                StudyBaselineColumn(label="On file", numeric=True),
                StudyBaselineColumn(label="Marked active", numeric=True),
                StudyBaselineColumn(label="Earliest", numeric=True),
                StudyBaselineColumn(label="Latest", numeric=True),
                StudyBaselineColumn(label="State's data date", numeric=True),
            ],
            rows=rows,
        ),
        caveats=caveats,
        sources=[
            "Ohio Department of Development — community reinvestment area, enterprise zone "
            f"and tax increment financing registers — {place}"
        ],
    )


# chapter id → its baseline composer, in chapter order. A chapter absent from this map has no
# baseline DEFINED and ships no block. Add one by registering a composer; never by adding a
# placeholder that says a record is missing.
BASELINES: dict[str, Callable[[Mapping[str, Any], PlaceRecords], StudyBaseline]] = {
    "water-supply": _water_baseline,
    "heat": _low_flow_baseline,
    "groundwater": _wells_baseline,
    "stormwater": _rain_baseline,
    "air": _air_baseline,
    "fiscal": _deals_baseline,
}


def build_study_baselines(
    payloads_by_feed: Mapping[str, Any], records: PlaceRecords | None = None
) -> dict[str, StudyBaseline]:
    """Every defined baseline for one site, keyed by its host chapter.

    ``payloads_by_feed`` is what :func:`~watermark.site.impact_study.build_impact_study` is
    handed. The ``facility`` feed is dropped before any composer runs, so a baseline cannot
    read the project even by accident. ``records`` are the site's committed place records;
    without them a baseline that needs one states its gap.
    """
    place_only = {k: v for k, v in payloads_by_feed.items() if k != "facility"}
    place = records or PlaceRecords()
    return {chapter: compose(place_only, place) for chapter, compose in BASELINES.items()}


__all__ = [
    "BASELINES",
    "CountyIncentives",
    "PlaceRecords",
    "build_study_baselines",
    "load_place_records",
]
