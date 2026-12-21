# Onboarding — Sandusky · Perkins Twp (sandusky)

Living record for the Sandusky · Perkins Twp watershed point (basin: sandusky), scaffolded by `watermark onboard`. Check items as you complete them; the site is **not** promoted (`web/packages/core/src/sites.ts` `status`/`selectable`) until the gate is clear.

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
| civic-registry | ok | reference/subdivisions/sandusky/subdivisions.yaml |
| derive-low-flows | ok | reference/hydrology/low-flow-7q10.derived.yaml |
| corridor-ddf | ok | reference/hydrology/sandusky/atlas14-corridor-ddf.yaml |
| ssurgo-hsg | ok | HSG C/D; matches profile (dual group: drained C / undrained D; record it verbatim and let pre_drainage_condition/post_drainage_condition resolve it) |
| climatology | ok | reference/hydrology/sandusky/nasa-power-climatology.yaml |
| basin-screen | ok | 0/31 dischargers screened (0 violations, 0 tight) |
| econ-baseline | ok | reference/economics/sandusky/baseline.yaml |
| rsei | ok | reference/rsei/sandusky/inventory.yaml |
| consumer-energy | ok | reference/eia/sandusky/consumer-energy.yaml |
| demand-pressure | skipped | no disclosed facility, or its IT load is entirely [open] |
| grid-profile | ok | reference/eia/sandusky/grid-profile.yaml |

## Review gate (blocking)

- [ ] Every written reference value is reviewed against a cited source (no fabricated values).
- [x] SSURGO dominant HSG matches the profile, or the SiteProfile is updated with a citation. (C/D over the committed Aligned parcel, 2026-12-18, #1375; profile updated with the citation)
- [ ] basin-screen coverage is sane for this site's receiving waters.
- [ ] A per-jurisdiction County/City GIS connector exists (the known lift — see docs/onboarding.md).
- [x] Civic registry: enumerate the county's meeting-holding bodies for 'sandusky' from a committed roster into data/reference/subdivisions/sandusky/subdivisions.yaml; run `watermark --site sandusky subdivisions discover` and fold confirmed platforms in BY HAND (discovery is read-only). An empty registry does not make record live. **Filled 2026-12-21:** 30 bodies, each cited by `grounded_from` to one of eleven committed captures under `data/documents/sandusky/reference/` (`filename-map.yaml`). Erie County publishes no directory of officials, so the Board of Elections elected-officials roster grounds every city, village, township and school board (names and office lines, no cadence); the county's pages ground the commissioners' office and the Erie Regional Planning Commission (4th Thursday, 5:00 P.M., as needed); Perkins Township's own pages ground its trustees, its Zoning Commission (second Monday, 4:00 P.M.) and its BZA (third Monday, 4:00 P.M.); the City of Sandusky's ground its Commission (2nd and 4th Mondays, 5:00 pm). The commissioners' cadence (Res. No. 26-01, a PDF) was read but not committed, so it stays null. `subdivisions discover` folded in by hand: discovery proposed the wrong body's minutes page for the Perkins and Sandusky zoning bodies, so each body's own page is recorded.
- [ ] Self-research first pass reviewed (run with --research; triage data/research/<slug>-<date>/).
- [ ] PROMOTION IS A SEPARATE MANUAL EDIT: flip status: live + selectable: true for 'sandusky' in data/sites.yaml (the identity SSOT), then run `watermark sites sync` to regenerate the frontend registry. NOTHING under web/ is hand-edited to promote a site. Parity-gated; onboard never auto-promotes. Promotion is what publishes the site's inner pages at all — an un-promoted site serves only its landing page, however complete its bundle is.
