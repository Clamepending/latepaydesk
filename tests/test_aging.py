from datetime import date

import pytest

from latepaydesk import core
from conftest import add


@pytest.mark.parametrize(
    "days,bucket",
    [(-5, "current"), (0, "current"), (1, "1-30"), (30, "1-30"), (31, "31-60"), (60, "31-60"),
     (61, "61-90"), (90, "61-90"), (91, "90+"), (400, "90+")],
)
def test_bucket_boundaries(days, bucket):
    assert core.bucket_for(days) == bucket


@pytest.mark.parametrize(
    "due,on,days,bucket",
    [
        # January 31 into a 28-day February: 30 days lands on March 2, not March 1/2/3 guesswork.
        ("2026-01-31", date(2026, 3, 2), 30, "1-30"),
        ("2026-01-31", date(2026, 3, 3), 31, "31-60"),
        # October 31 to November 30 is 30 days; December 1 is 31.
        ("2026-10-31", date(2026, 11, 30), 30, "1-30"),
        ("2026-10-31", date(2026, 12, 1), 31, "31-60"),
        # Across the year end.
        ("2026-12-31", date(2027, 1, 30), 30, "1-30"),
        ("2026-12-31", date(2027, 1, 31), 31, "31-60"),
        # Leap year February.
        ("2028-02-28", date(2028, 3, 1), 2, "1-30"),
        ("2028-01-31", date(2028, 3, 1), 30, "1-30"),
        # 90 / 91 across three month ends.
        ("2026-09-30", date(2026, 12, 29), 90, "61-90"),
        ("2026-09-30", date(2026, 12, 30), 91, "90+"),
    ],
)
def test_days_overdue_across_month_ends(conn, due, on, days, bucket):
    add(conn, f"Fictional Co,a@example.com,X-1,100,USD,2026-01-01,{due},open\n")
    inv = core.get_invoice(conn, "X-1", on)
    assert inv.days_overdue == days
    assert inv.bucket == bucket


def test_aging_totals_per_client_and_currency(conn):
    add(conn, (
        "Alpha (fictional),a@example.com,A-1,100,USD,2026-09-01,2026-09-30,open\n"
        "Alpha (fictional),a@example.com,A-2,250.50,USD,2026-11-01,2026-12-01,open\n"
        "Alpha (fictional),a@example.com,A-3,999,USD,2026-11-01,2026-12-01,paid\n"
        "Beta (fictional),b@example.com,B-1,80,EUR,2026-12-01,2026-12-31,open\n"
        "Beta (fictional),b@example.com,B-2,70,USD,2026-11-01,2026-11-10,void\n"
    ))
    rows, totals = core.aging(conn, date(2026, 12, 18))
    alpha = next(r for r in rows if r.client.startswith("Alpha"))
    assert alpha.buckets["61-90"] == 10000  # 79 days
    assert alpha.buckets["1-30"] == 25050  # 17 days
    assert alpha.total == 35050 and alpha.count == 2  # paid excluded
    assert totals["EUR"]["current"] == 8000
    assert "USD" in totals and totals["USD"]["current"] == 0  # void excluded
    text = core.render_aging(conn, date(2026, 12, 18))
    assert "$350.50" in text and "€80.00" in text
    assert "You are owed €80.00 + $350.50" in text


def test_aging_empty(conn):
    assert "Nothing is owed" in core.render_aging(conn, date(2026, 12, 18))
