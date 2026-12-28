# tiffin/council/ — City of Tiffin legislative record (data-center moratorium)

The City of Tiffin's own record of its twelve-month data-center moratorium, Resolution 2026-42.
Ingested for #1287. Until now the register (`data/extracted/tiffin/data-centers.md`) cited the
2026-04-06 minutes by URL and sha256 only, and carried the adoption as press coverage.

## Source

Retrieved 2026-12-19. The minutes come from `https://www.tiffinohio.gov/sites/default/files/docs/`,
linked from the City's [past-meetings page](https://www.tiffinohio.gov/departments/city-council/past-meetings).
The adopted resolution comes from the City's public **"Approved Legislation"** Google Drive folder,
which the same page links (path: `2026 / Resolutions`). Adopted legislation is not posted on the
City's own site.

Names as received, SHA-256, journal page numbers, PDF creation times and how each date was
content-verified are in [`filename-map.yaml`](filename-map.yaml).

| File | What it carries |
|---|---|
| `2026.04.06 City Council Meeting Minutes.pdf` | The **second reading** of Res. 2026-42, and the City Administrator on the record: **no data-center proposal** in Tiffin or Seneca County, and no company known to be marketing Tiffin for one |
| `2026.05.04 - City Council Meeting Minutes.pdf` | The first regular meeting after adoption. **No data-center item.** Pulled to find the approval of the 2026-04-20 minutes, and it does not name them (see below) |
| `Res. 2026-42.pdf` | **The adopted resolution**, signed: adopted **2026-04-20**, approved by the Mayor the same day, effective **2026-04-20**, twelve months, extendable by majority vote |
| `Res. 2026-43.pdf` … `Res. 2026-58.pdf` (15 files, no 56) | **Every later 2026 resolution**, through 2026-12-07. **None touches data centers or the moratorium.** Appointments, a federal-funds policy, the 2027 tax levy (2026-50, a certified copy) and three sewer-loan authorizations (2026-49, -51, -52). Held for the negative finding, and because 2026-44 to -46 were adopted at the unposted 2026-04-20 meeting |

## Custody caveats

1. **The minutes are posted unsigned.** Both end in a blank "Approved this … day of …" line with
   empty signature lines. Each PDF was created the morning of the next regular meeting (2026-04-20
   and 2026-05-18, per its own metadata), so the posted copy is probably the draft put before
   Council for approval, not the approved copy `[inference]`.
2. **The resolutions are signed, and only one is certified.** Each carries wet-ink signatures of
   the President of Council (or the President Pro-Tempore), the Clerk and the Mayor, with the dates
   handwritten. That is the City's authenticated copy. Only Res. 2026-50 adds a Clerk's
   Certificate of Copy. A certified copy of 2026-42 is a records request to the Clerk of Council.
3. **No vote tally is held.** The resolution certifies only "the necessary affirmative votes". The
   6–0 reported in the press stays `[reference]` until the 2026-04-20 minutes are read.
4. **The 2026-04-20 minutes are still not posted.** The 2026-05-04 minutes record "The May 4, 2026
   … minutes were approved as written", which cannot be right: a meeting cannot approve its own
   minutes, and the set due that night was 2026-04-20's. The text is kept as printed. The Council
   journal's own pagination brackets the missing minutes: 2026-04-06 ends on page 4442, and
   2026-05-04 begins on 4451.
5. **Numbers are assigned at introduction, not adoption.** Res. 2026-43 was adopted 2026-03-16, a
   month before 2026-42; both were introduced that night. A higher number is not a later act.
6. **"Resolution" and "ordinance" are used interchangeably** in both the minutes and the
   instrument. Sec. 5, Sec. 6 and the authentication line of Res. 2026-42 call it an ordinance. It
   is a resolution by its caption and title.

## Not ingested

- The 2026-04-06 **Committee of the Whole** minutes (270 KB), which the City posts beside each
  regular set. The regular minutes record "No additional Committee of the Whole was scheduled".
- Res. 2026-1 through 2026-41, which precede the moratorium's introduction. (2026-36 and 2026-56
  are not in the folder.)
- The 2026 `Ordinances` folder, unread. An extension or a zoning replacement could come as an
  ordinance, so the negative above covers resolutions only.
- The 2026-04-20 minutes, still unposted on 2026-12-19 (eight likely file names checked: all
  404).
