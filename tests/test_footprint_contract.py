"""The footprint contract: every committed ``bosc-site-footprint.yaml`` declares what it is.

A ``permit`` record is a transcribed earth-disturbance footprint the stormwater models run on
(Lima's SW1225); a ``documentary`` record is a recorded-ownership holding whose development
acreage is ``[open]``, which the loader reads as "no model-ready footprint" rather than raising.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import ValidationError

from watermark.config import Settings
from watermark.hydrology import stormwater
from watermark.hydrology.models import DocumentaryFootprint, SiteFootprint
from watermark.sites import SITES
from watermark.yamlio import safe_load

DATA = Path(__file__).resolve().parents[1] / "data"
WITH_FOOTPRINT = sorted(
    slug
    for slug, prof in SITES.items()
    if prof.footprint_relpath and (DATA / prof.footprint_relpath).is_file()
)


def test_the_committed_footprints_are_the_expected_set() -> None:
    # Lima's permit transcription plus the eleven documentary peers (#1411 review).
    assert len(WITH_FOOTPRINT) == 12 and "lima" in WITH_FOOTPRINT


@pytest.mark.parametrize("slug", WITH_FOOTPRINT)
def test_every_committed_footprint_declares_its_kind_and_loads_as_it(slug: str) -> None:
    path = DATA / SITES[slug].footprint_relpath
    declared = safe_load(path.read_text(encoding="utf-8")).get("record_kind")
    # Explicit, never inferred from shape: an undeclared record is held to the permit schema.
    assert declared in ("permit", "documentary"), f"{path} declares no record_kind"

    settings = Settings(site=slug, data_dir=DATA)
    record = stormwater.load_footprint_record(settings)
    if declared == "permit":
        assert isinstance(record, SiteFootprint)
        assert stormwater.load_site_footprint(settings) == record
    else:
        assert isinstance(record, DocumentaryFootprint)
        assert stormwater.load_site_footprint(settings) is None


def test_only_lima_is_model_ready() -> None:
    permits = [
        slug
        for slug in WITH_FOOTPRINT
        if isinstance(
            stormwater.load_footprint_record(Settings(site=slug, data_dir=DATA)), SiteFootprint
        )
    ]
    assert permits == ["lima"]


def _write(tmp_path: Path, slug: str, body: str) -> Settings:
    path = tmp_path / SITES[slug].footprint_relpath
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return Settings(site=slug, data_dir=tmp_path)


def test_an_undeclared_documentary_shaped_record_still_fails_loudly(tmp_path: Path) -> None:
    src = (DATA / SITES["springfield"].footprint_relpath).read_text(encoding="utf-8")
    settings = _write(tmp_path, "springfield", src.replace("record_kind: documentary\n", ""))
    with pytest.raises(ValidationError):
        stormwater.load_site_footprint(settings)


def _committed(slug: str) -> dict[str, Any]:
    data: dict[str, Any] = safe_load((DATA / SITES[slug].footprint_relpath).read_text("utf-8"))
    return data


def _dump(tmp_path: Path, record: dict[str, Any]) -> Settings:
    return _write(tmp_path, "springfield", yaml.safe_dump(record, sort_keys=False))


@pytest.mark.parametrize("missing", [None, "boundary_basis", "parcel_acres", "receiving_water"])
def test_a_documentary_record_needs_each_required_field(
    tmp_path: Path, missing: str | None
) -> None:
    # Start from a committed documentary record and drop exactly one field, so each case can only
    # fail on the constraint it names; the unmodified copy (missing=None) is the control.
    record = _committed("springfield")
    if missing is None:
        assert isinstance(
            stormwater.load_footprint_record(_dump(tmp_path, record)), DocumentaryFootprint
        )
        return
    del record[missing]
    with pytest.raises(ValidationError, match=missing):
        stormwater.load_footprint_record(_dump(tmp_path, record))


@pytest.mark.parametrize("kind", ["permit", "documentery", "Permit", ""])
def test_record_kind_is_a_closed_vocabulary(tmp_path: Path, kind: str) -> None:
    # Start from Lima's valid permit record and change only record_kind: "permit" is the control,
    # and any other value is rejected rather than read as either kind.
    record = {**_committed("lima"), "record_kind": kind}
    settings = _dump(tmp_path, record)
    if kind == "permit":
        assert isinstance(stormwater.load_footprint_record(settings), SiteFootprint)
        return
    with pytest.raises(ValidationError, match="record_kind"):
        stormwater.load_footprint_record(settings)


def test_a_peer_storm_result_carries_its_own_name_and_citation() -> None:
    lima = Settings(site="lima", data_dir=DATA)
    assert stormwater.storm_area_name(lima) == "BOSC data-center campus"
    assert "Bistrozzi" in stormwater.storm_area_citation(Path("p.geojson"), lima)
    spr = Settings(site="springfield", data_dir=DATA)
    assert stormwater.storm_area_name(spr) == '5C Data Centers "CMH01" site (Springfield)'
    assert "Bistrozzi" not in stormwater.storm_area_citation(Path("p.geojson"), spr)
    for slug in SITES:
        if slug != "lima":
            assert "BOSC" not in stormwater.storm_area_name(Settings(site=slug, data_dir=DATA))


def test_the_discharge_screen_names_why_it_is_held_out() -> None:
    settings = Settings(site="springfield", data_dir=DATA)
    with pytest.raises(FileNotFoundError, match="is a documentary record"):
        stormwater.screen_campus_discharge(settings=settings)
