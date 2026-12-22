-- Anonymous arrivals from outside the site, as daily totals. No ids, no IP, no full referrer.
-- Additive and safe to re-run.
CREATE TABLE IF NOT EXISTS visits (
  day    TEXT    NOT NULL,                 -- YYYY-MM-DD (UTC)
  source TEXT    NOT NULL,                 -- a ?ref= tag, or direct, youtube, search, ai, other
  page   TEXT    NOT NULL,                 -- landing path, no query string
  n      INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (day, source, page)
);
