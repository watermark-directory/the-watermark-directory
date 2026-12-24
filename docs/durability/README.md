# Institutional durability: what the repository answers, and what it cannot

Written answers to the questions in #2422 (epic #2415, phase 7). `/about/mission` commits to a
record "built to still be here when the decision it documents still matters." Phases 1 to 6 are
about the content lasting. This is about the project itself lasting.

**How to read this.** Each question gets one of three standings:

- **Answered from the repository.** The answer is checkable in a committed file, named beside it.
- **Not yet.** The repository shows the thing does not exist. The risk is stated.
- **The maintainer's to answer.** The repository cannot know. Nothing here guesses.
- **Decided.** The maintainer answered on 2026-12-24. The decision and what it changed are
  stated.

Audited 2026-12-24 against `main` at `105c6008a`. It is a reading of committed files. No account,
console, invoice or bucket was inspected, so nothing below says what an account holds or costs.

## Summary

| Question | Standing | Tracked in |
|---|---|---|
| Third-party deposit of bundles and corpus | Not yet | #2471 |
| Second copy of the source bytes under different custody | Not yet | #2472 |
| Who can deploy, rotate secrets and pay | Decided: kept privately, not in this repository | #2473 |
| Written hand-over | Partly: procedures are written; the list of holders is not yet | #2473 |
| What a year costs | Decided: kept privately, not in this repository | none needed |
| Static record unaffected if model spend stops | Answered: it is unaffected | none needed |
| Plan when a pinned model is retired | Decided: extractions may be re-run. The producer is now recorded and the rule is written | #2469 |
| Hardest upstream to replace | Not written down until now; a first reading is below | none needed |
| Can someone else onboard a site end to end | The maintainer's to answer | #2474 |
| Licence for the structured data | Decided: CC BY 4.0 for our data, MIT for the code | none needed |

## Archive

### Is there a deposit with a third party that outlives this project?

**Not yet.** No workflow deposits a bundle or the corpus anywhere, and no document names a
deposit. A search of `docs/`, `web/src/`, `.github/` and the root README for a web archive, a
data repository or a persistent identifier finds only the imagery pages, which cite archives as
sources.

What survives today if the site and the object store both went away is what is in git:

- every reviewed extraction (`data/extracted/**`) and reference dataset (`data/reference/**`)
- the catalog, the code, and the exporter that rebuilds every bundle from them
- the **record** of the source bytes: `data/*/*/vault.yaml` holds a sha256 for each file
- the text sidecars for the legacy binary formats

The source documents themselves do not survive. Since #2147 they are not tracked in git. A
digest proves what a file was. It does not bring the file back.

**Risk.** The extractions would stand with no source page behind them. Every `[verified]` tag
on the site means "read from a cited page", and the page would be gone.

### Is there a second copy of the source bytes under different custody?

**Not yet.** `.yidam/config.toml` declares one vault, `[vault.default]`, at
`s3://watermark-documents/vault`. `web/wrangler.toml` binds the `DOCS` bucket that `/api/doc`
serves to the same bucket name, `watermark-documents`. `docs/artifact-vault.md` (decision 4)
records this as deliberate: one bucket, one prefix.

So the vault and the copy the site serves are one bucket in one account. Other copies exist only
by accident of history:

- Local caches filled by `watermark documents pull`, on whichever machines ran it.
- The Git-LFS objects pushed before the corpus moved to the vault. `docs/artifact-vault.md`
  quotes GitHub's documentation that removed LFS objects stay on remote storage until a support
  purge. That document also calls the purge "a one-line request", so this copy lasts only until
  someone asks for the storage back. Whether it has been purged is not recorded.

**Risk.** One account closure, one billing lapse or one mistaken bucket deletion removes every
intended copy at once.

## Succession

### Who can deploy, rotate secrets and pay the bills if the current maintainer cannot?

**Decided: kept privately.** The maintainer chose on 2026-12-24 to keep who holds which account,
and who can pay, out of this public repository. The list is the maintainer's to write and keep.
It has not been confirmed here that it exists yet.

The repository shows what a successor would need, not who has it:

- The history carries two commit identities.
- A deploy needs a Cloudflare API token and account id. Other workflows need an Anthropic key, a
  GitHub App id and private key, a Honeycomb key, a Pulumi token, and Census and EIA API keys.
- #2182 (secret rotation, 2026 Q4) is open.

Whether a second person holds any of these, or can pay for the accounts behind them, is not
something a committed file can say.

### Is there a written hand-over?

**Partly.** The procedures are written:

- `deploy/SECRETS.md` is a rotation runbook with an inventory and a procedure per secret, and
  `deploy/rotate.sh` runs it.
