# Xenia (xenia) — hydrology connector outputs

Per-site onboarding tree for the Xenia watershed point (basin: little-miami), scaffolded by `watermark onboard xenia` (#326). Values come from the portable reach connectors keyed to this site's `SiteProfile` in `watermark.sites` — nothing here is fabricated; regenerate, don't hand-edit.

## Source

`watermark onboard xenia` over the Xenia `SiteProfile` (reach connectors: NWIS / NOAA Atlas-14 / SSURGO / NASA-POWER).

## Known gaps & caveats

- Onboarding seed — **review every value against a cited source before promotion** (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`; parity-gated).
- County/City parcel & zoning GIS is jurisdiction-specific and is **not** populated by the portable reach connectors — it needs a per-jurisdiction connector (see `docs/onboarding.md`).

## Low flows at this site's gauges

`low-flow-7q10.site-gages.derived.yaml` — a **derived** log-Pearson III 7Q10 at each USGS gauge on the Xenia `SiteProfile` (`nwis_sites`), fit over the derivation's fixed 1980-2024 window from the NWIS daily record. These are values **at the gauge**: not Ohio EPA's design low flow at any outfall, and never read by the basin screen.

- `03240000` Little Miami River near Oldtown OH — **10.10 cfs**, 44 climatic years, 1980-2024.
- `03241500` Massies Creek at Wilberforce OH — **2.16 cfs**, 44 climatic years, 1980-2024.
- `03242050` Little Miami River near Spring Valley OH — **no value**: 3 complete climatic years
  in the window (the record ends 1983-09-29), under the 20-year floor. This is the only
  registered gauge below the Xenia outfalls, so the reach downstream of them has no derived
  low flow.

The **cited** design low flow at the Ford Road WWTP outfall (11.50 cfs, Ohio EPA fact sheet
1PD00015, Table 12) is in `../low-flow-7q10.yaml`, bound to that permit. Still open (#458): the
Xenia Glady Run WWTP (OH0028207) and Greene County Beavercreek WRRF (OH0025381) permits and fact
sheets are not in the corpus, and ECHO carries no receiving water for either.

Regenerate: `watermark --site xenia derive-low-flows --site-gauges`.

## Regenerate

`watermark onboard xenia`  (or the per-connector commands, with the site selected: `watermark --site xenia derive-low-flows`, `watermark --site xenia nasa-power --write`, etc.)
