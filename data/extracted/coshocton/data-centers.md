# Coshocton / Coshocton Co., OH — Data-Center Activity Register

Discover-and-pin register for the Coshocton watershed point (Tuscarawas + Walhonding → Muskingum).
Status **as of 2026-11-02** (#1281). Tags are BOSC evidentiary discipline: `[verified]` = cited
primary/government source, `[reference]` = secondary source or a party's own self-report (leads
only, never a finding), `[inference]` = arithmetic or pattern from cited inputs, `[open]` = not
found in any public source yet. **Nothing here is in the BOSC corpus yet**; this records the public
record and the primary instruments to *pull*. Nothing here is fabricated; every figure is cited or
marked `[open]`.

**The finding is an announced campus with no instrument found.** The only source is the
developer's own material.

## Disambiguation guardrail — run first, always

- **Coshocton County, Ohio (FIPS 39031).** Conesville is in Coshocton County, south of the City.
- **"CMH" is the developer's market code (Columbus), not a location.** Aligned's "CMH-02" is at
  Conesville, not in Franklin County; it does not enter the Columbus register.

## 1 — Aligned Data Centers "CMH-02" (Conesville Industrial Park)

- About 197 ac at the Conesville Industrial Park, the former AEP Conesville plant site; announced
  July 2025; a community FAQ posted June 2026 `[reference]` — the developer's own document.
- Construction coverage is documented below. Deed, CRA, PILOT, air PTI and operating discharge `[open]`.
- MW and investment: `[open]` from any primary source.
- **Context, `[verified]`:** the City of Coshocton WWTP permit (NPDES 0PD00004) lists the
  Conesville Power Plant among the industrial users that **formerly** contributed and have
  ceased (`data/extracted/oepa/coshocton/0PD00004.npdes.yaml`). This confirms the plant is closed;
  it says nothing about the campus.

### Water / hydrology hook

[reference] The [Coshocton County FAQ, p. 2](https://aligneddc.com/wp-content/uploads/2026/06/Aligned_Community-FAQs_Coshocton-County.pdf#page=2)
describes an air-cooled system recirculating deionized water with initial fill and maintenance
needs. [open] Actual volumes and source. The former plant's water infrastructure on the Muskingum is the
obvious candidate supply; that it will be reused is an `[inference]` with no source.

### Hydrology screen

`[open]`.

## Instruments to pull (priority order)

1. **Coshocton County recorder** — the Conesville Industrial Park transfer(s) to an Aligned
   entity.
2. **County / port authority incentive instruments** (CRA, enterprise zone, PILOT).
3. **Ohio EPA air PTI** search for Conesville.
4. **Ohio SOS** — the Aligned operating entity registered for the site.

## Sources

- <https://aligneddc.com/wp-content/uploads/2026/06/Aligned_Community-FAQs_Coshocton-County.pdf>
  — developer FAQ `[reference]`.
- `data/extracted/oepa/coshocton/0PD00004.npdes.yaml` — City of Coshocton WWTP permit
  `[verified]`.

## Reported buildout, December 31, 2026

[reference] Port Authority director Tiffany Swigert identified a final capacity of
340 MW in the [Athens County Independent](https://athensindependent.com/data-centers-across-appalachian-ohio/).
[Ask the Grid](https://askthegrid.com/assets/facilities/aligned-cmh-02-conesville-data-center-campus)
also lists 384 MW from an analyst report without a defined basis. Use the attributed
local figure once. [inference] Treating 340 MW as total power at PUE 1.50 implies
226.7 MW IT. Treating it as IT sets the high case at 340 MW. [open] Electrical basis,
phase boundaries, actual loading and the reason the figures differ.

## Power estimate scope, January 1, 2027

[reference] Frontier lists 340 MW of available electrical capacity for both
[Conesville Industrial Park A](https://frontier-companies.com/property/cip-parcel-a/?es_category%5B0%5D=225)
and [B](https://frontier-companies.com/property/cip-parcel-b/?pdf=4890#page=3).
Neither listing names Aligned as the customer. Do not sum the listings or use
the repeated number as independent confirmation of CMH-02 demand.

## Construction coverage and electrical scenarios, January 1, 2027

[verified] The [December 31 Ohio EPA construction list, p. 86](https://dam.assets.ohio.gov/image/upload/epa.ohio.gov/Public/DSW/Construction.pdf#page=86)
identifies Aligned Data Center, Conesville Data Center CMH02, 0GC04677*AG,
issued April 1, 2025, at 47201 County Road 273. That matches [Aligned’s CMH-02 tab](https://aligneddc.com/northeast-ohio-data-centers/).
The 92.66 acres measure land disturbance. The 197 acres describe the campus.
Neither can substitute for gross building floor area. The same page lists a
separate industrial park force main at the same address under 0GC04835*AG.

[reference] Frontier’s parcel A listing above identifies the 340 MW option as
existing 138 to 13.8 kV substation service and separately offers new service.
[open] No customer allocation or IT share is stated. [inference] If the reported
340 MW at buildout is gross, dividing by the [dry PUE range](../../reference/compute/rack-density.yaml)
of 1.15–1.50 yields 226.7–295.7 MW IT, or 256.6 MW at 1.325. The model retains
the 340 MW ceiling because the reported number could already describe IT.
