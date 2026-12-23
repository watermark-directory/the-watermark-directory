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
from dataclasses import dataclass, field
from typing import Any

from watermark.config import Settings
from watermark.site.feeds import StudyGap, StudyModule, StudyModuleTrigger, StudyStat


@dataclass(frozen=True)
class ModuleTrigger:
    """What on the record places a module's subject at the active site."""

    basis: str
    sources: tuple[str, ...]
    #: The triggering artifact's own content, for a module whose screen IS that artifact
    #: (a flood-zone overlay, a permit extraction) rather than a separate bundle feed.
    record: Mapping[str, Any] = field(default_factory=dict)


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
    #: Reads the committed artifact for the active site; ``None`` ⇒ the module is absent.
    trigger: Callable[[Settings], ModuleTrigger | None]
    #: Composes the screen from the assembled feed payloads and the trigger's own record;
    #: ``None`` ⇒ not screened (gap).
    compose: Callable[[Mapping[str, Any], ModuleTrigger], ModuleScreen | None]
    #: The bundle feed that IS the screen, when there is one. Present without a trigger ⇒ the
    #: export refuses. ``None`` for a module screened from its trigger's own record.
    feed: str | None = None
    #: The ask when the subject is on the record and the screen is not. ``None`` only for a
    #: module whose trigger IS its screen, which therefore can never be a gap.
    gap: StudyGap | None = None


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


def _compose_reservoir_drawdown(
    payloads: Mapping[str, Any], _trigger: ModuleTrigger
) -> ModuleScreen | None:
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


# --- campus floodplain ----------------------------------------------------------------------


def _floodplain_trigger(settings: Settings) -> ModuleTrigger | None:
    """The site's committed FEMA overlay, when a flood hazard zone is on or beside the campus.

    A site whose overlay found nothing has no module: the finding "no mapped hazard" stays in
    the stormwater chapter's own reach, and this section is for the places the map does mark.
    """
    from watermark.hydrology.floodplain import load_campus_floodzone

    fz = load_campus_floodzone(settings=settings)
    if fz is None or not (fz.in_parcels_zones or fz.nearby_zones):
        return None
    if fz.in_parcels_zones:
        basis = (
            "FEMA's flood map places a Special Flood Hazard Area on the recorded campus "
            f"parcels (zone {', '.join(fz.in_parcels_zones)})."
        )
    else:
        basis = (
            "FEMA's flood map places a Special Flood Hazard Area within "
            f"{fz.nearby_buffer_m} m of the recorded campus parcels (zone "
            f"{', '.join(fz.nearby_zones)}), though none on them."
        )
    return ModuleTrigger(basis=basis, sources=(fz.citation,), record=fz.model_dump())


def _compose_campus_floodplain(
    _payloads: Mapping[str, Any], trigger: ModuleTrigger
) -> ModuleScreen | None:
    r = trigger.record
    on = [str(z) for z in r.get("in_parcels_zones") or []]
    near = [str(z) for z in r.get("nearby_zones") or []]
    firm = str(r.get("firm") or "") or None
    stats = [
        StudyStat(
            label="Flood zones on the campus parcels",
            value=", ".join(on) if on else "None",
            evidence="verified",
            basis="grounded",
            sub=firm,
        ),
        StudyStat(
            label=f"Flood zones within {r.get('nearby_buffer_m')} m",
            value=", ".join(near) if near else "None",
            evidence="verified",
            basis="grounded",
            sub=firm,
        ),
    ]
    return ModuleScreen(
        stats=tuple(stats),
        caveats=(
            "This reads the recorded parcel footprints against FEMA's effective flood map. It "
            "says where the mapped hazard lies, not where a building stands or whether fill "
            "was placed in it.",
            "Only Special Flood Hazard Area zones are counted. Shaded-X and unmapped land are not.",
        ),
    )


CAMPUS_FLOODPLAIN = ModuleDef(
    id="campus-floodplain",
    host="stormwater",
    title="The campus and the mapped floodplain",
    dek=(
        "FEMA's flood map marks a hazard zone on or beside this campus's recorded land. "
        "This reads which zones, from the map itself."
    ),
    trigger=_floodplain_trigger,
    compose=_compose_campus_floodplain,
)


