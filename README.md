# Late Pay Desk

Follow-up memory for freelancers chasing unpaid invoices. It is built for people who invoice from Word, PDF, Google Docs or payment links instead of QuickBooks or Xero.

It remembers every invoice, every reminder you sent, every promise to pay, part payments and disputes. Each day it tells you who to chase and drafts an email at the right tone: friendly, firm or final.

- **Your data stays on your machine.** It is a SQLite file in your user config folder. No account, no server, no telemetry.
- **Never sends email.** Drafts are text. You send them from your own inbox.
- **Never touches money.** You tell it when a payment arrives.

Website and free email templates: https://latepaydesk.vibe-research.net

Status: free, open source (MIT). A CLI plus a local MCP server for Claude Desktop. A hosted version is being validated with a waitlist on the website.

## Install

You need [uv](https://docs.astral.sh/uv/) (`curl -LsSf https://astral.sh/uv/install.sh | sh` on macOS and Linux, or `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"` on Windows).

```bash
uv tool install git+https://github.com/Clamepending/latepaydesk
latepaydesk --help
```

This installs two commands: `latepaydesk` (the CLI) and `latepaydesk-mcp` (the MCP server). To try it without installing anything:

```bash
uvx --from git+https://github.com/Clamepending/latepaydesk latepaydesk --help
```

With pipx instead: `pipx install git+https://github.com/Clamepending/latepaydesk`.

Update with `uv tool upgrade latepaydesk`. Remove with `uv tool uninstall latepaydesk` (your data folder stays until you delete it).

## 5-minute quickstart

**1. Look at the sample first (1 minute).** Use a throwaway database so it never mixes with your real data:

```bash
curl -LO https://raw.githubusercontent.com/Clamepending/latepaydesk/main/sample/invoices.csv
latepaydesk --db demo.sqlite3 import invoices.csv
latepaydesk --db demo.sqlite3 next
```

**2. Import your own invoices (2 minutes).** Export a CSV with these columns. Dates as `YYYY-MM-DD` are safest.

```
client,email,invoice_no,amount,currency,issued,due,status
Your Client Ltd,accounts@client.example,INV-0042,1800,USD,2026-11-01,2026-12-01,open
```

```bash
latepaydesk import invoices.csv
```

The import prints your first number right away:

```
You are owed $14,200.00 across 9 open invoice(s). $13,900.00 of it is overdue (7 invoice(s)).
```

Rows with problems (an ambiguous date like `03/04/2026`, an amount that contradicts the currency) are skipped with the reason. Fix them and import again; re-importing never duplicates.

**3. See who owes what (30 seconds).**

```bash
latepaydesk aging
```

**4. Chase one invoice (1 minute).**

```bash
latepaydesk next                                  # who to chase today, and why
latepaydesk draft INV-0042 --sign "Your Name"     # the email, at the right tone
latepaydesk log INV-0042 --sent friendly          # after you send it yourself
```

When a client replies with a date: `latepaydesk log INV-0042 --promise 2027-01-10`. When money arrives: `latepaydesk pay INV-0042 500`. If they dispute it: `latepaydesk dispute INV-0042 --note "why"`.

**5. Every Monday:** `latepaydesk digest`.

## Use it from Claude Desktop

Open Claude Desktop, then Settings, Developer, Edit Config, and add:

```json
{
  "mcpServers": {
    "latepaydesk": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/Clamepending/latepaydesk", "latepaydesk-mcp"]
    }
  }
}
```

(The same snippet is in [examples/claude_desktop_config.json](examples/claude_desktop_config.json). If Claude cannot find `uvx`, use its full path from `which uvx` on macOS and Linux or `where uvx` on Windows. If you ran `uv tool install`, you can use `"command": "latepaydesk-mcp"` with no args instead.)

Restart Claude Desktop, then ask:

- "Who should I chase today?"
- "Draft the reminder for the top one, signed Sam."
- "Acme just promised to pay by January 10. Log that."
- "Pemberton paid $1,000. Record it."
- "Give me my Monday money-owed digest."

Claude reads and writes the same local file as the CLI. It never sends email; if you have an email connector, you can ask Claude to put the draft in your drafts folder.

### MCP tools

| Tool | Kind |
|---|---|
| `list_overdue`, `aging_report`, `next_actions`, `draft_reminder`, `weekly_digest` | read-only |
| `log_touch`, `set_promise`, `record_payment`, `mark_disputed` | write (local records only) |
| `import_csv`, `mark_status` | write, marked **destructive**: re-importing an invoice number overwrites its amount, dates and status, and `mark_status` can void an invoice |

Every tool has a title and read-only or destructive hints, so Claude asks before the destructive ones. The server's name is `latepaydesk`. It reads `LATEPAYDESK_DB` (a database path) and `LATEPAYDESK_HOME` (a data folder) if set.

## The three-case demo

`sample/walkthrough.sh` runs the whole story on fictional data, pinned to 2026-12-18. The full output is in [sample/walkthrough_output.txt](sample/walkthrough_output.txt). It covers the three cases that make chasing hard:

**1. A slipped promise.** Acme promised to pay by Dec 10 and did not. The day after, it jumps to the top of the list and escalates one rung:

```
$ latepaydesk log INV-1003 --promise 2026-12-10 --note "Client said: paying on the 10th" --date 2026-11-25
Promise to pay by 2026-12-10 recorded. INV-1003 is snoozed until then and comes back on 2026-12-11 if still unpaid.

$ latepaydesk next
Chase today (2026-12-18):
1. INV-1003  Acme Llama Rentals (fictional)  $1,850.00  -> send FINAL reminder
   why: 34 days overdue; 1 reminder(s) already sent (last: friendly on 2026-11-20); promised to pay by 2026-12-10 and has not
```

The final-notice draft says "When we last spoke you expected payment by December 10, 2026, but I haven't received it yet."

**2. A part payment.** Pemberton paid $1,000 of $3,000. Aging, drafts and the digest use the remaining balance, and the draft thanks them for what arrived:

```
$ latepaydesk pay INV-1002 1000 --date 2026-12-14 --note "bank transfer, rest next month"
Recorded $1,000.00 on INV-1002. $2,000.00 of $3,000.00 still owed.
```

**3. A dispute.** Tiny Rocket Toys questions the work. The invoice is frozen: no drafts, out of the chase list, shown separately until you reopen it:

```
$ latepaydesk dispute INV-1004 --note "Says the second batch of renders was out of scope"
INV-1004 marked disputed. The ladder is paused until you reopen it.

$ latepaydesk draft INV-1004
error: INV-1004 is disputed, so the reminder ladder is paused. Resolve the dispute, then reopen it with: log --reopen
```

Run it yourself from a clone with `bash sample/walkthrough.sh`.

## Commands

| Command | What it does |
|---|---|
| `import FILE.csv [--currency EUR]` | Import or update invoices. Bad rows are skipped with a reason. |
| `aging` | Balances by age: current, 1-30, 31-60, 61-90, 90+ days, per client and currency. |
| `overdue [--min-days N]` | Every overdue invoice with days late and reminders sent. |
| `next` | Who to chase today, the tone to use, and why. Also lists what is on hold. |
| `draft INV [--sign NAME] [--tone T]` | A reminder email as text. |
| `log INV --sent firm` | You sent a reminder at that tone. |
| `log INV --note "Called, left message"` | A plain touch (resets the 7-day cooldown). |
| `log INV --promise YYYY-MM-DD` | Promise to pay. Snoozes the invoice through that date. |
| `log INV --paid / --dispute / --reopen / --void` | Change status. |
| `pay INV AMOUNT` | Record money received. Part payments lower the balance. |
| `dispute INV --note "..."` | Freeze it: no drafts, kept out of the aging buckets, listed separately. |
| `history INV` | Every touch logged for an invoice. |
| `digest` | The Monday "money owed" summary. |
| `usage` | Shows the local usage file. |
| `share-stats [--dry-run] [--yes]` | Opt in: send one anonymous usage summary. Off by default; asks first. See Privacy. |
| `where` | Where the database lives. |

Global: `--db PATH` uses a different database. `LATEPAYDESK_HOME` moves the data folder. `LATEPAYDESK_TODAY=YYYY-MM-DD` pins the date (for demos and tests). `LATEPAYDESK_SENDER` sets the name drafts are signed with.

### Where the data lives

`~/.config/latepaydesk/` on Linux, `~/Library/Application Support/latepaydesk/` on macOS, `%APPDATA%\latepaydesk\` on Windows. `latepaydesk where` prints the exact path.

If you used a pre-release build under the name `dunning-desk`, the CLI prints a one-time note with the copy command to move your old database into the new folder. Nothing is moved automatically.

## CSV format

- Required: `client, invoice_no, amount, issued, due`. A blank `due` means net 30.
- Dates: `YYYY-MM-DD`, `YYYY/MM/DD` or written out (`Nov 14, 2026`). Slash dates like `03/04/2026` are rejected because they could be either day/month or month/day.
- Amounts: `1250`, `1,250.00`, `$1,250`, `1.250,50`, `EUR 900`. A symbol that contradicts the currency column is an error. Currencies are never converted; totals are per currency.
- Status: `open` (or blank, unpaid, sent), `paid`, `disputed`, `void`.
- Re-importing the same invoice number updates it and keeps its history.

## How "next" decides

- **Tone ladder.** The tone is the harsher of two signals: how late it is (up to 21 days friendly, 22-45 firm, 46+ final) and how many reminders were sent (0 friendly, 1 firm, 2+ final). A missed promise bumps it one rung. Final is never the first email: with no reminder sent yet, the ladder caps at firm.
- **Cooldown.** After any touch (reminder, note, promise, payment) it waits 7 days before suggesting the next one.
- **Promises.** An invoice is snoozed through its promise date. The day after, if still unpaid, it comes back first in the list, skipping the cooldown.
- **Part payments.** Aging, drafts and the digest use the remaining balance. Drafts thank the client for what arrived.
- **Disputes.** Frozen until you reopen it.
- **Ranking.** Missed promises first, then harsher tone, then days late, then balance.

## Privacy

**Data stays on your machine.** Your invoices, clients, notes, promises and payments live only in the local SQLite file. Late Pay Desk has no account, no analytics, no telemetry and no crash reporting, and no command contacts the network on its own.

**The usage file.** `usage.json` sits next to the database. It holds the date of your first import, the dates you logged promise updates, and counts of imports, payments and disputes. No client names, amounts or emails. `latepaydesk usage` shows it. Delete it whenever you like. The software never sends this file.

**Opt-in `share-stats` (off by default).** This is the only command that sends anything, and only when you run it yourself. It prints the exact JSON first and asks you to type `yes`. Anything else cancels, and nothing is sent or saved. If you agree, it makes one HTTPS `POST` to `https://latepaydesk.vibe-research.net/api/ping` with exactly these four fields:

```json
{
  "install_id": "3f9c0d0e8a5b4c1d9e7f6a5b4c3d2e1f",
  "days_since_first_import": 17,
  "promise_updates": 4,
  "last_promise_dates": ["2026-12-09", "2026-12-12", "2026-12-15"]
}
```

- `install_id`: a random id created the first time you agree, saved in `usage.json`. It is not derived from anything about you or your computer.
- `days_since_first_import`: whole days from your first import to today.
- `promise_updates`: how many promise-to-pay updates you have logged.
- `last_promise_dates`: the days you logged your last 3 promise updates (not the promised payment dates, and not which invoice).

It never sends client names, emails, amounts, currencies, invoice numbers, notes or file paths, and the server rejects any request with any other field. The numbers are used for one thing: measuring whether people are still logging promises 7 or more days after their first import. `latepaydesk share-stats --dry-run` shows the payload without sending. It never runs on a schedule.

The draft privacy policy for the website and waitlist is in [docs/PRIVACY.md](docs/PRIVACY.md).

## Development

```bash
git clone https://github.com/Clamepending/latepaydesk && cd latepaydesk
uv run pytest                      # Python: CLI, core, share-stats, MCP smoke test
cd worker && node --test test/*.test.js   # Worker API (Node 22.5+, no npm install)
python3 landing/build.py           # rebuild the static site into site/
```

Layout:

| Path | What |
|---|---|
| `src/latepaydesk/` | The package: `core.py` (storage, ladder, reports), `cli.py`, `mcp_server.py`, `share.py` (opt-in ping) |
| `tests/` | pytest suite, including an MCP smoke test that starts the real server and calls every tool |
| `sample/` | Fictional invoices and the scripted walkthrough |
| `landing/_src/card.js` | The "Before I start" client card: link format, reply parser and checklist. Cards live in the link's `#` fragment only |
| `landing/` | Site generator (stdlib only). `brand.json` holds the name, repo and site URL |
| `site/` | The built static site (landing page plus 5 template pages) |
| `worker/` | Cloudflare Worker + D1: waitlist, admin count, opt-in ping. See [DEPLOY_CLOUDFLARE.md](DEPLOY_CLOUDFLARE.md) |
| `docs/` | Draft privacy policy and terms |

## License

MIT. See [LICENSE](LICENSE).
