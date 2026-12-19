"""Promise and snooze logic, cooldown, partial payments, disputes, usage file."""

import json
from datetime import date, timedelta

import pytest

from latepaydesk import core
from conftest import add

TODAY = date(2026, 12, 18)


def _queue(conn, on):
    todo, waiting = core.next_actions(conn, on)
    return [a.invoice.invoice_no for a in todo], {w.invoice.invoice_no: w.reason for w in waiting}


@pytest.fixture
def two(conn):
    add(conn, (
        "Fictional A,a@example.com,A-1,1000,USD,2026-10-01,2026-11-01,open\n"
        "Fictional B,b@example.com,B-1,200,USD,2026-11-01,2026-12-01,open\n"
    ))
    return conn


# --- promises and snooze ----------------------------------------------------

def test_promise_snoozes_through_the_date_then_returns_first(two):
    msg = core.set_promise(two, "a-1", date(2026, 12, 22), note="Paying Tuesday", on=TODAY)
    assert "snoozed" in msg and "2026-12-23" in msg
    todo, waiting = _queue(two, TODAY)
    assert "A-1" not in todo and "promised to pay by 2026-12-22" in waiting["A-1"]
    # On the promise date itself it is still snoozed.
    todo, _ = _queue(two, date(2026, 12, 22))
    assert "A-1" not in todo
    # The day after, it is back and ranked first because the promise was missed.
    todo, _ = _queue(two, date(2026, 12, 23))
    assert todo[0] == "A-1"
    inv = core.get_invoice(two, "A-1", date(2026, 12, 23))
    assert inv.promise_missed(date(2026, 12, 23))
    assert "MISSED promise" in core.render_overdue(two, date(2026, 12, 23))


def test_promise_in_the_past_is_rejected(two):
    with pytest.raises(ValueError, match="in the past"):
        core.set_promise(two, "A-1", TODAY - timedelta(days=1), on=TODAY)


def test_promise_on_paid_invoice_is_rejected(two):
    core.set_status(two, "A-1", "paid", on=TODAY)
    with pytest.raises(ValueError, match="only applies to open"):
        core.set_promise(two, "A-1", TODAY + timedelta(days=3), on=TODAY)


def test_later_promise_replaces_earlier(two):
    core.set_promise(two, "A-1", date(2026, 12, 20), on=TODAY)
    core.set_promise(two, "A-1", date(2027, 1, 5), on=date(2026, 12, 21))
    todo, waiting = _queue(two, date(2026, 12, 28))
    assert "A-1" not in todo and "2027-01-05" in waiting["A-1"]


def test_cooldown_after_any_touch(two):
    core.log_touch(two, "B-1", sent_tone="friendly", on=TODAY - timedelta(days=3))
    todo, waiting = _queue(two, TODAY)
    assert "B-1" not in todo and "give it until 2026-12-22" in waiting["B-1"]
    todo, _ = _queue(two, TODAY + timedelta(days=4))
    assert "B-1" in todo


def test_log_needs_something(two):
    with pytest.raises(ValueError, match="Nothing to log"):
        core.log_touch(two, "A-1", on=TODAY)


def test_ranking_prefers_harsher_and_older(two):
    todo, _ = _queue(two, TODAY)
    assert todo == ["A-1", "B-1"]  # A-1 is 47 days late (firm), B-1 17 days (friendly)


# --- partial payments -------------------------------------------------------

def test_partial_payment_adjusts_balance_everywhere(two):
    msg = core.record_payment(two, "A-1", "400", note="bank transfer", on=date(2026, 12, 14))
    assert "$600.00 of $1,000.00 still owed" in msg
    inv = core.get_invoice(two, "A-1", TODAY)
    assert inv.balance_minor == 60000 and inv.is_partial and inv.status == "open"
    rows, totals = core.aging(two, TODAY)
    assert totals["USD"]["31-60"] == 60000
    assert "part-paid" in core.render_overdue(two, TODAY)
    d = core.draft_reminder(two, "A-1", TODAY)
    assert "remaining balance of $600.00" in d.body
    assert "Thank you for the $400.00 received on December 14, 2026" in d.body
    assert "$600.00" in d.subject
    digest = core.render_digest(two, TODAY)
    assert "A-1 Fictional A $400.00 on 2026-12-14" in digest
    assert "You are owed $800.00" in digest


