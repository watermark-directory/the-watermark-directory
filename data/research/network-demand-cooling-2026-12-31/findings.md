# IT capacity and cooling across 49 sites

December 31, 2026. This review checked the facility feed for every site against the
registry and available local project records, then followed promising leads in published
filings, municipal pages, operator disclosures and reporting. It was a targeted public
search. An open field means the records reviewed did not settle it. No requests were sent.

## What changed

The original feeds covered 15 data-center records at 14 sites. The revised feeds cover
**20 records at 19 sites**. The five additions sit beside the local treatment works.
The plant remains the primary facility in each case. Its service territory, maps and
modeled impacts do not establish the campus's usage. Follow the individual campus study
for project-specific figures. The other 30 sites have no structured data-center row.
The cooling setting on a treatment plant says nothing about a nearby project.

- **Piketon.** [SB Energy's filing](https://www.sec.gov/Archives/edgar/data/2133037/000162828026075026/sbenergy-sx1a3.htm) defines PORTS as 17 buildings with approximately
  8 GW of critical IT capacity. The filing excludes ancillary loads in its definition
  of GW-IT. [OpenAI's announcement](https://openai.com/index/openai-joins-ports-pike-project) confirms the scale and describes air-cooled
  recirculation. [verified] The design value is a single point, displayed once as
  8,000 MW. [open] Actual demand and cooling water volumes. The separate power plants
  have their own cooling requirements.
- **Canton.** [Affinius](https://affiniuscapital.com/projects/mdg/) describes a 312 MW utility agreement and 995,788 gross
  square feet across four buildings. [inference] Multiplying by the existing 75–250
  W per square foot gives 74.7–248.9 MW IT, midpoint 161.8 MW. [Open cooling question](https://www.mdgcanton.com/)
  concerns the particular heat rejection equipment. The public page discusses general
  industry practice.
- **Sandusky and Coshocton.** [Aligned's Ohio page](https://aligneddc.com/northeast-ohio-data-centers/) identifies both campuses.
  [NEO-01 reporting](https://spectrumnews1.com/oh/cleveland/news/2026/12/03/lake-erie--data-centers--water--great-lakes--health) quotes the operator on air-cooled chillers. The
  [Conesville FAQ](https://aligneddc.com/wp-content/uploads/2026/06/Aligned_Community-FAQs_Coshocton-County.pdf#page=2) specifies a sealed loop with air-cooled heat rejection.
  Both describe planned designs [reference]. Sandusky's generator estimate covers
  four permitted buildings. The first building's design may change in later phases.
- **Sidney.** [City summary](https://sidneyoh.com/526/Sidney-Data-Center-FAQ) and [webinar transcript](https://redtaperecordings.com/m/sidney-oh-2026-09-09-amazon-data-center-community-information-session-webinar-9?t=1737) support a seasonal
  evaporative design [reference]. The roughly 3% refers to time. It cannot be
  applied to peak flow to derive annual withdrawal. The [service agreement](../../extracted/sidney/incentive-instruments.yaml)
  projects 4.60 million gallons withdrawn and 1.16 million returned annually.
  The difference is 3.44 million gallons [inference]. Municipal supply and sewer
  records explain why facility-level withdrawal and outfall registries cannot verify
  this balance. The generic hybrid model's warm-season scenario is a comparison only.
- **Johnstown.** [Cologix](https://cologix.com/news/cologix-shares-johnstown-data-center-project-update-reinforces-commitment-to-local-community/) describes dry coolers and recirculation. It labels
  [50 MW](https://cologix.com/data-centers/columbus/col7/) and [21 MW](https://cologix.com/data-centers/columbus/col8/) as site capacities. Their IT portions remain open.
- **Hamilton-Middletown.** Prologis described [evaporative assistance](https://www.wosu.org/2026-03-25/data-center-trenton-plans-pushback) about
  3% of the year in Trenton. [Construction and litigation](https://www.wcpo.com/news/local-news/prologis-sues-trenton-over-voter-approved-data-center-restrictions-as-project-mila-construction-continues) leave final scale open.

Six campus cooling methods now have a project-specific reference that was previously
absent from the feeds. These are design descriptions pending equipment verification.
With IT estimates held fixed, the cooling overhead assumptions move modeled annual
energy from 4,919.6 to 5,014.2 GWh at Sandusky and from 4,560.9 to 4,526.2 GWh at
Sidney. Both grid and demand-pressure calculations use the existing EIA inputs.

## Records that limit attribution

The [Oregon presentation](https://oregonohio.org/wp-content/uploads/2026/10/Vantage-Presentation.pdf) gives 316.8 MW IT, but [Vantage said the proposal
would not proceed as planned](https://www.13abc.com/2026/11/05/vantage-data-centers-says-it-will-not-move-forward-after-oregon-voters-approve-issue-25-ban/). [QTS](https://q.com/data-centers/new-albany-1/) identifies the New Albany buildings,
while its [cooling explainer](https://q.com/resources/how-qts-data-centers-use-closed-loop-cooling-to-eliminate-ongoing-water-use/) describes company practice. [Ark's tables](https://www.arkdna.com/data-centers/ohio/akron/)
differentiate the Akron systems without labeling critical IT power. [Shalersville](https://www.news5cleveland.com/news/local-news/oh-portage/data-center-project-team-hosts-portage-co-neighbors-to-discuss-257-acre-development)
has a water projection and a closed loop with no identified outdoor heat rejection.
[Duos's filing](https://www.sec.gov/Archives/edgar/data/1396536/000107997326001535/duos_10q-093026.htm) concerns Project Atlas separately from CTS. The reported
[air-cooling option](https://sciotocountydailynews.com/big-changes-in-googles-data-center-water-plans/) cannot settle the mixed buildout in Portsmouth's permit.

## Site register

Each campus line gives the central MW value and the registry's evidence category.
A permit figure estimates IT from equipment. Screening uses a proxy. Disclosure
refers to the underlying filed value, which can be a capacity proxy as at Findlay.
The figures cover different phases and must not be summed. A dash indicates no
data-center row. The [manifest](manifest.yaml) preserves the input and output
counts, sources, per-campus values, and links to local records where available.

| Site | IT MW and basis | Cooling and basis | Remaining scope or decision |
| --- | --- | --- | --- |
| [akron](../../extracted/akron/data-centers.md) | — | — | Ark lists 1,000 kW at each Akron facility. Its specifications distinguish waterside economization at Akron I and EconoPhase at Akron II. Neither capacity is explicitly IT. |
| [ashville](../../extracted/ashville/data-centers.md) | — | — | PowerConneX generation capacity cannot size the proposed compute load. |
| [athens](../../extracted/athens/data-centers.md) | — | — | The US-33 prospect and moratoria supply no campus design. |
| [bowling-green](../../extracted/bowling-green/data-centers.md) | 180 reference | closed loop dry (reference) | Keep Liames retail delivery separate from IT and the initial two buildings separate from later phases. |
| bryan | — | — | No project-specific IT or cooling disclosure identified in the site inventory. |
| bucyrus | — | — | The reviewed plant records give no separate campus design. |
| [canton](../../extracted/canton/data-centers.md) | 161.8 screening | unknown (reference) | New four-building floor-area estimate. The utility commitment covers ancillary loads too. |
| [chillicothe](../../extracted/chillicothe/data-centers.md) | — | — | The industrial schematic has a cooling line but does not assign it to IT equipment. |
| cincinnati | — | — | The sewer district record gives no tenant-specific IT or cooling information. |
| [cleveland](../../extracted/cleveland/data-centers.md) | — | — | The rejected E. 55th Street plan cannot establish active demand. |
| [columbus](../../extracted/columbus/data-centers.md) | — | — | Keep the separate Hilliard and regional campuses distinct. Statewide cooling averages cannot establish their equipment. |
| [coshocton](../../extracted/coshocton/data-centers.md) | open | closed loop dry (reference) | The Conesville FAQ identifies dry heat rejection. No disclosed IT share found. |
| [defiance](../../extracted/defiance/data-centers.md) | — | — | The tissue facility and ballot threshold cannot establish campus demand. |
| [findlay](../../extracted/findlay/data-centers.md) | 150 disclosure | unknown (reference) | The filed 30/150 MW hub capacities are the current proxy. No site-specific cooling disclosure established for MARA. |
| [fort-recovery](../../extracted/fort-recovery/data-centers.md) | — | — | A proposed cooling requirement cannot establish the design of a named facility. |
| [fort-wayne](../../extracted/fort-wayne/data-centers.md) | 445 permit | evaporative tower (document) | Retain the IDEM tower disclosure and the backup-derived IT estimate. |
| [fremont](../../extracted/fremont/data-centers.md) | — | — | The register still seeks a named project. |
| [greenville](../../extracted/greenville/data-centers.md) | — | — | Zoning changes and a possible transmission line do not identify a facility. |
| [hamilton-middletown](../../extracted/hamilton-middletown/data-centers.md) | open | hybrid adiabatic (reference) | Trenton Project Mila has a seasonal design claim. Litigation leaves scale unsettled. |
| jeffersonville | — | — | Battery production load does not establish IT use. |
| [johnstown](../../extracted/johnstown/data-centers.md) | open | closed loop dry (reference) | Campus cooling is described. Site capacities lack a stated IT share. |
| [lancaster](../../extracted/lancaster/data-centers.md) | — | — | Wilson Road land assembly does not establish installed IT. Keep Millersport separate. |
| lebanon | — | — | No campus-specific power or cooling evidence found in the facility inventory. |
| [lima](../../extracted/lima/data-centers.md) | 275 permit | evaporative tower (assumption) | The 36 permitted towers support the existing assumption. Flow and the site-specific water balance remain unresolved. |
| logan | — | — | The treatment permit supplies no separate campus design. |
| [lordstown](../../extracted/lordstown/data-centers.md) | — | — | Keep the generation facility separate. A closed-loop claim alone leaves outdoor heat rejection open. |
| mansfield | — | — | The base project and neighboring airport parcels cannot share a load by proximity. |
| [new-albany](../../extracted/new-albany/data-centers.md) | 224.4 permit | unknown (assumption) | QTS maps Beech Road to New Albany 1. Its corporate cooling material leaves the building-specific system open. |
| newark | — | — | The city treatment works does not assign a separate IT load. |
| [ottawa](../../extracted/ottawa/data-centers.md) | — | — | No identified campus in the register. |
| [piketon](../../extracted/piketon/data-centers.md) | 8000 disclosure | closed loop dry (reference) | The filing states critical IT capacity. The operator describes recirculation with air heat rejection. |
| [portsmouth](../../extracted/portsmouth/data-centers.md) | 227.5 permit | unknown (assumption) | P0140356 distinguishes two anticipated air-cooled buildings and two conditional water-cooled ones. Keep the combined campus unresolved. |
| [sandusky](../../extracted/sandusky/data-centers.md) | 480 permit | closed loop dry (reference) | Use Aligned's design claim for NEO-01. Verify later phases individually. |
| [shalersville](../../extracted/shalersville/data-centers.md) | — | — | The developer's power ramp and closed-loop claim lack an IT split and heat-rejection schedule. |
| [sidney](../../extracted/sidney/data-centers.md) | 445 permit | hybrid adiabatic (reference) | Use the webinar for the cooling design and the executed agreement for projected volumes. |
| [springfield](../../extracted/springfield/data-centers.md) | 84 permit | closed loop dry (reference) | The city describes non-evaporative cooling. Keep the generator estimate separate from operating load. |
| [tiffin](../../extracted/tiffin/data-centers.md) | — | — | A moratorium supplies no project design. |
| [toledo](../../extracted/toledo/data-centers.md) | — | — | Retain the Oregon figures as historical proposals outside active demand. |
| [troy-piqua](../../extracted/troy-piqua/data-centers.md) | 113.8 screening | unknown (reference) | The FAQ and signed water terms remain in tension. Shared sewer projections do not isolate J5. |
| [urbana](../../extracted/urbana/data-centers.md) | 74.8 screening | closed loop dry (reference) | The withdrawn plan does not supply a final equipment schedule or an IT share of 150 MW. |
| [van-wert](../../extracted/van-wert/data-centers.md) | 500 reference | closed loop dry (reference) | AEP's unnamed customer and expansion cannot establish QTS IT demand. |
| [violet-township](../../extracted/violet-township/data-centers.md) | — | — | The proposed code describes a requirement. A specific campus would need its own evidence. |
| [wapakoneta](../../extracted/wapakoneta/data-centers.md) | — | — | Keep CTS and Duos separate. Oil cooling does not identify final heat rejection. Service requirements do not establish IT MW. |
| [west-union](../../extracted/west-union/data-centers.md) | open | hybrid adiabatic (reference) | Buck Canyon reports 1,300 MW of total design capacity. Annual air-cooling hours cannot isolate IT. |
| [wilmington](../../extracted/wilmington/data-centers.md) | 312.1 screening / open | hybrid adiabatic (document) / unknown (assumption) | Cosler Farm has filed evaporative assistance. Its floor-area estimate cannot transfer to the rejected Ardent corridor. |
| [wpafb](../../extracted/wpafb/data-centers.md) | — | — | The base footprint gives no separately documented data-center demand in the modeled record. |
| [xenia](../../extracted/xenia/data-centers.md) | — | — | The Ford Road plant does not identify a campus customer. |
| [youngstown](../../extracted/youngstown/data-centers.md) | — | — | Keep Valor's site capacity distinct from IT. A general closed-loop statement leaves heat rejection open. |
| zanesville | — | — | No campus-specific demand in the reviewed plant inventory. |
