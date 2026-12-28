# Portsmouth · Green Twp (portsmouth) — hydrology connector outputs

Per-site onboarding tree for the Portsmouth · Green Twp watershed point (basin: scioto), scaffolded by `watermark onboard portsmouth` (#326). Values come from the portable onboard connectors keyed to this site's `SiteProfile` in `watermark.sites` — nothing here is fabricated; regenerate, don't hand-edit.

## Source

`watermark onboard portsmouth` over the Portsmouth · Green Twp `SiteProfile` — USGS NWIS (7Q10) · NOAA Atlas-14 (corridor DDF) · USDA NRCS SSURGO (dominant HSG) · NASA-POWER (climatology).

## Known gaps & caveats

- Onboarding seed — **review every value against a cited source before promotion** (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`; parity-gated).
- County/City parcel & zoning GIS is jurisdiction-specific and is **not** populated by the portable reach connectors — it needs a per-jurisdiction connector (see `docs/onboarding.md`).

## Regenerate

`watermark onboard portsmouth`  (or the per-connector commands, with the site selected: `watermark --site portsmouth derive-low-flows`, `watermark --site portsmouth nasa-power --write`, etc.)