# --- regulated waters filled (a §401 / §404 certification) ------------------------------------

#: The collections a water-quality certification is shelved under. Site attribution is the
#: ``<collection>/<slug>/`` directory, as everywhere in the extracted tree (#1405).
_WATERS_PERMIT_COLLECTIONS = ("idem", "oepa", "usace")


def _waters_fill_trigger(settings: Settings) -> ModuleTrigger | None:
    """A committed certification extraction that states jurisdictional stream/wetland impacts.

    The contract is one block — ``project.jurisdictional_impacts`` — under a ``meta`` naming
    the permit and its source documents. An extraction without source documents does not
    trigger: the figures below are tagged verified on the strength of those documents.
    """
    from watermark.yamlio import safe_load

    for collection in _WATERS_PERMIT_COLLECTIONS:
        directory = settings.extracted_dir / collection / settings.site
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*.yaml")):
            data = safe_load(path.read_text(encoding="utf-8")) or {}
            project = data.get("project") if isinstance(data, dict) else None
            impacts = (project or {}).get("jurisdictional_impacts")
            if not isinstance(impacts, dict) or not impacts:
                continue
            meta = data.get("meta") or {}
            sources = tuple(str(s) for s in meta.get("source_documents") or [])
            if not sources:
                continue
            permit = meta.get("permit_number") or path.stem
            agency = meta.get("issuing_agency") or "the permitting agency"
            return ModuleTrigger(
                basis=(
                    f"A water-quality certification for this project ({permit}, {agency}) "
                    "states impacts to regulated streams and wetlands."
                ),
                sources=sources,
                record={
                    "impacts": impacts,
                    "mitigation": list((project or {}).get("mitigation") or []),
                    "status": (data.get("disposition") or {}).get("status"),
                    "contested": (data.get("disposition") or {}).get("contested"),
                    "permit": str(permit),
                },
            )
    return None


def _sum_key(impacts: Mapping[str, Any], key: str) -> float:
    return sum(
        v for i in impacts.values() if isinstance(i, dict) and (v := _num(i.get(key))) is not None
    )


def _compose_waters_fill(_payloads: Mapping[str, Any], trigger: ModuleTrigger) -> ModuleScreen:
    r = trigger.record
    impacts: Mapping[str, Any] = r.get("impacts") or {}
    permit = r.get("permit")
    stats: list[StudyStat] = []
    for label, key, unit in (
        ("Wetland filled", "fill_acres", "acres"),
        ("Stream permanently relocated", "permanent_relocation_lf", "linear ft"),
        ("Stream temporarily disturbed", "temporary_impact_lf", "linear ft"),
    ):
        total = _sum_key(impacts, key)
        if total > 0:
            stats.append(
                StudyStat(
                    label=label,
                    value=f"{total:,.2f}".rstrip("0").rstrip("."),
                    unit=unit,
                    evidence="verified",
                    basis="grounded",
                    sub=f"as certified in {permit}",
                )
            )
    caveats = [
        "These are the impacts the certification states, not a field measurement of what "
        "was built.",
        *(f"Mitigation the certification requires: {m}." for m in r.get("mitigation") or []),
    ]
    if r.get("status"):
        contested = " over organized public opposition" if r.get("contested") else ""
        caveats.append(f"Certification status on the record: {r['status']}{contested}.")
    return ModuleScreen(stats=tuple(stats), caveats=tuple(caveats))


WATERS_FILL = ModuleDef(
    id="waters-fill",
    host="stormwater",
    title="Streams and wetlands filled",
    dek=(
        "This project needed a water-quality certification to fill or move regulated "
        "waters on its site. This reads what the certification allows."
    ),
    trigger=_waters_fill_trigger,
    compose=_compose_waters_fill,
)


# --- a federal enclave's own water supply -------------------------------------------------------


