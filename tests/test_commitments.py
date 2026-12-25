"""The commitments ledger (#2421): its rules, its tie to the register, and the committed files.

Three layers. The models refuse a row whose standing the evidence does not carry. ``reconcile``
refuses a ledger that has drifted from the register it restates. And every committed ledger is
loaded, checked against its register, and read for the things a model cannot see.
"""

from __future__ import annotations

import copy
import re
from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import ValidationError

from watermark.commitments import (
    LEDGER_FILE,
    Commitment,
    CommitmentLedger,
    Comparison,
    LaterRecord,
    LedgerError,
    Period,
    load_ledger,
    load_register,
    reconcile,
    sites_with_ledgers,
)
from watermark.config import Settings
from watermark.sites import SITES

REPO_ROOT = Path(__file__).resolve().parents[1]
_AGREEMENT = "data/documents/example/agreement.pdf"
_REPORT = "data/documents/example/annual-report.pdf"


def _settings() -> Settings:
    return Settings(data_dir=REPO_ROOT / "data")


def _record(**over: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "id": "REPORT-2026",
        "what": "Employees at the site on December 31, 2026",
        "quantity": 24,
        "unit": "full-time employees",
        "period": "2026",
        "tag": "[verified]",
        "cite": {"file": _REPORT, "page": "p. 2"},
        "vintage": "The company's annual report for 2026, filed with the city",
    }
    return {**base, **over}


def _commitment(**over: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "id": "JOBS",
        "party": "Example LLC",
        "promise": "Employ at least 30 full-time employees at the site",
        "quantity": 30,
        "unit": "full-time employees",
        "place": "100 Example Road",
        "period": {"text": "By December 31, 2026.", "due": "2026-12-31"},
        "tag": "[verified]",
        "cite": {"file": _AGREEMENT, "page": "p. 4"},
        "register": {"instrument": "AGREEMENT", "term": "JOBS"},
        "actuals": ["REPORT-2026"],
        "comparison": {
            "standing": "matched",
            "unit_matches": True,
            "geography_matches": True,
            "period_matches": True,
            "basis": "The report counts full-time employees at the same site on the due date.",
        },
    }
    return {**base, **over}


def _open(**over: Any) -> dict[str, Any]:
    comparison = {"standing": "[open]", "basis": "No report is held.", "holder": "The city clerk"}
    return _commitment(actuals=[], comparison={**comparison, **over})


def _ledger(**over: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "as_of": "2026-12-24",
        "site": "example",
        "subject": "Example LLC's agreement",
        "register": "data/extracted/example/incentive-instruments.yaml",
        "records": [_record()],
        "commitments": [_commitment()],
    }
    return {**base, **over}


def _register(**over: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "site": "example",
        "sources": [{"file": _AGREEMENT}, {"file": _REPORT}],
        "incentive_instruments": [
            {
                "id": "AGREEMENT",
                "held": "executed",
                "counterparty": "Example LLC",
                "terms": [
                    {
                        "id": "JOBS",
                        "tag": "[verified]",
                        "value": "no fewer than thirty (30) full-time employees",
                    }
                ],
            }
        ],
    }
    return {**base, **over}


# --- the rules the models hold -----------------------------------------------------------------


def test_a_matched_row_with_a_verified_record_is_valid() -> None:
    ledger = CommitmentLedger.model_validate(_ledger())
    assert ledger.commitments[0].comparison.standing == "matched"
    assert ledger.record("REPORT-2026").quantity == 24


def test_a_tag_is_read_with_or_without_its_brackets() -> None:
    bracketed = Commitment.model_validate(_commitment(tag="[verified]"))
    bare = Commitment.model_validate(_commitment(tag="verified"))
    assert bracketed.tag == bare.tag == "verified"
    assert Commitment.model_validate(_open()).comparison.standing == "open"


