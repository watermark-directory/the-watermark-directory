"""USGS PAD-US connector + groundwater-dependence overlay — offline fixture replay (hermetic).

Everything replays the committed Urbana pull (the 5 km envelope around the Urbana Technology
Hub assemblage, plus the layer's metadata record); nothing touches the network.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest
import yaml

from watermark.config import Settings
from watermark.hydrology.connectors import padus, padus_curation
from watermark.hydrology.connectors._cache import HydroOfflineError
from watermark.yamlio import safe_load

CEDAR_BOG = "Cedar Bog Dedicated Nature Preserve"
WRP = "Wetlands Reserve Program (WRP), Champaign, OH"


@pytest.fixture
def urbana(hydro_settings_for: Callable[[str], Settings]) -> Settings:
    return hydro_settings_for("urbana")


@pytest.fixture
def inventory(urbana: Settings) -> padus.ProtectedAreaInventory:
    return padus.fetch_protected_areas(settings=urbana)


def _with_overlay(urbana: Settings, tmp_path: Path, receptors: list[dict[str, object]]) -> Settings:
    """Urbana settings whose data dir holds only a stand-in overlay."""
    path = tmp_path / padus_curation.overlay_relpath("urbana")
    path.parent.mkdir(parents=True)
    path.write_text(
        yaml.safe_dump(
            {"meta": {"subject": "s", "site": "urbana", "rationale": "r"}, "receptors": receptors}
        ),
        encoding="utf-8",
    )
    return urbana.model_copy(update={"data_dir": tmp_path})


def _entry(**over: object) -> dict[str, object]:
    return {
        "unit_name": CEDAR_BOG,
        "state": "OH",
        "feat_class": "Fee",
        "padus_gis_acres": 71,
        "padus_local_designation": "Wildlife Area",
        "feature_type": "fen",
        "standing": "reference",
        "basis": "b",
        "citations": ["c"],
    } | over


# --- the connector -------------------------------------------------------------------------


def test_units_within_the_radius_are_measured_and_sorted(
    inventory: padus.ProtectedAreaInventory,
) -> None:
    assert inventory.site == "urbana"
    assert inventory.footprint == "reference/urbana/parcel-assemblage.geojson"
    assert inventory.radius_m == padus.DEFAULT_RADIUS_M
    assert inventory.utm_epsg == 32617
    distances = [a.distance_m for a in inventory.areas]
    assert distances == sorted(distances)
    assert all(d <= inventory.radius_m for d in distances)
    assert len(inventory.areas) == 8


def test_cedar_bog_is_verbatim_and_its_distance_is_edge_to_edge(
    inventory: padus.ProtectedAreaInventory,
) -> None:
    (bog,) = [a for a in inventory.areas if a.unit_name == CEDAR_BOG]
    assert bog.feat_class == "Fee"
    assert bog.local_owner == "Ohio Department of Natural Resources"
    # The steward's own label, kept as served even though it reads oddly for a preserve.
    assert bog.local_designation == "Wildlife Area"
    assert bog.gis_acres == 71
    assert bog.gap_status == "2"
    assert bog.source_date == "2016/05/05"
    assert bog.date_established is None  # a null stays null
    assert bog.distance_m == 2489
    assert bog.bearing_deg == 196
    # The connector never classifies hydrology on its own.
    assert bog.groundwater_dependence is None


def test_a_unit_beyond_the_radius_is_dropped_on_measured_distance() -> None:
    """The envelope is a rectangle; the cut is made on the measured distance."""
    from pyproj import Transformer
    from shapely.geometry import box

    to_utm = Transformer.from_crs(4326, 32617, always_xy=True)
    campus = box(264000, 4441000, 264100, 4441100)  # UTM 17N metres
    lon, lat = Transformer.from_crs(32617, 4326, always_xy=True).transform(264100, 4443100)
    d = 0.0005
    feature = {
        "properties": {"Unit_Nm": "North unit"},
        "geometry": {
            "type": "Polygon",
            "coordinates": [
                [[lon, lat], [lon + d, lat], [lon + d, lat + d], [lon, lat + d], [lon, lat]]
            ],
        },
    }
    kept = padus._area_from_feature(feature, campus, to_utm, 5000)
    assert kept is not None
    assert abs(kept.distance_m - 2000) <= 2
    assert kept.bearing_deg in (0, 1, 359)  # due north, give or take grid convergence
    assert padus._area_from_feature(feature, campus, to_utm, 1500) is None
    assert (
        padus._area_from_feature({"properties": {}, "geometry": None}, campus, to_utm, 5000) is None
    )


def test_the_edition_is_cited_from_the_service(inventory: padus.ProtectedAreaInventory) -> None:
    assert "PAD-US" in inventory.source_citation
    assert "doi.org" in inventory.source_citation
    assert inventory.source_url.endswith("/FeatureServer/0")


def test_edition_scoped_ids_are_not_carried() -> None:
    """OBJECTID / GlobalID are minted per edition, so they identify nothing across two."""
    assert "OBJECTID" not in padus._FIELDS
    assert "GlobalID" not in padus._FIELDS
    assert not {"object_id", "global_id"} & set(padus.ProtectedArea.model_fields)


def test_a_site_with_no_recorded_parcels_refuses(urbana: Settings, tmp_path: Path) -> None:
    with pytest.raises(padus.PadusError, match="no recorded campus parcels"):
        padus.fetch_protected_areas(settings=urbana.model_copy(update={"data_dir": tmp_path}))


def test_an_unrecorded_radius_is_an_offline_miss(urbana: Settings) -> None:
    with pytest.raises(HydroOfflineError):
        padus.fetch_protected_areas(radius_m=7321, settings=urbana)


# --- the overlay ---------------------------------------------------------------------------


def test_the_committed_overlay_classifies_cedar_bog_and_nothing_else(
    inventory: padus.ProtectedAreaInventory, urbana: Settings
) -> None:
    curated, curation = padus_curation.curate(inventory, settings=urbana)
    assert curation.relpath == "reference/padus/curation/urbana.groundwater-dependence.yaml"
    assert [a.outcome for a in curation.applied] == ["applied"]
    classified = [a for a in curated.areas if a.groundwater_dependence is not None]
    assert [a.unit_name for a in classified] == [CEDAR_BOG]
    dep = classified[0].groundwater_dependence
    assert dep is not None
    assert dep.feature_type == "fen"
    # Journal abstracts and an agency page: never `verified`.
    assert dep.standing == "reference"
    assert dep.citations
    assert dep.overlay == curation.relpath
    assert curated.curation == curation.relpath
    # The input is not mutated.
    assert all(a.groundwater_dependence is None for a in inventory.areas)


def test_a_site_with_no_overlay_passes_through(
    inventory: padus.ProtectedAreaInventory, urbana: Settings, tmp_path: Path
) -> None:
    bare = urbana.model_copy(update={"data_dir": tmp_path})
    curated, curation = padus_curation.curate(inventory, settings=bare)
    assert curation.relpath is None
    assert curated == inventory


def test_a_resized_unit_is_a_conflict_and_refuses(
    inventory: padus.ProtectedAreaInventory, urbana: Settings, tmp_path: Path
) -> None:
    settings = _with_overlay(urbana, tmp_path, [_entry(padus_gis_acres=450)])
    with pytest.raises(padus_curation.CurationError, match=r"\[conflict\].*GIS_Acres"):
        padus_curation.curate(inventory, settings=settings)


def test_a_relabelled_unit_is_a_conflict_and_refuses(
    inventory: padus.ProtectedAreaInventory, urbana: Settings, tmp_path: Path
) -> None:
    settings = _with_overlay(urbana, tmp_path, [_entry(padus_local_designation="Nature Preserve")])
    with pytest.raises(padus_curation.CurationError, match=r"\[conflict\].*Loc_Ds"):
        padus_curation.curate(inventory, settings=settings)


def test_a_missing_unit_is_stale_and_refuses(
    inventory: padus.ProtectedAreaInventory, urbana: Settings, tmp_path: Path
) -> None:
    settings = _with_overlay(urbana, tmp_path, [_entry(unit_name="Cedar Bog State Memorial")])
    with pytest.raises(padus_curation.CurationError, match=r"\[stale\]"):
        padus_curation.curate(inventory, settings=settings)


def test_a_repeated_name_is_ambiguous_and_refuses(
    inventory: padus.ProtectedAreaInventory, urbana: Settings, tmp_path: Path
) -> None:
    """Three easements near Urbana share one PAD-US name; a pin on it cannot pick one."""
    assert sum(a.unit_name == WRP for a in inventory.areas) == 3
    settings = _with_overlay(
        urbana,
        tmp_path,
        [
            _entry(
                unit_name=WRP,
                feat_class="Easement",
                padus_gis_acres=48,
                padus_local_designation="WRP",
            )
        ],
    )
    with pytest.raises(padus_curation.CurationError, match=r"\[ambiguous\]"):
        padus_curation.curate(inventory, settings=settings)


def test_an_overlay_for_another_site_refuses(urbana: Settings, tmp_path: Path) -> None:
    settings = _with_overlay(urbana, tmp_path, [])
    path = padus_curation.overlay_path("urbana", settings=settings)
    path.write_text(path.read_text(encoding="utf-8").replace("site: urbana", "site: lima"))
    with pytest.raises(padus_curation.CurationError, match="declares site 'lima'"):
        padus_curation.load_overlay("urbana", settings=settings)


def test_an_entry_with_no_citation_is_not_a_valid_overlay(urbana: Settings, tmp_path: Path) -> None:
    settings = _with_overlay(urbana, tmp_path, [_entry(citations=[])])
    with pytest.raises(padus_curation.CurationError, match="not a valid overlay"):
        padus_curation.load_overlay("urbana", settings=settings)


# --- the committed dataset -----------------------------------------------------------------


def test_the_committed_dataset_is_the_curated_fixture_pull(
    inventory: padus.ProtectedAreaInventory, urbana: Settings, tmp_path: Path
) -> None:
    """Regenerating from the committed fixture + overlay reproduces the committed bytes."""
    curated, _ = padus_curation.curate(inventory, settings=urbana)
    regenerated = padus.write_inventory(curated, tmp_path / "protected-areas.yaml")
    committed = padus.reference_path(urbana)
    assert regenerated.read_text(encoding="utf-8") == committed.read_text(encoding="utf-8")
    assert padus.load_inventory(settings=urbana) == curated
    assert safe_load(committed.read_text(encoding="utf-8"))["site"] == "urbana"
