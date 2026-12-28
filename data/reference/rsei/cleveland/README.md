# Cleveland (cleveland) — RSEI toxics outputs

Per-site onboarding tree for the Cleveland watershed point (basin: cuyahoga), scaffolded by `watermark onboard cleveland` (#326). Values come from the portable onboard connectors keyed to this site's `SiteProfile` in `watermark.sites` — nothing here is fabricated; regenerate, don't hand-edit.

## Source

`watermark onboard cleveland` over the Cleveland `SiteProfile` — EPA RSEI (county toxics release inventory).

## Known gaps & caveats

- Onboarding seed — **review every value against a cited source before promotion** (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`; parity-gated).
- **One upstream county misattribution (#2387 review).** `FALLS STAMPING & WELDING CO`
  (`44222THFLL2900V`, 2900 Vincent St, Cuyahoga Falls) carries FIPS `39035` in RSEI's own facility
  table, so this inventory lists it and counts it in `facility_count`. Its ZIP (44222), address
  and coordinates (41.15 °N) all place it in Summit County. It carries no release years, pounds or
  Score. The plant's live record, `FALLS STAMPING & WELDING` (`4422WFLLSS29VIN`), is correctly
  under FIPS `39153` in the Akron inventory. The connector keys on RSEI's FIPS and BOSC has no
  RSEI curation layer, so the row is left as RSEI publishes it rather than hand-edited.
- County/City parcel & zoning GIS is jurisdiction-specific and is **not** populated by the portable reach connectors — it needs a per-jurisdiction connector (see `docs/onboarding.md`).

## Regenerate

`watermark onboard cleveland` refreshes every connector output; directly: `watermark --site cleveland rsei`.
