# STYLE-FRONT-DOOR — the register for the site's shallow entrypoints

This document fixes the writing register for the **front door**: the first screen a visitor
reads when they arrive from outside, before they have been handed any of the platform's
vocabulary. It is the third of three registers; the
[register map](README.md#writing-registers) says which surface takes which.

## Why a separate register

The documentary register (`design/readme.md`, the
[investigative-writing-and-editorial](../../.claude/skills/investigative-writing-and-editorial/SKILL.md)
skill) is written for a reader who already knows what a record, a lead and a build-out are.
[STE](STYLE-STE.md) is written for a reader making a decision from the impact study. Neither
is written for the person who arrived from a search result or a shared link and has ten
seconds to decide whether this site is for them.

That person usually came because something is being built near them. They do not yet know
the words *corpus*, *provenance*, *hyperscale*, *basin*, or *reference build*, and a front
door that leads with them reads as a door for someone else. The front door's job is to
**orient**: say what is happening, why it matters to the reader, and what they can do here.
Then it hands them one click deeper, to a register built to carry the evidence.

## The rule that keeps it honest

**Front-door copy orients. It does not assert.**

A front-door surface carries no evidence tags because it makes no claim that would need one.
The only figures it states are counts computed from data at build time (`{totalSites}`,
`{net.documents}`, `{study.gap}`) — never a typed-in number, never an estimate. Anything a
reader would need a source for lives one click in, where the documentary register or STE
carries it with its tag and its citation.

This is how the register stays subordinate to
[evidentiary-discipline](../../.claude/skills/evidentiary-discipline/SKILL.md) without
having to re-argue it: a sentence that makes no finding cannot overstate one. If a draft
needs a tag, it is not front-door copy. Move it deeper, or cut it.

## The rules

| # | Rule | Instead of | Write |
|---|---|---|---|
| 1 | Write it the way you would say it to a neighbor at a township meeting. Contractions are fine. | "Watermark assembles the public record" | "We collect the public records" |
| 2 | No platform jargon without a plain word beside it. See the word list below. | "Ask the corpus" in body copy | "Ask a question about the records" |
| 3 | Answer three questions in order: what is happening, why it matters to you, what you can do here. | a lead that opens on method | the situation first, the method last |
| 4 | Sentences of 20 words or fewer. Aim for an 8th-grade reading level. Guidance, not a gate. | one sentence with three em-dash asides | three short sentences |
| 5 | Name the reader's action in the link text. | "Enter the site →" | "Start with Lima →" |
| 6 | One idea per paragraph, and no more than three short paragraphs before a link. | a full paragraph of method | the method one click in |
| 7 | Say "we" for the maintainers and "you" for the reader, as the design voice already does. | "the record team assembles" | "we gather" |

### Words to leave one click in

These are the platform's own words. They are right deeper in, and wrong on the front door,
where they make a newcomer feel they walked into the wrong room.

| Leave one click in | Say on the front door |
|---|---|
| corpus | the records, the documents |
| provenance, provenance-first | where every fact comes from |
| hyperscale | very large data centers |
| build-out | the wave of data centers being built |
| basin, watershed point | (say the place: the town, the river) |
| reference build | the most complete site, our most complete example |
| assembled, reassembled | gathered, put together |
| readiness tier, domain | (do not mention) |
| lens | way to look at it, topic |
| artifact | (say what it is: the study, the report) |

Two words stay, with a gloss on first use: **record** ("the public record: the deeds,
permits, meeting minutes and filings") and **lead** ("a tip we haven't confirmed yet").
They are the brand's spine, and the documentary register leans on them at every depth.

Navigation labels (`nav.ts`, `trail.ts`) are **not** in scope. They were renamed for
newcomers in #2358, and a page `<h1>` that matches its nav label keeps that label. Body copy
around it glosses the term instead.

## Do not

Everything the other two registers forbid still applies here. Plain does not mean punchy.

- **No household-object analogy.** "About as much water as a small town" is a figure. It
  needs a computation and a tag, which the front door does not carry.
- **No "could" / "might" causal chain.** "This could raise your water bill" is a claim with
  no source. Say what the record holds and where to read it.
- **No hype or sales words.** `design/readme.md` bans *dashboard, insights, AI-powered,
  users, seamless, leverage*. That list stands.
- **No verdicts, in either direction.** The front door never says a project is harmful,
  secret, or safe. It says the records are public and shows you where.
- **No editorial headline rewrites.** A site home's hero (Lima's "A 335-acre data center,
  on land bought by a shell company.") is that site's documentary headline. It makes claims, so
  each one matches a study chapter and carries that chapter's tag and citation (#2511). Front-door rules cover the orienting copy
  around it — the Start-here path, the partial-build notes, the meta descriptions.

## Where the register applies

| Surface | File |
|---|---|
| the homepage hero, section intros, and Start-here doors | `web/src/pages/index.astro` |
| the network hub hero | `web/src/pages/network/index.astro` |
| the topics index, where the homepage's main button lands, and each topic's network page | `web/src/pages/lens/index.astro`, `web/src/pages/lens/[id].astro` |
| the topic descriptions shared by those pages and a site's own topic pages | `LENSES` and `LENS_METRICS` in `@watermark/core` |
| the page for a place that isn't open yet | `web/src/pages/network/[site].astro` |
| a site home's Start-here path and researcher row | `web/src/pages/network/[site]/index.astro` |
| a thinner site's home: its fallback lead, early-build note, study door, ask card | `web/src/components/PartialSiteHome.astro` |
| the opening of About | `web/src/pages/about.mdx` (the paragraphs above the method strip) |
| the leads on Ask and Submit | `web/src/optional/ask.astro`, `web/src/components/SubmitForm.astro` |
| not-found and coming-soon copy | `web/src/pages/404.astro`, `web/src/components/story/StoryComingSoon.astro` |
| every page `description` and the site default | `description=` props, `SITE_DESCRIPTION` in `@watermark/core`'s `site.ts` |

The key-findings block on a site home (`HomeFindings.astro`) is **not** front-door copy, though it
sits between two surfaces that are. It states figures, so each one carries its evidence tag and a
link to the page that publishes it.

Meta descriptions are front door wherever they appear, even on a deep page: they are what a
search result or a link preview shows to someone who has not clicked yet.

## Checking a draft

There is no gate. Read the draft against this list:

1. Would a neighbor who has never seen the site understand every word?
2. Does it say what is happening before it says how we work?
3. Does any sentence make a claim that would need an evidence tag? Move it in, or cut it.
4. Is every number computed from data, not typed in?
5. Does each link say what the reader will do there?
6. Any sentence over 20 words?
