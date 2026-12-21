-- Waitlist answers and the Pro price test (added 2026-12-21).
-- Apply to production with:
--   npx wrangler d1 execute latepaydesk-waitlist --remote --file=migrations/0002_answers_and_events.sql
-- Additive and safe to re-run: existing signups rows are untouched, and every
-- statement is IF NOT EXISTS. schema.sql contains the same tables for fresh setups.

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
