"""The permit-basis air commands exit cleanly for a campus with no wired air permit (#1377).

``emissions._permit_path`` refuses a facility-bearing site whose ``air_permit_relpath`` is unset
(it must never resolve another site's permit from the shared extracted tree). Before this guard,
``watermark air dispersion`` / ``air scenarios`` let that refusal escape as a traceback for every
such site — Fort Wayne, Sidney, and Sandusky once its PTI disclosed a fleet — instead of the
"nothing to model" exit the export path takes.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from typer.testing import CliRunner

from watermark.cli import app
from watermark.config import Settings, get_settings
from watermark.sites import SITES

runner = CliRunner()

_UNWIRED = sorted(
    slug
    for slug, p in SITES.items()
    if p.campus is not None and p.campus.genset_count and p.campus.air_permit_relpath is None
)


@pytest.fixture
def _site_scoped(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Keep ``--site <slug>`` from leaking into the rest of the worker's tests.

    The global ``--site`` callback writes ``WATERMARK_SITE`` into ``os.environ`` and primes the
    cached ``get_settings()``. Pre-setting the variable through ``monkeypatch`` makes it restored
    on teardown, and clearing the cache on both sides keeps a peer's ``Settings`` from being what
    the next test resolves.
    """
    monkeypatch.setenv("WATERMARK_SITE", "lima")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_the_guard_has_sites_to_cover() -> None:
    # Sandusky is the case that surfaced this (#1377); if it ever wires its permit the test
    # below keeps covering whichever fleet sites remain unwired.
    assert "sandusky" in _UNWIRED


@pytest.mark.usefixtures("_site_scoped")
@pytest.mark.parametrize("command", [["air", "dispersion"], ["air", "scenarios", "--no-write"]])
@pytest.mark.parametrize("slug", _UNWIRED)
def test_unwired_permit_exits_cleanly(
    slug: str, command: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("watermark.cli.air.get_settings", lambda: Settings(site=slug))
    result = runner.invoke(app, ["--site", slug, *command])
    assert result.exit_code == 0, result.output
    assert not isinstance(result.exception, NotImplementedError)
    assert "No wired air permit" in result.output


@pytest.mark.usefixtures("_site_scoped")
@pytest.mark.parametrize(
    "flags", [["--no2-conversion", "invalid"], ["--pollutant", "not-a-pollutant"]]
)
def test_bad_dispersion_options_still_error_on_an_unwired_site(
    flags: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    # The permit exit must not swallow a usage error: validate first, then decline to model.
    monkeypatch.setattr("watermark.cli.air.get_settings", lambda: Settings(site="sandusky"))
    result = runner.invoke(app, ["--site", "sandusky", "air", "dispersion", *flags])
    assert result.exit_code == 2, result.output
    assert "No wired air permit" not in result.output
