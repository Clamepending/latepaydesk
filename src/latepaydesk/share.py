"""Opt-in anonymous usage ping. OFF by default.

Nothing in Late Pay Desk sends data on its own. This module only runs when the
user types `latepaydesk share-stats`, and even then it shows the exact payload
and asks before sending. The payload has four fields and no invoice data:

    install_id               random id made the first time you agree to share
    days_since_first_import  whole days from your first import to today
    promise_updates          how many promise-to-pay updates you have logged
    last_promise_dates       the dates (YYYY-MM-DD) of the last 3 of those

No client names, emails, amounts, invoice numbers or notes are ever included.
"""

from __future__ import annotations

import json
import os
import sqlite3
import urllib.error
import urllib.request
import uuid
from datetime import date

from . import core

DEFAULT_ENDPOINT = "https://latepaydesk.vibe-research.net/api/ping"
FIELDS = ("install_id", "days_since_first_import", "promise_updates", "last_promise_dates")


def endpoint() -> str:
    return os.environ.get("LATEPAYDESK_PING_URL") or DEFAULT_ENDPOINT


def build_payload(u: dict, install_id: str, on: date) -> dict:
    first = u.get("first_import")
    days = (on - date.fromisoformat(first)).days if first else None
    promises = sorted(u.get("promise_updates") or [])
    return {
        "install_id": install_id,
        "days_since_first_import": days,
        "promise_updates": len(promises),
        "last_promise_dates": promises[-3:],
    }


def _save_install_id(conn: sqlite3.Connection, u: dict, install_id: str) -> None:
    u["install_id"] = install_id
    try:
        core.usage_path(conn).write_text(json.dumps(u, indent=2) + "\n")
    except OSError:
        pass


def send(payload: dict, url: str, timeout: float = 10.0) -> int:
    body = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=body, method="POST",
                                 headers={"Content-Type": "application/json",
                                          "User-Agent": "latepaydesk-cli"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (fixed https URL)
        return resp.status


def run(conn: sqlite3.Connection, on: date, assume_yes: bool = False, dry_run: bool = False,
        ask=input, out=print) -> int:
    u = core.read_usage(conn)
    if not u.get("first_import"):
        out("Nothing to share yet: import some invoices first.")
        return 0
    # The id is only stored once the user agrees, so a declined prompt leaves no trace.
    install_id = u.get("install_id") or uuid.uuid4().hex
    payload = build_payload(u, install_id, on)
    url = endpoint()
    out("share-stats sends ONE anonymous summary, and only if you say yes.")
    out("No invoice data: no client names, emails, amounts, invoice numbers or notes.")
    out(f"It would POST exactly this to {url}:")
    out("")
    out(json.dumps(payload, indent=2))
    out("")
    if dry_run:
        out("Dry run: nothing sent.")
        return 0
    if not assume_yes:
        try:
            answer = ask("Send it? Type yes to send, anything else to cancel: ")
        except EOFError:
            answer = ""
        if answer.strip().lower() not in ("y", "yes"):
            out("Cancelled. Nothing was sent.")
            return 0
    _save_install_id(conn, u, install_id)
    try:
        status = send(payload, url)
    except (urllib.error.URLError, OSError) as exc:
        out(f"Could not send ({exc}). Nothing else was tried.")
        return 1
    out(f"Sent (HTTP {status}). Thank you. Run it again whenever you like; it never runs on its own.")
    return 0
