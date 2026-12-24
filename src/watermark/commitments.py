"""The commitments ledger: what an instrument promised, and what a later record shows (#2421).

A site's incentive register (``data/extracted/<slug>/incentive-instruments.yaml``) answers
"what was decided, and on what paper?". This ledger asks the next question of the same paper:
what did each party promise, and what has a public source said since? It is a second
hand-authored, reviewed file beside the register, ``data/extracted/<slug>/commitments.yaml``.

The ledger restates each promise as one row with a party, a quantity, a unit and a period, so a
later record can be set beside it. It does not replace the register and is checked against it:
:func:`reconcile` refuses a ledger whose row names an instrument or term the register does not
carry, whose commitment rests on a term the register does not tag ``[verified]``, or whose
figure does not appear in that term. A ledger can therefore not drift from the reading it was
made from.

Four rules, held by the models and not by convention:

* A **commitment** is read off an instrument, with file and page, and is ``[verified]``. A
  figure from a press release, a staff summary or a party's own account is a **claim**, never
  ``[verified]``.
* A **later record** is ``[verified]`` only with its source, page and vintage.
* A **comparison** is ``matched`` only when the later record states the same measure, for the
  same place and the same period. If any of the three differs it is ``inference``, and the row
  says which. With no later record it is ``open``, and the row names who holds the number.
* **Nothing here is a verdict.** A row records a difference. Whether a difference breaks a
  covenant is answered by the instrument's own terms, which is why no field carries one.

``held`` (what the corpus holds of the instrument: an executed copy, an unexecuted form, a bill
as introduced) is never restated in the ledger. :meth:`CommitmentLedger.resolve` reads it from
the register, so a commitment read off an unsigned form always travels with that fact.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from pathlib import Path, PurePosixPath
from typing import Annotated, Any, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, model_validator

from watermark.config import Settings, get_settings
from watermark.yamlio import safe_load

LEDGER_FILE = "commitments.yaml"

Standing = Literal["verified", "reference", "inference", "open"]
ComparisonStanding = Literal["matched", "inference", "open"]
Kind = Literal["commitment", "claim"]

_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


class LedgerError(RuntimeError):
    """A committed ledger no longer agrees with the register it was read from."""


def _unbracket(value: Any) -> Any:
    """``"[verified]"`` as the corpus writes a tag, read as its bare standing."""
    if isinstance(value, str):
        return value.strip().removeprefix("[").removesuffix("]").strip()
    return value


Tag = Annotated[Standing, BeforeValidator(_unbracket)]
ComparisonTag = Annotated[ComparisonStanding, BeforeValidator(_unbracket)]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class Cite(_Model):
    """Where a reading was made: the source file, and the page it was read on."""

    file: str  # repo-relative, e.g. data/documents/<collection>/…
    page: str | None = None


class RegisterRef(_Model):
    """The entry of the site's instrument register a row was read from."""

    instrument: str
    term: str | None = None


class Period(_Model):
    """The period a promise covers, as the instrument states it.

    ``text`` is always the instrument's own wording, shortened. ``due`` is the date by which a
    promise must first be met, and ``start`` / ``end`` the span it then runs for. Each is set
    only where the instrument prints a date; an undated promise leaves all three null.
    """

    text: str
    due: str | None = None
    start: str | None = None
    end: str | None = None
    recurs: Literal["once", "annual"] = "once"

    @model_validator(mode="after")
    def _dates_are_iso(self) -> Period:
        for name in ("due", "start", "end"):
            value = getattr(self, name)
            if value is not None and not _ISO_DATE.fullmatch(value):
                raise ValueError(f"period.{name} must be an ISO date, got {value!r}")
        return self


