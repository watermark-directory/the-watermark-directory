# Primary evidence for 19 active data center projects

January 1, 2027 · Public material only. No records requests sent.

**Only Piketon explicitly gives critical IT capacity.** It describes a planned buildout.
None of the 19 figures measures live demand. The 18 projects with a primary numerical input include
seven generator fleets, six floor areas, two gross capacities and two first-party ceilings
as well as Piketon. The last two ceilings have uncertain scope. Excluding them leaves **16**
with a defined physical basis. Coshocton's estimate still depends on reporting.

**15 cooling models have project-specific primary support.** Four use regulator or engineering
documents and eleven use project statements or public proceedings. Two more have partial
support and two extrapolate operator practice. A source can establish the proposed mechanism
while leaving duty cycle, water consumption and as-built equipment open.

## How to read the estimates

The population includes every non-withdrawn data center in the facility feeds, including
secondary facilities at utility sites. Site links lead to local source registers.
The MW column shows the current central scenario, including cases where the model carries
a ceiling as its central value. Do not add the rows. Scopes and buildout dates differ.

- **Fleet** applies redundancy and conversion assumptions to permitted backup equipment.
- **Area** uses 75–250 IT watts per gross square foot. The central case uses 162.5 W/sq ft.
- **Gross** divides campus power by an assumed power usage effectiveness.
- **Ceiling** retains the first party's upper figure without assuming it is contracted IT.

## Project ledger

