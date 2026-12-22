# Wright-Patterson AFB (wpafb) — hydrology connector outputs

Per-site onboarding tree for the Wright-Patterson AFB watershed point (basin: great-miami), scaffolded by `watermark onboard wpafb` (#326). Values come from the portable reach connectors keyed to this site's `SiteProfile` in `watermark.sites` — nothing here is fabricated; regenerate, don't hand-edit.

## Source

`watermark onboard wpafb` over the Wright-Patterson AFB `SiteProfile` (reach connectors: NWIS / NOAA Atlas-14 / SSURGO / NASA-POWER).

## Known gaps & caveats

- Onboarding seed — **review every value against a cited source before promotion** (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`; parity-gated).
- County/City parcel & zoning GIS is jurisdiction-specific and is **not** populated by the portable reach connectors — it needs a per-jurisdiction connector (see `docs/onboarding.md`).

## Low flows at this site's gauges

`low-flow-7q10.site-gages.derived.yaml` — a **derived** log-Pearson III 7Q10 at each USGS gauge on the WPAFB `SiteProfile` (`nwis_sites`), fit over the derivation's fixed 1980-2024 window from the NWIS daily record. These are values **at the gauge**: not Ohio EPA's design low flow at any outfall, and never read by the basin screen.

- `03270000` Mad River near Dayton OH — **178.05 cfs**, 44 climatic years, 1980-2024.
- `03270500` Great Miami River at Dayton OH — **217.77 cfs**, 44 climatic years, 1980-2024.
- `03263000` Great Miami River at Taylorsville OH — **67.88 cfs**, 44 climatic years, 1980-2024.

No **cited** design low flow exists for any plant on this reach. Still open (#464): the NPDES
fact sheets for Fairborn WRC (OH0025062), Dayton WRF (OH0024881) and Tri-Cities North
(OH0049646) are not in the corpus, and ECHO carries no receiving water for the last two. The
base's own sanitary route is not established by any committed document.

Regenerate: `watermark --site wpafb derive-low-flows --site-gauges`.

## Regenerate

`watermark onboard wpafb`  (or the per-connector commands, with the site selected: `watermark --site wpafb derive-low-flows`, `watermark --site wpafb nasa-power --write`, etc.)
