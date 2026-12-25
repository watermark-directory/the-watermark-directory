from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING

import typer

from watermark.cli._base import (
    Settings,
    console,
    get_settings,
    objectstore_app,
    read_rel_list,
)

if TYPE_CHECKING:
    from watermark.site.objectstore import SyncItem


def _fetch_from_vault(settings: Settings, items: list[SyncItem]) -> None:
    """Pull and hydrate the source bytes of *items*; anything still missing stays ``absent``.

    The verified path the rest of the corpus uses: every fetched byte is hashed against the
    committed record before it is placed, and an existing file is never overwritten.
    """
    from watermark.config import repo_vault_root
    from watermark.documents.store import pull, vault_location
    from watermark.documents.store import store_from_settings as vault_store
    from watermark.documents.vault import hydrate

    prefix = settings.documents_dir.relative_to(settings.data_dir).as_posix()
    rels = [f"{prefix}/{it.rel}" for it in items]
    location = vault_location(repo_vault_root())
    problems = [
        (rel, o.action, o.detail)
        for o in pull(
            settings.data_dir,
            vault_store(settings, location),
            location,
            rels=rels,
            settings=settings,
        )
        if o.action not in ("cached", "fetched")
        for rel in o.rels
    ]
    failed = {rel for rel, _, _ in problems}
    problems += [
        (o.rel, o.action, o.detail)
        for o in hydrate(
            settings.data_dir, rels=[x for x in rels if x not in failed], settings=settings
        )
        if o.action not in ("linked", "copied", "present")
    ]
    for rel, action, detail in problems:
        console.print(f"  [red]{action}[/] {rel}" + (f" — {detail}" if detail else ""))


