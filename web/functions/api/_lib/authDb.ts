import { type AccountStore, type AppEnv, appStore } from "./appDb";
import { type Hyperdrive, hyperdrivePg } from "./pg";
import type { PgLike } from "./storiesStore";

export interface AuthDbEnv extends AppEnv {
  /** Hyperdrive → Databricks Lakebase (Postgres). Absent → the store is unconfigured (503, fail-closed). */
  AUTH_HYPERDRIVE?: Hyperdrive;
  /** Test-only injection seam: a `PgLike` bound directly (pglite in the harness); wins over Hyperdrive. */
  AUTH_DB?: PgLike;
}

/** The injected `PgLike` (tests) wins; then APP_DB, then legacy Hyperdrive; else null (503). */
export function resolveAuthDb(env: AuthDbEnv): AccountStore | null {
  if (env.AUTH_DB) return env.AUTH_DB;
  if (env.APP_DB) return appStore(env.APP_DB);
  if (env.AUTH_HYPERDRIVE) return hyperdrivePg(env.AUTH_HYPERDRIVE.connectionString);
  return null;
}
