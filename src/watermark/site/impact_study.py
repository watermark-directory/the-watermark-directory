"""The ``impact-study`` bundle feed (#1804, epic #1803 P1) — the study's data spine, exported.

The missing-impact-study epic (PRs #1795-#1802) built each site's primary artifact — the
environmental + economic impact study communities never receive — as a frontend derivation:
``web/packages/core/src/study.ts`` composes a per-chapter verdict + model from the bundle's
feeds at the Astro build. This module is that derivation's **Python realization**: a pure
post-pass PROJECTION over the feeds ``export_bundle`` has already assembled (the
``open_questions`` pattern — no corpus re-load, no new claims), emitting one
:class:`~watermark.site.feeds.ImpactStudyItem` per study chapter so the study ships as a
committed, citable, catalogued artifact.

**Parity is the contract.** The frontend prefers a shipped row WHOLESALE (exact
``(chapter, facility_key)`` match) over its TS composers, so a divergence here silently
changes a published verdict. Every derivation below — the chapter registry, the status
rules (row counts + content probes, never presence alone), the probe copy, the composer
output down to the JS number formatting — mirrors ``study.ts`` line-for-line, and the
frontend's ``study.parity.test.ts`` pins the two derivations equal over every committed
bundle. Change the two files together or not at all.

Three disciplines carry over verbatim (see the ``study.ts`` module header):

- **The study never locks.** An absent feed is content (a ``gap`` finding or an ``na``
  watch state), never a lock; ``hasEnough`` semantics are deliberately not consulted.
- **Verdicts measure the record, not the lifecycle.** A facility's
  ``investigation → live`` clock changes framing copy only.
- **A second campus never borrows the primary's figures** (#1837). Rows are keyed
  ``(chapter, facility_key)``: the site's own study first, then one full set per further
  live data center (:func:`_sibling_campuses`). The sizing models still run on the primary
  alone, and their feeds are site-level, so a sibling's chapters take a separate path
  (:func:`_sibling_chapter`) that reads its own facility row and facts about the place, and
  states a gap for the rest.

The curated gap → lead joins (``STUDY_GAP_LEADS``) live here now — ONE owner (the TS copy
retired with the feed cutover). Strictly curated, never a fuzzy keyword match; an id that
stops reconciling against the site's own ``leads`` feed **fails the export loudly** rather
than shipping a dangling join (the drift-test discipline, moved to the producer).
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Literal

from watermark.site.feeds import (
    ImpactStudyItem,
    StudyBasis,
    StudyChapterModel,
    StudyChapterStatus,
    StudyEvidence,
    StudyGap,
    StudyModule,
    StudyStat,
)
from watermark.site.readiness import State
from watermark.site.study_baseline import PlaceRecords, build_study_baselines
from watermark.sites import FACILITY_ENDED, FacilityKind, ItLoadGrounding

# --- JS-parity primitives ---------------------------------------------------------------
# The frontend formats every display string with JS semantics (`format.ts`, template
# literals, `toFixed`). The shipped strings must be byte-identical, so these mirror the JS
# operations rather than reaching for Python's own rounding/str conventions.

# Escaped (not literal) so RUF001's confusable check doesn't trip on chars the frontend
# genuinely prints: EN DASH (the `fmtRanged` range separator) and MULTIPLICATION SIGN.
_EN_DASH = "\u2013"
_MULT_SIGN = "\u00d7"


def _js_round(n: float, decimals: int = 0) -> float:
    """JS ``Math.round(n * 10**d) / 10**d`` — half-up toward +∞, not banker's rounding."""
    f = 10.0**decimals
    return math.floor(n * f + 0.5) / f


def _js_num(v: float) -> str:
    """A JS ``${number}`` — integral values print bare, the rest shortest-roundtrip."""
    if math.isfinite(v) and v == int(v):
        return str(int(v))
    return repr(v)


def _js_to_fixed(x: float, digits: int) -> str:
    """JS ``Number.prototype.toFixed`` — decimal rounding of the exact binary value."""
    q = Decimal(x).quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP)
    return f"{q:.{digits}f}"


def _fmt_ranged(
    value: float | None,
    low: float | None,
    high: float | None,
    decimals: int,
    unit: str | None = None,
) -> str:
    """``format.ts`` ``fmtRanged`` — the #760 uncertainty-band presentation, ported."""
    if value is None:
        return "—"
    u = f" {unit}" if unit else ""
    v = _js_round(value, decimals)
    if low is None and high is None:
        return f"{_js_num(v)}{u}"
    d_lo = value - low if low is not None else None
    d_hi = high - value if high is not None else None
    # Symmetric two-sided band (bounds equidistant within 5% of the spread) → the ± form.
    if d_lo is not None and d_hi is not None:
        spread = max(d_lo, d_hi)
        if abs(d_lo - d_hi) <= 0.05 * max(spread, 1e-9):
            return f"{_js_num(v)} ± ~{_js_num(_js_round((d_lo + d_hi) / 2, decimals))}{u}"
    lo = _js_round(low if low is not None else value, decimals)
    hi = _js_round(high if high is not None else value, decimals)
    return f"{_js_num(v)} ({_js_num(lo)}{_EN_DASH}{_js_num(hi)}{u})"


def _fmt_mult(m: float) -> str:
    """``format.ts`` ``fmtMult`` — a ratio multiple: integer at ≥10, else significant decimals.

    Shares :func:`_stat_decimals`'s sub-1 rule, for the same reason and one the ratio case needs
    even more (#1265). A fixed single decimal renders every dilution below 0.05 as **"0.0x"** -
    and a dilution ratio is precisely where the significant digits all sit to the right of the
    point. Lima's tightest chronic dilution is 0.006987 and Findlay's is 0.009048; both published
    as "0.0x", which reads as *nothing* rather than as the two most effluent-dominated reaches on
    the network. `watermark.hydrology.basin._ratio_text` had already learned this on the artifact
    side ("two decimals silently flattens the whole violation band"); this is the same rule on
    the display side.

    That shared helper widened from a vanish-guard to the whole sub-1 range in #1267, so a ratio
    in ``[0.05, 1)`` now keeps two significant figures too (``0.37x`` where it used to read
    ``0.4x``). The ratio case wanted that already by the argument above; it simply had no symptom
    loud enough to force it, because the dilutions that embarrassed the old rule were the ones
    that vanished outright.
    """
    if not math.isfinite(m):
        return f"∞{_MULT_SIGN}"
    if m >= 10:
        return f"{_js_num(_js_round(m))}{_MULT_SIGN}"
    return f"{_js_to_fixed(m, _stat_decimals(m))}{_MULT_SIGN}"


# --- the chapter registry (the `study.ts` mirror) -----------------------------------------


@dataclass(frozen=True)
class _ChapterDef:
    """One study chapter's derivation inputs — the Python `StudyChapterDef`."""

    id: str
    required_feeds: tuple[str, ...] = ()
    # When True, the required feeds are alternatives — any ONE lifts the chapter out of gap.
    any_required: bool = False
    optional_feeds: tuple[str, ...] = ()
    gap: StudyGap = field(default_factory=lambda: StudyGap(would_screen="—", missing_record="—"))
    # Project-dependent chapters read `na` (watch state) for a facility-less site.
    project_dependent: bool = False
    # `probe` / `derive` names dispatch into _PROBES / _DERIVES (a frozen dataclass can't
    # carry the closures directly without upsetting hashability/mypy).
    probe: str | None = None
    derive: str | None = None


_NA_REASON = "No disclosed project — this chapter is computed the day one is on the record."
# The facility kinds whose primary row the study takes as its project (`STUDY_PROJECT_KINDS` in
# `web/packages/core/src/facility.ts`; a test holds the two together). A kind not listed here
# is refused: the chapters compute what a data-center campus would draw, and their gap sentences
# ask for a campus's records. `federal_installation` is listed for a recorded reason and not
# because a base is a campus: WPAFB's study hosts the enclave's own modules on that row
# (#1664). A kind added to `FacilityKind` is refused until someone lists it here on purpose.
_STUDY_PROJECT_KINDS = frozenset(
    {FacilityKind.DATA_CENTER.value, FacilityKind.FEDERAL_INSTALLATION.value}
)
# How a refused kind is named in the sentence a reader sees.
_KIND_LABELS = {
    FacilityKind.BATTERY_MANUFACTURER.value: "a battery manufacturer",
    FacilityKind.TREATMENT_WORKS.value: "a municipal wastewater treatment plant",
    FacilityKind.PAPER_MILL.value: "a paper mill",
    FacilityKind.STEAM_ELECTRIC_STATION.value: "a steam electric generating station",
}
# The ended lifecycle stages (#2418), as the `facility` feed spells them. Read from the model so
# a stage added there cannot be missed here.
_ENDED_STATUSES = frozenset(s.value for s in FACILITY_ENDED)

# The chapters whose screens the balance chapter aggregates (feed-shaped verdicts only).
# The record groups the two corpus-keyed chapters screen on (`study.ts` `ASSEMBLY_GROUPS` /
# `GOVERNANCE_GROUPS`).
_ASSEMBLY_GROUPS = ("land-assembly", "deeds")
_GOVERNANCE_GROUPS = ("local-legislation", "litigation")
_FISCAL_GROUPS = ("incentive-package",)

# What a register says the record HOLDS of each instrument (`incentive_instruments[].held`) —
# a closed vocabulary, because the fiscal chapter's sentence is chosen from it. Membership in
# `incentive-package` says a register exists; it does not say the executed agreement is in the
# corpus. A register resting on a resolution in a board's minutes is a true record of the
# AUTHORIZATION, and "the incentive instruments are on the record" printed over it asserts a
# presence the record does not hold — the mirror of the false absence this rule first removed.
FISCAL_HELD_EXECUTED = frozenset({"executed"})
"""The executed agreement itself is in the corpus."""
FISCAL_HELD_AUTHORIZED = frozenset(
    {"signed-ordinance", "signed-resolution", "authorizing-act-only"}
)
"""The act that authorizes or enacts the incentive is on the record — as signed legislation, or
as an adoption recorded in the body's own minutes — but no executed agreement is."""
FISCAL_HELD_UNADOPTED = frozenset({"bill-as-introduced", "unexecuted-form", "proposed-text"})
"""The instrument's TEXT is held, as a draft or a form, and nothing held shows it adopted."""
FISCAL_HELD_ABSENT = frozenset({"recital-only", "not-held"})
"""The register names the instrument and the record holds none of its text — it is known only
from another document's recital, or not at all."""
FISCAL_HELD_VOCAB = (
    FISCAL_HELD_EXECUTED | FISCAL_HELD_AUTHORIZED | FISCAL_HELD_UNADOPTED | FISCAL_HELD_ABSENT
)

FiscalStanding = Literal["executed", "authorized", "unadopted", "absent"]

_SCREEN_CHAPTER_IDS = (
    "water-supply",
    "discharge",
    "heat",
    "groundwater",
    "stormwater",
    "air",
    "labor",
    "power",
)

