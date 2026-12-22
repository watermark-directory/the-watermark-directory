"""FEMA floodzone connector + campus floodplain finding + dossier weave (hermetic)."""

from __future__ import annotations

from watermark.config import Settings
from watermark.hydrology.connectors import lima_gis
from watermark.hydrology.floodplain import load_campus_floodzone, load_wwtp_floodzones
from watermark.hydrology.report import render_report


def _footprint(settings: Settings):  # type: ignore[no-untyped-def]
    return settings.data_dir / "reference" / "periplus" / "bosc-parcels.geojson"


def test_floodzone_catalog(hydro_settings: Settings) -> None:
    cat = lima_gis.floodzone_catalog(settings=hydro_settings)
    assert sum(c.polygon_count for c in cat) == 368
    assert all(c.sfha for c in cat)  # only Special Flood Hazard Areas are mapped
    assert cat[0].fld_zone == "AE" and cat[0].polygon_count == 304  # largest class leads
    floodway = next(c for c in cat if c.zone_subtype == "FLOODWAY")
    assert floodway.fld_zone == "AE" and floodway.polygon_count == 31


def test_footprint_is_floodplain_adjacent_not_sited(hydro_settings: Settings) -> None:
    fp = _footprint(hydro_settings)
    # The recorded parcels intersect no SFHA polygon...
    assert lima_gis.footprint_floodzones(fp, distance_m=0, settings=hydro_settings) == []
    # ...but AE floodplain + floodway come within 50 m.
    nearby = lima_gis.footprint_floodzones(fp, distance_m=50, settings=hydro_settings)
    assert len(nearby) == 2
    assert {f.fld_zone for f in nearby} == {"AE"}
    assert any(f.zone_subtype == "FLOODWAY" for f in nearby)
    assert all(f.source_cit == "39003C_FIS5" for f in nearby)
    # The -9999 BFE sentinel is normalized to None, not surfaced as an elevation.
    assert all(f.static_bfe is None for f in nearby)


def test_campus_floodzone_finding_loads(hydro_settings: Settings) -> None:
    cf = load_campus_floodzone(settings=hydro_settings)
    assert cf is not None
    assert cf.in_parcels_zones == []
    assert cf.in_floodplain is False
    assert cf.nearby_zones == ["AE", "AE (FLOODWAY)"]
    assert cf.nearby_buffer_m == 50
    assert "39003C" in cf.firm


def test_point_floodzones_at_and_near_a_wwtp(hydro_settings: Settings) -> None:
    # American II (OH0037338): not in SFHA at its point, AE within 50 m, floodway by 150 m.
    assert lima_gis.point_floodzones(-84.17824, 40.78016, settings=hydro_settings) == []
    near = lima_gis.point_floodzones(-84.17824, 40.78016, distance_m=50, settings=hydro_settings)
    assert {f.fld_zone for f in near} == {"AE"}
    wider = lima_gis.point_floodzones(-84.17824, 40.78016, distance_m=150, settings=hydro_settings)
    assert any(f.zone_subtype == "FLOODWAY" for f in wider)
    # American-Bath (OH0023841) is clear: nothing within 50 m.
    assert (
        lima_gis.point_floodzones(-84.12803, 40.78226, distance_m=50, settings=hydro_settings) == []
    )


def test_load_wwtp_floodzones_finding(hydro_settings: Settings) -> None:
    wf = load_wwtp_floodzones(settings=hydro_settings)
    assert wf is not None
    by_npdes = {p.npdes: p for p in wf.plants}
    assert set(by_npdes) == {"OH0037338", "OH0023841", "OH0023850"}
    # None of the facility points is inside the SFHA.
    assert all(not p.in_sfha for p in wf.plants)
    am2 = by_npdes["OH0037338"]
    assert am2.nearest_buffer(contains="AE") == 50
    assert am2.nearest_buffer(contains="FLOODWAY") == 150
    bath = by_npdes["OH0023841"]
    assert bath.nearest_buffer(contains="AE") == 400  # well clear