@objectstore_app.command("sync")
def objectstore_sync_cmd(
    target: str = typer.Option(
        "local", "--target", help="'local' (dev bucket) or 'remote' (prod bucket)."
    ),
    collection: str = typer.Option(
        "", "--collection", help="Limit to one data/documents/<slug> (default: full corpus)."
    ),
    published: bool = typer.Option(
        False,
        "--published",
        help="Only documents cleared for the public site (what a deploy needs).",
    ),
    paths_from: str = typer.Option(
        "",
        "--paths-from",
        help="File of data/-relative paths (one per line) to upload, e.g. documents/oepa/x.pdf. "
        "Exits 1 if any of them does not reach the bucket.",
    ),
    dry_run: bool = typer.Option(False, "--dry-run", help="List planned uploads; upload nothing."),
) -> None:
    """Upload data/documents/** into R2 — incremental, vault-aware (epic #274 / #279).

    Skips objects already current (size + ETag). A document that needs uploading and is not in this
    tree is fetched from the artifact vault first; an unresolved Git-LFS pointer is reported and
    never uploaded. The unredacted source of a redacted copy (data/site/redactions.yaml) is never
    uploaded. Stamps each object's media_type/render_class so /api/doc serves the right type. Exits
    1 if an upload fails or the vault does not supply a document. Credentials come from
    WATERMARK_DOCUMENTS_OBJECT_STORE_* (never committed). See docs/object-store.md.
    """
    from watermark.cli.documents import _quiet_http
    from watermark.site.objectstore import (
        ObjectStore,
        ObjectStoreUnconfiguredError,
        RemoteHead,
        UnknownDocumentError,
        bytes_are_here,
        corpus_items,
        plan_sync,
        publish_policy,
        run_sync,
        store_from_settings,
    )

    _quiet_http()
    if target not in ("local", "remote"):
        console.print("[red]--target must be 'local' or 'remote'.[/]")
        raise typer.Exit(2)

    # A named document must never be dropped by another filter, so a list stands alone.
    if paths_from and (collection or published):
        console.print("[red]--paths-from cannot be combined with --collection or --published.[/]")
        raise typer.Exit(2)

    rels: list[str] | None = None
    if paths_from:
        try:
            listed = read_rel_list(paths_from)
        except OSError as exc:
            console.print(f"[red]Cannot read --paths-from:[/] {exc}")
            raise typer.Exit(2) from None
        if not listed:  # an empty list must never widen into "everything"
            console.print(f"[red]No paths in[/] {paths_from}")
            raise typer.Exit(2)
        # One accepted form, the one `documents pull` and `hydrate` read, so one list serves all
        # three. The prefix is not optional: the vault also records files under `data/reference/`.
        outside = [r for r in listed if not r.startswith("documents/")]
        if outside:
            console.print("[red]Not a documents/… path — nothing uploaded:[/]")
            for rel in outside:
                console.print(f"    {rel}", markup=False)
            raise typer.Exit(2)
        rels = [r.removeprefix("documents/") for r in listed]

    settings = get_settings()
    try:
        items = corpus_items(settings.documents_dir, collection=collection or None, rels=rels)
    except UnknownDocumentError as exc:
        console.print("[red]Not in the documents catalog — nothing uploaded:[/]")
        for rel in exc.rels:
            console.print(f"    documents/{rel}", markup=False)
        raise typer.Exit(2) from None
    if not items:
        scope = f" under collection '{collection}'" if collection else ""
        console.print(f"[yellow]No documents found{scope}.[/]")
        raise typer.Exit(0)

    policy = publish_policy(settings)
    # Never uploaded, to either bucket: a preview deployment serves whatever its bucket holds
    # without consulting the publish gate, so the only safe place for these is not in one.
    redacted = {r.source for r in policy.redactions}
    held_back = [it.rel for it in items if it.rel in redacted]
    items = [
        it
        for it in items
        if it.rel not in redacted and (not published or policy.is_published(it.rel))
    ]

    class _EmptyStore:
        """Stand-in for an offline dry-run: treats the bucket as empty (head → None)."""

        def head(self, key: str) -> RemoteHead | None:
            return None

        def put(
            self, key: str, body: bytes, *, content_type: str, metadata: dict[str, str]
        ) -> None:
            raise NotImplementedError  # never reached in dry-run

    store: ObjectStore
    try:
        store = store_from_settings(settings, target=target)
    except ObjectStoreUnconfiguredError as exc:
        if not dry_run:
            console.print(f"[red]{exc}[/]")
            raise typer.Exit(1) from None
        console.print(
            f"[yellow]Object store not configured — dry-run assumes an empty bucket.[/]\n[dim]{exc}[/]"
        )
        store = _EmptyStore()

    def _human(n: int) -> str:
        size = float(n)
        for unit in ("B", "KB", "MB", "GB"):
            if size < 1024 or unit == "GB":
                return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} GB"

    if not dry_run:
        # Only the files not on disk are asked about here; `run_sync` plans the whole set below.
        absent = plan_sync([it for it in items if not it.path.is_file()], store).absent
        if absent:
            console.print(f"Fetching {len(absent)} file(s) from the vault that are not on disk …")
            _fetch_from_vault(settings, absent)
            # `available` was read before the fetch: ask the tree again, or what just arrived would
            # be taken for a pointer and skipped.
            items = [replace(it, available=bytes_are_here(it.path)) for it in items]

    plan, result = run_sync(
        items,
        store,
        dry_run=dry_run,
        on_upload=lambda it: console.print(f"  [green]↑[/] {it.rel} [dim]({_human(it.size)})[/]"),
    )

    if dry_run:
        for it in plan.upload:
            console.print(f"  [dim]would upload[/] {it.rel} [dim]({_human(it.size)})[/]")
        for it in plan.absent:
            console.print(
                f"  [dim]would fetch from the vault, then upload[/] {it.rel} "
                f"[dim]({_human(it.size)})[/]"
            )
    if plan.lfs_skipped:
        console.print(
            f"[yellow]⚠ {len(plan.lfs_skipped)} unresolved Git-LFS pointer(s), not uploaded — "
            "`watermark documents pull`, then `watermark documents hydrate`, brings the bytes here.[/]"
        )
        # Every one of a named set; a sample of a whole-corpus run.
        shown = plan.lfs_skipped if rels is not None else plan.lfs_skipped[:10]
        for it in shown:
            console.print(f"    {it.rel}", style="dim", markup=False)
        if len(plan.lfs_skipped) > len(shown):
            console.print(f"    [dim]… {len(plan.lfs_skipped) - len(shown)} more[/]")

    for rel in held_back:
        console.print(f"[dim]held back[/] {rel} [dim](a redacted copy is published instead)[/]")

    verb = "Would upload" if dry_run else "Uploaded"
    n = len(plan.upload) + len(plan.absent) if dry_run else result.uploaded
    nbytes = (
        plan.upload_bytes + sum(it.size for it in plan.absent) if dry_run else result.uploaded_bytes
    )
    console.print(
        f"\n[bold]{verb}:[/] {n} file(s), {_human(nbytes)} · "
        f"unchanged {len(plan.unchanged)} · lfs-skipped {len(plan.lfs_skipped)} · "
        f"not here {len(plan.absent)} → {target} bucket"
    )
    not_uploaded = [(it.rel, why) for it, why in result.failed]
    if not dry_run:
        not_uploaded += [
            (it.rel, "not on disk, and the vault did not supply it") for it in plan.absent
        ]
    if not_uploaded:
        console.print(f"\n[red]✗ {len(not_uploaded)} file(s) did not upload:[/]")
        for rel, why in not_uploaded:
            console.print(f"  {rel} — {why}", markup=False)
        console.print("[dim]Run the same command again to retry; what uploaded is skipped.[/]")
    # Asked for by name and not sent: a failure, where a whole-corpus run only reports it.
    if not_uploaded or (rels is not None and (plan.lfs_skipped or held_back)):
        raise typer.Exit(1)