_CHAPTERS: tuple[_ChapterDef, ...] = (
    # --- Part I · The project (front matter) ---
    _ChapterDef(id="method", derive="data"),
    _ChapterDef(
        id="project",
        required_feeds=("facility",),
        gap=StudyGap(
            would_screen="the project this study screens — its operator, scale, load, and cooling design.",
            missing_record=(
                "a disclosed project — none is on the record at this site yet; "
                "the day one is, this chapter names it."
            ),
            producer=(
                "the operator's own filings — a permit application, a rezoning, "
                "an interconnection request"
            ),
        ),
        probe="project",
    ),
    _ChapterDef(
        id="assembly",
        # Corpus-keyed, not facility-keyed (#1969), and deliberately NOT project_dependent:
        # speculative assembly PRECEDES the announcement, which is the shape of the Lima story.
        required_feeds=("records",),
        gap=StudyGap(
            would_screen=(
                "how the project's land was assembled — the conveyance chain, "
                "the buyers of record, and the dates."
            ),
            missing_record=(
                "the recorded deeds and the option or purchase instruments for the campus "
                "parcels — none produced into this record."
            ),
            producer="the county recorder and auditor — recorded instruments are public records",
        ),
        probe="assembly",
    ),
    # --- Part II · The environment ---
    _ChapterDef(
        id="water-supply",
        required_feeds=("hydrology-scenarios",),
        optional_feeds=("water-seasonal-field",),
        gap=StudyGap(
            would_screen=(
                "how much water this project consumes at buildout — monthly, against the "
                "receiving water's cited design low flows."
            ),
            missing_record=(
                "a disclosed cooling method and a metered or contracted water quantity; "
                "neither is on the record here."
            ),
            producer=(
                "the water utility's contract, a wastewater permit application, "
                "or the operator's cooling-plant spec"
            ),
        ),
        probe="water-supply",
        project_dependent=True,
    ),
    _ChapterDef(
        id="discharge",
        required_feeds=("hydrology-scenarios",),
        optional_feeds=("rsei",),
        gap=StudyGap(
            would_screen=(
                "the discharge screened against the receiving stream's assimilative capacity "
                "at its cited design low flows."
            ),
            missing_record="a discharge characterization for this project — none has been filed.",
            producer="an NPDES permit application and its fact sheet",
        ),
    ),
    _ChapterDef(
        id="heat",
        required_feeds=("thermal",),
        gap=StudyGap(
            would_screen=(
                "how much heat the discharge adds to a reach screened against Ohio's numeric "
                "temperature criterion at its design low flows."
            ),
            missing_record="a thermal characterization for this project — none exists on the record.",
            producer="the NPDES application's thermal load sheet, or the permit's §316(a) demonstration",
        ),
        project_dependent=True,
    ),
    _ChapterDef(
        id="groundwater",
        required_feeds=("drawdown", "dewatering"),
        any_required=True,
        gap=StudyGap(
            would_screen=(
                "the wells within the drawdown radius, and whether construction dewatering "
                "was permitted and where the water went."
            ),
            missing_record="a well survey and any dewatering record — neither has been produced.",
            producer="state well logs, a dewatering permit, and the contractor's discharge records",
        ),
        project_dependent=True,
    ),
    _ChapterDef(
        id="stormwater",
        required_feeds=("reach-network",),
        # `campus-floodzone` is BASELINE context (#2373): the FEMA SFHA overlay of the campus
        # parcels. Alone it reads "baseline context only" — the rule `discharge` applies to
        # `rsei` — never `data`, because it screens no runoff.
        optional_feeds=("routed-hydrograph", "campus-floodzone"),
        gap=StudyGap(
            would_screen=(
                "the runoff a campus-scale impervious surface adds to the design storm, "
                "routed down the reach."
            ),
            missing_record="the site grading and drainage plan — requested, not produced.",
            producer="the site plan's grading/drainage sheets and the construction stormwater permit (NOI)",
        ),
        project_dependent=True,
    ),
    _ChapterDef(
        id="air",
        required_feeds=("air-dispersion",),
        optional_feeds=("air-dispersion-field", "air-scenarios"),
        gap=StudyGap(
            would_screen="the dispersion footprint of the campus's permitted backup-generator fleet.",
            missing_record=(
                "an air-permit application for this project's backup generators — none is on "
                "the record."
            ),
            producer="the state air permit application (PTI/Title V) and its emissions tables",
        ),
        probe="air",
        project_dependent=True,
    ),
    # --- Part III · The economy ---
    _ChapterDef(
        id="labor",
        required_feeds=("economics-baseline",),
        gap=StudyGap(
            would_screen="the local labor baseline every jobs claim should be read against.",
            missing_record="the county employment baseline — not yet assembled for this site.",
            producer="BLS QCEW and Census ACS — public series; this gap closes on the next export",
        ),
    ),
    _ChapterDef(
        id="power",
        required_feeds=("grid",),
        optional_feeds=("economics-demand-pressure", "energy-burden", "consumer-energy"),
        gap=StudyGap(
            would_screen=(
                "the campus's load against the serving utility's, balancing authority's, "
                "and state's annual load."
            ),
            missing_record="the site's grid backdrop — not yet assembled.",
            producer="EIA-861/930 — public series; this gap closes on the next export",
        ),
        probe="power",
    ),
    _ChapterDef(
        id="fiscal",
        optional_feeds=("local-incentives",),
        gap=StudyGap(
            would_screen=(
                "what tax revenue is being traded away and for how long, "
                "before the trade is approved."
            ),
            # Reworded at #1993, in the same change that made it false. Until then this read "the
            # abatement agreement, the school-board resolution, and the county auditor's abatement
            # report — all public records, none produced into this record", and #1993 publishes
            # exactly those first two at Lima (`agreements` — the Allen County CRA No. 1 Agreement
            # with Bistrozzi LLC; `statutory-notices` — the R.C. 3735.671 school-district notice
            # letters) and the whole executed package at Sidney and Urbana. A chapter must never
            # assert an absence beside a feed showing the thing. What is genuinely missing at every
            # site in the fleet is the ACCOUNTING, not the instrument.
            missing_record=(
                "the county auditor's abatement report and the year-by-year exemption ledger — "
                "public records, none produced into this record. Where the agreement itself is on "
                "the record it states the TERMS of the trade, never its cost to the taxing bodies."
            ),
            producer=(
                "the county auditor, the school board, and the enterprise-zone/CRA agreement itself"
            ),
        ),
        project_dependent=True,
        # The verdict is the site's own instruments first, the State's registers beside them.
        derive="fiscal",
    ),
    _ChapterDef(
        id="governance",
        # Corpus-keyed and deliberately NOT project_dependent (#1969): Mansfield carries a
        # governance record and no facility at all, and a project gate would read the corpus's
        # first documented REFUSAL as "nothing to say here".
        required_feeds=("records",),
        optional_feeds=("meetings",),
        gap=StudyGap(
            would_screen=(
                "the public decisions that approved or refused the project — the ordinances, "
                "resolutions, roll-call votes, and the minutes that carry them."
            ),
            missing_record=(
                "the legislative instruments and meeting minutes of the deciding bodies — "
                "none produced into this record."
            ),
            producer=(
                "the municipal clerk, the township trustees, and the county commissioners — "
                "R.C. 149.43 records"
            ),
        ),
        probe="governance",
    ),
    _ChapterDef(
        id="balance",
        gap=StudyGap(
            would_screen="the whole trade on one sheet — headroom given against benefits documented.",
            missing_record=(
                "no record of its own — it synthesizes the other chapters, and none of them "
                "has a record to draw on yet."
            ),
        ),
        project_dependent=True,
        derive="balance",
    ),
    # --- Part IV · What's missing (annex) ---
    _ChapterDef(id="missing", derive="data"),
)

_CHAPTER_IDS = frozenset(c.id for c in _CHAPTERS)

# Curated gap → lead joins, per site — the ONE owner (the `study.ts` copy retired at the
# feed cutover). Each entry says "this chapter's asks are ALREADY TRACKED as these leads";
# the study's gap panels and the annex inventory deep-link the board's own anchors, so the
# study and the leads board present ONE set of asks. Strictly curated, never a fuzzy
# keyword match (misattributing a gap is an evidentiary-discipline violation) — which is
# why a site whose leads don't correspond to a study ask (findlay, mansfield, wapakoneta,
# wpafb today) is simply absent, and why most chapters at a listed site carry no join.
#
# The test for an entry: the lead asks for the SAME instrument the chapter's gap names (its
# `missing_record` or `producer`) — the water agreement, the air PTI, the construction NOI,
# the CRA/TIF agreement. A lead that merely concerns the same subject (a permit lapse date,
# a zoning clause about cooling, a discharge route for the heat chapter) is not one.
STUDY_GAP_LEADS: Mapping[str, Mapping[str, tuple[str, ...]]] = {
    "lima": {
        "water-supply": ("FORCEMAIN-MGD", "LIMA-WWTP-SHARE", "H1-DRAW"),
        "discharge": ("WWTP-PARAM-ASSIM", "OEPA-2DP00130"),
        "heat": ("THERMAL-NO-LIMIT",),
        "groundwater": ("DEWATERING-DRYWELL-NW",),
        "stormwater": ("ASWCD-PLANS", "ASWCD-04"),
        "air": ("PTI-313MW", "GH-160"),
        "power": ("PTI-313MW", "AEP-LYKA-OPSB"),
        "fiscal": ("PRR-04", "GH-35"),
    },
    "bowling-green": {
        "groundwater": ("CONSTRUCTION-DEWATERING",),
        "air": ("CAMPUS-BACKUP-GENSETS",),
        "power": ("CAMPUS-BACKUP-GENSETS",),
        "fiscal": ("CRA-AGREEMENT-COVENANTS",),
    },
    "portsmouth": {
        "water-supply": ("COOLING", "WATER-SOURCE"),
        "fiscal": ("CRA-TERMS",),
    },
    "sandusky": {
        "water-supply": ("WATER-DRAW",),
        "fiscal": ("TIF-AGREEMENT",),
    },
    "sidney": {
        "water-supply": ("SIU-PERMIT", "COOLING-MODEL"),
        "air": ("AIR-PTI",),
    },
    "springfield": {
        "water-supply": ("WATER-300K",),
    },
    "troy-piqua": {
        "water-supply": ("WATER-AGREEMENT",),
        "stormwater": ("CONSTRUCTION-SWPPP",),
        "air": ("AIR-PTI",),
        "power": ("AIR-PTI", "CAMPUS-LOAD"),
    },
    "urbana": {
        "water-supply": ("URB-WATER-METER",),
    },
    "van-wert": {
        "air": ("AIR-PTI-YET-TO-APPLY",),
        "power": ("AIR-PTI-YET-TO-APPLY", "AEP-LOAD-FIGURE"),
        "fiscal": ("DEVELOPMENT-AGREEMENT",),
    },
    "west-union": {
        "water-supply": ("ACRWD-SERVICE-AGREEMENT",),
        "fiscal": ("COUNTY-CRA-JEDD-INSTRUMENTS",),
    },
    "wilmington": {
        "water-supply": ("WIL-WATER-RESERVATION",),
        "air": ("WIL-AIR-PTI",),
        "power": ("WIL-AIR-PTI", "WIL-PJM-500MW"),
    },
}

# The shared probe-level asks (`study.ts` `COOLING_GAP` / `LOAD_INSTRUMENT_GAP`).
_COOLING_GAP = StudyGap(
    would_screen="a single consumptive-draw figure against the receiving water's low-flow floor.",
    missing_record=(
        "any record of how the facility rejects heat — a water contract, a wastewater permit, "
        "or a cooling-plant spec; until one surfaces, the water figures stay a bracketed range "
        "across candidate archetypes."
    ),
    producer=(
        "the water utility, the wastewater permit file, or the operator's own "
        "engineering disclosure"
    ),
)

# The same ask where NOTHING was modelled (#1265). `_COOLING_GAP` closes on "the water figures
# stay a bracketed range across candidate archetypes" — true for a site whose buildout ran across
# archetypes, false for one whose scenario set is baseline-only, where there are no water figures
# at all. Naming a range the feed does not contain is the same class of claim as the "worst-case
# 0.0" this chapter already suppresses, so the no-draw case gets its own copy.
_NO_DRAW_GAP = StudyGap(
    would_screen="a single consumptive-draw figure against the receiving water's low-flow floor.",
    missing_record=(
        "any record of how the facility rejects heat — a water contract, a wastewater permit, "
        "or a cooling-plant spec; until one surfaces there is no quantity to screen, and no "
        "buildout is modelled here at all."
    ),
    producer=(
        "the water utility, the wastewater permit file, or the operator's own "
        "engineering disclosure"
    ),
)

