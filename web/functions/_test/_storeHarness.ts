// Exercise the same store contracts against both committed schemas.
// SQLite supplies the SQL engine. This shim only models D1 binding and batch boundaries.
import { readdirSync, readFileSync } from "node:fs";
import { DatabaseSync, type SQLInputValue } from "node:sqlite";
import { describe, onTestFinished } from "vitest";
import { type AppDatabase, appStore } from "@watermark/functions/api/_lib/appDb";
import type { AccountStore } from "@watermark/functions/api/_lib/appDb";
import { fakePg } from "./_routeHarness";

export function localD1(): AppDatabase {
  const db = new DatabaseSync(":memory:", { enableForeignKeyConstraints: true });
  onTestFinished(() => db.close());
  const dir = new URL("../../d1/app/migrations/", import.meta.url);
  for (const file of readdirSync(dir)
    .filter((f) => f.endsWith(".sql"))
    .sort()) {
    db.exec(readFileSync(new URL(file, dir), "utf8"));
  }
  return {
    prepare(sql) {
      const statement = db.prepare(sql);
      let values: Record<string, SQLInputValue> = {};
      return {
        bind(...args) {
          values = Object.fromEntries(args.map((value, i) => [`?${i + 1}`, value as SQLInputValue]));
          return this;
        },
        async all() {
          return { results: statement.all(values) };
        },
      };
    },
    async batch(statements) {
      db.exec("BEGIN");
      try {
        const results = [];
        for (const statement of statements) results.push(await statement.all());
        db.exec("COMMIT");
        return results;
      } catch (error) {
        db.exec("ROLLBACK");
        throw error;
      }
    },
  };
}

export function storeSuite(name: string, tests: (openStore: () => Promise<AccountStore>) => void) {
  describe(`Postgres / ${name}`, () => tests(fakePg));
  describe(`D1 / ${name}`, () => tests(async () => appStore(localD1())));
}
