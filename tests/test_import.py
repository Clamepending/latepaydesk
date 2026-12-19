from datetime import date

import pytest

from latepaydesk import core
from conftest import HEADER, SAMPLE

ON = date(2026, 12, 18)


def imp(conn, rows, header=HEADER, **kw):
    return core.import_csv_text(conn, header + rows, on_date=ON, **kw)


@pytest.mark.parametrize(
    "amount,currency,minor,cur",
    [
        ("1250", "USD", 125000, "USD"),
        ('"$1,250.00"', "", 125000, "USD"),
        ('"1,250"', "USD", 125000, "USD"),
        ('"1.250,50"', "EUR", 125050, "EUR"),
        ('"1 250,50"', "EUR", 125050, "EUR"),
        ("€900", "", 90000, "EUR"),
        ("£12.5", "gbp", 1250, "GBP"),
        ("EUR 75", "", 7500, "EUR"),
        ('"¥45,000"', "JPY", 45000, "JPY"),
        ("A$99", "", 9900, "AUD"),
    ],
)
def test_currency_and_amount_formats(conn, amount, currency, minor, cur):
    res = imp(conn, f"Fictional,f@example.com,C-1,{amount},{currency},2026-11-01,2026-12-01,\n")
    assert not res.errors, res.errors
    inv = core.get_invoice(conn, "C-1", ON)
    assert (inv.amount_minor, inv.currency) == (minor, cur)


def test_default_currency_uses_its_decimals(conn):
    res = imp(conn, "Fictional,f@example.com,J-1,5000,,2026-11-01,2026-12-01,\n", default_currency="JPY")
    assert not res.errors
    inv = core.get_invoice(conn, "J-1", ON)
    assert inv.currency == "JPY" and inv.amount_minor == 5000 and inv.amount == "¥5,000"


@pytest.mark.parametrize(
    "amount,currency,msg",
    [
        ("€450", "USD", "looks like EUR"),
        ("100.5", "JPY", "too many decimal places"),
        ("12.345", "USD", "too many decimal places"),
        ("-20", "USD", "negative"),
        ("0", "USD", "more than zero"),
        ("abc", "USD", "not a number"),
        ('"1,25,0"', "USD", "ambiguous"),
        ("", "USD", "empty"),
        ("100", "DOLLARS", "3-letter code"),
    ],
)
def test_bad_amounts_are_skipped_with_reason(conn, amount, currency, msg):
    res = imp(conn, f"Fictional,f@example.com,B-1,{amount},{currency},2026-11-01,2026-12-01,\n")
    assert res.added == 0 and len(res.errors) == 1
    assert msg in res.errors[0] and "Line 2 (B-1)" in res.errors[0]


@pytest.mark.parametrize(
    "issued,expected",
    [("2026-11-01", date(2026, 11, 1)), ("2026/11/01", date(2026, 11, 1)),
     ('"Nov 1, 2026"', date(2026, 11, 1)), ("1 November 2026", date(2026, 11, 1)),
     ("2026-11-01T09:30:00", date(2026, 11, 1))],
)
def test_good_date_formats(conn, issued, expected):
    res = imp(conn, f"Fictional,f@example.com,D-1,10,USD,{issued},2026-12-01,\n")
    assert not res.errors, res.errors
    assert core.get_invoice(conn, "D-1", ON).issued == expected


@pytest.mark.parametrize(
    "issued,due,msg",
    [
        ("03/04/2026", "2026-12-01", "ambiguous"),
        ("2026-02-30", "2026-03-30", "not a real calendar date"),
        ("2026-11-01", "2026-13-01", "not a real calendar date"),
        ("yesterday", "2026-12-01", "Use YYYY-MM-DD"),
        ("", "2026-12-01", "empty"),
        ("2026-12-10", "2026-12-01", "before issue date"),
    ],
)
def test_bad_dates(conn, issued, due, msg):
    res = imp(conn, f"Fictional,f@example.com,D-1,10,USD,{issued},{due},\n")
    assert res.added == 0 and msg in res.errors[0]


def test_blank_due_means_net_30_with_warning(conn):
    res = imp(conn, "Fictional,f@example.com,N-1,10,USD,2026-11-15,,\n")
    assert res.added == 1 and any("net 30" in w for w in res.warnings)
    assert core.get_invoice(conn, "N-1", ON).due == date(2026, 12, 15)


def test_missing_columns(conn):
    res = core.import_csv_text(conn, "client,amount\nX,10\n", on_date=ON)
    assert res.added == 0 and "Missing column(s): invoice_no, issued, due" in res.errors[0]


def test_empty_file(conn):
    assert core.import_csv_text(conn, "", on_date=ON).errors == ["The CSV is empty."]


def test_bom_aliases_blank_rows_status_and_bad_email(conn):
    text = ("﻿Client,E-mail,Invoice #,Total,Currency,Issue Date,Due Date,Status\n"
            "Fictional,nope,H-1,10,USD,2026-11-01,2026-12-01,Unpaid\n"
            ",,,,,,,\n"
            "Fictional,f@example.com,H-2,10,USD,2026-11-01,2026-12-01,on hold\n"
            "Fictional,f@example.com,H-3,10,USD,2026-11-01,2026-12-01,maybe\n")
    res = core.import_csv_text(conn, text, on_date=ON)
    assert res.added == 2
    assert any("Ignored column(s): E-mail" in w for w in res.warnings)
    assert "status 'maybe'" in res.errors[0]
    assert core.get_invoice(conn, "H-1", ON).status == "open"
    assert core.get_invoice(conn, "H-2", ON).status == "disputed"


def test_duplicate_in_file_keeps_first(conn):
    res = imp(conn, "A,a@example.com,X-1,10,USD,2026-11-01,2026-12-01,\n"
                    "B,b@example.com,x-1,20,USD,2026-11-01,2026-12-01,\n")
    assert res.added == 1 and "duplicate" in res.errors[0]
    assert core.get_invoice(conn, "X-1", ON).client == "A"


def test_reimport_updates_and_keeps_history(conn):
    imp(conn, "A,a@example.com,R-1,10,USD,2026-11-01,2026-12-01,\n")
    core.log_touch(conn, "R-1", sent_tone="friendly", on=ON)
    res = imp(conn, "A,a@example.com,R-1,15,USD,2026-11-01,2026-12-01,paid\n")
    assert (res.added, res.updated) == (0, 1)
    inv = core.get_invoice(conn, "R-1", ON)
    assert inv.amount_minor == 1500 and inv.status == "paid" and inv.paid_on == ON
    assert inv.reminders_sent == 1


def test_sample_files(conn):
    res = core.import_csv_file(conn, SAMPLE / "invoices.csv", on_date=ON)
    assert (res.added, res.errors) == (10, [])
    messy = core.import_csv_file(conn, SAMPLE / "invoices_messy.csv", on_date=ON)
    assert messy.added == 2 and len(messy.errors) == 5


def test_missing_file(conn):
    assert "File not found" in core.import_csv_file(conn, "/nope/none.csv").errors[0]
