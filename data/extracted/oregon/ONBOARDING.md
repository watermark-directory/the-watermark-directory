# Onboarding — Oregon (oregon)

Living record for the Oregon watershed point (basin: maumee), scaffolded by `watermark onboard`. Check items as you complete them; the site is **not** promoted (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`) until the gate is clear.

## Dimension coverage

- [ ] **Hydrology** — onboard reach connectors (low-flows, corridor DDF, SSURGO HSG, climatology)
- [ ] **Economics** — county baseline, RSEI toxics, consumer energy, grid profile
- [ ] **Data-center activity** — extracted permits/records + entity graph (corpus extraction; seed proposals via `watermark onboard --research`, #247)
- [ ] **Civic records** — per-site subdivisions registry + meeting minutes/agendas (feeds record; scaffolded empty, evidence-gated)
- [ ] **Per-jurisdiction GIS** — parcels/zoning connector (the known lift; see docs/onboarding.md)

## Initial onboard run

Written once, when this file was created; later runs print their results to the console and leave this record (and its checks) untouched.

| step | status | output |
|---|---|---|
| scaffold | ok | created 6 dir(s); 6 README(s) |
| civic-registry | ok | reference/subdivisions/oregon/subdivisions.yaml |
| derive-low-flows | ok | reference/hydrology/low-flow-7q10.derived.yaml |
| corridor-ddf | ok | reference/hydrology/oregon/atlas14-corridor-ddf.yaml |
| ssurgo-hsg | skipped | parcel geometry missing: reference/oregon/parcel-assemblage.geojson |
| climatology | ok | reference/hydrology/oregon/nasa-power-climatology.yaml |
| basin-screen | ok | 11/130 dischargers screened (5 violations, 1 tight) |
| econ-baseline | ok | reference/economics/oregon/baseline.yaml |
| rsei | ok | reference/rsei/oregon/inventory.yaml |
| consumer-energy | error | Client error '403 Forbidden' for url '<https://api.eia.gov/v2/seriesid/ELEC.PRICE.OH-RES.A>' |
| demand-pressure | skipped | no disclosed facility, or its IT load is entirely [open] |
| grid-profile | ok | reference/eia/oregon/grid-profile.yaml |

## Review gate (blocking)

- [ ] Every written reference value is reviewed against a cited source (no fabricated values).
- [ ] SSURGO dominant HSG matches the profile, or the SiteProfile is updated with a citation.
- [ ] basin-screen coverage is sane for this site's receiving waters.
- [ ] A per-jurisdiction County/City GIS connector exists (the known lift — see docs/onboarding.md).
- [ ] Civic registry: verify a reproducible build for 'oregon' from a committed roster and publication evidence. `watermark --site oregon subdivisions discover` is read-only.
- [ ] Local receptors: ask what 'oregon' has that the fixed chapters do not cover (its own reservoir, a fen or bog, a state preserve, a federal enclave, a certified stream or wetland fill). Where a cited public record exists, commit it and register or reuse a local assessment in watermark.site.study_modules; where none exists, do nothing — a local assessment is never added from a profile flag or from outside knowledge.
- [ ] Self-research first pass reviewed (run with --research; triage `data/research/<slug>-<date>/`).
- [ ] PROMOTION IS A SEPARATE MANUAL EDIT: flip status: live + selectable: true for 'oregon' in data/sites.yaml (the identity SSOT), then run `watermark sites sync` to regenerate the frontend registry. NOTHING under web/ is hand-edited to promote a site. Parity-gated; onboard never auto-promotes. Promotion is what publishes the site's inner pages at all — an un-promoted site serves only its landing page, however complete its bundle is.

## Follow-up on December 31, 2026

The first EIA call returned HTTP 403. The state-level series in
[consumer energy](../../reference/eia/oregon/consumer-energy.yaml) reuses the
existing Ohio observations with their original dates. The [county baseline](../../reference/economics/oregon/baseline.yaml)
combines the new QCEW pull with existing ACS population and income for FIPS 39095.
The utility and balancing authority denominators use the existing Toledo Edison and
PJM records. No facility load enters the comparison.

See the [Oregon register](data-centers.md) for the reported withdrawal and the
instruments archived under Toledo. The city centroid is the map point. The proposed
development still lacks a confirmed facility and parcel match.

## Municipal treatment works

The [permit and parcel review](../../research/oregon-maumee-bay-2026-12-31/findings.md)
identifies one municipal wastewater plant on two coincident tax records.
This supplies facility and map evidence for Oregon. The plant's permit leaves
individual customers open.
