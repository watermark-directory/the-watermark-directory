---
topic: onboard sandusky (Sandusky · Perkins Twp): data-center activity + receiving-water screen for a new watershed-point site
model: claude-opus-4-8
generated: 2026-12-21T15:08:19+00:00
turns: 26
turns_cap: 30
cost_usd: 2.1135
proposals: 5
tools:
  - ToolSearch
  - mcp__watermark__list_site_issues
  - mcp__watermark__program_overview
  - mcp__watermark__list_extractions
  - mcp__watermark__entities
  - mcp__watermark__list_documents
  - mcp__watermark__hydrology_balance
  - Grep
  - Glob
  - Bash
  - Read
---

I now have a complete, well-sourced picture. The key realization reframed the whole task: **Sandusky is not an empty new site — it is an already-scaffolded `tracking` site (issue #1283) with a mature, disciplined record.** My MCP `entities`/`timeline`/`hydrology_*` calls returned Lima because this worktree runs as `WATERMARK_SITE=lima`; those tools are per-site scoped, so the Sandusky record lives in files, which I've now read directly. Let me record the two blocking caveats and write the report.

A note on the backlog instruction: `list_site_issues` could not read GitHub (no `GITHUB_TOKEN`), so I cannot dedupe against live issue numbers. I have instead treated the register's own **"Instruments to pull"** list (`data-centers.md`) and the **`ONBOARDING.md` review gate** as the tracked backlog, cited the existing issue threads they name (#1283/#1375/#1377/#1382/#1384/#1385), and aimed my follow-ups at genuine gaps beyond them.

---

# Findings — Onboard `sandusky` (Sandusky · Perkins Twp): data-center activity + receiving-water screen

## 0. Scope, provenance, and two blocking caveats

- **Site identity** (`data/sites.yaml`): slug `sandusky`, place "Sandusky · Perkins Twp", basin_major `sandusky`, receiving_water **Sandusky Bay**, Erie County OH, **status `tracking` / `selectable: false`**, issue **#1283**. `[verified]`
- **Caveat 1 — the per-site tools I can call here are Lima-scoped.** `entities`, `timeline`, `hydrology_balance`, `hydrology_scenario` all returned the **Lima** graph (Ottawa River / Pike Run / Dug Run; Bistrozzi/BOSC/Amazon). Per the NPDES scope discipline, I have attributed **nothing** from those outputs to Sandusky. The Sandusky entity graph / scenario must be re-run under `WATERMARK_SITE=sandusky`; that is a follow-up, not a finding.
- **Caveat 2 — `list_site_issues` is blind (no `GITHUB_TOKEN`).** Dedup against live issue numbers was not possible; see note above.

## 1. Data-center activity — what the record shows

The driver is **Aligned Data Centers' NEO-01 campus**, Perkins Township, **2509 Hayes Avenue**, on the ~129-acre former KBI/GM bearing-plant brownfield. The record has moved from press to primary instruments (#1283 → #1377/#1382/#1384/#1385).

**High-confidence, from primary instruments:**

| Fact | Value | Source (tag) |
|---|---|---|
| Owner of record / parcel | ALIGNED DATA CENTERS NEO PROPCO LLC, parcel 32-01325.000 | Erie Co. CAMA 2025; `bosc-site-footprint.yaml` (#1375) `[verified]` |
| Parcel size | 128.66 ac (profile) / "+/-130.54 ac, ~45 ac disturbed" (sewer app) | `[verified]` |
| State incentive | Ohio TCA **75%, 15-year** Data Center Tax Exemption; 18 jobs, $1.6M payroll | Gov. TCA release 2023-09-25 `[verified]` |
| Local incentives | Dev. agreement Res. 2023-184 (2-0, 2023-11-14); **70-30 TIF** Res. 2023-214 (3-0, 2023-12-19, no bonds); TIRC continuation Res. 2025-37 | Perkins Twp minutes, extracted `[verified]` |
| One-time payment | **$475,000** — $300k Perkins schools / $150k township / $25k EHOVE | 2023-12-19 minutes `[verified]` (supersedes the ~$325k press figure) |
| Air permit | Final Ohio EPA PTI **P0137086** (2024-12-27): **186 emergency ULSD generators**; 182 hall units at **3,000 ekW** each; synthetic-minor caps NOx 215.0 / CO 207.9 tpy; Title V-major, HAP true-minor | `P0137086.pti.yaml` (#1377) `[verified]` |
| Transmission | OPSB **26-0527-EL-BLN**: new 345/138 kV Sandusky South Substation on the Aligned parcel; **~155 MVA this phase**, separate **540 MVA** later (PJM TEAC); serving utility **Ohio Edison** (FirstEnergy/ATSI) | LoN 2026-04-27 (#1385) `[verified]` |
| Zoning | **I-2 Heavy Industrial**; no rezoning found | 2025-03-25 minutes `[verified]` |

**Derived / clearly marked inference:** 546 MW permitted backup (182 × 3.0 MW; `[inference]`, stated by no source); IT-load central estimate 480 MW (N+1 convention; `[inference]`). The PTI authorizes *installation*, not build-out, and states no total — the register and profile both hold these as derived.

**Discipline I affirm (do not re-raise):** the **~282 MW on-site gas-engine** claim carried since #1283 was correctly **withdrawn to `[open]`** (2026-12-18/20) — the matching Wärtsilä order names no customer; the air PTI is diesel backup, not prime power. Likewise the draft PTI P0134570 was correctly disambiguated to a *different* facility (Montauk Innovations, New Albany). These are model applications of the evidentiary discipline, not gaps.

## 2. Receiving-water screen — the core hydrology finding

This is where Sandusky is the categorical **opposite** of Lima, and the distinction is load-bearing:

1. **The network's Sandusky point discharges to Sandusky Bay, an embayment of Lake Erie** — the City of Sandusky WPC outfall 001 discharges "approximately 1900 feet north into Sandusky Bay" (41.4589 N / 82.7247 W). `[verified: 2PF00001*SD, Part II station table]`

2. **The 7Q10 low-flow assimilative screen is inapplicable *by design*, not because the water is clean.** A dilution ratio presumes a flowing reach whose discharge sets the denominator; in an estuary the mixing volume is set by lake level, seiche and wind. Serving a river 7Q10 to a bay outfall would be a **category error**, not a conservative approximation. `[reference: echo-sandusky-wwtp meta caveat]`

3. **No USGS gage is registered for the Sandusky basin.** `basin-screen` reports **0/31 POTWs screened, 0 violations** — where 0 means *not run*, **"UNSCREENABLE, NEVER UNAFFECTED,"** not clean. The profile's own reference gages (Huron River at Milan 04199000; Old Woman Creek 04199155) are in the **adjacent** Huron-Vermilion basin (HUC 04100012), not the Sandusky. `[verified: ONBOARDING.md basin-screen row; ECHO caveat]`

4. **The campus itself has no authorized process or cooling-water discharge.** The 2026-12-20 portal search found no individual NPDES permit; the statewide data-center general permit **OHD000001 was never finalized** (Ohio EPA "decided not to move forward," `[reference]`); the only sanitary connection is **0.0079 MGD** to the WPC (DSWPTI-251011). So there is presently **nothing to screen** from the campus into any reach. The **water draw** (Erie County supply) and its end use remain `[open]`. The company's "closed-loop water-glycol" cooling line is a press statement `[reference]`, not an instrument.

5. **The campus's actual surface-water discharge is to Mills Creek, a flowing reach — and it is unscreened.** The industrial-stormwater permit **2GR02489\*AG** discharges "to Mills Creek, via Outfall 001," and the isolated-wetland impacts sit in the **Mills Creek watershed**. Mills Creek is a tributary, not the bay — it *could* be low-flow screened in principle, but it has no gage and no 7Q10 in the corpus. The permit's **weekly PCB + metals** monitoring there is a brownfield-legacy condition, not data-center-operation signal. `[verified: data-centers.md §4]`

6. **The real receiving-water risk at Sandusky is loading to a nutrient-impaired Great Lake, not low-flow dilution.** The WPC permit (15.7 MGD average design flow — **not** the retired, sourceless 3.8 MGD) carries a phosphorus limit of 1.0 mg/l monthly, a **renewed general mercury variance** (annual avg ≤ 12 ng/L against a 1.3 ng/L WQBEL), 14 CSO outfalls (one, #019 Perkins St, to **Pipe Creek** not the bay), and a CSO Long-Term Control Plan targeting ≤4 overflow events/typical year. The governing question here is nutrient/mercury/CSO loading to western Lake Erie — a different screen entirely from Lima's effluent-dominated dry creeks.

**Design-flow reconciliation — now resolved in the profile.** The `3.8 MGD` once carried on the profile had no source; it was corrected to the permit's own **15.7 MGD** basis (confirmed by ECHO: City of Sandusky WPC = 15.7 MGD). One stale artifact remains: `2PF00001.npdes.yaml` warnings[8] still quotes the old "Sandusky WWTP (3.8 MGD)" profile comment that no longer exists (see follow-up F8).

## 3. Onboarding status against the gate

Backdrop, economics, hydrology-reference, and facility dimensions are **live**; the facility domain reads `live` on the wired PTI. Still open on the `ONBOARDING.md` blocking gate: per-jurisdiction **GIS connector** (the "known lift"), **civic-registry** enumeration, **self-research first pass**, and the value-review sign-off. Promotion to `live`/`selectable` is a separate, parity-gated manual edit and is **not** recommended until those clear.

---

## 4. Concrete, actionable follow-ups (candidate issues)

Ordered by investigative value. Items marked **(sharpens #…)** refine an item already on the register's "Instruments to pull" list; items marked **(new)** are gaps I surfaced.

- **F1 — Register the Sandusky River mainstem gage with a drainage-area rationale (new / hydrology).** The basin screens 0/31 because `mainstem-gages.yaml` has no Sandusky entry. Register one **with the explicit guardrail that it must NOT be aliased to Sandusky Bay or to Mills/Pipe Creek** — a river 7Q10 served to the bay outfall is a category error (§2.2). Scope: Sandusky River mainstem only.

- **F2 — Establish whether Mills Creek (the campus's actual stormwater receiving reach) is screenable (new / hydrology).** Mills Creek, not the bay, is where any screenable campus discharge lands (§2.5). Determine if a drainage-area 7Q10 can be derived (no USGS gage exists). This is the receiving-water reach that matters for the data-center thesis.

- **F3 — File the nine read-but-unvaulted Ohio EPA water instruments (sharpens #1384 / chain-of-custody).** `data-centers.md` §4 lists DSWPTI-251011 (approval+application), DSWPTI-250335, the 2IC00011 termination, the two stormwater NOIs (2GC07739, 2GR02489 + approval), and the two isolated-wetland permits (252279W, 262664W) — all pinned by sha256 but **"not filed"** (no vault credential in that session). Push to `data/documents/oepa/sandusky/`, then `watermark documents manifest --check --remote`.

- **F4 — Pull OPSB 26-0527 Staff Report + data-request responses (sharpens instrument #1).** DIS is reCAPTCHA-gated; needs a hand download. These should carry the **MW/IT-load behind "155 MVA / 540 MVA"** — the single most valuable missing number for the power basis.

- **F5 — Read the Ohio EPA VAP/brownfield file for 2509 Hayes Ave (sharpens instrument #2).** Interim RAP reportedly submitted (notice 2026-03-28/04-04); the Notice Registry page now 410s, so submission date is `[open]`. VAP files 322003519001/002 are index entries only.

- **F6 — Pull the KBI → Aligned deed and the Erie County water-service/tap record (sharpens instruments #5).** CAMA last-sale still reads 2008; the conveyance is `[open]`. The water-service agreement is the **open water-draw question** — the only path to a cooling/consumptive volume.

- **F7 — Ohio SOS + executed agreements → seed a Sandusky entity graph (new / entity work; sharpens #4, #6).** No structured entity extraction exists for Aligned (contrast Lima's Bistrozzi shell cluster). Pull SOS filings for Aligned Data Centers (NEO) Propco, LLC (shelve `sos/sandusky/`), the executed Res. 2023-184/214 agreements, and the AIP/MGX/BlackRock-GIP parent change (`[reference]` only, ~2026-07). Then re-run `entities`/`timeline` under `WATERMARK_SITE=sandusky` (addresses Caveat 1 and the unchecked "entity graph" gate box).

- **F8 — Clear the stale 3.8 MGD cross-reference in `2PF00001.npdes.yaml` warnings[8] (new / housekeeping).** The profile comment it cites no longer exists; the correction (15.7 MGD) is already in the profile. Surgical note update, low priority.

- **F9 — Stand up the Perkins Township / Erie County GIS connector (gate blocker).** The "known lift" and the last structural promotion blocker; parcel + Perkins zoning URLs are already wired in the profile.

- **F10 — Open a Title V watch on facility 0322022037 (new / watch-item).** The PTI calls Aligned Title V-major; no operating-permit application is in the chain. Watch Ohio EPA notices.

I did not fabricate any figure, line item, or source; every open question above is carried as `[open]` in the underlying record rather than filled by inference.
