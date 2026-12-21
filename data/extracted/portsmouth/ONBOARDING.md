# Onboarding — Portsmouth · Green Twp (portsmouth)

Living record for the Portsmouth · Green Twp watershed point (basin: little-scioto-tygarts), scaffolded by `watermark onboard`. Check items as you complete them; the site is **not** promoted (`web/packages/core/src/sites.ts` `status`/`selectable`) until the gate is clear.

## Dimension coverage

- [x] **Hydrology** — onboard reach connectors (low-flows, corridor DDF, SSURGO HSG, climatology)
- [x] **Economics** — county baseline, RSEI toxics, consumer energy, grid profile
- [x] **Data-center activity** — the Project Dazzler 404/401/JD file (`permits/dazzler-permits/`), Ohio EPA final air PTI
  P0140356 (`oepa/portsmouth/P0140356.pti.yaml`, facility live, #2256), the Tilted Gate SOS registration, and the
  land-assembly register (`portsmouth/land-assembly.yaml`: the Recorder's index against the auditor's roll, #2256).
  Open questions are on the leads board (`data/site/portsmouth/leads.yaml`).
- [ ] **Civic records** — per-site subdivisions registry + meeting minutes/agendas (feeds record; scaffolded empty, evidence-gated)
- [~] **Per-jurisdiction GIS** — Scioto County **parcels wired** (`SCIOTO_PARCEL_SCHEMA`, the county engineer's OneView
  `ParcelDocuments` layer 0, an ArcGIS 10.3 server read as Esri JSON without paging, #2256): the 26-parcel Tilted Gate
  holding is committed (`reference/portsmouth/parcel-assemblage.geojson`), so places is live. Flood is the national NFHL.
  Zoning is not wired (`gis_zoning=None`): no Green Township zoning layer has been found.

## Last onboard run

| step | status | output |
|---|---|---|
| scaffold | ok | created 6 dir(s); 6 README(s) |
| civic-registry | ok | reference/subdivisions/portsmouth/subdivisions.yaml |
| derive-low-flows | ok | reference/hydrology/low-flow-7q10.derived.yaml |
| corridor-ddf | ok | reference/hydrology/portsmouth/atlas14-corridor-ddf.yaml |
| ssurgo-hsg | ok | re-run 2026-12-21 over the committed holding (#2256). The default 8x8 grid ties B 8 / C 8 of 21 and reports B; a 24x24 grid gives C 56% of 297, and the profile records **C** with that citation. Expect this step to report "DIFFERS" at the default grid |
| climatology | ok | reference/hydrology/portsmouth/nasa-power-climatology.yaml |
| basin-screen | ok | 0/30 dischargers screened — re-run 2026-12-18 on the site's own unit, **Little Scioto–Tygarts** (HUC8 05090103, #2256), replacing the Scioto inventory. 27 no_7q10 + 3 no_receiving_water: no gage is registered for the unit, so its plants are unscreenable, never unaffected; gate item 3 stays open until one is |
| econ-baseline | ok | reference/economics/portsmouth/baseline.yaml |
| rsei | ok | reference/rsei/portsmouth/inventory.yaml |
| consumer-energy | ok | reference/eia/portsmouth/consumer-energy.yaml |
| demand-pressure | ok | reference/eia/portsmouth/demand-pressure.yaml — re-run 2026-12-21 on the P0140356 facility: 227.5 MW IT `[inference]` x PUE 1.3 = 295.8 MW, 4.79% of AEP Ohio retail |
| grid-profile | ok | reference/eia/portsmouth/grid-profile.yaml — re-run 2026-12-17 after pinning AEP Ohio #14006 (the first run errored on utility #0) |

## Readiness (2026-12-21)

Tier **reference**: backdrop, facility, places, record and inquiry are all `live` (#2256). Facility rose on final air
PTI P0140356, places on the Tilted Gate parcel holding. The site stays `tracking` / not selectable: promotion is the
separate, parity-gated edit below.

## Review gate (blocking)

- [ ] Every written reference value is reviewed against a cited source (no fabricated values).
- [x] SSURGO dominant HSG matches the profile, or the SiteProfile is updated with a citation. (C over the Tilted Gate holding on a 24x24 grid, 2026-12-21, #2256; the default grid's B/C tie is recorded in the citation.)
- [ ] basin-screen coverage is sane for this site's receiving waters.
- [~] A per-jurisdiction County/City GIS connector exists (the known lift — see docs/onboarding.md). (Parcels: `SCIOTO_PARCEL_SCHEMA`, #2256. Zoning: not wired.)
- [ ] Civic registry: enumerate the county's meeting-holding bodies for 'portsmouth' from a committed roster into data/reference/subdivisions/portsmouth/subdivisions.yaml; run `watermark --site portsmouth subdivisions discover` and fold confirmed platforms in BY HAND (discovery is read-only). An empty registry does not make record live.
- [ ] Self-research first pass reviewed (run with --research; triage data/research/<slug>-<date>/).
- [ ] PROMOTION IS A SEPARATE MANUAL EDIT: flip status: live + selectable: true for 'portsmouth' in data/sites.yaml (the identity SSOT), then run `watermark sites sync` to regenerate the frontend registry. NOTHING under web/ is hand-edited to promote a site. Parity-gated; onboard never auto-promotes. Promotion is what publishes the site's inner pages at all — an un-promoted site serves only its landing page, however complete its bundle is.