@pytest.mark.parametrize("tag", ["[reference]", "[inference]", "[open]"])
def test_a_commitment_is_verified_or_it_is_a_claim(tag: str) -> None:
    with pytest.raises(ValidationError, match="is a claim"):
        Commitment.model_validate(_commitment(tag=tag))


def test_a_commitment_needs_the_page_it_was_read_on() -> None:
    with pytest.raises(ValidationError, match="needs the page"):
        Commitment.model_validate(_commitment(cite={"file": _AGREEMENT}))


def test_a_claim_is_never_verified() -> None:
    with pytest.raises(ValidationError, match="never \\[verified\\]"):
        Commitment.model_validate(_commitment(kind="claim"))
    claim = Commitment.model_validate(_commitment(kind="claim", tag="[reference]"))
    assert claim.kind == "claim"


def test_an_open_row_names_who_holds_the_number() -> None:
    with pytest.raises(ValidationError, match="names who holds"):
        Commitment.model_validate(_open(holder=None))


def test_an_open_row_joins_no_record() -> None:
    row = _open()
    row["actuals"] = ["REPORT-2026"]
    with pytest.raises(ValidationError, match="joins no record"):
        Commitment.model_validate(row)


def test_an_open_row_states_no_match() -> None:
    with pytest.raises(ValidationError, match="nothing to match"):
        Commitment.model_validate(_open(unit_matches=True))


@pytest.mark.parametrize("flag", ["unit_matches", "geography_matches", "period_matches"])
def test_matched_means_unit_geography_and_period_all_match(flag: str) -> None:
    row = _commitment()
    row["comparison"] = {**row["comparison"], flag: False}
    with pytest.raises(ValidationError, match="this comparison is an inference"):
        Commitment.model_validate(row)
    row["comparison"]["standing"] = "[inference]"
    assert Commitment.model_validate(row).comparison.standing == "inference"


def test_an_inference_says_which_of_the_three_does_not_hold() -> None:
    row = _commitment()
    row["comparison"] = {**row["comparison"], "standing": "[inference]"}
    with pytest.raises(ValidationError, match="say what makes this an inference"):
        Commitment.model_validate(row)


@pytest.mark.parametrize("standing", ["matched", "[inference]"])
def test_a_joined_comparison_needs_a_record_and_all_three_flags(standing: str) -> None:
    row = _commitment(actuals=[])
    row["comparison"] = {**row["comparison"], "standing": standing, "unit_matches": False}
    with pytest.raises(ValidationError, match="needs a later record"):
        Commitment.model_validate(row)
    row = _commitment()
    row["comparison"] = {"standing": standing, "basis": "x", "unit_matches": False}
    with pytest.raises(ValidationError, match="states whether unit, geography and period"):
        Commitment.model_validate(row)


def test_a_verified_record_needs_its_page_and_an_open_one_is_not_a_record() -> None:
    with pytest.raises(ValidationError, match="needs the page"):
        LaterRecord.model_validate(_record(cite={"file": _REPORT}))
    with pytest.raises(ValidationError, match="is not a record"):
        LaterRecord.model_validate(_record(tag="[open]"))


def test_a_matched_row_rests_on_a_verified_record() -> None:
    with pytest.raises(ValidationError, match="rests on a \\[verified\\] record"):
        CommitmentLedger.model_validate(_ledger(records=[_record(tag="[reference]")]))


def test_a_ledger_refuses_dangling_unused_and_repeated_ids() -> None:
    with pytest.raises(ValidationError, match="no record named REPORT-2026"):
        CommitmentLedger.model_validate(_ledger(records=[]))
    with pytest.raises(ValidationError, match="joined to no commitment: SPARE"):
        CommitmentLedger.model_validate(_ledger(records=[_record(), _record(id="SPARE")]))
    with pytest.raises(ValidationError, match="commitment id used more than once: JOBS"):
        CommitmentLedger.model_validate(_ledger(commitments=[_commitment(), _commitment()]))


