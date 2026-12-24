"""Groundwater-drawdown screen -- analytic sanity + the Allen dewatering outcome (hermetic).

Runs on the committed Allen census + literature aquifer table; no network. Guards the Theis
math, the scenario provenance discipline (Q is [inference], the cone is bracketed), and the
headline outcome: a hyperscale groundwater pumping stress dewaters the limestone aquifer.
"""

from __future__ import annotations

from collections.abc import Callable
from math import isclose
from pathlib import Path

import pytest

from watermark.config import Settings
from watermark.hydrology import drawdown as dd
from watermark.hydrology.aquifer import AquiferParameters, compute_aquifer_parameters
from watermark.hydrology.connectors import ohio_waterwells as oww

REPO = Path(__file__).resolve().parents[1]
ALLEN_CSV = REPO / "data" / "reference" / "ohio-waterwells" / "allen.csv"


def _params(hydro_settings: Settings):
    inv = oww.read_inventory(ALLEN_CSV, settings=hydro_settings)
    return compute_aquifer_parameters(inv, settings=hydro_settings), inv


def _site_scenario(params: AquiferParameters, settings: Settings) -> dd.DrawdownScenario:
    scen = dd.site_cooling_makeup_scenario(params, settings=settings)
    assert scen is not None
    return scen


# --- pure analytic ----------------------------------------------------------------------


def test_mgd_conversion() -> None:
    assert isclose(dd.mgd_to_ft3_day(1.0), 133680.6, rel_tol=1e-4)


def test_well_function_matches_known_values() -> None:
    """W(u) = E1(u) against canonical tabulated exponential-integral values."""
    assert isclose(dd.well_function(0.1), 1.822924, rel_tol=1e-5)
    assert isclose(dd.well_function(1.0), 0.219384, rel_tol=1e-4)
    assert isclose(dd.well_function(2.0), 0.048901, rel_tol=1e-3)
    assert dd.well_function(0.0) == 0.0


def test_theis_matches_definition() -> None:
    """s = Q/(4*pi*T) * W(u), u = r^2 S / (4 T t)."""
    q, t, s, r, days = 100_000.0, 500.0, 1e-3, 100.0, 10.0
    u = (r * r * s) / (4.0 * t * days)
    expected = q / (4.0 * 3.141592653589793 * t) * dd.well_function(u)
    assert isclose(dd.theis_drawdown(q, t, s, r, days), expected, rel_tol=1e-12)


def test_theis_monotonic_in_radius_and_rate() -> None:
    kw = {"t_ft2_day": 500.0, "storativity": 1e-3, "t_days": 30.0}
    near = dd.theis_drawdown(100_000.0, r_ft=50.0, **kw)
    far = dd.theis_drawdown(100_000.0, r_ft=5000.0, **kw)
    assert near > far > 0  # drawdown decreases with distance
    more = dd.theis_drawdown(200_000.0, r_ft=50.0, **kw)
    assert more > near  # ... and increases with pumping rate


def test_theis_degenerate_inputs_are_zero() -> None:
    assert dd.theis_drawdown(0.0, 500.0, 1e-3, 100.0, 10.0) == 0.0
    assert dd.theis_drawdown(1e5, 500.0, 1e-3, 100.0, 0.0) == 0.0


def test_radius_of_influence_formula() -> None:
    t, s, days = 141.0, 5e-4, 365.0
    assert isclose(
        dd.radius_of_influence_ft(t, s, days), (2.25 * t * days / s) ** 0.5, rel_tol=1e-9
    )


def test_cooper_jacob_declines_to_zero_at_r0() -> None:
    """Cooper-Jacob reaches exactly 0 at the radius of influence and is floored beyond it."""
    t, s, days = 141.0, 5e-4, 365.0
    q = dd.mgd_to_ft3_day(3.92)
    r0 = dd.radius_of_influence_ft(t, s, days)
    assert dd.cooper_jacob_drawdown(q, t, s, r0, days) == 0.0  # zero at r0 (log argument = 1)
    assert dd.cooper_jacob_drawdown(q, t, s, r0 * 2, days) == 0.0  # floored beyond r0
    near = dd.cooper_jacob_drawdown(q, t, s, r0 * 0.1, days)
    far = dd.cooper_jacob_drawdown(q, t, s, r0 * 0.9, days)
    assert near > far > 0  # declines with radius


