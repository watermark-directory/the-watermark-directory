---
topic: onboard portsmouth (Portsmouth · Green Twp): data-center activity + receiving-water screen for a new watershed-point site
model: claude-opus-4-8
generated: 2026-12-21T23:03:17+00:00
turns: 38
turns_cap: 30
cost_usd: 1.9507
proposals: 5
tools:
  - ToolSearch
  - mcp__watermark__list_site_issues
  - mcp__watermark__program_overview
  - mcp__watermark__list_extractions
  - mcp__watermark__list_documents
  - mcp__watermark__entities
  - Skill
  - mcp__watermark__read_extraction
  - mcp__watermark__hydrology_balance
  - mcp__watermark__timeline
  - mcp__watermark__hydrology_scenario
  - mcp__watermark__stormwater_runoff
  - mcp__watermark__sanitary_basis
  - Glob
  - Read
  - Grep
---

I now have a complete, grounded picture. One important anomaly confirmed: the `entities` tool surfaces a **General Dynamics / JSMC** cluster under Portsmouth's per-site scope, but grep across all three Portsmouth scope roots (`permits/dazzler-permits/`, `portsmouth/`, `oepa/portsmouth/`) finds **no** General Dynamics reference anywhere — JSMC is a Lima entity. That's a scope leak worth tracking. Here is the findings report.

---

# Portsmouth · Green Twp — Findings: data-center activity + receiving-water screen