| Site | IT MW | Estimate basis and primary input | Cooling model | Evidence and limits |
| --- | ---: | --- | --- | --- |
| [bowling-green](../../extracted/bowling-green/data-centers.md) | 116.2 | **area** · [Meta](https://datacenters.atmeta.com/2025/04/hello-bowling-green/) initial 715,000 sq ft only | closed loop dry | **project** · [Meta letter p. 1](https://www.middletontownship.com/wp-content/uploads/2026/01/Meta-Middleton-Township-Letter-010726.pdf#page=1) specifies dry coolers. District reservation remains unresolved. |
| [canton](../../extracted/canton/data-centers.md) | 161.8 | **area** · [Affinius](https://affiniuscapital.com/projects/mdg/) reports 995,788 sq ft and 312 MW utility service | hybrid adiabatic | **mixed** · [Corscale](https://www.mdgcanton.com/) confirms ambient air. Evaporative assistance relies on the Canton Repository. |
| [coshocton](../../extracted/coshocton/data-centers.md) | 340 | **reported** · Port Authority director via [Athens County Independent](https://athensindependent.com/data-centers-across-appalachian-ohio/), unspecified full-build basis | closed loop dry | **project** · [Aligned FAQ p. 2](https://aligneddc.com/wp-content/uploads/2026/06/Aligned_Community-FAQs_Coshocton-County.pdf#page=2) identifies air rejection and a sealed loop. |
| [findlay](../../extracted/findlay/data-centers.md) | 113.2 | **gross** · One Power S-1 0001628280-25-002278 and [MARA](https://www.mara.com/locations), 150 MW mining buildout | dry air | **fleet** · MARA Ohio testimony June 4 and environmental response §3.6.1 cover mining. Site equipment and AI conversion remain open. |
| [fort-wayne](../../extracted/fort-wayne/data-centers.md) | 445 | **fleet** · [IDEM 003-48840-00530 A.2](../../extracted/idem/fort-wayne/48840f.idem.yaml), 174 engine ratings require electrical conversion | evaporative tower | **document** · A.3 and p. 135 describe 64 wet towers. Each 6,000 gpm rating measures recirculation. |
| [hamilton-middletown](../../extracted/hamilton-middletown/data-centers.md) | 143 | **area** · [Prologis forum p. 5](https://trentonoh.gov/DocumentCenter/View/2403/Prologis-and-Staff-Public-Forum-Agenda-?bidId=#page=5), four 220,000 sq ft buildings in Trenton | hybrid adiabatic | **project** · Slide on p. 6 describes outdoor air with direct evaporation about 3% of the year. |
| [johnstown](../../extracted/johnstown/data-centers.md) | 71 | **ceiling** · Cologix [COL7](https://cologix.com/data-centers/columbus/col7/) 50 plus [COL8](https://cologix.com/data-centers/columbus/col8/) 21 MW. IT share unspecified | closed loop dry | **project** · Cologix November 13 project update describes dry coolers and recirculation. |
| [lima](../../extracted/lima/data-centers.md) | 275 | **fleet** · Ohio EPA notices 3987141 and 3987144, 114 hall units at 2.75 MW. Final ratings redacted | evaporative tower | **document** · [P0138965 pp. 64–65](https://h14221.hylandcloudgov.com/publicportal/ViewDocument.aspx?docid=4132514) regulates drift and circulating solids for 36 wet towers. |
| [new-albany](../../extracted/new-albany/data-centers.md) | 224.4 | **fleet** · Ohio EPA P0134868 pp. 7–8 and 25, NAL1 P001–102 | closed loop dry | **fleet** · [QTS greenfield standard since 2019](https://q.com/resources/do-data-centers-use-a-lot-of-water/) applied to two Beech Road buildings. Local exceptions unknown. |
| [piketon](../../extracted/piketon/data-centers.md) | 8000 | **disclosed** · [SB Energy S-1/A](https://www.sec.gov/Archives/edgar/data/0002133037/000162828026075026/sbenergy-sx1a3.htm), PORTS-Pike and GW-IT definitions, 17 proposed buildings | closed loop dry | **project** · [OpenAI PORTS-Pike announcement](https://openai.com/index/openai-joins-ports-pike-project/) describes recirculation and air cooling. |
| [portsmouth](../../extracted/portsmouth/data-centers.md) | 227.5 | **fleet** · Ohio EPA P0140356, DC1/DC2 only, 94 × 2.75 MW | dry air | **document** · [Responses 15 and 18](../../extracted/oepa/portsmouth/P0140356.pti.yaml) expect air cooling. The 32 towers belong to possible DC3/DC4. |
| [sandusky](../../extracted/sandusky/data-centers.md) | 480 | **fleet** · Ohio EPA P0137086 groups 1–4, 182 hall units excluding house generators | closed loop dry | **mixed** · [Aligned Ohio](https://aligneddc.com/northeast-ohio-data-centers/) supports a chilled loop. NEO-01 air-cooled chillers come via Spectrum News. |
| [sidney](../../extracted/sidney/data-centers.md) | 445 | **fleet** · Draft P0141118, eDoc 4330768, CMH232. Final configuration open | hybrid adiabatic | **project** · AWS September 3 webinar 28:57–29:18 describes evaporative assistance about 3% of the year. |
| [springfield](../../extracted/springfield/data-centers.md) | 84 | **fleet** · Ohio EPA P0137676 §C.1, B004–051, 48 × 2 MW | closed loop dry | **project** · [City FAQ](https://springfieldohio.gov/5c-data-center-faqs/) specifies non-evaporative cooling. |
| [troy-piqua](../../extracted/troy-piqua/data-centers.md) | 113.8 | **area** · [Piqua project page](https://piquaoh.gov/1673/Data-Center-Project), two buildings totaling 700,000 sq ft | closed loop dry | **project** · July 7 commission minutes pp. 13–14 and Meta describe dry cooling for two buildings. Water agreement anticipates evaporation. |
| [urbana](../../extracted/urbana/data-centers.md) | 74.8 | **area** · [Project overview p. 3](https://www.urbanaohio.com/uploads/1/2/4/6/124631710/project_overview_-_urbana_technolody_hub.pdf#page=3), single-story footprint about 460,000 sq ft | closed loop dry | **project** · [Developer](https://www.urbanaohiodatacenter.com/sustainability) describes air heat rejection without evaporation. |
| [van-wert](../../extracted/van-wert/data-centers.md) | 500 | **ceiling** · [Thor announcement](https://www.globenewswire.com/news-release/2025/08/19/3135865/0/en/Thor-Equities-Group-Expands-Portfolio-with-Key-Acquisition-in-North-America-s-Leading-Data-Center-Corridor.html) gives a delivery ceiling. QTS has yet to confirm the load | closed loop dry | **project** · [QTS](https://q.com/data-centers/van-wert/) describes no continuing cooling consumption after fill. |
| [west-union](../../extracted/west-union/data-centers.md) | 1007.8 | **gross** · Buck Canyon signed application, Ohio EPA 4289717 pp. 7 and 49 block 19, 1,300 MW campus design | hybrid adiabatic | **project** · [Amazon Adams County brochure](https://amazon.adamscountyoh.gov/) specifies outside air with water assistance during hot periods. |
| [wilmington](../../extracted/wilmington/data-centers.md) | 312.1 | **area** · [Port Authority FAQ](https://www.chooseclintoncountyoh.org/news/data-center-faqs) gives 1,920,299 sq ft for nine buildings. Revision unresolved | hybrid adiabatic | **document** · Bohler March 2 response pp. 3–4 specifies air-side evaporation about eleven days per year. |

## Decisions and open questions

- **Bowling Green** now uses 53.6–178.8 MW with a 116.2 MW midpoint. The press-reported
  180 MW peak, grid planning figures and Apollo plant rating remain separate comparisons.
- **Lima** and **Portsmouth** move to document support. Lima's water use effectiveness
  and concentration cycles still require assumptions. Portsmouth covers only the first pair.
- **Coshocton** needs a filing or customer announcement that defines the power boundary.
  Frontier advertises the same 340 MW for [parcel A](https://frontier-companies.com/property/cip-parcel-a/?es_category%5B0%5D=225)
  and [parcel B](https://frontier-companies.com/property/cip-parcel-b/?pdf=4890#page=3).
  The repeated availability figure cannot establish an allocation to Aligned.
- **Canton and Sandusky** need direct equipment descriptions for the specific campuses.
  **Findlay and New Albany** need site-level confirmation of operator practice.
  Retain the existing reference grades in all four cases.

## Reproduction

After exporting all sites through `mise run //web:check`, read `web/sites/*/feeds/facility.json`.
Select `kind == data_center` and `status != withdrawn`. Match site and facility key to
[the snapshot](manifest.yaml). The audit categories describe the underlying evidence
separately from the feed's provenance fields. The latter retain the original distinction
between document evidence and public statements.
