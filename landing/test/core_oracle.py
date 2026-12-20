"""Reads JSON cases on stdin, answers with what src/latepaydesk/core.py says.

Used by landing/test/tools.test.js to check the browser tools against the CLI.
"""
import json
import sys
import tempfile
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from latepaydesk import core  # noqa: E402


def tone_case(c):
    on = date(2026, 12, 19)
    inv = core.Invoice("INV-1", "C", None, 100, "USD", on, on, "open",
                       date.fromisoformat(c["promise"]) if c.get("promise") else None, None,
                       c["days"], reminders_sent=c["sent"])
    return core.suggest_tone(inv, on)[0]


def draft_case(c, tmp):
    db = Path(tmp) / f"{c['id']}.sqlite3"
    conn = core.connect(db)
    on = date.fromisoformat(c["today"])
    csv = ("client,email,invoice_no,amount,currency,issued,due,status\n"
           f"Client,,{c['invoice']},{c['amount']},{c['currency']},2026-01-01,{c['due']},open\n")
    core.import_csv_text(conn, csv, on_date=on)
    if c.get("promise"):
        core.set_promise(conn, c["invoice"], date.fromisoformat(c["promise"]), on=date.fromisoformat(c["due"]))
    d = core.draft_reminder(conn, c["invoice"], on=on, sender=c["sender"], tone=c.get("tone"))
    conn.close()
    return {"tone": d.tone, "subject": d.subject, "body": d.body}


def main():
    req = json.load(sys.stdin)
    with tempfile.TemporaryDirectory() as tmp:
        out = {
            "tones": [tone_case(c) for c in req["tones"]],
            "drafts": [draft_case(c, tmp) for c in req["drafts"]],
            "money": [core.format_money(m, cur) for m, cur in req["money"]],
        }
    json.dump(out, sys.stdout)


main()
