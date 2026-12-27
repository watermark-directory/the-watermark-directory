# Violet Township · Fairfield (violet-township) — hydrology connector outputs

Per-site hydrology reference data for the Violet Township watershed point (basin: scioto), keyed to
this site's `SiteProfile` in `watermark.sites`. Nothing here is fabricated; regenerate, don't
hand-edit.

## Source

- `nasa-power-climatology.yaml`: NASA POWER climate normals (climatology point API) at the Census
  county-subdivision centroid, pulled 2026-12-26.

## Known gaps & caveats

- Only the climatology has been pulled, at registration (#2503). `watermark onboard violet-township`
  has not been run, so the NOAA Atlas-14 storm depths and the rest of the floor are missing.
- Review every value against its source before promotion.

## Regenerate

`watermark --site violet-township nasa-power --write`
