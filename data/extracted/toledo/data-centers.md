# Toledo / Lucas Co., OH — Data-Center Activity Register

Discover-and-pin register for the Toledo watershed point (Maumee mouth → Lake Erie). Status **as of
2026-12-18** (#1266). Tags are BOSC evidentiary discipline: `[verified]` = cited primary/government
source, `[reference]` = secondary source or a party's own self-report (leads only, never a finding),
`[inference]` = arithmetic or pattern from cited inputs, `[open]` = not found in any public source
yet. Nothing here is fabricated; every figure is cited or marked `[open]`.

**Primary instruments are now held.** On 2026-12-18 the City of Oregon's own published record of the
land sale and the developer negotiation was captured into the vault, `data/documents/toledo/oregon/`
(eleven files, see its `filename-map.yaml`). The structured records are
[`oregon/2024-11-14-capacity-psa.parties.yaml`](oregon/2024-11-14-capacity-psa.parties.yaml) and
[`oregon/2026-08-25-vantage-eda-term-sheets.parties.yaml`](oregon/2026-08-25-vantage-eda-term-sheets.parties.yaml).

## Disambiguation guardrail — run first, always

- **Adjacency is not identity.** The one project here is in the **City of Oregon**, Lucas County —
  county-adjacent to the Toledo point, not the Toledo point. Nothing found for a data center in the
  City of Toledo itself. The one place the City of Toledo appears is as a *landowner* east of Wynn
  Road (§1.4).
- **Oregon, Ohio ≠ the State of Oregon** (whose data-center advisory work is unrelated).
- **Capacity, LLC is a Florida LLC** in every executed instrument, signed by **John D. Martin**,
  Managing Director. "Capacity LLC" letters to the City are signed by **William Turner**, Managing
  Director, on Reston, Virginia letterhead. Press called it "Capacity Infrastructure LLC". Whether
  these are one entity is `[open]`; cite the name the instrument uses. Capacity is the intermediary,
  not the end user, and the PSA says it "intends to sell the Property after Closing".
- **Two foundation names.** The PSA preamble names the Oregon on the Bay Regional Economic
  Development Foundation; its signature pages read Oregon Economic Development Foundation. Same
  entity or not is `[open]`.
- The Napoleon spill file ([`napoleon-spill/`](napoleon-spill/)) is unrelated to this register.

## 1 — Oregon: Capacity → Vantage, Wynn & Corduroy roads (Cedar Point Industrial Park)

### 1.1 — The land sale `[verified]`

- **Purchase and Sale Agreement, effective 2024-11-14**, authorized by Ord. 183-2024 (passed
  2024-11-04). Sellers: the City of Oregon (Mayor Michael J. Seferian) and the Foundation (Timothy
  G. Pedro, President). Buyer: Capacity, LLC (John D. Martin). **$17,300,000 for ~168.452 acres**,
  "for eventual use as a data center". `[verified: PSA pp. 1-2, 19-21]`
- **UpTerra Group, LLC** (John D. Martin) and **HighGround Commercial Investments, LLC** (H. Gabriel
  Uhrig) sign as guarantors of the §11(J) inspection indemnity only, not the price. `[verified: PSA
  pp. 10, 22]`
- **Amended three times**, raising the price to $17.4M (2025-08-11, Ord. 128-2025, 6-0-1) and then
  **$18.0M for ~176.666 acres** (2026-01-29, Ord. 020-2026). `[verified]`
- **Closing is conditioned on an Economic Development Agreement** that Council approves at its
  discretion (§11(H)). No closing, deed or executed EDA is held. `[open]`

### 1.2 — On-site gas was in the contract `[verified]`

As executed, the PSA requires zoning for "a data center development and corresponding onsite power
generation", a natural-gas pipeline to the property, "emission permitting and state registration
for onsite generation for installing natural gas power modules", and a PPA for "a new natural gas
power plant" with "behind-the-meter financing" (PSA §11(B)-(E), pp. 7-8). The gas-plant PPA
contingency was replaced by a grid **load study** (2nd amendment) and then by an **electric
infrastructure** contingency for a utility switchyard (3rd amendment). The pipeline and emissions
contingencies were extended to **2026-09-30**, not removed.

- `[reference]` 13abc (2026-07-29) reported 828 MW of on-site gas "per Capacity's website". The
  instruments state no MW. Capacity's 2026-09-09 letter says "Onsite natural gas turbines are no
  longer being planned" and gives "up to a 500 MVA utility load".
- `[reference]` Vantage's 2026-09-28 presentation: **316.8 MW IT** in three buildings, ~475 MW
  consumption at full load, FirstEnergy grid power, closed-loop cooling, domestic water under
  25,000 gpd, diesel backup generators "still to be designed". A developer's self-description.
- No OEPA air PTI or OPSB filing for on-site generation has been found. `[open]`

### 1.3 — The Vantage negotiation (proposals, not agreements) `[verified]` as proposed

- **Vantage Data Centers Management Company, LLC** proposed EDA terms on 2026-08-25: 4701 Corduroy
  Rd, ~213.799 acres, ~$1.1B initial investment, a 15-year 100% CRA then a PILOT capped at $10M, and
  three $2M payments. The City countered on 2026-09-22 with a 93% / $14M PILOT, four $5M payments
  and a 55 dBA limit at $10,000 per occurrence. Neither is binding (every page says so).
- Vantage's draft has the City affirm "the Company has a vested right to develop the Project" and
  confirm a **zoning verification letter to UpTerra Group, LLC dated 2025-10-22**. That letter is
  not held. `[open]`
- Vantage targeted Council approval on **2026-10-26**, eight days before the election. Whether
  Council voted is `[open]`.

### 1.4 — East of Wynn Road: the City of Toledo's land `[reference]`

Capacity's 2026-08-27 letter says that in 2025 it explored a second site east of Wynn Road for a
separate user, approached **City of Toledo** officials about Toledo-owned property there (which
"would require regulatory and legislative approvals to relocate the prospective reservoir"), paused,
and ended the effort after 2026-02-23. This is a party's own account. What Toledo owns there and
what "the prospective reservoir" is are `[open]`.

### 1.5 — The contested third-amendment vote `[verified]`

Ord. 020-2026 passed **3-2 with one abstention** and one member excused, its emergency clause
struck. The City bound its Acting Law Director's opinion, which held the vote sufficient under
Robert's Rules, and the Ohio Attorney General's reply declining to opine into the published
instrument. The memorandum says the abstaining member "owns a piece of land that could potentially
be purchased for an economic development project discussed in Ordinance No. 20-2026". Who, and
which land, is `[open]`. Whether 3 of 6 members present is "a majority of the members of the
Council present" (Charter §III-6) is a legal question this register does not answer.

## 2 — Oregon charter amendment: data centers over 25 MW (Issue 25, 2026-11-03)

- `[reference]` **Passed**, about 60% yes (13abc 2026-11-04); the network roundup carries 61%
  (`local-ballot-2026-11.yaml` `returns`). No vote counts and no certification are held.
  `lucascountyohiovotes.gov` answered 403 behind a Cloudflare challenge on 2026-12-18, and
  `boe.ohio.gov` has no Lucas results path (404). `[open]`
- `[reference]` Mayor Steven Salander said the city had received notice that Vantage "is not
  pursuing the project any further due to the outcome of the election", and that the city is
  waiting on Capacity, which holds the purchase agreement, and cannot market the land meanwhile
  (WTOL, Faith Zochowski, 2026-11-07). No Vantage letter is held.
- `[inference]` The PSA lets the buyer terminate if voters reverse the **zoning** by referendum
  (§11(B)). Issue 25 is a **charter amendment**, not a zoning referendum, so the contract does not
  name it. Its effect on the PSA runs through the EDA contingency (§11(H)), if at all. `[open]`

## Instruments to pull (priority order)

1. Lucas County BOE: the certified 2026-11-03 return for Issue 25, plus the certification and part
   petitions (R.C. 149.43; the web route is behind a bot challenge).
2. City of Oregon: any notice of termination, extension or deposit refund under the PSA after
   2026-09-30, and Vantage's withdrawal notice (R.C. 149.43).
3. The 2025-10-22 zoning verification letter to UpTerra Group, LLC; Ord. 183-2024 and 140-144-2025.
4. Ohio and Florida SOS records for Capacity, LLC, UpTerra Group, LLC and HighGround Commercial
   Investments, LLC, and for both foundation names.
5. Lucas County Auditor: the owner of each PSA parcel (Exhibit A), and the City of Toledo's parcels
   east of Wynn Road.
6. OEPA eDocument / air permits for the Wynn–Corduroy parcels; any OPSB docket.

## Sources

- City of Oregon, "Oregon Industrial Park: Information on Data Centers":
  <https://oregonohio.org/oregon-industrial-park-information-on-data-centers/> — the eleven captured
  files are listed with URLs in `data/documents/toledo/oregon/filename-map.yaml` `[verified]` (the
  instruments) / `[reference]` (the developer's letters and presentation)
- 13abc 2026-07-29: <https://www.13abc.com/2026/07/29/oregon-officials-eye-vantage-data-centers-proposed-development-near-wynn-corduroy-roads/> `[reference]`
- 13abc 2026-08-19: <https://www.13abc.com/2026/08/19/oregon-voters-decide-fate-large-scale-data-centers-november/> `[reference]`
- 13abc 2026-11-04: <https://www.13abc.com/2026/11/04/oregon-approves-data-center-restriction-charter-amendment/> `[reference]`
- WTOL 2026-11-07 (Yahoo syndication): <https://www.yahoo.com/news/us/articles/not-not-now-voters-approve-041651798.html> `[reference]`
