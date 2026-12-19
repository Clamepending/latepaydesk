"""Late Pay Desk core: storage, CSV import, aging, tone ladder, promises, digest.

Everything here is local. Nothing in this package sends email or moves money.
"""

from __future__ import annotations

import csv
import io
import os
import re
import sqlite3
import sys
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

APP_NAME = "latepaydesk"
TONES = ("friendly", "firm", "final")
COOLDOWN_DAYS = 7  # wait this long after any touch before suggesting the next one
DEFAULT_TERMS_DAYS = 30  # used when a row has an issue date but no due date
BUCKETS = ("current", "1-30", "31-60", "61-90", "90+")
OPEN_STATUSES = ("open", "disputed")  # money still owed

# ---------------------------------------------------------------------------
# Paths and "today"
# ---------------------------------------------------------------------------


def data_dir() -> Path:
    """Per-user config directory. Override with LATEPAYDESK_HOME."""
    env = os.environ.get("LATEPAYDESK_HOME")
    if env:
        return Path(env).expanduser()
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / APP_NAME


def default_db_path() -> Path:
    return data_dir() / "latepaydesk.sqlite3"


LEGACY_APP_NAME = "dunning-desk"  # the pre-release name of this tool


def legacy_data_note() -> str | None:
    """One-time hint if data from the pre-release name exists and the new folder does not.

    Nothing is moved automatically. Returns None when there is nothing to say.
    """
    if os.environ.get("LATEPAYDESK_HOME"):
        return None
    new = data_dir()
    old = new.parent / LEGACY_APP_NAME
    old_db = old / f"{LEGACY_APP_NAME}.sqlite3"
    if new.exists() or not old_db.exists():
        return None
    return (
        f"Note: found data from the earlier name in {old}.\n"
        f"To keep using it, move it once:\n"
        f"  mkdir -p \"{new}\" && cp \"{old_db}\" \"{new / 'latepaydesk.sqlite3'}\"\n"
        f"  (and usage.json too, if present). This note stops once {new} exists."
    )


def today() -> date:
    """Today's date. LATEPAYDESK_TODAY=YYYY-MM-DD pins it (demos and tests)."""
    env = os.environ.get("LATEPAYDESK_TODAY")
    return parse_date(env) if env else date.today()


# ---------------------------------------------------------------------------
# Parsing helpers
# ---------------------------------------------------------------------------

_DATE_FORMATS = (
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%d %b %Y",
    "%d %B %Y",
    "%b %d %Y",
    "%B %d %Y",
    "%b %d, %Y",
    "%B %d, %Y",
)


def parse_date(raw: str) -> date:
    s = (raw or "").strip()
    if not s:
        raise ValueError("date is empty")
    if re.match(r"^\d{4}-\d{2}-\d{2}[T ]", s):
        s = s[:10]
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    if re.match(r"^\d{4}[-/]\d{1,2}[-/]\d{1,2}$", s):
        raise ValueError(f"'{raw}' is not a real calendar date")
    if re.match(r"^\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}$", s):
        raise ValueError(
            f"'{raw}' is ambiguous (day/month or month/day?). Use YYYY-MM-DD"
        )
    raise ValueError(f"'{raw}' is not a date Late Pay Desk understands. Use YYYY-MM-DD")


ZERO_DECIMAL_CURRENCIES = {"JPY", "KRW", "VND", "CLP", "ISK", "UGX", "XAF", "XOF"}
# Longest symbols first so "A$" wins over "$".
SYMBOLS = (
    ("NZ$", "NZD"),
    ("A$", "AUD"),
    ("C$", "CAD"),
    ("US$", "USD"),
    ("R$", "BRL"),
    ("$", "USD"),
    ("€", "EUR"),
    ("£", "GBP"),
    ("¥", "JPY"),
    ("₹", "INR"),
)
DISPLAY_SYMBOL = {"USD": "$", "EUR": "€", "GBP": "£", "JPY": "¥", "INR": "₹"}


def minor_exponent(currency: str) -> int:
    return 0 if currency in ZERO_DECIMAL_CURRENCIES else 2


def normalize_currency(raw: str) -> str | None:
    s = (raw or "").strip().upper()
    if not s:
        return None
    for sym, code in SYMBOLS:
        if s == sym:
            return code
    if not re.fullmatch(r"[A-Z]{3}", s):
        raise ValueError(f"currency '{raw}' should be a 3-letter code like USD or EUR")
    return s


def parse_amount(raw: str, currency: str | None) -> tuple[int, str | None]:
    """Parse an amount string into (minor units, currency detected in the string).

    Handles "$1,250.00", "1250", "EUR 900", "1.250,50", "1 250,50".
    A single comma with 3 digits after it ("1,250") is read as a thousands separator.
    """
    s = (raw or "").strip()
    if not s:
        raise ValueError("amount is empty")
    found: str | None = None
    code = re.search(r"\b([A-Z]{3})\b", s)
    if code:
        found = code.group(1)
        s = s.replace(code.group(0), "")
    else:
        for sym, c in SYMBOLS:
            if sym in s:
                found = c
                s = s.replace(sym, "")
                break
    if currency and found and found != currency:
        raise ValueError(f"amount '{raw}' looks like {found} but currency column says {currency}")
    cur = currency or found
    s = s.replace(" ", "").replace(" ", "").replace("'", "")
    if s.startswith("-") or s.startswith("("):
        raise ValueError(f"amount '{raw}' is negative; record credits separately")
    if not re.fullmatch(r"[\d.,]+", s):
        raise ValueError(f"amount '{raw}' is not a number")
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):  # 1.250,50
            s = s.replace(".", "").replace(",", ".")
        else:  # 1,250.50
            s = s.replace(",", "")
    elif "," in s:
        if re.fullmatch(r"\d{1,3}(,\d{3})+", s):
            s = s.replace(",", "")
        elif re.fullmatch(r"\d+,\d{1,2}", s):
            s = s.replace(",", ".")
        else:
            raise ValueError(f"amount '{raw}' is ambiguous; write it like 1250.00")
    elif s.count(".") > 1:
        if re.fullmatch(r"\d{1,3}(\.\d{3})+", s):
            s = s.replace(".", "")
        else:
            raise ValueError(f"amount '{raw}' is not a number")
    try:
        value = Decimal(s)
    except InvalidOperation:
        raise ValueError(f"amount '{raw}' is not a number") from None
    if value <= 0:
        raise ValueError(f"amount '{raw}' must be more than zero")
    exp = minor_exponent(cur or "USD")
    scaled = value * (10**exp)
    if scaled != scaled.to_integral_value():
        raise ValueError(f"amount '{raw}' has too many decimal places for {cur or 'this currency'}")
    return int(scaled), found


