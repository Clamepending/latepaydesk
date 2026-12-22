# Deploy to Cloudflare (free tier)

The site and the API run as **one Cloudflare Worker with static assets**, plus one **D1** database.

- `site/` is served as static files. Static asset requests are free and do not count against the Worker request limit.
- Only `/api/*` runs Worker code (`run_worker_first = ["/api/*"]` in `worker/wrangler.toml`).
- Same origin for the page and the API, so the form needs no cross-site CORS at all.

**Why a Worker with assets and not Pages with Functions:** Cloudflare now recommends Workers with static assets for new projects. It is one `wrangler deploy` with one config file, D1 and secrets bind the same way, and the custom domain is a single `routes` entry. Pages Functions would also work, but it splits config between the Pages project and the Functions directory for no gain here.

## Current production state (Dec 19, 2026)

- Live: https://latepaydesk.vibe-research.net (custom domain, bound directly; `vibe-research.net` is a zone on the same account, so no manual DNS record was needed). A `latepaydesk.<account-subdomain>.workers.dev` fallback URL is also enabled (`wrangler deploy` prints it)
- Worker `latepaydesk`, D1 database `latepaydesk-waitlist` (id in `worker/wrangler.toml`), secrets `ADMIN_TOKEN` and `IP_SALT` set. The secret values are not in this repo; whoever deployed holds them.
- Smoke-tested, then all test rows deleted: signups, pings and rate_limits all at 0.

To redeploy after changing the site or Worker, only step 4 is needed. The steps below are the full setup, for a fresh account or a rebuild.

Everything below runs from the `worker/` folder. You need Node 22.5 or newer and a Cloudflare account with access to the `vibe-research.net` zone. `npx wrangler` downloads wrangler on first use; nothing is installed globally. If wrangler fails with a permission error on `/node_modules/.cache`, run `mkdir -p node_modules` inside `worker/` first so its cache stays in the project.

## 1. Log in

```bash
cd worker
npx wrangler login          # or set CLOUDFLARE_API_TOKEN for a token with Workers, D1 and DNS edit
npx wrangler whoami
```

## 2. Create the D1 database and apply the schema

```bash
npx wrangler d1 create latepaydesk-waitlist
```

Copy the `database_id` it prints into `wrangler.toml` (`[[d1_databases]]`, replacing the current id, which belongs to the production database). Then:

```bash
npx wrangler d1 execute latepaydesk-waitlist --remote --file=schema.sql
npx wrangler d1 execute latepaydesk-waitlist --remote --command "SELECT name FROM sqlite_master WHERE type='table'"
```

You should see `signups`, `rate_limits`, `pings`, `answers` and `events`. The schema is safe to re-run.

**Migrations for an existing database.** Changes after the first setup live in `migrations/`, one additive file each, safe to re-run. Apply each one once to production:

```bash
npx wrangler d1 execute latepaydesk-waitlist --remote --file=migrations/0002_answers_and_events.sql
```

`0005` adds `card_events` (anonymous daily totals for the Before I start card).

`0002` (applied Dec 21, 2026) adds `answers` (the five waitlist questions, the angel investor checkbox, and the Pro tier and price arm, one row per signup) and `events` (anonymous `offer_view`, `tier_click` and `waitlist_submit` counts with arm, tier and day). Older signups keep working and simply have no `answers` row.

## 3. Set the secrets

Generate two random values and keep them somewhere private (a password manager). Never commit them.

```bash
openssl rand -hex 32    # use as ADMIN_TOKEN
openssl rand -hex 32    # use as IP_SALT
npx wrangler secret put ADMIN_TOKEN      # paste the first value
npx wrangler secret put IP_SALT          # paste the second value
```

`ADMIN_TOKEN` guards `GET /api/count`. `IP_SALT` makes the stored IP hashes useless outside this database. If the Worker does not exist yet, `secret put` creates it; that is fine.