_LOAD_INSTRUMENT_GAP = StudyGap(
    would_screen=(
        "the campus's share of the serving utility's, balancing authority's, and state's "
        "annual load, from a grounded load figure."
    ),
    missing_record="an air permit or interconnection filing that establishes the IT load.",
    producer="the state air-permit file or the RTO interconnection queue",
)


# --- derivation context -------------------------------------------------------------------


@dataclass(frozen=True)
class _Ctx:
    """The projector's read surface: the assembled payloads + counts + the facility domain."""

    site: str
    payloads: Mapping[str, Any]
    counts: Mapping[str, int]
    facility_domain: State


@dataclass(frozen=True)
class _Composition:
    stats: tuple[StudyStat, ...] = ()
    gaps: tuple[StudyGap, ...] = ()
    caveats: tuple[str, ...] = ()


_EMPTY = _Composition()


def _rows(ctx: _Ctx, name: str) -> list[dict[str, Any]]:
    v = ctx.payloads.get(name)
    return v if isinstance(v, list) else []


def _obj(ctx: _Ctx, name: str) -> dict[str, Any] | None:
    v = ctx.payloads.get(name)
    return v if isinstance(v, dict) else None


def _feed_rows(ctx: _Ctx, name: str) -> int:
    """A feed's row count (0 when absent) — never presence alone (`study.ts` `feedRows`):
    a present-but-empty collection (fort-wayne's zero-row scenarios) is NOT on the record."""
    return ctx.counts.get(name, 0)


def _record_group_rows(ctx: _Ctx, groups: tuple[str, ...]) -> int:
    """Rows in the site's OWN records feed carrying any of ``groups`` (`study.ts`
    ``recordGroupRows``) — the corpus-keyed primitive `assembly` / `governance` screen on.

    A raw read, matching the TS side: the frontend's readiness-gated ``citeGroups`` is the
    tempting reuse there, but a verdict that ran through a gate this projector cannot see would
    break parity the first time a site's record facet locked with rows on disk.
    """
    return sum(1 for r in _rows(ctx, "records") if r.get("group") in groups)


def _fiscal_standing(ctx: _Ctx) -> FiscalStanding | None:
    """The best standing any registered instrument holds (`study.ts` ``fiscalStanding``).

    ``None`` when the site has no ``incentive-package`` row at all. Otherwise the strongest of
    ``executed`` > ``authorized`` > ``unadopted`` > ``absent`` across every instrument in every
    register, read off the row's verbatim ``fields.incentive_instruments[].held``.

    A register with NO ``incentive_instruments`` list is the older whole-document shape (Sidney,
    Urbana), written before the vocabulary existed. It states its standing ONCE, as a top-level
    ``instruments_held:`` in the same vocabulary — Urbana's does, because its only agreement is a
    draft attached to the ordinance that authorizes it, and the default would have printed "the
    incentive instruments are on the record" over that. With neither key it reads ``executed``,
    which is what the rule said of it before and what Sidney's register is.

    Two deliberate defaults, then, pulling opposite ways: silence in the older shape reads
    ``executed``; a value OUTSIDE the vocabulary reads ``absent``, the floor, never the
    flattering direction — a typo must not promote a draft to an agreement, or an absence to a
    draft (``test_site_records_reach`` refuses one in a committed register).

    ``absent`` is its own standing because a register can exist and hold nothing: every instrument
    ``not-held`` or known only by recital. "On the record only as a proposed text" said of that
    register would claim a text the record does not have.
    """
    rows = [r for r in _rows(ctx, "records") if r.get("group") in _FISCAL_GROUPS]
    if not rows:
        return None
    best: FiscalStanding = "absent"
    for r in rows:
        fields = r.get("fields")
        instruments = fields.get("incentive_instruments") if isinstance(fields, dict) else None
        if not isinstance(instruments, list):
            whole = fields.get("instruments_held") if isinstance(fields, dict) else None
            if whole is None:
                return "executed"
            helds: list[Any] = [whole]
        else:
            helds = [i.get("held") if isinstance(i, dict) else None for i in instruments]
        for held in helds:
            if held in FISCAL_HELD_EXECUTED:
                return "executed"
            if held in FISCAL_HELD_AUTHORIZED:
                best = "authorized"
            elif held in FISCAL_HELD_UNADOPTED and best == "absent":
                best = "unadopted"
    return best


_FISCAL_NO_ACCOUNTING = (
    "no auditor's abatement report and no exemption ledger says what the trade cost"
)
_FISCAL_EXECUTED_HEAD = "the incentive instruments are on the record"
_FISCAL_AUTHORIZED_HEAD = (
    "the acts that authorize the incentives are on the record, but no executed agreement is"
)

# --- the State's registers (`local-incentives`, contract 2.20.0) ----------------------------
# register -> (what the State calls the list, the instrument it lists, its article)
_REGISTER_WORDS = {
    "cra": ("community reinvestment area register", "CRA agreement", "a"),
    "ez": ("enterprise zone register", "enterprise zone agreement", "an"),
    "tif": ("TIF register", "TIF", "a"),
}


def _usd(amount: float) -> str:
    """A filed amount: whole dollars bare, cents kept (`study.ts` ``usd``)."""
    return f"${amount:,.0f}" if amount == int(amount) else f"${amount:,.2f}"


def _filed(
    report: Mapping[str, Any], measure: str, prop: str | None = None
) -> list[dict[str, Any]]:
    """The report's non-blank figures of one measure. A null is a blank, never a zero."""
    return [
        f
        for f in report["figures"]
        if f["measure"] == measure
        and f["amount_usd"] is not None
        and (prop is None or f["property"] == prop)
    ]


def _all_zero(report: Mapping[str, Any]) -> bool:
    forgone = _filed(report, "forgone")
    return bool(forgone) and all(f["amount_usd"] == 0 for f in forgone)


def _report_qualifies(report: Mapping[str, Any], first_tax_year: int | None) -> bool:
    """Whether one annual report states what an exemption forgave (`study.ts` ``reportQualifies``).

    It must name its year and carry a forgone figure. A figure above zero is enough. A zero counts
    only for a year AFTER the exemption's first tax year, because a zero filed before the exemption
    began reads as "no cost" and says nothing. The first tax year itself does not count: the State
    does not define which tax year its figure covers, and Ohio real property tax is generally paid
    a year in arrears, so a zero filed for that year can still describe the year before it.
    """
    year = _figure_year(report)
    forgone = _filed(report, "forgone")
    if year is None or not forgone:
        return False
    if any(f["amount_usd"] > 0 for f in forgone):
        return True
    return _all_zero(report) and first_tax_year is not None and first_tax_year < year


def _figure_year(report: Mapping[str, Any]) -> int | None:
    """The year a report's forgone figure is about (`study.ts` ``figureYear``).

    A "previous year" figure is about the year before its report. ``None`` where the report names
    no year.
    """
    year = report.get("report_year")
    if year is None:
        return None
    lag = 1 if any(f["column"] == "previous year" for f in _filed(report, "forgone")) else 0
    return int(year) - lag


def _figures_text(report: Mapping[str, Any]) -> str:
    """The filed figures in the source's words; its column is named wherever it is not ``cy``."""
    parts: list[str] = []
    for measure in ("paid", "forgone"):
        if not _filed(report, measure):
            parts.append(f"tax {measure} left blank")
            continue
        for prop in ("real", "personal"):
            seen: list[float] = []
            for f in _filed(report, measure, prop):
                if f["amount_usd"] in seen:
                    continue  # the year and running columns agree: one figure, said once
                seen.append(f["amount_usd"])
                column = "" if f["column"] == "cy" else f' (its "{f["column"]}" column)'
                parts.append(f"{_usd(f['amount_usd'])} {prop} property tax {measure}{column}")
    return " and ".join([", ".join(parts[:-1]), parts[-1]])


def _searched(row: Mapping[str, Any]) -> str:
    """What a miss rests on, by kind of key (`study.ts` ``searched``).

    The name terms themselves are the reviewer's search fragments, so the sentence names the
    column they were looked for in. A search with one kind of key says ``only``: a name search
    cannot see an agreement filed under another name.
    """
    name = "project name" if row["register"] == "tif" else "company name"
    county = row.get("search_county") if row.get("search_scope") == "county" else None
    area = row.get("search_area")
    if not area:
        if county:
            return f"searched by {name} only, and only within {county} County"
        return f"searched statewide by {name} only"
    by_area = f"searched statewide by area number {area}"
    if not row.get("search_text"):
        return f"{by_area} only"
    return f"{by_area} and{f', within {county} County only,' if county else ''} by {name}"


def _county_quiet(row: Mapping[str, Any], instrument: str) -> str:
    """Said only when the county's newest row predates the instrument (`study.ts` ``countyQuiet``).

    The register then shows that county nothing so recent, which weakens the miss.
    """
    newest, adopted = row.get("county_newest_date"), row.get("instrument_adopted")
    if not newest or not adopted or newest >= adopted:
        return ""
    return (
        f"; the newest row there for {row['search_county']} County is dated {newest}, before the "
        f"{instrument}'s adoption on {adopted}"
    )


def _register_sentence(row: Mapping[str, Any]) -> str | None:
    """What the State's register adds about one instrument (`study.ts` ``registerSentence``).

    Every sentence is dated, and says no more than the review did: a match is stated with the key
    it rests on, a miss with what was searched, and a miss is a fact about the register on that date
    whose reason is open.
    """
    if row["status"] not in ("matched", "not_found"):
        return None
    register, instrument, article = _REGISTER_WORDS[row["register"]]
    asof = row["register_data_date"]
    if row["status"] == "not_found":
        return (
            f"no row for the {instrument} is on the State's {register} [reference] as of {asof}, "
            f"{_searched(row)}{_county_quiet(row, instrument)}; why it is absent is [open]"
        )

    # The key alone: what follows the semicolon is the reviewer's note on the source.
    key = row["matched_on"].split(";")[0]
    rate, term = row.get("rate_pct"), row.get("term_years")
    terms = f", at an incentive rate of {_js_num(rate)}%" if rate is not None else ""
    if term is not None:
        terms += f"{'' if terms else ','} for {_js_num(term)} years"
    listed = (
        f"the State's {register} [reference], as of {asof}, lists {article} {instrument} matched to this "
        f"site's on {key}{terms}"
    )
    if row["register"] == "tif":
        return f"{listed}; that register publishes no dollar figure for any TIF"

    first = row.get("exemption_first_tax_year")
    dated = [
        r
        for r in row["reports"]
        if r["report_year"] is not None and (_filed(r, "paid") or _filed(r, "forgone"))
    ]
    if not dated:
        return f"{listed}; no annual report on it names a year and states a tax figure"
    qualifying = [r for r in dated if _report_qualifies(r, first)]
    report = max(qualifying or dated, key=lambda r: r["report_year"])
    sentence = (
        f"{listed}; the {report['report_year']} report on it shows {_figures_text(report)}, as "
        "the local government filed them, not as an auditor reported them"
    )
    if not _all_zero(report):
        return sentence
    if qualifying:
        return f"{sentence}, and the exemption began with tax year {first}"
    if first is None:
        began = "is not established on this record"
    elif first == _figure_year(report):
        # The one year the tightened rule exists for: the exemption had begun, on paper, but the
        # State does not say which tax year its figure covers.
        began = (
            f"is {first}, the same year as that figure, and the State does not define which tax "
            "year its figure covers"
        )
    else:
        began = f"is {first}, too late for that report to cover it"
    return (
        f"{sentence}; the exemption's first tax year {began}, so the $0 does not show that the "
        "exemption forgoes nothing"
    )


