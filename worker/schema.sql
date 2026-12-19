-- Late Pay Desk waitlist (Cloudflare D1). Apply with:
--   npx wrangler d1 execute latepaydesk-waitlist --remote --file=schema.sql
-- Safe to re-run: every statement is IF NOT EXISTS.

-- One row per email. No IP address is stored here.
CREATE TABLE IF NOT EXISTS signups (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  email      TEXT NOT NULL UNIQUE,         -- trimmed, lowercased
  invoicing  TEXT,                         -- optional "how do you invoice today"
  source     TEXT,                         -- page the signup came from
  created_at TEXT NOT NULL                 -- ISO 8601 UTC
);
CREATE INDEX IF NOT EXISTS signups_created ON signups (created_at);

-- Per-IP rate limit counters. ip_hash is SHA-256(IP_SALT + ":" + ip), never the raw IP.
CREATE TABLE IF NOT EXISTS rate_limits (
  ip_hash TEXT    NOT NULL,
  route   TEXT    NOT NULL,
  win     INTEGER NOT NULL,                -- window number: floor(epoch_ms / window_ms)
  hits    INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (ip_hash, route, win)
);

-- Opt-in anonymous pings from `latepaydesk share-stats`. No invoice data.
CREATE TABLE IF NOT EXISTS pings (
  id                      INTEGER PRIMARY KEY AUTOINCREMENT,
  install_id              TEXT    NOT NULL,  -- random 32-hex id made by the CLI
  days_since_first_import INTEGER,
  promise_updates         INTEGER NOT NULL,
  last_promise_dates      TEXT    NOT NULL,  -- JSON array of up to 3 YYYY-MM-DD dates
  received_at             TEXT    NOT NULL   -- ISO 8601 UTC
);
CREATE INDEX IF NOT EXISTS pings_install ON pings (install_id, received_at);
