# Fort Wayne data-center facility — discovery (Google "Project Zodiac")

Resolves **#360** (the data-center-activity dimension). The facility the registry carried as a
codename-only "confirmed" placeholder (`GCP`) is now **documented from the public record**. Tags
follow the project vocabulary (`[verified]` = primary/press/government source; `[reference]` =
authoritative outside data; `[inference]`; `[open]`).

This began as external public-record discovery, before any primary document was in the corpus. Two
sets have since been extracted: the IDEM permits ([`../idem/fort-wayne/`](../idem/fort-wayne/)) and
the two IURC orders in §4 ([`../grid/fort-wayne/`](../grid/fort-wayne/)). Where a primary record and
a press account below disagree, the primary record controls. The campus's load is still undisclosed.

## 1. The facility `[verified]`

| Field | Value |
|---|---|
| Operator | **Google** (Google Cloud / AI workloads — the registry `GCP` codename) |
| Local codename | **Project Zodiac** (the name on the local-government filings) |
| Location | Southeast Fort Wayne, Allen County, IN — E. Tillman & Adams Center Rds (Phase I); E. Paulding & 6015 Adams Center Rd (Phase II) |
| Scale | ~12-building campus on **700+ acres** (Phase II adds 5 buildings incl. an electrical-transmission building) |
| Investment | **$2 billion** (first disclosed "at least $845M" Jan 2024 → "$2B" by the Apr 2024 groundbreaking) |
| Jobs | ~1,000 temporary (construction); **~200 permanent** |
| Status | **Operational** — Phase I went live Dec 11, 2025; Phase III under environmental review (permit requested Mar 2026) |
| Serving utility | **Indiana Michigan Power (I&M)** — matches `serving_utility` (EIA #9324, AEP, IURC, PJM AEP zone) |

## 2. Timeline `[verified]`

- **Oct 2023** — a 12-building, 700+ ac campus ("Project Zodiac", mystery developer) first surfaces.
- **2023** — Fort Wayne approves a 10-year, **50% property-tax abatement (~$55.5M)**.
- **Jan 2024** — Google confirmed as the developer; "at least $845M".
- **Apr 26, 2024** — groundbreaking; investment restated at **$2B**.
- **Sep 16, 2025** — IDEM grants the Phase II wetland permit; an expansion (5 buildings) announced.
- **Dec 11, 2025** — Phase I goes **operational**.
- **Mar 2026** — Google requests the Phase III permit (under environmental review).

## 3. Incentives `[verified]`

10-year, **50% property-tax abatement ≈ $55.5M**, with a floor: the city receives **≥ $1M/yr from
2025**, rising to **$1.2M after four buildings** and upward as the campus grows. Rezoning approved
locally.

The figures above came from press. The Council papers are now held and read (#1452), and where they
differ they control. See [`incentive-instruments.yaml`](incentive-instruments.yaml).

- **All three abatement votes passed 7-0 with two absent:** the declaratory resolution on 2023-12-12,
  the confirming resolution and the Taxpayer Agreement on 2023-12-22. `[verified]` The signed
  agreement is not held. `[open]`
- **Council found Hatchworks' 2025 and 2026 filings compliant** along with other owners, 9-0 and 7-0.
  The lists print no job or payroll count. `[verified]`
- **A tax-increment area covers part of the campus.** Council approved adding about 418 acres on
  2024-10-08, 8-1. Growth in real-property tax there can fund projects across southeast Fort Wayne.
  `[verified]` The commission's final confirming resolution is not held. `[open]`
- **Hatchworks gave the City road frontage in 2024** for $0: 2.956 acres along East Tillman Road and 6.890
  along Adams Center Road outright, and an easement over 0.433 acre of East Paulding Road. The deeds cite
  the deed that brought the two large campus tracts to Hatchworks, Document Number 2024002585. `[verified]`
- **Council rejected a culvert contract 0-9 on 2026-01-13.** It would have paid Hatchworks $197,986.20.
  `[verified]` The City has since said the culvert was replaced and Google paid the full cost
  ([`city-utilities-fact-sheets.yaml`](city-utilities-fact-sheets.yaml)). `[reference]`

## 4. Energy / grid `[verified / reference]`

Both IURC orders are now held and extracted (#1451).

- **The Google / I&M contract, Cause No. 46276, approved 2026-04-29.** Google transfers accredited
  generating capacity to I&M and agrees to cut load on call, for bill credits. The commission found
  that Google bears the capacity arrangement's incremental costs and risks (p. 10). `[verified]` See
  [`iurc-46276-google-special-contract.yaml`](../grid/fort-wayne/iurc-46276-google-special-contract.yaml).
- **The order does not say which workloads are cut.** "Machine-learning workloads" is the trade
  press's description. `[reference]`
- **I&M energized the site in November 2024** (p. 2). `[verified]` That is when power was connected.
  The 2025-12-11 operational date in §1 is a press report of a later event.
- **The large-load tariff, Cause No. 46097, approved 2025-02-19.** The standard terms for new loads of
  70 MW or more at one site: 12 years or longer after a ramp of up to five, bills never below 80% of
  contracted capacity, and an exit fee of one to five years of minimum charges. `[verified]` A
  company rated at least A- and A3 with liquidity above ten times the requirement is exempt from
  posting collateral. Neither order says whether Google is. See
  [`iurc-46097-tariff-ip-large-load.yaml`](../grid/fort-wayne/iurc-46097-tariff-ip-large-load.yaml).
- **What is sealed.** The load, the contract length, the credits and the size of both commitments.
  Subdocket 46276 S1 will decide whether they stay sealed; no ruling is held. `[open]`
- Context (system-wide, not the campus alone): I&M projects **peak demand ≈ doubling to ~8,000 MW by
  2030** (from ~4,000 MW), driven by hyperscaler data centers. `[reference]` The 46097 order records a
  sworn figure for Indiana alone: ~2,800 MW rising past 7,000 MW by about 2030 (p. 4). `[verified]`
- **The campus's own MW load is NOT publicly disclosed.** `[open]` (see §5).

## 5. The power basis `[inference]`

The profile carries **~445 MW** of IT load (405–485), for the campus as permitted. The operating air permit
in force ([`48840f.idem.yaml`](../idem/fort-wayne/48840f.idem.yaml), issued 2026-06-01) covers 174 backup
generators and states each engine's output, 3,015 kW. The load is worked out from that: about 2.9 MW
electrical per unit, then the network's one-spare-unit convention.

- It is an estimate from backup capacity, not a disclosed load, and it is **not current demand**. The 34
  generators approved in 2024 account for about 87 MW. How many of the other 140 are built is `[open]`.
- It replaces ~90 MW, which covered only the first 34 generators and was worked back from heat input.
- Neither IURC order states a megawatt figure for the campus, so they neither confirm nor correct it.

## 6. The thesis read `[inference]`

- **Load, not jobs.** $2B capital + ~200 permanent jobs + a $55.5M abatement is the load-not-jobs
  subsidy shape the network exists to compare against Lima (`docs/ECONOMICS.md`). The Allen County
  information-sector LQ of 0.44 (county baseline) is consistent — the campus is an electricity/water
  load, not an employment base.
- **Receiving-water / opacity tie-in.** The campus (SE Fort Wayne, Adams Center Rd corridor) is filling
  **6+ acres of wetlands** across Phases I–II (3.6 ac + ~2.5 ac; mitigated via The Openings bank), in
  the Allen County / Upper Maumee (HUC-8 04100005) drainage `[inference]` — the same headwaters reach
  the Fort Wayne WWTP discharges to ([`wwtp-receiving-water.md`](wwtp-receiving-water.md)). Commenters
  flagged the wetlands' lost **stormwater-filtering** function; IDEM issued the Phase II permit
  **without the publicly requested hearing** — an opacity-of-process datapoint on the BOSC thesis.

### Water `[verified / reference]`

- **The campus's water use is estimated, on file and sealed.** The City gave the state commission an
  estimate for "a global technology company's data center" in its water rate case. The order of 2026-06-17
  (Cause No. 46311) keeps it secret at the City's request (pp. 22-25). `[verified]` The order does not name
  Google; that this is Google's campus is an `[inference]`. See
  [`iurc-46311-water-rates.yaml`](iurc-46311-water-rates.yaml).
- **Rates rise 5% a year for three years.** The order names no campus project among those being paid for.
  `[verified]` The capital plan behind it is not held, so campus work in it cannot be ruled out. `[open]`
- **The City says Google is paying** all of the $14 million East Transmission Main. It says a tank worth
  more than $12 million costs existing ratepayers nothing. `[reference]` No funding agreement is held.
- **The state approved the tank on 2026-01-28** (permit WS-13024): 2,000,000 gallons, at 5119 Adams Center
  Road. The City planned to start on 2026-02-12 and finish by 2027-05-28. `[verified]` The permit names the
  City's filtration plant and does not mention Google, a cost or a payer. The size is storage, not use. See
  [`ws-13024.idem.yaml`](../idem/fort-wayne/ws-13024.idem.yaml).
- **EMH&T submitted the tank's plans**, and was also Hatchworks' agent on the Phase 3 wetland and stream
  certification. `[verified]` Who hired the firm for the tank is not stated. `[open]`

## 7. Follow-up extraction targets (corpus-grounding) `[open]`

To move these facts from `[reference]`/press to corpus `[verified]` and to populate the power basis:

1. ~~**IDEM air permit** for the campus gensets~~ — extracted (`idem/fort-wayne/47378f.idem.yaml`, and the 2026 finals `48739f.idem.yaml` and
   `48840f.idem.yaml`).
2. **IURC docket(s)** — both final orders are extracted (§4). Still to pull: the 46276 S1 ruling, if one
   has issued; Attachment CRL-1R, the less-redacted contract; and the 46097 semi-annual reports.
3. **The executed Taxpayer Agreement and the land-sale agreement** (the bills and minutes are held, §3),
   and the recorded deed into Hatchworks, Allen County Document Number 2024002585.
4. **IDEM §401 / wetland permits** (Phases I–III) + the mitigation-bank record — the receiving-water /
   stormwater dimension.
5. **Water** — the 46311 compliance filing of 2026-07-10, the City's water service and funding agreements, and
   the tank's application and plans (WS-13024), which are not in the state's online file.
6. Local **rezoning** record for the Tillman/Adams Center & Paulding parcels (also unblocks the #362
   site footprint + SSURGO/GIS work).

## Sources

- [Gov. Holcomb announces Google $2B data center (IEDC)](https://iedc.in.gov/events/news/details/2024/04/26/gov.-holcomb-announces-google-is-building-a-2b-data-center-in-northeast-indiana)
- [Google announces $2bn Fort Wayne campus (DCD)](https://www.datacenterdynamics.com/en/news/google-announces-2bn-campus-in-fort-wayne-indiana/)
- [$2B Google data center now operational (WANE 15)](https://www.wane.com/top-stories/2-billion-google-data-center-now-operational-in-fort-wayne-outlines-its-plans-for-the-community/)
- [Investment grows to $2 billion (Inside INdiana Business)](https://www.insideindianabusiness.com/articles/google-data-center-project-in-fort-wayne-grows-to-2-billion)
- [Fort Wayne approves tax abatement (fwbusiness.com)](https://www.fwbusiness.com/news/government/article_dddc1c20-ed4b-55f6-8be5-89ff78a0876c.html)
- [Google–I&M demand-response approved by IURC (DCD)](https://www.datacenterdynamics.com/en/news/google-and-im-gain-regulatory-approval-for-demand-response-system-at-fort-wayne-data-center-in-indiana/)
- [I&M / Amazon / Google / Microsoft large-load interconnection rules (Utility Dive)](https://www.utilitydive.com/news/indiana-michigan-power-aep-amazon-google-microsoft-data-center-interconnect/733850/)
- [IDEM grants Phase II wetland permit (WANE 15)](https://www.wane.com/top-stories/idem-grants-wetland-permit-for-phase-ii-of-google-data-center-in-fort-wayne/)
- [Indiana approves wetlands expansion despite opposition (DCD)](https://www.datacenterdynamics.com/en/news/indiana-approves-expanding-googles-fort-wayne-data-center-campus-onto-protected-wetlands-despite-local-opposition/)
- [Google's agreement is very broad — on purpose (WANE 15)](https://www.wane.com/top-stories/fort-waynes-google-agreement-is-very-broad-on-purpose/)