- `.github/workflows/secret-rotation.yml` opens a dated checklist issue each quarter, so the
  cadence does not depend on anyone remembering.
- The infrastructure is declared in code (`deploy/`, Pulumi).

What is not written is who holds the accounts: the hosting account, the domain and its
registrar, the object store, the model provider, the payment method. No document names a second
holder or says where that list is kept. A public repository may be the wrong place for the list
itself. It is the right place for one line saying the list exists and who to ask.

That line is not written yet, because the list is not confirmed to exist. Until it is, the
honest standing is **not yet**, and the risk is that the project stops with one person.

## Cost and funding

### What does a year cost?

**Decided: kept privately.** The maintainer chose on 2026-12-24 not to publish a yearly cost
here. No committed file states an invoice total for hosting, storage or model spend. `/about/sustainability` publishes the project's compute footprint, and where no
billing export is wired it shows modeled figures labeled as assumptions.

One figure is checkable. `/api/ask` has a daily cap of 200,000 tokens, input and output combined
(`web/functions/api/_lib/budget.ts`, overridable). That bounds the public endpoint's spend per
day. It says nothing about extraction or the research agent.

### What happens to the interactive surfaces if model spend has to stop?

**Answered: the static record is unaffected.**

- `watermark export` imports no model client. Nothing under `src/watermark/site/` references one.
- The test suite exports bundles with no network at all, and the deploy workflow (`pages.yml`)
  reads no model key.
- `/api/ask` answers 503 when it is not enabled or its key is absent. It fails closed, and the
  page it sits on still renders.

What stops with the spend: `/api/ask`, the research and agent workflows, the ask evaluation, and
any new extraction. Extractions already committed stay as they are.

This was read from the code. It was not tested by turning the key off in production.

## Dependence

### What is the plan when a pinned model is retired?

**Decided: a reviewed extraction may be re-run under a newer model.** The maintainer chose this
on 2026-12-24. It is not final once reviewed. The gap below is what that decision now has to
close, and #2469 carries the work.

The pins are in three places, all overridable without a code change:

- `Settings.model = "claude-opus-4-8"` and `Settings.extract_model = "claude-sonnet-4-6"`
  (`src/watermark/config.py`)
- `DEFAULT_MODEL = "claude-opus-4-8"` in `web/functions/api/ask.ts`, overridden by `ASK_MODEL`
- a price table keyed by model id in `web/functions/api/_lib/budget.ts`

On 2026-12-24 Anthropic's documentation lists both pinned models under "Legacy models". No
retirement date was read for either.

**Checked against the retirement schedule on 2026-12-24.** The "Model status" table on
Anthropic's [model deprecations page](https://platform.claude.com/docs/en/about-claude/model-deprecations)
read, on that date:

| Pinned id | Used for | State | Deprecated | Tentative retirement |
|---|---|---|---|---|
| `claude-sonnet-4-6` | extraction (`extract_model`) | Active | N/A | Not sooner than February 17, 2027 |
| `claude-opus-4-8` | research (`model`), `/api/ask` | Active | N/A | Not sooner than May 28, 2027 |

The table's own word for both is Active, which differs from the first reading above; that
one is left as it was written. Neither is deprecated, so neither has a retirement date, only a
date before which it will not be retired. The same page says a publicly released model gets at least 60 days' notice, and
that a request to a retired model fails with a 404. The dates are for Anthropic's own API. This
is one reading of one page on one day. It is not a watch, and nothing re-reads it on a timer.

