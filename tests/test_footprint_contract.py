"""The footprint contract: every committed ``bosc-site-footprint.yaml`` declares what it is.

A ``permit`` record is a transcribed earth-disturbance footprint the stormwater models run on
(Lima's SW1225); a ``documentary`` record is a recorded-ownership holding whose development
acreage is ``[open]``, which the loader reads as "no model-ready footprint" rather than raising.
"""

from __future__ import annotations

from pathlib import Path

import pytest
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


def test_a_documentary_record_still_needs_its_boundary(tmp_path: Path) -> None:
    settings = _write(
        tmp_path, "springfield", "record_kind: documentary\nsite: x\nreceiving_water: y\n"
    )
    with pytest.raises(ValidationError):
        stormwater.load_footprint_record(settings)


def test_a_permit_record_cannot_pass_as_documentary(tmp_path: Path) -> None:
    # The kind is a closed vocabulary: a typo is not silently read as either.
    settings = _write(tmp_path, "springfield", "record_kind: documentery\nsite: x\n")
    with pytest.raises(ValidationError):
        stormwater.load_footprint_record(settings)


def test_the_discharge_screen_names_why_it_is_held_out() -> None:
    settings = Settings(site="springfield", data_dir=DATA)
    with pytest.raises(FileNotFoundError, match="is a documentary record"):
        stormwater.screen_campus_discharge(settings=settings)
