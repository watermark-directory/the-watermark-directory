---
site: canton
title: The well census at Canton · Stark — Stark County, OH
---

This site's copy of the [Ohio well-log census](../README.md):
`reference/ohio-waterwells/stark.csv`, pulled with `watermark waterwells --county Stark` on
2026-12-24. Every figure below was counted off the committed CSV — nothing here is fabricated,
inferred, or estimated by BOSC.

## Headline (last pull)

**19,312** logged wells (all record type `W`, well). Completion dates span **1916 → 2020**
(19,304 dated; the newest log is 2020-05-04). 1 row carries a date outside that span
(2099-12-13, which cannot be a completion date). It is kept as the service returned it and
counted in every other figure here. All 19,312 carry coordinates (NAD83); by how the point was
located: 14,198 GLOBAL POSITIONING SYSTEM · 1,303 DIGITAL MAP · 513 MAP-OTHERS · 375 GEOCODE ·
255 under 4 other labels · 2,668 unrecorded.

By **use**, as the logs code it: 8,298 DOMESTIC · 1,125 MONITOR · 258 AGRIC/IRRIG · 97
DEWATERING WELL · 76 PUBLIC/SEMI-PUB · 72 COMMERCIAL · 38 OTHER · 34 RECOVERY WELL · 166 under
19 other labels · 9,148 unrecorded.

By **aquifer**, as the logs name it: 5,617 SANDSTONE · 5,571 SHALE · 3,368 SAND & GRAVEL · 804
GRAVEL · 462 SAND · 3,000 under 90 other labels · 490 unrecorded.

Reported values (p50 / p90): **total depth** 110 / 255 ft (n=19,294), logs with a depth above
zero · **static water level** 40 / 98 ft below surface (n=18,490) · **test yield** 15 / 30 gpm
(n=17,648).

## A bulk pull, not a reading

This county was pulled in one pass with 35 others so that every registered Ohio site has its own
county's census on file (#2419). No well in it has been read against this site's record. The
figures above are counts of what the drillers' logs state, county-wide; none is a finding about
a parcel, a project or today's water table.

**9,148 of 19,312** rows carry no use code, so the 8,298 wells coded `DOMESTIC` are a floor on
the private-well population here, not a count of it.
