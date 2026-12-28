"""AQ-08 (ambient-air boundary) and AQ-09 (the NAAQS form's statistic, NOx modeled as NO2)."""

from __future__ import annotations

import pytest

from watermark.air.aermod import dispersion as d
from watermark.air.aermod import inp
from watermark.air.aermod.ambient import ambient_boundary, ambient_flags
from watermark.air.aermod.engine import AermodResult, ReceptorConc
from watermark.air.aermod.model import AermodControl, ReceptorGrid
from watermark.air.aermod.naaqs import NaaqsStandard, naaqs_for, naaqs_ranks, ordinal
from watermark.air.aermod.screening import build_screening_run
from watermark.config import Settings
from watermark.site.export import _on_node

# --- AQ-09: the statistic each standard's form calls for ----------------------------------------


def test_each_short_term_standard_carries_the_rank_its_form_names(air_settings: Settings) -> None:
    # User's Guide §3.2.16-3.2.17: 98th pct daily-max 1-hr NO2 = 8th-highest daily max, 99th pct
    # SO2 = 4th, 98th pct 24-hr PM2.5 = 8th; once-per-year forms are high-second-high.
    assert naaqs_ranks("NOx", settings=air_settings) == {"1": 8}
    # SO2 also carries the 3-hr secondary standard, a once-per-year form (AQ-25).
    assert naaqs_ranks("SO2", settings=air_settings) == {"1": 4, "3": 2}
    assert naaqs_ranks("PM2.5", settings=air_settings) == {"24": 8}
    assert naaqs_ranks("CO", settings=air_settings) == {"1": 2, "8": 2}
    assert naaqs_ranks("PM10", settings=air_settings) == {"24": 2}
    no2 = naaqs_for("NOx", "1", settings=air_settings)
    assert no2 is not None and no2.daily_max
    assert no2.statistic.startswith("8th-highest daily maximum 1-hr")
    annual = naaqs_for("NOx", "ANNUAL", settings=air_settings)
    assert annual is not None and annual.rank is None and "mean" in annual.statistic


def test_the_table_refuses_a_rank_a_form_cannot_have() -> None:
    base = {
        "pollutant": "NOx",
        "naaqs_species": "NO2",
        "standard_ug_m3": 1.0,
        "basis": "x",
        "years_averaged": 1,
    }
    with pytest.raises(ValueError, match="mean carries no rank"):
        NaaqsStandard.model_validate({**base, "averaging_period": "ANNUAL", "rank": 1})
    with pytest.raises(ValueError, match="needs the rank"):
        NaaqsStandard.model_validate({**base, "averaging_period": "1"})


def test_ordinal_tokens() -> None:
    assert [ordinal(n) for n in (1, 2, 3, 4, 8, 11, 12, 13, 21, 22)] == [
        "1ST", "2ND", "3RD", "4TH", "8TH", "11TH", "12TH", "13TH", "21ST", "22ND",
    ]  # fmt: skip


def test_output_pathway_reports_the_forms_rank_and_no_rank_on_a_mean() -> None:
    text = inp.output_pathway(AermodControl(averaging_periods=("1", "ANNUAL"), ranks={"1": 8}))
    assert "OU RECTABLE  ALLAVE  1ST-8TH" in text  # the plotfile rank must be on RECTABLE
    assert "OU PLOTFILE  1 ALL 8TH  1.plt" in text
    # PERIOD / ANNUAL plotfiles take no rank (Aveper GrpID Filnam) — the old FIRST was invalid.
    assert "OU PLOTFILE  ANNUAL ALL  annual.plt" in text
    plain = inp.output_pathway(AermodControl(averaging_periods=("1",)))
    assert "OU RECTABLE  ALLAVE  FIRST" in plain and "OU PLOTFILE  1 ALL FIRST  1.plt" in plain


