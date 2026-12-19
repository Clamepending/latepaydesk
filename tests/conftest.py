from datetime import date
from pathlib import Path

import pytest

from latepaydesk import core

SAMPLE = Path(__file__).resolve().parent.parent / "sample"
HEADER = "client,email,invoice_no,amount,currency,issued,due,status\n"


@pytest.fixture(autouse=True)
def _isolate(tmp_path, monkeypatch):
    monkeypatch.setenv("LATEPAYDESK_HOME", str(tmp_path / "home"))
    monkeypatch.delenv("LATEPAYDESK_TODAY", raising=False)
    monkeypatch.delenv("LATEPAYDESK_SENDER", raising=False)


@pytest.fixture
def conn(tmp_path):
    c = core.connect(tmp_path / "dd.sqlite3")
    yield c
    c.close()


def add(conn, rows: str, on=date(2026, 12, 18)):
    res = core.import_csv_text(conn, HEADER + rows, on_date=on)
    assert not res.errors, res.errors
    return res
