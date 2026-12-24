"""OEPA document acquisition — discovery, portal sweep, and fetch."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from watermark.sites import SiteProfile


def site_in_ohio(profile: SiteProfile) -> bool:
    """Whether Ohio EPA's records can describe this site at all.

    Every site-keyed search in this package reduces the profile's ``county_name`` to a bare
    county ("Allen County, IN" -> "Allen"), and a county name is not unique across states: Fort
    Wayne sits in Allen County, **Indiana**, and searches as the same ``ALLEN`` as Lima's Allen
    County, Ohio. Run for Fort Wayne, a search would return Lima's permits labelled as Fort
    Wayne's. The county FIPS says which state the county is in, so it decides — the same key
    ``ohio_waterwells.census_path`` uses, and one that agrees with ``gnis_default_state`` for
    every registered site (``test_oepa_site_gate`` holds them together).

    Callers refuse a site this returns ``False`` for **before** any search; an operator who
    names an Ohio county explicitly (``oepa portal --county``) is not asked.
    """
    # Imported here: ``watermark.hydrology`` is a heavy package, and this module is on the
    # import path of every ``watermark oepa`` verb.
    from watermark.hydrology.connectors.ohio_waterwells import OHIO_STATE_FIPS

    return profile.rsei_fips.startswith(OHIO_STATE_FIPS)


def not_ohio_notice(profile: SiteProfile) -> str:
    """The one sentence a refused caller shows: which site, and where it actually is."""
    where = profile.county_name or f"state {profile.gnis_default_state}"
    return (
        f"Ohio EPA holds Ohio's permits, but site '{profile.slug}' is in {where} — a search "
        "by its county name would return another state's county of the same name."
    )