## 4. Build the site and deploy

```bash
cd .. && python3 landing/build.py && cd worker
npx wrangler deploy
```

The output prints the `*.workers.dev` URL. Check it before attaching the domain:

```bash
curl -sI https://latepaydesk.<your-subdomain>.workers.dev/ | head -1
```

While testing on the workers.dev URL from a browser, add it to `EXTRA_ORIGINS` in `wrangler.toml` (comma separated) and redeploy, or the API refuses the browser's cross-origin POST. Same-origin requests (the page on its own domain) and curl are always allowed.

## 5. Attach latepaydesk.vibe-research.net

`wrangler.toml` already contains:

```toml
routes = [
  { pattern = "latepaydesk.vibe-research.net", custom_domain = true }
]
```

If `vibe-research.net` is a zone on the same Cloudflare account (it is, for the production account), `npx wrangler deploy` creates the DNS record and certificate itself. Nothing else to do. Dashboard equivalent: Workers and Pages, `latepaydesk`, Settings, Domains and Routes, Add, Custom domain.

If you deploy to an account that does NOT hold the zone, remove the `routes` block first (or the deploy fails), then either add the zone to that account, or in the account that holds the zone create a proxied DNS record and route there:

| Type | Name | Target | Proxy |
|---|---|---|---|
| CNAME | `latepaydesk` | `latepaydesk.<your-subdomain>.workers.dev` | Proxied (orange cloud) |

Note that Cloudflare only routes a proxied hostname to a Worker in the same account as the zone, so this CNAME is a fallback for a same-account Worker without custom-domain permissions, not a way to point at a Worker in another account.

Give the certificate a minute or two, then:

```bash
curl -sI https://latepaydesk.vibe-research.net/ | head -1
```

## 6. Smoke test

```bash
SITE=https://latepaydesk.vibe-research.net
ADMIN_TOKEN=...   # the value from step 3

# Pages load
for p in / /templates/ /templates/payment-reminder-email-templates /sitemap.xml /robots.txt; do
  printf "%s " "$p"; curl -s -o /dev/null -w "%{http_code}\n" "$SITE$p"; done

# A signup works (expect {"ok":true,"duplicate":false})
curl -s -X POST "$SITE/api/waitlist" -H 'Content-Type: application/json' \
  -d '{"email":"test+smoke@example.com","invoicing":"spreadsheet","source":"/smoke"}'; echo

# The same email again is deduped (expect "duplicate":true)
curl -s -X POST "$SITE/api/waitlist" -H 'Content-Type: application/json' \
  -d '{"email":"TEST+smoke@example.com"}'; echo

# The honeypot is rejected (expect 400)
curl -s -w " %{http_code}\n" -X POST "$SITE/api/waitlist" -H 'Content-Type: application/json' \
  -d '{"email":"bot@example.com","website":"http://spam.example"}'

# Another origin is refused (expect 403)
curl -s -w " %{http_code}\n" -X POST "$SITE/api/waitlist" -H 'Origin: https://evil.example' \
  -H 'Content-Type: application/json' -d '{"email":"x@example.com"}'

# The admin count needs the token (expect 401, then the JSON)
curl -s -w " %{http_code}\n" "$SITE/api/count"
curl -s "$SITE/api/count" -H "X-Admin-Token: $ADMIN_TOKEN"; echo

# The opt-in ping accepts exactly four fields (expect {"ok":true})
curl -s -X POST "$SITE/api/ping" -H 'Content-Type: application/json' \
  -d '{"install_id":"00000000000000000000000000000000","days_since_first_import":0,"promise_updates":0,"last_promise_dates":[]}'; echo
```

Then delete the smoke-test rows so real counting starts at zero:

```bash
npx wrangler d1 execute latepaydesk-waitlist --remote --command \
  "DELETE FROM answers WHERE signup_id IN (SELECT id FROM signups WHERE email LIKE '%@example.com'); DELETE FROM signups WHERE email LIKE '%@example.com'; DELETE FROM pings WHERE install_id = '00000000000000000000000000000000'; DELETE FROM rate_limits;"
npx wrangler d1 execute latepaydesk-waitlist --remote --command "SELECT COUNT(*) AS n FROM signups"
```

## 7. Read the signup count

```bash
curl -s https://latepaydesk.vibe-research.net/api/count -H "X-Admin-Token: $ADMIN_TOKEN"
```

Returns:

```json
{"ok":true,"total":12,"by_day":[{"day":"2026-12-19","signups":5},{"day":"2026-12-20","signups":7}],
 "pings":{"installs":3,"repeat_promise_after_7_days":1}}
```

`repeat_promise_after_7_days` is the activation gate: installs whose latest opt-in ping shows a promise update logged 7 or more days after their first import.

It also returns `offer`, the Pro price test and the waitlist answers:

- `offer.arms.A|B|C`: `views` (tab sessions that saw the plans), `clicks` (tier button clicks, at most one per tier per session), `submits` (new signups from that arm), and `click_rate` and `submit_rate` per view. Arms: A $5/$12/$29, B $9/$19/$49, C $15/$29/$79 for Solo/Pro/Agency.
- `offer.tier_clicks` and `offer.tier_submits`: per tier (`solo`, `pro`, `agency`), a total and a `by_arm` split.
- `offer.answers`: `total`, `with_notes`, `angel_investor_yes`, the distributions for `situation`, `outcome`, `blocker` and `budget` (every option listed, zeros included), and `budget_by_arm`.

A readable summary, without the token landing in your shell history:

```bash
read -rs ADMIN_TOKEN   # paste the token from your password manager; it is not echoed
curl -s https://latepaydesk.vibe-research.net/api/count -H "X-Admin-Token: $ADMIN_TOKEN" | python3 -m json.tool
```

To read the free-text answers (Q5) and the investor ticks:

```bash
npx wrangler d1 execute latepaydesk-waitlist --remote --json --command \
  "SELECT s.email, a.situation, a.outcome, a.blocker, a.budget, a.notes, a.angel, a.tier, a.arm, a.created_at
   FROM answers a JOIN signups s ON s.id = a.signup_id ORDER BY a.created_at" > answers.json
```

To export the emails (for the one launch email):

```bash
npx wrangler d1 execute latepaydesk-waitlist --remote --json \
  --command "SELECT email, invoicing, source, created_at FROM signups ORDER BY created_at" > signups.json
```

Keep that file private and out of git.

## Rotating secrets, logs, rollback

- New admin token: `npx wrangler secret put ADMIN_TOKEN`. Changing `IP_SALT` only resets rate-limit counters.
- Live logs: `npx wrangler tail latepaydesk`.
- Roll back: `npx wrangler rollback` (or Deployments in the dashboard).

## Free-tier limits (Workers Free and D1 Free, as of Dec 2026)

| Limit | Free tier | What it means here |
|---|---|---|
| Worker requests | 100,000 per day | Only `/api/*` counts. Static pages from `site/` are free and unlimited. |
| Worker CPU time | 10 ms per request | Each API call does one SHA-256 and one or two small queries. |
| D1 rows read | 5 million per day | `/api/count` scans `signups`; fine to tens of thousands of rows. |
| D1 rows written | 100,000 per day | About 2 writes per signup or ping. |
| D1 storage | 5 GB total | A signup row is well under 1 KB. |
| Static assets | 20,000 files, 25 MiB each | The site is 11 files. Pages are served at extensionless URLs (`/templates/<slug>`); `.html` URLs redirect there. |
| Custom domains | Included | No paid add-on needed. |

If a daily limit is hit, API calls fail with an error until the next UTC day; the static site keeps working. No plan upgrade is needed for a waitlist at this scale. Do not enable Workers Paid or any add-on without approval.