class LaterRecord(_Model):
    """One reading from a source dated after the promise, that bears on it.

    ``quantity`` is a number the source prints. ``value`` is a reading that is not a number: a
    date in a cell, or the fact that a name is on a list. A record may carry neither, when the
    whole of what it says is in ``what``. ``vintage`` says what the source is and how current.
    """

    id: str
    what: str
    quantity: int | float | None = None
    value: str | None = None
    unit: str | None = None
    period: str
    tag: Tag
    cite: Cite
    register_ref: RegisterRef | None = Field(default=None, alias="register")
    vintage: str
    note: str | None = None

    @model_validator(mode="after")
    def _a_verified_record_shows_its_page(self) -> LaterRecord:
        if self.tag == "verified" and not self.cite.page:
            raise ValueError(f"{self.id}: a [verified] record needs the page it was read on")
        if self.tag == "open":
            raise ValueError(f"{self.id}: a record that is [open] is not a record; leave it out")
        return self


class Comparison(_Model):
    """How a promise stands against the later records joined to it.

    The three ``*_matches`` flags are stated on every row that joins a record, so the reader can
    see which of unit, place and period carries the comparison and which does not.
    """

    standing: ComparisonTag
    unit_matches: bool | None = None
    geography_matches: bool | None = None
    period_matches: bool | None = None
    basis: str
    holder: str | None = None

    @property
    def flags(self) -> tuple[bool | None, bool | None, bool | None]:
        return (self.unit_matches, self.geography_matches, self.period_matches)


class Commitment(_Model):
    """One promise, read off one instrument, with the later records that bear on it."""

    id: str
    kind: Kind = "commitment"
    party: str
    owed_to: str | None = None
    promise: str
    quantity: int | float | None = None
    unit: str
    place: str
    period: Period
    tag: Tag
    cite: Cite
    register_ref: RegisterRef = Field(alias="register")
    actuals: list[str] = Field(default_factory=list)  # ids of ``LaterRecord``s
    comparison: Comparison
    note: str | None = None

    @model_validator(mode="after")
    def _standing_follows_the_rules(self) -> Commitment:
        if self.kind == "commitment":
            if self.tag != "verified":
                raise ValueError(
                    f"{self.id}: a commitment is read off an instrument and is [verified]; "
                    "a figure with any other standing is a claim"
                )
            if not self.cite.page:
                raise ValueError(f"{self.id}: a commitment needs the page it was read on")
        elif self.tag == "verified":
            raise ValueError(
                f"{self.id}: a claim is a party's account and is never [verified]; "
                "if an instrument binds the party to it, it is a commitment"
            )
        return self

    @model_validator(mode="after")
    def _comparison_follows_the_rules(self) -> Commitment:
        cmp = self.comparison
        if cmp.standing == "open":
            if self.actuals:
                raise ValueError(
                    f"{self.id}: an [open] row joins no record; a record that bears on the "
                    "promise makes the comparison an inference"
                )
            if not cmp.holder:
                raise ValueError(f"{self.id}: an [open] row names who holds the number")
            if any(flag is not None for flag in cmp.flags):
                raise ValueError(f"{self.id}: an [open] row has nothing to match")
            return self
        if not self.actuals:
            raise ValueError(f"{self.id}: a {cmp.standing} comparison needs a later record")
        if any(flag is None for flag in cmp.flags):
            raise ValueError(
                f"{self.id}: a row that joins a record states whether unit, geography and "
                "period match"
            )
        if cmp.standing == "matched" and not all(cmp.flags):
            raise ValueError(
                f"{self.id}: matched means unit, geography and period all match; "
                "this comparison is an inference"
            )
        if cmp.standing == "inference" and all(cmp.flags):
            raise ValueError(
                f"{self.id}: unit, geography and period all match, so say what makes this an "
                "inference by setting the one that does not hold"
            )
        return self


class InstrumentStanding(_Model):
    """What the corpus holds of an instrument, read from the site's register."""

    instrument: str
    kind: str | None = None  # the register's own word for what the instrument is
    held: str | None
    held_note: str | None = None
    counterparty: str | None = None
    adopting_act: str | None = None


