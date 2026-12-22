-- Visits where the person then tapped, typed or scrolled (link scanners do not). Same shape as visits.
-- Additive and safe to re-run.
CREATE TABLE IF NOT EXISTS engaged (
  day    TEXT    NOT NULL,
  source TEXT    NOT NULL,
  page   TEXT    NOT NULL,
  n      INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (day, source, page)
);