@objectstore_app.command("preflight")
def objectstore_preflight_cmd(
    gate: str = typer.Option(
        "web/dist/published-documents.json",
        "--gate",
        help="The built site's published-documents.json: the list the deploy would admit.",
    ),
    limit: int = typer.Option(50, "--limit", min=0, help="How many findings to print."),
    concurrency: int = typer.Option(8, "--concurrency", help="Parallel HEAD requests."),
) -> None:
    """Refuse a deploy that would offer documents the production bucket does not hold.

    Reads the list out of the build about to ship and asks the bucket for each one. Exits 1 when an
    object is missing, is a different size than the committed record, or could not be asked about.
    Needs WATERMARK_DOCUMENTS_OBJECT_STORE_* (a read-only token is enough). `objectstore audit` is
    the same question asked of production after the fact. See docs/object-store.md.
    """
    from watermark.cli.documents import _quiet_http
    from watermark.site.doc_serving import GateUnavailableError, read_gate, unuploaded
    from watermark.site.objectstore import (
        ObjectStoreUnconfiguredError,
        corpus_items,
        store_from_settings,
    )

    _quiet_http()
    settings = get_settings()
    try:
        rels = read_gate(Path(gate))
        store = store_from_settings(settings, target="remote")
    except (GateUnavailableError, ObjectStoreUnconfiguredError) as exc:
        console.print(f"[red]Uploads could not be checked, so this is not a pass:[/] {exc}")
        raise typer.Exit(1) from None

    # Every recorded size, whether or not the bytes are here: a deploy runner holds none of them.
    sizes = {it.rel: it.size for it in corpus_items(settings.documents_dir)}
    found = unuploaded(sorted(rels), sizes, store.head, concurrency=concurrency)
    if not found:
        console.print(f"[green]✓ the bucket holds all {len(rels)} documents this build offers.[/]")
        return
    console.print(f"[red]✗ {len(found)} of {len(rels)} documents this build offers:[/]")
    for f in found[:limit]:
        console.print(f"  [dim]{f.kind}[/] {f.rel} — {f.detail}")
    if len(found) > limit:
        console.print(f"  [dim]… {len(found) - limit} more[/]")
    console.print(
        "\nUpload them from a workstation, then deploy again: "
        "`watermark objectstore sync --target remote --published`"
    )
    raise typer.Exit(1)


