# Onboarding — Lebanon · Warren (lebanon)

Living record for the Lebanon · Warren watershed point (basin: little-miami), scaffolded by `watermark onboard`. Check items as you complete them; the site is **not** promoted (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`) until the gate is clear.

## Dimension coverage

- [x] **Hydrology** — onboard reach connectors (low-flows, corridor DDF, SSURGO HSG, climatology)
- [x] **Economics** — county baseline, RSEI toxics, consumer energy, grid profile
- [ ] **Data-center activity** — extracted permits/records + entity graph (corpus extraction; seed proposals via `watermark onboard --research`, #247)
- [ ] **Civic records** — per-site subdivisions registry + meeting minutes/agendas (feeds record; scaffolded empty, evidence-gated)
- [ ] **Per-jurisdiction GIS** — parcels/zoning connector (the known lift; see docs/onboarding.md)

## Initial onboard run

Written once, when this file was created; later runs print their results to the console and leave this record (and its checks) untouched.

| step | status | output |
|---|---|---|
| scaffold | ok | created 6 dir(s); 5 README(s) |
| civic-registry | ok | reference/subdivisions/lebanon/subdivisions.yaml |
| derive-low-flows | ok | reference/hydrology/low-flow-7q10.derived.yaml |
| corridor-ddf | ok | reference/hydrology/lebanon/atlas14-corridor-ddf.yaml |
| ssurgo-hsg | skipped | parcel geometry missing: reference/lebanon/bosc-parcels.geojson |
| climatology | ok | reference/hydrology/lebanon/nasa-power-climatology.yaml |
| basin-screen | ok | 2/37 dischargers screened (0 violations, 0 tight) |
| econ-baseline | ok | reference/economics/lebanon/baseline.yaml |
| rsei | ok | reference/rsei/lebanon/inventory.yaml |
| consumer-energy | ok | reference/eia/lebanon/consumer-energy.yaml |
| demand-pressure | skipped | no disclosed facility, or its IT load is entirely [open] |
| grid-profile | ok | reference/eia/lebanon/grid-profile.yaml |

## Parcel follow-up (2026-12-30)

The [Warren County parcel and SSURGO survey](../../reference/lebanon/README.md)
supersede the initial soil skip. The current campus boundary covers one tax
parcel. Group C dominates the rated points. Zoning and building-specific
footprints remain open.

## Review gate (blocking)

- [ ] Every written reference value is reviewed against a cited source (no fabricated values).
- [x] SSURGO dominant HSG matches the profile, or the SiteProfile is updated with a citation.
- [ ] basin-screen coverage is sane for this site's receiving waters.
- [ ] A per-jurisdiction County/City GIS connector exists (the known lift — see docs/onboarding.md).
- [ ] Civic registry: verify a reproducible build for 'lebanon' from a committed roster and publication evidence. `watermark --site lebanon subdivisions discover` is read-only.
- [ ] Local receptors: ask what 'lebanon' has that the fixed chapters do not cover (its own reservoir, a fen or bog, a state preserve, a federal enclave, a certified stream or wetland fill). Where a cited public record exists, commit it and register or reuse a local assessment in watermark.site.study_modules; where none exists, do nothing — a local assessment is never added from a profile flag or from outside knowledge.
- [ ] Self-research first pass reviewed (run with --research; triage `data/research/<slug>-<date>/`).
- [ ] PROMOTION IS A SEPARATE MANUAL EDIT: flip status: live + selectable: true for 'lebanon' in data/sites.yaml (the identity SSOT), then run `watermark sites sync` to regenerate the frontend registry. NOTHING under web/ is hand-edited to promote a site. Parity-gated; onboard never auto-promotes. Promotion is what publishes the site's inner pages at all — an un-promoted site serves only its landing page, however complete its bundle is.
