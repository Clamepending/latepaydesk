> **DRAFT TEMPLATE. Draft, not legal advice, needs the operator's review and ideally a lawyer.**
> Written Dec 18, 2026 for a solo SaaS. Every `[BRACKETED]` item is a blank to fill in. Sections marked **(planned)** describe things that do not exist yet; remove or rewrite them so the published policy only describes what is live on the day it is published.

# Privacy Policy

**Product:** Late Pay Desk
**Operator:** [COMPANY NAME OR OPERATOR'S LEGAL NAME], [REGISTERED ADDRESS]
**Contact:** [PRIVACY CONTACT EMAIL]
**Effective date:** [EFFECTIVE DATE]

This policy explains what information Late Pay Desk handles, where it is kept, and who can see it. In short: the current version runs on your own computer and does not send us anything.

## 1. What Late Pay Desk is

Late Pay Desk helps freelancers keep track of unpaid invoices, the reminders they sent, and the dates clients promised to pay. It drafts reminder emails as text. **It does not send email and does not move money.**

It comes in these forms:

| Form | Status | Where your data lives |
|---|---|---|
| Free command-line tool (CLI) | Available | On your computer only |
| Local connector for Claude Desktop (a local MCP server) | Available | On your computer only |
| Website and template pages | Available | No account data; see section 4 |
| Waitlist | Available | Your email address in our database on Cloudflare; see section 5 |
| Opt-in usage ping (`share-stats`) | Available, off by default | Four anonymous numbers and dates, only if you send them; see section 2 |
| Hosted connector (paid subscription) | **(planned)** | Our servers; see section 6 |

## 2. The local CLI and local connector

**What is stored.** When you import invoices or log activity, the tool saves it in a SQLite database file on your computer, in your user configuration folder (for example `~/.config/latepaydesk/` on Linux, `~/Library/Application Support/latepaydesk/` on macOS, or `%APPDATA%\latepaydesk\` on Windows, unless you choose another location). That file can contain:

- invoice details: client name, client email address, invoice number, amount, currency, issue date, due date and status;
- a log of "touches": the date, the reminder tone, the channel and any note you type;
- promised payment dates, payments you record, and disputes you mark.

**The usage file.** A small file called `usage.json` sits next to the database. It records the date of your first import, the number of imports, the dates you logged promise updates, and counts of payments and disputes you logged. It contains no client names, amounts or email addresses. You can view it with the `usage` command and delete it at any time. The software never sends this file.

**What we receive.** By default, nothing. The local tool has no account, no analytics, no telemetry and no crash reporting, and it does not contact our servers on its own. We cannot see, recover or delete your local data for you.

**Opt-in usage ping (off by default).** The only way anything leaves your computer through Late Pay Desk is the `latepaydesk share-stats` command, and only when you run it yourself. It first prints the exact data it would send and asks you to type `yes`. If you answer anything else, nothing is sent and nothing is saved. If you agree, it sends one HTTPS request to `https://latepaydesk.vibe-research.net/api/ping` containing exactly these four fields:

| Field | Example | What it is |
|---|---|---|
| `install_id` | `3f9c...` (32 hex characters) | A random id created the first time you agree, stored in your `usage.json`. It is not derived from your name, email, computer or IP address. |
| `days_since_first_import` | `17` | Whole days between your first import and today. |
| `promise_updates` | `4` | How many promise-to-pay updates you have logged. |
| `last_promise_dates` | `["2026-12-09", "2026-12-12", "2026-12-15"]` | The dates you logged your last 3 promise updates (not the promised payment dates, and not which invoice). |

It never sends client names, email addresses, amounts, currencies, invoice numbers, notes or file paths. Our server rejects any request that contains any other field. We store the four fields and the time we received them, and use them only to measure whether people are still using the tool a week after they start (specifically, whether a promise update was logged 7 or more days after the first import). As with any web request, our host sees your IP address to deliver the request; our code does not store it (see section 4). `latepaydesk share-stats --dry-run` shows what would be sent without sending anything. To have your pings deleted, send us your `install_id` (shown by `latepaydesk usage`).

**Using it with Claude or another AI assistant.** If you connect the local tool to Claude Desktop or another assistant, the assistant reads the tool's output (for example your overdue list or a draft email) when you ask it to. That data is then handled by the assistant's provider (for Claude, Anthropic) under that provider's own terms and privacy policy, not this one. We do not receive it.

**Downloading the tool.** If you download the tool from GitHub (and PyPI, if we publish there), that service may log your download under its own privacy policy.

## 3. Your clients' information

The invoices you track contain information about your clients (names, email addresses, amounts owed). You decide what goes in, and you are responsible for having a lawful reason to keep and use it, as you would in a spreadsheet. For the local tool, that information never leaves your computer through Late Pay Desk.

For the hosted connector **(planned)**, we would store this information on your behalf and only to provide the service to you. Depending on where you and your clients are, that may make you the "controller" and us a "processor" of that data. [LAWYER TO CONFIRM ROLES AND WHETHER A DATA PROCESSING AGREEMENT IS NEEDED FOR [JURISDICTION] AND FOR CUSTOMERS IN THE EU/UK.]

## 4. The website

The site is static pages and a small API served by Cloudflare Workers, on `latepaydesk.vibe-research.net`. Cloudflare, as the host, processes standard request data (IP address, browser type, the page requested, time) to deliver pages and protect the service, under its own privacy policy.

Our own code never stores your IP address. To stop abuse of the waitlist and ping forms, it stores a one-way salted SHA-256 hash of the IP address with a counter for the current 10 to 60 minute window. Old windows are deleted automatically.

The site sets no cookies and runs no analytics. [IF ANALYTICS ARE ADDED: NAME THE TOOL, WHAT IT COLLECTS, AND WHETHER IT USES COOKIES. UPDATE THIS SECTION BEFORE ADDING IT.]

## 5. The waitlist

If you join the waitlist, we store:

- **your email address**;
- **your answer to "How do you invoice today?"**, if you give one;
- **the page you signed up from** (for example `/templates/`);
- **the date and time** you signed up.

We use it to send you one note when the hosted version and its trial open, as promised on the sign-up form, and to count signups. We do not sell it or share it for anyone else's marketing.

- Stored with: Cloudflare (D1 database), on our account.
- Kept until: you unsubscribe or ask us to delete it, or [RETENTION PERIOD, e.g. 12 months] after launch, whichever comes first.
- Unsubscribe or delete: reply to the launch email or write to [PRIVACY CONTACT EMAIL].

## 6. The hosted connector (planned)

If we launch a hosted version, it would work like the local tool but keep your data on our servers so you can use it from Claude without installing anything. Before you sign up, this section will be updated to say exactly what is stored. The expected list:

- **Account:** your email address and sign-in records. Sign-in would use OAuth through [AUTH PROVIDER, e.g. our own server on Cloudflare Workers / WorkOS / other].
- **Your records:** the same invoice, touch, promise, payment and dispute data as the local tool (section 2), stored with [HOSTING / DATABASE PROVIDER, e.g. Cloudflare D1] in [REGION].
- **Operational logs:** request times, errors and IP addresses, kept for [LOG RETENTION, e.g. 30 days] for security and debugging.
- **Billing:** payments would be handled by **[PAYMENT PROVIDER: NOT CHOSEN]**. The payment provider collects your card details directly; we would receive only your billing email, subscription status, plan, and the last four digits and expiry of the card if the provider shares them. We would not see or store full card numbers.

We would not use your invoice data to train AI models, and we would not sell it.

## 7. Who we share information with

We share information only with service providers that help us run the service, and only as needed:

| Provider | Purpose | Status |
|---|---|---|
| Cloudflare | Website hosting, waitlist and opt-in ping storage | Live |
| [EMAIL SENDING PROVIDER] | The launch email | Planned |
| [HOSTING / DATABASE PROVIDER] | Hosted connector data | Planned |
| [PAYMENT PROVIDER] | Subscription billing | Planned |

We may also disclose information if the law requires it, or to protect our rights or the safety of others. If the business is sold or transferred, information would move with it under this policy.

We do not sell personal information.

## 8. How long we keep it

- **Local tool:** as long as you keep the files. Deleting the database file and `usage.json` removes everything. (`latepaydesk where` shows the location.)
- **Waitlist:** see section 5.
- **Opt-in pings:** [RETENTION PERIOD, e.g. 12 months] after they are received, or sooner if you ask.
- **Hosted account (planned):** while your account is active. After you close it, we would delete your records within [DELETION PERIOD, e.g. 30 days], except billing records we must keep for tax or accounting law, for [PERIOD REQUIRED IN JURISDICTION].

## 9. Security

The local tool's security depends on your computer: anyone with access to your user account can read the database file. For the hosted connector (planned), we would use encrypted connections (HTTPS), access controls, and the security features of our providers. No system is perfectly secure; we will tell affected users about a breach as the law requires.

## 10. Your rights

Depending on where you live, you may have the right to access, correct, delete or export your personal information, or to object to how it is used. Write to [PRIVACY CONTACT EMAIL]; we will reply within [RESPONSE TIME, e.g. 30 days]. For local data, you can do all of this yourself because the files are yours.

[LAWYER TO CONFIRM: GDPR/UK GDPR legal bases and EU representative requirement, California (CCPA/CPRA) disclosures, and any rules specific to [JURISDICTION].]

## 11. International transfers

Our providers may process data in countries other than yours, including [COUNTRIES, e.g. the United States]. [LAWYER TO CONFIRM TRANSFER MECHANISM, e.g. standard contractual clauses, if serving EU/UK users.]

## 12. Children

Late Pay Desk is a business tool and is not meant for anyone under [16 / AGE REQUIRED IN JURISDICTION]. We do not knowingly collect their information.

## 13. Changes

If we change this policy, we will update the date at the top and, for material changes affecting hosted accounts or the waitlist, tell you by email before they take effect.

## 14. Contact

[COMPANY NAME OR OPERATOR'S LEGAL NAME]
[REGISTERED ADDRESS]
[PRIVACY CONTACT EMAIL]
