"""Local assessments — the study's site-specific screens, attached to its fixed chapters.

The impact study is fifteen chapters every site carries. That shape cannot express a class
of assessment that only some places can ask: Lima draws on off-stream reservoirs, so the
governing question for its water is how far a campus pulls that storage down; another site
sits beside a groundwater-fed preserve; most sites have neither. Promoting such a question
to a chapter would print a gap at every site it does not arise at, which is the
match-the-reference-site habit readiness dropped (#1220).

So a local assessment is a **module**: a registered class of screen (:data:`MODULES`) that
attaches to a host chapter and exists at a site only when its **trigger** is on the record.

Three states, and the first is silence:

- **absent** — no committed record puts the subject at this site. No row is emitted. The
  study does not say "not applicable"; it says nothing, because nothing was asked.
- ``gap`` — the subject is on the record and the screen is not. The module renders its ask
  in the chapter's own three-line gap grammar.
- ``data`` / ``partial`` — screened; ``partial`` names what was withheld.

**The trigger is a committed, cited artifact, never a profile flag.** A flag is a scaffold:
it would let a site claim a subject nothing demonstrates. A trigger with no source refuses
the write, and so does a screen that shipped without its trigger — a published figure about
a subject the record does not place here is the worse of the two errors.

**One composer, in Python.** The chapters are mirrored in ``study.ts`` because bundles that
predate the feed still need a fallback derivation. No such bundle can carry a module, so a
module is composed once, here, and the frontend is a thin reader of the shipped row.

Add a class by appending a :class:`ModuleDef`. Never special-case a site: the trigger
decides where a module appears.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from watermark.config import Settings
from watermark.site.feeds import StudyGap, StudyModule, StudyModuleTrigger, StudyStat


@dataclass(frozen=True)
class ModuleTrigger:
    """What on the record places a module's subject at the active site."""

    basis: str
    sources: tuple[str, ...]


@dataclass(frozen=True)
class ModuleScreen:
    """A module's composed screen. ``reasons`` non-empty ⇒ ``partial`` (what was withheld)."""

    stats: tuple[StudyStat, ...] = ()
    gaps: tuple[StudyGap, ...] = ()
    caveats: tuple[str, ...] = ()
    reasons: tuple[str, ...] = ()


@dataclass(frozen=True)
class ModuleDef:
    """One class of local assessment."""

    id: str
    #: The study chapter this module renders inside (an `impact_study` chapter id).
    host: str
    title: str
    dek: str
    #: The feed that IS the screen. Present without a trigger ⇒ the export refuses.
    feed: str
    #: The ask when the subject is on the record and the screen is not.
    gap: StudyGap
    #: Reads the committed artifact for the active site; ``None`` ⇒ the module is absent.
    trigger: Callable[[Settings], ModuleTrigger | None]
    #: Composes the screen from the assembled feed payloads; ``None`` ⇒ not screened (gap).
    compose: Callable[[Mapping[str, Any]], ModuleScreen | None]


# --- reservoir drawdown ---------------------------------------------------------------------


def _reservoir_trigger(settings: Settings) -> ModuleTrigger | None:
    """The site's own committed supply system, when it stores water in reservoirs.

    Gated on the supply file's ``meta.site`` exactly as the ``water-budget`` feed is
    (`pipeline.hydrology.load_supply_budget`): the file is un-slugged in the basin-shared
    tree, so an ungated read would hand every peer the reference site's reservoirs.
    """
    from watermark.hydrology.supply import load_supply

    supply = load_supply(settings=settings)
    if supply is None or supply.site != settings.site or not supply.reservoirs:
        return None
    n = len(supply.reservoirs)
    return ModuleTrigger(
        basis=(
            f"The water system that serves this site stores its supply in {n} "
            f"{'reservoir' if n == 1 else 'reservoirs'} holding "
            f"{supply.total_storage_mg:,.0f} MG."
        ),
        sources=tuple(supply.sources),
    )


def _num(v: object) -> float | None:
    return float(v) if isinstance(v, int | float) and not isinstance(v, bool) else None


def _refill_scenario(refill: Mapping[str, Any], demand: float | None) -> Mapping[str, Any] | None:
    """The refill scenario run at ``demand`` (both sides state a demand to 0.01 MGD)."""
    if demand is None:
        return None
    for s in refill.get("scenarios") or []:
        d = _num(s.get("demand_mgd"))
        if d is not None and abs(d - demand) <= 0.011:
            return s  # type: ignore[no-any-return]
    return None


