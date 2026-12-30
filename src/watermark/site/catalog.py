"""Build the published ``catalog`` feed (epic #631 Phase 3 / #659).

Projects the data catalog (:mod:`watermark.catalog`) into the content bundle: each
:class:`watermark.catalog.CatalogEntry` becomes a :class:`watermark.site.feeds.CatalogItem`, joined to
the reconcile observed snapshot (``data/catalog/_observed.yaml``) where one is committed. This
is what lets the Astro ``/about/data`` page read the catalog at build time — the data tier's
view of *what datasets exist, where each came from, its license/access tier, and whether it's
fresh*, the legible successor to the manual corpus-completeness audit.

The observation a site publishes is **its own** (#2066). A ``slug-scoped`` dataset has a
different file per site, and the snapshot's entry-level record is the network-wide aggregate of
all of them; copying that into every bundle made each site assert its siblings' bytes as its own,
including ``exists: true`` for sites holding no such file. The reference build alone additionally
carries the network membership figure, for the network-global ``/about/catalog`` page.

Each row also carries ``last_changed`` (#2420): the date the site's own copy last changed in the
repository, read from git. It is the one date about a site's copy that nobody typed. The declared
``last_refreshed`` is one hand-entered date for the whole network, and no committed dataset
states its own ``meta.asof``, so before this a site could show no date of its own for any source.
It is a floor and not a check date: a pull that returned identical bytes leaves no commit, so a
source may have been looked at since.
"""

from __future__ import annotations

from collections.abc import Mapping

from watermark.catalog import CatalogEntry, ProducerKind, load_entries
from watermark.catalog.floor import load_checks
from watermark.catalog.reconcile import ObservedEntry, _members, load_observed
from watermark.catalog.resolve import site_members
from watermark.catalog.sites import owner_matches, site_title
from watermark.config import Settings, get_settings
from watermark.site.feeds import (
    CatalogItem,
    CatalogNetworkObserved,
    CatalogObserved,
    CatalogStorageFile,
    Citation,
    SourceKind,
)
from watermark.sites import SITES, is_reference_site

# Producer kind → the bundle's shared provenance vocabulary (mirrors catalog_backfill).
_SOURCE_KIND: dict[ProducerKind, SourceKind] = {
    "connector": "connector",
    "extracted": "document",
    "derived": "derived",
    "vendored": "reference",
    "manual": "reference",
}


def _collection(entry: CatalogEntry) -> str:
    """The dataset's collection — the first dir under its scope, ``{site}`` dropped."""
    if not entry.storage:
        return entry.scope
    parts = [p for p in entry.storage[0].relpath.split("/")[1:-1] if p != "{site}"]
    return parts[0] if parts else entry.scope


def _in_site_scope(entry: CatalogEntry, slug: str) -> bool:
    """Whether a catalog entry belongs in ``slug``'s per-site bundle (#762/#778).

    A sibling site's bundle is strictly its own: a row is included iff its owner matches the site
    (:func:`watermark.catalog.sites.owner_matches` — ``site:``/``basin:``/``state:`` against the site's
    slug/basin/state, plus the shared/template kinds). The reference build (Lima, the network host
    the root ``/about/data`` page reads) keeps the whole catalog, byte-identical.
    """
    return is_reference_site(slug) or owner_matches(entry.site_scope, slug)


def _has_site_axis(entry: CatalogEntry) -> bool:
    """Whether this entry's observation is per-site rather than one record for everyone (#2066).

    A ``slug-scoped`` entry resolves a ``{site}`` template, so its file differs per site. The
    condition is structural — ``site_scope`` plus declared storage — and not "does the snapshot
    happen to carry site records", so an entry no site has a copy of still resolves to
    ``exists: false`` per site instead of silently falling back to the aggregate. A slug-scoped
    entry with NO storage is a virtual DAG node: nothing on disk, so its record is already the
    right answer for every site.
    """
    return entry.site_scope == "slug-scoped" and bool(entry.storage)


def _observed_for_site(
    entry: CatalogEntry, obs: ObservedEntry | None, slug: str
) -> CatalogObserved | None:
    """The observation this site publishes — its own record, never a sibling's.

    Absence is the point: a slug with no copy of a slug-scoped dataset is left out of the
    snapshot's ``sites`` map, and resolves here to a zeroed ``exists: false``. It used to inherit
    the network aggregate and assert an artifact the site does not have (#2066).
    """
    if obs is None:
        return None
    if not _has_site_axis(entry):
        return CatalogObserved(
            exists=obs.exists,
            sha256=obs.sha256,
            size_bytes=obs.size_bytes,
            lfs_materialized=obs.lfs_materialized,
            file_count=obs.file_count,
            stale=obs.stale,
            asof=obs.asof,
            standing=obs.standing,
        )
    record = obs.sites.get(slug)
    if record is None:
        return CatalogObserved(exists=False, sha256=None, size_bytes=0, file_count=0)
    return CatalogObserved(
        exists=record.exists,
        sha256=record.sha256,
        size_bytes=record.size_bytes,
        lfs_materialized=record.lfs_materialized,
        file_count=record.file_count,
        stale=record.stale,
        asof=record.asof,
        standing=record.standing,
    )


