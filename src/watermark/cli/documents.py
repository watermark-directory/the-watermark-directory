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

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Annotated

import typer

from watermark.cli._base import SITES, console, documents_app, get_settings, read_rel_list

if TYPE_CHECKING:
    from watermark.config import Settings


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
    remote: Annotated[
        bool,
        typer.Option(
            "--remote",
            help="With --check: also ask the vault store for every recorded address (one HEAD "
            "each; needs WATERMARK_DOCUMENTS_OBJECT_STORE_* credentials).",
        ),
    ] = False,
) -> None:
    """Write (or verify) the committed `vault.yaml` record for every vaulted collection."""
    from watermark.documents.vault import (
        RECORD_KINDS,
        UnaddressableError,
        build,
        byte_coverage,
        witness_rels,
        write,
    )
    from watermark.documents.vault import (
        check as check_manifests,
    )

    settings = get_settings()
    data_dir = settings.data_dir
    repo_root = data_dir.parent

    # A narrowed run FILTERS the full run's inventory; it never re-derives one. It used to read
    # Git-LFS alone, and after #2147 untracked the corpus that answered nothing for a newly
    # ingested collection — `--collection documents/<new>` refused the very files the full run
    # recorded (found filing `data/documents/tiffin/council/`).
    wanted = collection.strip("/")
    rels: list[str] | None = None
    if wanted:
        rels = [r for r in witness_rels(data_dir, repo_root) if _in_collection(r, wanted)]
        if not rels:
            console.print(f"[red]No vaultable file present or recorded under[/] {wanted}")
            raise typer.Exit(2)

    if remote and not check:
        console.print("[red]--remote only qualifies --check[/]")
        raise typer.Exit(2)

    if check:
        # The store half runs first and gates independently: a record whose bytes no store holds
        # is exactly what the local rules cannot see (#2267), and it is not "drift" that
        # regenerating the manifest would fix — so its remedy line differs.
        store_failed = remote and not _check_store(settings, data_dir, repo_root, rels)
        # The full check, then filtered: handing `check` the narrowed list would make it the
        # stated inventory, so every OTHER collection's record would read `orphaned` and this
        # collection's unhydrated records `missing` — neither of which the full run reports.
        findings = [
            f
            for f in check_manifests(data_dir, repo_root)
            if not wanted or _in_collection(f.rel, wanted)
        ]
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
            if store_failed:
                raise typer.Exit(1)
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


def _in_collection(rel: str, wanted: str) -> bool:
    """Whether *rel* (an artifact or a ``<collection>/vault.yaml``) belongs to *wanted*."""
    from watermark.documents.vault import collection_of

    try:
        return collection_of(rel) == wanted
    except ValueError:  # a rel with no collection belongs to none — the full run reports it
        return False


def _quiet_http() -> None:
    """One INFO line per request is ~3,500 lines of noise over the whole record; keep failures."""
    import logging

    logging.getLogger("httpx").setLevel(logging.WARNING)


def _check_store(
    settings: Settings, data_dir: Path, repo_root: Path, rels: list[str] | None
) -> bool:
    """Ask the vault store about every recorded address; print the gaps. ``True`` if none."""
    from watermark.documents.store import remote_check, store_from_settings, vault_location
    from watermark.site.objectstore import ObjectStoreUnconfiguredError

    _quiet_http()
    location = vault_location(repo_root)
    try:
        store = store_from_settings(settings, location)
    except ObjectStoreUnconfiguredError as exc:
        console.print(f"[red]{exc}[/]")
        raise typer.Exit(2) from exc
    report = remote_check(data_dir, store, location, rels=rels)
    console.print(
        f"store rules: {report.addresses} distinct address(es) asked of "
        f"s3://{location.bucket}/{location.prefix} · {len(report.findings)} finding(s)"
        + (
            f" · {report.local_only} local-only (redistributable: false)"
            if report.local_only
            else ""
        )
    )
    for finding in report.findings[:50]:
        detail = f" — {finding.detail}" if finding.detail else ""
        console.print(f"[red]{finding.kind}[/] {finding.sha256} {', '.join(finding.rels)}{detail}")
    if len(report.findings) > 50:
        console.print(f"[dim]… and {len(report.findings) - 50} more[/]")
    if report.findings:
        console.print(
            "[red]The record names bytes the store does not hold.[/] Whoever has them: verify "
            "the sha256, `yidam vault put <file>`, then `yidam vault push --artifact <sha256>` "
            "(docs/artifact-vault.md)."
        )
    return not report.findings


