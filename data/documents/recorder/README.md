# Recorder filings — deeds, notices & conveyances (original records)

**Collection:** `recorder/` · immutable source evidence

Allen County Recorder instruments (deeds, notices, conveyances) for the
BOSC-corridor parcels, plus a `youngstown/` site shelf of Mahoning County Recorder deeds and a
`chillicothe/` site shelf of Ross County Recorder deeds. Raw bytes are never edited; structured
reads live in the mirrored [`data/extracted/recorder/`](../../extracted/recorder/) as
`*.deed.yaml` / `*.notice.yaml`.

## Layout

| Subfolder | What |
|---|---|
| [`bistrozzi-deeds/`](bistrozzi-deeds/) | Bistrozzi-entity deeds (5 instruments). |
| [`bistrozzi-notices/`](bistrozzi-notices/) | Bistrozzi-entity lien-priority notices (R.C. 1311.04 Notices of Commencement). |
| [`port-authority/`](port-authority/) | Port-authority conveyances (e.g. `…-amazon-deed.pdf`). |
| [`youngstown/`](youngstown/) | Mahoning County Recorder deeds for the 1775 Logan Ave parcels, Youngstown site. Served as PNG page tiles; see its `filename-map.yaml`. |
| [`chillicothe/`](chillicothe/) | Ross County Recorder instruments for the former Chillicothe paper mill: the 2025 deed (Pixelle to US Paper Mill), the first mortgage of October 2025 and its July 2026 modification, and the six instruments recorded in August 2026 (two deeds, a lease memorandum, a mortgage assumption, a partial release and an easement agreement). Each is served as one PDF; see its `filename-map.yaml`. |

Files are named by the Recorder's **instrument number** (e.g.
`202508130008300.pdf` = recording date + sequence). Keep the as-received names —
the instrument number is the authoritative handle.
