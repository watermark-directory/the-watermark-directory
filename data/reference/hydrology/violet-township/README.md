# Violet Township · Fairfield (violet-township) — hydrology connector outputs

Per-site hydrology reference data for the Violet Township watershed point (basin: scioto), keyed to
this site's `SiteProfile` in `watermark.sites`. Nothing here is fabricated; regenerate, don't
hand-edit.

## Source

- `nasa-power-climatology.yaml`: NASA POWER climate normals (climatology point API) at the Census
  county-subdivision centroid, pulled 2026-12-26.

## Known gaps & caveats

- Review every value against its source before promotion.

## Regenerate

`watermark --site violet-township nasa-power --write`

## Design storms

[NOAA Atlas 14 depths](atlas14-corridor-ddf.yaml) use the same point as the
[USGS boundaries](../../violet-township/README.md). Regenerate with `uv run watermark onboard violet-township`.
