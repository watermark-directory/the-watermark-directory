"""The ``commitments`` feed: a site's commitments ledger, as published (#2421).

Projects ``data/extracted/<slug>/commitments.yaml`` through :func:`watermark.commitments.load_ledger`,
which refuses a ledger that disagrees with the register it restates. This module adds nothing
and computes nothing: it writes each joined record out beside its promise, and reads what the
corpus holds of each instrument from the register, so a row cannot be published without it.
"""

from __future__ import annotations

from watermark.commitments import (
    Commitment,
    CommitmentLedger,
    InstrumentStanding,
    LaterRecord,
    load_ledger,
    load_register,
)
from watermark.config import Settings, get_settings
from watermark.site.feeds import (
    CommitmentItem,
    CommitmentPeriod,
    CommitmentRecord,
)


def _record(record: LaterRecord) -> CommitmentRecord:
    return CommitmentRecord(
        id=record.id,
        what=record.what,
        quantity=record.quantity,
        value=record.value,
        unit=record.unit,
        period=record.period,
        evidence=record.tag,
        source=record.cite.file,
        page=record.cite.page,
        vintage=record.vintage,
        note=record.note,
    )


def _item(
    row: Commitment, ledger: CommitmentLedger, held: InstrumentStanding | None, relpath: str
) -> CommitmentItem:
    cmp = row.comparison
    return CommitmentItem(
        id=row.id,
        kind=row.kind,
        party=row.party,
        owed_to=row.owed_to,
        promise=" ".join(row.promise.split()),
        quantity=row.quantity,
        unit=row.unit,
        place=row.place,
        period=CommitmentPeriod(**row.period.model_dump()),
        evidence=row.tag,
        instrument=row.register_ref.instrument,
        instrument_kind=held.kind if held else None,
        instrument_held=held.held if held else None,
        instrument_held_note=held.held_note if held else None,
        source=row.cite.file,
        page=row.cite.page,
        standing=cmp.standing,
        unit_matches=cmp.unit_matches,
        geography_matches=cmp.geography_matches,
        period_matches=cmp.period_matches,
        basis=" ".join(cmp.basis.split()),
        holder=" ".join(cmp.holder.split()) if cmp.holder else None,
        records=[_record(ledger.record(record_id)) for record_id in row.actuals],
        note=" ".join(row.note.split()) if row.note else None,
        as_of=ledger.as_of,
        ledger=relpath,
    )


def export_commitments(settings: Settings | None = None) -> list[CommitmentItem]:
    """The active site's ledger rows, in the ledger's order; empty where it has no ledger."""
    settings = settings or get_settings()
    ledger = load_ledger(settings.site, settings)
    if ledger is None:
        return []
    held = ledger.resolve(load_register(ledger, settings))
    relpath = f"data/extracted/{settings.site}/commitments.yaml"
    return [
        _item(row, ledger, held.get(row.register_ref.instrument), relpath)
        for row in ledger.commitments
    ]
