# Hamilton · Middletown (hamilton-middletown) — hydrology connector outputs

Per-site onboarding tree for the Hamilton · Middletown watershed point (basin: great-miami), scaffolded by `watermark onboard hamilton-middletown` (#326). Values come from the portable reach connectors keyed to this site's `SiteProfile` in `watermark.sites` — nothing here is fabricated; regenerate, don't hand-edit.

## Source

`watermark onboard hamilton-middletown` over the Hamilton · Middletown `SiteProfile` (reach connectors: NWIS / NOAA Atlas-14 / SSURGO / NASA-POWER).

## Known gaps & caveats

- Onboarding seed — **review every value against a cited source before promotion** (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`; parity-gated).
- County/City parcel & zoning GIS is jurisdiction-specific and is **not** populated by the portable reach connectors — it needs a per-jurisdiction connector (see `docs/onboarding.md`).

## Low flows at this site's gauges

`low-flow-7q10.site-gages.derived.yaml` — a **derived** log-Pearson III 7Q10 at each USGS gauge on the Hamilton-Middletown `SiteProfile` (`nwis_sites`), fit over the derivation's fixed 1980-2024 window from the NWIS daily record. These are values **at the gauge**: not Ohio EPA's design low flow at any outfall, and never read by the basin screen.

- `03274000` Great Miami River at Hamilton OH — **407.67 cfs**, 44 climatic years, 1980-2024.
- `03272100` Great Miami River at Middletown OH — **361.58 cfs**, 29 climatic years; the
  gauge's record starts 1994-10-01, so this fit is shorter than the others.

No **cited** design low flow exists at either municipal outfall. Still open (#469): the
committed Hamilton WRF (1PE00002) and Middletown WWTP (1PE00003) permits bind no fact sheet, so
neither states a 7Q10. The Middletown Works industrial permit (OH0009997, Ohio EPA 1ID00001*ND)
and its fact sheet are now committed (#2372): outfall 011 discharges to the Great Miami at RM 51.45
(9.64 MGD average), the rest to Dicks Creek and its North Branch. Its fact sheet states no stream
low flow either, and as an industrial permit it states no design flow, so ECHO's nulls stand; the
receivers are recorded beside them by `echo/curation/great-miami-wwtp.receiving-water.yaml`.

Regenerate: `watermark --site hamilton-middletown derive-low-flows --site-gauges`.

## Regenerate

`watermark onboard hamilton-middletown`  (or the per-connector commands, with the site selected: `watermark --site hamilton-middletown derive-low-flows`, `watermark --site hamilton-middletown nasa-power --write`, etc.)