def format_money(minor: int, currency: str) -> str:
    exp = minor_exponent(currency)
    major = Decimal(minor) / (10**exp)
    num = f"{major:,.{exp}f}"
    sym = DISPLAY_SYMBOL.get(currency)
    return f"{sym}{num}" if sym else f"{num} {currency}"


_STATUS_ALIASES = {
    "": "open",
    "open": "open",
    "unpaid": "open",
    "sent": "open",
    "outstanding": "open",
    "overdue": "open",
    "due": "open",
    "paid": "paid",
    "settled": "paid",
    "disputed": "disputed",
    "dispute": "disputed",
    "on hold": "disputed",
    "void": "void",
    "cancelled": "void",
    "canceled": "void",
    "written off": "void",
}


def normalize_status(raw: str) -> str:
    s = (raw or "").strip().lower()
    if s not in _STATUS_ALIASES:
        raise ValueError(f"status '{raw}' is not one of open, paid, disputed, void")
    return _STATUS_ALIASES[s]


# ---------------------------------------------------------------------------
# Storage
# ---------------------------------------------------------------------------

SCHEMA = """
CREATE TABLE IF NOT EXISTS invoices (
    invoice_no   TEXT PRIMARY KEY COLLATE NOCASE,
    client       TEXT NOT NULL,
    email        TEXT,
    amount_minor INTEGER NOT NULL,
    currency     TEXT NOT NULL,
    issued       TEXT NOT NULL,
    due          TEXT NOT NULL,
    status       TEXT NOT NULL DEFAULT 'open',
    promise_date TEXT,
    paid_on      TEXT,
    created_at   TEXT NOT NULL,
    updated_at   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS touches (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_no   TEXT NOT NULL COLLATE NOCASE REFERENCES invoices(invoice_no),
    on_date      TEXT NOT NULL,
    kind         TEXT NOT NULL,   -- reminder | note | promise | status
    tone         TEXT,            -- friendly | firm | final (reminders only)
    channel      TEXT,
    note         TEXT,
    promise_date TEXT,
    created_at   TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS touches_by_invoice ON touches(invoice_no);
CREATE TABLE IF NOT EXISTS payments (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_no   TEXT NOT NULL COLLATE NOCASE REFERENCES invoices(invoice_no),
    on_date      TEXT NOT NULL,
    amount_minor INTEGER NOT NULL,
    note         TEXT,
    created_at   TEXT NOT NULL
);
"""


def connect(db_path: str | Path | None = None) -> sqlite3.Connection:
    path = Path(db_path) if db_path else default_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class NotFound(LookupError):
    pass


def _get_invoice_row(conn: sqlite3.Connection, invoice_no: str) -> sqlite3.Row:
    row = conn.execute(
        "SELECT * FROM invoices WHERE invoice_no = ?", (invoice_no.strip(),)
    ).fetchone()
    if row is None:
        raise NotFound(f"No invoice '{invoice_no}'. Import it first or check the number.")
    return row


# ---------------------------------------------------------------------------
# CSV import
# ---------------------------------------------------------------------------

REQUIRED_COLUMNS = ("client", "invoice_no", "amount", "issued", "due")
OPTIONAL_COLUMNS = ("email", "currency", "status")
_HEADER_ALIASES = {
    "invoice": "invoice_no",
    "invoice #": "invoice_no",
    "invoice number": "invoice_no",
    "invoice_number": "invoice_no",
    "number": "invoice_no",
    "client name": "client",
    "customer": "client",
    "issue date": "issued",
    "issued_on": "issued",
    "date": "issued",
    "due date": "due",
    "due_date": "due",
    "total": "amount",
}


@dataclass
class ImportResult:
    added: int = 0
    updated: int = 0
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _norm_header(h: str) -> str:
    h = (h or "").strip().lower()
    return _HEADER_ALIASES.get(h, h.replace(" ", "_"))


