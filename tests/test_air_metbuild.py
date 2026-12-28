"""`watermark air met` — the AERMET meteorology a committed AERMOD run reads.

No test here runs an EPA binary: the suite hides the pinned build (``conftest._no_pinned_aermod``)
and CI has none. What is tested is everything around the binaries — that each control file says
what the site's committed inputs say, that nothing is defaulted, and that the meteorology
committed for a site is the meteorology its record and its inputs describe.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pytest

from watermark.air import metbuild
from watermark.air.aermod import runs
from watermark.air.connectors import aermet, igra, isd
from watermark.air.met_stations import load_met_station_record
from watermark.config import Settings
from watermark.sites import SITES

REPO_ROOT = Path(__file__).resolve().parents[1]
MET_SITES = ("lima", "portsmouth")


def _settings(site: str) -> Settings:
    return Settings(site=site, data_dir=REPO_ROOT / "data")


@pytest.mark.parametrize("site", MET_SITES)
def test_a_sites_met_inputs_state_every_choice(site: str) -> None:
    """The inputs file is the whole statement of the modelling choices, and it agrees with the
    station record: same year, and a tower within a few hundred metres of the ISD position."""
    settings = _settings(site)
    inputs = metbuild.load_met_inputs(settings)
    record = load_met_station_record(settings)
    assert record is not None

    assert inputs.site == site and inputs.year == record.year
    assert abs(inputs.tower.latitude - record.surface.latitude) < 0.005
    assert abs(inputs.tower.longitude - record.surface.longitude) < 0.005
    sc = inputs.surface_characteristics
    assert sc.method == "aersurface-at-met-tower" and sc.standing == "[derived]"
    # Every setting under the method carries a basis a reader can check.
    for basis in (
        inputs.tower.citation,
        inputs.anemometer.citation,
        inputs.ifw.citation,
        sc.decided,
        sc.airport_basis,
        sc.moisture_basis,
        sc.snow_basis,
        sc.arid_basis,
        sc.seasons_basis,
        inputs.aermet.adj_ustar_basis,
        inputs.aermet.one_minute_basis,
    ):
        assert len(basis.strip()) > 15


def test_a_site_without_inputs_is_refused_not_defaulted(tmp_path: Path) -> None:
    settings = Settings(site="lima", data_dir=tmp_path)
    with pytest.raises(metbuild.MetBuildError, match="none is assumed"):
        metbuild.load_met_inputs(settings)


def test_the_build_needs_the_pinned_tools() -> None:
    """Never whatever is on PATH: the output is evidence only as a named version's output."""
    with pytest.raises(metbuild.MetBuildError, match="mise run aermod-build"):
        metbuild.tool("aermet")


def test_aersurface_control_file_follows_the_inputs() -> None:
    inputs = metbuild.load_met_inputs(_settings("lima"))
    text = metbuild.aersurface_control(
        inputs,
        {"land_cover": "lc.tif", "impervious": "imp.tif", "canopy": "can.tif"},
        out_name=metbuild.SFCCHAR_NAME,
    )
    lines = [line.split() for line in text.splitlines() if line.strip()]

    assert ["OPTIONS", "PRIMARY", "ZORAD"] in lines
    assert ["CENTERLL", "40.708060", "-84.021400", "NAD83"] in lines
    assert ["DATAFILE", "NLCD2021", "lc.tif"] in lines
    assert ["DATAFILE", "MPRV2021", "imp.tif"] in lines
    assert ["DATAFILE", "CNPY2021", "can.tif"] in lines
    assert ["ZORADIUS", "1"] in lines
    assert ["CLIMATE", "DRY", "NOSNOW", "NONARID"] in lines
    assert ["FREQ_SECT", "MONTHLY", "12", "AP"] in lines
    sectors = [line for line in lines if line[0] == "SECTOR"]
    assert len(sectors) == 12
    assert sectors[0][1:] == ["1", "0.00", "30.00"] and sectors[-1][1:] == [
        "12",
        "330.00",
        "360.00",
    ]
    # No continuous snow cover → the no-snow winter category; AERSURFACE's default months.
    assert ["SEASON", "WINTERNS", "12", "1", "2"] in lines
    assert ["SEASON", "AUTUMN", "9", "10", "11"] in lines
    # The table AERMET includes must not be AERSURFACE's own `<control>.out` echo file.
    assert ["SFCCHAR", "aersurface-sfcchar.txt"] in lines


def test_snow_and_non_airport_change_the_keywords() -> None:
    inputs = metbuild.load_met_inputs(_settings("lima"))
    sc = inputs.surface_characteristics.model_copy(update={"snow": True, "airport": False})
    text = metbuild.aersurface_control(
        inputs.model_copy(update={"surface_characteristics": sc}),
        {"land_cover": "a", "impervious": "b", "canopy": "c"},
        out_name="x",
    )
    assert "CLIMATE    DRY  SNOW  NONARID" in text
    assert "FREQ_SECT  MONTHLY  12  NONAP" in text
    assert "SEASON     WINTERWS" in text and "WINTERNS" not in text


def test_aerminute_control_file() -> None:
    ifw = metbuild.IceFreeWind(commissioned=dt.date(2006, 9, 19), citation="NWS list")
    text = metbuild.aerminute_control(
        ["a-202301.dat", "a-202302.dat"],
        year=2023,
        ifw=ifw,
        surface_file="724298-04850.ishd",
        stem="aerminute",
    )
    assert "STARTEND  01 2023  12 2023" in text
    assert "IFWGROUP  Y  09 19 2006" in text
    assert "DATAFILE STARTING\na-202301.dat\na-202302.dat\nDATAFILE FINISHED" in text
    assert "SURFDATA STARTING\n724298-04850.ishd\nSURFDATA FINISHED" in text
    assert "HOURFILE  aerminute_hourly.dat" in text

    none = metbuild.IceFreeWind(commissioned=None, citation="not in the list")
    assert "IFWGROUP  N" in metbuild.aerminute_control(
        [], year=2023, ifw=none, surface_file="s", stem="aerminute"
    )


