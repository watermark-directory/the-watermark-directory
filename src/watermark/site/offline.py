"""The offline per-site bundles: the generated ``web/sites/<slug>/`` tree the web gate reads.

``web/sites/<slug>/`` holds a lean ``watermark export`` for every registered site — the input the
Astro build, the vitest suite and the ``dist/`` guards read when ``WATERMARK_BUNDLE_DIR=sites``,
so none of them shells out to Python per site. It is **generated and git-ignored**:
``watermark export --offline --all`` rebuilds the whole network from the commit in seconds.

**Why it is not committed.** It used to be, from when one Lima export took ~50 s and the fleet
~13 min. A committed copy of a build artifact is recomputed by nothing, so it went stale silently
(three times inside epic #1265 alone), and keeping it honest cost a byte-for-byte drift gate on
every data PR, a weekly re-export bot, an exemption for the one field a merge rewrites
(``corpus-index.updated``, a git date no pre-merge export can know) and a re-export in three of
every four commits. Once the exporter read YAML through libyaml the whole network exported in
under 20 s, and a tree that is rebuilt cannot drift. Nothing here was ever a record: production
has always deployed from a fresh export (``pages.yml``), never from this tree.

**The lean shape.** An offline bundle is a raw export minus two things: the embedding vectors
(``skip_embeddings`` — both embedding feeds are still emitted, empty, so the feed set is the one
production has and no ~80 MB model is downloaded) and ``schemas/`` (the site-agnostic contract
lives once at ``data/site/bundle/schemas/`` and the frontend never reads a per-site copy).
Everything else — the ``passages`` index included — is exactly what a deploy of this commit
would publish, for every site.
"""

from __future__ import annotations

import json
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

from watermark.config import Settings, get_settings, repo_offline_bundles_dir
from watermark.logging import get_logger

log = get_logger(__name__)


@dataclass(frozen=True)
class OfflineBundleReport:
    """What :func:`write_offline_bundle` installed."""

    slug: str
    out_dir: Path
    feed_count: int
    row_total: int


def offline_bundle_dir(slug: str, *, root: Path | None = None) -> Path:
    """The offline bundle directory for ``slug`` (``web/sites/<slug>/``)."""
    return (root or repo_offline_bundles_dir()) / slug


def site_settings(slug: str, base: Settings | None = None) -> Settings:
    """A ``Settings`` for ``slug``, built fresh so the per-site profile knobs are re-filled.

    Constructed rather than ``model_copy``'d on purpose: ``PROFILE_SETTINGS_FIELDS`` are filled
    by a model validator from the active profile, so copying an existing instance with a new
    ``site`` would carry the *previous* site's gage ids, FIPS and GIS URLs into the new one.
    """
    base = base or get_settings()
    return Settings(site=slug, data_dir=base.data_dir)


def _apply_lean_trim(bundle: Path) -> None:
    """Turn a raw export in ``bundle`` into the offline shape, in place."""
    shutil.rmtree(bundle / "schemas", ignore_errors=True)


def write_offline_bundle(
    slug: str,
    *,
    settings: Settings | None = None,
    root: Path | None = None,
) -> OfflineBundleReport:
    """Rebuild ``web/sites/<slug>/`` from the corpus, in the lean offline shape.

    The export lands in a temp dir and is normalized there; the tree is only replaced once that
    has succeeded. A failed export therefore leaves the previous bundle in place rather than a
    half-written one, and the replace (rather than an overlay) is what retires a feed the
    exporter no longer produces instead of leaving it behind for a test to read.

    Passing ``out_dir`` to the exporter is also what keeps a sweep from clobbering the repo's
    shared ``.yidam/`` mirror and from rendering the ``exports/`` graph artifacts: both are gated
    to the default bundle location.
    """
    from watermark.site.export import export_bundle

    target = offline_bundle_dir(slug, root=root)
    with tempfile.TemporaryDirectory(prefix=f"offline-bundle-{slug}-") as td:
        staged = Path(td) / slug
        export_bundle(site_settings(slug, settings), out_dir=staged, skip_embeddings=True)
        _apply_lean_trim(staged)
        manifest = json.loads((staged / "manifest.json").read_text(encoding="utf-8"))
        shutil.rmtree(target, ignore_errors=True)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(staged, target)

    log.info(
        "bundle.offline_written",
        site=slug,
        feeds=manifest["feed_count"],
        rows=manifest["row_total"],
    )
    return OfflineBundleReport(
        slug=slug,
        out_dir=target,
        feed_count=manifest["feed_count"],
        row_total=manifest["row_total"],
    )
