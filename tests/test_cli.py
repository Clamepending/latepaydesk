"""End-to-end CLI run on the sample data, covering the three demo cases."""

import pytest

from latepaydesk.cli import main
from conftest import SAMPLE


@pytest.fixture
def run(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("LATEPAYDESK_TODAY", "2026-12-18")
    db = str(tmp_path / "cli.sqlite3")

    def _run(*args):
        code = main(["--db", db, *args])
        cap = capsys.readouterr()
        return code, cap.out + cap.err
    return _run


def test_cli_walkthrough(run):
    code, out = run("import", str(SAMPLE / "invoices.csv"))
    assert code == 0 and "You are owed" in out
    # Slipped promise on INV-1003: friendly reminder Nov 20, promise on Nov 25 for Dec 10.
    run("log", "INV-1003", "--sent", "friendly", "--date", "2026-11-20")
    code, out = run("log", "INV-1003", "--promise", "2026-12-10", "--note", "Paying on the 10th", "--date", "2026-11-25")
    assert code == 0 and "snoozed" in out
    # Partial payment on INV-1002, dispute on INV-1004.
    code, out = run("pay", "INV-1002", "1000", "--date", "2026-12-05", "--note", "bank transfer")
    assert "$2,000.00 of $3,000.00 still owed" in out
    code, out = run("dispute", "INV-1004", "--note", "Says the second batch of renders was not in scope")
    assert "disputed" in out

    code, out = run("next")
    first = out.splitlines()[1]
    assert "INV-1003" in first and "FINAL" in first  # missed promise ranks first and escalates
    assert "INV-1004" not in out.split("On hold")[0]

    code, out = run("draft", "INV-1003", "--sign", "Sam")
    assert "Tone: final" in out and "you expected payment by December 10, 2026" in out
    code, out = run("draft", "INV-1002")
    assert "remaining balance of $2,000.00" in out
    code, out = run("draft", "INV-1004")
    assert code == 2 and "disputed" in out

    code, out = run("aging")
    assert "Disputed (frozen" in out and "Part-paid" in out
    code, out = run("digest")
    assert "Missed promises" in out and "INV-1003" in out and "Disputed" in out

    code, out = run("log", "INV-1003", "--sent", "final")
    assert "Logged final reminder" in out
    code, out = run("history", "INV-1003")
    assert out.count("reminder") == 2 and "promise 2026-12-10" in out
    code, out = run("usage")
    assert "first_import" in out


def test_cli_errors(run):
    code, out = run("log", "NOPE", "--note", "x")
    assert code == 2 and "No invoice 'NOPE'" in out
    with pytest.raises(SystemExit):
        run("log", "X", "--promise", "12/10/2026")


def test_help_has_no_em_dashes(capsys):
    from latepaydesk.cli import build_parser
    p = build_parser()
    texts = [p.format_help()]
    for action in p._subparsers._group_actions:
        for sub in action.choices.values():
            texts.append(sub.format_help())
    joined = "\n".join(texts)
    assert "\u2014" not in joined and "\u2013" not in joined