def test_metprep_is_written_only_when_stated(air_settings: Settings, tmp_path: Path) -> None:
    """Stage 2 goes live with a :class:`MetPrep`; the 1-minute file rides the SURFACE pathway
    and the station id drops its leading zero so AERMET's text comparison can match it."""
    surf = isd.fetch_surface(settings=air_settings)
    ua = igra.fetch_upperair(settings=air_settings)
    # A WBAN with a leading zero, which is where AERMET's text comparison goes wrong.
    surf = surf.model_copy(update={"station_id": "724298-04850", "wban": "04850"})

    staged = aermet.write_aermet_inputs(
        surf,
        ua,
        out_dir=tmp_path,
        site_label="lima",
        allow_incomplete=True,
        upperair_elevation_m=322.7,
        metprep=aermet.MetPrep(
            aersurf_file=metbuild.SFCCHAR_NAME,
            nws_wind_height_m=10.05,
            adj_ustar=True,
            asos1min_file="aerminute_hourly.dat",
            thresh_1min_m_s=0.5,
            sfc_name="lima.sfc",
            pfl_name="lima.pfl",
        ),
    )
    text = Path(staged.runstream_path).read_text()
    lines = [line.split() for line in text.splitlines() if line.strip()]

    assert "MERGE" not in text and "\nMETPREP\n" in text
    surface = text[text.index("\nSURFACE\n") : text.index("\nMETPREP\n")]
    assert "ASOS1MIN  aerminute_hourly.dat" in surface
    assert "LOCATION  4850 " in surface and "LOCATION  04850" not in text
    metprep = text[text.index("\nMETPREP\n") :]
    assert ["METHOD", "REFLEVEL", "SUBNWS"] in lines
    assert ["METHOD", "STABLEBL", "ADJ_U*"] in lines
    assert ["NWS_HGT", "WIND", "10.05"] in lines
    assert ["THRESH_1MIN", "0.5"] in lines
    assert ["AERSURF", "aersurface-sfcchar.txt"] in lines
    assert "OUTPUT    lima.sfc" in metprep and "PROFILE   lima.pfl" in metprep


def test_one_nlcd_raster_of_each_kind_or_none(tmp_path: Path) -> None:
    for name in ("2021_R_Land_Cover.tif", "2021_R_Impervious.tif", "2021_R_Canopy.tif"):
        (tmp_path / name).write_bytes(b"")
    (tmp_path / "2019_R_Land_Cover.tif").write_bytes(b"")  # another year is not a candidate
    found = metbuild.find_nlcd(tmp_path, 2021)
    assert found.land_cover.name == "2021_R_Land_Cover.tif"
    assert found.canopy.name == "2021_R_Canopy.tif"

    (tmp_path / "2021_other_Land_Cover.tif").write_bytes(b"")
    with pytest.raises(metbuild.MetBuildError, match="expected one NLCD 2021 land cover"):
        metbuild.find_nlcd(tmp_path, 2021)


@pytest.mark.parametrize("site", sorted(SITES))
def test_committed_meteorology_is_what_its_record_describes(site: str) -> None:
    """Repo guard. Wherever a ``met/`` directory is committed it holds a full year AERMET wrote
    for the record's stations, and a manifest that accounts for it — never a bare pair."""
    settings = _settings(site)
    directory = runs.met_dir(settings)
    if not directory.is_dir():
        pytest.skip("no AERMET output committed for this site")
    record = load_met_station_record(settings)
    assert record is not None
    inputs = metbuild.load_met_inputs(settings)

    sfc, pfl = directory / f"{site}.sfc", directory / f"{site}.pfl"
    assert sfc.is_file() and pfl.is_file()
    header, version, ids = runs.read_sfc_header(sfc)
    assert version, header
    assert ids["SF"].lstrip("0") == record.surface.wban.lstrip("0")
    assert ids["UA"].lstrip("0") == record.upperair.wmo.lstrip("0")
    hours = sfc.read_text().splitlines()[1:]
    assert len(hours) in (8760, 8784)
    assert {line.split()[0] for line in hours} == {str(record.year)}
    # The header states the options the inputs file chose.
    assert ("ADJ_U*" in header) == inputs.aermet.adj_ustar
    assert ("THRESH_1MIN" in header) == inputs.aermet.one_minute_winds

    manifest = runs.load_met_provenance(directory)
    assert manifest is not None and manifest.aermet_version == version
    assert manifest.surface_characteristics.standing == inputs.surface_characteristics.standing
    assert "AERSURFACE at the met tower" in manifest.surface_characteristics.method
    named = {i.name for i in manifest.inputs}
    assert metbuild.SFCCHAR_NAME in named
    table = directory / metbuild.SFCCHAR_NAME
    recorded = next(i for i in manifest.inputs if i.name == metbuild.SFCCHAR_NAME)
    assert runs.sha256_file(table) == recorded.sha256
    # The runstream AERMET ran includes that table and names the pair it wrote.
    runstream = (directory / "aermet.inp").read_text()
    assert f"AERSURF   {metbuild.SFCCHAR_NAME}" in runstream
    assert f"OUTPUT    {site}.sfc" in runstream
