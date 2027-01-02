# Ohio construction permits reveal nine gaps in data-center coverage

December 30, 2026 · Research for review · [Permit records](permits.csv) · [All 88 counties](counties.csv)

[January 2 follow-up on Crown 56 in Hopedale](../hopedale-crown56-2027-01-02/findings.md) · The historical acquisition is documented. Current operations remain open.

[inference] **Start in Union and Morgan counties.** Three Amazon project names in
Union County are missing from the activity registers. In Morgan County two
development filings and a substation describe one Cipher project. Across Ohio,
10 permit rows identify nine project records worth adding or reconciling.
These include enterprise facilities and proposed developments. The number of
distinct operating campuses remains unknown.

[verified] Ohio EPA's December 29 [construction list](https://dam.assets.ohio.gov/image/upload/epa.ohio.gov/Public/DSW/Construction.pdf)
contains 8,761 distinct permit identifiers across 779 pages. The companion
[co-permittee list](https://dam.assets.ohio.gov/image/upload/epa.ohio.gov/PUBLIC/DSW/Copermittee.pdf)
contains 2,043 rows. The two reports were generated about an hour apart.
Page numbers below refer to the construction list unless a different source is linked.

## Nine project records to investigate

[verified] The locations, identifiers and disturbed acres below come from the
permit list. [inference] The grouping and assessment of gaps compare them with
the 40 activity registers and 48 site entries at the revision in [the manifest](manifest.yaml).
A gap can occur inside an already registered city. The acreage describes the
permitted disturbance. It cannot establish building area, water use or grid load.

| County and project | Permit and page | What to verify next |
| --- | --- | --- |
| Union · Amazon Warner Road | `4GC08113*BG`, p. 710 | 8567 Warner Road, 98.10 acres. Obtain the approved plat and water-service agreement. |
| Union · Amazon Industrial Parkway | `4GC08755*BG`, p. 711 | 8619 Industrial Parkway, 90 acres. Check for shared parcel or utility boundaries with Warner Road. |
| Union · Amazon Project Cosmos | `4GC10384*BG`, p. 717 | 14300 Suntra Way, Marysville, 76.19 acres. Check final plan and building permits for the two proposed buildings. |
| Morgan · Cipher Digital Ulysses | `0GC05121*AG` and `0GC05171*AG`, p. 573 | Both list 442 Center Bend Road, Beverly. Resolve overlap between 55.50 and 89.14 acres before using either figure. |
| Monroe · Bitdeer Erie Creek | `0GC05102*AG`, p. 545 | 42722 Ohio Route 7, Clarington, 38.50 acres. Obtain the port lease exhibits and check project status. |
| Clinton · R+L Carriers | `1GC09448*AG`, p. 75 | 600 Gillam Road, Wilmington, 4.18 acres. Confirm enterprise use and cooling separately from Amazon on US 68. |
| Franklin · CENTRA CMH1 | `4GC10998*AG`, p. 271 | 6300 Central College Road, New Albany, 12.51 acres. Check the local development agreement. |
| Franklin · STACK NAL01B | `4GC11142*BG`, p. 275 | Souder Road and New Albany Road East, 45.28 acres. Match the approved phase boundary to the permit. |
| Fairfield · Google Whiley Road | `4GC07992*BG`, p. 184 | The Ruble permit describes 123 acres west of Whiley Road. Verify the parcel match before attributing that acreage to Google. |

### Evidence that changes the interpretation

- [verified] **Union.** The [regional planning report](https://www.lucplanning.com/_files/ugd/540e57_821c5ca7550a4c68a8ffa38ba70da732.pdf#page=6)
  identifies the Industrial Parkway campus. The [Marysville filing](https://marysvilleohio.org/Archive.aspx?ADID=6711#page=20)
  proposes two data centers under Cosmos. The Columbus register explicitly puts
  Jerome Township outside its scope. [open] Resolve the two Plain City mailing
  addresses against the township plats before counting separate physical campuses.
- [verified] **Morgan.** The third Ulysses record, `0GC05082*AG` (p. 572), is a
  5.83-acre substation. The co-permittee report (p. 97) lists InfraSource for
  `0GC05121*AG`. [reference] [Cipher's announcement](https://investors.cipherdigital.com/news-releases/news-release-details/cipher-mining-announces-acquisition-200-mw-site-ohio)
  describes a 200 MW site. Actual load, cooling design and the receiving reach
  require separate evidence. Use the county in the filing rather than geocoding Beverly alone.
- [reference] **Monroe.** [Bitdeer's November update](https://bitdeer.gcs-web.com/static-files/7816da45-765a-4e28-aa9b-284b6a08c850#page=8)
  reports 570 MW under contract at Clarington and notes a schedule risk. [open]
  Confirm how the Erie Creek filing maps to that agreement. Do not assign this
  capacity to the nearby PIT100 filing or count the AEP work separately.
- [verified] **Clinton.** The Gillam Road truck wash, `1GC09375*AG`, has the same
  street address and issue date as the data center. The pole barn, `1GC09823*AG`,
  is on Curry Road. Neither establishes another data center.
- [reference] **Franklin.** [CENTRA](https://www.centradigital.com/data-centers/cmh1)
  gives the matching address. The CMH01 name also occurs in Springfield and
  Pataskala. [verified] [New Albany's planning packet](https://newalbanyohio.org/wp-content/uploads/2026/01/Amended-Packet-26-0121-PC-Meeting-Reduced-1.pdf#page=7)
  places STACK on parcel 222-005106. Its planning area is smaller than the
  permit disturbance, so confirm the scope before combining records.
- [verified] **Fairfield.** The [Lancaster council packet](https://www.lancasterohio.gov/DocumentCenter/View/7655/07_15_2024_Council-Packet-All-In-One#page=60)
  identifies Google at **35 Whiley Road**, parcels 0571000230 and 0571000200.
  The existing register covers a Wilson Road lead. [open] Match the Ruble plan
  to those two parcels. The hub and landscaping permits add no independent campus.

## Six leads that need another instrument

| Permit | Evidence and unresolved question |
| --- | --- |
| Belmont · `0GC05013*AG`, p. 27 | [verified] eVOLVE Data Center Solutions, Alledonia Redevelopment, 10.20 acres. [reference] [Atlantic HPC's presentation](https://www.sec.gov/Archives/edgar/data/2093524/000121390026098971/ea030514301ex99-2.htm) describes a mining and AI site. [open] Match the state's coordinates to the mine parcels before joining the companies. |
| Butler · `1GC10913*AG`, p. 47 | [verified] Amazon Data Services, Proschel Site, Wayne Madison Road, 150 acres. [open] Check the withdrawn annexation plat. Keep separate from Prologis Mila on Arnold Brown Industrial Drive (p. 45). |
| Lawrence · `0GC04971*AG`, p. 391 | [verified] A 0.71-acre solar installation names Strata Expanse Data Center #1 at 1623 CR 1A. [reference] [Strata's project page](https://strataexpanse.com/spotlight-ironton-oh) describes an Ironton AI facility. [open] Obtain its building record. |
| Licking · `4GC11620*AG`, p. 421 | [verified] Sidecat, Project Mink, 2532 Mink Street, 206 acres. [open] Determine city limits and overlap with existing Meta phases. The adjacent list entry is generation. [Ohio's December 17 decision](https://opsb.ohio.gov/cases/26-0627-el-bgn) concerns Neo power. Verify the customer separately. |
| Monroe · `0GC04999*AG`, p. 545 | [verified] Arkon Energy Hannibal LLC, PIT100, 43840 SR 7, 140 acres. [reference] [MARA's annual report](https://ir.mara.com/sec-filings/all-sec-filings/content/0001507605-26-000007/mara-20251231.htm) reports an acquisition at Hannibal and Hopedale. [open] Verify title, expansion limits and successor. Hopedale alone cannot link Crown 56 to MARA. |
| Stark · `3GC17026*AG`, p. 658 | [verified] Welty, Gold Jacket, 1616 Trump Avenue, 83 acres. [reference] [IBEW Local 540](https://ibew540.org/job-outlook-dispatch/) associates this name with DAMAC. [open] Compare plans against MDG at Millerton and Central and Shelby on Georgetown Road. |

## Other corrections and coverage

- [verified] **Columbus.** Ohio EPA pp. 163 and 218 and [Cologix's own directory](https://cologix.com/data-centers/columbus/)
  agree on COL4 at 7500 Alta View and COL5 at 6787 Green Meadows in Delaware
  County. The Columbus register calls these COL3 and COL4. Recheck all equipment
  and capacity figures before moving them between labels.
- [verified] **Fayette.** Amazon Site A phase 1A and Site B (p. 198) are in
  Jefferson Township. The Site B entry is dated December 28, 2026. Co-permittee
  records already appear in 2025. The printed issue date need not mark groundbreaking.
  [open] Compare both footprints with the [CMH205 report](https://edocpub.epa.ohio.gov/publicportal/ViewDocument.aspx?docid=3955763).
  Wilmington and Sidney already discuss Jeffersonville as a different location.
- [verified] **Millersport.** VDC OH-E at SR 204 and SR 37 (p. 192) is a
  476.26-acre record. Lancaster already flags Millersport as separate. The
  [Ohio Power Siting Board decision](https://opsb.ohio.gov/wps/wcm/connect/gov/ohio%2Bcontent%2Benglish/opsb/news/fairfield-pickaway-county-generation-facilities-authorized)
  addresses generation. [open] Obtain the site plan to verify the campus boundary.

## Method and limits

[verified] The screen retained 110 rows in 30 counties. Of these, 25 have a literal
data-center name in the facility field. [inference] Review grouped ten rows into
nine gaps, six leads, three records needing separate local coverage, two address
corrections, 46 records associated with existing coverage, 32 supporting works
and 11 exclusions. A known grouping means the activity is covered at operator
or project level. Individual phase and tenant matches may still be unresolved.

The [screen](replay.py) reconstructs wrapped fields from PDF coordinates. It
checks every permit number, issue date and disturbance against a second layout
extraction. It searches company and facility names for operators, computing terms and selected
project aliases. The review also checked mailing-address clues, large disturbances
and local project names to expand that vocabulary. The [decision table](decisions.tsv)
records the editorial judgments by permit root for this edition only. Co-permittee
counts require the full identifier, including suffix. An exact-match count of
zero does not rule out earlier revisions. County rows with zero matches are
outside the selected vocabulary or lack matching records. Unnamed shell companies,
small retrofits, historical permits and sites without a listed filing can escape
this method. Coverage does not establish construction progress or operation.

To reproduce the tables, use the two December 29 PDF editions whose hashes are
in the manifest, with Python 3.11 and Poppler 26.04.0. Run
`python3 replay.py Construction.pdf Copermittee.pdf`. The agencies replace the
files at the same URLs. The script refuses changed editions to prevent silent
reuse of old classifications. Public URLs and hashes are recorded here. The
source PDFs are not archived in this research directory.