def fiscal_verdict(
    standing: FiscalStanding | None, register_rows: Sequence[Mapping[str, Any]]
) -> tuple[StudyChapterStatus, list[str]]:
    """The fiscal verdict: the site's own record first, then the State's registers beside it.

    Pure over the standing and the feed rows, so ``study.ts`` ``fiscalVerdict`` is held to the same
    cases (``web/packages/core/src/study.fiscalRegister.fixture.json``).

    ``data`` needs a reviewed match whose annual report qualifies (:func:`_report_qualifies`) AND
    an instrument, or the act that authorized one, in the site's own record. A State row never
    stands in for that record: where the site holds only a draft, or nothing, a listing leaves the
    chapter a ``gap`` and a qualifying report lifts it to ``partial``, because a filed figure is on
    the record even though the trade's terms are not.
    """
    matched = [r for r in register_rows if r["status"] == "matched"]
    qualifies = any(
        _report_qualifies(report, row.get("exemption_first_tax_year"))
        for row in matched
        for report in row["reports"]
    )
    register = [s for s in (_register_sentence(r) for r in register_rows) if s is not None]
    status: StudyChapterStatus
    if standing == "executed":
        status = "data" if qualifies else "partial"
        head = _FISCAL_EXECUTED_HEAD
        if not qualifies:
            head += f", but the accounting is not — {_FISCAL_NO_ACCOUNTING}"
    elif standing == "authorized":
        status = "data" if qualifies else "partial"
        head = _FISCAL_AUTHORIZED_HEAD
        if not qualifies:
            head += f", and neither is the accounting — {_FISCAL_NO_ACCOUNTING}"
    elif standing == "unadopted":
        # A draft is not a trade. The register is real and stays citable, but nothing in it
        # shows an incentive granted, so the chapter is still the finding.
        status = "partial" if qualifies else "gap"
        head = "an incentive instrument is on the record only as a proposed or unexecuted text" + (
            ", and no auditor's abatement report is on the record"
            if matched
            else " — nothing held shows it adopted, and no fiscal accounting is on the record"
        )
    else:
        # No register, or a register that names instruments and holds none of them (`absent`):
        # either way the record has no instrument text to point at. Beside a matched State row
        # "no fiscal accounting and no incentive instrument" would deny what the row shows.
        status = "partial" if qualifies else "gap"
        head = (
            "no incentive instrument's own text is on the record, and no auditor's abatement "
            "report is"
            if matched
            else "no fiscal accounting and no incentive instrument is on the record"
        )
    return (status, [head, *register])


def _primary_row(ctx: _Ctx) -> dict[str, Any] | None:
    rows = _rows(ctx, "facility")
    return next((r for r in rows if r.get("is_primary")), rows[0] if rows else None)


def _resolve_facility(ctx: _Ctx) -> dict[str, Any] | None:
    """The primary campus row (`resolveStudyFacility` with no key — the v1 emission).

    ``None`` when that project has ENDED (#2418). The study computes what a project would draw,
    and a withdrawn, rejected or decommissioned one draws nothing: its project-dependent
    chapters read ``na`` (:func:`_na_reason`) and no composer is handed its disclosed load.

    A primary facility that is not a campus is refused too (#2418, :func:`_other_kind_row`). A
    paper mill is on the record, and none of these chapters describes it.
    """
    row = _primary_row(ctx)
    if row is not None and row.get("status") in _ENDED_STATUSES:
        return None
    if row is not None and _row_kind(row) not in _STUDY_PROJECT_KINDS:
        return None
    return row


def _row_kind(row: dict[str, Any]) -> str:
    """A facility row's kind; a row written before `kind` existed is a data center."""
    return str(row.get("kind") or FacilityKind.DATA_CENTER.value)


def _na_reason(ctx: _Ctx) -> str:
    """Why a project-dependent chapter is not applicable (`studyNaReason` in ``study.ts``).

    "No disclosed project" would be false of a project that ended: it is on the record, with a
    citation for its ending. It would be false of a paper mill for the same reason. The three
    cases share a verdict and not a sentence.
    """
    row = _ended_row(ctx)
    if row is not None:
        cited = f": {row['status_citation']}" if row.get("status_citation") else ""
        return (
            f"The project was {row['status']}{cited}. There is no load to compute this chapter "
            "for; what was proposed stays on the facility record."
        )
    other = _other_kind_row(ctx)
    if other is not None:
        kind = _row_kind(other)
        label = _KIND_LABELS.get(kind, f"a {kind.replace('_', ' ')}")
        return (
            f"{other['name']} is {label}. This chapter uses a data-center model "
            "that does not apply to this facility. See the facility record for documented activity."
        )
    return _NA_REASON


def _other_kind_row(ctx: _Ctx) -> dict[str, Any] | None:
    """The primary facility row when it is a live project of a kind the study does not take."""
    row = _primary_row(ctx)
    if row is None or row.get("status") in _ENDED_STATUSES:
        return None
    return row if _row_kind(row) not in _STUDY_PROJECT_KINDS else None


def _ended_row(ctx: _Ctx) -> dict[str, Any] | None:
    """The primary facility row when its project has ended, else ``None``."""
    row = _primary_row(ctx)
    return row if row is not None and row.get("status") in _ENDED_STATUSES else None


_AIR_PROGRAM = re.compile(r"\bair\b", re.IGNORECASE)


def _chapter_gap(d: _ChapterDef, ctx: _Ctx, facility: dict[str, Any] | None) -> StudyGap:
    """A chapter's gap framing, narrowed to what is ACTUALLY missing for this site (#1983).

    ``_ChapterDef.gap`` is written for the common case, which for ``water-supply`` is a facility
    that discloses neither its cooling method nor a water quantity. A facility that DOES disclose
    the method (West Union / Buck Canyon: hybrid/adiabatic, ~97% air, from Amazon's own brochure)
    would otherwise be told the method is missing — asserting an absence the record contradicts.
    The gap is narrowed to the quantity, which is the half genuinely `[open]`.

    ``off`` is deliberately NOT a disclosed method here: it means there is no cooling-water load
    to quantify at all (a federal enclave — WPAFB), so narrowing the gap to "no quantity" would
    assert a missing figure that the archetype says cannot exist.
    """
    if d.id == "air":
        return _air_gap(d, ctx, facility)
    if (
        d.id == "water-supply"
        and facility is not None
        and facility.get("cooling_model") not in (None, "off")
        and not _cooling_undisclosed(ctx, facility)
    ):
        return d.gap.model_copy(
            update={
                "missing_record": (
                    "a metered, contracted or permit-grounded water quantity — the cooling "
                    "method is disclosed here, but no quantity is."
                )
            }
        )
    return d.gap


def _air_gap(d: _ChapterDef, ctx: _Ctx, facility: dict[str, Any] | None) -> StudyGap:
    """`study.ts` `airGap` — which of three air records this site holds (#1998).

    1. Nothing filed for the backup fleet: ``_ChapterDef.gap`` as written.
    2. An application is pending and no instrument naming the fleet is on record.
    3. A permit naming the fleet, draft or final, is on record. Nothing is missing from the
       record; the dispersion screen itself has not been run, so neither field may send a
       reader after a document.

    State 3 is read off the facility row, never the permit records: a row that carries an
    ``air_permit_citation`` and a disclosed genset fleet IS the statement that a permit names
    the fleet, whichever agency issued it and however its custodian spells itself.
    ``genset_rating_basis`` supplies draft-or-final: ``draft_pending`` is the one grade with no
    issued permit (``GensetRatingBasis``). ``derived`` reads as issued, which holds for the one
    fleet graded so (Fort Wayne's Title V); a fleet derived from a draft would need its own grade.
    """
    if (
        facility is not None
        and facility.get("air_permit_citation")
        and facility.get("genset_count") is not None
    ):
        instrument = (
            "a DRAFT air permit naming the generator fleet is already on the record, with no "
            "final issued."
            if facility.get("genset_rating_basis") == "draft_pending"
            else "the final air permit naming the generator fleet is already on the record."
        )
        return d.gap.model_copy(
            update={
                "missing_record": (
                    f"a dispersion screen, which has not been run for this site — {instrument}"
                ),
                "producer": (
                    "whoever runs a dispersion model on the emission units that permit names — "
                    "an analysis step, not a records request"
                ),
            }
        )
    if _air_application_pending(ctx):
        return d.gap.model_copy(
            update={
                "missing_record": (
                    "a DRAFT permit or public notice — an air-permit application is on the "
                    "record here, but the document that names the generator fleet has not issued."
                ),
                # The producer moves with the gap. Naming "the air permit application" as what
                # would close this reads as a document nobody has requested, on a site where it
                # is already filed — it sends a reader to the wrong instrument.
                "producer": (
                    "the state air agency's draft permit or public notice for the pending "
                    "application, and its emission-unit inventory"
                ),
            }
        )
    return d.gap


def _air_application_pending(ctx: _Ctx) -> bool:
    """`study.ts` `airApplicationPending` — an air filing on record with no final permit yet.

    Read off each permit record's own ``program``, ``action`` and ``permit_no``, not its
    ``agency``: custodians spell the air division several ways, and some name none. A permit
    number that has reached a final is not pending, so an issued permit for some other emitter
    (Bowling Green's Apollo plant) never reads as an application for the campus's generators.
    """
    pending: set[str] = set()
    final: set[str] = set()
    for r in _rows(ctx, "records"):
        fields = r.get("fields")
        if r.get("group") not in ("permits-epa", "permits-idem") or not isinstance(fields, dict):
            continue
        if not _AIR_PROGRAM.search(str(fields.get("program") or "")):
            continue
        permit = str(fields.get("permit_no") or r.get("rel"))
        action = str(fields.get("action") or "").lower()
        if action.startswith(("final", "issued")):
            final.add(permit)
        elif action.startswith(("application", "draft")):
            pending.add(permit)
    return bool(pending - final)


def _modelled_campus_draw(ctx: _Ctx) -> bool:
    """`study.ts` `modelledCampusDraw`: does ANY scenario actually model a campus draw? (#1265)

    A scenario set is not required to contain a buildout. Where the cooling method AND the
    water quantity are both undisclosed, ``buildout_scenario`` refuses to invent a demand, so
    the site commits the baseline alone (``watermark scenario --baseline-only``) and the
    receiving water's own burden is what the set carries.

    That distinction has to reach the prose, because a baseline-only set otherwise reads as a
    *finding*: the worst-case draw across it is 0.0, which is not a worst case — it is the
    absence of a modelled one — and the undisclosed-method caveat would describe a bracketed
    range across archetypes that no row in the set contains.
    """
    for r in _rows(ctx, "hydrology-scenarios"):
        scenario = r.get("scenario") or {}
        model = r.get("cooling_model") or scenario.get("cooling_model")
        if model is not None and model != "off":
            return True
        if (scenario.get("cooling_demand") or {}).get("value"):
            return True
    return False


def _cooling_undisclosed(ctx: _Ctx, facility: dict[str, Any] | None) -> bool:
    """`study.ts` `coolingUndisclosed`: the scenario rows' probe (#1057) OR the facility row."""
    if facility is not None and facility.get("cooling_model") == "unknown":
        return True
    for r in _rows(ctx, "hydrology-scenarios"):
        scenario = r.get("scenario") or {}
        cm = r.get("cooling_model")
        if cm is None:
            cm = scenario.get("cooling_model")
        if cm == "unknown" or (scenario.get("basis") or {}).get("method_disclosed") is False:
            return True
    return False


