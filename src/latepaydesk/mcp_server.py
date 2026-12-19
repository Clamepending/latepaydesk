"""Late Pay Desk MCP server (stdio). Same core as the CLI.

It never sends email and never moves money. Drafts come back as text so the
user (or Claude, through the user's own email connector) can place them.
"""

from __future__ import annotations

import os

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from . import __version__, core

INSTRUCTIONS = """\
Late Pay Desk is a local follow-up memory for a freelancer's unpaid invoices.
It stores invoices, every reminder or call ("touch"), and promise-to-pay dates.
It NEVER sends email and NEVER moves money. draft_reminder returns text only.
Typical flow: next_actions -> draft_reminder -> user sends it from their own email
(or you place it as a draft with their email connector) -> log_touch with sent_tone.
When a client promises a date, call set_promise. Dates are YYYY-MM-DD.
Amounts are shown per currency and never converted.
"""

server = MCPServer(name="latepaydesk", instructions=INSTRUCTIONS, version=__version__)


def _conn():
    return core.connect(os.environ.get("LATEPAYDESK_DB") or None)


def _ro(title: str) -> ToolAnnotations:
    return ToolAnnotations(title=title, read_only_hint=True, destructive_hint=False,
                           idempotent_hint=True, open_world_hint=False)


def _rw(title: str, idempotent: bool = False, destructive: bool = False) -> ToolAnnotations:
    return ToolAnnotations(title=title, read_only_hint=False, destructive_hint=destructive,
                           idempotent_hint=idempotent, open_world_hint=False)


def _run(fn):
    conn = _conn()
    try:
        return fn(conn)
    except (core.NotFound, ValueError) as exc:
        return f"Error: {exc}"
    finally:
        conn.close()


@server.tool(
    name="list_overdue",
    title="List overdue invoices",
    description=(
        "List every unpaid invoice that is past its due date, most overdue first. "
        "Shows invoice number, client, amount, due date, days late, reminders already sent, "
        "and whether a promise-to-pay is pending or was missed. "
        "Use when the user asks 'who owes me' or 'what is overdue'. "
        "min_days filters to invoices at least that many days late (default 1)."
    ),
    annotations=_ro("List overdue invoices"),
)
def list_overdue(min_days: int = 1) -> str:
    return _run(lambda c: core.render_overdue(c, core.today(), min_days))


@server.tool(
    name="aging_report",
    title="Aging report",
    description=(
        "Accounts-receivable aging: money owed per client in buckets current, 1-30, 31-60, 61-90 "
        "and 90+ days past due, with totals per currency (never converted), plus the headline "
        "'you are owed X, Y of it overdue'. Includes disputed invoices. Read-only."
    ),
    annotations=_ro("Aging report"),
)
def aging_report() -> str:
    return _run(lambda c: core.render_aging(c, core.today()))


@server.tool(
    name="next_actions",
    title="Who to chase today",
    description=(
        "The ranked list of invoices to chase today, each with the suggested tone "
        "(friendly, firm or final) and the reason. Missed promises rank first. Also lists invoices "
        "deliberately on hold: snoozed by a promise-to-pay, disputed, or touched in the last 7 days. "
        "Start here when the user asks what to do about unpaid invoices."
    ),
    annotations=_ro("Who to chase today"),
)
def next_actions(limit: int = 10) -> str:
    return _run(lambda c: core.render_next(c, core.today(), limit))


@server.tool(
    name="draft_reminder",
    title="Draft a payment reminder",
    description=(
        "Write a payment reminder email for one invoice at the right rung of the tone ladder "
        "(friendly, then firm, then final), based on days overdue, reminders already sent and any "
        "missed promise. Returns To, Subject and Body as TEXT ONLY: this tool never sends anything. "
        "Show it to the user or place it as a draft in their own email client, and after they send it "
        "call log_touch with sent_tone set to the tone used. sender_name signs the email; "
        "tone overrides the suggestion only if the user asks."
    ),
    annotations=_ro("Draft a payment reminder"),
)
def draft_reminder(invoice_no: str, sender_name: str | None = None, tone: str | None = None) -> str:
    return _run(lambda c: core.render_draft(
        core.draft_reminder(c, invoice_no, core.today(), sender_name, tone)
    ).replace("run: latepaydesk log", "call log_touch, or run: latepaydesk log"))


@server.tool(
    name="log_touch",
    title="Log a touch",
    description=(
        "Record contact about an invoice so the ladder and cooldown stay correct. "
        "Set sent_tone (friendly, firm or final) when a reminder was actually sent; leave it empty "
        "for a plain note such as a phone call. channel is email, call, text, etc. on_date defaults "
        "to today (YYYY-MM-DD). To record a promise-to-pay date use set_promise. "
        "To mark paid, disputed, reopened or void use mark_status."
    ),
    annotations=_rw("Log a touch"),
)
def log_touch(invoice_no: str, note: str | None = None, sent_tone: str | None = None,
              channel: str | None = None, on_date: str | None = None) -> str:
    def go(c):
        when = core.parse_date(on_date) if on_date else core.today()
        return core.log_touch(c, invoice_no, note=note, sent_tone=sent_tone, channel=channel, on=when)
    return _run(go)