def test_the_screening_deck_asks_for_each_standards_statistic(air_settings: Settings) -> None:
    deck = build_screening_run(pollutant="CO", averaging_periods=("1", "8"), settings=air_settings)
    assert deck is not None and deck.ranks == {"1": 2, "8": 2} and deck.no2_conversion is None
    assert "OU PLOTFILE  1 ALL 2ND" in deck.inp_text and "OU PLOTFILE  8 ALL 2ND" in deck.inp_text
    nox = build_screening_run(pollutant="NOx", settings=air_settings)
    assert nox is not None and nox.no2_conversion == "ARM2"
    assert "CO POLLUTID  NO2" in nox.inp_text and "OU PLOTFILE  1 ALL 8TH" in nox.inp_text


# --- AQ-08: the ambient-air boundary ----------------------------------------------------------


def test_lima_has_a_parcel_boundary_with_fenceline_receptors(air_settings: Settings) -> None:
    found = ambient_boundary(air_settings)
    assert found is not None
    boundary, fence = found
    assert boundary.source == "assumption" and "bosc-parcels.geojson" in boundary.citation
    assert boundary.fenceline_receptors == len(fence) > 100
    # The anchor (the array, the stacks) is on the facility's land; the far grid corner is not;
    # every fenceline receptor is ambient air — the line is where public access starts.
    flags = ambient_flags(boundary, [(0.0, 0.0), (2500.0, 2500.0), *fence])
    assert flags[:2] == [False, True] and all(flags[2:])


def test_the_deck_carries_the_fenceline_and_can_leave_it_out(air_settings: Settings) -> None:
    deck = build_screening_run(pollutant="NOx", settings=air_settings)
    assert deck is not None and deck.boundary is not None
    assert deck.inp_text.count("RE DISCCART") == deck.boundary.fenceline_receptors
    bare = build_screening_run(pollutant="NOx", ambient=False, settings=air_settings)
    assert bare is not None and bare.boundary is None and "RE DISCCART" not in bare.inp_text


def test_a_site_without_a_campus_has_no_boundary() -> None:
    assert ambient_boundary(Settings(site="toledo")) is None


def _rec(x: float, y: float, conc: float, ave: str = "1") -> ReceptorConc:
    return ReceptorConc(x_m=x, y_m=y, conc=conc, ave_period=ave, group="ALL")


def test_the_screen_compares_ambient_receptors_and_records_the_in_property_peak(
    air_settings: Settings,
) -> None:
    found = ambient_boundary(air_settings)
    assert found is not None
    boundary, fence = found
    grid = ReceptorGrid.centered(half_extent_m=2500.0, spacing_m=100.0)
    fx, fy = fence[0]
    recs = [_rec(0.0, 0.0, 900.0), _rec(fx, fy, 150.0), _rec(1500.0, 1500.0, 40.0)]
    (scr,) = d.screen_receptors("NOx", recs, boundary=boundary, grid=grid, settings=air_settings)
    # The 900 at the stacks is on the facility's land: recorded, not compared.
    assert scr.max_conc_ug_m3 == 150.0 and (scr.peak_x_m, scr.peak_y_m) == (fx, fy)
    assert scr.in_property_max_ug_m3 == 900.0 and scr.in_property_receptors == 1
    assert scr.ambient_receptors == 2 and not scr.exceeds_naaqs  # 150 < 188
    assert scr.rank == 8 and scr.statistic.startswith("8th-highest daily maximum")
    assert not scr.peak_at_domain_edge
    # Without a boundary every receptor is compared — and the stack-top value exceeds.
    (raw,) = d.screen_receptors("NOx", recs, boundary=None, grid=grid, settings=air_settings)
    assert raw.max_conc_ug_m3 == 900.0 and raw.exceeds_naaqs and raw.in_property_receptors == 0


