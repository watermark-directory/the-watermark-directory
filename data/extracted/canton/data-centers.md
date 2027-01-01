# Canton / Stark Co., OH — Data-Center Activity Register

Discover-and-pin register for the Canton watershed point (Nimishillen Creek → **Tuscarawas** →
Muskingum). Status **as of 2026-11-02** (#2210). Tags are BOSC evidentiary discipline:
`[verified]` = cited primary/government source, `[reference]` = secondary source (leads only, never
a finding), `[inference]` = arithmetic or pattern from cited inputs, `[open]` = not found in any
public source yet. **Nothing here is in the BOSC corpus yet.** This records the public record and
the primary instruments to *pull*, cited by URL. Every figure is cited or marked `[open]`. Do not
bridge the Lima/Allen County graph onto Stark County; there is no evidentiary link.

**The finding is three proposals and one ordinance, all from press.** The 2026-11-02 sweep read no
Stark County primary record: the Auditor's real-estate search was down for maintenance. Every
project figure below is `[reference]` until a deed, ordinance or abatement is pulled.

## Disambiguation guardrail — run first, always

- **Canton (city) and Perry Township, Stark County, Ohio** are the scope. Massillon is also in
  Stark County. Its tracker listings (Bitdeer Massillon, Harsh Avenue) are context and are not
  entered here.
- **Perry Township is not unique.** There are Perry Townships in Allen County (the Lima register's
  Breese Road site, which Microsoft dropped on 2024-10-16) and in other Ohio counties. A press item
  says Microsoft dropped a separate ~350-acre Perry Twp proposal, but which county it was in is
  `[open]`. Do not attribute any Microsoft Perry Twp item to Stark County until the county is
  confirmed.
- **The Midwest Digital Gateway developer is reported two ways**, as Corscale and as DAMAC Digital
  `[reference]`. This register says "Midwest Digital Gateway" and leaves the developer `[open]`.

## 1 — Midwest Digital Gateway (southeast Canton)

- **Site:** about **162 acres** (163.5 in one source) southeast of Millerton St & Central Ave SE,
  annexed into the City from Canton Twp in 2025 `[reference]` (Canton Repository via Yahoo;
  Construction Review Online).
- **Scale.** [reference] [Affinius Capital](https://affiniuscapital.com/projects/mdg/)
  identifies 312 MW as total AEP utility power under a service agreement for four buildings
  totaling 995,788 gross square feet. [inference] The network screen at 75–250 W per gross
  square foot gives 74.7–248.9 MW IT. [open] The executed agreement, actual IT demand and
  final equipment. The reported investment is about $2.9 billion [reference].
- **Cooling.** [reference] [Corscale’s community presentation, p. 9](https://www.mdgcanton.com/Corscale_MDG-Community_Meeting_Presentation.pdf#page=9)
  describes outside air for most of the year and water assistance in the warmest
  months to avoid running chillers. [inference] Use the seasonal hybrid category.
  [open] Specific equipment, evaporative efficiency and realized duty cycle.
- **Abatement and water service.** [verified] [Council minutes, November 2, 2026, pp. 2–3](https://cantonohio.gov/AgendaCenter/ViewFile/Minutes/_11022026-1188#page=2)
  record approval of ordinance 171/2026 authorizing agreements with MDG Canton
  Purchaser LLC (7–4), and 175/2026 approving the Millerton Street SE water
  main extension (11–0). [open] Executed terms and any guaranteed water volume.
- **Land:** press reports a **$72.9 million** sale to **MDG-Canton Purchaser LLC** (also printed
  "MDG Canton Purchaser LLC") `[open]`. **Unverified.** On 2026-11-02 the Stark County Auditor's
  real-estate search returned "currently unavailable due to maintenance", so no deed, parcel
  number, grantor or price was confirmed.
- **Tenant:** AWS is reported as a prospective tenant `[open]`.

### Water / hydrology hook

- [reference] Page 9 of the presentation resolves the developer FAQ’s averaging
  period. About **400,000 gallons is a peak day**, expected only a handful of
  times each summer. Monthly daily averages are 55,000 in June, 165,000 in July,
  150,000 in August and 45,000 in September. May and October have small unlabeled
  bars. The four labeled months imply about 12.765 million gallons combined.
  [open] Annual gallons, cooling-only intake, evaporation and sewer returns.

### Hydrology screen

- [inference] The [generic hybrid model](../../reference/oepa/cooling-reconciliation.yaml)
  assumes 161.8 MW IT and five months of full assistance. Its 0.96 MGD annual
  average makeup exceeds even the projected campus peak. The implied full-assist
  rate is about 2.31 MGD versus a projected July mean of 0.165 MGD. The seasonal
  mechanism has direct support. The default intensity and hours of assistance
  do not. Keep the projection separate from metered makeup and service limits.

## 2 — Panattoni "Project Shelby" (East Side, former Ford site)

- **324 MW**. A public open house was held in August 2026 `[reference]` (WYSU, 2026-08-19).
- Parcel, abatement and water draw: `[open]`.

## 3 — Panattoni, Perry Township (Faircrest St SW)

- About **100–105 acres**, **240 MW** `[reference]` (Baxtel; CleanView).
- Township trustees endorsed a 75% abatement on March 24 `[reference]`; the year is `[open]`. It
  still needs action by Canton (under the JEDD) and by the Stark County commissioners
  `[reference]`.

## 4 — Canton Codified Ordinances Ch. 1148 (data-center regulations)

- Canton City Council passed a Chapter **1148** data-center ordinance **8–3**, reported July 2026
  `[reference]` (Spectrum News, 2026-07-28). The ordinance number, text and roll call are `[open]`.

## Instruments to pull (priority order)

1. **Stark County Recorder/Auditor: the MDG-Canton Purchaser LLC deed**, with parcel numbers,
   grantor, price and conveyance-fee statement. Retry once the Auditor's search is back from
   maintenance. This is the one primary that would turn §1 from press into record.
2. **Canton Ch. 1148 ordinance** as passed, with the 8–3 roll call.
3. **The executed CRA agreement** authorized by ordinance 171/2026.
4. **Perry Twp trustee minutes** for the March 24 abatement endorsement (fixes the year) and the
   JEDD agreement.
5. **Ohio SOS:** MDG-Canton Purchaser LLC (formation, agent, organizer).

## Sources

- <https://constructionreviewonline.com/2-9-billion-canton-data-center-plan-puts-jobs-power-and-community-concerns-in-spotlight/>
  `[reference]`
- <https://morethanjustparks.com/data-center-tracker/midwest-digital-gateway-damac-digital-southeast-canton-oh--b0dace31-3000-4a0d-bfc5-dfa5be8e2c75>
  `[reference]`
- <https://wysu.org/ohio-news/2026-08-19/canton-residents-worry-a-massive-data-center-will-ruin-their-neighborhood>
  `[reference]`
- <https://baxtel.com/data-center/panattoni-perry-township-dc> `[reference]`
- <https://cleanview.co/data-centers/ohio/2294/panattoni-perry-township-data-center> `[reference]`
- <https://spectrumnews1.com/oh/columbus/news/2026/07/28/zoning--canton--data-centers--regulations--stark-county->
  `[reference]`
- <https://realestate.starkcountyohio.gov> — Auditor search, down for maintenance 2026-11-02

## Construction coverage and cooling scope, January 1, 2027

[verified] [Ohio EPA’s December 31 construction list, p. 658](https://dam.assets.ohio.gov/image/upload/epa.ohio.gov/Public/DSW/Construction.pdf#page=658)
names MDG Canton Purchaser LLC at Millerton Street SE and Central Avenue SE,
3GC17126*AG, issued August 7, 2026. Its 102 acres describe construction disturbance.
[reference] [Corscale](https://www.mdgcanton.com/) describes local ambient conditions
and discusses recirculation generally. The separate presentation cited in §1 gives seasonal operation and peak use.