@documents_app.command("pull")
def documents_pull_cmd(
    check: Annotated[
        bool,
        typer.Option("--check", help="Report what is uncached here; fetch nothing."),
    ] = False,
    collection: Annotated[
        str,
        typer.Option("--collection", help="Limit to one collection, e.g. 'documents/aedg'."),
    ] = "",
    paths_from: Annotated[
        str,
        typer.Option(
            "--paths-from",
            help="File of data/-relative paths (one per line) — the selective-pull set.",
        ),
    ] = "",
) -> None:
    """Fill the local vault cache from the store, reading the committed `vault.yaml` record.

    The step before ``watermark documents hydrate``. ``yidam vault pull`` does the same job but
    learns what to fetch from `.yidam/catalog/`, which only exists after ``watermark corpus-mirror``
    — on a fresh checkout it reports "Nothing to pull" (#2267). This reads the committed record, so
    it cannot. Every fetched object is hashed before it is placed. See docs/artifact-vault.md.
    """
    from watermark.documents.store import pull, store_from_settings, vault_location
    from watermark.documents.vault import collection_of, recorded_rels
    from watermark.site.objectstore import ObjectStoreUnconfiguredError

    settings = get_settings()
    data_dir = settings.data_dir
    rels = _selected_rels(data_dir, collection, paths_from, collection_of, recorded_rels)

    _quiet_http()
    location = vault_location(data_dir.parent)
    store = None  # --check never asks the store, so it needs no credentials
    if not check:
        try:
            store = store_from_settings(settings, location)
        except ObjectStoreUnconfiguredError as exc:
            console.print(f"[red]{exc}[/]")
            raise typer.Exit(2) from exc
    outcomes = pull(data_dir, store, location, rels=rels, settings=settings, check=check)

    failures = ("absent-from-store", "corrupt", "store-error", "unrecorded")
    counts: dict[str, int] = {}
    for outcome in outcomes:
        counts[outcome.action] = counts.get(outcome.action, 0) + 1
        if outcome.action in failures:
            detail = f" — {outcome.detail}" if outcome.detail else ""
            address = f"{outcome.sha256} " if outcome.sha256 else ""
            console.print(f"[red]{outcome.action}[/] {address}{', '.join(outcome.rels)}{detail}")
    summary = " · ".join(f"{n} {action}" for action, n in sorted(counts.items()))
    addressed = len(outcomes) - counts.get("unrecorded", 0)
    console.print(f"[green]pull[/] {addressed} address(es): {summary or 'nothing'}")
    if not check:
        console.print("[dim]next: watermark documents hydrate[/]")
    if any(counts.get(action) for action in failures):
        raise typer.Exit(1)


def _selected_rels(
    data_dir: Path,
    collection: str,
    paths_from: str,
    collection_of: Callable[[str], str],
    recorded_rels: Callable[[Path], list[str]],
) -> list[str] | None:
    """The ``--paths-from`` / ``--collection`` narrowing shared by ``hydrate`` and ``pull``."""
    if paths_from:
        return read_rel_list(paths_from)
    if collection:
        wanted = collection.strip("/")
        rels = [r for r in recorded_rels(data_dir) if collection_of(r) == wanted]
        if not rels:
            console.print(f"[red]No recorded artifact under[/] {wanted}")
            raise typer.Exit(2)
        return rels
    return None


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
    from watermark.documents.vault import collection_of, hydrate, recorded_rels

    settings = get_settings()
    data_dir = settings.data_dir
    rels = _selected_rels(data_dir, collection, paths_from, collection_of, recorded_rels)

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


