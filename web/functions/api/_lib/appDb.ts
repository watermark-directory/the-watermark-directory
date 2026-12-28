import type { PgLike } from "./storiesStore";

interface Statement {
  bind(...args: unknown[]): Statement;
  all(): Promise<{ results: unknown[] }>;
}

export interface AppDatabase {
  prepare(sql: string): Statement;
  batch(statements: Statement[]): Promise<{ results: unknown[] }[]>;
}

export interface AppEnv {
  APP_DB?: AppDatabase;
}

export type AccountStore = PgLike | (Pick<PgLike, "query"> & { d1: AppDatabase });

export type Write = [sql: string, params: unknown[]];

// Only store-owned SQL enters here. Preserve repeated and multi-digit parameter positions.
function prepare(db: AppDatabase, [sql, params]: Write) {
  const statement = db.prepare(sql.replace(/\$(\d+)/g, "?$1"));
  return params.length ? statement.bind(...params) : statement;
}

export function appStore(d1: AppDatabase): AccountStore {
  return {
    d1,
    async query<T>(sql: string, params: unknown[] = []) {
      return (await prepare(d1, [sql, params]).all()).results as T[];
    },
  };
}

// All statements are known before dispatch. Never emulate begin() with independent D1 calls.
export async function writeBatch(db: AccountStore, writes: Write[]): Promise<unknown[]> {
  if ("d1" in db) {
    const d1 = db.d1;
    const results = await d1.batch(writes.map((write) => prepare(d1, write)));
    return results[0].results;
  }
  return db.begin(async (tx) => {
    const first = await tx.query(...writes[0]);
    for (const write of writes.slice(1)) await tx.query(...write);
    return first;
  });
}