def test_a_period_date_is_an_iso_date() -> None:
    with pytest.raises(ValidationError, match="must be an ISO date"):
        Period.model_validate({"text": "By year end.", "due": "12/31/2026"})


def test_no_field_carries_a_verdict() -> None:
    """A row records a difference. Nothing in the shape can say a covenant was broken."""
    fields = set(Commitment.model_fields) | set(Comparison.model_fields)
    assert not fields & {"verdict", "breach", "compliant", "met", "shortfall", "status"}
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        Commitment.model_validate(_commitment(verdict="breach"))


# --- the tie to the register -------------------------------------------------------------------


def _reconciled(ledger: dict[str, Any], register: dict[str, Any]) -> list[str]:
    return reconcile(CommitmentLedger.model_validate(ledger), register)


def test_a_ledger_that_restates_its_register_reconciles() -> None:
    assert _reconciled(_ledger(), _register()) == []


def test_a_row_must_name_an_instrument_and_term_the_register_carries() -> None:
    row = _commitment(register={"instrument": "LEASE", "term": "JOBS"})
    assert _reconciled(_ledger(commitments=[row]), _register()) == [
        "JOBS: the register has no instrument LEASE"
    ]
    row = _commitment(register={"instrument": "AGREEMENT", "term": "WAGES"})
    assert _reconciled(_ledger(commitments=[row]), _register()) == [
        "JOBS: AGREEMENT has no term WAGES"
    ]
    row = _commitment(register={"instrument": "AGREEMENT"})
    assert _reconciled(_ledger(commitments=[row]), _register()) == [
        "JOBS: a commitment names the term it was read from"
    ]


def test_a_commitment_cannot_rest_on_a_term_the_register_does_not_verify() -> None:
    register = _register()
    register["incentive_instruments"][0]["terms"][0]["tag"] = "[reference]"
    assert _reconciled(_ledger(), register) == [
        "JOBS: AGREEMENT / JOBS is tagged '[reference]' in the register, so it cannot carry "
        "a commitment"
    ]
    claim = _commitment(
        kind="claim", tag="[reference]", actuals=[], comparison=_open()["comparison"]
    )
    assert _reconciled(_ledger(commitments=[claim], records=[]), register) == []


@pytest.mark.parametrize(
    ("printed", "quantity", "found"),
    [
        ("no fewer than thirty (30) full-time employees", 30, True),
        ("proposed project $400,000,000.00; net $400,000,000.00", 400000000, True),
        ("at least $845,000,000 by 2028", 845000000, True),
        ("average wage of at least 125% of the county average", 125, True),
        ("130 employees", 30, False),
        ("300 employees", 30, False),
        ("30.5 employees on average", 30, False),
        ("$1,949,800 in salaries", 1949800, True),
        ("$11,949,800 in salaries", 1949800, False),
        ("a rate of 2.5 percent", 2.5, True),
    ],
)
def test_a_figure_must_be_printed_in_the_term_it_cites(
    printed: str, quantity: float, found: bool
) -> None:
    register = _register()
    register["incentive_instruments"][0]["terms"][0]["value"] = printed
    problems = _reconciled(_ledger(commitments=[_commitment(quantity=quantity)]), register)
    assert (problems == []) is found
    if not found:
        assert "does not print" in problems[0]


def test_a_figure_held_as_a_structured_value_counts_as_printed() -> None:
    register = _register()
    register["incentive_instruments"][0]["terms"][0] = {
        "id": "JOBS",
        "tag": "[verified]",
        "jobs_full_time": 30,
    }
    assert _reconciled(_ledger(), register) == []


def test_a_cited_file_must_be_a_source_the_register_lists() -> None:
    register = _register(sources=[{"file": _AGREEMENT}])
    assert _reconciled(_ledger(), register) == [
        f"REPORT-2026: {_REPORT} is not a source the register lists"
    ]


def test_a_ledger_and_register_must_be_the_same_sites() -> None:
    assert _reconciled(_ledger(), _register(site="elsewhere")) == [
        "the register is 'elsewhere''s, the ledger 'example''s"
    ]