def test_final_payment_marks_paid(two):
    core.record_payment(two, "A-1", "400", on=TODAY)
    msg = core.record_payment(two, "A-1", "600.00", on=TODAY)
    assert "Paid in full" in msg
    inv = core.get_invoice(two, "A-1", TODAY)
    assert inv.status == "paid" and inv.paid_on == TODAY
    assert "A-1" not in _queue(two, TODAY)[0]


def test_overpayment_rejected(two):
    with pytest.raises(ValueError, match="more than"):
        core.record_payment(two, "B-1", "200.01", on=TODAY)


# --- disputes ---------------------------------------------------------------

def test_dispute_freezes_invoice(two):
    core.mark_disputed(two, "A-1", note="Says the logo files were late", on=TODAY)
    todo, waiting = _queue(two, TODAY)
    assert "A-1" not in todo and "disputed" in waiting["A-1"]
    with pytest.raises(ValueError, match="disputed"):
        core.draft_reminder(two, "A-1", TODAY)
    rows, totals = core.aging(two, TODAY)
    assert totals["USD"]["31-60"] == 0  # not in the buckets
    aging_text = core.render_aging(two, TODAY)
    assert "Disputed (frozen" in aging_text and "A-1 Fictional A $1,000.00" in aging_text
    assert "Another $1,000.00 is disputed" in aging_text
    digest = core.render_digest(two, TODAY)
    assert "A-1 Fictional A $1,000.00: Says the logo files were late" in digest
    # Reopen puts it back on the ladder.
    core.set_status(two, "A-1", "open", on=TODAY)
    assert "A-1" in _queue(two, TODAY)[0]


# --- usage file ---------------------------------------------------------------

def test_usage_file_is_local_and_tracks_promise_after_a_week(two, monkeypatch):
    path = core.usage_path(two)
    u = json.loads(path.read_text())
    assert u["first_import"] == "2026-12-18" and "never sends" in u["_note"]
    assert not core.promise_after_week(u)
    monkeypatch.setenv("LATEPAYDESK_TODAY", "2026-12-20")
    core.set_promise(two, "A-1", date(2026, 12, 30), on=date(2026, 12, 20))
    assert not core.promise_after_week(core.read_usage(two))  # only 2 days in
    monkeypatch.setenv("LATEPAYDESK_TODAY", "2026-12-26")
    # Backdating the touch itself (--date) does not fake the usage date.
    core.set_promise(two, "B-1", date(2027, 1, 2), on=date(2026, 12, 21))
    u = core.read_usage(two)
    assert u["promise_updates"] == ["2026-12-20", "2026-12-26"]
    assert core.promise_after_week(u)
    # A second import does not move the first-import date.
    add(two, "Fictional C,c@example.com,C-1,5,USD,2026-12-01,2026-12-31,open\n", on=date(2027, 1, 3))
    assert core.read_usage(two)["first_import"] == "2026-12-18"


def test_imported_paid_row_has_no_invented_paid_date(conn):
    add(conn, "Fictional,f@example.com,P-9,10,USD,2026-01-01,2026-02-01,paid\n")
    assert core.get_invoice(conn, "P-9", TODAY).paid_on is None
    assert "P-9" not in core.render_digest(conn, TODAY)


def test_hold_reason_names_the_part_payment(two):
    core.record_payment(two, "A-1", "100", on=TODAY - timedelta(days=2))
    _, waiting = _queue(two, TODAY)
    assert waiting["A-1"].startswith("part payment received 2026-12-16")