@documents_app.command("redact")
def documents_redact_cmd(
    check: Annotated[
        bool,
        typer.Option("--check", help="Verify the committed redacted copies; write nothing."),
    ] = False,
) -> None:
    """Make (or verify) the redacted public copies declared in `data/site/redactions.yaml`."""
    from watermark.redacted_copies import MANIFEST_RELPATH, load_redactions, write_missing
    from watermark.redacted_copies import check as check_copies

    data_dir = get_settings().data_dir
    if check:
        findings = check_copies(data_dir)
        for finding in findings:
            console.print(f"[red]✗[/] {finding}", soft_wrap=True)
        if findings:
            raise typer.Exit(1)
        console.print("[green]every redacted copy matches its entry[/]")
        return
    made = write_missing(data_dir, load_redactions(data_dir / MANIFEST_RELPATH))
    for item, sha in made:
        console.print(f"{item.copy_rel}\n  copy_sha256: {sha}", soft_wrap=True)
    if made:
        console.print(
            f"Look at each redacted page, record copy_sha256 in {MANIFEST_RELPATH}, then run "
            "`watermark documents manifest`, push the bytes, and `watermark documents redact --check`."
        )
    else:
        console.print("no entry is waiting for a copy")


@documents_app.command("sos-manifest")
def documents_sos_manifest_cmd(
    check: Annotated[
        bool,
        typer.Option(
            "--check",
            help="Fail on an unresolved SOS line the manifest does not cite, or an inconsistent row.",
        ),
    ] = False,
) -> None:
    """Count the Ohio SOS pulls still owed (#1953), by status and by site."""
    from collections import Counter

    from watermark.documents.sos_manifest import MANIFEST_RELPATH, counts, load
    from watermark.documents.sos_manifest import check as check_manifest

    settings = get_settings()
    manifest = load(settings.data_dir)
    tally = counts(manifest)
    console.print(
        f"{len(manifest.entities)} row(s): "
        + " · ".join(f"{status} {n}" for status, n in tally.items())
    )
    owed = Counter(s for row in manifest.entities if row.status == "unsearched" for s in row.sites)
    for site, n in sorted(owed.items(), key=lambda kv: (-kv[1], kv[0])):
        console.print(f"  {site}: {n} unsearched")
    if not check:
        return
    findings = check_manifest(manifest, settings.data_dir, frozenset(SITES))
    for finding in findings:
        console.print(f"[red]✗[/] {finding}", soft_wrap=True)
    if findings:
        console.print(f"[red]{len(findings)} finding(s) against {MANIFEST_RELPATH}[/]")
        raise typer.Exit(1)
    console.print("[green]SOS pull manifest covers every unresolved SOS line[/]")