def test_held_is_read_from_the_register_and_never_restated() -> None:
    ledger = CommitmentLedger.model_validate(_ledger())
    standing = ledger.resolve(_register())["AGREEMENT"]
    assert (standing.held, standing.counterparty) == ("executed", "Example LLC")
    assert "held" not in Commitment.model_fields


# --- loading -----------------------------------------------------------------------------------


def _write(tmp_path: Path, ledger: dict[str, Any], register: dict[str, Any] | None) -> Settings:
    folder = tmp_path / "extracted" / "example"
    folder.mkdir(parents=True)
    (folder / LEDGER_FILE).write_text(yaml.safe_dump(ledger), encoding="utf-8")
    if register is not None:
        (folder / "incentive-instruments.yaml").write_text(
            yaml.safe_dump(register), encoding="utf-8"
        )
    return Settings(data_dir=tmp_path)


def test_a_site_with_no_ledger_loads_none(tmp_path: Path) -> None:
    assert load_ledger("example", Settings(data_dir=tmp_path)) is None
    assert sites_with_ledgers(Settings(data_dir=tmp_path)) == []


def test_a_ledger_loads_against_its_register(tmp_path: Path) -> None:
    settings = _write(tmp_path, _ledger(), _register())
    ledger = load_ledger("example", settings)
    assert ledger is not None
    assert [c.id for c in ledger.commitments] == ["JOBS"]
    assert sites_with_ledgers(settings) == ["example"]


def test_a_ledger_that_has_drifted_from_its_register_is_refused(tmp_path: Path) -> None:
    register = copy.deepcopy(_register())
    register["incentive_instruments"][0]["terms"][0]["value"] = "no fewer than forty (40)"
    settings = _write(tmp_path, _ledger(), register)
    with pytest.raises(LedgerError, match="AGREEMENT / JOBS does not print 30"):
        load_ledger("example", settings)


def test_a_ledger_without_its_register_or_under_the_wrong_site_is_refused(tmp_path: Path) -> None:
    settings = _write(tmp_path, _ledger(), None)
    with pytest.raises(LedgerError, match="is not committed"):
        load_ledger("example", settings)
    (tmp_path / "extracted" / "example").rename(tmp_path / "extracted" / "other")
    with pytest.raises(LedgerError, match="says it is example's"):
        load_ledger("other", settings)


# --- the committed ledgers ---------------------------------------------------------------------

_LEDGER_SITES = sites_with_ledgers(_settings())

# Words that turn a recorded difference into a finding against a party. A ledger row may quote
# none of them as its own conclusion.
_VERDICT = re.compile(r"\b(breach\w*|violat\w*|in default|non-?complian\w*|failed to)\b", re.I)


def test_at_least_one_ledger_is_committed() -> None:
    assert {"fort-wayne", "lima"} <= set(_LEDGER_SITES)


@pytest.mark.parametrize("site", _LEDGER_SITES)
def test_a_committed_ledger_reconciles_with_its_register(site: str) -> None:
    assert site in SITES
    ledger = load_ledger(site, _settings())
    assert ledger is not None
    assert ledger.register_file.startswith(f"data/extracted/{site}/")


@pytest.mark.parametrize("site", _LEDGER_SITES)
def test_every_row_travels_with_what_is_held_of_its_instrument(site: str) -> None:
    ledger = load_ledger(site, _settings())
    assert ledger is not None
    held = ledger.resolve(load_register(ledger, _settings()))
    for row in ledger.commitments:
        assert held[row.register_ref.instrument].held, row.id


@pytest.mark.parametrize("site", _LEDGER_SITES)
def test_every_cite_names_a_source_document(site: str) -> None:
    ledger = load_ledger(site, _settings())
    assert ledger is not None
    for row in [*ledger.commitments, *ledger.records]:
        assert row.cite.file.startswith("data/documents/"), row.id
        assert row.cite.page, row.id