@server.tool(
    name="set_promise",
    title="Record a promise to pay",
    description=(
        "Record that the client promised to pay by promise_date (YYYY-MM-DD, today or later). "
        "The invoice is snoozed (no chasing) through that date. If it is still unpaid the day after, "
        "it comes back to the top of next_actions as a missed promise, one tone rung higher."
    ),
    annotations=_rw("Record a promise to pay", idempotent=True),
)
def set_promise(invoice_no: str, promise_date: str, note: str | None = None) -> str:
    return _run(lambda c: core.set_promise(c, invoice_no, core.parse_date(promise_date), note, core.today()))


@server.tool(
    name="mark_status",
    title="Mark paid, disputed, reopened or void",
    description=(
        "Change an invoice's status. 'paid' stops the ladder and records today as the paid date. "
        "'disputed' pauses chasing. 'open' resumes after a dispute. 'void' means it is no longer owed. "
        "This only updates Late Pay Desk's local records; it does not touch any payment system. "
        "Destructive: 'void' removes the invoice from everything owed, so confirm with the user first."
    ),
    annotations=_rw("Mark invoice status", idempotent=True, destructive=True),
)
def mark_status(invoice_no: str, status: str, note: str | None = None) -> str:
    return _run(lambda c: core.set_status(c, invoice_no, status, note, core.today()))


@server.tool(
    name="record_payment",
    title="Record a payment received",
    description=(
        "Record money the user says they received on an invoice, in the invoice's currency "
        "(amount like '500' or '1,250.00'). A partial payment lowers the outstanding balance used by "
        "aging, drafts and the digest; the payment that clears the balance marks the invoice paid. "
        "Refuses amounts larger than the balance. on_date defaults to today (YYYY-MM-DD). "
        "This only updates local records; it never moves or requests money."
    ),
    annotations=_rw("Record a payment received"),
)
def record_payment(invoice_no: str, amount: str, note: str | None = None, on_date: str | None = None) -> str:
    return _run(lambda c: core.record_payment(
        c, invoice_no, amount, note, core.parse_date(on_date) if on_date else core.today()))


@server.tool(
    name="mark_disputed",
    title="Freeze a disputed invoice",
    description=(
        "Mark an invoice as disputed when the client questions the work or the amount. It is frozen: "
        "no chase drafts, left out of next_actions and the aging buckets, and listed separately in "
        "aging_report and weekly_digest. Put what the dispute is about in note. "
        "Use mark_status with status 'open' once it is resolved."
    ),
    annotations=_rw("Freeze a disputed invoice", idempotent=True),
)
def mark_disputed(invoice_no: str, note: str | None = None) -> str:
    return _run(lambda c: core.mark_disputed(c, invoice_no, note, core.today()))


@server.tool(
    name="weekly_digest",
    title='Monday "money owed" digest',
    description=(
        "The weekly summary: total owed and overdue per currency, aging buckets, promises due this "
        "week, missed promises, the top 3 invoices to chase today, invoices coming due, and what got "
        "paid in the last 7 days. Good for a Monday check-in."
    ),
    annotations=_ro('Monday "money owed" digest'),
)
def weekly_digest() -> str:
    return _run(lambda c: core.render_digest(c, core.today()))


@server.tool(
    name="import_csv",
    title="Import invoices from CSV",
    description=(
        "Import or update invoices. Pass either path (a CSV file on this computer) or csv_text "
        "(the CSV pasted inline). Columns: client, email, invoice_no, amount, currency, issued, due, "
        "status. Dates must be YYYY-MM-DD or written out ('Dec 18, 2026'); ambiguous slash dates are "
        "rejected. Bad rows are skipped and reported; good rows are saved. Re-importing an invoice "
        "number updates it and keeps its history. default_currency applies to rows with none. "
        "Destructive: re-importing an existing invoice number overwrites its amount, dates and status "
        "with the CSV values."
    ),
    annotations=_rw("Import invoices from CSV", idempotent=True, destructive=True),
)
def import_csv(path: str | None = None, csv_text: str | None = None, default_currency: str = "USD") -> str:
    def go(c):
        if bool(path) == bool(csv_text):
            return "Error: pass exactly one of path or csv_text."
        res = (core.import_csv_file(c, path, default_currency=default_currency) if path
               else core.import_csv_text(c, csv_text, default_currency=default_currency))
        out = core.render_import(res)
        if res.added or res.updated:
            out += "\n\n" + core.owed_summary(c, core.today())
        return out
    return _run(go)


def main() -> None:
    server.run("stdio")


if __name__ == "__main__":
    main()
