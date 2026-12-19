"""latepaydesk command line. Local only; it never sends email."""

from __future__ import annotations

import argparse
import sys

from . import __version__, core

DESCRIPTION = """\
Late Pay Desk: follow-up memory for freelancers chasing unpaid invoices.
Your data stays in a local SQLite file. Late Pay Desk never sends email and never touches money.

Typical first run:
  latepaydesk import invoices.csv
  latepaydesk aging
  latepaydesk next
  latepaydesk draft INV-1042
  latepaydesk log INV-1042 --sent friendly
  latepaydesk log INV-1042 --promise 2027-01-08 --note "Paying on the 8th"
  latepaydesk pay INV-1042 500
  latepaydesk dispute INV-1042 --note "Says phase 2 was not delivered"
"""

CSV_HELP = """\
CSV columns: client, email, invoice_no, amount, currency, issued, due, status.
Required: client, invoice_no, amount, issued, due (a blank due means net 30).
Dates: YYYY-MM-DD (also "Dec 18, 2026"). Slash dates like 03/04/2026 are rejected as ambiguous.
Amounts: 1250, 1,250.00, $1,250 or 1.250,50. Status: open, paid, disputed, void (blank means open).
Re-importing the same invoice_no updates it and keeps its history.
"""


def _date(s: str):
    try:
        return core.parse_date(s)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from None


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="latepaydesk", description=DESCRIPTION, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--version", action="version", version=f"latepaydesk {__version__}")
    p.add_argument("--db", help="Path to the SQLite file (default: %s)" % core.default_db_path())
    sub = p.add_subparsers(dest="cmd", metavar="COMMAND")

    s = sub.add_parser("import", help="Import or update invoices from a CSV file",
                       description=CSV_HELP, formatter_class=argparse.RawDescriptionHelpFormatter)
    s.add_argument("csv", help="Path to invoices.csv")
    s.add_argument("--currency", default="USD", help="Currency for rows with no currency (default USD)")

    sub.add_parser("aging", help="Money owed by age bucket, with totals per client")

    s = sub.add_parser("overdue", help="List every overdue invoice")
    s.add_argument("--min-days", type=int, default=1, help="Only invoices at least this many days late")

    s = sub.add_parser("next", help="Who to chase today, and why")
    s.add_argument("--limit", type=int, default=None, help="Show at most this many")

    s = sub.add_parser("draft", help="Write a reminder at the right tone (friendly, firm, final)")
    s.add_argument("invoice", help="Invoice number, for example INV-1042")
    s.add_argument("--sign", help="Name to sign the email with (or set LATEPAYDESK_SENDER)")
    s.add_argument("--tone", choices=core.TONES, help="Override the suggested tone")

    s = sub.add_parser("log", help="Record a touch, a sent reminder, a promise to pay, or a status change")
    s.add_argument("invoice", help="Invoice number")
    s.add_argument("--note", help="What happened, in your words")
    s.add_argument("--sent", choices=core.TONES, help="You sent a reminder at this tone")
    s.add_argument("--channel", default=None, help="email, call, text, in person (default email for --sent)")
    s.add_argument("--promise", type=_date, metavar="YYYY-MM-DD",
                   help="Client promised to pay by this date; snoozes the invoice until then")
    s.add_argument("--date", type=_date, metavar="YYYY-MM-DD", help="When it happened (default today)")
    g = s.add_mutually_exclusive_group()
    g.add_argument("--paid", action="store_true", help="Mark the invoice paid (stops the ladder)")
    g.add_argument("--dispute", action="store_true", help="Mark it disputed (pauses the ladder)")
    g.add_argument("--reopen", action="store_true", help="Back to open (after a dispute is resolved)")
    g.add_argument("--void", action="store_true", help="Void it (no longer owed)")

    s = sub.add_parser("pay", help="Record money received (a part payment lowers the balance)")
    s.add_argument("invoice", help="Invoice number")
    s.add_argument("amount", help="Amount received, for example 500 or 1,250.00")
    s.add_argument("--note", help="Optional note, for example 'bank transfer'")
    s.add_argument("--date", type=_date, metavar="YYYY-MM-DD", help="When it arrived (default today)")

    s = sub.add_parser("dispute", help="Freeze an invoice the client disputes (no chasing until reopened)")
    s.add_argument("invoice", help="Invoice number")
    s.add_argument("--note", help="What the dispute is about")

    sub.add_parser("usage", help="Show the local usage file (never sent on its own)")

    s = sub.add_parser("share-stats",
                       help="Opt in: send one anonymous usage summary (asks first, never automatic)",
                       description=("Shows the exact anonymous summary (a random install id, days since your "
                                    "first import, how many promise updates you logged and the dates of the "
                                    "last 3), then asks before sending it. No invoice data is ever included. "
                                    "Off by default: nothing is sent unless you run this and type yes."))
    s.add_argument("--dry-run", action="store_true", help="Show what would be sent, send nothing")
    s.add_argument("--yes", action="store_true", help="Skip the question (you already agreed)")

    s = sub.add_parser("history", help="Show every touch logged for an invoice")
    s.add_argument("invoice")

    sub.add_parser("digest", help='The Monday "money owed" summary')
    sub.add_parser("where", help="Show where your data is stored")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.cmd:
        parser.print_help()
        return 0
    if not args.db:
        note = core.legacy_data_note()
        if note:
            print(note, file=sys.stderr)
    conn = core.connect(args.db)
    on = core.today()
    try:
        if args.cmd == "import":
            res = core.import_csv_file(conn, args.csv, default_currency=args.currency)
            print(core.render_import(res))
            if res.added or res.updated:
                print()
                print(core.owed_summary(conn, on))
                print("Next: latepaydesk next")
            return 1 if (res.errors and not (res.added or res.updated)) else 0
        if args.cmd == "aging":
            print(core.render_aging(conn, on))
        elif args.cmd == "overdue":
            print(core.render_overdue(conn, on, args.min_days))
        elif args.cmd == "next":
            print(core.render_next(conn, on, args.limit))
        elif args.cmd == "draft":
            print(core.render_draft(core.draft_reminder(conn, args.invoice, on, args.sign, args.tone)))
        elif args.cmd == "log":
            when = args.date or on
            msgs = []
            if args.note or args.sent or args.promise:
                msgs.append(core.log_touch(conn, args.invoice, note=args.note, sent_tone=args.sent,
                                           channel=args.channel, promise=args.promise, on=when))
            status = "paid" if args.paid else "disputed" if args.dispute else "open" if args.reopen else "void" if args.void else None
            if status == "disputed":
                msgs.append(core.mark_disputed(conn, args.invoice, None if msgs else args.note, when))
            elif status:
                msgs.append(core.set_status(conn, args.invoice, status,
                                            note=None if msgs else args.note, on=when))
            if not msgs:
                parser.error("log needs at least one of --note, --sent, --promise, --paid, --dispute, --reopen, --void")
            print(" ".join(msgs))
        elif args.cmd == "pay":
            print(core.record_payment(conn, args.invoice, args.amount, args.note, args.date or on))
        elif args.cmd == "dispute":
            print(core.mark_disputed(conn, args.invoice, args.note, on))
        elif args.cmd == "usage":
            import json
            u = core.read_usage(conn)
            print(f"File: {core.usage_path(conn)}")
            print(json.dumps(u, indent=2))
            print(f"Promise logged 7+ days after first import: {'yes' if core.promise_after_week(u) else 'not yet'}")
        elif args.cmd == "share-stats":
            from . import share
            return share.run(conn, on, assume_yes=args.yes, dry_run=args.dry_run)
        elif args.cmd == "history":
            rows = core.history(conn, args.invoice)
            if not rows:
                print("No touches logged yet.")
            for r in rows:
                bits = [r["on_date"], r["kind"]]
                if r["tone"]:
                    bits.append(r["tone"])
                if r["channel"]:
                    bits.append(f"via {r['channel']}")
                if r["promise_date"]:
                    bits.append(f"promise {r['promise_date']}")
                if r["note"]:
                    bits.append(f'"{r["note"]}"')
                print("  ".join(bits))
        elif args.cmd == "digest":
            print(core.render_digest(conn, on))
        elif args.cmd == "where":
            print(args.db or core.default_db_path())
    except (core.NotFound, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
