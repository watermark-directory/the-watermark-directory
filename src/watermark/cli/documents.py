"""``watermark documents`` — the corpus' vaulted bytes: their record, and their restoration.

`data/documents/**` is moving out of Git-LFS and into a yidam artifact vault (epic #2141). A vault
stores bytes; git stores the record of them, and this writes that record: one `vault.yaml` per
collection, pinning every file to the content address the vault holds it under.

It needs **neither the real bytes nor the network**. A Git-LFS oid is the SHA-256 of the file's
content — the same value a vault addresses by — so an unresolved pointer already carries its own
address, and this produces identical output on a `git lfs pull`ed tree and on the `lfs: false`
checkout CI uses. `--check` is therefore gateable in CI, which is the whole reason the record can
be trusted. See `docs/artifact-vault.md`.
"""

from __future__ import annotations

from typing import Annotated

import typer

from watermark.cli._base import console, documents_app, get_settings


@documents_app.command("manifest")
def documents_manifest_cmd(
    check: Annotated[
        bool,
        typer.Option(
            "--check",
            help="Report drift between the committed manifests and the tree; write nothing.",
        ),
    ] = False,
    collection: Annotated[
        str,
        typer.Option(
            "--collection",
            help="Limit to one collection, e.g. 'documents/aedg' or 'reference/usgs'.",
        ),
    ] = "",
) -> None:
    """Write (or verify) the committed `vault.yaml` record for every vaulted collection."""
    from watermark.documents.vault import (
        RECORD_KINDS,
        UnaddressableError,
        build,
        byte_coverage,
        collection_of,
        tracked_rels,
        write,
    )
    from watermark.documents.vault import (
        check as check_manifests,
    )

    settings = get_settings()
    data_dir = settings.data_dir
    repo_root = data_dir.parent

    rels: list[str] | None = None
    if collection:
        wanted = collection.strip("/")
        rels = [r for r in tracked_rels(repo_root, data_dir.name) if collection_of(r) == wanted]
        if not rels:
            console.print(f"[red]No Git-LFS-tracked file under[/] {wanted}")
            raise typer.Exit(2)

    if check:
        findings = check_manifests(data_dir, repo_root, rels=rels)
        recorded, present = byte_coverage(data_dir)
        # Two tiers, reported separately (#2159): the record rules ran over every artifact; the
        # byte rules ran over only what is on this disk. One green line for both read as "the
        # corpus is sound" on a runner holding no bytes, where it meant "nothing was asked".
        record_found = sum(f.kind in RECORD_KINDS for f in findings)
        console.print(f"record rules: {recorded} artifact(s) checked · {record_found} finding(s)")
        if present == 0 and rels is None:
            console.print(
                f"[yellow]byte rules: 0 of {recorded} artifact(s) present here — "
                "unrecorded / address-changed / size-changed had nothing to examine[/]"
            )
        else:
            console.print(f"byte rules: {present} of {recorded} artifact(s) present here")
        if not findings:
            console.print("[green]Vault manifests current[/]")
            return
        for finding in findings[:50]:
            console.print(f"[red]{finding.kind}[/] {finding.rel} — {finding.detail}")
        if len(findings) > 50:
            console.print(f"[dim]… and {len(findings) - 50} more[/]")
        console.print(f"\n[red]{len(findings)} finding(s)[/] — run `watermark documents manifest`")
        raise typer.Exit(1)

    try:
        manifests = build(data_dir, repo_root, rels=rels)
    except UnaddressableError as exc:
        console.print(f"[red]{exc}[/]")
        raise typer.Exit(1) from exc

    written = write(data_dir, manifests)
    artifacts = sum(len(m.artifacts) for m in manifests)
    total = sum(m.meta.counts["bytes"] for m in manifests)
    distinct = len({a.sha256 for m in manifests for a in m.artifacts})
    # `write` leaves an unchanged collection alone, so report both halves: "0 rewritten" over a
    # current corpus is the good outcome, and reading it as "nothing found" would be alarming.
    unchanged = len(manifests) - len(written)
    console.print(
        f"[green]{len(written)} manifest(s) rewritten[/], {unchanged} already current · "
        f"{artifacts} artifact(s) · {distinct} distinct address(es) · {total / 1_048_576:.0f} MiB"
    )


