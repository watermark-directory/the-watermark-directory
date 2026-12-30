"""Tests for ``watermark catalog floor`` — the unattended pull of the always-pull floor (#2420).

No test here touches the network or spawns a subprocess: the plan half reads the committed
catalog and its committed snapshot, and the run half executes against an injected callable.
"""

from __future__ import annotations

import sys
from pathlib import Path

from typer.testing import CliRunner

from watermark.catalog import load_entries
from watermark.catalog.floor import (
    FLOOR,
    FLOOR_ENTRIES,
    FloorReport,
    FloorStep,
    env_name,
    floor_plan,
    floor_run,
    render_markdown,
)
from watermark.catalog.reconcile import load_observed
from watermark.config import Settings
from watermark.site.readiness import BACKDROP_FLOOR_FEEDS
from watermark.sites import SITES

_WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"
_KEYED = Settings(census_api_key="k", eia_api_key="k")
_KEYLESS = Settings(census_api_key="", eia_api_key="")


def _observed() -> dict:  # type: ignore[type-arg]
    snapshot = load_observed()
    assert snapshot is not None
    return dict(snapshot.entries)


# --- what the floor is ------------------------------------------------------------------------
def test_the_floor_is_readinesss_floor_and_nothing_else() -> None:
    """One list of floor feeds. A feed added to readiness without an entry here fails."""
    assert set(FLOOR) == set(BACKDROP_FLOOR_FEEDS)


def test_every_floor_entry_is_a_per_site_connector_with_a_command() -> None:
    entries = {e.id: e for e in load_entries()}
    for entry_id in FLOOR_ENTRIES:
        entry = entries[entry_id]
        assert entry.producer.kind == "connector", entry_id
        assert entry.producer.command, entry_id
        assert entry.site_scope == "slug-scoped", entry_id


def test_the_floor_is_closed_under_its_own_dependencies() -> None:
    """An unattended run must never reach a producer nobody declared safe to run.

    The plan refuses such an upstream at run time (``not-floor``). This holds the committed
    catalog to never needing that refusal.
    """
    entries = {e.id: e for e in load_entries()}
    for entry_id in FLOOR_ENTRIES:
        for dep in entries[entry_id].depends_on:
            if entries[dep].producer.command:
                assert dep in FLOOR_ENTRIES, f"{entry_id} depends on {dep}, which is not floor"


def test_every_required_key_is_a_real_setting() -> None:
    for entry_id, fields in FLOOR.values():
        for field in fields:
            assert field in Settings.model_fields, (entry_id, field)


# --- the plan ---------------------------------------------------------------------------------
def test_the_plan_covers_every_site_and_orders_each_upstream_first() -> None:
    report = floor_plan(settings=_KEYED, observed=_observed())
    assert {s.site for s in report.steps} == set(SITES)
    for site in SITES:
        order = [s.entry_id for s in report.steps if s.site == site]
        assert sorted(order) == sorted(FLOOR_ENTRIES)  # each once, none repeated
        assert order.index("eia-consumer-energy") < order.index("eia-grid-profile")


def test_a_dataset_without_its_key_is_named_and_never_planned_to_run() -> None:
    """Keyless, the economics baseline does not fail: it degrades and looks like a refresh."""
    observed = _observed()
    keyed = floor_plan(settings=_KEYED, observed=observed, force=True)
    keyless = floor_plan(settings=_KEYLESS, observed=observed, force=True)
    assert {s.action for s in keyed.steps} == {"run"}
    by_entry = {s.entry_id: s for s in keyless.steps if s.site == "lima"}
    assert by_entry["economics-baseline"].action == "no-key"
    assert by_entry["economics-baseline"].missing_keys == ("census_api_key",)
    assert by_entry["eia-consumer-energy"].action == "no-key"
    assert by_entry["eia-grid-profile"].action == "no-key"
    assert by_entry["rsei-inventory"].action == "run"  # a keyless public source
    assert keyless.missing_keys == {
        "census_api_key": ["economics-baseline"],
        "eia_api_key": ["eia-consumer-energy", "eia-grid-profile"],
    }


def test_one_site_can_be_planned_alone() -> None:
    report = floor_plan(settings=_KEYED, observed=_observed(), sites=["sidney"])
    assert {s.site for s in report.steps} == {"sidney"}


# --- the run ----------------------------------------------------------------------------------
_UPSTREAM = {"eia-grid-profile": ("eia-consumer-energy",)}


def _step(site: str, entry_id: str, action: str = "run", **extra: object) -> FloorStep:
    return FloorStep(
        site=site,
        entry_id=entry_id,
        command=entry_id.split("-")[0],
        action=action,  # type: ignore[arg-type]
        reason="test",
        **extra,  # type: ignore[arg-type]
    )


