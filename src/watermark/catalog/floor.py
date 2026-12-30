"""``watermark catalog floor`` — pull the always-pull floor for every site, unattended (#2420).

The floor is the set of connectors keyed only by a site's coordinates, county, state or utility
number (``watermark.site.readiness.BACKDROP_FLOOR_FEEDS``): they carry no curation and no
fabrication risk, which is what makes them the datasets safe to regenerate with nobody
watching. A scheduled workflow (``.github/workflows/floor-refresh.yml``) runs this and opens a
pull request with whatever changed. Curated datasets, and anything merged with an overlay, stay
human-triggered and are not here.

Three rules shape it.

**It runs the catalog's own producers, by the catalog's own clock.** Each step is a
:func:`watermark.catalog.runner.plan` node, so "does this need pulling" is the standing
reconcile already computes and the command is the entry's declared ``producer.command``. There
is no second list of how to pull anything.

**A missing key is a skip, said out loud, and never a degraded pull.** The economics baseline
without a Census key does not fail: it carries the previously committed population forward and
rewrites its own notes to say the figure "may be stale". Run unattended, that is a pull request
which makes the data worse and looks like a refresh. So an entry whose key is absent is not
run at all, and the report names it.

**A failure is loud and is not the end of the run.** One site's upstream error must not hide
thirty-eight sites' results, so every site is attempted. Within a site, a failed step aborts
the steps that depend on it. The report lists every failure and the command exits non-zero, so
the workflow run goes red with the cause in its summary.

The workflow records successful connector runs separately from freshness. A connector may
reuse cached inputs or a pinned release. Its completion date says nothing about data vintage.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from watermark._atomic import locked, replace_atomic
from watermark.catalog.reconcile import ObservedEntry, reconcile
from watermark.catalog.runner import PlanStep, _argv, _subprocess_execute, plan
from watermark.config import Settings, get_settings
from watermark.sites import SITES

# The floor, as catalog entries: each bundle feed in `BACKDROP_FLOOR_FEEDS`, the entry that
# produces it, and the `Settings` fields a LIVE pull of it needs. An empty tuple is a keyless
# public source. `tests/test_catalog_floor.py` holds the feed names to readiness's own list.
FLOOR: dict[str, tuple[str, tuple[str, ...]]] = {
    "economics-baseline": ("economics-baseline", ("census_api_key",)),
    "consumer-energy": ("eia-consumer-energy", ("eia_api_key",)),
    "grid": ("eia-grid-profile", ("eia_api_key",)),
    "rsei": ("rsei-inventory", ()),
}
FLOOR_ENTRIES: tuple[str, ...] = tuple(entry for entry, _ in FLOOR.values())
_REQUIRES: dict[str, tuple[str, ...]] = dict(FLOOR.values())

# What a step is going to do, and then what it did.
FloorAction = Literal["run", "skip-fresh", "no-key", "not-floor"]
FloorStatus = Literal["planned", "ran", "failed", "aborted", "fresh", "no-key", "not-floor"]


class FloorStep(BaseModel):
    """One floor dataset for one site: the plan for it and, after a run, its outcome."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    site: str
    entry_id: str
    command: str | None
    action: FloorAction
    reason: str
    missing_keys: tuple[str, ...] = ()  # the `Settings` fields absent, when action is `no-key`
    status: FloorStatus = "planned"
    exit_code: int | None = None
    checked: date | None = None


