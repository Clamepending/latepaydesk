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

-- Added 2026-12-21 (also in migrations/0002_answers_and_events.sql for the live database).

-- The five waitlist questions, one row per signup that answered them.
-- Older email-only signups simply have no row here.
CREATE TABLE IF NOT EXISTS answers (
  signup_id  INTEGER PRIMARY KEY REFERENCES signups(id) ON DELETE CASCADE,
  situation  TEXT NOT NULL,                -- Q1 code, e.g. solo, agency, bookkeeper
  outcome    TEXT NOT NULL,                -- Q2 code, e.g. paid-faster
  blocker    TEXT NOT NULL,                -- Q3 code, e.g. app-reminders
  budget     TEXT NOT NULL,                -- Q4 code, e.g. 10-25
  notes      TEXT,                         -- Q5 free text, at most 500 characters
  angel      INTEGER NOT NULL DEFAULT 0,   -- 1 if "I am an angel investor, show me the plan"
  tier       TEXT,                         -- solo | pro | agency, if they clicked a Pro tier
  arm        TEXT,                         -- A | B | C, the price arm they were shown
  created_at TEXT NOT NULL                 -- ISO 8601 UTC
);

-- Anonymous price-test events. No email, no IP, no visitor id: a name, the arm,
-- the tier for clicks, and the day.
CREATE TABLE IF NOT EXISTS events (
  id    INTEGER PRIMARY KEY AUTOINCREMENT,
  name  TEXT NOT NULL,                     -- offer_view | tier_click | waitlist_submit
  arm   TEXT NOT NULL,                     -- A | B | C
  tier  TEXT,                              -- solo | pro | agency, or NULL
  day   TEXT NOT NULL                      -- YYYY-MM-DD (UTC)
);
CREATE INDEX IF NOT EXISTS events_name_arm ON events (name, arm, tier);

-- Anonymous arrivals from outside the site, as daily totals. No ids, no IP, no full referrer.
-- Additive and safe to re-run.
CREATE TABLE IF NOT EXISTS visits (
  day    TEXT    NOT NULL,                 -- YYYY-MM-DD (UTC)
  source TEXT    NOT NULL,                 -- a ?ref= tag, or direct, youtube, search, ai, other
  page   TEXT    NOT NULL,                 -- landing path, no query string
  n      INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (day, source, page)
);

-- Visits where the person then tapped, typed or scrolled (link scanners do not). Same shape as visits.
-- Additive and safe to re-run.
CREATE TABLE IF NOT EXISTS engaged (
  day    TEXT    NOT NULL,
  source TEXT    NOT NULL,
  page   TEXT    NOT NULL,
  n      INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (day, source, page)
);

-- "Before I start" card: anonymous daily totals for created, opened, answered and checklist.
-- No ids, no IP and nothing from the card itself. Additive and safe to re-run.
CREATE TABLE IF NOT EXISTS card_events (
  day    TEXT    NOT NULL,                 -- YYYY-MM-DD (UTC)
  name   TEXT    NOT NULL,                 -- card_create | card_open | card_answer | card_checklist
  method TEXT    NOT NULL DEFAULT '',      -- copy | mail | native, text | link, or empty
  n      INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (day, name, method)
);

-- A copy or download button used on a tool or the home page. Same shape as visits: no content, no ids.
-- Additive and safe to re-run.
CREATE TABLE IF NOT EXISTS tool_use (
  day    TEXT    NOT NULL,
  source TEXT    NOT NULL,
  page   TEXT    NOT NULL,
  n      INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (day, source, page)
);