def test_a_failure_aborts_its_dependents_and_no_other_site() -> None:
    planned = FloorReport(
        steps=[
            _step("lima", "eia-consumer-energy"),
            _step("lima", "eia-grid-profile"),
            _step("lima", "economics-baseline"),
            _step("sidney", "eia-consumer-energy"),
            _step("sidney", "eia-grid-profile"),
        ]
    )
    calls: list[list[str]] = []

    def execute(argv: list[str]) -> int:
        calls.append(argv)
        return 3 if argv[4:6] == ["lima", "eia"] else 0

    report = floor_run(planned, execute=execute, upstream=_UPSTREAM)
    status = {(s.site, s.entry_id): s.status for s in report.steps}
    assert status[("lima", "eia-consumer-energy")] == "failed"
    assert status[("lima", "eia-grid-profile")] == "aborted"  # its upstream did not refresh
    assert status[("lima", "economics-baseline")] == "ran"  # unrelated to the failure
    assert status[("sidney", "eia-consumer-energy")] == "ran"
    assert status[("sidney", "eia-grid-profile")] == "ran"
    assert len(report.failures) == 2
    assert calls[0] == [sys.executable, "-m", "watermark", "--site", "lima", "eia"]
    assert len(calls) == 4  # the aborted step never spawned


def test_a_crashed_producer_is_a_failed_step_not_a_crashed_run() -> None:
    planned = FloorReport(
        steps=[_step("lima", "rsei-inventory"), _step("sidney", "rsei-inventory")]
    )

    def execute(argv: list[str]) -> int:
        if "lima" in argv:
            raise TimeoutError("wedged")
        return 0

    report = floor_run(planned, execute=execute, upstream={})
    assert [s.status for s in report.steps] == ["failed", "ran"]
    assert report.steps[0].exit_code is None


def test_a_keyless_or_current_step_is_never_executed() -> None:
    planned = FloorReport(
        steps=[
            _step("lima", "eia-consumer-energy", "no-key", missing_keys=("eia_api_key",)),
            _step("lima", "eia-grid-profile"),
            _step("lima", "rsei-inventory", "skip-fresh"),
        ]
    )
    calls: list[list[str]] = []
    report = floor_run(planned, execute=lambda argv: calls.append(argv) or 0, upstream=_UPSTREAM)
    assert calls == []
    assert [s.status for s in report.steps] == ["no-key", "aborted", "fresh"]


# --- the report -------------------------------------------------------------------------------
def test_the_report_names_each_failure_and_each_missing_key_by_its_variable() -> None:
    planned = FloorReport(
        steps=[
            _step("lima", "eia-consumer-energy", "no-key", missing_keys=("eia_api_key",)),
            _step("sidney", "rsei-inventory"),
            _step("troy-piqua", "rsei-inventory"),
        ]
    )
    report = floor_run(
        planned, execute=lambda argv: 2 if "sidney" in argv else 0, upstream=_UPSTREAM
    )
    body = render_markdown(report)
    assert "**Pulled:** 1 dataset(s) across 1 site(s)." in body
    assert (
        "| sidney | `rsei-inventory` | failed (exit 2) | `watermark --site sidney rsei` |" in body
    )
    assert "`WATERMARK_EIA_API_KEY` is not set: `eia-consumer-energy`" in body
    assert "_A plan. Nothing was executed._" not in body
    assert "_A plan. Nothing was executed._" in render_markdown(planned)


def test_the_report_does_not_promise_that_a_failed_pull_wrote_nothing() -> None:
    """A command that writes two files and fails on the second leaves the first rewritten, and
    the workflow stages everything under data/reference/. The report must send the reader to
    the diff, not tell them the committed copy is as it was."""
    planned = FloorReport(steps=[_step("sidney", "eia-consumer-energy")])
    body = render_markdown(floor_run(planned, execute=lambda argv: 2, upstream=_UPSTREAM))
    assert "is unchanged" not in body
    assert "can have written some of its files" in body and "read the diff" in body


