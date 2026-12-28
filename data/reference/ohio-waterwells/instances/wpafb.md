---
site: wpafb
title: The well census at Dayton · WPAFB — Montgomery County, OH
---

This site's copy of the [Ohio well-log census](../README.md):
`reference/ohio-waterwells/montgomery.csv`, pulled with `watermark waterwells --county
Montgomery` on 2026-12-24. Every figure below was counted off the committed CSV — nothing here
is fabricated, inferred, or estimated by BOSC.

## Headline (last pull)

**9,969** logged wells (all record type `W`, well). Completion dates span **1913 → 2020** (9,932
dated; the newest log is 2020-04-30). 1 row carries a date outside that span (2098-01-19, which
cannot be a completion date). It is kept as the service returned it and counted in every other
figure here. All 9,969 carry coordinates (NAD83); by how the point was located: 5,106 DIGITIZED
· 2,415 GEOCODE · 1,174 GLOBAL POSITIONING SYSTEM · 699 DIGITAL MAP · 204 under 3 other labels ·
371 unrecorded.

By **use**, as the logs code it: 1,566 MONITOR · 1,423 DOMESTIC · 209 AGRIC/IRRIG · 58
DEWATERING WELL · 56 PIEZOMETER · 46 PRESSURE RELIEF · 43 TEST WELL · 42 VAPOR EXTRACTIO · 284
under 17 other labels · 6,242 unrecorded.

By **aquifer**, as the logs name it: 2,026 SAND & GRAVEL · 1,990 GRAVEL · 1,817 SHALE · 1,504
LIMESTONE · 480 SAND · 1,971 under 72 other labels · 181 unrecorded.

Reported values (p50 / p90): **total depth** 70 / 141 ft (n=9,969), logs with a depth above zero
· **static water level** 20 / 55 ft below surface (n=8,401) · **test yield** 12 / 35 gpm
(n=6,977).

## A bulk pull, not a reading

This county was pulled in one pass with 35 others so that every registered Ohio site has its own
county's census on file (#2419). No well in it has been read against this site's record. The
figures above are counts of what the drillers' logs state, county-wide; none is a finding about
a parcel, a project or today's water table.

**6,242 of 9,969** rows carry no use code, so the 1,423 wells coded `DOMESTIC` are a floor on
the private-well population here, not a count of it.