def _contracted_demand(ctx: _Ctx) -> bool:
    """`study.ts` `contractedDemand` — a shipped scenario whose intake the RECORD states (#1995).

    An undisclosed cooling method usually means the water figures are a bracketed range across
    candidate archetypes, and the probe says so. Sidney inverts that: the method is undisclosed
    but the gallons are in an executed service agreement, so its intake ships `source: document`.
    Telling a reader those figures are a bracket would be false — the bracket is the cross-check
    sitting beside them, not the headline.
    """
    for r in _rows(ctx, "hydrology-scenarios"):
        demand = ((r.get("scenario") or {}).get("cooling_demand")) or {}
        if demand.get("source") == "document" and (demand.get("value") or 0) > 0:
            return True
    return False


def _facility_load_available(ctx: _Ctx, facility: dict[str, Any] | None) -> bool:
    """Keep a document-backed cooling method from upgrading a screening load."""
    if ctx.facility_domain != "live":
        return False
    # Older feeds predate the per-load grade. Preserve their domain fallback.
    if not facility or _row_kind(facility) != FacilityKind.DATA_CENTER.value:
        return True
    return "it_load_grounding" not in facility or facility["it_load_grounding"] in _GROUNDED_LOADS


def _dispersion_not_run(ctx: _Ctx) -> list[str]:
    """`study.ts` `dispersionNotRun` — the air chapter's probe.

    The chapter screens a dispersion footprint, and the ``air-dispersion`` feed exists the moment
    a site has a facility and a wired permit: its rows carry the model deck's scope and the NAAQS
    basis whether or not the engine ran. A row is a RUN only when it is ``available`` and holds
    at least one screen. The chapter is ``data`` only when EVERY pollutant the site screens has
    such a row: one current pollutant must not stand for a site whose other run went stale, since
    the stale one may be the one over its standard. Otherwise it is ``partial`` and says which
    pollutant's run is stale or absent. The inventory is named only where the ``air-scenarios``
    feed carries it.
    """
    return dispersion_flags(
        _rows(ctx, "air-dispersion"), has_inventory=_feed_rows(ctx, "air-scenarios") > 0
    )


def _plural_runs(pollutants: list[str]) -> str:
    """``the NOx run is`` / ``the NOx and CO runs are`` — the subject of a flag sentence."""
    names = " and ".join(pollutants)
    return f"the {names} run is" if len(pollutants) == 1 else f"the {names} runs are"


def dispersion_flags(rows: list[dict[str, Any]], *, has_inventory: bool) -> list[str]:
    """`study.ts` `dispersionFlags` — why the air chapter is not ``data``; empty when it is.

    Pure over the feed rows so the two languages can be held to one fixture
    (``web/packages/core/src/study.airFlags.fixture.json``).
    """
    ran = [r for r in rows if r.get("available") and r.get("screens")]
    if rows and len(ran) == len(rows):
        return []
    rest = [r for r in rows if not (r.get("available") and r.get("screens"))]
    stale = [str(r.get("pollutant")) for r in rest if (r.get("run") or {}).get("state") == "stale"]
    absent = [str(r.get("pollutant")) for r in rest if (r.get("run") or {}).get("state") != "stale"]
    if not ran and not stale:
        on_record = (
            "the permit-basis emissions inventory and the dispersion model deck are"
            if has_inventory
            else "the dispersion model deck is"
        )
        return [
            f"{on_record} on the record, but the dispersion engine has not been run — no "
            "concentration is published"
        ]
    flags: list[str] = []
    if stale:
        flags.append(
            f"{_plural_runs(stale)} stale: the inputs changed after modeling, so the "
            "concentrations are withheld until a re-run"
        )
    if absent:
        flags.append(f"{_plural_runs(absent)} not committed, so no concentration is published")
    if ran:
        screened = " and ".join(str(r.get("pollutant")) for r in ran)
        flags.append(
            f"the published screen covers only {screened}, which says nothing about the rest"
        )
    return flags


# --- status derivation (`chapterAvailability`) ----------------------------------------------


def _probes(d: _ChapterDef, ctx: _Ctx, facility: dict[str, Any] | None) -> list[str]:
    if d.probe == "project":
        if _facility_load_available(ctx, facility):
            return []
        # A facility whose load is entirely `[open]` has no bracket to describe (#1983): saying
        # "a screening bracket" would assert a figure the record does not carry. West Union /
        # Buck Canyon is the first — the campus is disclosed, but the only MW on the record is
        # filed for an unnamed customer, so `SiteFacility.it_load_mw` is None.
        if facility is not None and facility.get("it_load_mw") is None:
            return [
                "the facility is disclosed but its IT load is not instrument-grounded — no "
                "instrument on the record states it"
            ]
        return [
            "the IT load on the record is a screening bracket, not an instrument-grounded figure"
        ]
    if d.probe == "water-supply":
        if _cooling_undisclosed(ctx, facility):
            if _contracted_demand(ctx):
                return [
                    "cooling method undisclosed — but the water quantity is CONTRACTED, so the "
                    "figures are a stated account rather than a bracketed range; what stays open "
                    "is how the heat is rejected, not how much water it takes"
                ]
            if not _modelled_campus_draw(ctx):
                # Neither disclosed method nor disclosed quantity, so nothing was modelled at
                # all — say that, rather than describing a bracket the set does not contain.
                return [
                    "no campus water draw is on the record — neither a disclosed cooling method "
                    "nor a metered or contracted quantity — so no buildout is modelled here; "
                    "what stands is the receiving water's own existing burden"
                ]
            return [
                "cooling method undisclosed — the water figures are a bracketed range across "
                "candidate archetypes, not an estimate"
            ]
        return []
    if d.probe == "assembly":
        if _record_group_rows(ctx, _ASSEMBLY_GROUPS) > 0:
            return []
        return [
            "the record carries no conveyance instrument — the land history has not been "
            "produced for this site"
        ]
    if d.probe == "governance":
        if _record_group_rows(ctx, _GOVERNANCE_GROUPS) > 0 or _feed_rows(ctx, "meetings") > 0:
            return []
        return [
            "the record carries no legislative instrument and no minutes — the decision path "
            "has not been produced for this site"
        ]
    if d.probe == "air":
        return _dispersion_not_run(ctx)
    if d.probe == "power":
        if facility is None:
            return [
                "no disclosed campus load to size against the grid — the backdrop stands on its own"
            ]
        if _facility_load_available(ctx, facility):
            return []
        if facility.get("it_load_mw") is None:
            return ["IT demand is undisclosed, so the campus share of utility load remains open"]
        return [
            "the campus load is a screening bracket — the demand-pressure read is withheld "
            "until an instrument grounds it"
        ]
    return []


def _probe_or_data(
    d: _ChapterDef, ctx: _Ctx, facility: dict[str, Any] | None
) -> tuple[StudyChapterStatus, list[str]]:
    flags = _probes(d, ctx, facility)
    return ("partial", flags) if flags else ("data", [])


def _derive(
    d: _ChapterDef, ctx: _Ctx, facility: dict[str, Any] | None
) -> tuple[StudyChapterStatus, list[str]]:
    if d.derive == "data":
        return ("data", [])
    if d.derive == "fiscal":
        # Not blind to the record (#1993). `incentive-package` is the one group whose definition is
        # sufficient on its own: a per-site register of the incentive and development instruments
        # for one campus. `agreements` deliberately does NOT gate here even though Lima's CRA
        # agreement sits in it, because that group also holds an NDA and an intergovernmental
        # treatment agreement — membership alone would not justify the claim, and a site whose only
        # `agreements` row was an NDA would flip on nothing.
        #
        # The sentence then follows what the register says the record HOLDS, never the row's mere
        # existence: an executed agreement, the act that authorized one, or only a draft. Beside
        # it, what the State's own registers say about each instrument (`local-incentives`).
        return fiscal_verdict(_fiscal_standing(ctx), _rows(ctx, "local-incentives"))
    return _balance_verdict([_availability(_chapter(cid), ctx)[0] for cid in _SCREEN_CHAPTER_IDS])


def _balance_verdict(
    screened: Sequence[StudyChapterStatus],
) -> tuple[StudyChapterStatus, list[str]]:
    """An aggregate verdict over the screened chapters (never fiscal's designed gap, never the
    balance itself): all data ⇒ data; anything on the record ⇒ partial; nothing ⇒ gap."""
    statuses = [s for s in screened if s != "na"]
    data = sum(1 for s in statuses if s == "data")
    partial = sum(1 for s in statuses if s == "partial")
    if statuses and data == len(statuses):
        return ("data", [])
    if data + partial > 0:
        return (
            "partial",
            [
                f"synthesizes the screened chapters — {data} on the record, {partial} partial, "
                f"{len(statuses) - data - partial} gap"
            ],
        )
    return ("gap", ["none of the screened chapters has a record to balance yet"])


def _chapter(chapter_id: str) -> _ChapterDef:
    for c in _CHAPTERS:
        if c.id == chapter_id:
            return c
    raise KeyError(f"Unknown study chapter {chapter_id!r}")


def _availability(d: _ChapterDef, ctx: _Ctx) -> tuple[StudyChapterStatus, list[str]]:
    """A chapter's verdict — feed presence + row counts + content probes (`chapterAvailability`)."""
    facility = _resolve_facility(ctx)
    if d.project_dependent and facility is None:
        return ("na", [_na_reason(ctx)])
    # The project chapter is not project-dependent (with no project, it IS the gap). With an
    # ended one it would otherwise read `data` over an empty composition, since the facility
    # feed is present and the composer is handed nothing. Say what happened instead (#2418).
    if d.id == "project" and (_ended_row(ctx) is not None or _other_kind_row(ctx) is not None):
        return ("na", [_na_reason(ctx)])
    if d.derive is not None:
        return _derive(d, ctx, facility)

    present = [f for f in d.required_feeds if _feed_rows(ctx, f) > 0]
    optional_present = [f for f in d.optional_feeds if _feed_rows(ctx, f) > 0]
    if not present and not optional_present:
        return ("gap", [_chapter_gap(d, ctx, facility).missing_record])
    if len(present) < len(d.required_feeds):
        # `any_required` feeds are alternatives (either groundwater screen suffices).
        if d.any_required and present:
            return _probe_or_data(d, ctx, facility)
        missing = [f for f in d.required_feeds if f not in present]
        return (
            "partial",
            ["baseline context only — the project-side record has not been produced"]
            if not present
            else [f"no {f} on the record for this site" for f in missing],
        )
    return _probe_or_data(d, ctx, facility)


# --- composers ------------------------------------------------------------------------------


def _stat_decimals(value: object) -> int:
    """`study.ts` `statDecimals` — one decimal at or above 1, two significant figures below it.

    Every headline stat used to round to one decimal, which suited the magnitudes this study was
    first built on. Two separate findings say it does not suit the ones it works in now, and both
    are about the same thing: a design low flow is a sub-1 number, and one decimal cannot carry it.

    The first was a value that VANISHED. Sidney's contracted cooling draw is 0.0146 cfs (3.44M
    gal/yr, `[verified]` in an executed service agreement) and rendered as **"0 cfs"** — a reader
    takes that as *no draw*, a different claim from *a very small one* and the wrong one (#1995).

    The second is a value that merely SHIFTED, which is subtler and was live in three committed
    bundles. Van Wert's Town Creek 7Q10 is **0.16 cfs** and published as **"0.2"** — off by 25%,
    on the denominator its whole effluent-dominance finding rests on (0.16 cfs against a 6.19 cfs
    design discharge is the 0.03:1 dilution the screen flags as a violation). It did not vanish,
    so the first fix's guard never fired. Findlay's 0.21 and Lima's low flow had the same shift.

    So the rule is stated once, for the whole sub-1 range, rather than patched per symptom: below
    1 a stat keeps **two significant figures**. That subsumes the vanish guard exactly — it is the
    same ``1 - floor(log10)`` expression, just no longer gated on the value rounding to zero — and
    leaves everything at or above 1 untouched. Four committed stats move, three of them the
    receiving low flow itself.
    """
    if not isinstance(value, int | float) or isinstance(value, bool):
        return 1
    if value == 0 or abs(float(value)) >= 1:
        return 1
    return 1 - math.floor(math.log10(abs(float(value))))


