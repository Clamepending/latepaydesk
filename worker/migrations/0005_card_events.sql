-- "Before I start" card: anonymous daily totals for created, opened, answered and checklist.
-- No ids, no IP and nothing from the card itself. Additive and safe to re-run.
CREATE TABLE IF NOT EXISTS card_events (
  day    TEXT    NOT NULL,                 -- YYYY-MM-DD (UTC)
  name   TEXT    NOT NULL,                 -- card_create | card_open | card_answer | card_checklist
  method TEXT    NOT NULL DEFAULT '',      -- copy | mail | native, text | link, or empty
  n      INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (day, name, method)
);