# --- scenario provenance ----------------------------------------------------------------


def test_scenario_pumping_is_an_assumption_bracketed_when_given(hydro_settings: Settings) -> None:
    params, _ = _params(hydro_settings)
    scen = dd.cooling_makeup_scenario(params, makeup_mgd=3.92, low_mgd=2.6, high_mgd=5.2)
    q = scen.pumping_mgd
    assert q.source == "assumption"  # [inference], never documented
    assert q.has_range and q.low is not None and q.low <= q.value <= q.high  # band only when given
    assert "SURFACE water" in q.citation and "[open]" in q.citation


def test_site_scenario_resolves_makeup_from_cooling_basis(hydro_settings: Settings) -> None:
    """The site scenario pulls makeup from the active site's cooling basis — no baked-in value."""
    params, _ = _params(hydro_settings)
    scen = dd.site_cooling_makeup_scenario(params, settings=hydro_settings)
    assert scen is not None
    q = scen.pumping_mgd
    assert q.value == 3.92 and q.source == "assumption"  # Lima's derived cooling makeup
    assert not q.has_range  # the committed makeup carries no uncertainty band (none fabricated)


# --- the Allen outcome ------------------------------------------------------------------


def test_allen_limestone_dewaters(hydro_settings: Settings) -> None:
    params, inv = _params(hydro_settings)
    r = dd.compute_drawdown(
        params,
        _site_scenario(params, hydro_settings),
        inventory=inv,
        campus_lat=40.797,
        campus_lon=-84.123,
    )
    assert r.material == "LIMESTONE"
    assert r.dewaters is True and r.sustainable is False
    # Apex drawdown is CAPPED at the saturated thickness (not an unphysical number).
    assert r.drawdown_at_well_ft.value == r.saturated_thickness_ft
    assert r.drawdown_at_well_ft.source == "derived"
    assert r.tag == "inference"
    # The whole cone bracket stays at or below the saturated thickness.
    assert r.drawdown_at_well_ft.high_or_value <= r.saturated_thickness_ft
    # Domestic wells fall within a multi-thousand-foot radius of influence.
    assert r.affected_domestic_wells and r.affected_domestic_wells > 0
    assert r.radius_of_influence_ft.value > 1000


def test_affected_count_grows_with_radius(hydro_settings: Settings) -> None:
    _, inv = _params(hydro_settings)
    near = dd._count_affected_domestic(inv, lat=40.797, lon=-84.123, radius_ft=500.0)
    far = dd._count_affected_domestic(inv, lat=40.797, lon=-84.123, radius_ft=50_000.0)
    assert far >= near
    assert far > 0


def test_dewatering_finding_is_surfaced(hydro_settings: Settings) -> None:
    params, inv = _params(hydro_settings)
    r = dd.compute_drawdown(
        params,
        _site_scenario(params, hydro_settings),
        inventory=inv,
        campus_lat=40.797,
        campus_lon=-84.123,
    )
    cap = next(f for f in dd.drawdown_findings(r) if f.check == "drawdown-aquifer-capacity")
    assert cap.ok is False  # cannot sustain
    # The verdict is the CENTRAL cone, which is what the `dewaters` field has always declared
    # itself to be (#1997). Keyed on the bracket's deep end it fired for almost any rate in a
    # low-transmissivity aquifer — Sidney's contracted 0.0126 MGD published `dewaters: true`
    # off a central cone of 8.3 ft against 116 ft of thickness. Lima earns the verdict on its
    # central cone, so its finding is unchanged; that is the check on the change.
    assert "DEWATERS the aquifer" in cap.detail and "municipal surface water" in cap.detail
    assert "CENTRAL cone" in cap.detail