_REFILL_WITHHELD = (
    "The drought screen against the gauged river record is withheld — no committed analysis "
    "matches this budget's storage, gauges, and demands."
)


def _compose_reservoir_drawdown(payloads: Mapping[str, Any]) -> ModuleScreen | None:
    wb = payloads.get("water-budget")
    if not isinstance(wb, dict):
        return None
    budget: Mapping[str, Any] = wb.get("budget") or {}
    supply: Mapping[str, Any] = wb.get("supply") or {}
    makeup = _num((budget.get("campus_makeup") or {}).get("value"))
    muni = _num((budget.get("municipal_production") or {}).get("value"))
    stats: list[StudyStat] = []

    share = _num(budget.get("campus_share_pct"))
    if share is not None:
        stats.append(
            StudyStat(
                label="Campus share of water production",
                value=f"{share:g}",
                unit="%",
                evidence="inference",
                basis="modeled",
                sub=(
                    f"{makeup:g} MGD of cooling makeup on top of {muni:g} MGD of municipal "
                    "production"
                    if makeup is not None and muni is not None
                    else None
                ),
            )
        )
    base = _num(budget.get("drought_reserve_days_baseline"))
    build = _num(budget.get("drought_reserve_days_buildout"))
    if base is not None and build is not None:
        stats.append(
            StudyStat(
                label="Stored reserve at buildout",
                value=f"{build:,.0f}",
                unit="days",
                evidence="inference",
                basis="modeled",
                sub=(
                    f"down from {base:,.0f} days at the city's own draw — "
                    f"{base - build:,.0f} days of storage given up, counted with no refill"
                ),
            )
        )
    burden = _num(budget.get("annual_refill_burden_mg"))
    if burden is not None:
        stats.append(
            StudyStat(
                label="Added refill each year",
                value=f"{burden:,.0f}",
                unit="MG",
                evidence="inference",
                basis="modeled",
                sub="the extra volume pumped from the source rivers to hold storage level",
            )
        )

    caveats = [
        "Every figure here is a screening inference from the modelled cooling draw. The "
        "storage, sourcing, and production figures it is read against are the water "
        "utility's own published numbers.",
        *(str(c) for c in supply.get("caveats") or []),
        *(str(w) for w in budget.get("warnings") or []),
    ]

    reasons: tuple[str, ...] = ()
    refill = wb.get("refill")
    if isinstance(refill, dict):
        with_campus = _refill_scenario(refill, _num(budget.get("gross_production_mgd")))
        city = _refill_scenario(refill, muni)
        pct = _num((with_campus or {}).get("pct_of_capacity"))
        if with_campus is not None and pct is not None:
            city_pct = _num((city or {}).get("pct_of_capacity"))
            sub = (
                f"a {with_campus.get('worst_spell_days')}-day spell beginning "
                f"{with_campus.get('worst_spell_start')}"
            )
            if city_pct is not None:
                sub += f"; the city alone calls on {city_pct:g}%"
            stats.append(
                StudyStat(
                    label="Storage the worst gauged drought calls on",
                    value=f"{pct:g}",
                    unit="% of capacity",
                    evidence="inference",
                    basis="modeled",
                    sub=sub,
                    warn=with_campus.get("survives") is False,
                )
            )
            caveats.append(
                f"The drought screen is the worst spell in the gauged record "
                f"({refill.get('period_start')} to {refill.get('period_end')}). A drought "
                "worse than that record is outside it."
            )
        else:
            reasons = (_REFILL_WITHHELD,)
    else:
        reasons = (_REFILL_WITHHELD,)

    return ModuleScreen(stats=tuple(stats), caveats=tuple(caveats), reasons=reasons)


RESERVOIR_DRAWDOWN = ModuleDef(
    id="reservoir-drawdown",
    host="water-supply",
    title="Reservoir drawdown",
    dek=(
        "This site's water is stored before it is treated, so the campus draws on that "
        "storage rather than on the river's flow on the day. This reads the draw against it."
    ),
    feed="water-budget",
    gap=StudyGap(
        would_screen=(
            "how far the campus's draw pulls down the supply system's stored water — its "
            "share of production, the reserve it gives up, and the refill it adds."
        ),
        missing_record=(
            "a single disclosed cooling-water quantity to set against that storage — the "
            "cooling method is undisclosed, so the draw is only a bracketed range."
        ),
        producer="the water utility's service agreement or the operator's cooling-plant spec",
    ),
    trigger=_reservoir_trigger,
    compose=_compose_reservoir_drawdown,
)

