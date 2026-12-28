# Ohio SOS pull runbook

How to pull Ohio Secretary of State business filings into the corpus (#1951, epic #1950). The
list of what to pull is [`data/documents/sos/pull-manifest.yaml`](../data/documents/sos/pull-manifest.yaml)
(#1953). Shelving rules are in [`data/documents/sos/README.md`](../data/documents/sos/README.md)
(#1952). Every per-site artifact that records the blocked search should cite this page rather
than re-deriving the route.

## The route

### What is blocked, and since when

This is the canonical statement of the negative. It is a **blocked route, not an absence**: a
registration nobody could search for is `unsearched`, never `no-record`.

| Date | From | What happened | Recorded in |
| --- | --- | --- | --- |
| 2026-08-01 | curl and the agent fetch tool | `businesssearch.ohiosos.gov` and `www.ohiosos.gov` answer **HTTP 403** with a ~1.3 MB challenge page. `businesssearch.ohiosos.com` no longer resolves in DNS. | `data/extracted/bowling-green/power-watch.yaml` (`blocked_routes` → `OHIO-SOS`) |
| 2026-08-05 | plain GET with a browser user-agent | Same 403. | `data/extracted/bowling-green/record-watch.yaml` (`OHIO-SOS`) |
| 2026-10-18 | the requester | The registry sits behind a browser check. | `data/extracted/wapakoneta/data-centers.md` |
| 2026-12-21 | the agent's built-in browser | A 403 human-verification page. | `data/extracted/van-wert/ONBOARDING.md` |

An agent cannot complete this check and must not try to get past it. Bot-detection is the
registry's control, and working around it is out of bounds whatever the purpose. The search is a
**human step**.

### What works

A person in an ordinary browser session passes the check and can search and download. Two
sessions prove it:

- **#2255** (Youngstown, 2026-12-17): five Glorious Star, LLC filings downloaded by hand.
- **#2309** (Wapakoneta, 2026-12-20): a by-hand search that found no registration for Duos or
  CTS, recorded as a dated negative.

The portal names each download by its **DOC ID**, the 12-digit number stamped on every page
(`DOC ID ----> 202609704236`).

### What is untested

- **Retrieval by DOC ID.** If filing images are served at a stable URL keyed by DOC ID, then only
  the *search* would need a person, and the downloads could be scripted. Nobody has tested this.
  An agent's probe was refused on 2026-12-22, and no session has recorded the image URL. The next
  operator should note the address a filing image downloads from, using the browser's download
  list or address bar, and add it here. Note it, don't script it: whether that URL sits behind the
  same check is the open question.
- **The SOS bulk business-filing data download.** `power-watch.yaml` names it as a possible route.
  Nobody has located it or checked what it covers. It would give registration facts, not filing
  images, so it would not replace a pull.

## One pull session

A session is cheap per extra entity, so batch it. Work through the manifest's `unsearched` rows
for one or more sites in one sitting:

```bash
uv run watermark documents sos-manifest
```

### 1. Search, in a browser

At `businesssearch.ohiosos.gov`:

- Search **every** spelling in the row's `name` and `variants`. The corpus records names with
  casing and comma splits (`LIAMES LLC` / `Liames, LLC` / `That Liames, LLC`), and a miss on one
  spelling says nothing about another. Write down each spelling you searched.
- A trade name (`Ardent`, `EnergiAcres`) may sit over a differently registered entity. Where the
  row says to establish the legal name first, do that before searching.
- If a row says to resolve names from a parcel record first (Columbus), a search against a
  guessed name is not a search. Leave the row alone.

For each entity found, open its filing list and download **every** filing, not only the
formation. Agent changes, name changes, mergers and dissolutions are the history the pull exists
for. Keep the portal's file names.

### 2. Shelve

Put the files under `data/documents/sos/<site-slug>/`, where the slug is the site whose record
first cites the entity. Don't rename files: the as-received DOC ID name stays.

**A filing that serves two sites is shelved once, and citing it does not share it.** A site's
corpus is derived from its slug, so an extraction under `sos/wilmington/` is in Wilmington's
record and nobody else's. Amazon Data Services is the case in hand: Wilmington and Sidney both
need it. Shelve it under one site, then add the extraction's exact path
(`sos/wilmington/<doc_id>.sos.yaml`) to the other site's `corpus_relpaths` in
`src/watermark/sites/_profiles.py`. Don't use `data/corpus-attribution.yaml` for this: it moves an
artifact from one site to another, so it would take the filing away from the first site. The
manifest row lists the extraction under `extractions` with both sites in `sites`, and the check
fails until each site's corpus actually reads it.

Add a row per filing to that shelf's `filename-map.yaml`. Copy the shape of
`data/documents/sos/youngstown/filename-map.yaml`:

- **`meta`**: who retrieved the files, when, the route (`businesssearch.ohiosos.gov, a browser
  session by <who>`), and whether the set is every filing the portal lists.
- **Each filing**: `doc_id`, `filename`, `canonical` (`<entity-slug>-sos-<doc_id>.pdf`),
  `title`, `filed`, `date_basis`, `sha256`, `bytes`, `pages`, `fetched_at` and
  `content_verified`.
- **The filing date** comes from the document's own certificate or receipt page, never from the
  file name, and `date_basis` quotes where it came from.

### 3. Vault the bytes

PDFs are vaulted, not committed. After shelving:

```bash
uv run watermark documents manifest
```

Push the new bytes with `yidam vault push`, which needs the `YIDAM_VAULT_DEFAULT_*` credentials.
Then confirm the store actually holds them, because a committed record does not prove a push
happened:

```bash
uv run watermark documents manifest --check --remote
```

### 4. Extract, then review against the page images

```bash
uv run watermark ingest
```

```bash
uv run watermark extract <doc_id> --kind sos --write
```

The extraction lands in `data/extracted/sos/<site-slug>/`. **Review every field against the page
images before committing.** On the Youngstown filings the model:

- invented a "name change" and a "prior amendment" that no filing records
- read the cover letter's return address as the entity's principal office

A filing the extraction cannot represent can go in the filename-map only, with a note. An
example is a statutory agent's 151-page bulk address change that lists the entity on one page.

### 5. Record the outcome

For each entity, gather the facts read off the filings. Each is `[verified]`:

- registration number and form (domestic LLC, foreign qualification, corporation)
- formation or qualification date, and home jurisdiction
- statutory agent and agent address, with **every agent change** and its date
- organizer or incorporator, and any members or managers the filing names
- name changes, mergers, dissolutions and reinstatements

Then, in the same commit:

- **The manifest row.** For `pulled`, set `shelf`, `fetched` and `extractions` (paths relative to
  `data/extracted`). For `no-record`, set `searched`,
  `searched_by` and every name in `searched_names`. Never move a row to `no-record` without the
  names searched.
- **The site's register.** Replace each `[open]` SOS line the row cites with the result, dated.
  The coverage check then stops flagging that line. A clean negative is a finding: write it as
  *searched and absent* on that date, under those names.
- **Inference stays inference.** A shared agent, shared address or shared counsel is
  `[inference]` toward common control. Phrase it as a question and never draw it as a graph edge.
  52 E Gay St, Columbus (Vorys) as filer for both Lima's Bistrozzi Addition and Troy-Piqua's J5 is
  the standing example.

Run before committing:

```bash
uv run watermark documents sos-manifest --check
```

```bash
uv run watermark export --offline --all
```

(Every registered site must still export. Nothing is compared: `web/sites/` is generated, not
committed, so there is no bundle to re-export or to drift.)

## The coverage check

`watermark documents sos-manifest --check` runs in `mise run check` through
`tests/test_sos_manifest.py`. It scans `data/extracted/**`, `data/site/**` and the `README.md`
files under `data/documents/**` for an **unresolved SOS line**:

- a line naming the SOS (`SOS`, `SoS`, `Secretary of State`, `ohiosos`) that also carries
  `[open]`, `ACCESS-BLOCKED`, `unsearched` or `not pulled`
- `ohio_sos_agent: null`
- `sos_registrations_pulled: false`

Coverage is per line, and prose is covered by its content, never by its line number:

- **A line that names an entity** is covered by a row citing its file that names that entity in
  full: its `name`, a `variant`, or a `mention` (an acronym or role, like `CTS`), ignoring case
  and punctuation. The name must end where the line says it does: at a company suffix,
  punctuation with no company suffix later in that clause, or the end of the line. Any following
  word may be more of the name (`Urbana Owner II`, `Xenon Holdings and Services`, `Xenon
  Holdings, II LLC`), so the line doesn't match, and an ambiguous line is pinned with `covers`.
- **A wrapped prose line that names nothing** (its entity is on the line above) goes in the row's
  `covers`, pinned by at least 20 characters of its own text. The pin moves with the line.
- **A structured field standing alone on its line** (`ohio_sos_agent: null`,
  `sos_registrations_pulled: false`, with no YAML comment or one of the exact comments the
  records use: `[open]`, `[open] — SoS registered agent not pulled`, `access-blocked; recorded
  above with its lead`) names no entity, so
  the row cites its exact `path:line`. The same text inside a prose sentence is still prose. If an edit moves it, the check says so and the
  citation is updated.

So a new entity inserted above a cited line never inherits that citation.

A new `[open]` SOS line therefore fails the check until its entity is in the manifest. A file
whose SOS lines are not a pull goes in the manifest's `exempt` list with a reason, and an
exemption whose file stops tripping the scan must be deleted. A sentence that splits "SOS" and
"`[open]`" across two lines is not seen.

The check also confirms that every extraction a `pulled` row lists is in the corpus scope of every
site the row names.

## Out of scope

- **Indiana INBiz** (Fort Wayne's Hatchworks, #1452). The manifest carries it as `deferred`.
- Home-jurisdiction filings (Delaware and others). This pulls the **Ohio** record.
- The SOS **Elections** division (#1430), which is a different office.
- GLEIF LEI reconciliation (`watermark lei`), which has its own working route.
