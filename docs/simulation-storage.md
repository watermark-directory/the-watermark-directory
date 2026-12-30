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

## Release checklist

Run commands from the repository root in Bash with the project toolchain,
GitHub CLI and an authenticated repository session. Use the reviewed revision on
`main` for promotion and deployment. Record each Actions run URL and confirm
its commit and outcome before moving to the next step. Dispatching a workflow
only starts the run. Use `gh run watch <run-id> --exit-status` to wait for success. If `main` advances, check that its manifest and code are
still the reviewed release.

### 1. Check the release and access

Both private buckets are already [managed by Pulumi](../deploy/README.md#release-simulation-data).
Wrangler binds `SIMULATIONS` to `watermark-simulations` in production and
`watermark-simulations-dev` for preview. Routine publication leaves the
infrastructure and existing Pages secrets alone.

| Consumer | Object access | Credential lifetime |
| --- | --- | --- |
| Local staging | Read and write development only | Temporary, revoke after release or aborted attempt |
| GitHub `simulations` verification | Read both buckets | Persistent |
| GitHub `simulations` publication | Read and write production only | Persistent |
| GitHub `cloudflare-pages` preflight | Read production only | Persistent |

Each environment has `CLOUDFLARE_ACCOUNT_ID`. The separate read pairs use
`SIMULATIONS_READ_ACCESS_KEY_ID` and `SIMULATIONS_READ_SECRET_ACCESS_KEY`.
Only `simulations` has `SIMULATIONS_WRITE_ACCESS_KEY_ID` and
`SIMULATIONS_WRITE_SECRET_ACCESS_KEY`. Its deployment policy permits the `main`
branch only. Keep the Pages deployment token separate from all object keys.

For new data, generate outputs with the pinned inputs in [AERMOD](AERMOD.md)
and select the site with `WATERMARK_SITE`. Run `uv run python -m watermark.simulations record`
only when intentionally regenerating release metadata. Review the resulting
indexes, manifests, decks, quality reports and packed schedule inputs together.
For an existing release, leave the reviewed digests intact.

```bash
uv run python -m watermark.simulations check
uv run pytest tests/test_air_{windows,placement,schedules}.py tests/test_simulations.py
```

`check` validates references and any available local payloads. It also works
in a clean checkout, so success alone cannot prove that every binary is present.
Stage from the machine holding the complete outputs. The first Lima release
had 36 distinct objects. Use the current manifests for the expected count.

### 2. Stage and verify development

In Cloudflare R2, create a short-lived **Object Read & Write** account token
restricted to `watermark-simulations-dev` (24 hours for the initial release).
Use its S3 **Access Key ID** and **Secret Access Key** in the hidden prompts.
The script pins the development bucket because the CLI defaults to production.
An empty endpoint selects Cloudflare R2. Keep the one-time credential display open until staging succeeds.

```bash
(
  set -e
  export WATERMARK_SIMULATIONS_BUCKET=watermark-simulations-dev
  export WATERMARK_SIMULATIONS_ENDPOINT=""
  WATERMARK_SIMULATIONS_ACCOUNT_ID=$(uv run python -c '
from pathlib import Path
import yaml
config = yaml.safe_load(Path("deploy/Pulumi.prod.yaml").read_text())["config"]
print(config["watermark-deploy:cloudflareAccountId"])')
  export WATERMARK_SIMULATIONS_ACCOUNT_ID
  IFS= read -rs -p 'Development Access Key ID: ' WATERMARK_SIMULATIONS_ACCESS_KEY_ID
  echo
  IFS= read -rs -p 'Development Secret Access Key: ' WATERMARK_SIMULATIONS_SECRET_ACCESS_KEY
  echo
  [[ -n "$WATERMARK_SIMULATIONS_ACCESS_KEY_ID" && -n "$WATERMARK_SIMULATIONS_SECRET_ACCESS_KEY" ]]
  export WATERMARK_SIMULATIONS_ACCESS_KEY_ID WATERMARK_SIMULATIONS_SECRET_ACCESS_KEY
  uv run python -m watermark.simulations publish
)
```

The publisher uploads missing objects with SHA-256 metadata and downloads
each object to verify its size and digest. Check the reported count for each
site. Stop on conflicting bytes or metadata and investigate the mismatch.
Keep older objects for rollback.

### 3. Promote the reviewed data

Once the release is merged, run [Publish simulation objects](../.github/workflows/simulations.yml).

```bash
gh workflow run simulations.yml --ref main -f publish=true
```

Wait for the run to pass. GitHub downloads and verifies development objects
against the committed indexes, tests the annual peaks, event decks and plume
replays, then publishes missing production objects and verifies the downloaded
production bytes. Confirm the `hydrate` and `publish` counts in the logs.
With `-f publish=false` the workflow instead reads and tests production without
writing. For an unchanged dataset already in production, use that audit and
skip staging and promotion.

### 4. Build and deploy Pages

[Pages](../.github/workflows/pages.yml) is a separate manual workflow. A build-only
run checks the full production artifact, including assets absent from offline CI.

```bash
gh workflow run pages.yml --ref main -f deploy=false
```

Check the artifact report and simulation references before release. The
[budget checks](../web/scripts/deploy-budget.mjs) enforce the site size and file
count budgets, the 25 MiB per-file limit and exclusion of simulation binaries.
A build-only run does not check remote R2 objects. After production verification
and a successful build, start the deployment.

```bash
gh workflow run pages.yml --ref main -f deploy=true -f credentials_only=false
```

The deploy job checks every referenced production object's size and digest metadata
before Wrangler uploads the site. If preflight fails, check the Pages read
pair, binding and publication run. After deployment, the workflow smoke-tests
one download per site and encoding and checks endpoint secrets and discovery
files. Verify the complete release from the matching checkout.

```bash
node web/scripts/check-simulations.mjs https://the.watermark.directory --all
```

Confirm the count, checksums and decoding. Revoke the temporary staging token
in Cloudflare and reload the token list to confirm removal. Leave the three
persistent credentials active. If the release fails, retire the temporary
credential when troubleshooting ends. A fresh development key can resume staging.

## Local development and recovery

For a local S3-compatible test server, set `WATERMARK_SIMULATIONS_ENDPOINT`.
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
