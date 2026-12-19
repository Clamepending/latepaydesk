// A tiny stand-in for Cloudflare D1 backed by Node's built-in SQLite (node:sqlite, Node 22.5+).
// It runs the real schema.sql, so the SQL in the Worker is exercised for real.
// Only the D1 methods the Worker uses are implemented: prepare().bind().first()/all()/run().

import { DatabaseSync } from "node:sqlite";
import { readFileSync } from "node:fs";

export function makeD1(schemaPath) {
  const db = new DatabaseSync(":memory:");
  db.exec(readFileSync(schemaPath, "utf8"));
  const stmt = (sql, args = []) => ({
    bind: (...a) => stmt(sql, a),
    async first() {
      return db.prepare(sql).get(...args) ?? null;
    },
    async all() {
      return { results: db.prepare(sql).all(...args), success: true, meta: {} };
    },
    async run() {
      const r = db.prepare(sql).run(...args);
      return { success: true, meta: { changes: Number(r.changes), last_row_id: Number(r.lastInsertRowid) } };
    },
  });
  return { prepare: (sql) => stmt(sql), _raw: db };
}