When this was first written, two things were not written anywhere. Both are now (#2469):

1. **Whether a reviewed extraction is final.** It is not. A re-run is a new extraction that
   goes through review as its own change, and the diff against the reviewed file is what gets
   reviewed. Hand-authored artifacts (registers, ledgers, filename maps) are not model output
   and are never re-run.
2. **Which model produced an extraction.** The extract stage now writes a `producer` block
   (model id and run date) on every extraction, and refuses to save one without it.

**What is still not known, and stays that way.** The 270 render extractions committed before
the field existed do not say what produced them. They are listed in
`data/producer-unrecorded.yaml` as unrecorded, and no model id has been attached to any of
them: none was written down at the time, and the default configured today is not evidence of
what ran then. Some were never model output at all. The list only shrinks, as files are re-run
or removed.

**What triggers a re-run.** Two things, and nothing else: a retirement date announced for a
model that committed extractions name as their producer, or a measured gain on the reference
target (`data/extracted/aedg/roundabouts.*.opc.yaml`). A newer model existing is not a
trigger. The rule is written where extractors read it, in `src/watermark/pipeline/CLAUDE.md`.

**Risk that remains.** The first trigger can only fire for extractions that record a producer.
For the 270 that do not, a retirement notice cannot say which of them the retired model made.
And nothing yet measures the second trigger: there is no harness that reads the reference
pages under two models and counts the differences.

### Which upstream would be hardest to replace, and is that written down?

**It was not written down.** This is a first reading from the code, and it is an inference.

- **The hosting platform is the hardest.** One Cloudflare account carries the static site, the
  Pages Functions, the rate-limit and budget stores, the bot check on both public forms, the
  document-serving bucket and the vault. Replacing the static site alone is easy, because it is
  plain files. Replacing the Functions and their bindings is real work.
- **The object store is the most portable.** The vault speaks the S3 protocol and is keyed by
  content address, so moving it is a copy and one changed URL. It is also the least replaceable
  in another sense: it is the only intended copy of the source bytes (see Archive).
- **The `yidam` binary is replaceable in principle, and pinned.** The projection is this
  repository's own Python. Only the four corpus reports come from the binary, built from a
  pinned commit of one upstream repository. If that repository went away, the reports and the
  CI gate that runs them would stop. The published site would not.
- **The model provider** is covered above.

## Contribution

### Can someone other than the maintainer onboard a site end to end? Has anyone?

**The maintainer's to answer.** `docs/onboarding.md` is the runbook and `watermark onboard`
automates the portable steps. The history shows two commit identities, which does not say
whether a second person has ever run it.

Two steps need something a newcomer would not have: the Census and EIA API keys for the floor
connectors, and write credentials for the vault to record a new source document.

### What licence covers the structured data, as distinct from the code and the source documents?

**Decided: CC BY 4.0 for our structured data and site content, MIT for the code.** The
maintainer chose both on 2026-12-24. Before that, what was published contradicted the
repository. This is what the audit found:

| Where | What it says |
|---|---|
| `/about/contributing` | "The platform is open source." and "Public · MIT license" |
| `pyproject.toml` | `license = { text = "Proprietary" }` |
| The repository | no `LICENSE` file; GitHub detects no licence |
| `data/catalog/bundle/bundle-records.yaml` | "Site content — CC BY 4.0 over public-record sources (see web/README.md)" |
| `web/README.md` | no mention of CC BY or any licence |
| The published site | no licence statement for the data |

So:

- **Code.** The site tells readers the code is MIT-licensed. The repository carries no licence
  text, and its package metadata says the opposite.
- **Structured data.** One catalog entry names CC BY 4.0 and points at a file that does not say
  so. A reader of the site is told nothing.
- **Source documents.** These are the clearest. Each catalog entry carries the source's own
  terms: Ohio public record under R.C. 149.43, U.S. Government work, or local government open
  data.

**Risk.** Someone who wants to reuse the record, or archive it for us, cannot tell what they
are allowed to do. That blocks the third-party deposit the Archive section asks for, because a
repository that mints a persistent identifier asks for a licence first.

**What the decision changed.**

- `LICENSE` at the repository root is the MIT licence, and `pyproject.toml` now says MIT. The
  copyright holder named is the author `pyproject.toml` already named. The maintainer should
  confirm that is the right holder.
- `LICENSE-DATA.md` states CC BY 4.0 for the extractions, the published feeds, the catalog
  and the site's own prose, and lists what neither licence covers.
- `web/README.md` now says what the catalog entry points to it for.
- `/about/keeping` tells a reader the same in plain words.

Source documents and reference datasets keep their source's terms. Nothing here relicenses
them.

## What a reader is entitled to

The issue asks that three answers be published under `/about`: archive, licence, and who
maintains this. `/about/keeping` now carries all three, with the unfinished parts said plainly:

- **Archive.** The record is in one public repository and the source documents in one storage
  account, with no outside deposit and no second copy arranged.
- **Licence.** CC BY 4.0 for our work, MIT for the code, and the source's own terms for source
  documents.
- **Who maintains this.** The record team, independent of any party, with two ways to reach it.
  The page names no person, which matches `/about-me` and the decision to keep holders private.

## Still open

Each gap has an issue. #2422 closed on 2026-12-24 with the questions answered, not with the
gaps closed.

| Gap | Issue |
|---|---|
| Deposit the published bundles and the corpus with a third party that outlives the project | #2471 |
| Keep a second copy of the source bytes under different custody | #2472 |
| Write the private hand-over list, then add one line here saying it exists and who to ask | #2473 |
| Have someone other than the maintainer onboard a site from `docs/onboarding.md` | #2474 |
| Find out whether the Git-LFS objects pushed before the vault are still held, before any purge | #2475 |

Update this document when one closes: change the question's standing above and say what
changed. A closed issue with a stale answer here is the drift this document exists to prevent.
