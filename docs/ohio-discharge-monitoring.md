# Discharge monitoring at Ohio watershed points

The [EPA ECHO discharge monitoring service](https://echo.epa.gov/tools/web-services) reports what permit holders submitted. Each row links to one extraction for one NPDES permit for the indicated calendar year. The [basin inventories](../data/reference/echo/README.md) identify facilities and drainage areas. Each catalog entry links to the exact EPA query.

## How to read the measurements

[verified] The connector selects the outfall with the most non-null monthly averages for flow parameter 50050. The mean is the arithmetic average of those reported monthly values, in million gallons per day (MGD). Missing months are excluded. A single month describes only that month. Several outfalls can report flow, so treating one outfall as the plant total can misstate discharge.

The last column counts effluent entries flagged by ECHO across all outfalls. Several rows can refer to the same event. A zero means the pull found no flagged rows. Permit status reflects the retrieval date in each catalog entry.

## Additional treatment plants in existing communities

[verified] The January 1, 2027 EPA ECHO pull adds 18 plants at 14 watershed points.
All 18 have monthly flow averages for every month of 2025. In 2026, 12 have averages
through October and six through November. Together with the original 32 plants below,
the 50 plants have 517 reported monthly averages in 2026. See the
[permit and location matches](treatment-works.md#plants-mapped-by-facility-location).

| Watershed point | Year | ECHO name | Monitoring record | Outfall | Months | Mean MGD | Flagged results |
| --- | --- | --- | --- | --- | ---: | ---: | ---: |
| Bowling Green · Middleton Twp | 2025 | BOWLING GREEN | [OH0024139](../data/extracted/bowling-green/oh0024139-2025.dmr.yaml) | 001 | 12 | 5.606 | 3 |
| Bowling Green · Middleton Twp | 2026 | BOWLING GREEN | [OH0024139](../data/extracted/bowling-green/oh0024139-2026.dmr.yaml) | 001 | 11 | 5.269 | 4 |
| Dayton · WPAFB | 2025 | DAYTON WWTP | [OH0024881](../data/extracted/wpafb/oh0024881-2025.dmr.yaml) | 001 | 12 | 52.035 | 0 |
| Dayton · WPAFB | 2025 | TRI-CITIES NORTH REGIONAL WASTEWATER AUTHORITY | [OH0049646](../data/extracted/wpafb/oh0049646-2025.dmr.yaml) | 001 | 12 | 10.763 | 13 |
| Dayton · WPAFB | 2026 | DAYTON WWTP | [OH0024881](../data/extracted/wpafb/oh0024881-2026.dmr.yaml) | 001 | 10 | 53.223 | 0 |
| Dayton · WPAFB | 2026 | TRI-CITIES NORTH REGIONAL WASTEWATER AUTHORITY | [OH0049646](../data/extracted/wpafb/oh0049646-2026.dmr.yaml) | 001 | 10 | 11.56 | 38 |
| Defiance | 2025 | DEFIANCE WWTP | [OH0024899](../data/extracted/defiance/oh0024899-2025.dmr.yaml) | 001 | 12 | 3.084 | 10 |
| Defiance | 2026 | DEFIANCE WWTP | [OH0024899](../data/extracted/defiance/oh0024899-2026.dmr.yaml) | 001 | 11 | 3.03 | 2 |
| Findlay | 2025 | CITY OF FINDLAY WATER POLLUTION CONTROL CENTER | [OH0025135](../data/extracted/findlay/oh0025135-2025.dmr.yaml) | 001 | 12 | 9.844 | 0 |
| Findlay | 2026 | CITY OF FINDLAY WATER POLLUTION CONTROL CENTER | [OH0025135](../data/extracted/findlay/oh0025135-2026.dmr.yaml) | 001 | 11 | 10.018 | 0 |
| Lima | 2025 | AMERICAN II WASTEWATER TREATMENT PLANT | [OH0037338](../data/extracted/lima/oh0037338-2025.dmr.yaml) | 001 | 12 | 0.776 | 0 |
| Lima | 2025 | AMERICAN-BATH WWTP | [OH0023841](../data/extracted/lima/oh0023841-2025.dmr.yaml) | 001 | 12 | 0.953 | 0 |
| Lima | 2025 | LIMA WWTP | [OH0026069](../data/extracted/lima/oh0026069-2025.dmr.yaml) | 001 | 12 | 12.491 | 8 |
| Lima | 2025 | SHAWNEE II WWTP | [OH0023850](../data/extracted/lima/oh0023850-2025.dmr.yaml) | 001 | 12 | 1.86 | 7 |
| Lima | 2026 | AMERICAN II WASTEWATER TREATMENT PLANT | [OH0037338](../data/extracted/lima/oh0037338-2026.dmr.yaml) | 001 | 10 | 0.886 | 0 |
| Lima | 2026 | AMERICAN-BATH WWTP | [OH0023841](../data/extracted/lima/oh0023841-2026.dmr.yaml) | 001 | 10 | 1.052 | 0 |
| Lima | 2026 | LIMA WWTP | [OH0026069](../data/extracted/lima/oh0026069-2026.dmr.yaml) | 001 | 10 | 13.86 | 8 |
| Lima | 2026 | SHAWNEE II WWTP | [OH0023850](../data/extracted/lima/oh0023850-2026.dmr.yaml) | 001 | 10 | 2.173 | 3 |
| Portsmouth · Green Twp | 2025 | PORTSMOUTH LAWSON RUN WWTP | [OH0027197](../data/extracted/portsmouth/oh0027197-2025.dmr.yaml) | 001 | 12 | 4.896 | 0 |
| Portsmouth · Green Twp | 2026 | PORTSMOUTH LAWSON RUN WWTP | [OH0027197](../data/extracted/portsmouth/oh0027197-2026.dmr.yaml) | 001 | 11 | 4.429 | 0 |
| Sandusky · Perkins Twp | 2025 | CITY OF SANDUSKY WPC | [OH0027332](../data/extracted/sandusky/oh0027332-2025.dmr.yaml) | 001 | 12 | 12.886 | 0 |
| Sandusky · Perkins Twp | 2026 | CITY OF SANDUSKY WPC | [OH0027332](../data/extracted/sandusky/oh0027332-2026.dmr.yaml) | 001 | 11 | 13.06 | 1 |
| Sidney | 2025 | SIDNEY WWTP | [OH0027421](../data/extracted/sidney/oh0027421-2025.dmr.yaml) | 001 | 12 | 4.622 | 0 |
| Sidney | 2026 | SIDNEY WWTP | [OH0027421](../data/extracted/sidney/oh0027421-2026.dmr.yaml) | 001 | 10 | 5.005 | 11 |
| Springfield | 2025 | CITY OF SPRINGFIELD WWTP | [OH0027481](../data/extracted/springfield/oh0027481-2025.dmr.yaml) | 001 | 12 | 16.438 | 2 |
| Springfield | 2026 | CITY OF SPRINGFIELD WWTP | [OH0027481](../data/extracted/springfield/oh0027481-2026.dmr.yaml) | 001 | 10 | 17.354 | 0 |
| Troy · Piqua | 2025 | PIQUA WWTP | [OH0027049](../data/extracted/troy-piqua/oh0027049-2025.dmr.yaml) | 001 | 12 | 3.748 | 2 |
| Troy · Piqua | 2026 | PIQUA WWTP | [OH0027049](../data/extracted/troy-piqua/oh0027049-2026.dmr.yaml) | 001 | 10 | 4.014 | 1 |
| Urbana | 2025 | URBANA WPCF | [OH0027880](../data/extracted/urbana/oh0027880-2025.dmr.yaml) | 001 | 12 | 1.591 | 1 |
| Urbana | 2026 | URBANA WPCF | [OH0027880](../data/extracted/urbana/oh0027880-2026.dmr.yaml) | 001 | 10 | 1.802 | 0 |
| Van Wert | 2025 | VAN WERT WWTP | [OH0027910](../data/extracted/van-wert/oh0027910-2025.dmr.yaml) | 001 | 12 | 2.43 | 6 |
| Van Wert | 2026 | VAN WERT WWTP | [OH0027910](../data/extracted/van-wert/oh0027910-2026.dmr.yaml) | 001 | 10 | 2.792 | 1 |
| West Union · Adams Co | 2025 | WEST UNION WWTP | [OH0028088](../data/extracted/west-union/oh0028088-2025.dmr.yaml) | 001 | 12 | 0.556 | 17 |
| West Union · Adams Co | 2026 | WEST UNION WWTP | [OH0028088](../data/extracted/west-union/oh0028088-2026.dmr.yaml) | 001 | 11 | 0.546 | 22 |
| Wilmington | 2025 | WILMINGTON WWTP | [OH0028134](../data/extracted/wilmington/oh0028134-2025.dmr.yaml) | 001 | 12 | 3.061 | 0 |
| Wilmington | 2026 | WILMINGTON WWTP | [OH0028134](../data/extracted/wilmington/oh0028134-2026.dmr.yaml) | 001 | 10 | 3.275 | 2 |

## 2026 treatment plant monitoring

[verified] The January 1, 2027 EPA ECHO pull covers the original 32 wastewater treatment plants. The query spans January through December 2026. At the selected outfalls, 21 plants have monthly averages through October and 11 through November. None has a December average in this snapshot. These 331 observations support means for the reported months only. A missing value does not establish a missed filing.

ECHO flagged 128 effluent rows across the 32 permits. Wapakoneta’s [earlier monitoring record](../data/extracted/wapakoneta/wwtp-oh0027952.dmr.yaml) overlaps this window. The table uses only the 2026 pull for that plant.

| Site | Facility | NPDES ID | Outfall | Months | Mean MGD | Flagged rows |
| --- | --- | --- | --- | ---: | ---: | ---: |
| Akron | AKRON WATER RECLAMATION FACILITY | [OH0023833](../data/extracted/akron/oh0023833-2026.dmr.yaml) | 001 | 10 | 60.736 | 0 |
| Ashville · Pickaway | ASHVILLE VILLAGE WRRF | [OH0142581](../data/extracted/ashville/oh0142581-2026.dmr.yaml) | 001 | 11 | 0.576 | 15 |
| Athens | ATHENS WWTP | [OH0023931](../data/extracted/athens/oh0023931-2026.dmr.yaml) | 001 | 11 | 2.41 | 2 |
| Bryan | BRYAN WWTP | [OH0020532](../data/extracted/bryan/oh0020532-2026.dmr.yaml) | 002 | 11 | 1.642 | 0 |
| Bucyrus | CITY OF BUCYRUS WWTP | [OH0052922](../data/extracted/bucyrus/oh0052922-2026.dmr.yaml) | 001 | 10 | 2.513 | 9 |
| Canton · Stark | CITY OF CANTON WATER RECLAMATION FACILITY | [OH0024350](../data/extracted/canton/oh0024350-2026.dmr.yaml) | 001 | 10 | 25.962 | 0 |
| Chillicothe · Ross | CHILLICOTHE WWTP - EASTERLY | [OH0024406](../data/extracted/chillicothe/oh0024406-2026.dmr.yaml) | 001 | 10 | 2.733 | 0 |
| Cincinnati · Hamilton | MILL CREEK WWTP | [OH0025461](../data/extracted/cincinnati/oh0025461-2026.dmr.yaml) | 002 | 10 | 107.419 | 4 |
| Cleveland | NEORSD SOUTHERLY WASTEWATER TREATMENT CENTER | [OH0024651](../data/extracted/cleveland/oh0024651-2026.dmr.yaml) | 001 | 10 | 106.814 | 2 |
| Columbus | JACKSON PIKE WATER RESOURCE RECOVERY FACILITY | [OH0024732](../data/extracted/columbus/oh0024732-2026.dmr.yaml) | 001 | 10 | 78.13 | 0 |
| Coshocton | COSHOCTON WWTP | [OH0024775](../data/extracted/coshocton/oh0024775-2026.dmr.yaml) | 001 | 10 | 1.363 | 2 |
| Fort Recovery · Mercer | VILLAGE OF FORT RECOVERY | [OH0025160](../data/extracted/fort-recovery/oh0025160-2026.dmr.yaml) | 001 | 10 | 0.151 | 15 |
| Fremont · Clyde | FREMONT WATER RECLAMATION CENTER | [OH0025291](../data/extracted/fremont/oh0025291-2026.dmr.yaml) | 001 | 11 | 7.424 | 3 |
| Greenville · Darke Co | GREENVILLE WWTP | [OH0025429](../data/extracted/greenville/oh0025429-2026.dmr.yaml) | 001 | 10 | 2.081 | 7 |
| Hamilton · Middletown | MIDDLETOWN WWTP | [OH0026522](../data/extracted/hamilton-middletown/oh0026522-2026.dmr.yaml) | 001 | 10 | 23.346 | 3 |
| Johnstown · Licking | CITY OF JOHNSTOWN WWTP | [OH0020508](../data/extracted/johnstown/oh0020508-2026.dmr.yaml) | 001 | 11 | 0.778 | 1 |
| Lancaster | LANCASTER WPCF | [OH0026026](../data/extracted/lancaster/oh0026026-2026.dmr.yaml) | 001 | 11 | 5.624 | 4 |
| Lebanon · Warren | CITY OF LEBANON REGIONAL WWTP | [OH0021059](../data/extracted/lebanon/oh0021059-2026.dmr.yaml) | 001 | 10 | 3.567 | 2 |
| Logan | LOGAN WWTP | [OH0023388](../data/extracted/logan/oh0023388-2026.dmr.yaml) | 001 | 10 | 1.255 | 0 |
| Mansfield | CITY OF MANSFIELD WWTP | [OH0026328](../data/extracted/mansfield/oh0026328-2026.dmr.yaml) | 001 | 10 | 10.574 | 3 |
| Newark | CITY OF NEWARK WASTEWATER TREATMENT PLANT | [OH0026671](../data/extracted/newark/oh0026671-2026.dmr.yaml) | 001 | 10 | 8.875 | 6 |
| Oregon | OREGON WASTEWATER TREATMENT PLANT | [OH0052914](../data/extracted/oregon/oh0052914-2026.dmr.yaml) | 001 | 11 | 6.268 | 0 |
| Ottawa | OTTAWA WASTEWATER TREATMENT PLANT | [OH0026921](../data/extracted/ottawa/oh0026921-2026.dmr.yaml) | 001 | 10 | 1.267 | 2 |
| Piketon | VILLAGE OF PIKETON WASTEWATER PLANT | [OH0027031](../data/extracted/piketon/oh0027031-2026.dmr.yaml) | 001 | 10 | 0.254 | 22 |
| Shalersville · Portage | RED FOX WWTP | [OH0038601](../data/extracted/shalersville/oh0038601-2026.dmr.yaml) | 001 | 11 | 0.025 | 0 |
| Tiffin | TIFFIN WATER POLLUTION CONTROL CENTER | [OH0052949](../data/extracted/tiffin/oh0052949-2026.dmr.yaml) | 001 | 10 | 3.516 | 1 |
| Toledo | TOLEDO BAY VIEW PARK WWTP | [OH0027740](../data/extracted/toledo/oh0027740-2026.dmr.yaml) | 001 | 10 | 61.595 | 1 |
| Violet Township · Fairfield | SYCAMORE CREEK WATER RECLAMATION FACILITY | [OH0054844](../data/extracted/violet-township/oh0054844-2026.dmr.yaml) | 001 | 10 | 0.185 | 1 |
| Wapakoneta | CITY OF WAPAKONETA WRF | [OH0027952](../data/extracted/wapakoneta/oh0027952-2026.dmr.yaml) | 001 | 11 | 5.153 | 20 |
| Xenia | CITY OF XENIA-FORD ROAD WWTP | [OH0028193](../data/extracted/xenia/oh0028193-2026.dmr.yaml) | 001 | 11 | 2.984 | 1 |
| Youngstown | YOUNGSTOWN WWTP | [OH0028223](../data/extracted/youngstown/oh0028223-2026.dmr.yaml) | 001 | 10 | 34.227 | 1 |
| Zanesville | ZANESVILLE WWTP | [OH0028240](../data/extracted/zanesville/oh0028240-2026.dmr.yaml) | 001 | 11 | 8.836 | 1 |

## 2025 reported flows

Of the 52 permits in this table, 46 have monthly averages for all 12 months at the selected outfall. Timken in Bucyrus has 10, Coshocton and Mansfield WWTPs each have 11 and Lordstown Construction Recovery has 8. Trumbull Energy Center and Owens Corning each have one. Their reported months cannot establish annual averages.

The first 41 records were pulled on December 31, 2026. The eleven additional treatment plant records were pulled on January 1, 2027. Mansfield has no July monthly average in the pull.

The directory uses separate calendar-year queries for all 50 treatment plants. Wapakoneta’s December 2024–October 2026 report remains on its plant page and is excluded from both annual comparisons.

| Site | Facility | NPDES ID | Outfall | Months | Mean MGD | Flagged rows |
| --- | --- | --- | --- | ---: | ---: | ---: |
| Akron | AKRON WATER RECLAMATION FACILITY | [OH0023833](../data/extracted/akron/oh0023833.dmr.yaml) | 001 | 12 | 58.489 | 0 |
| Akron | SAINT-GOBAIN PERFORMANCE PLASTICS AKRON | [OH0001775](../data/extracted/akron/oh0001775.dmr.yaml) | 002 | 12 | 0.099 | 1 |
| Ashville · Pickaway | ASHVILLE VILLAGE WRRF | [OH0142581](../data/extracted/ashville/oh0142581.dmr.yaml) | 001 | 12 | 0.678 | 13 |
| Ashville · Pickaway | NOVELIS ALR ROLLED PRODUCTS INC | [OH0003891](../data/extracted/ashville/oh0003891.dmr.yaml) | 002 | 12 | 0.019 | 3 |
| Athens | ATHENS WWTP | [OH0023931](../data/extracted/athens/oh0023931.dmr.yaml) | 001 | 12 | 2.296 | 0 |
| Athens | CITY OF ATHENS WATER TREATMENT PLANT | [OH0030139](../data/extracted/athens/oh0030139.dmr.yaml) | 001 | 12 | 0.072 | 0 |
| Bryan | BRYAN WWTP | [OH0020532](../data/extracted/bryan/oh0020532.dmr.yaml) | 002 | 12 | 1.441 | 1 |
| Bucyrus | CITY OF BUCYRUS WWTP | [OH0052922](../data/extracted/bucyrus/oh0052922.dmr.yaml) | 001 | 12 | 2.714 | 8 |
| Bucyrus | THE TIMKEN BUCYRUS BEARING PLANT | [OH0000132](../data/extracted/bucyrus/oh0000132.dmr.yaml) | 001 | 10 | 0.251 | 0 |
| Canton · Stark | CITY OF CANTON WATER RECLAMATION FACILITY | [OH0024350](../data/extracted/canton/oh0024350.dmr.yaml) | 001 | 12 | 25.693 | 0 |
| Canton · Stark | TIMKENSTEEL CORP. - CANTON WWTP | [OH0004219](../data/extracted/canton/oh0004219.dmr.yaml) | 015 | 12 | 1.451 | 2 |
| Chillicothe · Ross | CHILLICOTHE WWTP - EASTERLY | [OH0024406](../data/extracted/chillicothe/oh0024406.dmr.yaml) | 001 | 12 | 4.094 | 19 |
| Cincinnati · Hamilton | MILL CREEK WWTP | [OH0025461](../data/extracted/cincinnati/oh0025461.dmr.yaml) | 002 | 12 | 106.974 | 0 |
| Cincinnati · Hamilton | PROCTER & GAMBLE CO. CINCINNATI PLANT | [OH0009741](../data/extracted/cincinnati/oh0009741.dmr.yaml) | 008 | 12 | 0.087 | 1 |
| Cleveland | NEORSD SOUTHERLY WASTEWATER TREATMENT CENTER | [OH0024651](../data/extracted/cleveland/oh0024651.dmr.yaml) | 001 | 12 | 117.778 | 0 |
| Cleveland | CLEVELAND-CLIFFS CLEVELAND WORKS LLC | [OH0000957](../data/extracted/cleveland/oh0000957.dmr.yaml) | 001 | 12 | 0.152 | 2 |
| Columbus | JACKSON PIKE WATER RESOURCE RECOVERY FACILITY | [OH0024732](../data/extracted/columbus/oh0024732.dmr.yaml) | 001 | 12 | 68.658 | 0 |
| Coshocton | COSHOCTON WWTP | [OH0024775](../data/extracted/coshocton/oh0024775.dmr.yaml) | 001 | 11 | 1.316 | 2 |
| Fort Recovery · Mercer | VILLAGE OF FORT RECOVERY | [OH0025160](../data/extracted/fort-recovery/oh0025160.dmr.yaml) | 001 | 12 | 0.131 | 3 |
| Fort Recovery · Mercer | FORT RECOVERY INDUSTRIES INC | [OH0010138](../data/extracted/fort-recovery/oh0010138.dmr.yaml) | 002 | 12 | 0.282 | 0 |
| Fremont · Clyde | FREMONT WATER RECLAMATION CENTER | [OH0025291](../data/extracted/fremont/oh0025291.dmr.yaml) | 001 | 12 | 7.459 | 0 |
| Fremont · Clyde | KRAFT HEINZ CO | [OH0000574](../data/extracted/fremont/oh0000574.dmr.yaml) | 001 | 12 | 0.553 | 1 |
| Greenville · Darke Co | GREENVILLE WWTP | [OH0025429](../data/extracted/greenville/oh0025429.dmr.yaml) | 001 | 12 | 1.784 | 0 |
| Hamilton · Middletown | MIDDLETOWN WWTP | [OH0026522](../data/extracted/hamilton-middletown/oh0026522.dmr.yaml) | 001 | 12 | 17.621 | 12 |
| Johnstown · Licking | CITY OF JOHNSTOWN WWTP | [OH0020508](../data/extracted/johnstown/oh0020508.dmr.yaml) | 001 | 12 | 0.672 | 1 |
| Johnstown · Licking | JOHNSTOWN WATER TREATMENT PLANT | [OH0120936](../data/extracted/johnstown/oh0120936.dmr.yaml) | 001 | 12 | 0.024 | 0 |
| Lancaster | LANCASTER WPCF | [OH0026026](../data/extracted/lancaster/oh0026026.dmr.yaml) | 001 | 12 | 5.823 | 6 |
| Lancaster | RUSTIC RIDGE MHP | [OH0106046](../data/extracted/lancaster/oh0106046.dmr.yaml) | 001 | 12 | 0.019 | 3 |
| Logan | LOGAN WWTP | [OH0023388](../data/extracted/logan/oh0023388.dmr.yaml) | 001 | 12 | 1.198 | 0 |
| Logan | LOGAN WTP | [OH0008656](../data/extracted/logan/oh0008656.dmr.yaml) | 002 | 12 | 0.238 | 2 |
| Lordstown · Warren | TRUMBULL ENERGY CENTER | [OH0148474](../data/extracted/lordstown/oh0148474.dmr.yaml) | 001 | 1 | 0.036 | 0 |
| Lordstown · Warren | LORDSTOWN CONSTRUCTION RECOVERY | [OH0147346](../data/extracted/lordstown/oh0147346.dmr.yaml) | 011 | 8 | 0.020 | 11 |
| Mansfield | CITY OF MANSFIELD WWTP | [OH0026328](../data/extracted/mansfield/oh0026328.dmr.yaml) | 001 | 11 | 10.209 | 6 |
| New Albany · Licking | SOUTHERLY WASTEWATER TREATMENT PLANT | [OH0024741](../data/extracted/new-albany/oh0024741.dmr.yaml) | 001 | 12 | 106.413 | 2 |
| Newark | CITY OF NEWARK WASTEWATER TREATMENT PLANT | [OH0026671](../data/extracted/newark/oh0026671.dmr.yaml) | 001 | 12 | 8.441 | 7 |
| Newark | OWENS CORNING INSULATING SYSTEMS LLC | [OH0101753](../data/extracted/newark/oh0101753.dmr.yaml) | 004 | 1 | 0.052 | 0 |
| Oregon | OREGON WASTEWATER TREATMENT PLANT | [OH0052914](../data/extracted/oregon/oh0052914.dmr.yaml) | 001 | 12 | 5.986 | 1 |
| Ottawa | OTTAWA WASTEWATER TREATMENT PLANT | [OH0026921](../data/extracted/ottawa/oh0026921.dmr.yaml) | 001 | 12 | 1.138 | 4 |
| Piketon | VILLAGE OF PIKETON WASTEWATER PLANT | [OH0027031](../data/extracted/piketon/oh0027031.dmr.yaml) | 001 | 12 | 0.268 | 3 |
| Shalersville · Portage | SHALERVILLE WTP | [OH0112232](../data/extracted/shalersville/oh0112232.dmr.yaml) | 001 | 12 | 0.095 | 0 |
| Shalersville · Portage | MANTUA MHP | [OH0036064](../data/extracted/shalersville/oh0036064.dmr.yaml) | 001 | 12 | 0.006 | 1 |
| Shalersville · Portage | RED FOX WWTP | [OH0038601](../data/extracted/shalersville/oh0038601.dmr.yaml) | 001 | 12 | 0.043 | 0 |
| Tiffin | TIFFIN WATER POLLUTION CONTROL CENTER | [OH0052949](../data/extracted/tiffin/oh0052949.dmr.yaml) | 001 | 12 | 3.589 | 2 |
| Toledo | TOLEDO BAY VIEW PARK WWTP | [OH0027740](../data/extracted/toledo/oh0027740.dmr.yaml) | 001 | 12 | 57.723 | 3 |
| Violet Township · Fairfield | PICKERINGTON WASTEWATER TREATMENT PLANT | [OH0031119](../data/extracted/violet-township/oh0031119.dmr.yaml) | 001 | 12 | 2.650 | 0 |
| Violet Township · Fairfield | SYCAMORE CREEK WATER RECLAMATION FACILITY | [OH0054844](../data/extracted/violet-township/oh0054844.dmr.yaml) | 001 | 12 | 0.178 | 1 |
| Wapakoneta | CITY OF WAPAKONETA WRF | [OH0027952](../data/extracted/wapakoneta/oh0027952-2025.dmr.yaml) | 001 | 12 | 4.037 | 14 |
| Xenia | CITY OF XENIA - GLADY RUN WWTP | [OH0028207](../data/extracted/xenia/oh0028207.dmr.yaml) | 001 | 12 | 2.171 | 1 |
| Xenia | CITY OF XENIA-FORD ROAD WWTP | [OH0028193](../data/extracted/xenia/oh0028193.dmr.yaml) | 001 | 12 | 2.779 | 0 |
| Youngstown | YOUNGSTOWN WWTP | [OH0028223](../data/extracted/youngstown/oh0028223.dmr.yaml) | 001 | 12 | 31.528 | 1 |
| Zanesville | ZANESVILLE WWTP | [OH0028240](../data/extracted/zanesville/oh0028240.dmr.yaml) | 001 | 12 | 7.348 | 4 |
| Zanesville | CLEVELAND-CLIFFS STEEL CORPORATION - ZANESVILLE WORKS | [OH0006858](../data/extracted/zanesville/oh0006858.dmr.yaml) | 001 | 12 | 0.323 | 0 |

## Geographic scope

[reference] The records describe discharges within the study watersheds or their connected treatment systems. They do not establish water withdrawals, parcel service, spare capacity or a specific customer’s load. The inventory assigns HUCs to facilities. A facility coordinate can differ from its outfall.

- **Cincinnati · Hamilton.** Both permits are in the Mill Creek watershed. The Mill Creek WWTP record covers 2025. The status field describes the permit at retrieval.
- **Cleveland.** These records follow the Lower Cuyahoga study reach. The city marker does not locate either outfall.
- **Lancaster.** The two systems share HUC12 050302040404. The park and the municipal plant have separate permits.
- **Lordstown · Warren.** Both permits lie in the upper Mahoning basin. The energy center has only one monthly average. Neither permit identifies a data center.
- **New Albany · Licking.** [New Albany](https://newalbanyohio.org/public-service/water-sewers/) sends sanitary wastewater to Columbus. [Columbus](https://www.columbus.gov/Services/Columbus-Water-Power/About-Columbus-Water-Power/Sustainability-at-Columbus-Water-Power/Blueprint-Columbus/Understanding-Our-Sewer-System) identifies Southerly as serving eastern Franklin County. Its effluent is regional. The data do not isolate New Albany or any customer. The existing Johnstown permit concerns a separate watershed on the other side of the divide.
- **Newark.** The municipal and industrial permits are separate. Owens Corning has only one monthly average at the selected outfall.
- **Shalersville · Portage.** Red Fox WWTP has its own permit (OH0038601). Shalerville WTP and Mantua MHP share HUC12 041100020203. Names follow ECHO. A shared watershed does not imply a shared sewer.
- **Violet Township · Fairfield.** These two treatment plants share the Sycamore Creek subwatershed with the township point. Customer connections remain open.
- **Xenia.** The city runs two separately permitted treatment works. Their outfalls are in different subwatersheds.

## Reproduction

Each extraction carries the connector command in `meta.regenerate`. Its catalog entry under `data/catalog/extracted/dmr-*.yaml` supplies the output path and query. Replay into a scratch file for comparison before replacing any reviewed version. ECHO may revise prior submissions.
