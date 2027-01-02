# CENTRA CMH1 in New Albany, Ohio

January 2, 2027 · [Issue #2608](https://github.com/watermark-directory/the-watermark-directory/issues/2608) · [New Albany register](../../extracted/new-albany/data-centers.md)

[inference] The matching street address and owner identify **222-003108** as the parcel for CENTRA’s CMH1.
The records support a separate Franklin County register entry. Keep the existing QTS model unchanged.

## How the records match

[verified] [CENTRA](https://www.centradigital.com/data-centers/cmh1) places CMH1 at 6300 Central College Road.
The [Franklin County Auditor’s tax parcel layer](https://gis.franklincountyohio.gov/hosting/rest/services/ParcelFeatures/Parcel_Features/MapServer/0)
returns two parcels for CADC CMH01 LLC in the [saved query](parcels.json).
Only 222-003108 matches the address. Its GIS area is 15.83558455 acres.
The other parcel, 222-002055, is at 7525 West Campus Road.
[open] Whether the latter parcel serves the project requires a site plan.

[verified] These rows from the [December 29 Ohio EPA inventory](../ohio-construction-sweep-2026-12-30/permits.csv)
distinguish three projects with similar identifiers. Page numbers refer to that edition of the rolling list.

| Project | County and address | Construction coverage | Disturbed acres |
| --- | --- | --- | ---: |
| Centra – New Albany, CADC CMH01, LLC | Franklin, 6300 Central College Road | [4GC10998*AG, p. 271](https://dam.assets.ohio.gov/image/upload/epa.ohio.gov/Public/DSW/Construction.pdf#page=271) | 12.51 |
| CMH01 Holdings LP | Clark, 601 Benjamin Drive, Springfield | [1GC10043*BG, p. 57](https://dam.assets.ohio.gov/image/upload/epa.ohio.gov/Public/DSW/Construction.pdf#page=57) | 11 |
| Aligned Data Centers CMH01 | Licking, 6770 Mink Street, Pataskala | [4GC11184*AG, p. 416](https://dam.assets.ohio.gov/image/upload/epa.ohio.gov/Public/DSW/Construction.pdf#page=416) | 86 |

## What would establish the water path

[verified] [New Albany’s water and sewer department](https://newalbanyohio.org/public-service/water-sewers/)
describes Columbus water service and treatment of municipal sanitary flows.
The auditor returns null for both WATERSERV and SEWERSERV on both parcels.
[inference] Columbus is a plausible provider. Blank fields leave service unresolved.

[reference] CENTRA specifies air-cooled chillers and liquid cooling capability.
Neither specification quantifies water demand.
[open] Locate any development agreement, city approval and stamped engineering plans under
222-003108 or CADC CMH01 LLC. Check the water tap, sanitary connection and downstream treatment
plant separately from the stormwater outlet and receiving stream. Do not assign the Beech Road
drainage path to this Franklin County address.
