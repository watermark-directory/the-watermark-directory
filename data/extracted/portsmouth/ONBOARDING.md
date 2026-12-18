# Onboarding — Portsmouth · Green Twp (portsmouth)

Living record for the Portsmouth · Green Twp watershed point (basin: little-scioto-tygarts), scaffolded by `watermark onboard`. Check items as you complete them; the site is **not** promoted (`web/packages/core/src/sites.ts` `status`/`selectable`) until the gate is clear.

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
| civic-registry | ok | reference/subdivisions/portsmouth/subdivisions.yaml |
| derive-low-flows | ok | reference/hydrology/low-flow-7q10.derived.yaml |
| corridor-ddf | ok | reference/hydrology/portsmouth/atlas14-corridor-ddf.yaml |
| ssurgo-hsg | skipped | parcel geometry missing: reference/portsmouth/parcel-assemblage.geojson |
| climatology | ok | reference/hydrology/portsmouth/nasa-power-climatology.yaml |
| basin-screen | ok | 0/30 dischargers screened — re-run 2026-12-18 on the site's own unit, **Little Scioto–Tygarts** (HUC8 05090103, #2256), replacing the Scioto inventory. 27 no_7q10 + 3 no_receiving_water: no gage is registered for the unit, so its plants are unscreenable, never unaffected; gate item 3 stays open until one is |
| econ-baseline | ok | reference/economics/portsmouth/baseline.yaml |
| rsei | ok | reference/rsei/portsmouth/inventory.yaml |
| consumer-energy | ok | reference/eia/portsmouth/consumer-energy.yaml |
| demand-pressure | skipped | no disclosed facility, or its IT load is entirely [open] |
| grid-profile | ok | reference/eia/portsmouth/grid-profile.yaml — re-run 2026-12-17 after pinning AEP Ohio #14006 (the first run errored on utility #0) |

## Review gate (blocking)

- [ ] Every written reference value is reviewed against a cited source (no fabricated values).
- [ ] SSURGO dominant HSG matches the profile, or the SiteProfile is updated with a citation.
- [ ] basin-screen coverage is sane for this site's receiving waters.
- [ ] A per-jurisdiction County/City GIS connector exists (the known lift — see docs/onboarding.md).
- [ ] Civic registry: enumerate the county's meeting-holding bodies for 'portsmouth' from a committed roster into data/reference/subdivisions/portsmouth/subdivisions.yaml; run `watermark --site portsmouth subdivisions discover` and fold confirmed platforms in BY HAND (discovery is read-only). An empty registry does not make record live.
- [ ] Self-research first pass reviewed (run with --research; triage data/research/<slug>-<date>/).
- [ ] PROMOTION IS A SEPARATE MANUAL EDIT: flip status: live + selectable: true for 'portsmouth' in data/sites.yaml (the identity SSOT), then run `watermark sites sync` to regenerate the frontend registry. NOTHING under web/ is hand-edited to promote a site. Parity-gated; onboard never auto-promotes. Promotion is what publishes the site's inner pages at all — an un-promoted site serves only its landing page, however complete its bundle is.
