"""Site-axis leak guards: reference-site (Lima) data never surfaces under a peer's name.

Each test pins one path the Lima/`bosc` audit found running for a peer with Lima's data, label
or committed file: the supply water-budget, the hydrology dossier, the stormwater-discharge
screen's location, the sanitary collection-system label, and the parcel-id discovery fallback.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from watermark.config import Settings
from watermark.hydrology import sanitary, stormwater
from watermark.hydrology.report import render_report
from watermark.pipeline.hydrology import run_water_budget
from watermark.poi import discover
from watermark.sites import REFERENCE_SITE, get_profile, is_reference_site


def test_reference_site_constant_is_the_one_is_reference_site_reads() -> None:
    assert is_reference_site(REFERENCE_SITE)


def test_water_budget_is_withheld_from_a_peer(
    hydro_settings: Settings, hydro_settings_for: Callable[[str], Settings]
) -> None:
    supply, budget, _ = run_water_budget(settings=hydro_settings)
    assert supply is not None and budget is not None  # the reference site keeps its budget
    # water-supply.yaml is Lima's reservoirs; a peer gets nothing rather than Lima's storage.
    assert run_water_budget(settings=hydro_settings_for("urbana")) == (None, None, [])


def test_hydrology_dossier_refuses_a_peer(hydro_settings_for: Callable[[str], Settings]) -> None:
    with pytest.raises(ValueError, match="reference site's"):
        render_report(settings=hydro_settings_for("findlay"), live=False)


def test_stormwater_discharge_screen_is_slug_scoped(tmp_path: Path) -> None:
    flat = tmp_path / "reference" / "hydrology" / "bosc-stormwater-discharge.yaml"
    lima = Settings(data_dir=tmp_path, site="lima", hydro_offline=True)
    findlay = Settings(data_dir=tmp_path, site="findlay", hydro_offline=True)
    assert stormwater._discharge_path(lima) == flat
    assert stormwater._discharge_path(findlay) == flat.parent / "findlay" / flat.name


def test_collection_system_label_comes_from_the_site(
    hydro_settings: Settings, tmp_path: Path
) -> None:
    lima = sanitary.load_sanitary_basis(settings=hydro_settings)
    assert lima is not None and lima.collection_system == "Allen County collection system"

    # A peer's sanitary basis is named by its own county, never Allen's.
    findlay = Settings(data_dir=tmp_path, site="findlay", hydro_offline=True)
    path = sanitary._reference_path(findlay)
    path.parent.mkdir(parents=True)
    path.write_text("plants: {}\ndecree_note: a consent decree\n", encoding="utf-8")
    basis = sanitary.load_sanitary_basis(settings=findlay)
    assert basis is not None
    county = get_profile("findlay").county_name.split(",")[0]
    assert basis.collection_system == f"{county} collection system"
    assert "Allen" not in basis.collection_system

    # The file's own name wins over the county default.
    path.write_text("plants: {}\ncollection_system: City of Findlay sewers\n", encoding="utf-8")
    named = sanitary.load_sanitary_basis(settings=findlay)
    assert named is not None and named.collection_system == "City of Findlay sewers"


def test_parcel_discovery_has_no_allen_fallback(tmp_path: Path) -> None:
    # Lima reads its own schema's deed format; a site with no parcel schema runs no parcel pass
    # instead of reading another county's ids in Allen County's format.
    assert discover._parcel_re(Settings(data_dir=tmp_path, site="lima")) is not None
    no_schema = next(s for s in ("defiance", "xenia") if get_profile(s).gis_parcel is None)
    assert discover._parcel_re(Settings(data_dir=tmp_path, site=no_schema)) is None
