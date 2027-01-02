"""Keep conditional grid requests outside today's modeled demand."""

from pathlib import Path

import pytest

from watermark.config import Settings
from watermark.facility.consumption import annual_consumption_gwh
from watermark.facility.power import derive_power_basis, service_expansion
from watermark.site.facility import build_facility_feed
from watermark.sites import active_profile


def test_bosc_service_cases_are_whole_campus_alternatives() -> None:
    settings = Settings(site="lima")
    rows = build_facility_feed(settings)
    assert rows
    campus = rows[0]
    expansion = campus.service_expansion
    assert expansion and expansion.need == "AEP-2025-OH016"
    assert expansion.attribution == "[inference]"
    assert "2026-12-01 p.26" in expansion.source
    assert (expansion.pue_low, expansion.pue, expansion.pue_high) == (1.1, 1.265, 1.43)
    assert expansion.load_factor == 0.9
    for case, mw, band, energy in (
        (expansion.initial, 500, (349.7, 395.3, 454.5), 3942.0),
        (expansion.ultimate, 900, (629.4, 711.5, 818.2), 7095.6),
    ):
        assert case.service_mw == mw
        assert (case.it_low_mw, case.it_mw, case.it_high_mw) == band
        assert case.annual_gwh == pytest.approx(energy)
    assert campus.design_capacity is None
    assert (campus.it_load_low_mw, campus.it_load_mw, campus.it_load_high_mw) == (250, 275, 300)
    basis = derive_power_basis(settings=settings)
    assert basis and basis.it_load.value == 275 and basis.facility_draw.value == 347.9
    assert round(annual_consumption_gwh(basis.facility_draw.value)) == 2743


def test_no_expansion_without_a_linked_record(tmp_path: Path) -> None:
    peers = build_facility_feed(Settings(site="fort-wayne"))
    assert peers and all(row.service_expansion is None for row in peers)
    settings = Settings(site="lima", data_dir=tmp_path)
    fac = active_profile(settings).facility
    assert fac and service_expansion(fac, settings) is None
