# Licence for the data and the site's content

This repository holds three kinds of thing, and one licence does not fit all three.

| What | Where | Terms |
|---|---|---|
| The code | everything not listed below | MIT. See [`LICENSE`](LICENSE). |
| Our structured data and site content | `data/extracted/**`, the published bundle feeds, the catalog, the site's own prose | Creative Commons Attribution 4.0 International (CC BY 4.0) |
| Other people's material | source documents, reference datasets, imported and third-party files | the source's own terms, named below |

## Our structured data and site content: CC BY 4.0

The extractions under `data/extracted/**`, the feeds `watermark export` publishes, the data
catalog and the site's own prose are licensed under
[Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/).
The full legal text is at <https://creativecommons.org/licenses/by/4.0/legalcode>.

You may copy, share and adapt this material for any purpose, including commercially, as long as
you give credit.

**How to give credit.** Name "Watermark Directory", link to the page or file you used, and say
if you changed it. An evidence tag is part of the figure it sits on: if you reuse a figure
tagged `[inference]` or `[open]`, keep the tag or say plainly that it is not a verified reading.

## What neither licence covers

We do not own these, and nothing here changes their terms:

- **Source documents.** The public records under `data/documents/**` are held in the artifact
  vault, not in git. Each keeps the terms it was published under: Ohio public record under
  R.C. 149.43, U.S. Government work, or a local government's open-data terms. Each catalog entry
  under `data/catalog/**` names its source's terms in its `license:` field.
- **Reference datasets.** `data/reference/**` holds data pulled from outside sources (EPA, USGS,
  NOAA, BLS, Census and others). The data keeps its source's terms, named in the same catalog
  field and in each folder's `README.md`.
- **Captured third-party pages.** Web evidence captured into the corpus belongs to whoever
  published it. It is kept as evidence.
- **Imported and vendored files.** `docs/reference/periplus/` is a frozen import, and
  third-party fonts and libraries carry their own licences.

If a file's terms are unclear, treat it as not licensed by us and ask through the site's
submission form or a
[repository issue](https://github.com/watermark-directory/the-watermark-directory/issues).