**Scope note / method.** The `portsmouth` site is already substantially onboarded: the data-center register (`data/extracted/portsmouth/data-centers.md`), the land-assembly chain (`portsmouth/land-assembly.yaml`), the Lawson Run WWTP NPDES permit (`oepa/portsmouth/0PD00013.npdes.yaml`), Ohio EPA final air PTI P0140356 (`oepa/portsmouth/P0140356.pti.yaml`), and ten Project Dazzler 404/401/JD extractions (`permits/dazzler-permits/`) are all committed. **The issue backlog could not be loaded** — `list_site_issues` returned "No GITHUB_TOKEN configured." I therefore deduped against the committed leads board (`data/site/portsmouth/leads.yaml`), the `ONBOARDING.md` review gate, and issue numbers cited in the artifacts (#2256, #484, #326, #424). Treat the follow-ups below as candidates to reconcile against the live GitHub backlog once a token is available.

## 1 — Data-center activity (what the record shows)

**A permitted, in-progress hyperscale campus under a single-purpose LLC, with a Google contact on one filing — not a Google instrument.** `[verified]`

- **Applicant / land holder:** Tilted Gate LLC, a Delaware LLC registered foreign in Ohio 2025-09-29 (filing 202527204518; agent CSC; manager/organizer Michael Montfort). `[verified]` (`sos-tilted-gate-llc-2025-09-29.sos.yaml`)
- **Footprint:** 26 parcels in Tilted Gate's name on the Scioto auditor roll, 712.9 ac planar, all Green Township `[verified]` (`parcel-assemblage.geojson`); applicant states "~792-acre campus (two buildings, ~1.7M sq ft)" `[verified as the applicant's own statement]` (`4081890`, `4081897`); USACE delineation study area ~914 ac `[verified]` (`4071697`, `4081903`).
- **Backup generation (the sizing evidence):** final air PTI **P0140356** (facility 0773000253, issued 2026-11-17) permits **197 emergency diesel generators** (186 × 2,750 eKW + 6 × 1,750 + 5 × 1,000) and **32 cooling towers**. `[verified]` (`P0140356.pti.yaml`, read off page images). Fleet totals — **527.0 MW** all-in, **258.5 MW** across the 94 DC1/DC2-tagged units — are `[inference]` (arithmetic; no total is stated in the permit).
- **Air limits:** synthetic minor for NSR — NOx 225.70 tpy / CO 126.20 tpy federally enforceable; PM10/PM2.5 7.60 tpy state-only; Title V-major per Ohio EPA's write-up. `[verified]`
- **Phasing is explicitly speculative:** Ohio EPA states DC1/DC2 are "the first two planned data center halls" (east of Gallia Pike, "expected to be air-cooled"); DC3/DC4 (west) are "entirely speculative at this time and may be water-cooled if constructed." `[verified as the regulator's account]` (Response 15)
- **Power / demand:** footprint is in AEP Ohio territory (PUCO service-area layer at 38.6067, −82.8392, queried 2026-12-17) `[verified]`; interconnection MW is **`[open]`**. The committed demand-pressure derivation puts IT load at ~227.5 MW `[inference]` × PUE 1.3 = 295.8 MW ≈ 4.79% of AEP Ohio retail (`demand-pressure.yaml`).

**No-link discipline:** No instrument the corpus holds names Google as owner, tenant, or party. The single Google tie is an applicant-contact email (`randybarrera@google.com`, "DC Project Lead") on the 401 application (`4081890`); the Scioto Recorder's index returns nothing for GOOGLE, YAKHNITSKIY, or DAZZLER (searched 2026-12-21). "Google is the end user" is an `[inference]`, correctly tagged as such throughout the register.

## 2 — Receiving-water screen

**The honest finding is that the consumptive-draw screen cannot be run yet — the campus water draw is undisclosed `[open]` — and the two relevant receiving waters differ by pathway.** This is a finding, not an omission.

- **WWTP pathway (Lawson Run WWTP, NPDES 0PD00013):** discharges to the **Ohio River mainstem at Mile Point 353.9**; the permit's own Fact Sheet Table 12 cites a regulatory **7Q10 of 10,600 cfs** against a 10.057 cfs design flow — a ~1,000:1 ratio, which is why almost nothing at outfall 001 carries a numeric limit. `[verified]` (`0PD00013.npdes.yaml`, warnings[3], WET WLA block). **But whether the campus would ever discharge to Lawson Run WWTP is nowhere stated** — that plant has no industrial users and no pretreatment program (Fact Sheet p. 6). The WWTP is context, not the campus's established path.
- **Campus construction/fill pathway:** the footprint drains to **Ginat Creek (HUC 050901030106)** and **Grays Branch–Ohio River (HUC 050901030107)** — small tributaries, **ungaged, with no committed 7Q10**. `[verified HUCs]` (`4081890`, `4081896`). Construction stormwater is covered under CGP 0GC04936*AG (issued 2026-06-10).
- **Committed screening layer has no usable Ohio-River denominator for this site.** The derived `ohio river` 7Q10 (9,463.62 cfs at Greenup Dam, USGS 03216600) is scoped `basins: [ohio-brush-creek]` and deliberately **does not** serve Portsmouth's unit (little-scioto-tygarts). The basin screen reports **0/30 dischargers screened** — "no gage is registered for the unit, so its plants are unscreenable, never unaffected" (`ONBOARDING.md`, basin-screen row). The hydrology tools (`hydrology_balance`, `hydrology_scenario`, `stormwater_runoff`, `sanitary_basis`) are all unpopulated for Portsmouth and currently serve only the Lima reference build (#424).

**Magnitude note (`[inference]`, for scale only):** even a large hyperscale consumptive draw (order 1–5 MGD ≈ 1.5–7.7 cfs) would be a vanishing fraction of the cited 10,600-cfs Ohio mainstem 7Q10. The exposed receiving waters are the **ungaged tributaries** (Ginat Creek, Grays Branch) and the **CSO-stressed collection system**, not the mainstem — and neither has a denominator to screen against. No screen is asserted; the draw is `[open]`.

**Collateral WWTP finding worth flagging:** the bound Fact Sheet's Table 3 records a 2025 (Jan–Feb partial) **maximum effluent flow of 16.84 MGD — above the plant's 10 MGD peak hydraulic capacity** `[verified as transcribed]`; the plant estimates 2.4 MGD I/I, 51% combined sewers, ten CSOs (five to the Ohio, five to the Scioto), and was released from a U.S. EPA Administrative Order on Consent only on 2022-09-28, with a CSO LTCP schedule now running (milestones 2026-12-01 / 2027-09-01 / 2028-03-01, none yet lapsed). Ohio EPA attributes the recreation-use impairment partly to the city's CSO discharges (Fact Sheet p. 8). A ~228 MW campus landing on this collection system is a live hydrology question the corpus does not yet answer.

## 3 — Reconciliation discrepancies already in the record (verify, don't re-propose)

Each is correctly transcribed-as-printed rather than silently reconciled:

- **Square footage:** 1.7M sq ft (application) vs ~500k sq ft (WSAZ). Register prefers the filing. `[verified vs reference]`
- **Land consideration:** index $1.00 vs roll $99,430,875 (conv. 71) vs $8,899,000 (conv. 72) — none is the price until the deed images and conveyance-fee statements are read. `[verified as index/roll entries]`
- **CRA terms:** 75%/15yr/PILOT (WSAZ) vs commissioner-quoted "~50% effective" (Scioto County Daily News). `[reference]`, both unresolved.
- **E. coli summer weekly limit:** 284 #/100 mL (operative Part I.A.1) vs 240 (Fact Sheet Table 15) — document disagreeing with itself; operative value is 284. `[verified]`

## 4 — New finding: entity-graph scope leak (not on the leads board)

The `entities` tool, under its stated Portsmouth per-site scope ("only this site's committed corpus extractions are included"), surfaces a **General Dynamics Corporation / General Dynamics Land Systems Inc.** cluster — carrying a `jsmc_operator` role and a GLEIF LEI edge (875500ULXB4CYQSJVA03 → 9C1X8XOOTYY2FNYTVH06). **No General Dynamics / JSMC / GLEIF reference exists in any Portsmouth-scoped extraction** — grep across `permits/dazzler-permits/`, `portsmouth/`, and `oepa/portsmouth/` returns nothing (the only `general` hit is "general permit"). JSMC (Joint Systems Manufacturing Center) is a **Lima** entity; the signed JSMC permit lives at `data/extracted/legal/Ind_Permit_JSMC_Signed_2024.idp.yaml`. This is a cross-site entity-graph leak that contradicts the tool's own scope note and, per evidentiary-discipline, risks a documented-looking GD↔Dazzler adjacency that the record does not support. **Actionable and not currently tracked.**

## 5 — Follow-up investigations worth tracking as issues

**Already tracked (cite, don't duplicate):** the leads board covers END-USER, YAKHNITSKIY, DEEDS, COOLING, WATER-SOURCE, INTERCONNECTION, NOV-0GC04936, HALLS-ON-PARCELS, ROLL-MISMATCH, CRA-TERMS (`data/site/portsmouth/leads.yaml`). The `ONBOARDING.md` review gate tracks the basin-screen gage gap, zoning connector, civic registry, and promotion. The register's "Instruments to pull" list covers IWP 262431W / §401 252253A1, the USACE decision, the CRA resolution, the Common Pleas docket, and the deed images.

**Gaps/new targets to open (not found in the above):**

1. **Commit a Portsmouth-scoped Ohio River screening denominator.** The cited regulatory **7Q10 = 10,600 cfs** (Lawson Run Fact Sheet Table 12) is not registered in `low-flow-7q10.yaml` for the little-scioto-tygarts unit; the derived Greenup value is basin-locked to ohio-brush-creek. Register a gage (or the cited fact-sheet value as a `source: derived`/verified-negative entry) so the unit stops reporting 0/30 unscreenable, per the ONBOARDING gate item 3. **New.**

2. **Fix the entity-graph scope leak (§4).** Trace why General Dynamics/JSMC resolves into Portsmouth's per-site `entities` output and confirm no other Lima entity bleeds across. **New.**

3. **Resolve the WWTP-vs-tributary wastewater pathway.** Pull a will-serve/water-service agreement or WWFRP registration (ties to lead WATER-SOURCE) *and* record which NPDES receiving water the campus process/sanitary flow would use — the corpus currently can't say whether Lawson Run (Ohio mainstem) or an on-site plant to the tributaries is the path. The air permit's `WWTPGEN1/2` equipment IDs and Comment 26 hint at an on-site WWTP (Ohio EPA neither confirmed nor denied). **New angle beyond the current leads.**

4. **New extraction target — the 2026-08-26 NOV and the Mass Excavation stormwater coverages.** NOV-0GC04936 is on the leads board as a *signal*, but the three portal-indexed coverages (0GC04936 / 0GC05003 / 0GC05133) and the NOV + 2026-11-09 response are not yet pulled or extracted — the site plans in those coverages are also the instrument that would answer HALLS-ON-PARCELS. **Concrete extraction target.**

5. **Grounded stormwater/runoff screen for the tributaries.** Once the SSURGO HSG (C, committed) and Atlas-14 corridor DDF (committed) are wired to the footprint, a Tier-0 pre/post runoff screen against Ginat Creek / Grays Branch is runnable and would quantify the detention burden on ungaged streams receiving the paved ~712–914 ac. **New analytical target.**

**Evidentiary caveats honored throughout:** every campus-scale water figure (cooling-tower recirculation 2,712,096,000 gal/yr) is a *circulating flow, not a withdrawal* (PTI warnings[0]); the Google end-user tie stays `[inference]`; the land-price figures stay un-reconciled index/roll entries; and the receiving-water screen is reported as `[open]` rather than fabricated against an undisclosed draw.

Would you like me to draft any of these as issue text, or commit the Ohio-River 7Q10 denominator (item 1) as a reviewed screening entry?