#: The registry, in render order within a host chapter.
MODULES: tuple[ModuleDef, ...] = (RESERVOIR_DRAWDOWN,)

#: Curated module-gap → lead joins, per site (the `impact_study.STUDY_GAP_LEADS` discipline,
#: keyed by module id): the lead asks for the SAME instrument the module's gap names. Empty
#: until a triggered module ships as a gap somewhere.
MODULE_GAP_LEADS: Mapping[str, Mapping[str, tuple[str, ...]]] = {}


# --- the build ------------------------------------------------------------------------------


def module_triggers(settings: Settings) -> dict[str, ModuleTrigger]:
    """Every registered module whose subject is on the record at the active site."""
    found: dict[str, ModuleTrigger] = {}
    for d in MODULES:
        t = d.trigger(settings)
        if t is not None:
            found[d.id] = t
    return found


def build_study_modules(
    payloads_by_feed: Mapping[str, Any],
    *,
    site: str,
    triggers: Mapping[str, ModuleTrigger],
) -> dict[str, list[StudyModule]]:
    """Build the site's local assessments, keyed by host chapter id.

    Pure over the assembled payloads plus the already-evaluated ``triggers``. Refuses three
    writes: a trigger with no source, a screen feed with no trigger behind it, and a curated
    lead join that is not on the site's leads board.
    """
    leads = payloads_by_feed.get("leads")
    known_leads = {r.get("id") for r in leads} if isinstance(leads, list) else set()
    curated = MODULE_GAP_LEADS.get(site, {})
    ids = {d.id for d in MODULES}
    for module_id in curated:
        if module_id not in ids:
            raise ValueError(
                f"impact-study: MODULE_GAP_LEADS[{site!r}] names unknown module {module_id!r}"
            )

    out: dict[str, list[StudyModule]] = {}
    for d in MODULES:
        trigger = triggers.get(d.id)
        if trigger is None:
            if payloads_by_feed.get(d.feed) is not None:
                raise ValueError(
                    f"impact-study: module {d.id!r} has a `{d.feed}` screen at {site!r} but no "
                    "committed record places its subject there — a screen never ships "
                    "without its trigger"
                )
            continue
        if not trigger.sources:
            raise ValueError(
                f"impact-study: module {d.id!r} is triggered at {site!r} with no cited source "
                "— cite the record that puts its subject here, or it does not apply"
            )
        lead_ids = list(curated.get(d.id, ()))
        for lead_id in lead_ids:
            if lead_id not in known_leads:
                raise ValueError(
                    f"impact-study: curated lead {lead_id!r} ({site}/{d.id}) is not on the "
                    "site's leads board — reconcile MODULE_GAP_LEADS instead of shipping a "
                    "dangling join"
                )
        screen = d.compose(payloads_by_feed)
        if screen is None:
            gaps = [d.gap]
            status, reasons = "gap", [d.gap.missing_record]
            stats: list[StudyStat] = []
            caveats: list[str] = []
        else:
            gaps = list(screen.gaps)
            status = "partial" if screen.reasons else "data"
            reasons = list(screen.reasons)
            stats, caveats = list(screen.stats), list(screen.caveats)
        gaps = [
            g.model_copy(update={"lead_ids": lead_ids}) if lead_ids and not g.lead_ids else g
            for g in gaps
        ]
        out.setdefault(d.host, []).append(
            StudyModule(
                id=d.id,
                title=d.title,
                dek=d.dek,
                trigger=StudyModuleTrigger(basis=trigger.basis, sources=list(trigger.sources)),
                status=status,
                status_reasons=reasons,
                stats=stats,
                gaps=gaps,
                caveats=caveats,
            )
        )
    return out


__all__ = [
    "MODULES",
    "MODULE_GAP_LEADS",
    "ModuleDef",
    "ModuleScreen",
    "ModuleTrigger",
    "build_study_modules",
    "module_triggers",
]