def _pv_stat(
    label: str,
    pv: Mapping[str, Any] | None,
    evidence: StudyEvidence,
    *,
    basis: StudyBasis | None = None,
    sub: str | None = None,
    source: str | None = None,
) -> StudyStat | None:
    """`study.ts` `pvStat` — a ProvenancedValue as a headline stat, or None when empty.

    ``source`` overrides the value's own ``source`` kind when given (the TS `extra` spread).
    """
    if pv is None or pv.get("value") is None:
        return None
    return StudyStat(
        label=label,
        value=_fmt_ranged(
            pv.get("value"), pv.get("low"), pv.get("high"), _stat_decimals(pv.get("value"))
        ),
        unit=pv.get("unit"),
        evidence=evidence,
        basis=basis,
        sub=sub,
        source=source if source is not None else pv.get("source"),
    )


def _compose_project(ctx: _Ctx, facility: dict[str, Any] | None) -> _Composition:
    if facility is None:
        return _EMPTY
    stats: list[StudyStat] = []
    if record := facility.get("infrastructure"):
        stats.append(
            StudyStat(
                label=record["metric"],
                value=_js_num(record["quantity"]),
                unit=record["unit"],
                evidence="verified",
                sub=record["scope"],
                source=record["citation"],
            )
        )
    if capacity := facility.get("design_capacity"):
        stats.append(
            StudyStat(
                label="Campus design capacity",
                value=_js_num(capacity["mw"]),
                unit="MW",
                evidence="verified",
                sub="Whole campus including overhead. IT demand and actual draw remain separate.",
                source=capacity["citation"],
            )
        )
    it_load = facility.get("it_load_mw")
    low = facility.get("it_load_low_mw")
    high = facility.get("it_load_high_mw")
    if (
        it_load is not None
        and low == it_load == high
        and facility.get("it_load_grounding") == "disclosure"
    ):
        stats.append(
            StudyStat(
                label="IT load",
                value=_js_num(it_load),
                unit="MW",
                evidence="verified",
                basis="grounded",
                sub="Approximate design capacity. Actual demand remains open.",
                source=facility.get("it_load_citation"),
            )
        )
    elif low is not None or it_load is not None:
        grounded = _facility_load_available(ctx, facility)
        value = (
            f"{_js_num(_js_round(low))}{_EN_DASH}{_js_num(_js_round(high))}"
            if low is not None and high is not None
            else _js_num(_js_round(it_load if it_load is not None else (low or 0)))
        )
        stats.append(
            StudyStat(
                label="IT load",
                value=value,
                unit="MW",
                evidence="inference",
                basis="modeled",
                sub=(
                    "bracket grounded by an instrument on the record"
                    if grounded
                    else "screening bracket — no instrument grounds it yet"
                ),
                # Both labels answer "what grounds this bracket", so both key on `grounded` —
                # the facility domain's own instrument test. Keying `source` on the air permit
                # ALONE collapsed the four `ItLoadGrounding` grades to a binary and reported a
                # filed disclosure as a screening estimate: Findlay's load is a take-or-pay
                # capacity in an SEC Form S-1, and reading "screening estimate" beside "grounded
                # by an instrument on the record" contradicted the stat's own subtitle. Never
                # collapse a screening bracket with a permit/disclosure figure (epic #1626).
                source=(
                    "air permit (committed)"
                    if facility.get("air_permit_citation")
                    else "filed disclosure"
                    if grounded
                    else "screening estimate"
                ),
            )
        )
    cooling_model = facility.get("cooling_model")
    cooling_source = facility.get("cooling_model_source")
    stats.append(
        StudyStat(
            label="Cooling",
            value=(
                "not disclosed"
                if cooling_model == "unknown"
                else str(cooling_model).replace("_", " ")
            ),
            evidence=(
                "open"
                if cooling_model == "unknown"
                else ("verified" if cooling_source in ("document", "connector") else "inference")
            ),
            sub=(
                "an operator claim — a claim is not an instrument"
                if cooling_source == "reference"
                else None
            ),
        )
    )
    caveats: list[str] = []
    if facility.get("status") == "investigation":
        caveats.append(
            "Reported, not confirmed: every project-dependent figure in this study is "
            "conditional on the project proceeding."
        )
    return _Composition(stats=tuple(stats), caveats=tuple(caveats))


def _compose_water_supply(ctx: _Ctx, facility: dict[str, Any] | None) -> _Composition:
    if _feed_rows(ctx, "hydrology-scenarios") == 0:
        return _EMPTY
    rows = _rows(ctx, "hydrology-scenarios")
    stats: list[StudyStat] = []
    worst: dict[str, Any] | None = None
    for r in rows:
        if worst is None or ((r.get("consumptive_loss") or {}).get("value") or 0) > (
            (worst.get("consumptive_loss") or {}).get("value") or 0
        ):
            worst = r
    if worst is not None:
        # Only a set that MODELS a campus draw has a worst case. On a baseline-only set the
        # figure is 0.0, and publishing "worst-case consumptive draw: 0.0" would state as a
        # screened result what is really an unscreened question (#1265). The receiving water's
        # low flow below is cited and stands on its own either way.
        if _modelled_campus_draw(ctx):
            s = _pv_stat(
                "Worst-case consumptive draw",
                worst.get("consumptive_loss"),
                "inference",
                basis="modeled",
                sub=f"scenario: {(worst.get('scenario') or {}).get('name')}",
            )
            if s is not None:
                stats.append(s)
        floor = _pv_stat(
            "Drought low flow (7Q10)",
            worst.get("receiving_7q10"),
            "verified",
            basis="grounded",
            sub=worst.get("receiving_water_name"),
        )
        if floor is not None:
            stats.append(floor)
    # Both the gap copy and the caveat describe a DRAW. On a baseline-only set there isn't one,
    # so the standard gap's "the water figures stay a bracketed range across candidate
    # archetypes" names a range no row contains, and the caveat's "The draw is set against …"
    # asserts a screening comparison that was never run (#1265). Swap in the no-draw gap and
    # drop the caveat rather than publishing either claim.
    modelled = _modelled_campus_draw(ctx)
    gaps: tuple[StudyGap, ...] = ()
    if _cooling_undisclosed(ctx, facility):
        gaps = (_COOLING_GAP if modelled else _NO_DRAW_GAP,)
    caveats: tuple[str, ...] = ()
    if modelled:
        caveats = (
            "The draw is set against the receiving water's cited design low flow as a "
            "worst-case, basin-scale bound — a screening comparison, not a withdrawal claim.",
        )
    return _Composition(stats=tuple(stats), gaps=gaps, caveats=caveats)


def _compose_discharge(ctx: _Ctx, _facility: dict[str, Any] | None) -> _Composition:
    if _feed_rows(ctx, "hydrology-scenarios") == 0:
        return _Composition(
            caveats=(
                "Only the receiving water's existing burden is on the record here — the "
                "project-side discharge screen renders the day a characterization is filed.",
            )
        )
    checks = [c for r in _rows(ctx, "hydrology-scenarios") for c in r.get("assimilative") or []]
    if not checks:
        return _EMPTY
    worst = checks[0]
    for c in checks[1:]:
        if c["dilution_ratio"] < worst["dilution_ratio"]:
            worst = c
    return _Composition(
        stats=(
            StudyStat(
                label="Tightest chronic dilution",
                value=_fmt_mult(worst["dilution_ratio"]),
                evidence="verified",
                basis="grounded",
                sub=f"{worst['discharger']} → {worst['receiving_water']}",
                warn=worst.get("flag") == "violation",
            ),
        )
    )


def _floodzone_caveat(fz: Mapping[str, Any]) -> str:
    """`study.ts` `floodzoneCaveat` — the committed FEMA finding, worded as a PARCEL overlay.

    The campus footprints on the record are whole recorded parcels (West Union's assemblage is
    1,016 acres), not building pads, so an intersection says the parcels touch the Special Flood
    Hazard Area — never that a structure sits in it. No site plan on the record places one.
    """
    inside = list(fz.get("in_parcels_zones") or [])
    nearby = list(fz.get("nearby_zones") or [])
    buffer_m = fz.get("nearby_buffer_m")

    def zones(labels: list[str]) -> str:
        return f"Zone{'s' if len(labels) > 1 else ''} {', '.join(labels)}"

    if inside:
        finding = (
            f"the recorded campus parcels intersect the FEMA Special Flood Hazard Area "
            f"({zones(inside)})"
        )
    elif nearby:
        finding = (
            "the recorded campus parcels intersect no FEMA Special Flood Hazard Area, but "
            f"{zones(nearby)} lie{'' if len(nearby) > 1 else 's'} within {buffer_m} m of them"
        )
    else:
        finding = (
            "the recorded campus parcels intersect no FEMA Special Flood Hazard Area, and none "
            f"lies within {buffer_m} m of them"
        )
    return (
        f"Floodplain [reference]: {finding}. This is a parcel overlay, not a building "
        "footprint — the parcels are the whole recorded assemblage, and no site plan on the "
        f"record places a structure on them. Source: {fz.get('firm')}; finding committed at "
        f"{fz.get('source_path')}."
    )


def _compose_stormwater(ctx: _Ctx, _facility: dict[str, Any] | None) -> _Composition:
    """The campus-floodplain caveat (`study.ts` `COMPOSERS.stormwater`, #2373).

    Reference-register context, so a caveat and never a stat (the stat contract admits no
    `reference` tag). Absent ⇒ the chapter is exactly what it was before the finding existed.
    """
    fz = _obj(ctx, "campus-floodzone")
    if fz is None:
        return _EMPTY
    caveats = [_floodzone_caveat(fz)]
    if _feed_rows(ctx, "reach-network") == 0:
        caveats.append(
            "Only the floodplain overlay of the campus parcels is on the record here — the "
            "runoff screen renders the day the site's grading and drainage plan is produced."
        )
    return _Composition(caveats=tuple(caveats))


def _thermal_chronic(screens: list[dict[str, Any]]) -> dict[str, Any] | None:
    """`thermal.ts` `buildThermal`'s chronic-screen read — the reach's 7Q10 row, consistency-
    checked across every screen (they screen the same water; disagreement is a defect)."""

    def flow_at(row: Mapping[str, Any]) -> dict[str, Any] | None:
        for f in row.get("flow_screens") or []:
            if f.get("flow_label") == "7Q10":
                return dict(f)
        return None

    chronics = [f for f in (flow_at(s) for s in screens) if f is not None]
    chronic = chronics[0] if chronics else None
    if chronic is not None:
        for f in chronics:
            if f.get("thermal_capacity_mw") != chronic.get("thermal_capacity_mw") or (
                f.get("design_flow") or {}
            ).get("value") != (chronic.get("design_flow") or {}).get("value"):
                raise ValueError(
                    "impact-study: thermal rows disagree on the reach's 7Q10 screen — "
                    "a defect in the screen, not a display choice (see thermal.ts)"
                )
    return chronic