class CommitmentLedger(_Model):
    """A site's reviewed ledger file."""

    as_of: str
    site: str
    subject: str
    strengthens: list[str] = Field(default_factory=list)
    issue: str | None = None
    # Repo-relative path of the instrument register every row was read from.
    register_file: str = Field(alias="register")
    records: list[LaterRecord] = Field(default_factory=list)
    commitments: list[Commitment]
    open_items: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _ids_resolve(self) -> CommitmentLedger:
        for kind, ids in (
            ("record", [r.id for r in self.records]),
            ("commitment", [c.id for c in self.commitments]),
        ):
            repeated = sorted({i for i in ids if ids.count(i) > 1})
            if repeated:
                raise ValueError(f"{kind} id used more than once: {', '.join(repeated)}")
        known = {r.id: r for r in self.records}
        joined: set[str] = set()
        for row in self.commitments:
            missing = [a for a in row.actuals if a not in known]
            if missing:
                raise ValueError(f"{row.id}: no record named {', '.join(missing)}")
            joined.update(row.actuals)
            if row.comparison.standing == "matched" and not any(
                known[a].tag == "verified" for a in row.actuals
            ):
                raise ValueError(f"{row.id}: a matched comparison rests on a [verified] record")
        unused = sorted(set(known) - joined)
        if unused:
            raise ValueError(f"record joined to no commitment: {', '.join(unused)}")
        return self

    def record(self, record_id: str) -> LaterRecord:
        return next(r for r in self.records if r.id == record_id)

    def resolve(self, register: Mapping[str, Any]) -> dict[str, InstrumentStanding]:
        """Each instrument a row rests on, with what the register says the corpus holds of it."""
        entries = _instruments(register)
        out: dict[str, InstrumentStanding] = {}
        for row in self.commitments:
            entry = entries.get(row.register_ref.instrument)
            if entry is None or row.register_ref.instrument in out:
                continue
            out[row.register_ref.instrument] = InstrumentStanding(
                instrument=row.register_ref.instrument,
                kind=_text(entry.get("kind")),
                held=_text(entry.get("held")),
                held_note=_text(entry.get("held_note")),
                counterparty=_text(entry.get("counterparty")),
                adopting_act=_text(entry.get("adopting_act")),
            )
        return out


def _text(value: Any) -> str | None:
    return " ".join(value.split()) if isinstance(value, str) and value.strip() else None


