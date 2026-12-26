# fort-recovery/ — village minutes and the township's hearing notice

Source documents for the Fort Recovery watershed point (#2245). The bytes are held in the artifact
vault; this folder keeps their record.

## Source

| Folder | What it holds | From |
|---|---|---|
| `council/` | All 22 sets of 2026 village council minutes posted by 2026-12-25 (01-05 to 12-07) | [fortrecoveryohio.gov/meeting-minutes](https://www.fortrecoveryohio.gov/meeting-minutes) |
| `recovery-township/` | The notice of the 2026-12-30 hearing on data-center zoning, as printed 2026-12-18 | A local news site's image; the text matches The Daily Standard's public-notice page |

Names as received, SHA-256, dates read from the pages, and journal page numbers are in each folder's
`filename-map.yaml`. What the documents show is in `data/extracted/fort-recovery/data-centers.md`.

## Custody caveats

1. **One posted name carries the wrong date.** `06+01+2026+COUNCIL+MINUTES.pdf` is the May 18
   meeting. June 1 is the file ending `-36832c92`.
2. **The minutes are scans with no text layer.** Any "not mentioned" finding rests on OCR.
3. **Not cleared for public download.** The minutes name residents, and one set names a child.
   Review before clearing.

## Not held

- The 2026-12-21 minutes, where the mayor described the data-center proposal. Not posted yet.
- Journal pages 1699–1700, between the 01-05 and 01-19 minutes.
- The full text of the township's proposed amendment, on view at the Mercer County Commissioners'
  Office.
- The newspaper and radio reports. They are cited by URL and not copied here.
