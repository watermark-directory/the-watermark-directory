# Publishing simulation data

The annual AERMOD window series, placement comparisons and plume replay frames
live in R2. Git pins the compressed bytes by SHA-256 in the run indexes and in
`data/scenarios/simulation-manifests/<site>.json`. Each release record also
pins the exact index, encoding, byte count and relative path. The path identifies
the pollutant and layout. The run beside it records the engine, deck, weather,
quality flags and result hashes. Plume indexes pin their four parent indexes.

Astro publishes the existing site-specific dispersion feed with these digests.
The browser retrieves a selected object from `/api/simulations/<sha256>`.
The Function reads only `v1/objects/sha256/<first-two>/<sha256>.bin` in the
dedicated bucket, checks the digest metadata and caches successful responses
for a year. Serve the deflated bytes as octet-stream with no HTTP content
encoding. The client verifies the compressed checksum before decoding.
A download failure leaves the static screening results and methodology available.

The schedule grids still feed the static tables and dispersion JSON. Until the
feed is split, the offline exporter reads lossless `.plt.xz` inputs when local
raw schedule plots are absent. It verifies the original SHA-256 and runs the
same scientific checks in either case. Never add the raw schedule plots or
deflated simulation payloads to Git.

## First release

1. Apply the existing `deploy/` Pulumi stack to create `watermark-simulations`
   and `watermark-simulations-dev`. The production bucket is protected against
   accidental replacement. Wrangler binds these as `SIMULATIONS`. Keep the
   buckets private. Only put publishable outputs in either bucket.
2. Configure the GitHub `simulations` environment with `CLOUDFLARE_ACCOUNT_ID`,
   `SIMULATIONS_READ_ACCESS_KEY_ID` and `SIMULATIONS_READ_SECRET_ACCESS_KEY`
   for reading both simulation buckets, plus `SIMULATIONS_WRITE_ACCESS_KEY_ID`
   and `SIMULATIONS_WRITE_SECRET_ACCESS_KEY` for production publication.
   Restrict publication to reviewed refs. Give `cloudflare-pages` the read pair
   scoped to production and its existing account ID. The Pages deployment token
   needs no object write permission.
3. From a machine with complete model outputs, stage them as described below.
   Review and merge the manifests and code before running the manual publication
   workflow. Pages deployment is a separate manual operation.
4. Run **Publish simulation objects** with promotion enabled. It hydrates from
   development, checks every digest, runs the model comparisons, uploads missing
   objects and reads the production bytes back. With promotion disabled it
   audits production without writing.
5. Deploy Pages. The workflow compares the built references with Git, checks
   every remote object's size and checksum metadata before uploading Pages,
   then fetches and decodes a sample of each encoding from the public endpoint.

## Updating the dataset

Use the pinned engine and inputs described in [AERMOD](AERMOD.md).
Set `WATERMARK_SITE` for generation. With local outputs present, run the
following at the repository root. The commands default to all recorded sites
and accept `--site <slug>` for a single release.

```sh
uv run python -m watermark.simulations record
uv run python -m watermark.simulations check
uv run pytest tests/test_air_{windows,placement,schedules}.py tests/test_simulations.py
WATERMARK_SIMULATIONS_BUCKET=watermark-simulations-dev uv run python -m watermark.simulations publish
```

Use a development-only R2 write key for staging. Supply
`WATERMARK_SIMULATIONS_ACCOUNT_ID`, `WATERMARK_SIMULATIONS_ACCESS_KEY_ID`
and `WATERMARK_SIMULATIONS_SECRET_ACCESS_KEY` through the local secret store.
An optional `WATERMARK_SIMULATIONS_ENDPOINT` selects a local S3-compatible
server. The bucket defaults to production. Review the indexes, run manifests,
decks, quality reports and packed schedule inputs together. Keep older objects
for rollback. An existing object with incorrect bytes or metadata stops the
release. Investigate the divergence before retrying.

## Local development and recovery

The normal offline build and PR checks need no R2 credentials. Astro dev proxies
simulation requests to the published origin. Set `WATERMARK_SIMULATIONS_ORIGIN`
to use a local Pages server. For offline interactive work, use read credentials
to run `uv run python -m watermark.simulations hydrate` once. Hydration refuses
to overwrite divergent files. The full local stack seeds Wrangler from those
verified files before starting. To seed just simulations, run
`node scripts/seed-simulations.mjs` from `web/` before starting Wrangler.

Run `node web/scripts/check-simulations.mjs http://127.0.0.1:8788 --all` to
verify every local download. Run `uv run python -m watermark.simulations audit`
to rehash remote objects. Roll back to an earlier Pages release to restore
its pinned references. Never substitute another simulation for missing data.
