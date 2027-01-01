"""Tests for the published ``catalog`` feed (epic #631 Phase 3 / #659)."""

from __future__ import annotations

import json
import textwrap
from pathlib import Path
from typing import Any

from watermark.catalog.reconcile import reconcile, write_observed
from watermark.config import Settings
from watermark.site.catalog import _collection, export_catalog
from watermark.site.feeds import CatalogItem


def _settings(tmp_path: Path) -> Settings:
    (tmp_path / "data").mkdir()
    return Settings(data_dir=tmp_path / "data")


def _entry(settings: Settings, name: str, scope: str, body: str) -> None:
    path = settings.catalog_dir / scope / f"{name}.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(body), encoding="utf-8")


# --- collection derivation -----------------------------------------------------------------
def test_collection_drops_site_template(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    _entry(
        settings,
        "eia-consumer-energy",
        "reference",
        """\
        id: eia-consumer-energy
        title: T
        scope: reference
        site_scope: slug-scoped
        producer:
          kind: connector
          source: x
        refresh:
          cadence: static
        storage:
        - relpath: reference/eia/{site}/consumer-energy.yaml
          media_type: application/x-yaml
        """,
    )
    items = {i.id: i for i in export_catalog(settings)}
    assert items["eia-consumer-energy"].collection == "eia"  # {site} dropped


def test_collection_falls_back_to_scope_when_flat(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    _entry(
        settings,
        "data-centers",
        "extracted",
        """\
        id: data-centers
        title: T
        scope: extracted
        site_scope: slug-scoped
        producer:
          kind: extracted
          source: x
        refresh:
          cadence: static
        storage:
        - relpath: extracted/{site}/data-centers.md
          media_type: text/markdown
        """,
    )
    assert {i.id: i for i in export_catalog(settings)}["data-centers"].collection == "extracted"


# --- projection + provenance ---------------------------------------------------------------
def test_projection_carries_facts_and_citation(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    _entry(
        settings,
        "echo-x",
        "reference",
        """\
        id: echo-x
        title: Echo inventory
        scope: reference
        status: reviewed
        license: U.S. Government work
        access_tier: throttled
        producer:
          kind: connector
          command: npdes --basin maumee
          source: EPA ECHO
        refresh:
          cadence: quarterly
          ttl_days: 180
        storage:
        - relpath: reference/echo/x.yaml
          media_type: application/x-yaml
        """,
    )
    item = {i.id: i for i in export_catalog(settings)}["echo-x"]
    assert isinstance(item, CatalogItem)
    assert item.license == "U.S. Government work"
    assert item.access_tier == "throttled"
    assert item.cadence == "quarterly" and item.ttl_days == 180
    # the producer becomes the bundle's shared Citation shape
    assert item.citation.source == "EPA ECHO"
    assert item.citation.source_kind == "connector"
    assert item.citation.verified is True  # connector-sourced
    assert item.citation.note == "watermark npdes --basin maumee"
    # no _observed.yaml committed in this tmp catalog -> observed is None
    assert item.observed is None


def test_observed_snapshot_is_joined_when_present() -> None:
    """Against the real committed catalog, the reconcile snapshot is attached."""
    items = {i.id: i for i in export_catalog(Settings())}
    echo = items["echo-maumee-npdes"]
    assert echo.observed is not None
    assert echo.observed.exists is True
    assert echo.observed.file_count >= 1


# --- the per-site observation (#2066) -------------------------------------------------------
_PER_SITE_ENTRY = """\
    id: parcel-assemblage
    title: T
    scope: reference
    site_scope: slug-scoped
    producer:
      kind: connector
      source: x
    refresh:
      cadence: on-demand
    storage:
    - relpath: reference/{site}/parcel-assemblage.geojson
      media_type: application/geo+json
"""


def _per_site_tree(tmp_path: Path) -> Settings:
    """A slug-scoped dataset two sites hold and the reference build does not."""
    settings = _settings(tmp_path)
    _entry(settings, "parcel-assemblage", "reference", _PER_SITE_ENTRY)
    for slug, body in (("mansfield", '{"a": 1}\n'), ("fort-wayne", '{"bb": 22}\n')):
        path = settings.data_dir / "reference" / slug / "parcel-assemblage.geojson"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    write_observed(reconcile(settings=settings), settings=settings)
    return settings


def _row(settings: Settings, slug: str) -> CatalogItem:
    scoped = settings.model_copy(update={"site": slug})
    return {i.id: i for i in export_catalog(scoped)}["parcel-assemblage"]


def test_each_site_publishes_its_own_observation(tmp_path: Path) -> None:
    """A site's ``observed`` is its own file, never the network aggregate (#2066).

    Mansfield's committed bundle claimed 531,148 bytes and 11 files for a 29,769-byte file it
    holds alone; Fort Wayne, exported less recently, claimed a different aggregate again — so the
    two sites disagreed about the same dataset purely by export recency.
    """
    settings = _per_site_tree(tmp_path)
    mansfield = _row(settings, "mansfield").observed
    fort_wayne = _row(settings, "fort-wayne").observed
    assert mansfield is not None and fort_wayne is not None

    assert mansfield.file_count == 1 and fort_wayne.file_count == 1
    assert mansfield.size_bytes == len('{"a": 1}\n')
    assert fort_wayne.size_bytes == len('{"bb": 22}\n')
    assert mansfield.sha256 != fort_wayne.sha256


def test_a_site_without_the_file_publishes_exists_false(tmp_path: Path) -> None:
    """The sharpest form of the bug: ``exists: true`` for an artifact the site does not have."""
    settings = _per_site_tree(tmp_path)
    observed = _row(settings, "lima").observed
    assert observed is not None
    assert observed.exists is False
    assert observed.file_count == 0
    assert observed.size_bytes == 0
    assert observed.sha256 is None


def test_only_the_reference_build_carries_the_network_figure(tmp_path: Path) -> None:
    """``/about/catalog`` is network-global and reads the reference build; a sibling is its own."""
    settings = _per_site_tree(tmp_path)
    network = _row(settings, "lima").observed_network
    assert network is not None
    assert network.sites_present == 2
    assert network.sites_total > 2  # every registered site, not just the holders
    assert _row(settings, "mansfield").observed_network is None


def test_a_shared_dataset_keeps_one_record_for_every_site(tmp_path: Path) -> None:
    """Only slug-scoped datasets have a site axis — a shared one is the same fact everywhere."""
    settings = _settings(tmp_path)
    _entry(
        settings,
        "echo-x",
        "reference",
        """\
        id: echo-x
        title: T
        scope: reference
        site_scope: basin-shared
        producer:
          kind: connector
          source: x
        refresh:
          cadence: static
        storage:
        - relpath: reference/echo/x.yaml
          media_type: application/x-yaml
        """,
    )
    path = settings.data_dir / "reference" / "echo" / "x.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x: 1\n", encoding="utf-8")
    write_observed(reconcile(settings=settings), settings=settings)

    def row(slug: str) -> CatalogItem:
        scoped = settings.model_copy(update={"site": slug})
        return {i.id: i for i in export_catalog(scoped)}["echo-x"]

    lima, findlay = row("lima").observed, row("findlay").observed
    assert lima is not None and findlay is not None
    assert lima.exists is True and lima == findlay
    assert row("lima").observed_network is None


def test_a_present_dataset_publishes_where_it_stands_against_its_clock() -> None:
    """The feed says which present datasets were measured, not only that none is stale (#2420).

    ``stale: false`` reached the page for 297 of 311 datasets and rendered as "fresh" for all of
    them. A reader can only tell the measured from the unmeasured if every present copy carries
    a standing, so a present row with none would put the false green back.
    """
    items = export_catalog(Settings())
    present = [i for i in items if i.observed is not None and i.observed.exists]
    assert present
    unstated = [i.id for i in present if i.observed is not None and i.observed.standing is None]
    assert not unstated, unstated[:5]
    for item in present:
        assert item.observed is not None
        assert item.observed.stale == (item.observed.standing == "overdue"), item.id
    # A cadence on no clock is never called current, whatever its file's age.
    for item in present:
        assert item.observed is not None
        if item.cadence in {"on-demand", "static"} and item.ttl_days is None:
            assert item.observed.standing == "uncheckable", item.id


def test_a_site_without_the_file_states_no_standing(tmp_path: Path) -> None:
    """An absent copy has nothing to measure, so it carries no verdict at all."""
    row = _row(_per_site_tree(tmp_path), "lima")
    assert row.observed is not None and row.observed.exists is False
    assert row.observed.standing is None


# --- when a site's own copy last changed (#2420) ----------------------------------------------
def _dated(settings: Settings, slug: str, dates: dict[str, str]) -> CatalogItem:
    scoped = settings.model_copy(update={"site": slug})
    return {i.id: i for i in export_catalog(scoped, git_dates=dates)}["parcel-assemblage"]


def test_a_site_publishes_the_date_its_own_copy_last_changed(tmp_path: Path) -> None:
    """The one date about a site's copy nobody typed, and never a sibling's.

    ``last_refreshed`` is one hand-entered value for every site that holds a dataset, and no
    committed dataset states its own ``meta.asof``, so a site had no date of its own to show.
    """
    settings = _per_site_tree(tmp_path)
    dates = {
        "data/reference/mansfield/parcel-assemblage.geojson": "2026-07-31T09:00:00-04:00",
        "data/reference/fort-wayne/parcel-assemblage.geojson": "2026-11-02T18:30:00-05:00",
    }
    assert _dated(settings, "mansfield", dates).last_changed == "2026-07-31"
    assert _dated(settings, "fort-wayne", dates).last_changed == "2026-11-02"


def test_a_site_holding_no_copy_has_no_change_date(tmp_path: Path) -> None:
    settings = _per_site_tree(tmp_path)
    dates = {"data/reference/mansfield/parcel-assemblage.geojson": "2026-07-31T09:00:00-04:00"}
    assert _dated(settings, "lima", dates).last_changed is None


def test_no_git_answer_is_no_date_and_never_the_declared_one(tmp_path: Path) -> None:
    """A shallow clone or an uncommitted file answers nothing. The row must not round that up."""
    settings = _per_site_tree(tmp_path)
    path = settings.catalog_dir / "reference" / "parcel-assemblage.yaml"
    path.write_text(
        path.read_text().replace(
            "cadence: on-demand", "cadence: on-demand\n  last_refreshed: '2026-07-13'"
        )
    )
    row = _dated(settings, "mansfield", {})
    assert row.last_refreshed == "2026-07-13"
    assert row.last_changed is None
    # And with nothing injected: `tmp_path` is not a repository, so git itself has no answer.
    scoped = settings.model_copy(update={"site": "mansfield"})
    assert all(i.last_changed is None for i in export_catalog(scoped))


def _catalog_rows(bundle: Path) -> list[dict[str, Any]]:
    """Large catalogs use NDJSON. Follow the manifest for either encoding."""
    manifest = json.loads((bundle / "manifest.json").read_text())
    ref = next(feed for feed in manifest["feeds"] if feed["name"] == "catalog")
    text = (bundle / ref["path"]).read_text()
    if ref["media_type"] == "application/x-ndjson":
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    rows: list[dict[str, Any]] = json.loads(text)
    return rows


def test_the_reference_build_marks_the_rows_it_only_hosts(lima_bundle: Path) -> None:
    """Lima carries every site's rows for the network catalog page. They are not Lima's sources."""
    rows = {r["id"]: r for r in _catalog_rows(lima_bundle)}
    assert rows["economics-baseline"]["own"] is True  # slug-scoped: every site has its own
    assert rows["allen-gis-parcels"]["own"] is True  # the reference build's own county layer
    assert rows["sidney-parking-lot-parcels"]["own"] is False  # `site:sidney`
    assert rows["echo-great-miami-wwtp"]["own"] is False  # another basin's dischargers


def test_a_peer_owns_every_row_in_its_feed(tmp_path: Path) -> None:
    settings = _per_site_tree(tmp_path)
    scoped = settings.model_copy(update={"site": "mansfield"})
    assert all(i.own for i in export_catalog(scoped, git_dates={}))


def test_a_multi_file_dataset_takes_its_newest_file(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    _entry(
        settings,
        "echo-shared",
        "reference",
        """\
        id: echo-shared
        title: T
        scope: reference
        producer:
          kind: connector
          source: x
        refresh:
          cadence: quarterly
        storage:
        - relpath: reference/echo/a.csv
          media_type: text/csv
        - relpath: reference/echo/b.csv
          media_type: text/csv
        """,
    )
    for name in ("a.csv", "b.csv"):
        path = settings.data_dir / "reference" / "echo" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x\n", encoding="utf-8")
    dates = {
        "data/reference/echo/a.csv": "2026-03-01T00:00:00+00:00",
        "data/reference/echo/b.csv": "2026-09-15T00:00:00+00:00",
    }
    (row,) = export_catalog(settings, git_dates=dates)
    assert row.last_changed == "2026-09-15"


def test_the_committed_catalog_dates_every_copy_git_has_history_for(lima_bundle: Path) -> None:
    """Against the real repository: a held, committed dataset is dated or the clone is shallow."""
    import subprocess

    rows = _catalog_rows(lima_bundle)
    shallow = subprocess.run(
        ["git", "rev-parse", "--is-shallow-repository"], capture_output=True, text=True, check=False
    ).stdout.strip()
    dated = [r for r in rows if r["last_changed"]]
    if shallow == "true":
        assert dated == []  # refused, not dated to HEAD
        return
    assert len(dated) > 200
    assert all(len(r["last_changed"]) == 10 for r in dated)
    assert all(r["observed"]["exists"] for r in dated)  # a copy the site lacks is never dated


def test_every_entry_is_projected() -> None:
    from watermark.catalog import load_entries

    items = export_catalog(Settings())
    assert {i.id for i in items} == {e.id for e in load_entries()}


def test_collection_helper_direct() -> None:
    from watermark.catalog import CatalogEntry

    def e(relpath: str | None) -> CatalogEntry:
        storage = [{"relpath": relpath, "media_type": "application/x-yaml"}] if relpath else []
        return CatalogEntry.model_validate(
            {
                "id": "d",
                "title": "T",
                "scope": "reference",
                "producer": {"kind": "manual", "source": "x"},
                "refresh": {"cadence": "static"},
                "storage": storage,
            }
        )

    assert _collection(e("reference/echo/maumee-wwtp.all-npdes.yaml")) == "echo"
    assert _collection(e(None)) == "reference"  # no storage -> scope


def test_check_dates_are_site_specific_and_independent_of_git(tmp_path: Path) -> None:
    settings = _per_site_tree(tmp_path)
    (settings.catalog_dir / "_checks.json").write_text(
        '{"mansfield":{"parcel-assemblage":"2026-12-29"},"lima":{"parcel-assemblage":"2026-12-30"}}'
    )
    row = _dated(settings, "mansfield", {})
    assert row.last_checked == "2026-12-29"
    assert row.last_changed is None
    assert _dated(settings, "fort-wayne", {}).last_checked is None
    assert _dated(settings, "lima", {}).last_checked is None  # no copy