def test_sustainable_scenario_does_not_dewater(hydro_settings: Settings) -> None:
    """A small stress on the high-transmissivity gravel aquifer yields a finite cone."""
    params, _ = _params(hydro_settings)
    scen = dd.cooling_makeup_scenario(
        params, makeup_mgd=0.05, low_mgd=0.02, high_mgd=0.1, material="GRAVEL"
    )
    r = dd.compute_drawdown(params, scen)
    assert r.material == "GRAVEL" and r.dewaters is False and r.sustainable is True
    assert 0.0 < r.drawdown_at_well_ft.value < (r.saturated_thickness_ft or 1e9)


def test_load_drawdown_via_active_profile(hydro_settings: Settings) -> None:
    r = dd.load_drawdown(settings=hydro_settings)
    assert r is not None and r.county == "Allen"
    assert r.dewaters is True  # Lima -> Allen limestone, cooling-makeup scenario
    assert len(r.profile) > 2  # a cone profile for the AquiferSection figure


def test_a_same_named_county_in_another_state_gets_no_census(
    hydro_settings_for: Callable[[str], Settings],
) -> None:
    # Fort Wayne is in Allen County, INDIANA. Resolved on the county name alone it read Lima's
    # Allen County, OHIO well census and published Lima's limestone aquifer (T = 141 ft^2/day,
    # 47 ft saturated, "dewaters") as its own groundwater screen. No census, no screen.
    from watermark.hydrology.aquifer import load_aquifer_parameters, site_census_path

    fort_wayne = hydro_settings_for("fort-wayne")
    assert site_census_path(fort_wayne) is None
    assert load_aquifer_parameters(settings=fort_wayne) is None
    assert dd.load_drawdown(settings=fort_wayne) is None
    # The Ohio sites that own a census still resolve it, each to its own county.
    assert site_census_path(hydro_settings_for("lima")).name == "allen.csv"  # type: ignore[union-attr]
    sidney = dd.load_drawdown(settings=hydro_settings_for("sidney"))
    assert sidney is not None and sidney.county == "Shelby"


# The sites whose record gives the default scenario nothing to pump, one per reason.
_NO_STRESS = {
    "columbus": "no disclosed facility",
    "wpafb": "a federal enclave: cooling archetype `off`",
    "van-wert": "a sealed dry loop: makeup ~0",
    "findlay": "method undisclosed and no stated makeup: only the bracket envelope",
    "west-union": "method disclosed, IT load still open: the basis cannot be derived",
    "wilmington": "method disclosed, load a screening bracket: the stress would be one too",
}