def test_report_weaves_floodplain_proximity(hydro_settings: Settings) -> None:
    md = render_report(settings=hydro_settings)
    assert "just outside the FEMA floodplain" in md
    assert "AE (FLOODWAY)" in md
    assert "regulatory" in md and "floodway" in md
    # The WWTP-outfall flood-exposure table is woven into section 1.
    assert "Outfall flood exposure" in md
    assert "Nearest floodway" in md


def _invoke_floodzone(monkeypatch, settings: Settings, *args: str):  # type: ignore[no-untyped-def]
    from typer.testing import CliRunner

    import watermark.cli.gis as gis_cli

    monkeypatch.setattr(gis_cli, "get_settings", lambda: settings)
    return CliRunner().invoke(gis_cli.app, ["floodzone", *args])


def _recorded_footprint(settings: Settings):  # type: ignore[no-untyped-def]
    """An empty FeatureCollection at the active site's own `parcels_relpath`."""
    from watermark.sites import active_profile

    fp = settings.data_dir / active_profile(settings).parcels_relpath
    fp.parent.mkdir(parents=True, exist_ok=True)
    fp.write_text('{"type": "FeatureCollection", "features": []}', encoding="utf-8")
    return fp


def test_floodzone_default_footprint_is_the_active_sites_own(monkeypatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
    """A peer run with no --footprint looks for ITS parcels, never Lima's Bistrozzi file (#2254)."""
    settings = Settings(data_dir=tmp_path, site="portsmouth", hydro_offline=True)
    result = _invoke_floodzone(monkeypatch, settings)
    assert result.exit_code == 1
    flat = " ".join(result.output.split())
    assert "portsmouth" in flat and "bosc-parcels" not in flat


def test_floodzone_peer_finding_is_stored_under_its_own_slug(monkeypatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
    """A peer's finding lands at reference/hydrology/<slug>/, never on Lima's flat file (#2373).

    Before #2373 the file was unscoped, so a peer run was reported and refused; the guarantee that
    a peer never overwrites Lima's finding now comes from the path instead of the refusal.
    """
    monkeypatch.setattr(lima_gis, "footprint_floodzones", lambda *a, **k: [])
    settings = Settings(data_dir=tmp_path, site="portsmouth", hydro_offline=True)
    _recorded_footprint(settings)
    result = _invoke_floodzone(monkeypatch, settings)
    assert result.exit_code == 0, result.output
    hydro = tmp_path / "reference" / "hydrology"
    assert not (hydro / "campus-floodzone.yaml").exists()
    written = hydro / "portsmouth" / "campus-floodzone.yaml"
    assert written.is_file()
    cf = load_campus_floodzone(settings=settings)
    assert cf is not None and cf.in_parcels_zones == [] and cf.nearby_zones == []
    # No polygon in reach means no FIRM to cite: the layer is named, never Allen County's DFIRM.
    assert "39003C" not in cf.firm


def test_floodzone_catalog_is_declined_for_the_national_layer(monkeypatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
    """The national NFHL catalog query is nationwide, so it is never committed as a site's (#2373)."""
    settings = Settings(data_dir=tmp_path, site="portsmouth", hydro_offline=True)
    result = _invoke_floodzone(monkeypatch, settings, "--catalog")
    assert result.exit_code == 1
    assert "Declined" in result.output
    assert not (tmp_path / "reference" / "portsmouth-gis").exists()


def test_every_declared_flood_dir_is_committed_or_declined() -> None:
    """A profile's gis_flood reference_dir either exists or is the declined national catalog (#2373).

    The per-site flood answer lives at reference/hydrology/<slug>/campus-floodzone.yaml; the
    reference_dir is only where a zone CATALOG would go, which a site-filtered layer (Lima's
    county DFIRM) can produce and the national NFHL layer cannot.
    """
    from watermark.sites import SITES

    settings = Settings()
    silent = [
        slug
        for slug, prof in SITES.items()
        if prof.gis_flood is not None
        and prof.gis_flood.connector != "nfhl_flood"
        and not (settings.reference_dir / prof.gis_flood.reference_dir).is_dir()
    ]
    assert silent == [], silent


def test_floodzone_counts_only_sfha_polygons(monkeypatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
    """Zone X is outside the floodplain: a campus touching only X is not "in floodplain" (#2373)."""
    x = lima_gis.FloodZone.model_construct(
        fld_zone="X",
        zone_subtype="AREA OF MINIMAL FLOOD HAZARD",
        sfha=False,
        source_cit="39063C_FIS1",
    )
    ae = lima_gis.FloodZone.model_construct(
        fld_zone="AE", zone_subtype=None, sfha=True, source_cit="39063C_FIS1"
    )
    calls = iter([[x], [x, ae]])  # in-parcels query, then the buffered one
    monkeypatch.setattr(lima_gis, "footprint_floodzones", lambda *a, **k: next(calls))
    settings = Settings(data_dir=tmp_path, site="findlay", hydro_offline=True)
    _recorded_footprint(settings)
    result = _invoke_floodzone(monkeypatch, settings)
    assert result.exit_code == 0, result.output
    assert "Not in floodplain" in " ".join(result.output.split())
    cf = load_campus_floodzone(settings=settings)
    assert cf is not None
    assert cf.in_parcels_zones == [] and cf.nearby_zones == ["AE"]
    assert not cf.in_floodplain


def test_floodzone_feed_cites_the_sites_own_file(tmp_path) -> None:  # type: ignore[no-untyped-def]
    """The `campus-floodzone` feed carries the committed path; no file ⇒ no feed (#2373)."""
    from watermark.hydrology.floodplain import export_campus_floodzone

    peer = Settings(data_dir=tmp_path, site="portsmouth", hydro_offline=True)
    assert export_campus_floodzone(peer) is None
    written = tmp_path / "reference" / "hydrology" / "portsmouth" / "campus-floodzone.yaml"
    written.parent.mkdir(parents=True)
    written.write_text(
        "footprint: parcel-assemblage.geojson\nin_parcels_zones: [AE]\nnearby_buffer_m: 50\n"
        "nearby_zones: [AE]\nfirm: F\ncitation: C\n",
        encoding="utf-8",
    )
    feed = export_campus_floodzone(peer)
    assert feed is not None and feed.in_parcels_zones == ["AE"]
    assert feed.source_path == "data/reference/hydrology/portsmouth/campus-floodzone.yaml"
    lima = Settings(data_dir=tmp_path, site="lima", hydro_offline=True)
    assert export_campus_floodzone(lima) is None  # Lima's flat file is its own, not a peer's


def test_floodzone_override_footprint_is_reported_never_written(monkeypatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
    """A `--footprint` override is not the recorded parcels, so it never becomes their finding."""
    other = tmp_path / "other.geojson"
    other.write_text('{"type": "FeatureCollection", "features": []}', encoding="utf-8")
    monkeypatch.setattr(lima_gis, "footprint_floodzones", lambda *a, **k: [])
    settings = Settings(data_dir=tmp_path, site="portsmouth", hydro_offline=True)
    _recorded_footprint(settings)
    result = _invoke_floodzone(monkeypatch, settings, "--footprint", str(other))
    assert result.exit_code == 0, result.output
    assert "Not written" in " ".join(result.output.split())
    assert load_campus_floodzone(settings=settings) is None


def test_floodzone_nearby_zones_include_the_intersected_ones(monkeypatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
    """The NFHL buffered query can drop a polygon the exact one returns (Sandusky's AE at 50 m)."""
    ae = lima_gis.FloodZone.model_construct(
        fld_zone="AE", zone_subtype=None, sfha=True, source_cit="39043C_FIS1"
    )
    calls = iter([[ae], []])  # in-parcels query, then a buffered one that lost it
    monkeypatch.setattr(lima_gis, "footprint_floodzones", lambda *a, **k: next(calls))
    settings = Settings(data_dir=tmp_path, site="sandusky", hydro_offline=True)
    _recorded_footprint(settings)
    result = _invoke_floodzone(monkeypatch, settings)
    assert result.exit_code == 0, result.output
    cf = load_campus_floodzone(settings=settings)
    assert cf is not None and cf.in_parcels_zones == ["AE"] and cf.nearby_zones == ["AE"]