def _compose_heat(ctx: _Ctx, _facility: dict[str, Any] | None) -> _Composition:
    report = _obj(ctx, "thermal")
    if report is None:
        return _EMPTY
    meta = report.get("meta") or {}
    screens = list(report.get("screens") or [])
    criterion = meta.get("daily_max_c")
    ambient = meta.get("ambient_c")
    headroom = (
        _js_round(criterion - ambient, 1) if criterion is not None and ambient is not None else None
    )
    river = meta.get("receiving_water") or "the receiving water"
    chronic = _thermal_chronic(screens)
    capacity = chronic.get("thermal_capacity_mw") if chronic is not None else None
    stats: list[StudyStat] = []
    if headroom is not None:
        stats.append(
            StudyStat(
                label="Thermal headroom at design low flow",
                value=_js_num(headroom),
                unit="°C",
                evidence="inference",
                basis="modeled",
                sub=river,
                warn=headroom <= 0,
            )
        )
    if capacity is not None:
        stats.append(
            StudyStat(
                label="Reach thermal capacity",
                # Sub-1 MW takes two significant figures (#2376): Van Wert's 0.03 MW and
                # Wilmington's 0.0013 MW both rendered "0", which reads as no capacity at all.
                value=_js_num(_js_round(capacity, _stat_decimals(capacity))),
                unit="MW",
                evidence="inference",
                basis="modeled",
            )
        )
    ambient_grounded = meta.get("ambient_source") in ("connector", "document")
    return _Composition(
        stats=tuple(stats),
        caveats=()
        if ambient_grounded
        else (
            "The design ambient is the zone's seasonal criterion standing in, not a measured "
            "in-stream temperature — the capacity moves with that choice.",
        ),
    )


def _compose_labor(ctx: _Ctx, _facility: dict[str, Any] | None) -> _Composition:
    if _feed_rows(ctx, "economics-baseline") == 0:
        return _EMPTY
    eb = _obj(ctx, "economics-baseline") or {}
    latest = eb.get("latest") or {}
    stats: list[StudyStat] = []
    emp = _pv_stat(
        "County employment",
        latest.get("total_employment"),
        "verified",
        basis="grounded",
        sub=f"{eb.get('area_name')} · {latest.get('year')}",
        source="BLS QCEW",
    )
    if emp is not None:
        stats.append(emp)
    return _Composition(
        stats=tuple(stats),
        caveats=(
            "Any jobs claim reads against this baseline as claim vs. denominator — the study "
            "never computes a jobs multiplier.",
        ),
    )


def _compose_power(ctx: _Ctx, facility: dict[str, Any] | None) -> _Composition:
    gp = _obj(ctx, "grid")
    if gp is None:
        return _EMPTY
    utility_profile = gp.get("utility_profile") or {}
    ba_profile = gp.get("ba_profile") or {}
    share = gp.get("load_share")
    # `gridBackdrop.ts`: the utility denominator (and so its share) exists only when the
    # cited retail-sales figure is a real positive number — never a zero baseline.
    retail = (utility_profile.get("retail_sales_gwh") or {}).get("value")
    utility_share = None
    if retail is not None and retail > 0 and share is not None:
        utility_share = (share.get("share_of_utility_pct") or {}).get("value")
    campus_load = None
    if (
        share is not None
        and (share.get("campus_load_mw") or {}).get("value") is not None
        and (share.get("annual_consumption_gwh") or {}).get("value") is not None
    ):
        campus_load = share["campus_load_mw"]["value"]
    # A county-benchmark utility is a denominator, not the campus's supplier
    # (`SiteProfile.serving_utility_is_county_benchmark`): both stats say so (`study.ts`).
    benchmark = bool((gp.get("serving_utility") or {}).get("county_benchmark"))
    stats: list[StudyStat] = [
        StudyStat(
            label="County-benchmark utility" if benchmark else "Serving utility",
            value=str(utility_profile.get("utility")),
            evidence="verified",
            basis="grounded",
            sub=str(ba_profile.get("ba")),
        )
    ]
    if campus_load is not None and utility_share is not None:
        stats.append(
            StudyStat(
                label=(
                    "Campus share of county-benchmark utility load"
                    if benchmark
                    else "Campus share of utility load"
                ),
                value=f"{_js_to_fixed(utility_share, 2)}%",
                evidence="inference",
                basis="modeled",
                sub=f"~{_js_num(_js_round(campus_load))} MW modeled campus draw",
            )
        )
    gaps = (
        (_LOAD_INSTRUMENT_GAP,)
        if facility is not None and not _facility_load_available(ctx, facility)
        else ()
    )
    caveats: list[str] = []
    if _facility_load_available(ctx, facility):
        pressure = _obj(ctx, "economics-demand-pressure")
        if pressure is not None and pressure.get("caveats"):
            caveats.extend(pressure["caveats"])
    note = gp.get("note") or ""
    if note:
        caveats.append(note)
    return _Composition(stats=tuple(stats), gaps=gaps, caveats=tuple(caveats))


def _compose_fiscal(ctx: _Ctx, facility: dict[str, Any] | None) -> _Composition:
    """The disclosed-investment caveat (`study.ts` `COMPOSERS.fiscal`).

    #1993 made the chapter's DERIVE record-aware and left this composer asserting the same
    absence one line further down: "the abatement agreement that would price the trade is not on
    the record", printed at every site whose register #1993 publishes. Half a fix is how a
    contradiction survives a correction — so the caveat is gated on the same groups (#2000).
    """
    caveats: list[str] = []
    investment = facility.get("disclosed_investment_usd") if facility is not None else None
    if investment is not None:
        disclosed = f"Disclosed investment: ${_js_to_fixed(investment / 1e9, 1)}B"
        standing = _fiscal_standing(ctx)
        if fiscal_verdict(standing, _rows(ctx, "local-incentives"))[0] == "data":
            # The accounting clauses below would deny the filed figure the verdict just stated.
            caveats.append(
                f"{disclosed} — the operator's own figure, separate from the tax paid and tax "
                "forgone filed with the State."
            )
        elif standing == "executed":
            # No claim that the instruments RECITE this figure: that is a per-instrument fact
            # this gate cannot see, and at Troy-Piqua the register says outright that none of
            # the seven instruments carries the announced number.
            caveats.append(
                f"{disclosed} — the operator's own figure. The incentive instruments ARE on the "
                "record; what is not is the accounting that would price what the trade cost the "
                "taxing bodies."
            )
        elif standing == "authorized":
            # Same gate as the derive, same reason: the caveat one line below the verdict must
            # not claim the agreement the verdict just said is missing.
            caveats.append(
                f"{disclosed} — the operator's own figure. The acts that authorize the "
                "incentives are on the record; the executed agreement that would fix the "
                "trade's terms is not, and neither is the accounting that would price it."
            )
        else:
            caveats.append(
                f"{disclosed} — the operator's own announcement, not an instrument; the "
                "abatement agreement that would price the trade is not on the record."
            )
    return _Composition(caveats=tuple(caveats))


def _compose_assembly(ctx: _Ctx, _facility: dict[str, Any] | None) -> _Composition:
    """The conveyance count (`study.ts` `COMPOSERS.assembly`).

    Counts ONLY rows in the groups the chapter declares, so a ``verified`` stat exists exactly
    where the frontend's ``citeGroups`` can resolve a destination for it — the citation
    invariant holds by construction rather than by a listed exemption.
    """
    rows = _record_group_rows(ctx, _ASSEMBLY_GROUPS)
    if rows == 0:
        return _EMPTY
    return _Composition(
        stats=(
            StudyStat(
                label="Conveyance instruments",
                value=str(rows),
                evidence="verified",
                basis="grounded",
                sub="recorded deeds and assembly instruments on this site's record",
            ),
        ),
        caveats=(
            "A conveyance chain on the record is what was produced, not what exists — an "
            "assembly can run through options, nominees, and unrecorded agreements that no "
            "recorder's index will show.",
        ),
    )


def _compose_governance(ctx: _Ctx, _facility: dict[str, Any] | None) -> _Composition:
    """The legislative-instrument count (`study.ts` `COMPOSERS.governance`).

    ``meetings`` is a STATUS signal for this chapter, never a stat: a minutes count has no
    destination in the evidence annex's three bands, so asserting one as ``verified`` would be
    a provenance claim the page cannot honour.
    """
    # A ``status: draft`` record is text circulated before any body moved it (Findlay's Chapter
    # 1144 v7, e-mailed by the Mayor) — not a resolution, an ordinance, a docketed application or
    # a filed court instrument, so it is outside this stat's own definition. It still publishes
    # as a record and still counts toward the chapter's status; it is only not COUNTED here.
    instruments = sum(
        1
        for r in _rows(ctx, "records")
        if r.get("group") in _GOVERNANCE_GROUPS and (r.get("fields") or {}).get("status") != "draft"
    )
    if instruments == 0:
        return _EMPTY
    return _Composition(
        stats=(
            StudyStat(
                label="Legislative instruments",
                value=str(instruments),
                evidence="verified",
                basis="grounded",
                sub=(
                    "resolutions, ordinances, zoning applications as docketed, and filed court "
                    "instruments on this site's record"
                ),
            ),
        ),
        # Reworded at #1993, which publishes two Allen Township instruments that are NOT enacted —
        # a commission-initiated text amendment (`proposed`) and a docketed private petition
        # (`pending`). Each carries its own `status` inside the payload; the caveat must not say
        # "enacted" over a count that includes them.
        caveats=(
            "An instrument on the record says what was moved, not what was decided — some are "
            "pending or proposed, and the deliberation that produced any of them lives in minutes "
            "and audio that are separate records.",
        ),
    )


_COMPOSERS: Mapping[str, Callable[[_Ctx, dict[str, Any] | None], _Composition]] = {
    "project": _compose_project,
    "assembly": _compose_assembly,
    "governance": _compose_governance,
    "water-supply": _compose_water_supply,
    "discharge": _compose_discharge,
    "heat": _compose_heat,
    "stormwater": _compose_stormwater,
    "labor": _compose_labor,
    "power": _compose_power,
    "fiscal": _compose_fiscal,
}


# --- a second campus (#1837) -----------------------------------------------------------------

# What a chapter would need to screen a second campus. The site-level feeds these chapters read
# for the primary (scenarios, load share, dispersion, drawdown, the flood overlay) describe the
# primary, so a sibling never reads them. The wording says what the record TIES to the project,
# never that a document does not exist: the site's record may hold one nobody has attributed.
_SIBLING_MISSING: Mapping[str, str] = {
    "water-supply": (
        "a disclosed cooling method and a metered or contracted water quantity; the record "
        "ties neither to this project."
    ),
    "discharge": "a discharge characterization for this project; the record ties none to it.",
    "heat": "a disclosed heat load and discharge for this project; this study has not screened one.",
    "groundwater": (
        "a well survey and any dewatering record for this project; the record ties neither to it."
    ),
    "stormwater": (
        "the site grading and drainage plan for this project; the record ties none to it."
    ),
    "air": (
        "an air-permit application for this project's backup generators; the record ties none "
        "to it."
    ),
}
_SIBLING_WATER_METHOD_KNOWN = (
    "a metered, contracted or permit-grounded water quantity; the cooling method is disclosed "
    "for this project, but the record ties no quantity to it."
)
_SIBLING_WATER_STATED = (
    "the record states a cooling-water intake for this project, but this study has not screened "
    "it against the receiving water"
)
_SIBLING_WATER_METHOD_OPEN = (
    "a record of how this project rejects heat; the record states how much water it takes in, "
    "not the cooling method."
)
_SIBLING_FISCAL_NONE = (
    "the incentive instruments and the exemption ledger for this project; the record ties "
    "neither to it."
)
_SIBLING_FISCAL_UNSORTED = (
    "the incentive instruments and the exemption ledger for this project; the incentive records "
    "held for this place are not sorted by project."
)
_SIBLING_UNSORTED = (
    "counted for the whole place — this study does not sort these instruments by project"
)
_SIBLING_POWER_NO_LOAD = (
    "no load is on the record for this project, so there is nothing to size against the grid — "
    "the backdrop describes the place"
)
_SIBLING_POWER_NOT_SIZED = (
    "this project's share of the grid's load has not been computed — the backdrop describes "
    "the place"
)


