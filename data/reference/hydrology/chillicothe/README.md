# Chillicothe · Ross (chillicothe) — hydrology connector outputs

Per-site hydrology reference data for the Chillicothe watershed point (basin: scioto), keyed to
this site's `SiteProfile` in `watermark.sites`. Nothing here is fabricated; regenerate, don't
hand-edit.

## Source

- `nasa-power-climatology.yaml`: NASA POWER climate normals (climatology point API) at the Census
  place centroid, pulled 2026-12-28.

## Known gaps & caveats

- Only the climatology has been pulled, at registration (#2557). `watermark onboard chillicothe`
  has not been run, so the NOAA Atlas-14 storm depths and the rest of the floor are missing.
- The point is the city centroid, in HUC-8 05060002 Lower Scioto. The former paper mill's outfall
  is on Paint Creek, in HUC-8 05060003.
- Review every value against its source before promotion.

## Regenerate

`watermark --site chillicothe nasa-power --write`
