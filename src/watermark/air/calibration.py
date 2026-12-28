"""Event-anchored dispatch calibration: dimension the trigger by a captured real event.

The #1176 dispatch trigger (:mod:`watermark.air.dispatch`) maps BA-wide EIA-930 signals to
a runtime band through an *escalation fraction* that is honestly `[inference]` — ungrounded
until a real reliability-triggered dispatch is captured. Issue #1174 captured one: the PJM
hot-weather **FPA §202(c) emergency** (DOE Order 202-26-33), whose signed order *authorizes*
data-center backup generation over a **verified, bounded window**. This module reads that
committed event record (``data/extracted/grid/*.event.yaml``) and anchors the trigger to it.

The calibration is the honest half of #1182 that Tier-0 can carry without AERMOD: it replaces
the abstract BA-wide fraction with the event's own dimensions.

- The **authorized window** (e.g. Order 202-26-33's 72 h effective→expiry) is `[verified]` /
  `[derived]` — read straight from the captured order that authorizes **backup generation**
  (``backup_generation: true``; a concurrent order directing generating units is not one, AQ-13).
  Every bounded backup-gen window in the record is kept, as a set, and the statutory emergency
  window is reported beside them so the relationship between the two is visible. It bounds
  authorized backup-gen dispatch for **one** event; it is not an annual ceiling (AQ-14).
- The **recurrence** defaults to what the record counts (AQ-13): one captured backup-generation
  authorization event. That is a floor on the year, not a forecast; an override is an
  `assumption`.
- Whether *this* facility actually ran, and for how long inside that window, stays `[open]`
  (``facility_dispatch_confirmed=False``) — the order is RTO-wide and names no facility, and
  the corridor facility (P0138965) was pre-operational. So the per-event **duty fraction**
  remains labeled `[inference]`, as does any recurrence beyond the record's count.

Net: ``runtime = authorized_window_hours x duty_fraction x events_per_year`` per engine, with
the window verified and only the intra-window duty / recurrence assumed — a materially firmer
anchor than the pure escalation fraction, and one that "demonstrates how the trigger behaves
now" against a real event. Feeds the existing :func:`watermark.air.scenario.evaluate` cap check.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta, timezone
from typing import Any, NamedTuple, cast
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict

from watermark.air.model import FactorBasis
from watermark.air.scenario import AirScenario, reliability_dispatch_scenario
from watermark.config import Settings, get_settings
from watermark.hydrology.model import ProvenancedValue
from watermark.logging import get_logger
from watermark.yamlio import safe_load

log = get_logger(__name__)

# The corridor's captured event. Basin/RTO-shared (PJM spans the whole region, not one site),
# so this is not a per-site knob — a second corridor event would be captured as its own file
# and passed via ``event_relpath``. Relative to ``settings.extracted_dir``.
_DEFAULT_EVENT_RELPATH = "grid/pjm-202c-emergency-2026.event.yaml"


class EventAnchoredAssumptions(BaseModel):
    """The remaining `[inference]` after the event grounds the window: duty + recurrence.

    ``duty_fraction_*`` is the share of the authorized window the fleet is assumed to actually
    run (unobserved — the order authorizes availability, not a logged runtime). ``high`` = 1.0
    is the full authorized window of one event. ``events_per_year`` is how many such
    authorized events recur annually; ``None`` (the default) takes the count the captured record
    supports (AQ-13) — one backup-generation authorization event — and a number overrides it as
    an ``assumption``.
    """

    model_config = ConfigDict(extra="forbid")

    duty_fraction_low: float = 0.05
    duty_fraction_central: float = 0.25
    duty_fraction_high: float = 1.0
    events_per_year: float | None = None
    rationale: str = (
        "duty_fraction = share of the authorized window the fleet actually runs (unobserved — "
        "the order authorizes availability, not a logged runtime); events_per_year = annual "
        "recurrence of such authorized events — unset, the record's count (derived); set, [inference]. "
        "The window itself is [verified] from the captured order."
    )


class AuthorizationWindow(BaseModel):
    """One bounded backup-generation authorization window from a captured order."""

    model_config = ConfigDict(extra="forbid")

    order_id: str | None
    start: str
    end: str
    hours: float


class CapturedDispatchEvent(BaseModel):
    """A captured, real reliability event that dimensions the dispatch model (#1174).

    ``authorized_window_hours`` is the backup-generation authorization window read from the
    captured order (verified). ``backup_generation_authorized`` records that the order
    authorized data-center backup-gen dispatch; ``facility_dispatch_confirmed`` stays ``False``
    until a facility-level runtime record lands — the event does **not** establish that any
    specific facility ran (omission over invention).
    """

    model_config = ConfigDict(extra="forbid")

    name: str
    order_id: str | None
    window_start: str
    window_end: str
    authorized_window_hours: ProvenancedValue
    backup_generation_authorized: bool
    facility_dispatch_confirmed: bool
    source_relpath: str
    # Every bounded backup-gen window the record carries (AQ-13) — one here; the runtime is
    # dimensioned by their union (``authorized_window_hours``), never by the first alone.
    authorization_windows: list[AuthorizationWindow] = []
    # Orders in the same event that do NOT authorize backup generation (e.g. one directing
    # specified generating units) — named so they are visibly not counted, rather than ignored.
    other_orders: list[str] = []
    # The statutory emergency window, beside the order window (dates are inclusive).
    statutory_window_start: str | None = None
    statutory_window_end: str | None = None
    statutory_window_hours: float | None = None
    # Extensions the record notes but did not capture — not used to dimension anything.
    uncaptured_extensions: list[str] = []
    citations: list[str] = []
    caveats: list[str] = []


class EventAnchoredRuntime(BaseModel):
    """A backup fleet's forced runtime band anchored to a captured event (the #1182 calibration).

    ``runtime_hours_*`` are per-engine hours per year. ``runtime_hours_high`` is the full
    authorized window x the recurrence (the record's count by default, AQ-13) — `[derived]` only
    when the recurrence is exactly one event (then it *is* the captured window), `assumption`
    otherwise (AQ-14). The
    lower band points also scale it by the `[inference]` duty fraction. Unlike the pure escalation-fraction band, the magnitude is
    now dimensioned by a real order's window.
    """

    model_config = ConfigDict(extra="forbid")

    event: CapturedDispatchEvent
    events_per_year: ProvenancedValue
    runtime_hours_low: ProvenancedValue
    runtime_hours_central: ProvenancedValue
    runtime_hours_high: ProvenancedValue
    assumptions: EventAnchoredAssumptions
    caveats: list[str] = []


# Trailing zone labels a captured order may carry. Fixed-offset labels map to their offset;
# the generic "ET"/"CT" labels are wall-clock time in that zone, so they resolve through the IANA
# zone (EST or EDT by date). Keeping the zone matters (AQ-23): an EST/EDT pair dropped to naive
# time mis-measures the window by an hour.
_FIXED_TZ_LABELS = {
    "UTC": 0,
    "GMT": 0,
    "Z": 0,
    "EST": -5,
    "EDT": -4,
    "CST": -6,
    "CDT": -5,
}
_IANA_TZ_LABELS = {"ET": "America/New_York", "CT": "America/Chicago"}


def _parse_dt(value: str) -> datetime | None:
    """Parse an event timestamp, keeping a trailing tz label (e.g. ``'2026-06-30T23:59 ET'``).

    A labelled timestamp comes back zone-aware; an unlabelled one stays naive. An unknown label
    is unparseable (``None``) rather than silently dropped.
    """
    parts = value.strip().split()
    if not parts or len(parts) > 2:
        return None
    try:
        dt = datetime.fromisoformat(parts[0])
    except ValueError:
        return None
    if len(parts) == 1:
        return dt
    label = parts[1].upper()
    if dt.tzinfo is not None:
        return None  # an explicit offset AND a label — ambiguous, refuse
    if label in _FIXED_TZ_LABELS:
        return dt.replace(tzinfo=timezone(timedelta(hours=_FIXED_TZ_LABELS[label])))
    if label in _IANA_TZ_LABELS:
        return dt.replace(tzinfo=ZoneInfo(_IANA_TZ_LABELS[label]))
    return None


def _span_hours(start: datetime | None, end: datetime | None) -> float | None:
    """Hours from ``start`` to ``end``, or ``None`` if either is missing or their zones disagree.

    A zone-aware bound against a naive one has no defined difference (it would raise
    ``TypeError``) — the window is refused rather than guessed.
    """
    if start is None or end is None:
        return None
    if (start.tzinfo is None) != (end.tzinfo is None):
        return None
    if start.tzinfo is not None:
        # Python subtracts two datetimes sharing one tzinfo object (two "ET" bounds -> the same
        # ZoneInfo) as WALL-CLOCK time, ignoring a DST transition between them. Elapsed hours
        # need both in UTC first: a spring-forward 48 h wall span is 47 h elapsed, a fall-back 49.
        start, end = start.astimezone(UTC), end.astimezone(UTC)
    return round((end - start).total_seconds() / 3600.0, 1)


class _Window(NamedTuple):
    """The window used to dimension the runtime — bounds, hours, and citation stay together."""

    order_id: str | None
    hours: float
    citation: str
    verified: bool
    start: str  # the same bound the hours are measured from (order effective, or emergency start)
    end: str
    windows: tuple[AuthorizationWindow, ...] = ()


def _backup_orders(orders: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The orders that authorize backup generation.

    A record that marks ``backup_generation`` on its orders is read by that mark (AQ-13): a
    concurrent order directing generating units must not dimension a backup-gen window. A legacy
    record with no marks falls back to every order.
    """
    if any("backup_generation" in o for o in orders):
        return [o for o in orders if o.get("backup_generation") is True]
    return orders


def _union_hours(spans: list[tuple[datetime, datetime]]) -> float:
    """Elapsed hours covered by the union of ``spans`` (overlaps counted once)."""
    total = 0.0
    cur: tuple[datetime, datetime] | None = None
    for a, b in sorted(spans):
        if cur is None or a > cur[1]:
            if cur is not None:
                total += (cur[1] - cur[0]).total_seconds()
            cur = (a, b)
        else:
            cur = (cur[0], max(cur[1], b))
    if cur is not None:
        total += (cur[1] - cur[0]).total_seconds()
    return round(total / 3600.0, 1)


def _statutory_window(doc: dict[str, Any]) -> tuple[str, str, float | None]:
    """The statutory emergency window's bounds and hours, its end date INCLUSIVE.

    "From June 29 through July 3" covers all of July 3, so a date-only end runs to the end of
    that day: 120 h, not the 96 h a midnight-to-midnight subtraction gives.
    """
    win = (doc.get("event") or {}).get("statutory_emergency_window") or {}
    ws, we = str(win.get("start", "")), str(win.get("end", ""))
    start, end = _parse_dt(ws), _parse_dt(we)
    if end is not None and len(we.strip()) == 10:  # a bare date: through the end of that day
        end = end + timedelta(days=1)
    return ws, we, _span_hours(start, end)


def _authorized_window(doc: dict[str, Any]) -> _Window:
    """The backup-gen authorization window(s): bounds, hours, and citation as one consistent set.

    Reads every order that authorizes backup generation and carries both ``effective`` and
    ``expires`` (AQ-13 — not just the first); the hours are the union of those windows and the
    bounds span them, so ``start``/``end`` always match what ``hours`` measures. Falls back to the
    statutory-emergency window (inclusive dates) when no order isolates an explicit window.
    """
    windows: list[AuthorizationWindow] = []
    spans: list[tuple[datetime, datetime]] = []
    for order in _backup_orders(doc.get("orders") or []):
        eff, exp = order.get("effective"), order.get("expires")
        if not (eff and exp):
            continue
        a, b = _parse_dt(str(eff)), _parse_dt(str(exp))
        hours = _span_hours(a, b)
        if hours is None or hours <= 0 or a is None or b is None:
            continue
        oid = order.get("id")
        windows.append(
            AuthorizationWindow(
                order_id=str(oid) if oid is not None else None,
                start=str(eff),
                end=str(exp),
                hours=hours,
            )
        )
        spans.append((a.astimezone(UTC), b.astimezone(UTC)) if a.tzinfo else (a, b))
    if windows and len({s[0].tzinfo is None for s in spans}) > 1:
        # Zone-aware windows beside naive ones have no common timeline — no union, no ordering.
        # Refuse the set, as a single mixed window is refused, rather than guess a zone.
        log.warning("air.calibration.mixed_zone_windows", orders=[w.order_id for w in windows])
        return _Window(
            None, 0.0, "backup-generation windows mix zoned and unzoned bounds", False, "", ""
        )
    if windows:
        # Bounds are the earliest start and the latest end, whatever order the record lists them
        # in; the hours stay the union, which excludes gaps and counts overlap once.
        first = windows[min(range(len(spans)), key=lambda i: spans[i][0])]
        last = windows[max(range(len(spans)), key=lambda i: spans[i][1])]
        return _Window(
            order_id=(
                windows[0].order_id
                if len(windows) == 1
                else ", ".join(str(w.order_id) for w in windows)
            ),
            hours=_union_hours(spans) if len(windows) > 1 else windows[0].hours,
            citation="; ".join(f"DOE Order {w.order_id} {w.start}..{w.end}" for w in windows),
            verified=True,
            start=first.start,
            end=last.end,
            windows=tuple(windows),
        )

    # Fallback: the statutory emergency window (dates only, inclusive) — a looser bound.
    ws, we, hours = _statutory_window(doc)
    if hours is not None and hours > 0:
        return _Window(
            order_id=None,
            hours=hours,
            citation=f"statutory emergency window {ws}..{we} (inclusive)",
            verified=True,
            start=ws,
            end=we,
        )
    return _Window(None, 0.0, "no bounded window in the captured event", False, "", "")


# The corridor_linkage keys this reader consumes. The authorization key is matched exactly.
# The facility-dispatch key carries a site-specific permit id
# (``facility_p0138965_gensets_dispatched``), so it is matched by its FULL shape — not by the
# ``facility_`` prefix, which a future unrelated entry (``facility_p0138965_permit_issued``,
# tagged [verified]) would satisfy and so flip ``facility_dispatch_confirmed`` (AQ-23). That flag
# is the one thing standing between the model and asserting a specific fleet ran.
_BACKUP_LINKAGE_KEY = "data_center_backup_dispatch_authorized"
_FACILITY_DISPATCH_KEY = re.compile(r"^facility_[a-z0-9]+_gensets_dispatched$")


def _linkage_tag(doc: dict[str, Any], key: str) -> str | None:
    """The provenance tag of the ``corridor_linkage`` entry named exactly ``key``."""
    body = (doc.get("corridor_linkage") or {}).get(key)
    return cast("str | None", body.get("tag")) if isinstance(body, dict) else None


def _facility_dispatch_tag(doc: dict[str, Any]) -> str | None:
    """The tag of the single facility-dispatch linkage entry, or ``None``.

    More than one matching entry is ambiguous (which facility ran?) and reads as unconfirmed.
    """
    linkage = doc.get("corridor_linkage") or {}
    keys = [k for k in linkage if _FACILITY_DISPATCH_KEY.match(str(k))]
    if len(keys) != 1:
        if keys:
            log.warning("air.calibration.ambiguous_facility_linkage", keys=keys)
        return None
    return _linkage_tag(doc, keys[0])


def load_captured_event(
    *,
    event_relpath: str = _DEFAULT_EVENT_RELPATH,
    settings: Settings | None = None,
) -> CapturedDispatchEvent | None:
    """Read a committed grid-reliability event record into a :class:`CapturedDispatchEvent`.

    Returns ``None`` when the record is absent, so a site/checkout without the captured event
    degrades to the pure #1176 band rather than breaking — and likewise when the record carries
    no bounded window. A missing window is an absence, not a 0-hour event: rendering it as zero
    would flow into a 0 tpy, cap-compliant scenario (AQ-23, the AQ-03 rule).
    """
    settings = settings or get_settings()
    path = settings.extracted_dir / event_relpath
    if not path.is_file():
        log.info("air.calibration.no_event", path=str(path))
        return None
    doc = cast("dict[str, Any]", safe_load(path.read_text(encoding="utf-8")))

    event = doc.get("event") or {}
    win = _authorized_window(doc)
    if not win.verified:
        log.warning("air.calibration.no_bounded_window", path=str(path))
        return None

    backup_authorized = _linkage_tag(doc, _BACKUP_LINKAGE_KEY) == "[verified]"
    facility_confirmed = _facility_dispatch_tag(doc) == "[verified]"

    window_pv = ProvenancedValue.from_document(
        win.hours, "hr", citation=win.citation, confidence="high"
    )

    caveats = [
        "The authorized window is [verified] from the captured order; whether this facility "
        "ran, and for how long inside the window, is [open] — the order is RTO-wide and names "
        "no facility. facility_dispatch_confirmed stays False until a facility runtime record lands.",
    ]
    if not backup_authorized:
        caveats.append(
            "Backup-generation dispatch authorization not asserted [verified] in this record."
        )

    orders = doc.get("orders") or []
    backup_ids = {str(o.get("id")) for o in _backup_orders(orders)}
    other = [str(o.get("id")) for o in orders if str(o.get("id")) not in backup_ids]
    sw_start, sw_end, sw_hours = _statutory_window(doc)
    extensions: list[str] = []
    for o in orders:
        ext = o.get("extension")
        if (
            str(o.get("id")) in backup_ids
            and isinstance(ext, dict)
            and ext.get("captured") is False
        ):
            through = ext.get("through")
            extensions.append(
                f"{ext.get('id')} (through {through})" if through else str(ext.get("id"))
            )
    if other:
        caveats.append(
            f"Order(s) {', '.join(other)} in the same event do not authorize backup generation "
            "(they direct specified generating units), so they neither dimension the window nor "
            "count toward recurrence."
        )
    if sw_hours is not None and win.windows:
        relation = (
            "wider than"
            if sw_hours > win.hours
            else "narrower than"
            if sw_hours < win.hours
            else "the same length as"
        )
        caveats.append(
            f"The statutory emergency window ({sw_start}..{sw_end}, inclusive: {sw_hours:g} h) is "
            f"{relation} the backup-generation authorization ({win.hours:g} h); the runtime is "
            "dimensioned by the authorization, which is what permits backup generation to run."
        )
    if extensions:
        caveats.append(
            f"The record notes extension(s) {', '.join(extensions)} it did not capture "
            "([reference]); they would lengthen the authorization and are not used."
        )

    captured = CapturedDispatchEvent(
        name=str(event.get("name") or doc.get("meta", {}).get("subject") or path.stem),
        order_id=win.order_id,
        window_start=win.start,
        window_end=win.end,
        authorized_window_hours=window_pv,
        backup_generation_authorized=backup_authorized,
        facility_dispatch_confirmed=facility_confirmed,
        source_relpath=event_relpath,
        authorization_windows=list(win.windows),
        other_orders=other,
        statutory_window_start=sw_start or None,
        statutory_window_end=sw_end or None,
        statutory_window_hours=sw_hours,
        uncaptured_extensions=extensions,
        citations=[win.citation],
        caveats=caveats,
    )
    log.info(
        "air.calibration.loaded_event",
        name=captured.name,
        order_id=win.order_id,
        window_hours=win.hours,
        facility_confirmed=facility_confirmed,
    )
    return captured


def event_anchored_runtime(
    event: CapturedDispatchEvent,
    *,
    assumptions: EventAnchoredAssumptions | None = None,
) -> EventAnchoredRuntime:
    """Anchor the forced-runtime band to a captured event's window (the #1182 calibration).

    ``runtime = authorized_window_hours x duty_fraction x events_per_year`` per engine. The
    ``high`` point (full duty) is `[derived]` only when it is exactly one verified window
    (``events_per_year == 1`` and the window itself is a document value); any other recurrence
    multiplies an `[inference]` into it, so it is an ``assumption`` (AQ-14). ``low``/``central``
    scale it by the unobserved intra-window duty and are always `[inference]`. It is never an
    annual *ceiling*: further authorized events that season are plausible but uncounted.
    """
    assumptions = assumptions or EventAnchoredAssumptions()
    window = event.authorized_window_hours.value
    if event.authorized_window_hours.source != "document" or window <= 0:
        # Refuse rather than dimension a band off an absent window (AQ-23): a 0 hr band would
        # evaluate to a clean, cap-compliant scenario.
        raise ValueError(
            f"captured event {event.name!r} has no bounded authorized window "
            f"({window:g} hr, {event.authorized_window_hours.source}) — cannot anchor a runtime band"
        )
    if assumptions.events_per_year is None:
        # What the record supports (AQ-13): one captured backup-generation authorization event.
        # Its windows are one event however many orders carry them; other orders in it that do
        # not authorize backup generation are not counted.
        epy = 1.0
        events_pv = ProvenancedValue.derived(
            epy,
            "events/yr",
            citation=f"{event.name}: 1 captured backup-generation authorization event "
            f"(Order {event.order_id})"
            + (f"; not counted: {', '.join(event.other_orders)}" if event.other_orders else "")
            + " — a count of what was captured, a floor on the year, not a forecast",
            confidence="medium",
        )
    else:
        epy = assumptions.events_per_year
        events_pv = ProvenancedValue.assume(
            epy,
            "events/yr",
            why="assumed annual recurrence of such authorized reliability events — [inference]; "
            "the captured record supports one backup-generation authorization event",
        )

    # The high point is a verified figure only when it is exactly one captured window: full
    # duty, one event, and a window read from the order (not the 0-hour "no window" stand-in).
    high_is_one_window = (
        assumptions.duty_fraction_high == 1.0
        and epy == 1.0
        and event.authorized_window_hours.source == "document"
    )

    def _runtime(frac: float, label: str, *, derived: bool) -> ProvenancedValue:
        hours = round(window * frac * epy, 2)
        cite = (
            f"{window:g} hr authorized window x {frac:g} {label} duty x {epy:g} events/yr "
            f"(anchored to {event.name}"
            + (f", Order {event.order_id}" if event.order_id else "")
            + ")"
        )
        if derived:
            return ProvenancedValue.derived(hours, "hr/yr", citation=cite, confidence="medium")
        return ProvenancedValue.assume(
            hours, "hr/yr", why=cite + " — [inference]: intra-window duty unobserved"
        )

    caveats = [
        *event.caveats,
        "Reliability / compliance stress-test only — economic peak-shaving and demand-response "
        "are out of scope for this epic.",
        (
            "runtime_hours_high is one captured event's full authorized window (full duty, "
            "1 event/yr) — the window is [verified]; it is not an annual ceiling, since further "
            "authorized events are plausible but uncounted."
            if high_is_one_window
            else f"runtime_hours_high is the authorized window x an [inference] recurrence of "
            f"{epy:g} events/yr — an assumption, not a verified figure."
        ),
        "The lower band points apply an [inference] intra-window duty fraction.",
    ]
    est = EventAnchoredRuntime(
        event=event,
        events_per_year=events_pv,
        runtime_hours_low=_runtime(assumptions.duty_fraction_low, "low", derived=False),
        runtime_hours_central=_runtime(assumptions.duty_fraction_central, "central", derived=False),
        runtime_hours_high=_runtime(
            assumptions.duty_fraction_high, "high", derived=high_is_one_window
        ),
        assumptions=assumptions,
        caveats=caveats,
    )
    log.info(
        "air.calibration.runtime",
        window_hours=window,
        central_hr=est.runtime_hours_central.value,
        high_hr=est.runtime_hours_high.value,
    )
    return est


def calibrate_dispatch(
    *,
    event_relpath: str = _DEFAULT_EVENT_RELPATH,
    assumptions: EventAnchoredAssumptions | None = None,
    settings: Settings | None = None,
) -> EventAnchoredRuntime | None:
    """Load the captured event and anchor the runtime band to it (``None`` if no event)."""
    settings = settings or get_settings()
    event = load_captured_event(event_relpath=event_relpath, settings=settings)
    if event is None:
        return None
    return event_anchored_runtime(event, assumptions=assumptions)


def event_anchored_scenario(
    runtime: EventAnchoredRuntime,
    *,
    band: str = "high",
    factors_basis: FactorBasis = "permit",
) -> AirScenario:
    """Build an emissions scenario from an event-anchored runtime band point.

    Names the scenario ``reliability_dispatch_event_<band>`` (distinct from the pure #1176
    band) and cites the captured event, so the committed artifact self-documents its anchor.
    Feed to :func:`watermark.air.scenario.evaluate` for the NSR cap check.
    """
    point = {
        "low": runtime.runtime_hours_low,
        "central": runtime.runtime_hours_central,
        "high": runtime.runtime_hours_high,
    }[band]
    ev = runtime.event
    citation = (
        f"event-anchored dispatch ({band} band): {point.value:g} hr/yr per engine, "
        f"anchored to {ev.name}"
        + (f" (Order {ev.order_id})" if ev.order_id else "")
        + f" — window [verified], duty [inference], recurrence {runtime.events_per_year.source}; "
        "facility dispatch [open]"
    )
    scenario = reliability_dispatch_scenario(
        point.value,
        band=f"event_{band}",
        citation=citation,
        factors_basis=factors_basis,
    )
    return scenario
