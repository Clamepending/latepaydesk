from datetime import date, timedelta

import pytest

from latepaydesk import core
from conftest import add

TODAY = date(2026, 12, 18)


def _inv(conn, days_late: int, reminders: int = 0, no="L-1"):
    due = TODAY - timedelta(days=days_late)
    add(conn, f"Fictional Ltd,f@example.com,{no},500,USD,{due - timedelta(days=30)},{due},open\n")
    for k in range(reminders):
        tone = core.TONES[min(k, 2)]
        core.log_touch(conn, no, sent_tone=tone, on=due + timedelta(days=1 + k))
    return core.get_invoice(conn, no, TODAY)


@pytest.mark.parametrize(
    "days,reminders,tone",
    [
        (-3, 0, "friendly"),   # courtesy heads-up before the due date
        (5, 0, "friendly"),
        (21, 0, "friendly"),
        (22, 0, "firm"),      # late enough to skip friendly
        (45, 0, "firm"),
        (100, 0, "firm"),     # final needs an earlier reminder first
        (100, 1, "final"),
        (46, 1, "final"),
        (10, 1, "firm"),      # second reminder steps up even when not very late
        (10, 2, "final"),
        (10, 3, "final"),     # never past final
    ],
)
def test_tone_ladder(conn, days, reminders, tone):
    inv = _inv(conn, days, reminders)
    got, why = core.suggest_tone(inv, TODAY)
    assert got == tone, why


def test_final_cap_is_explained(conn):
    inv = _inv(conn, 100, 0)
    _, why = core.suggest_tone(inv, TODAY)
    assert "capped at firm" in why


def test_missed_promise_bumps_one_rung(conn):
    _inv(conn, 10, 1)
    # Promise made on day 12 (after the reminder), for 5 days later; now missed.
    core.log_touch(conn, "L-1", promise=TODAY - timedelta(days=3), on=TODAY - timedelta(days=8))
    inv = core.get_invoice(conn, "L-1", TODAY)
    tone, why = core.suggest_tone(inv, TODAY)
    assert tone == "final"
    assert "promised to pay by" in why
    d = core.draft_reminder(conn, "L-1", TODAY, sender="Sam")
    assert "you expected payment by December 15, 2026" in d.body


def test_drafts_by_tone_have_right_content(conn):
    _inv(conn, 5, 0, "T-1")
    d = core.draft_reminder(conn, "T-1", TODAY, sender="Sam Example")
    assert d.tone == "friendly" and d.to == "f@example.com"
    assert "T-1" in d.subject and "$500.00" in d.subject
    assert d.body.rstrip().endswith("Sam Example")
    firm = core.draft_reminder(conn, "T-1", TODAY, tone="firm")
    assert "5 days overdue" in firm.body and "[Your name]" in firm.body
    assert "December 23, 2026" in firm.body  # reply-by date, 5 days out


@pytest.mark.parametrize("tone", core.TONES)
def test_no_em_dashes_in_drafts(conn, tone):
    _inv(conn, 50, 2, "E-1")
    d = core.draft_reminder(conn, "E-1", TODAY, tone=tone)
    text = core.render_draft(d)
    assert "\u2014" not in text and "\u2013" not in text
    assert "never sends email" in text


def test_paid_and_void_cannot_be_drafted(conn):
    add(conn, "Fictional,f@example.com,P-1,10,USD,2026-01-01,2026-02-01,paid\n"
              "Fictional,f@example.com,V-1,10,USD,2026-01-01,2026-02-01,void\n")
    with pytest.raises(ValueError, match="paid"):
        core.draft_reminder(conn, "P-1", TODAY)
    with pytest.raises(ValueError, match="void"):
        core.draft_reminder(conn, "V-1", TODAY)


def test_unknown_invoice(conn):
    with pytest.raises(core.NotFound):
        core.draft_reminder(conn, "NOPE", TODAY)
