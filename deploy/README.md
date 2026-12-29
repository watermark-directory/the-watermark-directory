# `deploy/` — site deployment infrastructure (Pulumi)

A dedicated Pulumi stack for the BOSC site's deployment resources — kept separate from the
GitHub repo-config stack ([`.github/config`](../.github/config)) because they have
different providers and credentials, lifecycles, and blast radius. Change the config by
editing [`index.ts`](index.ts) and running `pulumi up` (locally or via the
[`deploy-infra` workflow](../.github/workflows/deploy-infra.yml)).

Production uses Cloudflare for Pages, KV, R2, D1 and Turnstile and AWS for Route 53,
Cognito and state storage. See [D1 operations and recovery](D1.md) before a production
preview or release. Production Pages configuration is currently preserved.
Read [production ownership](SECRETS.md#production-ownership) before rotating credentials.

## Release simulation data

Follow the [simulation publication runbook](../docs/simulation-storage.md) from the
repository root. For a new dataset, stage and verify the files in development,
promote the reviewed manifest on `main`, then deploy Pages and verify the live
downloads. Publishing new results requires no `pulumi up`.

| Pulumi name in `prod` | Private R2 bucket | Use |
| --- | --- | --- |
| `simulations` | `watermark-simulations` | Production `SIMULATIONS` binding, protected against deletion |
| `simulations-dev` | `watermark-simulations-dev` | Staging and Wrangler preview, ordinary lifecycle |

Both buckets already exist in state. If a preview proposes creating or replacing
either, stop and check the backend and project before proceeding.

## What it manages

### Submissions (#74 / epic #240)

- **`cloudflare.WorkersKvNamespace` — `RATE_LIMIT`** — per-IP rate limiter store (Phase 5).
  Bind its id in `web/wrangler.toml`; until then, rate limiting is off (fail-open).
- **`cloudflare.TurnstileWidget`** — guards the public form. Exports the public site key
  and the (sensitive) secret key. Serves on the custom domain + pages.dev preview.
- **`cloudflare.R2Bucket` — `SUBMISSION_ATTACHMENTS`** (#243) — pre-upload target for
  submission file attachments. Missing → `/api/attach` returns 503.
  Separate from `DOCS` to keep the evidence chain isolated.
- **`cloudflare.WorkersKvNamespace` — `SUBMISSION_CONTACT`** (#242) — private submitter
  contact store, keyed `contact:<issue-number>`, TTL-bounded. Optional: if not bound
  the contact field is accepted but not retained.

### Auth — Cognito identity (#919 / #924)

Gated on the `authEnabled` config flag (defaults false). Set it once to provision; do
not flip it back — removing the pool destroys all users and sessions.

- **`aws.cognito.UserPool`** — email-based pool with the `admin_sites` custom attribute
  (per-site curator scope) and email-verification enforced.
- **`aws.cognito.UserPoolDomain`** — Hosted UI domain
  (`<cognitoDomainPrefix>.auth.<cognitoRegion>.amazoncognito.com`). Upgrade to a custom
  domain in the console after creation (requires an ACM cert in us-east-1).
- **`aws.cognito.UserPoolClient`** — public client (no secret), PKCE Authorization Code
  grant only. Callback URLs include the live site domain (when `siteDomain` is set) and
  `http://localhost:4321` for local dev.
- **`aws.cognito.UserPoolGroup` × 3** — `standard`, `site-admin`, `admin` privilege tiers.

Always created (cheap; activation gate is wiring in `wrangler.toml`):

- **`cloudflare.WorkersKvNamespace` — `JWKS_CACHE`** — Cognito public-key cache (1-hour
  TTL), avoiding a cold JWKS fetch on every JWT verification.
  (Per-user profile + notification prefs used to live in an `AUTH_PREFS` KV namespace here;
  it moved to Lakebase in #1171 and was retired in #1206 once `lambda/notify` stopped reading it.)

### User-authored Stories — Hyperdrive → Lakebase (#1090 / #1138)

Gated on the `stories` toggle in [`features.yaml`](features.yaml) (defaults false).

- **`cloudflare.HyperdriveConfig` — `STORIES_HYPERDRIVE`** — a pooled Postgres path from the
  Workers runtime to Databricks **Lakebase** (the `/api/stories` Functions can't open a raw
  Postgres socket; they go through Hyperdrive via postgres.js). Its origin is parsed from the
  **secret** `storiesLakebaseUrl` connection string. Retained when a URL is configured and auth, stories or contacts are enabled;
  a `stories=true` with no `storiesLakebaseUrl` set fails `pulumi up` (a config guard).

  Set the secret out of band (Databricks issues a **short-lived OAuth token** as the Postgres
  password, so the whole URL is sensitive — never commit it):

  ```bash
  pulumi config set --secret watermark-deploy:storiesLakebaseUrl \
    postgres://<user>:<oauth-token>@<host>:5432/<database>
  ```

  Then export the id into wrangler: `pulumi stack output storiesHyperdriveId` → the
  `[[hyperdrive]]` `id` in `web/wrangler.toml`. **Token refresh:** Hyperdrive caches the origin
  credentials, so a rotated OAuth token needs a fresh `pulumi up` to re-push it — prefer a
  Databricks service principal with a longer-lived credential, or a scheduled re-apply
  ([SECRETS.md](SECRETS.md#storieslakebaseurl--the-token-that-expires-on-its-own)).

  The toggle also writes `STORIES_ENABLED` (the Functions kill switch) and
  `PUBLIC_STORIES_ENABLED` (the Astro build-time UI gate) to the Pages project, mirroring `rum`.

### Custom domain exchange (when `siteDomain` is set)

- **`cloudflare.PagesDomain`** — attaches `siteDomain` to the `the-watermark-directory` Pages project (the
  Cloudflare side: "expect this hostname, issue a cert once DNS validates").
- **`aws.route53.Record`** — a CNAME `siteDomain` → `the-watermark-directory.pages.dev` (the AWS side).
  Decided shape ([#240](https://github.com/watermark-directory/the-watermark-directory/issues/240)): a **subdomain**,
  because a bare apex can't point cross-provider at pages.dev (a CNAME is illegal at the
  apex, and a Route53 ALIAS only targets AWS resources). For an apex you'd move DNS to
  Cloudflare or add a redirect — neither is wired here.

Pulumi tracks the Pages project. In production, Cloudflare holds the environment
settings and [the Pages workflow](../.github/workflows/pages.yml) deploys the site
with [Wrangler bindings](../web/wrangler.toml). Run `bash test-rotation.sh` from
`deploy/` to check the ownership rules offline.

> **CAA note:** if the Route53 zone carries `CAA` records, they must permit Cloudflare's
> CA (currently Google Trust Services / Let's Encrypt) or the edge cert won't issue.

## Outputs → where they go

`pulumi up` exports the values the rest of the seam wires in:

### Simulation storage

| Output | Wrangler setting for `SIMULATIONS` |
| --- | --- |
| `simulationsBucketName` | `bucket_name` |
| `simulationsDevBucketName` | `preview_bucket_name` |

### Submissions

| Output | Wire it into |
| --- | --- |
| `rateLimitKvNamespaceId` | `web/wrangler.toml` → `[[kv_namespaces]]` `id` (RATE_LIMIT) |
| `turnstileSiteKey` | the `PUBLIC_TURNSTILE_SITE_KEY` **build** repo variable (public) |
| `turnstileSecretKey` | Encrypted widget output. May be stale after external rotation. Do not use it for recovery. |
| `submissionAttachmentsBucketName` | `web/wrangler.toml` → `[[r2_buckets]]` `bucket_name` (SUBMISSION_ATTACHMENTS) |
| `submissionAttachmentsBucketDevName` | `web/wrangler.toml` → `[[r2_buckets]]` `preview_bucket_name` (SUBMISSION_ATTACHMENTS) |
| `submissionContactKvNamespaceId` | `web/wrangler.toml` → `[[kv_namespaces]]` `id` (SUBMISSION_CONTACT) |
| `siteUrl` | the `PAGES_SITE_URL` repo variable for the build |
| `siteDomainStatus` | watch for `active` — Cloudflare validated the domain + issued the cert |
| `route53RecordFqdn` | sanity-check the managed DNS record |

### Auth

| Output | Wire it into |
| --- | --- |
| `cognitoUserPoolId` | `web/wrangler.toml` `[vars]` `COGNITO_USER_POOL_ID` |
| `cognitoClientId` | `web/wrangler.toml` `[vars]` `COGNITO_CLIENT_ID` **and** `PUBLIC_COGNITO_CLIENT_ID` build var |
| `cognitoDomain` | `web/wrangler.toml` `[vars]` `COGNITO_DOMAIN` **and** `PUBLIC_COGNITO_DOMAIN` build var |
| `cognitoRegionOut` | `web/wrangler.toml` `[vars]` `COGNITO_REGION` |
| `jwksCacheKvNamespaceId` | `web/wrangler.toml` → `[[kv_namespaces]]` `id` (JWKS_CACHE) |

### Stories

| Output | Wire it into |
| --- | --- |
| `storiesHyperdriveId` | `web/wrangler.toml` → `[[hyperdrive]]` `id` (STORIES_HYPERDRIVE); `not-configured` until `stories=true` |

## Stack config (`Pulumi.prod.yaml`, public settings and encrypted secrets)

| Key | Default | Meaning |
| --- | --- | --- |
| `cloudflareAccountId` | *(required, unset)* | Cloudflare account that owns the resources |
| `pagesProject` | `the-watermark-directory` | the wrangler-deployed Pages project a custom domain attaches to |
| `siteDomain` | *(unset)* | the live subdomain, e.g. `watermark.example.org` — **late-bound** |
| `route53ZoneId` | *(unset)* | the Route53 hosted-zone id that owns `siteDomain` |
| `siteDomains` | `["the-watermark-directory.pages.dev"]` | preview hostnames for Turnstile (custom domain folded in automatically) |
| `enableAppD1` | `false` | Track the protected private account database |
| `enablePassagesD1` | `false` | Track the protected passage database independently of search rollout |
| `preservePagesConfig` | `false` | Protect the Pages project and Turnstile widget and block writes while Pages holds the live secrets |
| `githubRepository` | unset | Repository owner and name for Pages routing |
| `authEnabled` | `false` | set `true` to provision Cognito resources — **destructive to remove** |
| `cognitoDomainPrefix` | `watermark-auth` | Hosted UI subdomain prefix (→ `<prefix>.auth.<region>.amazoncognito.com`) |
| `cognitoRegion` | `us-east-1` | AWS region for the User Pool (must match the AWS provider region) |

Until `siteDomain` is set the stack manages KV + R2 + Turnstile only and the site stays on
`watermark.pages.dev`. Until `authEnabled` is set the Cognito pool is not created (the
JWKS_CACHE KV namespace is always created — it's cheap and needed before the auth wiring can
be tested; production account preferences use D1).

Use the Pulumi project name `watermark-deploy:` for config keys. Pulumi accepts
unknown namespaces silently. See [production state and drift checks](#production-state-and-drift-checks)
for the backend, AWS session and read-only Cloudflare scopes.

## Secrets & rotation

Provisioning a secret the first time is a `pulumi config set --secret` + `pulumi up`
([`Pulumi.prod.yaml`](Pulumi.prod.yaml) lists the keys). **Replacing** one that is already live is
not — the ordering, the overlap window, and the blast radius differ per secret, and getting them
wrong is what produces a user-facing `500 {"error":"endpoint is misconfigured"}`.

- **[`SECRETS.md`](SECRETS.md)** — the rotation runbook: the inventory, the three secret classes,
  the safe ordering, per-secret procedures (Turnstile's two-hour grace window, the Lakebase token
  treadmill), the cadence, and the verification tiers.
- **[`rotate.sh`](rotate.sh)** — the tool. `./rotate.sh list` · `set <configKey>` ·
  `turnstile` · `verify [--deep]`. Also reachable as `mise run deploy:secrets` /
  `deploy:rotate` / `deploy:verify`.
- **[`secret-rotation.yml`](../.github/workflows/secret-rotation.yml)** — the cadence: opens a
  dated checklist issue quarterly, which is the record that a rotation happened.

`./rotate.sh verify` needs no credentials for its live-endpoint tier, so it is the first thing to
run when `/api/ask` or `/api/submit` starts 500ing.

## Production state and drift checks

The `watermark-deploy` project uses stack `prod` at the **root of the production
S3 state bucket** in `us-east-2`. Its checkpoint key is
`.pulumi/stacks/watermark-deploy/prod.json`. Appending `/bosc-deploy` selects a
different backend where the production stack is absent. An empty stack list is
a reason to check the AWS identity and URL. Never initialize a replacement stack.

Start in a clean checkout of the release revision. From the repository root,
use Bash, AWS CLI, Pulumi, Node.js and jq. Select the project's AWS SSO profile.
The example discovers the bucket when the profile allows `ListBuckets`. Otherwise
set `PULUMI_BACKEND_URL` to the verified `s3://<state-bucket>` directly.

```bash
cd deploy
npm ci
export AWS_PROFILE="<production-sso-profile>"
export AWS_REGION=us-east-2 AWS_DEFAULT_REGION=us-east-2
aws sts get-caller-identity
```

Confirm the AWS account before continuing. The following discovery command requires exactly
one matching bucket and an existing production checkpoint. If using a verified
backend URL without `ListBuckets`, set `bucket` to its bucket name and start
at the `head-object` check.

```bash
bucket=$(aws s3api list-buckets --output json | jq -er '
  [.Buckets[].Name | select(startswith("the-watermark-directory-global-pulumi-state-"))]
  | if length == 1 then .[0] else error("Check production state bucket") end
') || exit 1
export PULUMI_BACKEND_URL="s3://$bucket"
aws s3api head-object --bucket "$bucket" \
  --key .pulumi/stacks/watermark-deploy/prod.json >/dev/null || exit 1
pulumi stack ls --non-interactive
```

Confirm `prod` is listed. Leave `preservePagesConfig=true`. Production uses its
existing **passphrase** for secret encryption. Obtain it from the operator's
password manager. Create a short-lived Cloudflare account token with **Read**
only for D1, Turnstile Sites, Pages, Workers KV Storage and Workers R2 Storage.
An R2-only token can verify the buckets but leaves the full preview inconclusive.

Run the preview from `deploy/` in the same shell. The subshell keeps the hidden
inputs out of shell history and clears its environment on exit.

```bash
(
  set -e
  IFS= read -rs -p 'Production stack passphrase: ' PULUMI_CONFIG_PASSPHRASE
  echo
  IFS= read -rs -p 'Read-only Cloudflare API token: ' CLOUDFLARE_API_TOKEN
  echo
  [[ -n "$PULUMI_CONFIG_PASSPHRASE" && -n "$CLOUDFLARE_API_TOKEN" ]]
  export PULUMI_CONFIG_PASSPHRASE CLOUDFLARE_API_TOKEN
  pulumi preview --stack prod --non-interactive --refresh=true \
    --expect-no-changes --suppress-outputs
)
```

A clean result requires exit status zero and no proposed changes or provider
errors. Stop on any difference and follow [production ownership](SECRETS.md#production-ownership).
Revoke the temporary preview token after the check, even on failure, and confirm
its removal. Keep the permanent simulation credentials intact.

## Bootstrap a new stack only

Use a separate account or empty state bucket for a new installation. The existing
production environment already has both simulation buckets and an encrypted stack.

```bash
# 0. Once per account: a state bucket + a KMS key for secret encryption.
export NEW_STATE_BUCKET="<new-state-bucket>"
aws s3api create-bucket --bucket "$NEW_STATE_BUCKET" --region us-east-2 \
  --create-bucket-configuration LocationConstraint=us-east-2
KMS_ARN=$(aws kms create-key --description bosc-pulumi-secrets --query KeyMetadata.Arn --output text)

cd deploy
npm ci
pulumi login "s3://$NEW_STATE_BUCKET"
pulumi stack init prod --secrets-provider "awskms://${KMS_ARN}"
pulumi config set watermark-deploy:cloudflareAccountId "<account-id>"
# Supply a creation-scoped CLOUDFLARE_API_TOKEN through the operator secret store.
pulumi preview                                 # KV + Turnstile (no domain yet)
pulumi up
pulumi stack output                            # read the ids/keys to wire in

# Later, once the domain is chosen — the Route53↔Cloudflare exchange:
pulumi config set watermark-deploy:siteDomain   watermark.example.org
pulumi config set watermark-deploy:route53ZoneId Z0123456789ABC
pulumi up                                      # PagesDomain + the Route53 CNAME
pulumi stack output siteDomainStatus           # poll until "active"
```

## CI

[`../.github/workflows/deploy-infra.yml`](../.github/workflows/deploy-infra.yml) runs
`pulumi preview` on PRs that touch this directory (commenting the plan) and `pulumi up`
on `main` when enabled. Keep this workflow disabled for the existing production stack
until its secrets provider and deploy permissions are explicitly configured.
Production uses a passphrase and `us-east-2`. The following CI settings assume
a new KMS-backed stack.

- **`CLOUDFLARE_API_TOKEN`** (secret) — the provider token scoped to the resources
  managed by that stack. Keep it separate from the Pages and simulation credentials.
- **`DEPLOY_AWS_ROLE_ARN`** (variable) — an AWS IAM role assumed via **OIDC** (no static
  keys), with access to the S3 state bucket, the awskms key, and Route53 for the zone.
- **`PULUMI_BACKEND_URL`** (variable) — `s3://<bucket>`.
- **`DEPLOY_AWS_REGION`** (variable, optional) — defaults to `us-east-1`.
- **`DEPLOY_PULUMI_STACK`** (variable) — the S3-backend stack name, just `prod`.

`DEPLOY_PULUMI_STACK` doubles as the on-switch: the job is gated on it, so until it's set
the workflow is **skipped** (not failed) on PRs that touch this directory. Set it with the
AWS role + backend URL + the Cloudflare secret together to activate it.