def _enclave_trigger(settings: Settings) -> ModuleTrigger | None:
    """The site's committed federal-enclave profile, when it runs water systems of its own."""
    from watermark.enclave import load_enclave

    enclave = load_enclave(settings)
    if enclave is None or not enclave.water.systems:
        return None
    n = len(enclave.water.systems)
    return ModuleTrigger(
        basis=(
            f"{enclave.name} is a federal enclave that supplies itself: it runs {n} public "
            f"water {'system' if n == 1 else 'systems'} of its own, outside the municipal "
            "utility."
        ),
        sources=tuple(enclave.citations)
        or tuple(str(x) for x in enclave.meta.get("registers", [])),
    )


def _compose_enclave_water(
    payloads: Mapping[str, Any], _trigger: ModuleTrigger
) -> ModuleScreen | None:
    enclave = payloads.get("enclave")
    if not isinstance(enclave, dict):
        return None
    water: Mapping[str, Any] = enclave.get("water") or {}
    stats: list[StudyStat] = []
    served = _num(water.get("population_served"))
    systems = water.get("systems") or []
    if served is not None:
        stats.append(
            StudyStat(
                label="People served by the enclave's own systems",
                value=f"{served:,.0f}",
                evidence="verified",
                basis="grounded",
                sub=f"{len(systems)} public water {'system' if len(systems) == 1 else 'systems'}",
            )
        )
    wells = _num(water.get("supply_wells"))
    if wells is not None:
        fields = _num(water.get("well_fields"))
        stats.append(
            StudyStat(
                label="Supply wells",
                value=f"{wells:,.0f}",
                evidence="verified",
                basis="grounded",
                sub=(
                    (f"in {fields:,.0f} well fields; " if fields is not None else "")
                    + str(water.get("aquifer") or "")
                ).strip("; ")
                or None,
            )
        )
    gaps: tuple[StudyGap, ...] = ()
    reasons: tuple[str, ...] = ()
    withdrawal = _num(water.get("withdrawal_mgd"))
    if withdrawal is not None:
        stats.append(
            StudyStat(
                label="Groundwater withdrawn",
                value=f"{withdrawal:g}",
                unit="MGD",
                evidence="verified",
                basis="grounded",
                sub=str(water.get("withdrawal_citation") or "") or None,
            )
        )
    else:
        gaps = (_ENCLAVE_WITHDRAWAL_GAP,)
        reasons = (
            "The enclave's withdrawal is not disclosed — the systems are counted, not metered.",
        )
    return ModuleScreen(
        stats=tuple(stats),
        gaps=gaps,
        reasons=reasons,
        caveats=(
            "A count of systems, wells, and people served is not a withdrawal. No quantity is "
            "inferred from the population served.",
        ),
    )


_ENCLAVE_WITHDRAWAL_GAP = StudyGap(
    would_screen=(
        "how much groundwater the enclave withdraws, against the aquifer it shares with "
        "its neighbours."
    ),
    missing_record=(
        "a reported withdrawal quantity for the enclave's well fields — its water systems "
        "are on the register, their pumping is not."
    ),
    producer="the state water-withdrawal registration and the installation's own annual reports",
)

ENCLAVE_WATER = ModuleDef(
    id="enclave-water-supply",
    host="water-supply",
    title="The enclave's own water supply",
    dek=(
        "This site is a federal installation that pumps and treats its own water. This "
        "reads what the federal registers say about those systems."
    ),
    feed="enclave",
    gap=_ENCLAVE_WITHDRAWAL_GAP,
    trigger=_enclave_trigger,
    compose=_compose_enclave_water,
)

#: The registry, in render order within a host chapter.
MODULES: tuple[ModuleDef, ...] = (
    RESERVOIR_DRAWDOWN,
    ENCLAVE_WATER,
    CAMPUS_FLOODPLAIN,
    WATERS_FILL,
)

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
            if d.feed is not None and payloads_by_feed.get(d.feed) is not None:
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
        screen = d.compose(payloads_by_feed, trigger)
        if screen is None:
            if d.gap is None:
                raise ValueError(
                    f"impact-study: module {d.id!r} is triggered at {site!r} but composed no "
                    "screen and declares no ask — a module must say something or be absent"
                )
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
