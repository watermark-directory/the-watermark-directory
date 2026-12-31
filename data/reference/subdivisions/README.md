# Allen County political-subdivision meeting-records registry

The canonical roster of Allen County's meeting-holding bodies — the 12 townships,
the cities and villages, and the meeting-holding special districts in the BOSC
thread — and **where each one publishes its minutes and agendas online**. This is
the registry the subdivision-records connectors (`src/watermark/civic/`) read: discovery
fills the `publishing:` block, and per-platform fetchers then pull each body's
documents into `data/documents/<slug>/` for the existing OCR/index → timeline path.

List the registry with `watermark subdivisions list`; probe a body's publishing with
`watermark subdivisions discover`.

⚠️ **This registry is CURATED, not connector-generated, and that is deliberate.** The
root rule that a regenerated reference dataset is never hand-edited (because the next
pull reverts it) governs the connector pulls — ECHO, USGS, NOAA — where a `watermark`
subcommand *writes* the committed file. Nothing writes this one. `discover` is
**read-only** by design: it prints findings for review and never rewrites the registry,
and confirmed results are folded into the YAML **by hand** (`src/watermark/civic/CLAUDE.md`).
That is what keeps `grounded` and `discovered` from blurring — the grounded fields are
transcribed from a committed roster and must not be overwritten by a web crawl, and each
`publishing:` block carries its own `discovered:` provenance instead. The registry is the
*input* to discovery, not its output.

## Per-site resolution

The registry resolves **per active site** (`watermark --site <slug>`). This flat
`subdivisions/subdivisions.yaml` is **Lima's** registry — Lima keeps the legacy flat
path so the committed litigation corpus is never relocated. Every peer site slug-scopes
its own registry under `subdivisions/<slug>/subdivisions.yaml`. Each registry declares
its owner in `meta.site`; `load_registry` refuses to read a registry whose `meta.site`
disagrees with the active site, so a peer's bodies can never leak into a Lima run (or
vice versa).

Two peer registries exist today:

- [`findlay/`](findlay/) — Hancock County's 32 bodies, grounded in that county's own
  Directory of Officials and swept 2026-08-01 (#1839, the epic-#1520 pilot).
  `watermark --site findlay subdivisions list` · `… subdivisions discover`
- [`sidney/`](sidney/) — Shelby County's 7 bodies, swept 2026-08-11 (#1999). Grounded
  **differently**, and the difference is the point: Shelby County publishes no Directory
  of Officials, so `grounded_sources` is a *list* and most bodies carry a null cadence.
  The City's Rules of the City Council carry the one that matters.
  `watermark --site sidney subdivisions list` · `… subdivisions discover`

Note that
**Bluffton is in both registries**: it straddles the Allen/Hancock line and each county's
roster grounds it independently. Three township names (Amanda, Jackson, Marion) are also
slugs in both — different bodies in different counties, kept apart because the registries
are separate files and their meeting trees nest separately (Lima flat, peers under
`<slug>/`).

## What is grounded vs. discovered

Two kinds of fact live here, held to different standards:

- **Grounded** (`name`, `type`, `governing_body`, `meeting_schedule`, `office`) is
  transcribed **verbatim** from a committed county-published roster (see
  `meta.grounded_sources`) — never from outside knowledge. Each entry names the
  roster it came from in `grounded_from`. These are immutable source facts.
- **Discovered** (`publishing.website`, `publishing.records_url`,
  `publishing.platform`) is a **live-web finding**. Each carries a
  `publishing.discovered:` block with the date and method. A body that has not been
  through discovery has `platform: unknown` / `records_url: null` — which means
  *"not yet looked"*, **never** *"publishes nothing."*

## The publishing landscape (why this isn't one connector)

There is no county-wide meetings API. Each body publishes however it likes, so the
connector layer is a small set of platform adapters keyed off `publishing.platform`,
not one fetcher. After the 2026-06-08 sweep of all 24 bodies:

| platform | meaning | example bodies |
|----------|---------|----------------|
| `civicplus` | CivicPlus / CivicEngage "Agenda Center" (structured agendas+minutes) | City of Lima (`limaohio.gov/AgendaCenter`), LACRPC |
| `wordpress` | WordPress site, links on a "minutes" page | Bath, Shawnee, Perry, Amanda Twps; Cairo, Elida |
| `revize` | Revize municipal CMS | Beaverdam |
| `wix` | Wix site builder | American Twp |
| `unknown` | a site was found but the CMS wasn't fingerprinted, or the site blocked the fetch | Auglaize (.gov), Bluffton (Duda CDN), Spencerville (static), Lafayette (JS shell), Delphos & AEDG (403 WAF) |
| `facebook` | the only web presence is a Facebook page | Richland, Sugar Creek Twps; Harrod |
| `request_only` | no online posting found; obtain by public-records request | Jackson, Marion, Monroe, Spencer Twps |

## Known gaps & caveats (read before using)

1. **Coverage = all 24 bodies looked at once (2026-06-08).** 11 publish online (a
   classifiable site or a found records page), 4 are Facebook-only, 4 are
   records-request-only, and 2 (Delphos, AEDG) front a WAF that blocks the fetch.
   A `discovered:` block means *looked*; `platform: unknown` next to one means
   *CMS unfingerprinted / site blocked*, **not** *publishes nothing*.
2. **WAF-blocked bodies need another route.** Delphos and the AEDG/Port Authority
   return HTTP 403 to the connector even with a browser User-Agent (JS/WAF
   challenge). Their homepages are confirmed; a future fetcher needs a headless
   browser or a records request. The AEDG posts **no** board minutes on its site at
   all — request-only for the econ-dev body central to the BOSC thread.
3. **Meeting cadence is the standing schedule, not attendance.** A printed "2nd &
   4th Monday" does not assert a meeting occurred on any given date; resolve actual
   sittings (and cancellations/special meetings) against the posted records.
3. **Sites move.** Shawnee Township already migrated `shawneetownship.com` →
   `shawneetownshipohio.gov`. The `discovered.asof` date bounds each finding.
4. **County line straddles.** Bluffton (Allen/Hancock) and Delphos (Allen/Van Wert)
   are listed as Allen County seats of record.
5. **The county itself is elsewhere.** The Board of County Commissioners' minutes
   are not in this registry — they are the already-ingested corpus under
   `data/extracted/commissioners/`. This registry is the *sub*divisions.

<!-- catalog:begin (generated by `watermark catalog render`; do not edit inside) -->

**Cataloged datasets** — generated from `data/catalog/reference/`; run `watermark catalog render --apply` after editing an entry.

### `subdivisions` — Allen County Political-Subdivision Meeting-Records Registry

Source: Allen County county-published rosters (Township Trustees & Fiscal Officers; Mayors; Govt-Structure) for every grounded fact, plus a read-only live-web discovery pass (`watermark subdivisions discover`) whose publishing blocks were folded in by hand — discovery never rewrites this file, so it is not a regenerator. · License: Public records (local government open data) · Access: public · Site scope: lima-legacy · Refresh: on-demand, last 2026-06-08

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-akron` — Summit County Political-Subdivision Meeting-Records Registry (Akron)

Source: Hand-curated registry, scaffolded empty by `watermark onboard akron` (2026-12-22). No Summit County roster is committed yet, so no body is enumerated and no discovery sweep has run. When one lands, publishing blocks come from a read-only discovery pass (`watermark --site akron subdivisions discover`) folded in by hand — discovery never rewrites this file, so it is not a regenerator. · License: Public records (local government open data) · Access: public · Site scope: site:akron · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/akron/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-ashville` — Pickaway County Political-Subdivision Meeting-Records Registry (Ashville)

Source: Hand-curated registry, scaffolded empty by `watermark onboard ashville` (2026-11-17). No Pickaway County roster is committed yet, so no body is enumerated and no discovery sweep has run. When one lands, publishing blocks come from a read-only discovery pass (`watermark --site ashville subdivisions discover`) folded in by hand — discovery never rewrites this file, so it is not a regenerator. · License: Public records (local government open data) · Access: public · Site scope: site:ashville · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/ashville/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-athens` — Athens County Political-Subdivision Meeting-Records Registry (Athens)

Source: Hand-curated registry, scaffolded empty by `watermark onboard athens` (2026-12-22). No Athens County roster is committed yet, so no body is enumerated and no discovery sweep has run. When one lands, publishing blocks come from a read-only discovery pass (`watermark --site athens subdivisions discover`) folded in by hand — discovery never rewrites this file, so it is not a regenerator. · License: Public records (local government open data) · Access: public · Site scope: site:athens · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/athens/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-bucyrus` — Bucyrus and Crawford County public meeting registry

Source: Empty registry created by `watermark onboard bucyrus` for #1288. Enumeration requires a roster of local public bodies. · License: Public records (local government open data) · Access: public · Site scope: site:bucyrus · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/bucyrus/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-canton` — Stark County Political-Subdivision Meeting-Records Registry (Canton)

Source: Hand-curated registry, scaffolded empty by `watermark onboard canton` (2026-11-17). No Stark County roster is committed yet, so no body is enumerated and no discovery sweep has run. When one lands, publishing blocks come from a read-only discovery pass (`watermark --site canton subdivisions discover`) folded in by hand — discovery never rewrites this file, so it is not a regenerator. · License: Public records (local government open data) · Access: public · Site scope: site:canton · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/canton/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-chillicothe` — Chillicothe and Ross County public meeting registry

Source: Empty registry created by `watermark onboard chillicothe`. Enumeration requires a roster of local public bodies. · License: Public records (local government open data) · Access: public · Site scope: site:chillicothe · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/chillicothe/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-cincinnati` — Cincinnati and Hamilton County public meeting registry

Source: Empty registry created by `watermark onboard cincinnati` for #2597. Enumeration requires a roster of local public bodies. · License: Public records (local government open data) · Access: public · Site scope: site:cincinnati · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/cincinnati/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-cleveland` — Cuyahoga County Political-Subdivision Meeting-Records Registry (Cleveland)

Source: Hand-curated registry, scaffolded empty by `watermark onboard cleveland` (2026-12-22). No Cuyahoga County roster is committed yet, so no body is enumerated and no discovery sweep has run. When one lands, publishing blocks come from a read-only discovery pass (`watermark --site cleveland subdivisions discover`) folded in by hand — discovery never rewrites this file, so it is not a regenerator. · License: Public records (local government open data) · Access: public · Site scope: site:cleveland · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/cleveland/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-coshocton` — Coshocton County Political-Subdivision Meeting-Records Registry (Coshocton)

Source: Hand-curated registry, scaffolded empty by `watermark onboard coshocton` (2026-12-22). No Coshocton County roster is committed yet, so no body is enumerated and no discovery sweep has run. When one lands, publishing blocks come from a read-only discovery pass (`watermark --site coshocton subdivisions discover`) folded in by hand — discovery never rewrites this file, so it is not a regenerator. · License: Public records (local government open data) · Access: public · Site scope: site:coshocton · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/coshocton/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-findlay` — Hancock County Political-Subdivision Meeting-Records Registry (Findlay)

Source: Hancock County, Ohio Directory of Officials 2026 (data/documents/findlay/reference/) for every grounded fact, plus a read-only live-web discovery sweep of all 32 bodies (`watermark --site findlay subdivisions discover`, 2026-08-01) whose publishing blocks were folded in by hand — discovery never rewrites this file, so it is not a regenerator. · License: Public records (local government open data) · Access: public · Site scope: site:findlay · Refresh: on-demand, last 2026-08-01

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/findlay/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-fort-recovery` — Mercer County Political-Subdivision Meeting-Records Registry (Fort Recovery)

Source: Hand-curated registry, scaffolded empty by `watermark onboard fort-recovery` (2026-12-22). No Mercer County roster is committed yet, so no body is enumerated and no discovery sweep has run. When one lands, publishing blocks come from a read-only discovery pass (`watermark --site fort-recovery subdivisions discover`) folded in by hand — discovery never rewrites this file, so it is not a regenerator. · License: Public records (local government open data) · Access: public · Site scope: site:fort-recovery · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/fort-recovery/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-fremont` — Sandusky County Political-Subdivision Meeting-Records Registry (Fremont)

Source: Hand-curated registry, scaffolded empty by `watermark onboard fremont` (2026-12-22). No Sandusky County roster is committed yet, so no body is enumerated and no discovery sweep has run. When one lands, publishing blocks come from a read-only discovery pass (`watermark --site fremont subdivisions discover`) folded in by hand — discovery never rewrites this file, so it is not a regenerator. · License: Public records (local government open data) · Access: public · Site scope: site:fremont · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/fremont/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-jeffersonville` — Jeffersonville and Fayette County public meeting registry

Source: Empty registry created by `watermark onboard jeffersonville`. Enumeration requires a roster of local public bodies. · License: Public records (local government open data) · Access: public · Site scope: site:jeffersonville · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/jeffersonville/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-johnstown` — Johnstown and Licking County public meeting registry

Source: Empty registry created by `watermark onboard johnstown`. Enumeration requires a roster of local public bodies. · License: Public records (local government open data) · Access: public · Site scope: site:johnstown · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/johnstown/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-lancaster` — Fairfield County Political-Subdivision Meeting-Records Registry (Lancaster)

Source: Hand-curated registry, scaffolded empty by `watermark onboard lancaster` (2026-12-22). No Fairfield County roster is committed yet, so no body is enumerated and no discovery sweep has run. When one lands, publishing blocks come from a read-only discovery pass (`watermark --site lancaster subdivisions discover`) folded in by hand — discovery never rewrites this file, so it is not a regenerator. · License: Public records (local government open data) · Access: public · Site scope: site:lancaster · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/lancaster/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-lebanon` — Warren County Political-Subdivision Meeting-Records Registry (Lebanon)

Source: Empty registry generated from the Lebanon site profile in a fresh data directory. Onboarding preserves existing registries. No Warren County roster or publication findings are included. · License: Public records (local government open data) · Access: public · Site scope: site:lebanon · Refresh: on-demand

Regenerate: `watermark onboard lebanon --offline`

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/lebanon/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-logan` — Logan and Hocking County public meeting registry

Source: Empty registry created by `watermark onboard logan` for #1295. Enumeration requires a roster of local public bodies. · License: Public records (local government open data) · Access: public · Site scope: site:logan · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/logan/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-lordstown` — Trumbull County Political-Subdivision Meeting-Records Registry (Lordstown)

Source: Hand-curated registry, scaffolded empty by `watermark onboard lordstown` (2026-12-19). No Trumbull County roster is committed yet, so no body is enumerated and no discovery sweep has run. When one lands, publishing blocks come from a read-only discovery pass (`watermark --site lordstown subdivisions discover`) folded in by hand — discovery never rewrites this file, so it is not a regenerator. · License: Public records (local government open data) · Access: public · Site scope: site:lordstown · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/lordstown/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-newark` — Newark and Licking County public meeting registry

Source: Empty registry created by `watermark onboard newark` for #1284. Enumeration requires a roster of local public bodies. · License: Public records (local government open data) · Access: public · Site scope: site:newark · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/newark/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-oregon` — Oregon and Lucas County public meeting registry

Source: Empty registry created by `watermark onboard oregon`. Enumeration requires a roster of local public bodies. · License: Public records (local government open data) · Access: public · Site scope: site:oregon · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/oregon/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-piketon` — Pike County Political-Subdivision Meeting-Records Registry (Piketon)

Source: Hand-curated registry, scaffolded empty by `watermark onboard piketon` (2026-12-17). No Pike County roster is committed yet, so no body is enumerated and no discovery sweep has run. When one lands, publishing blocks come from a read-only discovery pass (`watermark --site piketon subdivisions discover`) folded in by hand — discovery never rewrites this file, so it is not a regenerator. · License: Public records (local government open data) · Access: public · Site scope: site:piketon · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/piketon/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-portsmouth` — Scioto County OH political subdivisions — meeting-records registry (Portsmouth)

Source: Three as-served captures committed under data/documents/portsmouth/reference/: the Scioto County Board of Elections elected-officials roster, and the Scioto County website's HTML shell with the JavaScript bundle that holds its text (the site renders client-side); one publishing block from a read-only discovery pass (`watermark --site portsmouth subdivisions discover`, 2026-12-21) folded in by hand · License: public record / public domain · Access: public · Site scope: site:portsmouth · Refresh: on-demand, last 2026-12-21

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/portsmouth/subdivisions.yaml` | application/x-yaml | no |
| `documents/portsmouth/reference/filename-map.yaml` | application/x-yaml | no |
| `documents/portsmouth/reference/scioto-county-elected-officials.boe-ohio-gov.html` | text/html | no |
| `documents/portsmouth/reference/scioto-county-home.sciotocountyoh-com.html` | text/html | no |
| `documents/portsmouth/reference/scioto-county-site-bundle-index-Ty40othL.sciotocountyoh-com.js` | application/javascript | no |

### `subdivisions-sandusky` — Erie County OH political subdivisions — meeting-records registry (Sandusky)

Source: Eleven as-served HTML captures committed under data/documents/sandusky/reference/ — the Erie County Board of Elections elected-officials roster, the county's Board of Commissioners, Commission Meeting Dates/Agenda and Erie Regional Planning Commission pages, Perkins Township's About Administration, Meetings & Minutes, Zoning Commission and Board of Zoning Appeals pages, and the City of Sandusky's City Commission, Planning Commission and BZA pages; publishing blocks from a read-only discovery pass (`watermark --site sandusky subdivisions discover`, 2026-12-21) folded in by hand · License: public record / public domain · Access: public · Site scope: site:sandusky · Refresh: on-demand, last 2026-12-21

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/sandusky/subdivisions.yaml` | application/x-yaml | no |
| `documents/sandusky/reference/filename-map.yaml` | application/x-yaml | no |
| `documents/sandusky/reference/erie-county-elected-officials.boe-ohio-gov.html` | text/html | no |
| `documents/sandusky/reference/erie-county-commissioners.eriecounty-oh-gov.html` | text/html | no |
| `documents/sandusky/reference/erie-county-commission-meetings.eriecounty-oh-gov.html` | text/html | no |
| `documents/sandusky/reference/erie-regional-planning-commission.eriecounty-oh-gov.html` | text/html | no |
| `documents/sandusky/reference/perkins-township-administration.perkinstownship-com.html` | text/html | no |
| `documents/sandusky/reference/perkins-township-meetings-minutes.perkinstownship-com.html` | text/html | no |
| `documents/sandusky/reference/perkins-township-zoning-commission.perkinstownship-com.html` | text/html | no |
| `documents/sandusky/reference/perkins-township-board-of-zoning-appeals.perkinstownship-com.html` | text/html | no |
| `documents/sandusky/reference/sandusky-city-commission.cityofsandusky-com.html` | text/html | no |
| `documents/sandusky/reference/sandusky-planning-commission.cityofsandusky-com.html` | text/html | no |
| `documents/sandusky/reference/sandusky-board-of-zoning-appeals.cityofsandusky-com.html` | text/html | no |

### `subdivisions-shalersville` — Portage County Political-Subdivision Meeting-Records Registry (Shalersville)

Source: Hand-curated registry, scaffolded empty by `watermark onboard shalersville` (2026-11-17). No Portage County roster is committed yet, so no body is enumerated and no discovery sweep has run. When one lands, publishing blocks come from a read-only discovery pass (`watermark --site shalersville subdivisions discover`) folded in by hand — discovery never rewrites this file, so it is not a regenerator. · License: Public records (local government open data) · Access: public · Site scope: site:shalersville · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/shalersville/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-sidney` — Shelby County OH political subdivisions — meeting-records registry

Source: City of Sidney "Rules of the City Council, February 2024" (adopted by ordinance) and the Shelby County "2024 Township Representatives" sheet, both committed under data/documents/sidney/reference/; publishing blocks from a read-only discovery pass (`watermark --site sidney subdivisions discover`) folded in by hand · License: public record / public domain · Access: public · Site scope: site:sidney · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/sidney/subdivisions.yaml` | application/x-yaml | no |
| `documents/sidney/reference/sidney-council-rules-2024.pdf` | application/pdf | yes |
| `documents/sidney/reference/shelby-township-officials-2024.pdf` | application/pdf | yes |
| `documents/sidney/reference/filename-map.yaml` | application/x-yaml | no |

### `subdivisions-springfield` — Clark County OH political subdivisions — meeting-records registry (Springfield)

Source: Ten as-served captures committed under data/documents/springfield/reference/ — the Clark County Board of Elections elected-officials roster, six Clark County pages (Board of Commissioners, Planning Commission, Rural Zoning Commission, Board of Zoning Appeals, Central CEDA Regional Planning Commission, Zoning Jurisdiction), the Clark County-Springfield Transportation Coordinating Committee's home page, the City of Springfield's City Commission page, and the City's 2026 PrimeGov meeting archive (JSON); publishing blocks from a read-only discovery pass (`watermark --site springfield subdivisions discover`, 2026-12-21) folded in by hand · License: public record / public domain · Access: public · Site scope: site:springfield · Refresh: on-demand, last 2026-12-21

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/springfield/subdivisions.yaml` | application/x-yaml | no |
| `documents/springfield/reference/filename-map.yaml` | application/x-yaml | no |
| `documents/springfield/reference/clark-county-elected-officials.boe-ohio-gov.html` | text/html | no |
| `documents/springfield/reference/clark-county-board-of-commissioners.clarkcountyohio-gov.html` | text/html | no |
| `documents/springfield/reference/clark-county-planning-commission.clarkcountyohio-gov.html` | text/html | no |
| `documents/springfield/reference/clark-county-rural-zoning-commission.clarkcountyohio-gov.html` | text/html | no |
| `documents/springfield/reference/clark-county-board-of-zoning-appeals.clarkcountyohio-gov.html` | text/html | no |
| `documents/springfield/reference/central-ceda-regional-planning-commission.clarkcountyohio-gov.html` | text/html | no |
| `documents/springfield/reference/clark-county-zoning-jurisdiction.clarkcountyohio-gov.html` | text/html | no |
| `documents/springfield/reference/clark-county-springfield-tcc.clarktcc-com.html` | text/html | no |
| `documents/springfield/reference/springfield-city-commission.springfieldohio-gov.html` | text/html | no |
| `documents/springfield/reference/springfield-primegov-archived-meetings-2026.springfieldohio-primegov-com.json` | application/json | no |

### `subdivisions-tiffin` — Seneca County Political-Subdivision Meeting-Records Registry (Tiffin)

Source: Hand-curated registry, scaffolded empty by `watermark onboard tiffin` (2026-12-18). No Seneca County roster is committed yet, so no body is enumerated and no discovery sweep has run. When one lands, publishing blocks come from a read-only discovery pass (`watermark --site tiffin subdivisions discover`) folded in by hand — discovery never rewrites this file, so it is not a regenerator. · License: Public records (local government open data) · Access: public · Site scope: site:tiffin · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/tiffin/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-violet-township` — Violet Township and Fairfield County public meeting registry

Source: Empty registry created by `watermark onboard violet-township`. Enumeration requires a roster of local public bodies. · License: Public records (local government open data) · Access: public · Site scope: site:violet-township · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/violet-township/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-wapakoneta` — Auglaize County Political-Subdivision Meeting-Records Registry (Wapakoneta)

Source: Hand-curated registry, scaffolded empty by `watermark onboard wapakoneta` (2026-10-13). No Auglaize County roster is committed yet, so no body is enumerated and no discovery sweep has run. When one lands, publishing blocks come from a read-only discovery pass (`watermark --site wapakoneta subdivisions discover`) folded in by hand — discovery never rewrites this file, so it is not a regenerator. · License: Public records (local government open data) · Access: public · Site scope: site:wapakoneta · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/wapakoneta/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-wilmington` — Clinton County OH political subdivisions — meeting-records registry (Wilmington)

Source: Nine as-served HTML captures committed under data/documents/wilmington/reference/ — the Clinton County Board of Elections elected-officials roster, the county's Commissioners, County Boards and Directory pages, the Regional Planning Commission's home page, and the City of Wilmington's Public Meetings, Council, Planning Commission and BZA pages; publishing blocks from a read-only discovery pass (`watermark --site wilmington subdivisions discover`, 2026-12-21) folded in by hand · License: public record / public domain · Access: public · Site scope: site:wilmington · Refresh: on-demand, last 2026-12-21

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/wilmington/subdivisions.yaml` | application/x-yaml | no |
| `documents/wilmington/reference/filename-map.yaml` | application/x-yaml | no |
| `documents/wilmington/reference/clinton-county-elected-officials.boe-ohio-gov.html` | text/html | no |
| `documents/wilmington/reference/clinton-county-commissioners.co-clinton-oh-us.html` | text/html | no |
| `documents/wilmington/reference/clinton-county-boards.co-clinton-oh-us.html` | text/html | no |
| `documents/wilmington/reference/clinton-county-directory.co-clinton-oh-us.html` | text/html | no |
| `documents/wilmington/reference/clinton-county-rpc-home.clintoncountyrpc-org.html` | text/html | no |
| `documents/wilmington/reference/wilmington-public-meetings.wilmingtonohio-gov.html` | text/html | no |
| `documents/wilmington/reference/wilmington-city-council.wilmingtonohio-gov.html` | text/html | no |
| `documents/wilmington/reference/wilmington-planning-commission.wilmingtonohio-gov.html` | text/html | no |
| `documents/wilmington/reference/wilmington-board-of-zoning-appeals.wilmingtonohio-gov.html` | text/html | no |

### `subdivisions-wpafb` — Montgomery + Greene County OH political subdivisions — meeting-records registry (Dayton · WPAFB)

Source: As-served captures committed under data/documents/wpafb/reference/ (filename-map.yaml): the Montgomery County Board of Elections elected-officials roster (four form POSTs — all, cities, villages, townships), the Greene County BOE 2026 elected-officials list (PDF, vaulted), the Montgomery County boards-and-commissions pages, and the meeting pages of Dayton, Huber Heights, Riverside, Fairborn, Beavercreek, MVRPC, the Miami Conservancy District and the Montgomery SWCD. A read-only discovery pass (2026-12-21) has run; its platforms are not yet folded in. · License: public record / public domain · Access: public · Site scope: site:wpafb · Refresh: on-demand, last 2026-12-21

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/wpafb/subdivisions.yaml` | application/x-yaml | no |
| `documents/wpafb/reference/filename-map.yaml` | application/x-yaml | no |
| `documents/wpafb/reference/beavercreek-planning-commission.beavercreekohio-gov.html` | text/html | no |
| `documents/wpafb/reference/beavercreek-public-meetings.beavercreekohio-gov.html` | text/html | no |
| `documents/wpafb/reference/dayton-city-commission-office.daytonohio-gov.html` | text/html | no |
| `documents/wpafb/reference/fairborn-city-council.fairbornoh-gov.html` | text/html | no |
| `documents/wpafb/reference/fairborn-planning-board.fairbornoh-gov.html` | text/html | no |
| `documents/wpafb/reference/huber-heights-council.hhoh-org.html` | text/html | no |
| `documents/wpafb/reference/mcd-meetings-and-minutes.mcdwater-org.html` | text/html | no |
| `documents/wpafb/reference/montgomery-county-boards-directory.go-mcohio-org.html` | text/html | no |
| `documents/wpafb/reference/montgomery-county-elected-officials-cities.boe-ohio-gov.html` | text/html | no |
| `documents/wpafb/reference/montgomery-county-elected-officials-townships.boe-ohio-gov.html` | text/html | no |
| `documents/wpafb/reference/montgomery-county-elected-officials-villages.boe-ohio-gov.html` | text/html | no |
| `documents/wpafb/reference/montgomery-county-elected-officials.boe-ohio-gov.html` | text/html | no |
| `documents/wpafb/reference/montgomery-county-planning-commission-board.go-mcohio-org.html` | text/html | no |
| `documents/wpafb/reference/montgomery-county-planning.selectmcohio-com.html` | text/html | no |
| `documents/wpafb/reference/montgomery-swcd-home.montgomeryswcd-org.html` | text/html | no |
| `documents/wpafb/reference/mvrpc-board-of-directors.mvrpc-org.html` | text/html | no |
| `documents/wpafb/reference/mvrpc-board.go-mcohio-org.html` | text/html | no |
| `documents/wpafb/reference/port-authority-board.go-mcohio-org.html` | text/html | no |
| `documents/wpafb/reference/riverside-city-council.riversideoh-gov.html` | text/html | no |
| `documents/wpafb/reference/riverside-planning-commission.riversideoh-gov.html` | text/html | no |
| `documents/wpafb/reference/wpafb-airport-zoning-board.go-mcohio-org.html` | text/html | no |

### `subdivisions-youngstown` — Mahoning County Political-Subdivision Meeting-Records Registry (Youngstown)

Source: Hand-curated registry, scaffolded empty by `watermark onboard youngstown` (2026-12-17). No Mahoning County roster is committed yet, so no body is enumerated and no discovery sweep has run. When one lands, publishing blocks come from a read-only discovery pass (`watermark --site youngstown subdivisions discover`) folded in by hand — discovery never rewrites this file, so it is not a regenerator. · License: Public records (local government open data) · Access: public · Site scope: site:youngstown · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/youngstown/subdivisions.yaml` | application/x-yaml | no |

### `subdivisions-zanesville` — Zanesville and Muskingum County public meeting registry

Source: Empty registry created by `watermark onboard zanesville` for #1285. Enumeration requires a roster of local public bodies. · License: Public records (local government open data) · Access: public · Site scope: site:zanesville · Refresh: on-demand

| file | type | lfs |
| --- | --- | --- |
| `reference/subdivisions/zanesville/subdivisions.yaml` | application/x-yaml | no |

<!-- catalog:end -->