class FloorReport(BaseModel):
    """Every step of a floor pull, in the order it was taken."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    steps: list[FloorStep] = Field(default_factory=list)
    executed: bool = False

    def with_status(self, status: FloorStatus) -> list[FloorStep]:
        return [s for s in self.steps if s.status == status]

    @property
    def failures(self) -> list[FloorStep]:
        """Steps that ran and failed, and the steps that could not run because one did."""
        return [s for s in self.steps if s.status in {"failed", "aborted"}]

    @property
    def missing_keys(self) -> dict[str, list[str]]:
        """Each absent setting, with the floor entries that were skipped for want of it."""
        out: dict[str, set[str]] = {}
        for step in self.steps:
            for field in step.missing_keys:
                out.setdefault(field, set()).add(step.entry_id)
        return {field: sorted(ids) for field, ids in sorted(out.items())}


def env_name(field: str) -> str:
    """The environment variable a ``Settings`` field is read from."""
    return f"WATERMARK_{field.upper()}"


def _absent_keys(entry_id: str, settings: Settings) -> list[str]:
    return [f for f in _REQUIRES.get(entry_id, ()) if not getattr(settings, f, "")]


def _floor_step(site: str, step: PlanStep, settings: Settings) -> FloorStep:
    if step.entry_id not in _REQUIRES:
        # An upstream of a floor entry that is not itself floor. Running it unattended would
        # regenerate a dataset nobody declared safe to; refuse, and let the dependents abort.
        return FloorStep(
            site=site,
            entry_id=step.entry_id,
            command=step.command,
            action="not-floor",
            reason="an upstream of a floor entry that is not on the floor; not run unattended",
        )
    if step.action != "run":
        return FloorStep(
            site=site,
            entry_id=step.entry_id,
            command=step.command,
            action="skip-fresh",
            reason=step.reason,
        )
    absent = _absent_keys(step.entry_id, settings)
    if absent:
        return FloorStep(
            site=site,
            entry_id=step.entry_id,
            command=step.command,
            action="no-key",
            reason="no key, so not pulled: " + ", ".join(env_name(f) for f in absent),
            missing_keys=tuple(absent),
        )
    return FloorStep(
        site=site, entry_id=step.entry_id, command=step.command, action="run", reason=step.reason
    )


def floor_plan(
    *,
    settings: Settings | None = None,
    sites: list[str] | None = None,
    force: bool = False,
    observed: Mapping[str, ObservedEntry] | None = None,
) -> FloorReport:
    """What a floor pull would do for every registered site (pure observation).

    Per site, each floor entry is planned through :func:`watermark.catalog.runner.plan` and the
    plans are merged upstream-first with no entry repeated, so ``eia-grid-profile`` follows the
    ``eia-consumer-energy`` it depends on and that one runs once.
    """
    settings = settings or get_settings()
    if observed is None:
        observed = reconcile(settings=settings).entries
    steps: list[FloorStep] = []
    for site in sites if sites is not None else sorted(SITES):
        seen: set[str] = set()
        for entry_id in FLOOR_ENTRIES:
            for node in plan(
                entry_id, site=site, force=force, settings=settings, observed=observed
            ):
                if node.entry_id in seen or node.command is None:
                    continue
                seen.add(node.entry_id)
                steps.append(_floor_step(site, node, settings))
    return FloorReport(steps=steps)


def floor_run(
    planned: FloorReport,
    *,
    execute: Callable[[list[str]], int] | None = None,
    upstream: Mapping[str, tuple[str, ...]] | None = None,
) -> FloorReport:
    """Execute a plan. Every site is attempted; within one, a failure aborts its dependents.

    ``upstream`` maps an entry to the entries it depends on (default: the committed catalog's
    ``depends_on``). ``execute`` is injectable so no test spawns a subprocess.
    """
    execute = execute or _subprocess_execute
    if upstream is None:
        from watermark.catalog import load_entries

        upstream = {e.id: tuple(e.depends_on) for e in load_entries()}
    done: list[FloorStep] = []
    blocked: dict[str, set[str]] = {}  # site -> entries that did not produce a fresh result
    for step in planned.steps:
        bad = blocked.setdefault(step.site, set())
        if step.action == "skip-fresh":
            done.append(step.model_copy(update={"status": "fresh"}))
            continue
        if step.action in {"no-key", "not-floor"}:
            bad.add(step.entry_id)
            done.append(step.model_copy(update={"status": step.action}))
            continue
        if any(dep in bad for dep in upstream.get(step.entry_id, ())):
            bad.add(step.entry_id)
            done.append(step.model_copy(update={"status": "aborted"}))
            continue
        assert step.command is not None  # action == "run" implies a concrete command
        try:
            code: int | None = execute(_argv(step.command, step.site))
        except Exception:  # a timeout, a fork failure: a failed step, not a crashed run
            code = None
        if code == 0:
            done.append(
                step.model_copy(
                    update={"status": "ran", "exit_code": 0, "checked": datetime.now(UTC).date()}
                )
            )
        else:
            bad.add(step.entry_id)
            done.append(step.model_copy(update={"status": "failed", "exit_code": code}))
    return FloorReport(steps=done, executed=True)


_CHECKS = TypeAdapter(dict[str, dict[str, date]])


def load_checks(path: Path) -> dict[str, dict[str, date]]:
    """Last successful connector run by site and dataset. Refuse a damaged ledger."""
    return _CHECKS.validate_json(path.read_bytes(), strict=True) if path.exists() else {}


def record_checks(report: FloorReport, path: Path) -> None:
    """Keep prior successes for skipped or failed steps, even in a partial run."""
    ran = report.with_status("ran")
    if not report.executed or not ran:
        return
    # Lock before reading so every writer merges against the last completed replacement.
    with locked(path):
        checks = load_checks(path)
        for step in ran:
            assert step.checked is not None
            site = checks.setdefault(step.site, {})
            # A longer run can finish after a newer check for this same dataset.
            site[step.entry_id] = max(site.get(step.entry_id, date.min), step.checked)
        payload = _CHECKS.dump_json(checks, indent=2) + b"\n"
        replace_atomic(path, lambda tmp: tmp.write_bytes(payload))


def render_markdown(report: FloorReport) -> str:
    """The run as a pull-request body: what was pulled, what was not, and why."""
    ran = report.with_status("ran")
    fresh = report.with_status("fresh")
    lines = ["## Floor refresh", ""]
    if not report.executed:
        lines += ["_A plan. Nothing was executed._", ""]
    lines += [
        f"- **Pulled:** {len(ran)} dataset(s) across {len({s.site for s in ran})} site(s).",
        f"- **Skipped as current:** {len(fresh)}.",
        f"- **Failed or aborted:** {len(report.failures)}.",
        f"- **Skipped for a missing key:** {len(report.with_status('no-key'))}.",
        "",
    ]
    if report.failures:
        lines += [
            "### Failures",
            "",
            "These did not refresh. An aborted pull was never started and wrote nothing. A "
            "failed pull can have written some of its files before it stopped, so read the "
            "diff for these datasets before merging.",
            "",
            "| Site | Dataset | Outcome | Command |",
            "| --- | --- | --- | --- |",
        ]
        for s in report.failures:
            outcome = (
                "aborted: a dataset it depends on did not refresh"
                if s.status == "aborted"
                else f"failed (exit {s.exit_code if s.exit_code is not None else 'none'})"
            )
            lines.append(
                f"| {s.site} | `{s.entry_id}` | {outcome} | "
                f"`watermark --site {s.site} {s.command}` |"
            )
        lines.append("")
    if report.missing_keys:
        lines += [
            "### Not pulled: no key",
            "",
            "A live pull of these needs a key this run did not have. They were skipped, not "
            "pulled without it: the economics baseline, run keyless, carries old figures "
            "forward and marks them possibly stale.",
            "",
        ]
        for field, entries in report.missing_keys.items():
            names = ", ".join(f"`{e}`" for e in entries)
            lines.append(f"- `{env_name(field)}` is not set: {names}")
        lines.append("")
    refused = report.with_status("not-floor")
    if refused:
        lines += [
            "### Refused",
            "",
            "A floor entry depends on a dataset that is not on the floor. It was not run.",
            "",
            *sorted({f"- `{s.entry_id}`" for s in refused}),
            "",
        ]
    if ran:
        by_entry: dict[str, list[str]] = {}
        for s in ran:
            by_entry.setdefault(s.entry_id, []).append(s.site)
        lines += ["### Pulled", ""]
        for entry_id, where in sorted(by_entry.items()):
            lines.append(f"- `{entry_id}`: {len(where)} site(s)")
        lines.append("")
    lines += [
        "Every dataset here comes from a connector keyed only by a site's county, state or "
        "utility number. None is curated and none is merged with an overlay. Review the diff "
        "like any regenerated reference data.",
    ]
    return "\n".join(lines) + "\n"
