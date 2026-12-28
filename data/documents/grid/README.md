# Grid reliability events (original records)

**Collection:** `grid/` · immutable source evidence

Primary-source records of bulk-power-system reliability events that bear on the
BOSC corridor's backup-generation question — i.e. events that force, or authorize,
"emergency" backup generators (the data-center diesel fleet under OEPA Air PTI
**P0138965**, `data/extracted/permits/4132514.epa.yaml`) into runtime. These give
the air-quality / dispatch modeling (Epic #1172) a real calibration target rather
than a pure hypothetical. Raw bytes are never edited; structured reads live in the
mirrored [`data/extracted/grid/`](../../extracted/grid/).

## Contents

### `pjm-202c-2026/` — PJM hot-weather FPA §202(c) emergency orders (June–July 2026)

Web-captured from **DOE CESER** ([2026 §202(c) orders](https://www.energy.gov/ceser/2026-doe-202c-orders))
and PJM. During the late-June/early-July 2026 PJM heat event, DOE issued two
Federal Power Act §202(c) emergency orders on PJM's application:

| File | Document | Issued |
|---|---|---|
| `doe-order-202-26-33.pdf` | DOE Order 202-26-33 — authorizes PJM to **direct backup generation** at data centers/large loads as last resort before/during an EEA 3 | 2026-06-30 |
| `doe-order-202-26-32.pdf` | DOE Order 202-26-32 — directs PJM to dispatch **specified generating units** | 2026-06-30 |
| `pjm-application-202-26-33.pdf` | PJM's underlying §202(c) request (letter to Secretary Wright) | 2026-06-27 |

Capture provenance (source URLs, SHA-256, byte sizes, content-verified dates) is in
[`pjm-202c-2026/filename-map.yaml`](pjm-202c-2026/filename-map.yaml). Order 202-26-33
is the one directly relevant to the corridor: it is the federal authorization for the
**reliability-triggered dispatch of data-center backup generation**.

**Scope caveat (chain of custody).** These are *region-wide* PJM orders. They do
**not** establish that the Bistrozzi P0138965 facility specifically ran its gensets —
that facility was permitted only 2026-05-28 and is still in construction. The
facility-level dispatch claim is tracked `[open]` in the extracted record, not
`[verified]`. See [`data/extracted/grid/pjm-202c-emergency-2026.event.yaml`](../../extracted/grid/pjm-202c-emergency-2026.event.yaml).

### `aep-lyka-2026/` — AEP Ohio "Lyka Transmission Project" (345kV substation + line, issue #1476)

Web-captured from **AEP Ohio's own project page**
([aeptransmission.com/ohio/Lyka](https://www.aeptransmission.com/ohio/Lyka/)) —
the first primary-utility-project-level grid instrument for the Lima campus (the
existing corpus's power story otherwise runs only through the OEPA air-permit
generator count, `data/extracted/permits/4132514.epa.yaml`). AEP Ohio proposes a
new **Lyka Substation** on a customer-owned parcel between N West St and N Cole
St, Sugar Creek Township, plus **~4 miles of new 345kV transmission line**.

| File | Document | Dated |
|---|---|---|
| `Lyka_ProjectFactsheet_V2.pdf` | Project fact sheet — scope, purpose, schedule (OPSB filing "Early 2027," in-service "Summer 2028") | 2026-04-08 |
| `Lyka_MapPoster2.pdf` | Study-area map — 45 numbered candidate line-route segments, no route finalized | undated (same capture) |

Capture provenance is in
[`aep-lyka-2026/filename-map.yaml`](aep-lyka-2026/filename-map.yaml). Structured
read: [`data/extracted/grid/aep-lyka-transmission-2026.project.yaml`](../../extracted/grid/aep-lyka-transmission-2026.project.yaml).

**Scope caveat (chain of custody).** As of the 2026-07-11 capture, **no OPSB case
number has been filed** — AEP's own schedule puts the regulatory filing at "Early
2027." A distinct, unrelated Ohio History Connection/SHPO consultation (OHPO
project ID `2026ALL68059`, "Lyka Station STATCOM Project," received 2026-04-08)
should not be conflated with the OPSB siting case itself. Neither AEP's project
page nor its fact sheet names a customer ("a commercial customer's facility");
the Google/Bistrozzi attribution in local press is tracked `[inference]`, not
`[verified]` — see the extracted record.

### `puco-26-1165-el-pip/` — AEP Ohio 2027 PIPP Rider update: Google's initial comments

The corpus's first filing pulled from the **PUCO Docketing Information System** itself. DIS
rejects automated retrieval, so it was downloaded by hand in a browser and handed over as a
file. Ohio Power Company proposes, in its 2027 PIPP Rider update (**PUCO Case No.
26-1165-EL-PIP**, with deferral accounting in **26-1166-EL-AAM**), to bill **Schedule DCT**
data-center customers entirely at the first-block rate. Google objects to doing that in a
45-day rider update.

| File (as received) | Document | Filed |
|---|---|---|
| `PUCOGoogle.pdf` | *Initial Comments of Google LLC*, 17 pp. (Bricker Graydon Wyatt LLP, D. F. Borchers counsel of record). Attachment A carries Google's own estimates of the 2027 class allocation of the $218.8M revenue requirement. | 2026-12-10 16:57:32 |

Docket metadata (DocID, CMID, case numbers), sha256 and the page map are in
[`puco-26-1165-el-pip/filename-map.yaml`](puco-26-1165-el-pip/filename-map.yaml). Structured
read: [`data/extracted/grid/puco-26-1165-el-pip.google-comments.yaml`](../../extracted/grid/puco-26-1165-el-pip.google-comments.yaml).

**Scope caveat (chain of custody).** This is one party's comments, and Ohio Power's
Application is **not held**. Any figure the comments attribute to the Application is Google's
account of that record. Google's own allocation estimates are labelled as Google's. The rider
covers all of AEP Ohio's territory, so the shelf sits flat under `grid/` rather than in a site
subdirectory. The filing names no campus and does not say that Google itself takes service under
Schedule DCT.

### `findlay/` — Hancock County grid posture (issue #1464)

Site-scoped: this subdirectory is named in `_FINDLAY.corpus_relpaths`, which is
what keeps a Hancock County siting docket out of Lima's reference build. Five
files, captured 2026-07-31 from AEP Transmission's Ohio regulatory-filings index,
AEP Ohio's rates page, and PJM's Load Analysis Subcommittee materials.

| File | Document | Dated |
|---|---|---|
| `Rocky Ford 138 kV Station Project Letter of Notification.pdf` | AEP Ohio Transco's LON for the Rocky Ford 138 kV Station — **OPSB Case No. 24-0707-EL-BLN**, Cass Township, ~6.25 ac, ~$8,700,000, IPP-reimbursed | 2024-09-10 |
| `Ebersole-Fostoria Center 2 138 kV Cut-In and Rocky Ford-Border Basin 138 kV Tie Line Project Construction Notice.pdf` | Ohio Power Company's CN for the cut-in + tie line — **OPSB Case No. 24-0706-EL-BNR**, ~$2,214,000, IPP-reimbursed | 2024-09-10 |
| `Rocky Ford 138 kV Station Project Public Notice.pdf` | AEP Ohio's public notice binding both case numbers, with the TR 238 / CR 216 location and the intervention window | undated in its own layer |
| `20250916-item-04f---aep-large-load-request.pdf` | AEP's "2025 Load Forecast Adjustments" to the PJM Load Analysis Subcommittee — the Ohio queue funnel (38 GW → 13.0 GW → 11.1 GW) and cumulative additions, all zone-level | 2025-09-16 |
| `July_24_2026_AEP_Ohio_Tariff_Book.pdf` | Ohio Power Company retail tariff, P.U.C.O. No. 22 — **Schedule DCT** at Original Sheet Nos. 223-1..223-7 | 2026-07-24 |

Capture provenance is in [`findlay/filename-map.yaml`](findlay/filename-map.yaml).
Structured reads live under
[`data/extracted/grid/findlay/`](../../extracted/grid/findlay/).

**Naming caveat (chain of custody).** The construction notice's *served filename*
says `Ebersole-Fostoria Center 2`; the document's own cover page and running
headers say `Ebersole-Fostoria Central #2`, and AEP's public notice for the same
pair spells it `Ebersol-Fostoria Central #2`. The as-received name is kept
verbatim and the document's own spelling is recorded as `canonical` in the
filename map — the source file is not renamed.

**Scope caveat (chain of custody).** Rocky Ford is a **generation**
interconnection — the substation AEP must build to receive Border Basin I's
120 MW/81 MW solar plant under FERC-approved interconnection agreement PJM
AE1-146. It is *not* a data-center service point and *not* the One Power
Megawatt Hub's undocumented +300 MW. The tariff book is captured because every
secondary account of Schedule DCT paraphrases it; only sheets 223-1..223-7 and
the 105-1 cross reference are read.

### `sandusky/` — ATSI / Ohio Edison Letter of Notification, OPSB 26-0527-EL-BLN (issue #1385)

The Sandusky South Substation LoN (2026-04-27) for Aligned's NEO-01 campus, Perkins Twp, captured from
FirstEnergy's project page because PUCO DIS gates its document viewer behind reCAPTCHA. Capture
provenance: [`sandusky/filename-map.yaml`](sandusky/filename-map.yaml). Structured read:
[`data/extracted/grid/sandusky/sandusky-south-substation-26-0527.project.yaml`](../../extracted/grid/sandusky/sandusky-south-substation-26-0527.project.yaml).
The OPSB Staff Report and Staff data-request responses are not yet pulled.

### `fort-wayne/` — two Indiana commission orders on Google's electric service (issue #1451)

Final orders of the Indiana Utility Regulatory Commission, fetched from its own site on 2026-12-25:
Cause No. 46276 (2026-04-29, the Google / Indiana Michigan Power contract) and Cause No. 46097
(2025-02-19, the large-load terms of Tariff I.P., with the settlement and tariff sheets bound in).
Capture provenance: [`fort-wayne/filename-map.yaml`](fort-wayne/filename-map.yaml). Structured reads:
[`data/extracted/grid/fort-wayne/`](../../extracted/grid/fort-wayne/). The contract itself, the 46276 S1
subdocket and the 46097 semi-annual reports are not held.

### `urbana/` and `sidney/` — PJM's 2025 Dayton Supplemental Projects decks

Two slide decks from PJM's Transmission Expansion Advisory Committee, fetched from pjm.com on
2026-12-26. Each lists large customer requests to AES Ohio by substation, date and megawatts.

| File | Requests that bear on a site | Dated |
|---|---|---|
| `urbana/20250708-item-05---dayton-supplemental-projects.pdf` | Sidney (slide 5, 400 MW), Urbana (slide 6, 300 MW), Piqua (slide 7, 600 MW, since raised to 1,400 MW) | 2025-07-08 |
| `sidney/20250909-item-07---dayton-supplemental-projects.pdf` | Sidney (slides 7-8, the same request with its $69.6M grid plan) | 2025-09-09 |

Capture provenance is in [`urbana/filename-map.yaml`](urbana/filename-map.yaml) and
[`sidney/filename-map.yaml`](sidney/filename-map.yaml).

**Scope caveat (chain of custody).** No slide names a customer. Each link to a campus is an
`[inference]` made in that site's record, and the megawatts are grid requests, not computing loads.
