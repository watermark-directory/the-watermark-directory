"""The Ohio EPA discovery paths refuse a site that is not in Ohio.

Each of them reduces the profile's ``county_name`` to a bare county before it searches, and a
county name is not unique across states: Fort Wayne sits in Allen County, **Indiana**, and
searches as the same ``ALLEN`` as Lima's Allen County, Ohio. Ungated, a discovery run for Fort
Wayne returns Lima's permits labelled as Fort Wayne's, one ``fetch`` away from
``data/documents/oepa/fort-wayne/``.

Hermetic: every search entrypoint is replaced, so a test that reaches the network fails loudly
rather than quietly passing on a cache hit.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import click
import pytest
from typer.testing import CliRunner

from watermark.agent.tools import discover_oepa_permits
from watermark.cli import app
from watermark.config import Settings
from watermark.oepa import not_ohio_notice, site_in_ohio
from watermark.oepa.discovery import _echo_reference_ids
from watermark.oepa.portal import PortalSweep
from watermark.sites import SITES

runner = CliRunner()


def _flat(output: str) -> str:
    """CLI output with its colour codes, the usage-error box and its line wraps removed.

    The colour codes matter: under CI's forced colour rich styles an option name inside the
    message, which puts an escape sequence in the middle of ``--county``.
    """
    return " ".join(click.unstyle(output).replace("│", " ").split())


def _no_search(*_a: Any, **_k: Any) -> Any:
    raise AssertionError("a refused site must not reach the search")


@pytest.fixture
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fail any call that would leave the process, whichever path reaches it."""
    monkeypatch.setattr("watermark.oepa.discovery.serper_search", _no_search)
    monkeypatch.setattr("watermark.oepa.discovery.httpx.head", _no_search)
    monkeypatch.setattr("watermark.oepa.portal._live_search", _no_search)


# --- the predicate -----------------------------------------------------------------------


def test_fort_wayne_is_not_in_ohio_and_lima_is() -> None:
    assert not site_in_ohio(SITES["fort-wayne"])
    assert site_in_ohio(SITES["lima"])


def test_the_two_state_keys_agree_for_every_registered_site() -> None:
    """``watermark water-wells`` gates on ``gnis_default_state``; this gate reads the county FIPS.

    Both are a site's state, written in two fields. If a profile ever sets one without the
    other, an Ohio-only pull would be refused by one command and run by the next.
    """
    disagree = sorted(
        slug for slug, p in SITES.items() if site_in_ohio(p) != (p.gnis_default_state == "OH")
    )
    assert disagree == []


def test_the_notice_names_the_site_and_its_state() -> None:
    notice = not_ohio_notice(SITES["fort-wayne"])
    assert "'fort-wayne'" in notice
    assert "Allen County, IN" in notice


# --- watermark oepa discover -------------------------------------------------------------


