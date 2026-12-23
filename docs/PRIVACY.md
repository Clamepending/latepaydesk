# Privacy Policy

**Product:** Late Pay Desk
**Operator:** Mark Ogata, California, United States
**Contact:** freshstream31@mail.grokbot.com
**Effective date:** December 19, 2026
**Updated:** December 22, 2026

This policy explains what information Late Pay Desk handles, where it is kept, and who can see it. In short: the current version runs on your own computer and does not send us anything.

## 1. What Late Pay Desk is

Late Pay Desk helps freelancers keep track of unpaid invoices, the reminders they sent, and the dates clients promised to pay. It drafts reminder emails as text. **It does not send email and does not move money.**

It comes in these forms:

| Form | Status | Where your data lives |
|---|---|---|
| Free command-line tool (CLI) | Available | On your computer only |
| Local connector for Claude Desktop (a local MCP server) | Available | On your computer only |
| Website and template pages | Available | No account data; see section 4 |
| Waitlist | Available | Your email address and your answers to five short questions, in our database on Cloudflare; see section 5 |
| Planned Pro plans and their prices | Shown on the site, not for sale yet | A price group saved in your own browser, and anonymous counts; see section 4 |
| Opt-in usage ping (`share-stats`) | Available, off by default | Four anonymous numbers and dates, only if you send them; see section 2 |
| Hosted connector (paid subscription) | Not available yet | See section 6 |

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

If we launch a hosted version, this policy will be updated before it opens to describe how your clients' information is handled there.

## 4. The website

The site is static pages and a small API served by Cloudflare Workers, on `latepaydesk.vibe-research.net`. Cloudflare, as the host, processes standard request data (IP address, browser type, the page requested, time) to deliver pages and protect the service, under its own privacy policy.

Our own code never stores your IP address. To stop abuse of the waitlist and ping forms, it stores a one-way salted SHA-256 hash of the IP address with a counter for the current 10 to 60 minute window. Old windows are deleted automatically.

The free tools run in your browser; what you type is not sent to us. The calculator, reminder generator and follow-up schedule (under `/tools/`) work out their results with JavaScript on your device, make no network requests with your entries, and do not save them.

**The "Before I start" client card** (`/tools/before-i-start/`) works through links that you and your client send each other. The names you type, and the answers your client picks (including an invoice inbox address, if they give one), are written into the part of the link after the `#` sign, or into text you copy. Browsers do not send that part of a link to a website, so nothing entered on the card reaches our server, and we cannot see, recover or delete a card. Anyone who has the link or the text can read what is in it, including the email or chat services you send it through. Our page never sends it for you.

The card page sends us an anonymous event when a card link is copied, emailed or shared, when a card is opened, when answers are copied (as text or as a link), and when answers are turned into a checklist. We add one to that day's total. The event holds only its name and, for creating and answering, which button was used. No names, answers, email address, IP address or visitor id is stored with it.

The site sets no cookies and runs no third-party analytics or scripts.

**Counting arrivals.** When you arrive from outside the site, the page sends us one anonymous event with the page you landed on and where the visit came from: the short tag in the link you followed (for example `yt-gary-apc1`), or just "direct", "youtube", "search", "ai" or "other". We add one to that day's total. If you then tap, type or scroll, the page sends the same two facts once more, so we can tell people from automated link checks; it does not say what you tapped or typed. When you first use a copy or download button on a page, we count that once as well, with the page and link tag only, never the text. We do not receive the full address of the page you came from, and no IP address, visitor id or anything you typed is stored with the count.

**Planned Pro plans and the price test.** The home page and the free tools page show three planned plans for a hosted Late Pay Desk Pro. We are testing which prices make sense, so each browser is shown one of three price groups (A, B or C), picked at random on your first visit. To show you the same prices next time, the site saves that one letter in your browser's local storage under the name `lpd_price_arm`. It is not a cookie, it is never sent with page requests, and you can clear it with your browser's site data. Pro is not on sale: clicking a plan's button never asks for payment or card details. It says that Pro is not available yet and opens the waitlist questions.