@documents_app.command("hydrate")
def documents_hydrate_cmd(
    check: Annotated[
        bool,
        typer.Option("--check", help="Report what hydration would do; write nothing."),
    ] = False,
    collection: Annotated[
        str,
        typer.Option("--collection", help="Limit to one collection, e.g. 'documents/aedg'."),
    ] = "",
    paths_from: Annotated[
        str,
        typer.Option(
            "--paths-from",
            help="File of data/-relative paths (one per line) to hydrate — the selective-pull set.",
        ),
    ] = "",
) -> None:
    """Restore vaulted bytes into the working tree under their as-received names.

    Hardlinks from the yidam vault cache to ``data/<rel>``, so the bytes are on disk once rather
    than twice; copies where the cache is on another device. **Never overwrites a file whose bytes
    differ from the record** — that is reported as a conflict and left alone, because a tool that
    resolved a divergence by overwriting it would destroy the evidence that there was one.

    Not ``yidam vault materialize``: that names its output ``<slug>-<hash8>.<ext>`` and this corpus'
    filenames are evidence. See docs/artifact-vault.md.
    """
    from pathlib import Path

    from watermark.documents.vault import collection_of, hydrate, recorded_rels

    settings = get_settings()
    data_dir = settings.data_dir

    rels: list[str] | None = None
    if paths_from:
        raw = Path(paths_from).read_text(encoding="utf-8").splitlines()
        # Only the two prefixes are removed; the rest of the line is kept VERBATIM. A source
        # filename is evidence here — three carry no extension, many carry spaces — so a name
        # ending in one must reach `hydrate` unchanged and be answered by the record rather than
        # quietly trimmed into a false conflict. A whitespace-only line is padding: no recorded
        # rel is whitespace-only, so skipping those costs nothing.
        #
        # `removeprefix`, not `lstrip("./")`: lstrip takes a CHARACTER SET, so it also ate the
        # leading dot of a legitimate dot-name and any run of slashes.
        rels = [line.removeprefix("./").removeprefix("data/") for line in raw if line.strip()]
    elif collection:
        wanted = collection.strip("/")
        rels = [r for r in recorded_rels(data_dir) if collection_of(r) == wanted]
        if not rels:
            console.print(f"[red]No recorded artifact under[/] {wanted}")
            raise typer.Exit(2)

    outcomes = hydrate(data_dir, rels=rels, settings=settings, check=check)
    counts: dict[str, int] = {}
    for outcome in outcomes:
        counts[outcome.action] = counts.get(outcome.action, 0) + 1

    for outcome in outcomes:
        if outcome.action in ("conflict", "absent-from-cache", "pointer"):
            colour = "yellow" if outcome.action == "absent-from-cache" else "red"
            console.print(f"[{colour}]{outcome.action}[/] {outcome.rel} — {outcome.detail}")

    summary = " · ".join(f"{n} {action}" for action, n in sorted(counts.items()))
    verb = "would hydrate" if check else "hydrated"
    console.print(f"[green]{verb}[/] {len(outcomes)} artifact(s): {summary or 'nothing'}")

    # A conflict is a source byte that disagrees with the committed record — the one outcome that
    # must not pass silently. An uncached artifact is merely absent from THIS machine.
    # A conflict is a source byte disagreeing with the record; a pointer is a stub nothing can
    # read. Both must fail a gate. An uncached artifact is merely absent from THIS machine.
    if counts.get("conflict") or counts.get("pointer"):
        raise typer.Exit(1)