# --- the command and the workflow -------------------------------------------------------------
def test_the_command_exits_non_zero_when_a_pull_failed(monkeypatch, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    """Loud on purpose: an upstream that changed shape must be a red run, not a quiet month."""
    import watermark.catalog.floor as floor
    from watermark.cli import app

    planned = FloorReport(
        steps=[_step("lima", "rsei-inventory"), _step("sidney", "rsei-inventory")]
    )
    monkeypatch.setattr(floor, "floor_plan", lambda **_: planned)
    for code, expected in ((0, 0), (5, 1)):
        ran = floor_run(planned, execute=lambda argv, c=code: c, upstream={})
        monkeypatch.setattr(floor, "floor_run", lambda _plan, r=ran: r)
        out = tmp_path / f"floor-{code}.md"
        result = CliRunner().invoke(app, ["catalog", "floor", "--markdown", str(out)])
        assert result.exit_code == expected, result.output
        assert out.read_text().startswith("## Floor refresh")  # written even when it failed


def test_the_workflow_passes_exactly_the_keys_the_floor_asks_for() -> None:
    """The setting names live in Python and the secret names in YAML. Hold them together."""
    job = (_WORKFLOWS / "floor-refresh.yml").read_text()
    needed = {env_name(f) for _, fields in FLOOR.values() for f in fields}
    assert needed == {"WATERMARK_CENSUS_API_KEY", "WATERMARK_EIA_API_KEY"}
    for name in needed:
        assert f"{name}: ${{{{ secrets.{name} }}}}" in job, name
    assert "catalog floor" in job
    assert "data/documents" in job  # the chain-of-custody abort
    assert "gh pr create" in job and "git push origin main" not in job


def test_the_workflow_cuts_its_branch_from_the_default_branch_and_checks_paths_first() -> None:
    job = (_WORKFLOWS / "floor-refresh.yml").read_text()
    # A manual run from a feature branch must not carry that branch's commits into the PR.
    checkout = job[job.index("uses: actions/checkout@v4") : job.index("- name: Set up uv")]
    assert "ref: ${{ github.event.repository.default_branch }}" in checkout
    # The path check runs before the no-change exit, and again after the snapshot is rebuilt.
    step = job[job.index("id: diff") : job.index("- name: Open a PR")]
    body = step[step.index("}\n", step.index("refuse_outside() {")) :]
    first, early_exit = body.index("refuse_outside"), body.index('echo "changed=false"')
    rebuilt, second = body.index("catalog audit --apply"), body.rindex("refuse_outside")
    assert first < early_exit < rebuilt < second
    assert "catalog floor" not in (_WORKFLOWS / "ci.yml").read_text()


def test_only_successful_checks_advance_even_when_data_is_unchanged(tmp_path: Path) -> None:
    from datetime import date

    from watermark.catalog.floor import load_checks, record_checks

    path = tmp_path / "_checks.json"
    planned = FloorReport(
        steps=[
            _step("sidney", "rsei-inventory"),
            _step("lima", "rsei-inventory"),
            _step("lima", "eia-consumer-energy", "no-key"),
            _step("lima", "eia-grid-profile"),
            _step("sidney", "economics-baseline", "skip-fresh"),
        ]
    )
    record_checks(planned, path)
    assert not path.exists()
    path.write_text('{"lima":{"rsei-inventory":"2026-01-01"}}')
    result = floor_run(planned, execute=lambda argv: int("lima" in argv), upstream=_UPSTREAM)
    assert [s.status for s in result.steps] == ["ran", "failed", "no-key", "aborted", "fresh"]
    record_checks(result, path)
    assert load_checks(path) == {
        "lima": {"rsei-inventory": date(2026, 1, 1)},
        "sidney": {"rsei-inventory": result.steps[0].checked},
    }
    before = path.read_bytes()
    record_checks(result, path)
    assert path.read_bytes() == before


def test_concurrent_checks_preserve_every_site(tmp_path: Path) -> None:
    from concurrent.futures import ThreadPoolExecutor
    from datetime import date
    from threading import Barrier

    from watermark.catalog.floor import load_checks, record_checks

    path = tmp_path / "_checks.json"
    sites = sorted(SITES)[:8]
    start = Barrier(len(sites), timeout=10)
    day = date(2026, 12, 30)

    def write(site: str) -> None:
        step = _step(site, "rsei-inventory", status="ran", checked=day)
        start.wait()
        record_checks(FloorReport(steps=[step], executed=True), path)

    with ThreadPoolExecutor(max_workers=len(sites)) as pool:
        list(pool.map(write, sites))

    assert load_checks(path) == {site: {"rsei-inventory": day} for site in sites}
    assert not list(tmp_path.glob("*.part"))


def test_late_writer_cannot_move_a_check_backwards(tmp_path: Path) -> None:
    from datetime import date

    from watermark.catalog.floor import load_checks, record_checks

    path = tmp_path / "_checks.json"
    for day in (date(2026, 12, 30), date(2026, 12, 29)):
        step = _step("sidney", "rsei-inventory", status="ran", checked=day)
        record_checks(FloorReport(steps=[step], executed=True), path)
    assert load_checks(path)["sidney"]["rsei-inventory"] == date(2026, 12, 30)