To count how the price groups compare, the page sends us anonymous events: that the plans were shown (with your price group) and which plan's button was clicked (with your price group and the plan). We store only the event name, the price group, the plan and the day. No email address, IP address, visitor id or anything you typed is sent with them. To avoid counting a reload twice, the page notes in your browser's session storage that an event was already sent; that note disappears when you close the tab. The abuse limit described above applies to these events too.

## 5. The waitlist

If you join the waitlist, we store:

- **your email address**;
- **your answers to the waitlist questions**: which best describes your situation, the outcome you want most, what you have tried or what holds you back, the monthly budget you are happy to spend (all multiple choice), and anything else you choose to tell us (free text, up to 500 characters). Older signups may instead have an answer to "How do you invoice today?";
- **whether you ticked "I am an angel investor and would like to see the plan for this product"**;
- **the planned Pro plan and price group you saw**, if you clicked a plan's button, and your price group otherwise;
- **the page or link tag you signed up from** (for example `/templates/`, or a short tag such as `tool-late-fee-calculator` when you came from a free tool or from a link carrying `?ref=`). Only letters, digits, dashes and simple page paths are kept; anything else is dropped;
- **the date and time** you signed up.

We use it to send you one note when Late Pay Desk Pro is ready, as promised on the sign-up form, at the price you saw. We use the answers, in total, to decide what to build first and what to charge, and to show the overall demand (for example to possible investors) as counts, never as a list of people. If you ticked the angel investor box, we may also email you once with the plan for this product. We do not sell your information or share it for anyone else's marketing.

- Stored with: Cloudflare (D1 database), on our account.
- Kept until: you unsubscribe or ask us to delete it, or 12 months after the hosted version launches, whichever comes first.
- Unsubscribe or delete: write to freshstream31@mail.grokbot.com (or reply to the launch email once it is sent).

## 6. Future hosted version and billing

A hosted version and paid plans do not exist yet. Nothing in this policy covers them. Before either opens, we will update this policy to say exactly what is stored, with which providers, and for how long, and we will tell waitlist members by email.

## 7. Who we share information with

We share information only with service providers that help us run the service, and only as needed:

| Provider | Purpose | Status |
|---|---|---|
| Cloudflare | Website hosting, waitlist, price-test counts and opt-in ping storage | Live |

We may also disclose information if the law requires it, or to protect our rights or the safety of others. If the business is sold or transferred, information would move with it under this policy.

We do not sell personal information.

## 8. How long we keep it

- **Local tool:** as long as you keep the files. Deleting the database file and `usage.json` removes everything. (`latepaydesk where` shows the location.)
- **Waitlist:** see section 5.
- **Opt-in pings:** 12 months after they are received, or sooner if you ask.
- **Arrival and client card counts:** daily totals that identify nobody; we may keep them.
- **Price-test events:** they identify nobody; we delete them within 12 months, once the test is over.

## 9. Security

The local tool's security depends on your computer: anyone with access to your user account can read the database file. The website and API use encrypted connections (HTTPS), and access to the waitlist database is limited to the operator. No system is perfectly secure; we will tell affected users about a breach as the law requires.

## 10. Your rights

Depending on where you live, you may have the right to access, correct, delete or export your personal information, or to object to how it is used. Write to freshstream31@mail.grokbot.com; we will reply within 30 days. For local data, you can do all of this yourself because the files are yours.

California residents have rights under the California Consumer Privacy Act (as amended), including the right to know what personal information we hold, to delete it, and to correct it, and the right not to be discriminated against for using these rights. We do not sell or share personal information for cross-context behavioral advertising. If you are in the EU or UK, we rely on your consent (waitlist and opt-in pings) as the legal basis for processing, and you can withdraw it at any time by writing to us.

## 11. International transfers

Our providers may process data in countries other than yours, including the United States, where the operator is based.

## 12. Children

Late Pay Desk is a business tool and is not meant for anyone under 16. We do not knowingly collect their information.

## 13. Changes

If we change this policy, we will update the date at the top and, for material changes affecting the waitlist, tell waitlist members by email before they take effect.

## 14. Contact

Mark Ogata, California, United States
freshstream31@mail.grokbot.com
