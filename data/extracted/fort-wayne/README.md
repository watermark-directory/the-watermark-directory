# Fort Wayne (fort-wayne) — extractions

Per-site onboarding tree for the Fort Wayne watershed point (basin: maumee), scaffolded by `watermark onboard fort-wayne` (#326). Values come from the portable reach connectors keyed to this site's `SiteProfile` in `watermark.sites` — nothing here is fabricated; regenerate, don't hand-edit.

## Contents

- `ONBOARDING.md` — living onboarding record + review gate.
- `datacenter-facility.md` — public-record discovery of the disclosed data-center facility (Google "Project Zodiac", #360).
- `wwtp-receiving-water.md` — reviewed receiving-water characterization of the Fort Wayne WWTP (IN0032191) against the derived headwaters 7Q10 (#358/#359).
- `incentive-instruments.yaml` — the reviewed register of the incentive instruments for the Hatchworks campus (#1452).
- `commitments.yaml` — the commitments ledger (#2421): each promise in that register restated as one row, with what a later record shows. It restates the register and is checked against it; it is not a second reading of the sources.
- `iurc-46311-water-rates.yaml` — the state commission's 2026 order on Fort Wayne's water rates, which seals the data center's estimated water use (#1454).
- `city-utilities-fact-sheets.yaml` — what the City says about the campus culvert, water main and tank (#1454). The City's own statements, so `[reference]`.
- `wwtp-in0032191.dmr.yaml` — the plant's reported effluent record (EPA ECHO DMR), regenerable via `watermark dmr IN0032191`.

## Source

`watermark onboard fort-wayne` over the Fort Wayne `SiteProfile` (reach connectors: NWIS / NOAA Atlas-14 / SSURGO / NASA-POWER). The WWTP DMR artifact is an EPA ECHO `eff_rest_services` pull (`watermark dmr`).

## Known gaps & caveats

- Onboarding seed — **review every value against a cited source before promotion** (`data/sites.yaml` `status`/`selectable`, then `watermark sites sync`; parity-gated).
- County/City parcel & zoning GIS is jurisdiction-specific and is **not** populated by the portable reach connectors — it needs a per-jurisdiction connector (see `docs/onboarding.md`).

## Regenerate

`watermark onboard fort-wayne`  (or the per-connector commands, with the site selected: `watermark --site fort-wayne derive-low-flows`, `watermark --site fort-wayne nasa-power --write`, etc.)