def import_csv_text(
    conn: sqlite3.Connection,
    text: str,
    default_currency: str = "USD",
    on_date: date | None = None,
) -> ImportResult:
    """Import invoices from CSV text. Good rows are saved; bad rows are reported.

    Re-importing an invoice number updates it and keeps its touch history.
    """
    on_date = on_date or today()
    res = ImportResult()
    text = text.lstrip("﻿")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        res.errors.append("The CSV is empty.")
        return res
    headers = {_norm_header(h): h for h in reader.fieldnames if h is not None}
    missing = [c for c in REQUIRED_COLUMNS if c not in headers]
    if missing:
        res.errors.append(
            "Missing column(s): " + ", ".join(missing)
            + ". Expected: client, email, invoice_no, amount, currency, issued, due, status"
        )
        return res
    extra = [h for k, h in headers.items() if k not in REQUIRED_COLUMNS + OPTIONAL_COLUMNS]
    if extra:
        res.warnings.append("Ignored column(s): " + ", ".join(extra))

    seen: set[str] = set()
    for line_no, raw in enumerate(reader, start=2):
        row = {k: (raw.get(h) or "").strip() for k, h in headers.items()}
        if not any(row.values()):
            continue
        where = f"Line {line_no}"
        try:
            inv = row["invoice_no"]
            if not inv:
                raise ValueError("invoice_no is empty")
            where = f"Line {line_no} ({inv})"
            if inv.lower() in seen:
                raise ValueError("duplicate invoice_no in this file; kept the first one")
            client = row["client"]
            if not client:
                raise ValueError("client is empty")
            currency_col = normalize_currency(row.get("currency", ""))
            amount_minor, found = parse_amount(row["amount"], currency_col)
            currency = currency_col or found or default_currency.upper()
            if not currency_col and not found:
                # Scale with the default currency's decimals (matters for JPY and friends).
                amount_minor, _ = parse_amount(row["amount"], currency)
            issued = parse_date(row["issued"])
            if row["due"]:
                due = parse_date(row["due"])
            else:
                due = issued + timedelta(days=DEFAULT_TERMS_DAYS)
                res.warnings.append(f"{where}: no due date, assumed net {DEFAULT_TERMS_DAYS} ({due.isoformat()})")
            if due < issued:
                raise ValueError(f"due date {due} is before issue date {issued}")
            status = normalize_status(row.get("status", ""))
            email = row.get("email", "")
            if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
                res.warnings.append(f"{where}: email '{email}' looks wrong; drafts will leave To blank")
                email = ""
        except ValueError as exc:
            res.errors.append(f"{where}: {exc}")
            continue
        seen.add(inv.lower())

        existing = conn.execute("SELECT * FROM invoices WHERE invoice_no = ?", (inv,)).fetchone()
        paid_on = None
        if status == "paid" and existing:
            # Became paid since the last import: today is the best guess. A brand-new row that
            # arrives already paid gets no paid date (we do not know it).
            paid_on = existing["paid_on"] or on_date.isoformat()
        if existing:
            conn.execute(
                """UPDATE invoices SET client=?, email=?, amount_minor=?, currency=?, issued=?, due=?,
                   status=?, paid_on=?, updated_at=? WHERE invoice_no=?""",
                (client, email or None, amount_minor, currency, issued.isoformat(), due.isoformat(),
                 status, paid_on, _now(), inv),
            )
            res.updated += 1
        else:
            conn.execute(
                """INSERT INTO invoices (invoice_no, client, email, amount_minor, currency, issued, due,
                   status, paid_on, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (inv, client, email or None, amount_minor, currency, issued.isoformat(), due.isoformat(),
                 status, paid_on, _now(), _now()),
            )
            res.added += 1
    conn.commit()
    if res.added or res.updated:
        track(conn, "import", on_date)
    return res


def import_csv_file(conn: sqlite3.Connection, path: str | Path, **kw) -> ImportResult:
    p = Path(path).expanduser()
    if not p.exists():
        r = ImportResult()
        r.errors.append(f"File not found: {p}")
        return r
    return import_csv_text(conn, p.read_text(encoding="utf-8-sig"), **kw)


# ---------------------------------------------------------------------------
# Views, aging, ladder
# ---------------------------------------------------------------------------


def bucket_for(days_overdue: int) -> str:
    if days_overdue <= 0:
        return "current"
    if days_overdue <= 30:
        return "1-30"
    if days_overdue <= 60:
        return "31-60"
    if days_overdue <= 90:
        return "61-90"
    return "90+"


@dataclass
class Invoice:
    invoice_no: str
    client: str
    email: str | None
    amount_minor: int
    currency: str
    issued: date
    due: date
    status: str
    promise_date: date | None
    paid_on: date | None
    days_overdue: int
    reminders_sent: int = 0
    last_touch: date | None = None
    last_reminder: date | None = None
    last_reminder_tone: str | None = None
    touch_count: int = 0
    paid_minor: int = 0  # partial payments received so far
    last_payment: date | None = None
    last_touch_kind: str | None = None
    dispute_note: str | None = None

    @property
    def balance_minor(self) -> int:
        return max(self.amount_minor - self.paid_minor, 0)

    @property
    def amount(self) -> str:
        """The outstanding balance (what is still owed)."""
        return format_money(self.balance_minor, self.currency)

    @property
    def total(self) -> str:
        return format_money(self.amount_minor, self.currency)

    @property
    def is_partial(self) -> bool:
        return 0 < self.paid_minor < self.amount_minor

    @property
    def bucket(self) -> str:
        return bucket_for(self.days_overdue)

    def promise_missed(self, on: date) -> bool:
        return self.status == "open" and self.promise_date is not None and self.promise_date < on

    def snoozed(self, on: date) -> bool:
        return self.status == "open" and self.promise_date is not None and self.promise_date >= on


def _d(s: str | None) -> date | None:
    return date.fromisoformat(s) if s else None


def load_invoices(conn: sqlite3.Connection, on: date | None = None, statuses=None) -> list[Invoice]:
    on = on or today()
    rows = conn.execute("SELECT * FROM invoices ORDER BY due, invoice_no").fetchall()
    out = []
    for r in rows:
        if statuses and r["status"] not in statuses:
            continue
        due = date.fromisoformat(r["due"])
        inv = Invoice(
            invoice_no=r["invoice_no"], client=r["client"], email=r["email"],
            amount_minor=r["amount_minor"], currency=r["currency"],
            issued=date.fromisoformat(r["issued"]), due=due, status=r["status"],
            promise_date=_d(r["promise_date"]), paid_on=_d(r["paid_on"]),
            days_overdue=(on - due).days,
        )
        touches = conn.execute(
            "SELECT * FROM touches WHERE invoice_no = ? AND on_date <= ? ORDER BY on_date, id",
            (inv.invoice_no, on.isoformat()),
        ).fetchall()
        paid_sum, last_pay = conn.execute(
            "SELECT COALESCE(SUM(amount_minor), 0), MAX(on_date) FROM payments WHERE invoice_no = ? AND on_date <= ?",
            (inv.invoice_no, on.isoformat()),
        ).fetchone()
        inv.paid_minor, inv.last_payment = paid_sum, _d(last_pay)
        inv.touch_count = len(touches)
        if inv.status == "disputed":
            for t in reversed(touches):
                if t["kind"] == "status" and (t["note"] or "").startswith("status -> disputed"):
                    inv.dispute_note = (t["note"].split(": ", 1)[1] if ": " in t["note"] else None)
                    break
        for t in touches:
            td = date.fromisoformat(t["on_date"])
            if t["kind"] != "status":
                inv.last_touch = td
                inv.last_touch_kind = t["kind"]
            if t["kind"] == "reminder":
                inv.reminders_sent += 1
                inv.last_reminder = td
                inv.last_reminder_tone = t["tone"]
        out.append(inv)
    return out


def get_invoice(conn: sqlite3.Connection, invoice_no: str, on: date | None = None) -> Invoice:
    row = _get_invoice_row(conn, invoice_no)
    for inv in load_invoices(conn, on):
        if inv.invoice_no == row["invoice_no"]:
            return inv
    raise NotFound(invoice_no)  # pragma: no cover


def age_rung(days_overdue: int) -> int:
    """0 friendly (up to 21 days late), 1 firm (22-45), 2 final (46+)."""
    if days_overdue <= 21:
        return 0
    if days_overdue <= 45:
        return 1
    return 2


def suggest_tone(inv: Invoice, on: date) -> tuple[str, str]:
    """Pick the next rung of the tone ladder and explain why.

    Rules:
    - The rung is the higher of "how late it is" and "how many reminders were sent".
    - A missed promise-to-pay bumps it up one rung.
    - Never jump to final without at least one earlier reminder.
    """
    by_age = age_rung(inv.days_overdue)
    by_touches = min(inv.reminders_sent, 2)
    step = max(by_age, by_touches)
    why = []
    if inv.days_overdue > 0:
        why.append(f"{inv.days_overdue} days overdue")
    else:
        why.append("not overdue yet" if inv.days_overdue < 0 else "due today")
    if inv.reminders_sent:
        why.append(f"{inv.reminders_sent} reminder(s) already sent (last: {inv.last_reminder_tone} on {inv.last_reminder})")
    else:
        why.append("no reminders sent yet")
    if inv.promise_missed(on):
        step += 1
        why.append(f"promised to pay by {inv.promise_date} and has not")
    cap = 1 if inv.reminders_sent == 0 else 2
    if step > cap:
        why.append("capped at firm because final needs an earlier reminder first")
    step = min(step, cap, 2)
    return TONES[step], "; ".join(why)


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------


@dataclass
class Action:
    invoice: Invoice
    tone: str
    reason: str
    priority: tuple


@dataclass
class Waiting:
    invoice: Invoice
    reason: str


def next_actions(conn: sqlite3.Connection, on: date | None = None) -> tuple[list[Action], list[Waiting]]:
    """Who to chase today (ranked) and who is deliberately on hold."""
    on = on or today()
    todo: list[Action] = []
    waiting: list[Waiting] = []
    for inv in load_invoices(conn, on, statuses=OPEN_STATUSES):
        if inv.status == "disputed":
            if inv.days_overdue > 0:
                waiting.append(Waiting(inv, "disputed: ladder paused until you resolve it"))
            continue
        if inv.days_overdue <= 0:
            continue
        if inv.snoozed(on):
            waiting.append(Waiting(inv, f"snoozed: promised to pay by {inv.promise_date}"))
            continue
        # A missed promise skips the cooldown: chase the day after the promised date.
        fresh_miss = inv.promise_missed(on) and inv.last_touch and inv.last_touch <= inv.promise_date
        if inv.last_touch and (on - inv.last_touch).days < COOLDOWN_DAYS and not fresh_miss:
            nxt = inv.last_touch + timedelta(days=COOLDOWN_DAYS)
            what = {"payment": "part payment received", "promise": "promise logged",
                    "reminder": "reminder sent"}.get(inv.last_touch_kind, "touched")
            waiting.append(Waiting(inv, f"{what} {inv.last_touch}; give it until {nxt}"))
            continue
        tone, reason = suggest_tone(inv, on)
        prio = (inv.promise_missed(on), TONES.index(tone), inv.days_overdue, inv.balance_minor)
        todo.append(Action(inv, tone, reason, prio))
    todo.sort(key=lambda a: a.priority, reverse=True)
    return todo, waiting


def overdue(conn: sqlite3.Connection, on: date | None = None, min_days: int = 1) -> list[Invoice]:
    on = on or today()
    invs = [i for i in load_invoices(conn, on, statuses=OPEN_STATUSES) if i.days_overdue >= min_days]
    invs.sort(key=lambda i: (i.days_overdue, i.balance_minor), reverse=True)
    return invs


@dataclass
class AgingRow:
    client: str
    currency: str
    buckets: dict[str, int]
    count: int

    @property
    def total(self) -> int:
        return sum(self.buckets.values())


def aging(conn: sqlite3.Connection, on: date | None = None) -> tuple[list[AgingRow], dict[str, dict[str, int]]]:
    """Per-client rows and per-currency bucket totals of outstanding balances on OPEN invoices.

    Disputed invoices are kept out of the buckets and reported separately (see disputed()).
    """
    on = on or today()
    rows: dict[tuple[str, str], AgingRow] = {}
    totals: dict[str, dict[str, int]] = {}
    for inv in load_invoices(conn, on, statuses=("open",)):
        key = (inv.client, inv.currency)
        r = rows.setdefault(key, AgingRow(inv.client, inv.currency, {b: 0 for b in BUCKETS}, 0))
        r.buckets[inv.bucket] += inv.balance_minor
        r.count += 1
        t = totals.setdefault(inv.currency, {b: 0 for b in BUCKETS})
        t[inv.bucket] += inv.balance_minor
    ordered = sorted(rows.values(), key=lambda r: (r.currency, -r.total, r.client))
    return ordered, totals


# ---------------------------------------------------------------------------
# Drafts
# ---------------------------------------------------------------------------


@dataclass
class Draft:
    invoice_no: str
    to: str
    tone: str
    reason: str
    subject: str
    body: str

    def as_text(self) -> str:
        return (
            f"To: {self.to or '(no email on file)'}\n"
            f"Subject: {self.subject}\n\n{self.body}\n"
        )


def _fmt(d: date) -> str:
    return f"{d:%B} {d.day}, {d.year}"


def draft_reminder(
    conn: sqlite3.Connection,
    invoice_no: str,
    on: date | None = None,
    sender: str | None = None,
    tone: str | None = None,
) -> Draft:
    """Build a reminder at the right rung. Returns text only; nothing is sent."""
    on = on or today()
    inv = get_invoice(conn, invoice_no, on)
    if inv.status == "paid":
        raise ValueError(f"{inv.invoice_no} is marked paid. Nothing to chase.")
    if inv.status == "void":
        raise ValueError(f"{inv.invoice_no} is void. Nothing to chase.")
    if inv.status == "disputed":
        raise ValueError(
            f"{inv.invoice_no} is disputed, so the reminder ladder is paused. "
            "Resolve the dispute, then reopen it with: log --reopen"
        )
    auto_tone, reason = suggest_tone(inv, on)
    if tone:
        if tone not in TONES:
            raise ValueError(f"tone must be one of {', '.join(TONES)}")
        reason = f"you asked for {tone} (ladder suggests {auto_tone}: {reason})"
    else:
        tone = auto_tone
    sign = sender or os.environ.get("LATEPAYDESK_SENDER") or "[Your name]"
    no, amt = inv.invoice_no, inv.amount
    due, d = _fmt(inv.due), inv.days_overdue
    promise_line = ""
    if inv.promise_missed(on):
        promise_line = (
            f"When we last spoke you expected payment by {_fmt(inv.promise_date)}, "
            "but I haven't received it yet.\n\n"
        )
    if inv.is_partial:
        ref = f"the remaining balance of {amt} on invoice {no} ({inv.total} total)"
        partial_line = (f"Thank you for the {format_money(inv.paid_minor, inv.currency)} received "
                        f"on {_fmt(inv.last_payment)}. ")
    else:
        ref = f"invoice {no} for {amt}"
        partial_line = ""
    last_line = f" I last wrote about it on {_fmt(inv.last_reminder)}." if inv.last_reminder else ""

    if tone == "friendly":
        if d > 0:
            subject = f"Quick reminder: invoice {no} ({amt}) was due {due}"
            status_line = f"{ref} was due on {due}"
        elif d == 0:
            subject = f"Invoice {no} ({amt}) is due today"
            status_line = f"{ref} is due today"
        else:
            subject = f"Heads up: invoice {no} ({amt}) is due {due}"
            status_line = f"{ref} is due on {due}"
        body = (
            f"Hi,\n\n"
            f"I hope all is well. {partial_line}Just a quick note that {status_line}.\n\n"
            f"{promise_line}"
            f"If payment is already on its way, thank you, and please ignore this. "
            f"If you need another copy of the invoice or anything is unclear, just reply here.\n\n"
            f"Thanks,\n{sign}"
        )
    elif tone == "firm":
        reply_by = _fmt(on + timedelta(days=5))
        subject = f"Invoice {no} ({amt}) is {d} days overdue"
        body = (
            f"Hi,\n\n"
            f"{partial_line}I'm following up on {ref}, which was due on {due} "
            f"and is now {d} days overdue.{last_line}\n\n"
            f"{promise_line}"
            f"Could you confirm by {reply_by} when payment will be made? "
            f"If there is a problem with the invoice, let me know and we can sort it out.\n\n"
            f"Thank you,\n{sign}"
        )
    else:
        pay_by = _fmt(on + timedelta(days=7))
        times = inv.reminders_sent
        subject = f"Final notice: invoice {no} ({amt}), {d} days overdue"
        body = (
            f"Hi,\n\n"
            f"{partial_line}This is my final reminder about {ref}, due on {due} "
            f"and now {d} days overdue. I have followed up {times} time{'s' if times != 1 else ''} so far."
            f"{last_line}\n\n"
            f"{promise_line}"
            f"Please arrange payment by {pay_by}. If I don't hear from you by then, "
            f"I will pause any further work and look at other ways to recover the balance.\n\n"
            f"If something is holding this up, reply and we can agree a payment plan.\n\n"
            f"Regards,\n{sign}"
        )
    return Draft(inv.invoice_no, inv.email or "", tone, reason, subject, body)


# ---------------------------------------------------------------------------
# Touches, promises, status
# ---------------------------------------------------------------------------


def log_touch(
    conn: sqlite3.Connection,
    invoice_no: str,
    note: str | None = None,
    sent_tone: str | None = None,
    channel: str | None = None,
    promise: date | None = None,
    on: date | None = None,
) -> str:
    """Record a touch. sent_tone marks it as a reminder you sent; promise snoozes until that date."""
    on = on or today()
    row = _get_invoice_row(conn, invoice_no)
    no = row["invoice_no"]
    if sent_tone and sent_tone not in TONES:
        raise ValueError(f"sent tone must be one of {', '.join(TONES)}")
    if promise is not None:
        if row["status"] != "open":
            raise ValueError(f"{no} is {row['status']}; a promise-to-pay only applies to open invoices")
        if promise < on:
            raise ValueError(f"promise date {promise} is in the past (today is {on})")
    if not (note or sent_tone or promise):
        raise ValueError("Nothing to log. Add --note, --sent or --promise.")
    msgs = []
    if sent_tone:
        conn.execute(
            "INSERT INTO touches (invoice_no, on_date, kind, tone, channel, note, created_at) VALUES (?,?,?,?,?,?,?)",
            (no, on.isoformat(), "reminder", sent_tone, channel or "email", note, _now()),
        )
        msgs.append(f"Logged {sent_tone} reminder for {no} on {on}.")
    if promise is not None:
        conn.execute(
            "INSERT INTO touches (invoice_no, on_date, kind, channel, note, promise_date, created_at) VALUES (?,?,?,?,?,?,?)",
            (no, on.isoformat(), "promise", channel, None if sent_tone else note, promise.isoformat(), _now()),
        )
        conn.execute("UPDATE invoices SET promise_date=?, updated_at=? WHERE invoice_no=?",
                     (promise.isoformat(), _now(), no))
        track(conn, "promise", today())  # real logging date, even when --date backdates the touch
        msgs.append(f"Promise to pay by {promise} recorded. {no} is snoozed until then and comes back on {promise + timedelta(days=1)} if still unpaid.")
    if note and not sent_tone and promise is None:
        conn.execute(
            "INSERT INTO touches (invoice_no, on_date, kind, channel, note, created_at) VALUES (?,?,?,?,?,?)",
            (no, on.isoformat(), "note", channel, note, _now()),
        )
        msgs.append(f"Note added to {no}.")
    conn.commit()
    return " ".join(msgs)


def set_promise(conn, invoice_no: str, promise: date, note: str | None = None, on: date | None = None) -> str:
    return log_touch(conn, invoice_no, note=note, promise=promise, on=on)


def set_status(conn: sqlite3.Connection, invoice_no: str, status: str, note: str | None = None,
               on: date | None = None) -> str:
    on = on or today()
    status = normalize_status(status)
    row = _get_invoice_row(conn, invoice_no)
    no = row["invoice_no"]
    paid_on = on.isoformat() if status == "paid" else None
    promise = row["promise_date"] if status == "open" else None
    conn.execute("UPDATE invoices SET status=?, paid_on=?, promise_date=?, updated_at=? WHERE invoice_no=?",
                 (status, paid_on, promise, _now(), no))
    conn.execute(
        "INSERT INTO touches (invoice_no, on_date, kind, note, created_at) VALUES (?,?,?,?,?)",
        (no, on.isoformat(), "status", f"status -> {status}" + (f": {note}" if note else ""), _now()),
    )
    conn.commit()
    return {
        "paid": f"{no} marked paid on {on}. The ladder stops.",
        "disputed": f"{no} marked disputed. The ladder is paused until you reopen it.",
        "open": f"{no} is open again and back on the ladder.",
        "void": f"{no} voided. It no longer counts as owed.",
    }[status]


def record_payment(conn: sqlite3.Connection, invoice_no: str, amount: str, note: str | None = None,
                   on: date | None = None) -> str:
    """Record money received. A partial payment lowers the balance; the final one marks it paid."""
    on = on or today()
    inv = get_invoice(conn, invoice_no, on)
    if inv.status in ("paid", "void"):
        raise ValueError(f"{inv.invoice_no} is already {inv.status}")
    minor, _ = parse_amount(amount, inv.currency)
    if minor > inv.balance_minor:
        raise ValueError(
            f"{format_money(minor, inv.currency)} is more than the {inv.amount} still owed on {inv.invoice_no}"
        )
    conn.execute(
        "INSERT INTO payments (invoice_no, on_date, amount_minor, note, created_at) VALUES (?,?,?,?,?)",
        (inv.invoice_no, on.isoformat(), minor, note, _now()),
    )
    conn.execute(
        "INSERT INTO touches (invoice_no, on_date, kind, note, created_at) VALUES (?,?,?,?,?)",
        (inv.invoice_no, on.isoformat(), "payment",
         f"received {format_money(minor, inv.currency)}" + (f": {note}" if note else ""), _now()),
    )
    conn.commit()
    left = inv.balance_minor - minor
    track(conn, "payment", today())
    if left == 0:
        set_status(conn, inv.invoice_no, "paid", note="paid in full", on=on)
        return f"Recorded {format_money(minor, inv.currency)} on {inv.invoice_no}. Paid in full; the ladder stops."
    return (f"Recorded {format_money(minor, inv.currency)} on {inv.invoice_no}. "
            f"{format_money(left, inv.currency)} of {inv.total} still owed.")


def mark_disputed(conn: sqlite3.Connection, invoice_no: str, note: str | None = None,
                  on: date | None = None) -> str:
    """Freeze an invoice: no chase drafts, shown separately in aging and the digest."""
    msg = set_status(conn, invoice_no, "disputed", note=note, on=on)
    track(conn, "dispute", on or today())
    return msg


# ---------------------------------------------------------------------------
# Local usage file (never sent on its own; see share.py for the opt-in ping)
# ---------------------------------------------------------------------------

USAGE_NOTE = ("Local only. Late Pay Desk never sends this file. The only thing that can leave your "
              "computer is the small anonymous summary shown by 'latepaydesk share-stats', and only "
              "after you type yes. Delete this file any time.")


def usage_path(conn: sqlite3.Connection) -> Path:
    db_file = conn.execute("PRAGMA database_list").fetchone()[2]
    return (Path(db_file).parent if db_file else data_dir()) / "usage.json"


def read_usage(conn: sqlite3.Connection) -> dict:
    import json

    p = usage_path(conn)
    if p.exists():
        try:
            return json.loads(p.read_text())
        except (ValueError, OSError):
            pass
    return {"_note": USAGE_NOTE, "first_import": None, "imports": 0, "promise_updates": [],
            "payments_logged": 0, "disputes_logged": 0}


def track(conn: sqlite3.Connection, event: str, on: date) -> None:
    import json

    u = read_usage(conn)
    d = on.isoformat()
    if event == "import":
        u["first_import"] = u.get("first_import") or d
        u["imports"] = u.get("imports", 0) + 1
    elif event == "promise":
        u.setdefault("promise_updates", []).append(d)
    elif event == "payment":
        u["payments_logged"] = u.get("payments_logged", 0) + 1
    elif event == "dispute":
        u["disputes_logged"] = u.get("disputes_logged", 0) + 1
    try:
        usage_path(conn).write_text(json.dumps(u, indent=2) + "\n")
    except OSError:
        pass  # usage tracking must never break the tool


def promise_after_week(u: dict) -> bool:
    """The activation signal: a promise update logged 7+ days after the first import."""
    if not u.get("first_import"):
        return False
    first = date.fromisoformat(u["first_import"])
    return any((date.fromisoformat(d) - first).days >= 7 for d in u.get("promise_updates", []))


def history(conn: sqlite3.Connection, invoice_no: str) -> list[sqlite3.Row]:
    row = _get_invoice_row(conn, invoice_no)
    return conn.execute("SELECT * FROM touches WHERE invoice_no=? ORDER BY on_date, id",
                        (row["invoice_no"],)).fetchall()


# ---------------------------------------------------------------------------
# Text rendering (shared by CLI and MCP)
# ---------------------------------------------------------------------------


def _money_by_currency(pairs) -> str:
    totals: dict[str, int] = {}
    for minor, cur in pairs:
        totals[cur] = totals.get(cur, 0) + minor
    if not totals:
        return format_money(0, "USD")
    return " + ".join(format_money(v, k) for k, v in sorted(totals.items()))


def owed_summary(conn, on: date | None = None) -> str:
    on = on or today()
    invs = load_invoices(conn, on, statuses=("open",))
    late = [i for i in invs if i.days_overdue > 0]
    out = (
        f"You are owed {_money_by_currency((i.balance_minor, i.currency) for i in invs)} "
        f"across {len(invs)} open invoice(s). "
        f"{_money_by_currency((i.balance_minor, i.currency) for i in late)} of it is overdue "
        f"({len(late)} invoice(s))."
    )
    disp = disputed(conn, on)
    if disp:
        out += (f" Another {_money_by_currency((i.balance_minor, i.currency) for i in disp)} "
                f"is disputed ({len(disp)} invoice(s)) and paused.")
    return out


def disputed(conn, on: date | None = None) -> list[Invoice]:
    return load_invoices(conn, on or today(), statuses=("disputed",))


def render_import(res: ImportResult) -> str:
    lines = [f"Imported: {res.added} new, {res.updated} updated, {len(res.errors)} skipped."]
    for e in res.errors:
        lines.append(f"  skipped  {e}")
    for w in res.warnings:
        lines.append(f"  note     {w}")
    return "\n".join(lines)


def _table(headers: list[str], rows: list[list[str]], right: set[int] = frozenset()) -> str:
    widths = [max(len(h), *(len(r[i]) for r in rows)) if rows else len(h) for i, h in enumerate(headers)]

    def fmt(cells):
        return "  ".join(c.rjust(w) if i in right else c.ljust(w) for i, (c, w) in enumerate(zip(cells, widths))).rstrip()

    out = [fmt(headers), fmt(["-" * w for w in widths])]
    out += [fmt(r) for r in rows]
    return "\n".join(out)


def render_aging(conn, on: date | None = None) -> str:
    on = on or today()
    rows, totals = aging(conn, on)
    disp = disputed(conn, on)
    if not rows and not disp:
        return "No open invoices. Nothing is owed to you right now."
    out = [f"Aging as of {on} (outstanding balance by days past due date)", ""]
    for cur in sorted(totals):
        cur_rows = [r for r in rows if r.currency == cur]
        table_rows = []
        for r in cur_rows:
            table_rows.append([r.client] + [format_money(r.buckets[b], cur) if r.buckets[b] else "-" for b in BUCKETS]
                              + [format_money(r.total, cur)])
        t = totals[cur]
        table_rows.append(["TOTAL " + cur] + [format_money(t[b], cur) if t[b] else "-" for b in BUCKETS]
                          + [format_money(sum(t.values()), cur)])
        out.append(_table(["Client", *BUCKETS, "Total"], table_rows, right=set(range(1, 7))))
        out.append("")
    partial = [i for i in load_invoices(conn, on, statuses=("open",)) if i.is_partial]
    if partial:
        out.append("Part-paid (balance shown above):")
        out.extend(f"  - {i.invoice_no} {i.client}: {format_money(i.paid_minor, i.currency)} of {i.total} "
                   f"received, {i.amount} left" for i in partial)
        out.append("")
    if disp:
        out.append("Disputed (frozen, not in the buckets above, not chased):")
        out.extend(f"  - {i.invoice_no} {i.client} {i.amount}, {max(i.days_overdue, 0)} days past due"
                   for i in disp)
        out.append("")
    out.append(owed_summary(conn, on))
    return "\n".join(out).rstrip()


def render_overdue(conn, on: date | None = None, min_days: int = 1) -> str:
    on = on or today()
    invs = overdue(conn, on, min_days)
    if not invs:
        return "Nothing is overdue. Nice."
    rows = []
    for i in invs:
        state = "DISPUTED (paused)" if i.status == "disputed" else i.status
        if i.snoozed(on):
            state = f"promised {i.promise_date}"
        elif i.promise_missed(on):
            state = f"MISSED promise {i.promise_date}"
        if i.is_partial:
            state += f", part-paid ({format_money(i.paid_minor, i.currency)} of {i.total})"
        rows.append([i.invoice_no, i.client, i.amount, str(i.due), str(i.days_overdue), str(i.reminders_sent), state])
    return _table(["Invoice", "Client", "Balance", "Due", "Days late", "Reminders", "State"], rows, right={2, 4, 5})


def render_next(conn, on: date | None = None, limit: int | None = None) -> str:
    on = on or today()
    todo, waiting = next_actions(conn, on)
    out = []
    if todo:
        out.append(f"Chase today ({on}):")
        for n, a in enumerate(todo[:limit] if limit else todo, 1):
            i = a.invoice
            out.append(f"{n}. {i.invoice_no}  {i.client}  {i.amount}  -> send {a.tone.upper()} reminder")
            out.append(f"   why: {a.reason}")
            out.append(f"   draft: latepaydesk draft {i.invoice_no}")
    else:
        out.append(f"Nobody to chase today ({on}).")
    if waiting:
        out.append("")
        out.append("On hold (not chasing on purpose):")
        for w in waiting:
            out.append(f"- {w.invoice.invoice_no}  {w.invoice.client}  {w.invoice.amount}: {w.reason}")
    return "\n".join(out)


def render_draft(d: Draft) -> str:
    return (
        f"Tone: {d.tone} ({d.reason})\n"
        f"{'=' * 60}\n"
        f"{d.as_text()}"
        f"{'=' * 60}\n"
        f"Late Pay Desk never sends email. Paste this into your own email.\n"
        f"After you send it, run: latepaydesk log {d.invoice_no} --sent {d.tone}"
    )


def render_digest(conn, on: date | None = None) -> str:
    on = on or today()
    monday = on - timedelta(days=on.weekday())
    invs = load_invoices(conn, on, statuses=OPEN_STATUSES)
    allinv = load_invoices(conn, on)
    out = [f"MONEY OWED: week of {_fmt(monday)} (as of {on:%a} {_fmt(on)})", ""]
    if not invs:
        out.append("Nothing is owed to you. Enjoy the week.")
    else:
        out.append(owed_summary(conn, on))
        _, totals = aging(conn, on)
        for cur, t in sorted(totals.items()):
            out.append(f"  {cur}: " + " | ".join(f"{b}: {format_money(t[b], cur)}" for b in BUCKETS))
        out.append("")

    week_end = on + timedelta(days=7)
    promises = [i for i in invs if i.status == "open" and i.promise_date and on <= i.promise_date <= week_end]
    missed = [i for i in invs if i.promise_missed(on)]
    due_soon = [i for i in invs if 0 <= -i.days_overdue <= 7 and i.status == "open"]
    paid = [i for i in allinv if i.status == "paid" and i.paid_on and (on - i.paid_on).days < 7 and i.paid_on <= on]
    disputed = [i for i in invs if i.status == "disputed"]

    def section(title, items, fn):
        out.append(f"{title}:")
        out.extend(f"  - {fn(i)}" for i in items) if items else out.append("  (none)")
        out.append("")

    section("Promises due in the next 7 days", promises,
            lambda i: f"{i.invoice_no} {i.client} {i.amount} by {i.promise_date}")
    section("Missed promises", missed,
            lambda i: f"{i.invoice_no} {i.client} {i.amount} promised {i.promise_date}")
    todo, _ = next_actions(conn, on)
    section("Chase today (top 3)", todo[:3],
            lambda a: f"{a.invoice.invoice_no} {a.invoice.client} {a.invoice.amount}: {a.tone} ({a.reason})")
    section("Coming due in the next 7 days", due_soon,
            lambda i: f"{i.invoice_no} {i.client} {i.amount} due {i.due}")
    section("Disputed (frozen, not chased, not in the totals above)", disputed,
            lambda i: f"{i.invoice_no} {i.client} {i.amount}" + (f": {i.dispute_note}" if i.dispute_note else ""))
    received = conn.execute(
        """SELECT p.invoice_no, p.on_date, p.amount_minor, i.currency, i.client FROM payments p
           JOIN invoices i ON i.invoice_no = p.invoice_no
           WHERE p.on_date > ? AND p.on_date <= ? ORDER BY p.on_date""",
        ((on - timedelta(days=7)).isoformat(), on.isoformat()),
    ).fetchall()
    section("Money received in the last 7 days", received,
            lambda r: f"{r['invoice_no']} {r['client']} {format_money(r['amount_minor'], r['currency'])} on {r['on_date']}")
    paid = [i for i in paid if i.invoice_no not in {r["invoice_no"] for r in received}]
    if paid:
        section("Marked paid in the last 7 days", paid, lambda i: f"{i.invoice_no} {i.client} {i.total} on {i.paid_on}")
    return "\n".join(out).rstrip()