def _instruments(register: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    listed = register.get("incentive_instruments")
    return {
        str(entry["id"]): entry
        for entry in (listed if isinstance(listed, list) else [])
        if isinstance(entry, dict) and "id" in entry
    }


def _strings(node: Any) -> Iterator[str]:
    """Every scalar under ``node``, keys included: the whole of what a register term says."""
    if isinstance(node, dict):
        for key, value in node.items():
            yield str(key)
            yield from _strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from _strings(value)
    elif node is not None:
        yield str(node)


def _states(term: Mapping[str, Any], quantity: int | float) -> bool:
    """Whether a register term prints this number, however it groups the digits."""
    text = " ".join(_strings(term)).replace(",", "")
    wanted = f"{quantity:g}" if isinstance(quantity, float) else str(quantity)
    # A trailing ".00" is the same number; any other decimal tail is a different one.
    return re.search(rf"(?<![\d.]){re.escape(wanted)}(?!\d|\.\d*[1-9])", text) is not None


def reconcile(ledger: CommitmentLedger, register: Mapping[str, Any]) -> list[str]:
    """Every way ``ledger`` disagrees with the register it names; empty when it agrees.

    The register is the reviewed reading of the instruments. A ledger row is a restatement of
    one term of it, so each row must name an instrument and term the register carries, cite a
    file the register lists as a source, and (for a commitment) rest on a ``[verified]`` term
    that prints the row's figure.
    """
    problems: list[str] = []
    if register.get("site") != ledger.site:
        problems.append(f"the register is {register.get('site')!r}'s, the ledger {ledger.site!r}'s")
    entries = _instruments(register)
    sources = {
        s.get("file")
        for s in register.get("sources") or []
        if isinstance(s, dict) and isinstance(s.get("file"), str)
    }
    rows: list[Commitment | LaterRecord] = [*ledger.commitments, *ledger.records]
    for row in rows:
        if row.cite.file not in sources:
            problems.append(f"{row.id}: {row.cite.file} is not a source the register lists")
        ref = row.register_ref
        if ref is None:
            continue
        entry = entries.get(ref.instrument)
        if entry is None:
            problems.append(f"{row.id}: the register has no instrument {ref.instrument}")
            continue
        if ref.term is None:
            if isinstance(row, Commitment):
                problems.append(f"{row.id}: a commitment names the term it was read from")
            continue
        terms = [t for t in entry.get("terms") or [] if isinstance(t, dict)]
        term = next((t for t in terms if t.get("id") == ref.term), None)
        if term is None:
            problems.append(f"{row.id}: {ref.instrument} has no term {ref.term}")
            continue
        if not isinstance(row, Commitment):
            continue
        if row.kind == "commitment" and _unbracket(term.get("tag")) != "verified":
            problems.append(
                f"{row.id}: {ref.instrument} / {ref.term} is tagged {term.get('tag')!r} in the "
                "register, so it cannot carry a commitment"
            )
        if row.quantity is not None and not _states(term, row.quantity):
            problems.append(
                f"{row.id}: {ref.instrument} / {ref.term} does not print {row.quantity:,}"
            )
    return problems


def _data_path(relpath: str, settings: Settings) -> Path:
    """A repo-relative ``data/…`` path under the configured data directory."""
    parts = PurePosixPath(relpath).parts
    return settings.data_dir.joinpath(*(parts[1:] if parts and parts[0] == "data" else parts))


def ledger_path(site: str, settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    return settings.extracted_dir / site / LEDGER_FILE


def sites_with_ledgers(settings: Settings | None = None) -> list[str]:
    """Every site slug that has a committed ledger."""
    settings = settings or get_settings()
    if not settings.extracted_dir.is_dir():
        return []
    return sorted(p.parent.name for p in settings.extracted_dir.glob(f"*/{LEDGER_FILE}"))


def load_register(ledger: CommitmentLedger, settings: Settings | None = None) -> dict[str, Any]:
    """The instrument register a ledger names, as committed."""
    settings = settings or get_settings()
    path = _data_path(ledger.register_file, settings)
    if not path.is_file():
        raise LedgerError(f"{ledger.site}: the register {ledger.register_file} is not committed")
    doc = safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(doc, dict):
        raise LedgerError(f"{ledger.site}: {ledger.register_file} is not a register")
    return doc


def load_ledger(
    site: str | None = None, settings: Settings | None = None
) -> CommitmentLedger | None:
    """A site's ledger, checked against its register; ``None`` where the site has none.

    Raises :class:`LedgerError` when the ledger and the register disagree. A ledger that has
    drifted from the reading it restates is refused, never published as it stands.
    """
    settings = settings or get_settings()
    site = site or settings.site
    path = ledger_path(site, settings)
    if not path.is_file():
        return None
    ledger = CommitmentLedger.model_validate(safe_load(path.read_text(encoding="utf-8")))
    if ledger.site != site:
        raise LedgerError(f"{path} is filed under {site} and says it is {ledger.site}'s")
    problems = reconcile(ledger, load_register(ledger, settings))
    if problems:
        raise LedgerError(
            f"{site}: the ledger disagrees with {ledger.register_file}:\n  " + "\n  ".join(problems)
        )
    return ledger


__all__ = [
    "LEDGER_FILE",
    "Cite",
    "Commitment",
    "CommitmentLedger",
    "Comparison",
    "InstrumentStanding",
    "LaterRecord",
    "LedgerError",
    "Period",
    "RegisterRef",
    "ledger_path",
    "load_ledger",
    "load_register",
    "reconcile",
    "sites_with_ledgers",
]