def test_a_peak_on_the_grid_edge_is_flagged_as_a_lower_bound(
    air_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fake_run(*_a: object, **_k: object) -> AermodResult:
        recs = (_rec(2500.0, 0.0, 50.0), _rec(1000.0, 0.0, 10.0), _rec(0.0, 0.0, 999.0))
        recs += (_rec(2500.0, 0.0, 5.0, "ANNUAL"),)
        return AermodResult(available=True, pollutant="NOx", receptors=recs)

    monkeypatch.setattr(d, "run_aermod", fake_run)
    res = d.run_dispersion(pollutant="NOx", settings=air_settings)
    assert res is not None and res.available and res.ambient_boundary is not None
    one = next(s for s in res.screens if s.averaging_period == "1")
    assert one.max_conc_ug_m3 == 50.0 and one.peak_at_domain_edge
    assert one.in_property_max_ug_m3 == 999.0 and res.any_naaqs_exceeded is False
    assert any("outer ring" in c and "lower bound" in c for c in res.caveats)
    assert any(c.startswith("Ambient air starts at the facility parcel line") for c in res.caveats)
    assert any("1 March 2011" in c and "deliberately does not" in c for c in res.caveats)


def test_a_screen_without_parcels_says_it_compared_every_receptor(air_settings: Settings) -> None:
    deck = build_screening_run(pollutant="NOx", ambient=False, settings=air_settings)
    assert deck is not None
    text = " ".join(d.screening_caveats(deck, "NOx"))
    assert "No ambient-air boundary" in text and "biases it HIGH" in text


def test_the_field_keeps_grid_nodes_and_drops_off_grid_fenceline_receptors() -> None:
    grid = ReceptorGrid.centered(half_extent_m=500.0, spacing_m=100.0)
    assert _on_node(grid, -500.0, 300.0) and _on_node(grid, 0.0, 0.0)
    assert not _on_node(grid, 286.3, -964.0) and not _on_node(grid, 50.0, 0.0)


# --- CodeRabbit on #2233 -----------------------------------------------------------------------


def test_a_tie_at_the_maximum_on_the_edge_still_flags_the_edge(air_settings: Settings) -> None:
    # max() keeps the first of equal values; an interior receptor listed first must not hide an
    # edge receptor carrying the same peak.
    grid = ReceptorGrid.centered(half_extent_m=2500.0, spacing_m=100.0)
    recs = [_rec(-2400.0, 0.0, 50.0), _rec(2500.0, 0.0, 50.0), _rec(0.0, 1000.0, 10.0)]
    (scr,) = d.screen_receptors("NOx", recs, boundary=None, grid=grid, settings=air_settings)
    assert scr.peak_at_domain_edge
    assert (scr.peak_x_m, scr.peak_y_m) == (-2400.0, 0.0)  # the reported location is unchanged


def test_ranks_follow_only_the_requested_periods(air_settings: Settings) -> None:
    deck = build_screening_run(
        pollutant="NOx", averaging_periods=("ANNUAL",), settings=air_settings
    )
    assert deck is not None and deck.ranks == {} and deck.years_averaged == {"ANNUAL": 1}
    assert "OU RECTABLE  ALLAVE  FIRST" in deck.inp_text
    assert "rank" not in d._statistic_caveat(deck, "NOx").split("(")[1].split(")")[0]


def test_the_averaging_claim_is_made_only_for_forms_that_average_years(
    air_settings: Settings,
) -> None:
    years = {
        (s.pollutant, str(s.averaging_period)): s.years_averaged
        for s in d.load_naaqs(settings=air_settings)
    }
    assert years == {
        ("NOx", "1"): 3, ("NOx", "ANNUAL"): 1, ("CO", "1"): 1, ("CO", "8"): 1,
        ("PM10", "24"): 3, ("PM2.5", "24"): 3, ("PM2.5", "ANNUAL"): 3, ("SO2", "1"): 3,
        ("SO2", "3"): 1,
    }  # fmt: skip
    co = build_screening_run(pollutant="CO", averaging_periods=("1", "8"), settings=air_settings)
    assert co is not None and co.years_averaged == {"1": 1, "8": 1}
    text = d._statistic_caveat(co, "CO")
    assert "3 years" not in text and "the period each requested form covers" in text
    nox = build_screening_run(pollutant="NOx", settings=air_settings)
    assert nox is not None
    text = d._statistic_caveat(nox, "NOx")
    assert "the 1-hr form averages over 3 years" in text and "ANNUAL" not in text.split(";")[1]