def _observed_network(
    entry: CatalogEntry, obs: ObservedEntry | None, slug: str
) -> CatalogNetworkObserved | None:
    """The network membership figure — reference build only, slug-scoped only (#2066).

    ``/about/catalog`` is network-global but reads the reference build's bundle, so without this
    a per-site dataset would render there as whatever Lima happens to hold: ``parcel-assemblage``
    would read "missing" on a page about the whole data tree, for a dataset eleven sites have.
    A sibling's bundle carries only its own slice and has no business asserting a network figure.
    """
    if obs is None or not _has_site_axis(entry) or not is_reference_site(slug):
        return None
    return CatalogNetworkObserved(
        sites_present=sum(1 for r in obs.sites.values() if r.exists),
        sites_total=len(SITES),
    )


def _site_paths(entry: CatalogEntry, slug: str, settings: Settings) -> list[str]:
    """Repo-relative paths of the files this site's copy of ``entry`` is made of, on disk.

    The site's own files for a per-site dataset, and the shared files otherwise: the same split
    :func:`_observed_for_site` makes, so the date and the observation describe the same bytes.
    Vaulted source bytes are left out on purpose. They are not in git, so git has no date for
    them, and their collection manifest records when they were received.
    """
    if _has_site_axis(entry):
        found, _ = site_members(entry, slug, settings)
    else:
        found, _ = _members(entry, settings, {})
    repo_root = settings.data_dir.parent.resolve()
    out: list[str] = []
    for _, path in found:
        try:
            out.append(path.resolve().relative_to(repo_root).as_posix())
        except ValueError:  # a data dir outside the repository: nothing git could date
            continue
    return out


def _last_changed(paths: list[str], dates: Mapping[str, str]) -> str | None:
    """The newest commit date over ``paths`` as ``YYYY-MM-DD``, or ``None`` when git has none.

    ``None`` is the answer for an uncommitted file and for every file on a shallow clone. It is
    never replaced with today, the export time or the declared ``last_refreshed``.
    """
    known = [dates[p] for p in paths if p in dates]
    return max(known)[:10] if known else None


def export_catalog(
    settings: Settings | None = None, *, git_dates: Mapping[str, str] | None = None
) -> list[CatalogItem]:
    """Project every catalog entry to a :class:`CatalogItem`, joined to the observed snapshot.

    Per-site (#762): a sibling site's bundle carries only the entries in its own scope; the
    reference build (Lima, the network host the root ``/about/data`` page reads) keeps the whole
    inventory. See :func:`_in_site_scope`.

    ``git_dates`` (``{repo-relative path: commit date}``) is injectable so a test needs no
    repository. Omitted, it is read from git in one walk, which refuses a shallow clone.
    """
    settings = settings or get_settings()
    snapshot = load_observed(settings=settings)
    checks = load_checks(settings.catalog_dir / "_checks.json").get(settings.site, {})
    entries = [e for e in load_entries(settings=settings) if _in_site_scope(e, settings.site)]
    paths = {e.id: _site_paths(e, settings.site, settings) for e in entries}
    if git_dates is None:
        from watermark.site.corpus_index import _git_commit_dates

        wanted = sorted({p for members in paths.values() for p in members})
        git_dates = _git_commit_dates(wanted, settings.data_dir.parent)
    items: list[CatalogItem] = []
    for entry in entries:
        obs = snapshot.entries.get(entry.id) if snapshot else None
        checked = checks.get(entry.id) if paths[entry.id] else None
        items.append(
            CatalogItem(
                id=entry.id,
                # Slug-scoped titles are materialized for the active site (#1250) so a sibling
                # bundle names its own county, not Lima's; fixed titles pass through unchanged.
                title=site_title(entry, settings.site),
                scope=entry.scope,
                collection=_collection(entry),
                status=entry.status,
                producer_kind=entry.producer.kind,
                command=entry.producer.command,
                connector_ref=entry.producer.connector_ref,
                source=entry.producer.source,
                external_url=entry.producer.external_url,
                license=entry.license,
                access_tier=entry.access_tier,
                site_scope=entry.site_scope,
                own=owner_matches(entry.site_scope, settings.site),
                cadence=entry.refresh.cadence,
                ttl_days=entry.refresh.ttl_days,
                last_refreshed=entry.refresh.last_refreshed,
                last_checked=checked.isoformat() if checked else None,
                last_changed=_last_changed(paths[entry.id], git_dates),
                tags=list(entry.tags),
                storage=[
                    CatalogStorageFile(relpath=s.relpath, media_type=s.media_type, lfs=s.lfs)
                    for s in entry.storage
                ],
                observed=_observed_for_site(entry, obs, settings.site),
                observed_network=_observed_network(entry, obs, settings.site),
                citation=Citation(
                    source=entry.producer.source,
                    source_kind=_SOURCE_KIND[entry.producer.kind],
                    note=f"watermark {entry.producer.command}" if entry.producer.command else None,
                ),
            )
        )
    return sorted(items, key=lambda i: (i.scope, i.id))
