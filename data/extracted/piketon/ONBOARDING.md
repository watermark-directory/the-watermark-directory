# Onboarding — Piketon (piketon)

Living record for the Piketon watershed point (basin: scioto), scaffolded by `watermark onboard`. Check items as you complete them; the site is **not** promoted (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`) until the gate is clear.

## Dimension coverage

- [x] **Hydrology** — onboard reach connectors (low-flows, corridor DDF, SSURGO HSG, climatology)
- [x] **Economics** — county baseline, RSEI toxics, consumer energy, grid profile
- [ ] **Data-center activity** — extracted permits/records + entity graph (corpus extraction; seed proposals via `watermark onboard --research`, #247)
- [ ] **Civic records** — per-site subdivisions registry + meeting minutes/agendas (feeds record; scaffolded empty, evidence-gated)
- [ ] **Per-jurisdiction GIS** — parcels/zoning connector (the known lift; see docs/onboarding.md)

## Last onboard run

| step | status | output |
|---|---|---|
| scaffold | ok | created 6 dir(s); 6 README(s) |
| civic-registry | ok | reference/subdivisions/piketon/subdivisions.yaml |
| derive-low-flows | ok | reference/hydrology/low-flow-7q10.derived.yaml |
| corridor-ddf | ok | reference/hydrology/piketon/atlas14-corridor-ddf.yaml |
| ssurgo-hsg | skipped | parcel geometry missing: reference/piketon/parcel-assemblage.geojson |
| climatology | ok | reference/hydrology/piketon/nasa-power-climatology.yaml |
| basin-screen | ok | 4/123 dischargers screened (1 violations, 2 tight) |
| econ-baseline | ok | reference/economics/piketon/baseline.yaml |
| rsei | ok | reference/rsei/piketon/inventory.yaml |
| consumer-energy | error | Client error '403 Forbidden' for url '<https://api.eia.gov/v2/seriesid/ELEC.PRICE.OH-RES.A>' |
| demand-pressure | skipped | no disclosed facility, or its IT load is entirely [open] |
| grid-profile | error | Client error '403 Forbidden' for url '<https://api.eia.gov/v2/electricity/rto/daily-region-data/data?frequency=daily&data%5B0%5D=value&facets%5Brespondent%5D%5B%5D=PJM&facets%5Btype%5D%5B%5D=D&facets%5Btimezone%5D%5B%5D=Eastern&start=2024-01-01&end=2024-12-31&sort%5B0%5D%5Bcolumn%5D=period&sort%5B0%5D%5Bdirection%5D=asc&length=5000>' |

## Review gate (blocking)

- [ ] Every written reference value is reviewed against a cited source (no fabricated values).
- [ ] SSURGO dominant HSG matches the profile, or the SiteProfile is updated with a citation.
- [ ] basin-screen coverage is sane for this site's receiving waters.
- [ ] A per-jurisdiction County/City GIS connector exists (the known lift — see docs/onboarding.md).
- [ ] Civic registry: enumerate the county's meeting-holding bodies for 'piketon' from a committed roster into data/reference/subdivisions/piketon/subdivisions.yaml; run `watermark --site piketon subdivisions discover` and fold confirmed platforms in BY HAND (discovery is read-only). An empty registry does not make record live.
- [ ] Self-research first pass reviewed (run with --research; triage data/research/<slug>-<date>/).
- [ ] PROMOTION IS A SEPARATE MANUAL EDIT: flip status: live + selectable: true for 'piketon' in data/sites.yaml (the identity SSOT), then run `watermark sites sync` to regenerate the frontend registry. NOTHING under web/ is hand-edited to promote a site. Parity-gated; onboard never auto-promotes. Promotion is what publishes the site's inner pages at all — an un-promoted site serves only its landing page, however complete its bundle is.
