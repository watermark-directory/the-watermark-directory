"""``watermark corpus staleness`` — report which registers and watches have aged out (#2069 lesson).

A **report, not a gate**: it prints and, once its arguments validate, exits 0 whatever it finds — the
``mise run yidam-vendor-status`` precedent ("reports drift — a report, never a gate"). A bad
``--kind`` still raises ``typer.BadParameter`` like any other misuse; that is an invocation error,
not a finding. The reduction lives in :mod:`watermark.staleness`; this module only renders it.

``watermark corpus producers`` is the second report here (#2469): which committed extractions
record the model that produced them. Unlike staleness it has a ``--check``, because its
findings are not judgment calls. The reduction lives in :mod:`watermark.pipeline.producers`.
"""

from __future__ import annotations

import json

import typer
from rich.table import Table

from watermark.cli._base import console, corpus_app, get_settings

_STANDING_STYLE = {
    "overdue": "bold red",
    "unknown": "bold yellow",
    "uncheckable": "dim cyan",
    "current": "green",
}


@corpus_app.command("staleness")
def corpus_staleness(
    kind: str = typer.Option(
        "",
        "--kind",
        help="Limit to one subject kind: register | watch. Default: both.",
    ),
    as_json: bool = typer.Option(
        False, "--json", help="Emit the whole report as JSON instead of tables."
    ),
    as_markdown: bool = typer.Option(
        False,
        "--markdown",
        help="Emit the report as a Markdown issue body (what the scheduled workflow posts).",
    ),
    verbose: bool = typer.Option(
        False, "--verbose", "-v", help="Print every subject, including the current ones."
    ),
) -> None:
    """Which registers, standing watches and scheduled datasets are past their cadence.

    Measures every subject on three **independently authored** axes — the date it claims for
    itself, the last commit touching its path, and a cadence declared somewhere else (the catalog
    entry for a register, a dated trigger for a watch) — because a check that parsed the register's
    own status line and compared it to nothing would only confirm that the file says what it says.

    Nothing unknowable is reported as fresh. A register with no catalog entry, a date that cannot be
    parsed, a cadence written in English, a watch with no top-level dated trigger: each reports
    **unknown**. ``on-demand`` and ``static`` report **uncheckable** and get their own section —
    a cadence that can never be overdue is a finding, not a pass.

    Catalog datasets on a schedule are measured too (#2420), through the catalog's own clock
    rule: the ones overdue, and the ones with a cadence and no date to read it against.

    ``--markdown`` writes the whole report as an issue body. ``.github/workflows/
    staleness-report.yml`` posts it to one tracking issue on a timer, so that finding an overdue
    register no longer depends on someone thinking to look.

    Exits 0 whatever it finds — it is a report. (An unsupported ``--kind`` is still rejected as a
    bad argument; that is misuse, not a finding.)
    """
    from watermark.staleness import build_report, render_markdown

    if as_json and as_markdown:
        raise typer.BadParameter("--json and --markdown are two outputs; pick one")

    settings = get_settings()
    report = build_report(settings=settings)

    subjects = report.subjects
    if kind:
        if kind not in {"register", "watch"}:
            raise typer.BadParameter("--kind must be 'register' or 'watch'")
        if as_markdown:
            # The posted report is the whole one: a filtered body would overwrite the issue
            # with a list that silently omits a kind.
            raise typer.BadParameter("--markdown writes the whole report; drop --kind")
        subjects = [s for s in subjects if s.kind == kind]
    # Datasets are their own kind of subject; a --kind filter asks for one of the other two.
    datasets = [] if kind else report.datasets

    if as_markdown:
        print(render_markdown(report), end="")
        return

    if as_json:
        print(
            json.dumps(
                {
                    "asof": report.asof.isoformat(),
                    "shallow_history": report.shallow_history,
                    "subjects": [s.model_dump(mode="json") for s in subjects],
                    "datasets": [d.model_dump(mode="json") for d in datasets],
                },
                indent=2,
            )
        )
        return

    console.print(f"[bold]corpus staleness[/] — as of {report.asof.isoformat()}\n")
    if report.shallow_history:
        console.print(
            "[bold red]SHALLOW CLONE[/] — git history is truncated, so no subject has a commit "
            "date.\n"
            "[dim]A shallow clone dates every path to its boundary commit, which would age an "
            "undated register from the day of the checkout. Standings below rest on declared "
            "dates only; run `git fetch --unshallow` for the full report.[/]\n"
        )

    for order, heading in (
        ("overdue", "OVERDUE — past a declared cadence"),
        ("unknown", "UNKNOWN — nothing can say whether these are stale"),
    ):
        rows = [s for s in subjects if s.standing == order]
        if not rows:
            console.print(f"[green]none {order}[/]\n")
            continue
        table = Table(title=f"{heading}  ({len(rows)})", title_style=_STANDING_STYLE[order])
        table.add_column("kind")
        table.add_column("subject")
        table.add_column("age", justify="right")
        table.add_column("why")
        for s in sorted(rows, key=lambda s: (-(s.age_days or 0), s.relpath)):
            table.add_row(
                s.kind,
                s.relpath,
                f"{s.age_days}d" if s.age_days is not None else "—",
                "\n".join(f"· {r}" for r in s.reasons) or "—",
            )
        console.print(table)
        console.print()

    late = sorted(
        (d for d in datasets if d.standing == "overdue"), key=lambda d: -(d.age_days or 0)
    )
    if late:
        table = Table(
            title=f"DATASETS PAST THEIR REFRESH ALLOWANCE  ({len(late)})", title_style="bold red"
        )
        table.add_column("dataset")
        table.add_column("cadence")
        table.add_column("last")
        table.add_column("age", justify="right")
        table.add_column("allowed", justify="right")
        for d in late:
            table.add_row(d.id, d.cadence, d.ref or "—", f"{d.age_days}d", f"{d.allowed_days}d")
        console.print(table)
        console.print()
    undated = [d for d in datasets if d.standing == "undated"]
    if undated:
        console.print(
            f"[bold yellow]DATASETS ON A SCHEDULE WITH NO DATE[/] ({len(undated)}) — a cadence "
            "is declared and nothing can be measured against it."
        )
        for d in undated:
            console.print(f"  [dim]{d.cadence:<10}[/] {d.id}")
        console.print()

    catalogless = [s for s in report.catalogless_registers if s in subjects]
    if catalogless:
        table = Table(
            title=f"REGISTERS WITH NO CATALOG ENTRY OF THEIR OWN  ({len(catalogless)})",
            title_style="bold yellow",
        )
        table.add_column("register")
        table.add_column("covered by")
        for s in sorted(catalogless, key=lambda s: s.relpath):
            table.add_row(
                s.relpath,
                f"template {s.catalog_id!r}" if s.catalog_id else "[bold red]nothing[/]",
            )
        console.print(table)
        console.print(
            "[dim]A slug-scoped template entry nominally matches these paths and shares one\n"
            "`last_refreshed` across every site it covers, so it cannot answer for any of them.[/]\n"
        )

    unchk = [s for s in report.uncheckable if s in subjects]
    if unchk:
        cadences = sorted({s.cadence or "?" for s in unchk})
        console.print(
            f"[cyan]UNCHECKABLE BY DECLARATION[/] — {len(unchk)} subject(s) declare "
            f"{', '.join(repr(c) for c in cadences)}, which can never be overdue.\n"
            "[dim]Either that is a deliberate terminal state, or these need real cadences. It is\n"
            "not a passing check and this report will not present it as one.[/]\n"
        )
        for s in sorted(unchk, key=lambda s: s.relpath):
            console.print(f"  [dim]{s.cadence:<10}[/] {s.relpath}")
        console.print()

    divergent = [s for s in report.divergent if s in subjects]
    if divergent:
        console.print("[yellow]STATED DATE BEHIND ITS OWN FILE[/] [dim](advisory)[/]")
        for s in divergent:
            console.print(f"  {s.relpath}\n    [dim]{s.divergence}[/]")
        console.print()

    if verbose:
        current = [s for s in subjects if s.standing == "current"]
        console.print(f"[green]CURRENT[/] ({len(current)})")
        for s in sorted(current, key=lambda s: s.relpath):
            console.print(f"  [dim]{s.age_days}d[/] {s.relpath}")
        console.print()

    counts = {k: len([s for s in subjects if s.standing == k]) for k in _STANDING_STYLE}
    console.print(
        "  ".join(f"[{_STANDING_STYLE[k]}]{k} {v}[/]" for k, v in counts.items())
        + f"   of {len(subjects)} subject(s)"
    )
    console.print("[dim]A report, not a gate — findings never change this command's exit code.[/]")