@documents_app.command("pii-screen")
def documents_pii_screen_cmd(
    check: Annotated[
        bool,
        typer.Option(
            "--check",
            help="Check inventory version coverage, including baseline entries; "
            "write nothing. Needs no source bytes.",
        ),
    ] = False,
    rel: Annotated[
        list[str] | None,
        typer.Option("--rel", help="Screen (or re-screen) only these documents-relative rels."),
    ] = None,
) -> None:
    """Record privacy screening results without changing the publication policy.

    Hydrate missing sources before screening. Use --rel for targeted reviews,
    including a first screen of an existing baseline inventory entry.
    """
    from datetime import date

    from watermark.documents import pii_screen as ps
    from watermark.documents.publication_review import exceptions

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
        # A check asks what is still unscreened; a screen re-reads exactly what was named.
        pending = sorted(wanted & set(pending)) if check else sorted(wanted)

    if check:
        console.print(
            f"{len(addresses)} document(s) catalogued · {len(pending)} missing or stale records"
        )
        if not pending:
            console.print("[green]Inventory current. Publication requires separate review.[/]")
            return
        for r in pending[:50]:
            console.print(f"[red]unscreened[/] {r}")
        if len(pending) > 50:
            console.print(f"[dim]… and {len(pending) - 50} more[/]")
        console.print(
            "\n[red]Missing or stale review records.[/] Hydrate them and run "
            "`watermark documents pii-screen`."
        )
        raise typer.Exit(1)

    today = date.today()
    updates: dict[str, dict[str, object]] = {}
    counts: dict[str, int] = {}
    for r in pending:
        if addresses[r] == ps.UNIDENTIFIED:
            console.print(f"[red]unidentified[/] {r} — its bytes cannot be read; left unreviewed")
            counts["unidentified"] = counts.get("unidentified", 0) + 1
            continue
        file_path = documents_dir / r
        if not file_path.is_file():
            console.print(f"[yellow]absent[/] {r} — hydrate it first; left unscreened")
            counts["absent"] = counts.get("absent", 0) + 1
            continue
        outcome = ps.screen_file(file_path, documents_dir=documents_dir)
        sha = ps.sha256_of(file_path)
        if sha != addresses[r]:
            console.print(f"[red]address-mismatch[/] {r} — bytes on disk disagree with the record")
            counts["mismatch"] = counts.get("mismatch", 0) + 1
            continue
        updates[r] = ps.entry_dict(sha, outcome, today=today)
        reasons = exceptions(updates[r])
        category = "informational" if outcome.findings and not reasons else outcome.result
        counts[category] = counts.get(category, 0) + 1
        if reasons:
            console.print(f"[yellow]review[/] {r} — {', '.join(reasons)}")

    merged = ps.merge_entries(raw, updates, keep=addresses)
    ps.write_ledger(
        path,
        {
            "policy": "review-only",
            "tool_version": ps.TOOL_VERSION,
            "documents": merged,
        },
    )
    summary = " · ".join(f"{n} {k}" for k, n in sorted(counts.items())) or "nothing to screen"
    console.print(f"[green]PII ledger written[/] ({len(merged)} entries): {summary}")


@documents_app.command("review-exceptions")
def review_exceptions_cmd(
    base: Annotated[str, typer.Option(help="Git revision before this batch.")],
    details: Annotated[
        bool,
        typer.Option(
            "--details", help="Private terminal only. Show affected paths and evidence digests."
        ),
    ] = False,
) -> None:
    """Report only publication exceptions introduced since the base revision."""
    from collections import Counter
    from subprocess import CalledProcessError

    from watermark.documents import pii_screen as ps
    from watermark.documents.publication_review import check, review_id

    data = get_settings().data_dir
    try:
        issues = check(data, base)
    except (CalledProcessError, OSError, ValueError, KeyError, TypeError, AttributeError):
        console.print(
            "[red]Could not verify publication inputs. Check the base commit and manifests.[/]"
        )
        raise typer.Exit(1) from None
    if not issues:
        console.print("No new publication exceptions. Existing restrictions still apply.")
        return
    counts = Counter(reason for reasons in issues.values() for reason in reasons)
    console.print(
        f"[red]{len(issues)} publication exception(s)[/] · "
        + ", ".join(f"{kind} {n}" for kind, n in sorted(counts.items()))
    )
    if details:
        rows = ps.load_raw(ps.ledger_path(data))["documents"]
        for rel, reasons in sorted(issues.items()):
            digest = review_id(rows[rel]) if rel in rows else "derived text"
            console.print(f"{rel} · {', '.join(reasons)} · {digest}", markup=False)
    else:
        console.print(
            "Run documents review-exceptions with the same --base and --details privately."
        )
    raise typer.Exit(1)
