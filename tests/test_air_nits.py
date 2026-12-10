"""The bundled minor air-review items (#2120, AQ-25).

Hermetic: the committed AP-42 table, NAAQS table and Lima/Fort Wayne profiles, plus the committed
ISD/IGRA connector fixtures (``air_settings``); no network. One test or two per item.
"""

from __future__ import annotations

import inspect
from pathlib import Path

import pytest

from watermark.air.aermod import inp
from watermark.air.aermod.engine import AermodResult
from watermark.air.aermod.model import CONC_UNIT
from watermark.air.aermod.naaqs import naaqs_for, naaqs_periods
from watermark.air.connectors import igra, isd
from watermark.air.emissions import load_emission_factors
from watermark.air.scenario import baseline_scenario, cap_breach_runtime, evaluate
from watermark.config import Settings

REPO_ROOT = Path(__file__).resolve().parents[1]


def _site(site: str) -> Settings:
    return Settings(
        data_dir=REPO_ROOT / "data",
        site=site,
        econ_offline=True,
        econ_fixtures_dir=REPO_ROOT / "tests" / "fixtures" / "economics",
    )


# --- 1-3: AP-42 bases are stated -------------------------------------------------------------


def test_ap42_per_engine_rate_states_the_shaft_vs_electrical_omission() -> None:
    f = load_emission_factors(basis="ap42", settings=_site("lima"))
    assert f is not None
    cite = f.factors["NOx"].per_engine_hour.citation or ""
    assert "shaft-output" in cite and "few percent low" in cite


def test_ap42_voc_is_named_a_stand_in_for_regulatory_voc() -> None:
    f = load_emission_factors(basis="ap42", settings=_site("lima"))
    assert f is not None
    assert "not the same quantity" in (f.factors["VOC"].per_mwh.citation or "")


# --- 4: no dead basis parameter on the baseline ----------------------------------------------


def test_baseline_scenario_offers_no_basis_it_cannot_honour() -> None:
    assert "factors_basis" not in inspect.signature(baseline_scenario).parameters
    assert baseline_scenario(settings=_site("lima")).factors_basis == "permit"


# --- 5: injected factors must describe the active site's engines ----------------------------


def test_another_sites_factors_are_refused() -> None:
    other = load_emission_factors(basis="ap42", settings=_site("fort-wayne"))
    assert other is not None
    lima = _site("lima")
    with pytest.raises(ValueError, match="not site 'lima'"):
        evaluate(baseline_scenario(settings=lima), settings=lima, factors=other)
    with pytest.raises(ValueError, match="not site 'lima'"):
        cap_breach_runtime("NOx", settings=lima, factors=other)


def test_the_active_sites_own_factors_are_accepted() -> None:
    lima = _site("lima")
    own = load_emission_factors(basis="permit", load_regime="idle", settings=lima)
    assert own is not None
    res = evaluate(baseline_scenario(settings=lima), settings=lima, factors=own)
    assert res.caps_known


# --- 6: ISD positions and the unlimited-ceiling sentinel ------------------------------------


def test_isd_unlimited_ceiling_is_not_a_measured_height(air_settings: Settings) -> None:
    surf = isd.fetch_surface(settings=air_settings)
    unlimited = [o for o in surf.observations if o.ceiling_unlimited]
    assert unlimited, "the fixture carries ISH 22000 ceilings"
    assert all(o.ceiling_m is None for o in unlimited)
    assert all(o.ceiling_m != 22000 for o in surf.observations)


def test_isd_one_position_for_a_station_that_stayed_put(air_settings: Settings) -> None:
    surf = isd.fetch_surface(settings=air_settings)
    assert len(surf.positions) == 1
    assert surf.positions[0].elevation_m == surf.elevation_m


def test_isd_a_mid_year_move_is_recorded_not_ignored(air_settings: Settings) -> None:
    raw = isd.fetch_surface(settings=air_settings).raw_ishd
    lines = [ln for ln in raw.splitlines() if len(ln) >= 105]
    assert len(lines) >= 2
    moved = lines[-1][:28] + "+41000-085200FM-15+0260" + lines[-1][51:]
    assert moved[28:51] != lines[-1][28:51]
    surf = isd._parse("\n".join([*lines[:-1], moved]), usaf="725330", wban="14827", year=2023)
    assert len(surf.positions) == 2
    later = surf.positions[1]
    assert (later.latitude, later.longitude, later.elevation_m) == (41.0, -85.2, 260.0)
    # The headline fields stay the first position, and the record says they are partial.
    assert surf.elevation_m == surf.positions[0].elevation_m


# --- 7: IGRA keeps a missing hour missing ----------------------------------------------------


def test_igra_missing_hour_is_none_not_a_synoptic_00(air_settings: Settings) -> None:
    raw = igra.fetch_upperair(settings=air_settings).raw_igra
    header = next(ln for ln in raw.splitlines() if ln.startswith("#"))
    sounding = igra._sounding(header[:24] + "99" + header[26:], [])
    assert sounding.time is None
    assert sounding.date == f"{header[13:17]}-{header[18:20]}-{header[21:23]}"


def test_igra_reported_hour_is_kept(air_settings: Settings) -> None:
    ua = igra.fetch_upperair(settings=air_settings)
    s0 = ua.soundings[0]
    assert s0.time is not None and s0.time.startswith(s0.date)


# --- 8: units stated in the deck; SO2 3-hr has a standard ------------------------------------


def test_deck_states_its_emission_units_after_every_location() -> None:
    srcs = [
        inp.genset_point_source(
            src_id=f"G{i}", pollutant="NOx", per_engine_lb_per_hr=10.0, rate_citation="t"
        )
        for i in range(3)
    ]
    lines = inp.source_pathway(srcs).splitlines()
    card = [ln for ln in lines if ln.startswith("SO EMISUNIT")]
    assert card == ["SO EMISUNIT  1.0E6 GRAMS/SEC MICROGRAMS/M**3"]
    last_location = max(i for i, ln in enumerate(lines) if ln.startswith("SO LOCATION"))
    assert lines.index(card[0]) > last_location


def test_result_unit_is_the_unit_the_card_asks_for() -> None:
    assert AermodResult(available=False).unit == CONC_UNIT == "ug/m3"


def test_so2_three_hour_secondary_standard_is_screenable() -> None:
    assert "3" in naaqs_periods("SO2")
    std = naaqs_for("SO2", "3")
    assert std is not None
    assert std.standard_ug_m3 == 1300.0 and std.rank == 2 and std.years_averaged == 1
    assert "secondary" in std.basis