@documents_app.command("pii-screen")
def documents_pii_screen_cmd(
    check: Annotated[
        bool,
        typer.Option(
            "--check",
            help="Fail if any catalogued document has no ledger entry at its current bytes; "
            "write nothing. Needs no source bytes.",
        ),
    ] = False,
    baseline: Annotated[
        bool,
        typer.Option(
            "--baseline",
            help="Record every UNSCREENED document as `baseline` (published, no screen). "
            "The one-time cutover step — never the way to land a new document.",
        ),
    ] = False,
    rel: Annotated[
        list[str] | None,
        typer.Option("--rel", help="Screen (or re-screen) only these documents-relative rels."),
    ] = None,
) -> None:
    """Screen new source documents for citizen PII and record the result (2026-12-17 policy).

    Every document is public unless its `data/site/pii-screen.yaml` entry is `pii` or `unreadable`,
    or it has no entry at its current sha256. This screens exactly those unscreened documents
    (their bytes must be hydrated: `watermark documents hydrate`), so run it after
    `watermark documents manifest` and before `watermark passages` / `watermark export`.
    """
    from datetime import date

    from watermark.documents import pii_screen as ps

    settings = get_settings()
    documents_dir = settings.documents_dir
    path = ps.ledger_path(settings.data_dir)
    raw = ps.load_raw(path)
    ledger = ps.load_ledger(path)
    addresses = ps.current_addresses(documents_dir)
    pending = ps.unscreened(addresses, ledger)
    if rel:
        wanted = {r.removeprefix("data/").removeprefix("documents/") for r in rel}
        missing = sorted(wanted - set(addresses))
        if missing:
            console.print(f"[red]Not a catalogued document:[/] {', '.join(missing)}")
            raise typer.Exit(2)
        pending = sorted(wanted)

    if check:
        console.print(f"{len(addresses)} document(s) catalogued · {len(pending)} unscreened")
        if not pending:
            console.print("[green]PII ledger current[/]")
            return
        for r in pending[:50]:
            console.print(f"[red]unscreened[/] {r}")
        if len(pending) > 50:
            console.print(f"[dim]… and {len(pending) - 50} more[/]")
        console.print(
            "\n[red]Unscreened documents are NOT published.[/] Hydrate them and run "
            "`watermark documents pii-screen`."
        )
        raise typer.Exit(1)

    today = date.today()
    updates: dict[str, dict[str, object]] = {}
    counts: dict[str, int] = {}
    for r in pending:
        if baseline:
            updates[r] = ps.entry_dict(addresses[r], None, today=today)
            counts["baseline"] = counts.get("baseline", 0) + 1
            continue
        file_path = documents_dir / r
        if not file_path.is_file():
            console.print(
                f"[yellow]absent[/] {r} — hydrate it first; left unscreened (unpublished)"
            )
            counts["absent"] = counts.get("absent", 0) + 1
            continue
        outcome = ps.screen_file(file_path, documents_dir=documents_dir)
        sha = ps.sha256_of(file_path)
        if sha != addresses[r]:
            console.print(f"[red]address-mismatch[/] {r} — bytes on disk disagree with the record")
            counts["mismatch"] = counts.get("mismatch", 0) + 1
            continue
        updates[r] = ps.entry_dict(sha, outcome, today=today)
        counts[outcome.result] = counts.get(outcome.result, 0) + 1
        if outcome.result != "clean":
            kinds = sorted({f.kind for f in outcome.findings})
            detail = ", ".join(kinds) if kinds else f"unread pages {outcome.unread_pages}"
            console.print(f"[yellow]{outcome.result}[/] {r} — {detail}")

    merged = ps.merge_entries(raw, updates, keep=addresses)
    ps.write_ledger(
        path,
        {
            "policy": "publish-by-default; withhold a new document only on detected citizen PII",
            "tool_version": ps.TOOL_VERSION,
            "documents": merged,
        },
    )
    summary = " · ".join(f"{n} {k}" for k, n in sorted(counts.items())) or "nothing to screen"
    console.print(f"[green]PII ledger written[/] ({len(merged)} entries): {summary}")
