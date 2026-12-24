"""The study's PLACE BASELINES (#2419) — what the record says about a place, project or not.

Seven of the study's fifteen chapters are project screens: with no disclosed project they read
``na`` and say nothing. That is honest about the screen, and it left the study silent about the
place, which has a water supply, a receiving stream and an air shed whatever is proposed there.
A baseline answers the other question each of those chapters was asking: what is the state of
this place now, from records that exist regardless of any project?

Three rules, each enforced here or in the model and not left to convention:

- **A baseline never reads the facility.** :func:`build_study_baselines` takes the bundle's
  feed payloads and nothing else. It is the same for a site with a project, a site without
  one, and a site whose project ended. A composer that reached for the ``facility`` feed
  would be a project screen under another name, and a test builds every baseline with that
  feed present and absent and requires the two to be equal.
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

One baseline is defined today: ``air``, from the county's Toxics Release Inventory rows in the
``rsei`` feed. It replaces a render-time read of the same feed that the frontend's Watch panel
made for itself, which showed only where no project was disclosed and carried no tag or
citation of its own.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from typing import Any

from watermark.site.feeds import (
    StudyBaseline,
    StudyBaselineColumn,
    StudyBaselineTable,
    StudyGap,
    StudyStat,
)

_EN_DASH = "\u2013"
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
    producer="EPA's RSEI public data set, pulled by county (`watermark rsei`)",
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


def _air_baseline(payloads: Mapping[str, Any]) -> StudyBaseline:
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


# chapter id → its baseline composer. A chapter absent from this map has no baseline DEFINED
# and ships no block. Add one by registering a composer over feed payloads; never by adding a
# placeholder that says a record is missing.
BASELINES: dict[str, Callable[[Mapping[str, Any]], StudyBaseline]] = {
    "air": _air_baseline,
}


def build_study_baselines(payloads_by_feed: Mapping[str, Any]) -> dict[str, StudyBaseline]:
    """Every defined baseline for one site, keyed by its host chapter.

    ``payloads_by_feed`` is what :func:`~watermark.site.impact_study.build_impact_study` is
    handed. The ``facility`` feed is dropped before any composer runs, so a baseline cannot
    read the project even by accident.
    """
    place_only = {k: v for k, v in payloads_by_feed.items() if k != "facility"}
    return {chapter: compose(place_only) for chapter, compose in BASELINES.items()}


__all__ = ["BASELINES", "build_study_baselines"]
