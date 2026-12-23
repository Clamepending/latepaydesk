-- A copy or download button used on a tool or the home page. Same shape as visits: no content, no ids.
-- Additive and safe to re-run.
CREATE TABLE IF NOT EXISTS tool_use (
  day    TEXT    NOT NULL,
  source TEXT    NOT NULL,
  page   TEXT    NOT NULL,
  n      INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (day, source, page)
);
