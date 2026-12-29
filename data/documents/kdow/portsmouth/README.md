# Kentucky Division of Water: plants in Portsmouth's unit

Fact sheets from the Kentucky Department for Environmental Protection, Division of Water, for five
sewage plants that discharge to the Ohio River in HUC-8 05090103. `kdow/` is the Kentucky peer of
`oepa/` and `idem/`, scoped per site (`kdow/<site>/`).

The files are raw source evidence, held in the artifact vault. They keep the names the portal lists;
canonical names, dates and hashes are in [`filename-map.yaml`](filename-map.yaml).

## Source

Kentucky eSearch, Search Documents: <https://dep.gateway.ky.gov/eSearch/SearchDocuments>, by Agency
Interest id. A failed download there returns an HTML page with status 200, so check that a file
starts with `%PDF`.

## Contents

| File | Plant | Agency interest | Sheet date | 7Q10 stated |
| --- | --- | --- | --- | --- |
| `Final Fact Sheet KY0022373.pdf` | Ashland | 308 | 2020-01-19 | 10,000 cfs |
| `Final Fact Sheet KY0048348.pdf` | Greenup County Environmental Commission | 1594 | 2025-04-29 | 10,000 cfs |
| `Final Fact Sheet KY0033553.pdf` | Greenup Joint Sewer Agency | 1615 | 2025-06-21 | 10,000 cfs |
| `Final Fact Sheet KY0022926.pdf` | Worthington | 1614 | 2023-02-06 | 10,000 cfs |
| `Final Fact Sheet KY0026131.pdf` | South Shore | 1610 | 2023-06-16 | 10,600 cfs |

## Gaps

- Not cleared for public download. This collection is in no cleared boundary in
  `data/site/published-documents.yaml`, and no one has decided to publish it.
- The permits, the earlier fact sheets and Ashland's 2025 draft renewal are on the portal and are not
  filed here.
- The unit's other Kentucky permits (Olive Hill, Berrytown and the collection systems) were not looked
  up on this portal.