@corpus_app.command("producers")
def corpus_producers(
    check: bool = typer.Option(
        False,
        "--check",
        help="Exit 1 when the committed extractions and the unrecorded list disagree.",
    ),
    as_json: bool = typer.Option(False, "--json", help="Emit the audit as JSON."),
) -> None:
    """Which extractions say what produced them, and which do not (#2469).

    Counts the committed render extractions by the model id each records, and reconciles the
    ones that record none against ``data/producer-unrecorded.yaml``. That list is the corpus
    saying "not known" about a file, and it only shrinks: an entry leaves when its file is
    re-run or removed. Three states are findings: an extraction with no producer that is not
    listed, a listed file that now has one (or is gone), and a ``producer`` block that does
    not validate.

    Reads only committed files. It attaches no model id to anything.
    """
    from watermark.pipeline.producers import UNRECORDED_CEILING, audit

    result = audit(get_settings())

    if as_json:
        print(
            json.dumps(
                {
                    "ok": result.ok,
                    "by_model": result.by_model(),
                    "recorded": {
                        rel: p.model_dump(mode="json") for rel, p in result.recorded.items()
                    },
                    "unrecorded": result.unrecorded,
                    "unrecorded_ceiling": UNRECORDED_CEILING,
                    "unlisted": result.unlisted,
                    "stale": result.stale,
                    "malformed": result.malformed,
                },
                indent=2,
            )
        )
    else:
        table = Table(title="extraction producers")
        table.add_column("producer")
        table.add_column("extractions", justify="right")
        for model, count in result.by_model().items():
            table.add_row(model, str(count))
        table.add_row("[dim]unrecorded[/]", str(len(result.unrecorded)))
        console.print(table)
        for heading, rows in (
            ("no producer, and not on the unrecorded list", result.unlisted),
            ("listed as unrecorded, but recorded now or gone (delete the entry)", result.stale),
            (
                "producer block does not validate",
                [f"{k}: {v}" for k, v in result.malformed.items()],
            ),
        ):
            if rows:
                console.print(f"\n[bold red]{heading}[/]  ({len(rows)})")
                for row in rows:
                    console.print(f"  {row}")
        if result.over_ceiling:
            console.print(
                f"\n[bold red]the unrecorded list has grown[/]: {len(result.unrecorded)} files, "
                f"ceiling {UNRECORDED_CEILING}. Nothing is ever added to it."
            )
        if result.ok:
            console.print("[green]the list and the committed extractions agree[/]")

    if check and not result.ok:
        raise typer.Exit(code=1)