@pytest.mark.parametrize("site", _LEDGER_SITES)
def test_no_row_states_a_verdict(site: str) -> None:
    ledger = load_ledger(site, _settings())
    assert ledger is not None
    for row in ledger.commitments:
        for text in (row.promise, row.comparison.basis, row.note or ""):
            assert not _VERDICT.search(text), f"{row.id}: {text}"


def test_fort_wayne_has_eleven_commitments_one_claim_and_no_later_number() -> None:
    ledger = load_ledger("fort-wayne", _settings())
    assert ledger is not None
    kinds = [row.kind for row in ledger.commitments]
    assert (kinds.count("commitment"), kinds.count("claim")) == (11, 1)
    standings = [row.comparison.standing for row in ledger.commitments]
    assert (standings.count("matched"), standings.count("inference"), standings.count("open")) == (
        0,
        3,
        9,
    )
    # The only later records held are lists of names: none prints a figure.
    assert [r.id for r in ledger.records] == ["CF1-2024", "CF1-2025", "CF1-2026"]
    assert all(r.quantity is None for r in ledger.records)


def test_fort_wayne_commitments_are_terms_of_unexecuted_forms() -> None:
    ledger = load_ledger("fort-wayne", _settings())
    assert ledger is not None
    held = ledger.resolve(load_register(ledger, _settings()))
    assert {s.held for s in held.values()} == {"unexecuted-form"}


def test_fort_wayne_compliance_lists_are_inference_and_never_a_count() -> None:
    ledger = load_ledger("fort-wayne", _settings())
    assert ledger is not None
    rows = {row.id: row for row in ledger.commitments}
    for row_id in ("SB1-JOBS", "SB1-PAYROLL", "TA-CF1-FILING"):
        comparison = rows[row_id].comparison
        assert comparison.standing == "inference"
        assert comparison.unit_matches is False
        assert comparison.geography_matches is True
        assert comparison.holder
    # The agreement's own job covenant is measured against nothing the lists print.
    assert rows["TA-JOBS"].actuals == []
    assert rows["TA-JOBS"].comparison.standing == "open"


def test_lima_has_four_commitments_three_claims_and_executed_instruments() -> None:
    ledger = load_ledger("lima", _settings())
    assert ledger is not None
    kinds = [row.kind for row in ledger.commitments]
    assert (kinds.count("commitment"), kinds.count("claim")) == (4, 3)
    standings = [row.comparison.standing for row in ledger.commitments]
    assert (standings.count("matched"), standings.count("inference"), standings.count("open")) == (
        0,
        1,
        6,
    )
    held = ledger.resolve(load_register(ledger, _settings()))
    assert {s.held for s in held.values()} == {"executed"}
    assert [r.id for r in ledger.records] == [
        "PAAC-MINUTES-2026-02-26",
        "PAAC-MINUTES-2026-03-30",
        "PAAC-MINUTES-2026-04-23",
    ]
    assert all(r.quantity is None for r in ledger.records)


def test_lima_cra_estimates_are_claims_and_roadwork_minutes_are_inference() -> None:
    ledger = load_ledger("lima", _settings())
    assert ledger is not None
    rows = {row.id: row for row in ledger.commitments}
    for row_id in ("CRA-CAPITAL-INVESTMENT", "CRA-JOBS", "CRA-PAYROLL"):
        assert rows[row_id].kind == "claim"
        assert rows[row_id].tag == "reference"
        assert rows[row_id].comparison.standing == "open"
    contrib = rows["RDA-COMPANY-CONTRIBUTION"]
    assert contrib.kind == "commitment"
    assert contrib.quantity == 14500000
    assert contrib.actuals == [r.id for r in ledger.records]
    assert contrib.comparison.standing == "inference"
    assert contrib.comparison.unit_matches is False
    assert contrib.comparison.geography_matches is True
    assert contrib.comparison.period_matches is False
    assert contrib.comparison.holder