_GROUNDED_LOADS = (ItLoadGrounding.PERMIT.value, ItLoadGrounding.DISCLOSURE.value)


def _sibling_campuses(ctx: _Ctx) -> list[dict[str, Any]]:
    """The live data centers beside the primary facility, in feed order (`siblingCampuses`).

    A data center only: the chapter copy asks for a campus's records, and a second installation
    or mill has none. An ended project is excluded for the reason the primary is (#2418).
    """
    primary = _primary_row(ctx)
    return [
        r
        for r in _rows(ctx, "facility")
        if r is not primary
        and r.get("status") not in _ENDED_STATUSES
        and _row_kind(r) == FacilityKind.DATA_CENTER.value
    ]


def _sibling_gap(d: _ChapterDef, ctx: _Ctx, facility: dict[str, Any]) -> StudyGap:
    """A chapter's gap for a second campus, read off its own row alone (`siblingGap`)."""
    if d.id == "air" and facility.get("air_permit_citation") and facility.get("genset_count"):
        return _air_gap(d, ctx, facility)
    if d.id == "fiscal":
        held = _record_group_rows(ctx, _FISCAL_GROUPS) + _feed_rows(ctx, "local-incentives")
        missing = _SIBLING_FISCAL_UNSORTED if held > 0 else _SIBLING_FISCAL_NONE
    elif d.id == "water-supply" and facility.get("cooling_model") not in (None, "unknown"):
        missing = _SIBLING_WATER_METHOD_KNOWN
    else:
        missing = _SIBLING_MISSING.get(d.id, d.gap.missing_record)
    return d.gap.model_copy(update={"missing_record": missing})


def _sibling_water(d: _ChapterDef, facility: dict[str, Any]) -> _Composition:
    """The intake an instrument states for this campus, cited and unscreened.

    ``verified`` is safe here: ``SiteFacility`` refuses a ``makeup_mgd`` whose citation is not.
    """
    stat = _pv_stat(
        "Stated cooling-water intake",
        {"value": facility.get("makeup_mgd"), "unit": "MGD"},
        "verified",
        basis="grounded",
        source=facility.get("makeup_citation"),
    )
    method_open = facility.get("cooling_model") in (None, "unknown")
    return _Composition(
        stats=(stat,) if stat is not None else (),
        gaps=(d.gap.model_copy(update={"missing_record": _SIBLING_WATER_METHOD_OPEN}),)
        if method_open
        else (),
    )


def _sibling_power(ctx: _Ctx, facility: dict[str, Any]) -> _Composition:
    """The grid backdrop without the primary's load share.

    The utility is labelled a county benchmark, as at Springfield: it serves the place, and
    nothing on the record says it supplies this campus.
    """
    gp = _obj(ctx, "grid") or {}
    has_load = facility.get("it_load_mw") is not None
    return _Composition(
        stats=(
            StudyStat(
                label="County-benchmark utility",
                value=str((gp.get("utility_profile") or {}).get("utility")),
                evidence="verified",
                basis="grounded",
                sub=str((gp.get("ba_profile") or {}).get("ba")),
            ),
        ),
        gaps=()
        if has_load
        else (
            _LOAD_INSTRUMENT_GAP.model_copy(
                update={
                    "missing_record": (
                        "a load figure for this project, and the air permit or interconnection "
                        "filing that grounds it."
                    )
                }
            ),
        ),
    )


def _sibling_chapter(
    d: _ChapterDef, ctx: _Ctx, facility: dict[str, Any]
) -> tuple[StudyChapterStatus, list[str], _Composition]:
    """One chapter of a second campus's study (`siblingChapter` in ``study.ts``).

    ``ctx`` still holds the site's payloads, so every read here is either the campus's own row
    or a fact about the place. Hand a site-level screen to this function and it publishes one
    campus's water under another's name.
    """
    if d.derive == "data":
        return ("data", [], _EMPTY)
    if d.id == "project":
        own = _Ctx(
            site=ctx.site,
            payloads=ctx.payloads,
            counts=ctx.counts,
            # The LOAD's own grade. A documented cooling method grounds a facility and says
            # nothing about its megawatts.
            facility_domain="live"
            if facility.get("it_load_grounding") in _GROUNDED_LOADS
            else "seeded",
        )
        status, reasons = _probe_or_data(d, own, facility)
        return (status, reasons, _compose_project(own, facility))
    if d.id == "water-supply" and facility.get("makeup_mgd") is not None:
        return ("partial", [_SIBLING_WATER_STATED], _sibling_water(d, facility))
    if d.id == "labor":
        status, reasons = _availability(d, ctx)
        return (status, reasons, _compose_labor(ctx, facility))
    if d.id in ("assembly", "governance"):
        status, reasons = _availability(d, ctx)
        if status != "data":
            return (status, reasons, _EMPTY)
        return ("partial", [_SIBLING_UNSORTED], _COMPOSERS[d.id](ctx, facility))
    if d.id == "power" and _feed_rows(ctx, "grid") > 0:
        reason = (
            _SIBLING_POWER_NO_LOAD
            if facility.get("it_load_mw") is None
            else _SIBLING_POWER_NOT_SIZED
        )
        return ("partial", [reason], _sibling_power(ctx, facility))
    if d.id == "balance":
        status, reasons = _balance_verdict(
            [_sibling_chapter(_chapter(cid), ctx, facility)[0] for cid in _SCREEN_CHAPTER_IDS]
        )
        return (status, reasons, _EMPTY)
    return ("gap", [_sibling_gap(d, ctx, facility).missing_record], _EMPTY)


def _sibling_study(ctx: _Ctx, facility: dict[str, Any]) -> list[ImpactStudyItem]:
    """The fifteen rows of a second campus's study.

    No curated leads, local assessments or place baselines ride them. The leads and the
    assessments were reviewed against the site's main project, and the baseline is the place's:
    it ships once, on the site's own rows.
    """
    key = str(facility["key"])
    items: list[ImpactStudyItem] = []
    for d in _CHAPTERS:
        status, reasons, composed = _sibling_chapter(d, ctx, facility)
        gaps = [_sibling_gap(d, ctx, facility)] if status == "gap" else []
        items.append(
            ImpactStudyItem(
                chapter=d.id,
                facility_key=key,
                model=StudyChapterModel(
                    id=d.id,
                    facility_key=key,
                    status=status,
                    status_reasons=reasons,
                    stats=list(composed.stats),
                    gaps=[*gaps, *composed.gaps],
                    caveats=list(composed.caveats),
                ),
            )
        )
    return items


# --- the projection entry point --------------------------------------------------------------


def _validate_curation(site: str, payloads_by_feed: Mapping[str, Any]) -> None:
    """Refuse to ship a dangling gap → lead join (the drift test, moved to the producer)."""
    curated = STUDY_GAP_LEADS.get(site)
    if not curated:
        return
    leads = payloads_by_feed.get("leads")
    known = {r.get("id") for r in leads} if isinstance(leads, list) else set()
    for chapter_id, ids in curated.items():
        if chapter_id not in _CHAPTER_IDS:
            raise ValueError(
                f"impact-study: STUDY_GAP_LEADS[{site!r}] names unknown chapter {chapter_id!r}"
            )
        for lead_id in ids:
            if lead_id not in known:
                raise ValueError(
                    f"impact-study: curated lead {lead_id!r} ({site}/{chapter_id}) is not on "
                    "the site's leads board — reconcile STUDY_GAP_LEADS against data/site/"
                    "leads.yaml instead of shipping a dangling join"
                )


def build_impact_study(
    payloads_by_feed: Mapping[str, Any],
    *,
    site: str,
    feed_counts: Mapping[str, int],
    facility_domain: State,
    modules: Mapping[str, Sequence[StudyModule]] | None = None,
    place: PlaceRecords | None = None,
) -> list[ImpactStudyItem]:
    """Project the assembled feeds into the ``impact-study`` rows — 15 chapters, always.

    The site's own study comes first (its primary campus, or the place where it has none), then
    15 more rows for each further live data center (#1837, :func:`_sibling_study`).

    ``payloads_by_feed`` maps feed name → serialized rows (collections) / object payload;
    ``feed_counts`` maps feed name → manifest row count (the status derivation reads counts,
    never presence); ``facility_domain`` is the readiness facility state
    (:func:`watermark.site.readiness.domain_states` — profile-graded, so it equals what the
    manifest will carry and what the frontend probe reads back out of it).

    ``modules`` maps a host chapter id → the local assessments built for it
    (:func:`watermark.site.study_modules.build_study_modules`). They ride their host's row and
    never touch its verdict. A host in the ``na`` watch state carries none: nothing is screened
    there, and a module's ask would scold a site that has no project to ask about.
    """
    unknown = set(modules or {}) - _CHAPTER_IDS
    if unknown:
        raise ValueError(f"impact-study: modules hosted by unknown chapter(s) {sorted(unknown)}")
    _validate_curation(site, payloads_by_feed)
    ctx = _Ctx(
        site=site, payloads=payloads_by_feed, counts=feed_counts, facility_domain=facility_domain
    )
    facility = _resolve_facility(ctx)
    key = facility.get("key") if facility is not None else None
    # The place baselines (#2419) are built from the feeds alone and attached to every row
    # that defines one, whatever its verdict: the place has a state with or without a project.
    baselines = build_study_baselines(payloads_by_feed, place)
    unhosted = set(baselines) - _CHAPTER_IDS
    if unhosted:
        raise ValueError(f"impact-study: baselines for unknown chapter(s) {sorted(unhosted)}")

    items: list[ImpactStudyItem] = []
    for d in _CHAPTERS:
        status, reasons = _availability(d, ctx)
        composer = _COMPOSERS.get(d.id)
        composed = _EMPTY if status == "na" or composer is None else composer(ctx, facility)
        lead_ids = list(STUDY_GAP_LEADS.get(site, {}).get(d.id, ()))
        # The chapter-level gap framing renders whenever the chapter IS the finding; the
        # curated joins ride every gap that carries none of its own (one board, one ask).
        gaps = (
            [_chapter_gap(d, ctx, facility), *composed.gaps]
            if status == "gap"
            else list(composed.gaps)
        )
        gaps = [
            g.model_copy(update={"lead_ids": list(lead_ids)}) if lead_ids and not g.lead_ids else g
            for g in gaps
        ]
        items.append(
            ImpactStudyItem(
                chapter=d.id,
                facility_key=key,
                lead_ids=lead_ids,
                model=StudyChapterModel(
                    id=d.id,
                    facility_key=key,
                    status=status,
                    status_reasons=reasons,
                    stats=list(composed.stats),
                    gaps=gaps,
                    caveats=list(composed.caveats),
                ),
                modules=[] if status == "na" else list((modules or {}).get(d.id, ())),
                baseline=baselines.get(d.id),
            )
        )
    for sibling in _sibling_campuses(ctx):
        items.extend(_sibling_study(ctx, sibling))
    return items


__all__ = ["STUDY_GAP_LEADS", "build_impact_study"]
