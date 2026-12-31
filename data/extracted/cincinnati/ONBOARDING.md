# Onboarding — Cincinnati · Hamilton (cincinnati)

Cincinnati remains a non-selectable tracking site in the Middle Ohio–Laughery basin.
[Tracker #2597](https://github.com/watermark-directory/the-watermark-directory/issues/2597)
covers the city decision and the separate investigation into CIN2.

## Exported baseline · 2026-12-30

The [readiness baseline](https://github.com/watermark-directory/the-watermark-directory/issues/1220)
advanced from `stub` to **`backdrop`**. Reproduce it with
`uv run watermark --site cincinnati export --offline` and inspect
`web/sites/cincinnati/manifest.json` (contract 2.32.0).

| Domain | State | Evidence in the export |
| --- | --- | --- |
| Backdrop | live | All four feeds contain data. See the [county baseline](../../reference/economics/cincinnati/README.md), [RSEI inventory](../../reference/rsei/cincinnati/README.md), and [consumer energy and grid profiles](../../reference/eia/cincinnati/README.md). |
| Facility | absent | No facility is registered in the profile. The grid export leaves load share empty. |
| Places | absent | The two [USGS polygons](../../reference/cincinnati/README.md) describe the city point. No parcel or facility footprint is on file. |
| Record | absent | There are no extracted records. The civic registry is empty. |
| Inquiry | seeded | Method, labor and missing evidence have data. Discharge and power are partial. Assembly and governance remain gaps. |

The basin screen ran but could assess **none of 32** public treatment works.
Of those, 31 lacked an applicable 7Q10 and one lacked a receiving water.
The result leaves dilution unassessed. See the [hydrology notes](../../reference/hydrology/cincinnati/README.md).
The profile check still flags 18 unfilled fields. The review gate below remains open.

## Dimension coverage

- [ ] **Hydrology** — onboard reach connectors (low-flows, corridor DDF, SSURGO HSG, climatology)
- [x] **Economics** — county baseline, RSEI toxics, consumer energy, grid profile
- [ ] **Data-center activity** — extracted permits/records + entity graph (corpus extraction; seed proposals via `watermark onboard --research`, #247)
- [ ] **Civic records** — per-site subdivisions registry + meeting minutes/agendas (feeds record; scaffolded empty, evidence-gated)
- [ ] **Per-jurisdiction GIS** — parcels/zoning connector (the known lift; see docs/onboarding.md)

## Initial onboard run

Written once, when this file was created; later runs print their results to the console and leave this record (and its checks) untouched.

| step | status | output |
|---|---|---|
| scaffold | ok | created 6 dir(s); 5 README(s) |
| civic-registry | ok | reference/subdivisions/cincinnati/subdivisions.yaml |
| derive-low-flows | ok | reference/hydrology/low-flow-7q10.derived.yaml |
| corridor-ddf | ok | reference/hydrology/cincinnati/atlas14-corridor-ddf.yaml |
| ssurgo-hsg | skipped | parcel geometry missing: reference/cincinnati/bosc-parcels.geojson |
| climatology | ok | reference/hydrology/cincinnati/nasa-power-climatology.yaml |
| basin-screen | ok | 0/32 dischargers screenable, coverage gap |
| econ-baseline | ok | reference/economics/cincinnati/baseline.yaml |
| rsei | ok | reference/rsei/cincinnati/inventory.yaml |
| consumer-energy | ok | reference/eia/cincinnati/consumer-energy.yaml |
| demand-pressure | skipped | no facility power basis in the site profile |
| grid-profile | ok | reference/eia/cincinnati/grid-profile.yaml |

## Review gate (blocking)

- [ ] Every written reference value is reviewed against a cited source (no fabricated values).
- [ ] SSURGO dominant HSG matches the profile, or the SiteProfile is updated with a citation.
- [ ] basin-screen coverage is sane for this site's receiving waters.
- [ ] A per-jurisdiction County/City GIS connector exists (the known lift — see docs/onboarding.md).
- [ ] Civic registry: enumerate the county's meeting-holding bodies for 'cincinnati' from a committed roster into data/reference/subdivisions/cincinnati/subdivisions.yaml; run `watermark --site cincinnati subdivisions discover` and fold confirmed platforms in BY HAND (discovery is read-only). An empty registry does not make record live.
- [ ] Local receptors: ask what 'cincinnati' has that the fixed chapters do not cover (its own reservoir, a fen or bog, a state preserve, a federal enclave, a certified stream or wetland fill). Where a cited public record exists, commit it and register or reuse a local assessment in watermark.site.study_modules; where none exists, do nothing — a local assessment is never added from a profile flag or from outside knowledge.
- [ ] Self-research first pass reviewed (run with --research; triage `data/research/<slug>-<date>/`).
- [ ] PROMOTION IS A SEPARATE MANUAL EDIT: flip status: live + selectable: true for 'cincinnati' in data/sites.yaml (the identity SSOT), then run `watermark sites sync` to regenerate the frontend registry. NOTHING under web/ is hand-edited to promote a site. Parity-gated; onboard never auto-promotes. Promotion is what publishes the site's inner pages at all — an un-promoted site serves only its landing page, however complete its bundle is.