@pytest.mark.usefixtures("no_network")
def test_discover_refuses_fort_wayne_before_searching(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("watermark.oepa.discovery.discover_dam_documents", _no_search)
    result = runner.invoke(app, ["oepa", "discover", "fort-wayne"])
    assert result.exit_code == 2, result.output
    out = _flat(result.output)
    assert "'fort-wayne'" in out
    assert "Allen County, IN" in out


@pytest.mark.usefixtures("no_network")
def test_discover_still_runs_for_lima_offline() -> None:
    result = runner.invoke(app, ["oepa", "discover", "lima", "--offline"])
    assert result.exit_code == 0, result.output
    assert "0 result(s)" in _flat(result.output)


# --- watermark oepa portal ---------------------------------------------------------------


class _SweepSpy:
    """Stands in for ``sweep_portal``: records what it was asked, returns an empty sweep."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def __call__(self, **kwargs: Any) -> PortalSweep:
        self.calls.append(kwargs)
        return PortalSweep(docs=[], total_pages=0, pages_walked=0, rows_served=0, truncated=False)


@pytest.mark.usefixtures("no_network")
def test_portal_site_refuses_fort_wayne_before_sweeping(monkeypatch: pytest.MonkeyPatch) -> None:
    spy = _SweepSpy()
    monkeypatch.setattr("watermark.oepa.portal.sweep_portal", spy)
    result = runner.invoke(app, ["oepa", "portal", "--site", "fort-wayne"])
    assert result.exit_code == 2, result.output
    out = _flat(result.output)
    assert "'fort-wayne'" in out
    assert "Allen County, IN" in out
    assert "--county" in out
    assert spy.calls == []


@pytest.mark.usefixtures("no_network")
def test_portal_site_still_sweeps_lima_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    spy = _SweepSpy()
    monkeypatch.setattr("watermark.oepa.portal.sweep_portal", spy)
    result = runner.invoke(app, ["oepa", "portal", "--site", "lima", "--offline"])
    assert result.exit_code == 0, result.output
    assert [c["county"] for c in spy.calls] == ["ALLEN"]
    assert spy.calls[0]["settings"].civic_offline


@pytest.mark.usefixtures("no_network")
def test_an_explicit_county_is_never_second_guessed(monkeypatch: pytest.MonkeyPatch) -> None:
    """``--county ALLEN`` is the operator naming an Ohio county; no profile is consulted."""
    spy = _SweepSpy()
    monkeypatch.setattr("watermark.oepa.portal.sweep_portal", spy)
    result = runner.invoke(app, ["oepa", "portal", "--county", "ALLEN", "--offline"])
    assert result.exit_code == 0, result.output
    assert [c["county"] for c in spy.calls] == ["ALLEN"]


# --- the agent tool ----------------------------------------------------------------------


def _tool_text(settings: Settings, monkeypatch: pytest.MonkeyPatch) -> str:
    monkeypatch.setattr("watermark.agent.tools.get_settings", lambda: settings)
    result = asyncio.run(discover_oepa_permits.handler({}))
    return str(result["content"][0]["text"])


@pytest.mark.usefixtures("no_network")
def test_the_agent_tool_declines_fort_wayne_in_plain_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("watermark.oepa.discovery.discover_dam_documents", _no_search)
    text = _tool_text(Settings(site="fort-wayne"), monkeypatch)
    assert text.startswith("[discover_oepa_permits]")
    assert "'fort-wayne'" in text
    assert "Allen County, IN" in text
    assert "No search was run" in text


@pytest.mark.usefixtures("no_network")
def test_the_agent_tool_still_runs_for_lima_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    text = _tool_text(Settings(site="lima", civic_offline=True), monkeypatch)
    assert "No DAM documents found for 'lima'" in text


# --- the ECHO reference filter -----------------------------------------------------------

_BASIN_ROWS = """\
facilities:
  - {npdes_id: OH0026069, name: LIMA WWTP, county: ALLEN}
  - {npdes_id: OH0020001, name: AN OHIO VILLAGE WWTP, county: ALLEN COUNTY}
  - {npdes_id: IN0032191, name: FORT WAYNE WWTP, county: ALLEN}
  - {npdes_id: OH0027910, name: VAN WERT WWTP, county: VAN WERT}
"""


def test_echo_reference_ids_keep_only_ohio_issued_permits(tmp_path: Path) -> None:
    """A basin file crosses state lines, and its rows carry no state but the permit id's prefix.

    The committed Maumee inventory lists Fort Wayne's WWTP under the same bare ``ALLEN`` as
    Lima's, so a county filter alone hands an Ohio EPA search an Indiana permit.
    """
    echo = tmp_path / "reference" / "echo"
    echo.mkdir(parents=True)
    (echo / "maumee-wwtp.potw.yaml").write_text(_BASIN_ROWS, encoding="utf-8")

    ids = _echo_reference_ids("maumee", "Allen County", Settings(data_dir=tmp_path))

    assert ids == ["OH0026069", "OH0020001"]