@pytest.mark.parametrize("slug", list(_NO_STRESS), ids=list(_NO_STRESS))
def test_a_county_census_alone_ships_no_drawdown_screen(
    slug: str,
    hydro_settings: Settings,
    hydro_settings_for: Callable[[str], Settings],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Committing a county's census used to publish this screen for every site in the county.
    # Columbus (no campus) shipped a cone around "the campus" at 0 MGD; Van Wert's dry loop
    # shipped 204 "affected" wells around a field pumping nothing and turned its groundwater
    # chapter from `gap` to `data`; Findlay would have screened an upper-bound envelope its own
    # basis labels "NOT an estimate"; West Union raised and took the export down; Wilmington
    # read "the aquifer cannot sustain this rate" at 1.86 MGD derived from a load its own
    # citation calls "NOT a disclosure". Each site is handed a census here, as though its
    # county's were committed, and each gets no screen.
    from watermark.hydrology import aquifer

    params, stand_in = _params(hydro_settings)
    monkeypatch.setattr(aquifer, "load_site_census", lambda _settings: stand_in)
    settings = hydro_settings_for(slug)

    assert aquifer.load_aquifer_parameters(settings=settings) is not None  # the census is read
    assert dd.site_cooling_makeup_scenario(params, settings=settings) is None
    assert dd.load_drawdown(settings=settings) is None
    # A sensitivity sweep is the caller's own figure, labelled as one, and still runs.
    sweep = dd.site_cooling_makeup_scenario(params, settings=settings, makeup_mgd=1.0)
    assert sweep is not None and "sensitivity override" in sweep.pumping_mgd.citation


def test_a_stated_makeup_is_screened_though_the_method_is_undisclosed(
    hydro_settings: Settings, hydro_settings_for: Callable[[str], Settings]
) -> None:
    # Sidney's cooling method is `unknown`, the same archetype as Findlay's. What separates them
    # is that Sidney's makeup is on the record, so the method test must not reach it.
    params, _ = _params(hydro_settings)
    scen = dd.site_cooling_makeup_scenario(params, settings=hydro_settings_for("sidney"))
    assert scen is not None and scen.pumping_mgd.value == 0.0126
    assert "STATED on the record" in scen.pumping_mgd.citation


def test_every_shipped_drawdown_screen_pumps_a_figure_the_record_stands_behind(
    hydro_settings_for: Callable[[str], Settings],
) -> None:
    # Over whichever counties are committed: no registered site raises, and a site that ships
    # a screen pumps more than zero, from a stated makeup or from a disclosed method applied to
    # a load an instrument states.
    from watermark.hydrology.cooling import derive_cooling_basis
    from watermark.hydrology.scenario import _stated_cooling_account
    from watermark.sites import SITES

    shipped = []
    for slug in SITES:
        settings = hydro_settings_for(slug)
        result = dd.load_drawdown(settings=settings)
        if result is None:
            continue
        shipped.append(slug)
        assert result.scenario.pumping_mgd.value > 0, slug
        if _stated_cooling_account(settings) is None:
            assert derive_cooling_basis(settings).headline_makeup() is not None, slug
            facility = SITES[slug].facility
            assert facility is not None and facility.it_load_grounding in dd._INSTRUMENT_LOAD, slug
    assert {"lima", "sidney"} <= set(shipped)


def test_every_registered_site_opens_only_its_own_countys_census(
    hydro_settings_for: Callable[[str], Settings], monkeypatch: pytest.MonkeyPatch
) -> None:
    # The four census readers (aquifer, drawdown, dewatering, the map layer), run for EVERY
    # registered site with the file opens recorded. A site outside Ohio opens nothing; an Ohio site
    # opens only the file named for its own county, and every row in it is that county's.
    from watermark.hydrology import aquifer, dewatering
    from watermark.site import gismap
    from watermark.sites import SITES

    opened: dict[str, set[str]] = {}
    active: list[str] = []
    read_inventory = oww.read_inventory

    def recording(path: Path, *, settings: Settings | None = None) -> oww.WaterWellInventory:
        opened.setdefault(active[-1], set()).add(path.name)
        return read_inventory(path, settings=settings)

    monkeypatch.setattr(oww, "read_inventory", recording)
    for slug, profile in SITES.items():
        active.append(slug)
        settings = hydro_settings_for(slug)
        census = aquifer.load_site_census(settings)
        aquifer.load_aquifer_parameters(settings=settings)
        dd.load_drawdown(settings=settings)
        dewatering.load_dewatering_impact(asof=dewatering.DATASET_ASOF, settings=settings)
        gismap.export_dewatering_geo(settings)
        if not profile.rsei_fips.startswith(oww.OHIO_STATE_FIPS):
            assert census is None, f"{slug} is outside Ohio and read an Ohio DNR census"
            assert slug not in opened, f"{slug} opened {opened[slug]}"
        elif census is not None:
            own = oww.county_slug(profile.county_name)
            assert opened[slug] == {f"{own}.csv"}
            assert {oww.county_slug(w.county or "") for w in census.wells} == {own}

    assert "fort-wayne" not in opened  # Allen County, IN: never Lima's allen.csv
    assert opened["lima"] == {"allen.csv"}
    assert opened["sidney"] == {"shelby.csv"}


def test_no_bare_county_name_is_shared_across_states() -> None:
    # The census files are named for the bare county, so two sites collide exactly when their
    # counties share a name. Within one state that is the same county; across states it is two.
    # Today the only cross-state pair is Allen (Lima, OH / Fort Wayne, IN), which the FIPS gate
    # separates. A second one is not a failure of this test's subject, but it must be looked at:
    # every dataset named by county alone has to be re-checked for it.
    from watermark.sites import SITES

    states_by_county: dict[str, set[str]] = {}
    for profile in SITES.values():
        states_by_county.setdefault(oww.county_slug(profile.county_name), set()).add(
            profile.rsei_fips[:2]
        )
    shared = {county for county, states in states_by_county.items() if len(states) > 1}
    assert shared == {"allen"}


@pytest.mark.parametrize(
    "rows_from",
    [("shelby.csv",), ("allen.csv", "shelby.csv")],
    ids=["another-county", "two-counties"],
)
def test_a_census_whose_rows_are_not_the_sites_county_is_not_read(
    rows_from: tuple[str, ...], tmp_path: Path
) -> None:
    # The FIPS gate picks the file; this pins that the file is what its name says. Lima's
    # `allen.csv` filled with Shelby County's wells (or with both counties') is not Lima's record.
    from watermark.hydrology.aquifer import load_aquifer_parameters, load_site_census

    lines: list[str] = []
    for name in rows_from:
        header, *rows = (ALLEN_CSV.parent / name).read_text(encoding="utf-8").splitlines()
        lines += [header] * (not lines) + rows[:25]
    census = tmp_path / "reference" / "ohio-waterwells" / "allen.csv"
    census.parent.mkdir(parents=True)
    census.write_text("\n".join(lines) + "\n", encoding="utf-8")

    lima = Settings(data_dir=tmp_path, site="lima", hydro_offline=True)
    assert load_site_census(lima) is None
    assert load_aquifer_parameters(settings=lima) is None
    assert dd.load_drawdown(settings=lima) is None


def test_profile_is_a_declining_cone_capped_only_near_the_well(hydro_settings: Settings) -> None:
    """The cone profile declines with radius (Cooper-Jacob) and reaches 0 at r0, capped near the well."""
    r = dd.load_drawdown(settings=hydro_settings)
    assert r is not None and r.saturated_thickness_ft is not None
    vals = [p.drawdown_ft for p in r.profile]
    assert all(vals[i] >= vals[i + 1] for i in range(len(vals) - 1))  # monotonic non-increasing
    assert vals[0] == r.saturated_thickness_ft  # near field dewatered → capped at b, not above
    assert vals[-1] == 0.0  # declines to zero at the radius of influence
    assert vals[0] > vals[-1]  # a genuine cone, not a flat line


def test_absent_material_raises_not_silent_dominant(hydro_settings: Settings) -> None:
    """A scenario naming an absent material raises -- never silently uses the dominant one."""
    params, _ = _params(hydro_settings)
    scen = dd.cooling_makeup_scenario(
        params, makeup_mgd=1.0, low_mgd=None, high_mgd=None, material="SANDSTONE"
    )
    with pytest.raises(ValueError, match="not present"):
        dd.compute_drawdown(params, scen)


def test_drawdown_cli_completes(hydro_settings: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    """End-to-end CLI: the command runs to exit 0 with no formatting errors on both branches.

    (A ``saturated_thickness_ft is None`` result is unreachable via the API -- transmissivity and
    thickness are coupled in ``aquifer.py`` and ``compute_drawdown`` raises when T is None -- so the
    CLI's None guard is exercised by construction, not through a real screen. Both real branches --
    the site-default dewatering path and a sustainable override with a real thickness -- are run.)
    """
    from typer.testing import CliRunner

    import watermark.cli.hydrology as cli_hydro
    from watermark.cli import app

    monkeypatch.setattr(cli_hydro, "get_settings", lambda: hydro_settings)
    runner = CliRunner()
    dewater = runner.invoke(app, ["drawdown"])  # site cooling makeup -> Allen limestone dewaters
    assert dewater.exit_code == 0, dewater.output
    assert "DEWATERS" in dewater.output
    sustainable = runner.invoke(app, ["drawdown", "--makeup-mgd", "0.05", "--material", "GRAVEL"])
    assert sustainable.exit_code == 0, sustainable.output
