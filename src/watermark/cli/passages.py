"""``watermark passages`` — regenerate the committed passage-excerpt artifact (#1589).

Extracts one page-cited passage per text-bearing page of every *published* source PDF into
``data/site/passages.ndjson`` — the LFS-independent index the ``search_passages`` MCP tool reads.
The source PDFs are Git-LFS-tracked and the frontend build checks out without LFS, so extraction
runs here (needs ``git lfs pull``) and the export reads the committed artifact rather than
re-extracting at build time. Regenerate whenever the publish allowlist or the source PDFs change.

**This command needs the tesseract binary too** (#1966). A page whose text layer is broken — a
source PDF whose ``ToUnicode`` CMap decodes to raw glyph indices — is re-read by OCR. Without
tesseract those pages degrade to ``pdf_text_damaged``, so a regen on a machine without it would
quietly turn 49 repaired rows back into damaged ones; the command says so rather than exiting
quietly.
"""

from __future__ import annotations

import typer

from watermark.cli._base import app, console, get_settings


@app.command("passages")
def passages_cmd(
    check: bool = typer.Option(
        False,
        "--check",
        help="Report whether the committed index still covers the published corpus; extract nothing.",
    ),
) -> None:
    """Extract published-PDF page passages → ``data/site/passages.ndjson`` (run ``git lfs pull`` first)."""
    from watermark.site.passages import (
        check_index_freshness,
        extract_published_passages,
        write_committed_passages,
    )

    settings = get_settings()

    if check:
        # Opens no PDF and needs no LFS — it compares the published SET, not coverage (#2025).
        findings = check_index_freshness(settings)
        if not findings:
            console.print("[green]Passage index current[/] — covers the published corpus.")
            return
        for finding in findings:
            console.print(f"  [dim]{finding.kind:<20}[/] {finding.subject} — {finding.detail}")
        console.print(
            f"\n[red]{len(findings)} finding(s)[/] — rebuild with `git lfs pull && watermark passages`"
        )
        raise typer.Exit(1)

    extraction = extract_published_passages(settings)
    passages = extraction.items
    path = write_committed_passages(extraction, settings)
    console.print(
        f"wrote {len(passages)} passages over {len(extraction.published_pdfs)} published PDF(s) "
        f"→ {path.relative_to(settings.data_dir.parent)}"
    )
    ocr = [p for p in passages if p.method == "ocr"]
    damaged = [p for p in passages if p.method == "pdf_text_damaged"]
    if ocr:
        console.print(f"  {len(ocr)} page(s) re-read by OCR (broken text layer, #1966)")
    if damaged and not ocr:
        console.print(
            f"[red]{len(damaged)} page(s) have a broken text layer and NONE was re-read — tesseract "
            "did not run (`brew install tesseract`). This artifact is a REGRESSION against the "
            "committed one; do not commit it.[/]"
        )
    elif damaged:
        console.print(
            f"  [yellow]{len(damaged)} page(s) could not be re-read (the page renders blank) — "
            "kept as a locator, marked `pdf_text_damaged`, not quotable:[/]"
        )
    for p in damaged[:5]:
        console.print(f"    {p.id}")
    if not passages:
        console.print(
            "[yellow]0 passages — the published PDFs are unresolved Git-LFS pointers; "
            "run `git lfs pull` and re-run.[/]"
        )


@app.command("passages-index")
def passages_index_cmd(
    out: str = typer.Option(
        "data/cache/passages-index",
        "--out",
        help="Directory for passages.sql and passage-vectors.ndjson.",
    ),
    no_vectors: bool = typer.Option(
        False, "--no-vectors", help="Write only the D1 SQL; skip encoding the Vectorize vectors."
    ),
) -> None:
    """Write the D1 + Vectorize load files for `search_passages` (publish-by-default, 2026-12-17).

    The full passage index no longer fits a Worker isolate, so production ranks it in D1 FTS5 and
    Vectorize. Apply the output with
    `wrangler d1 execute watermark-passages --remote --file <out>/passages.sql` and
    `node web/scripts/sync-vectorize.mjs watermark-passages <out>/passage-vectors.ndjson`
    (the deploy workflow does both).
    """
    from pathlib import Path

    from watermark.site.passages_index import write_index

    settings = get_settings()
    sql_path, vec_path, n = write_index(settings, Path(out), vectors=not no_vectors)
    size = sql_path.stat().st_size / 1_048_576
    console.print(f"[green]wrote[/] {n} passages → {sql_path} ({size:.1f} MiB)")
    if vec_path is not None:
        console.print(f"[green]wrote[/] {n} vectors → {vec_path}")
