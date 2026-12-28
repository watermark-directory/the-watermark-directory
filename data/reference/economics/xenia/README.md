# Xenia (xenia) — economics baseline outputs

Per-site onboarding tree for the Xenia watershed point (basin: little-miami), scaffolded by `watermark onboard xenia` (#326). Values come from the portable reach connectors keyed to this site's `SiteProfile` in `watermark.sites` — nothing here is fabricated; regenerate, don't hand-edit.

## Source

`watermark onboard xenia` over the Xenia `SiteProfile` (reach connectors: NWIS / NOAA Atlas-14 / SSURGO / NASA-POWER).

## Known gaps & caveats

- Onboarding seed — **review every value against a cited source before promotion** (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`; parity-gated).
- County/City parcel & zoning GIS is jurisdiction-specific and is **not** populated by the portable reach connectors — it needs a per-jurisdiction connector (see `docs/onboarding.md`).

## Regenerate

`watermark onboard xenia`  (or the per-connector commands, with the site selected: `watermark --site xenia derive-low-flows`, `watermark --site xenia nasa-power --write`, etc.)