@objectstore_app.command("audit")
def objectstore_audit_cmd(
    base_url: str = typer.Option(
        "", "--base", help="Origin to probe (default: WATERMARK_PUBLIC_SITE_BASE_URL)."
    ),
    via: str = typer.Option(
        "api",
        "--via",
        help="'api' (probe /api/doc), 'store' (also HEAD the bucket — needs credentials).",
    ),
    limit: int = typer.Option(
        20, "--limit", min=0, help="How many findings of each kind to print."
    ),
    concurrency: int = typer.Option(8, "--concurrency", help="Parallel HEAD requests."),
) -> None:
    """Check that production serves every document the site publishes (#2149).

    Compares three sets — what this commit's bundles offer, what the deployed allowlist admits,
    what /api/doc actually returns — and names which one broke. Exits 1 when production offers a
    download it cannot serve, or (with --via store) when an offered object is not in the bucket.
    Deploy lag is REPORTED, never failed. See docs/object-store.md.
    """
    from watermark.site.doc_serving import (
        GateUnavailableError,
        OfferedSetUnavailableError,
        audit,
    )
    from watermark.site.objectstore import (
        ObjectStoreUnconfiguredError,
        store_from_settings,
    )

    if via not in ("api", "store"):
        console.print("[red]--via must be 'api' or 'store'.[/]")
        raise typer.Exit(2)

    settings = get_settings()
    base = (base_url or settings.public_site_base_url).rstrip("/")

    store_head = None
    if via == "store":
        try:
            store_head = store_from_settings(settings, target="remote").head
        except ObjectStoreUnconfiguredError as exc:
            console.print(f"[red]{exc}[/]")
            raise typer.Exit(1) from None

    try:
        result = audit(base_url=base, store_head=store_head, concurrency=concurrency)
    except GateUnavailableError as exc:
        console.print(f"[red]Publish gate unreadable — nothing could be compared:[/] {exc}")
        raise typer.Exit(1) from None
    except OfferedSetUnavailableError as exc:
        console.print(f"[red]Offered set unknown — nothing could be compared:[/] {exc}")
        raise typer.Exit(1) from None

    console.print(
        f"[bold]{base}[/] · offered {result.offered} · gate admits {result.gate_size} · "
        f"served {result.served}"
    )
    for label, items, colour in (
        ("unserved (production offers it and 404s)", result.unserved, "red"),
        ("absent from the store (no deploy fixes this)", result.store_absent, "red"),
        ("not yet in the deployed gate (deploy lag)", result.ungated, "yellow"),
    ):
        if not items:
            continue
        console.print(f"\n[{colour}]{len(items)} {label}:[/]")
        for f in items[:limit]:
            console.print(f"  [dim]{f.rel}[/] — {f.detail}")
        if len(items) > limit:
            console.print(f"  [dim]… {len(items) - limit} more[/]")

    if result.gate_only:
        console.print(
            f"\n[dim]{len(result.gate_only)} rel(s) the gate admits that this commit does not "
            "publish — the deploy is ahead of this checkout, or a clearance was reverted.[/]"
        )

    if result.ok:
        console.print("\n[green]✓ every document production offers, production serves.[/]")
        return
    console.print(
        "\n[red]✗ production cannot serve what it offers.[/] "
        "Absent objects → `watermark objectstore sync --target remote --published`; "
        "gate-admitted 404s → check the bucket and DOCS_ENABLED."
    )
    raise typer.Exit(1)
