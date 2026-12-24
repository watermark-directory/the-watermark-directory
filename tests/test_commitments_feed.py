"""The ``commitments`` feed (contract 2.26.0, #2421): the ledger as the frontend reads it.

The ledger's own rules are tested in ``test_commitments.py``. These hold the published row: it
carries everything a reader needs to show a promise honestly, and a site with no ledger ships
no feed.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from watermark.commitments import sites_with_ledgers
from watermark.config import Settings
from watermark.site.commitments import export_commitments
from watermark.site.feeds import CONTRACT_VERSION, CommitmentItem

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA = REPO_ROOT / "data"


def _items(site: str) -> list[CommitmentItem]:
    return export_commitments(Settings(data_dir=DATA, site=site))


def _feed(bundle: Path) -> list[dict[str, Any]] | None:
    path = bundle / "feeds" / "commitments.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def test_a_site_with_no_ledger_ships_no_feed(site_bundle: Callable[[str], Path]) -> None:
    assert "urbana" not in sites_with_ledgers(Settings(data_dir=DATA))
    assert _items("urbana") == []
    urbana_bundle = site_bundle("urbana")
    assert _feed(urbana_bundle) is None
    names = [f["name"] for f in json.loads((urbana_bundle / "manifest.json").read_text())["feeds"]]
    assert "commitments" not in names


def test_lima_ships_its_ledger_over_executed_instruments(lima_bundle: Path) -> None:
    manifest = json.loads((lima_bundle / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["contract_version"] == CONTRACT_VERSION == "2.27.0"
    (ref,) = [f for f in manifest["feeds"] if f["name"] == "commitments"]
    rows = _feed(lima_bundle)
    assert rows is not None
    assert (ref["kind"], ref["count"]) == ("collection", 7)
    assert len(rows) == 7
    assert [r["id"] for r in rows] == [item.id for item in _items("lima")]
    for item in _items("lima"):
        assert item.instrument_held == "executed", item.id
        assert item.ledger == "data/extracted/lima/commitments.yaml"
        assert item.as_of == "2026-12-24"


def test_fort_wayne_ships_its_ledger_at_the_current_contract(
    site_bundle: Callable[[str], Path],
) -> None:
    bundle = site_bundle("fort-wayne")
    manifest = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["contract_version"] == CONTRACT_VERSION == "2.27.0"
    (ref,) = [f for f in manifest["feeds"] if f["name"] == "commitments"]
    rows = _feed(bundle)
    assert rows is not None
    assert (ref["kind"], ref["count"]) == ("collection", 12)
    assert len(rows) == 12
    assert [r["id"] for r in rows] == [item.id for item in _items("fort-wayne")]


def test_every_row_carries_its_standing_and_what_is_held_of_its_instrument() -> None:
    """The fourth acceptance criterion of #2421, on the published row."""
    for item in _items("fort-wayne"):
        assert item.standing in ("matched", "inference", "open")
        assert item.basis
        assert item.instrument_held == "unexecuted-form", item.id
        assert item.instrument_kind in ("statement_of_benefits", "taxpayer_agreement")
        assert item.source.startswith("data/documents/fort-wayne/")
        assert item.page
        assert item.ledger == "data/extracted/fort-wayne/commitments.yaml"
        assert item.as_of == "2026-12-24"


def test_an_open_row_names_its_holder_and_an_inference_row_its_records() -> None:
    rows = {item.id: item for item in _items("fort-wayne")}
    for item in rows.values():
        if item.standing == "open":
            assert item.holder and not item.records
            assert (item.unit_matches, item.geography_matches, item.period_matches) == (None,) * 3
        else:
            assert item.records
    jobs = rows["SB1-JOBS"]
    assert [r.id for r in jobs.records] == ["CF1-2024", "CF1-2025", "CF1-2026"]
    assert jobs.records[0].value == "not listed"
    assert (jobs.unit_matches, jobs.geography_matches, jobs.period_matches) == (False, True, False)
    # A list of names prints no count, and the feed supplies none.
    assert all(r.quantity is None for item in rows.values() for r in item.records)


def test_the_one_claim_is_published_as_a_claim() -> None:
    claims = [item for item in _items("fort-wayne") if item.kind == "claim"]
    assert [c.id for c in claims] == ["SB1-RENEWABLE-ENERGY-AND-WATER-GOALS"]
    assert claims[0].evidence == "reference"
    assert claims[0].quantity is None


def test_the_published_row_refuses_what_the_ledger_refuses() -> None:
    row = _items("fort-wayne")[0].model_dump()
    with pytest.raises(ValidationError, match="matched means"):
        CommitmentItem.model_validate({**row, "standing": "matched"})
    with pytest.raises(ValidationError, match="an open row joins no record"):
        CommitmentItem.model_validate({**row, "standing": "open"})
    with pytest.raises(ValidationError, match="a commitment is verified"):
        CommitmentItem.model_validate({**row, "evidence": "reference"})
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        CommitmentItem.model_validate({**row, "verdict": "kept"})


def test_no_other_feed_and_no_readiness_domain_moves(site_bundle: Callable[[str], Path]) -> None:
    """The ledger is published beside the record; it is not evidence for any readiness domain."""
    from watermark.site import readiness

    assert "commitments" not in Path(readiness.__file__).read_text(encoding="utf-8")
    records = json.loads((site_bundle("fort-wayne") / "feeds" / "records.json").read_text())
    assert not [r for r in records if "commitments" in json.dumps(r.get("rel", ""))]
