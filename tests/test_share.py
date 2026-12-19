"""The opt-in share-stats ping: off by default, asks first, sends only anonymous counts."""

import json
from datetime import date

import pytest

from latepaydesk import core, share
from latepaydesk.cli import main
from conftest import SAMPLE, add


def _usage(conn, first="2026-12-01", promises=("2026-12-03", "2026-12-09", "2026-12-12", "2026-12-15")):
    u = core.read_usage(conn)
    u["first_import"] = first
    u["promise_updates"] = list(promises)
    core.usage_path(conn).write_text(json.dumps(u))
    return u


def test_payload_has_only_the_four_fields(conn):
    add(conn, "Fictional Co,a@b.example,INV-1,100,USD,2026-11-01,2026-11-30,open\n")
    u = _usage(conn)
    p = share.build_payload(core.read_usage(conn), "abc123", date(2026, 12, 18))
    assert set(p) == set(share.FIELDS)
    assert p == {"install_id": "abc123", "days_since_first_import": 17, "promise_updates": 4,
                 "last_promise_dates": ["2026-12-09", "2026-12-12", "2026-12-15"]}
    blob = json.dumps(p)
    for secret in ("Fictional", "a@b.example", "INV-1", "100"):
        assert secret not in blob
    assert u  # sanity


@pytest.fixture
def no_network(monkeypatch):
    sent = []
    monkeypatch.setattr(share, "send", lambda payload, url, timeout=10.0: sent.append((payload, url)) or 204)
    return sent


def test_declined_sends_nothing_and_stores_no_id(conn, no_network):
    _usage(conn)
    lines = []
    code = share.run(conn, date(2026, 12, 18), ask=lambda _: "no", out=lines.append)
    assert code == 0 and no_network == []
    assert "Cancelled. Nothing was sent." in lines
    assert "install_id" not in core.read_usage(conn)


def test_eof_counts_as_no(conn, no_network):
    _usage(conn)

    def eof(_):
        raise EOFError
    assert share.run(conn, date(2026, 12, 18), ask=eof, out=lambda *_: None) == 0
    assert no_network == []


def test_dry_run_sends_nothing(conn, no_network):
    _usage(conn)
    lines = []
    share.run(conn, date(2026, 12, 18), dry_run=True, ask=lambda _: pytest.fail("asked"), out=lines.append)
    assert no_network == [] and "Dry run: nothing sent." in lines


def test_yes_sends_once_with_stable_id(conn, no_network, monkeypatch):
    monkeypatch.setenv("LATEPAYDESK_PING_URL", "http://127.0.0.1:9/api/ping")
    _usage(conn)
    assert share.run(conn, date(2026, 12, 18), ask=lambda _: "yes", out=lambda *_: None) == 0
    assert share.run(conn, date(2026, 12, 19), assume_yes=True, out=lambda *_: None) == 0
    (p1, url), (p2, _) = no_network
    assert url == "http://127.0.0.1:9/api/ping"
    assert p1["install_id"] == p2["install_id"] and len(p1["install_id"]) == 32
    assert p2["days_since_first_import"] == 18


def test_nothing_to_share_before_import(conn, no_network):
    lines = []
    assert share.run(conn, date(2026, 12, 18), assume_yes=True, out=lines.append) == 0
    assert no_network == [] and "import some invoices first" in lines[0]


def test_default_endpoint():
    assert share.DEFAULT_ENDPOINT == "https://latepaydesk.vibe-research.net/api/ping"


def test_no_other_command_touches_the_network(tmp_path, monkeypatch, capsys):
    import urllib.request

    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: pytest.fail("network used"))
    monkeypatch.setenv("LATEPAYDESK_TODAY", "2026-12-18")
    db = str(tmp_path / "x.sqlite3")
    for args in (["import", str(SAMPLE / "invoices.csv")], ["aging"], ["next"], ["digest"],
                 ["draft", "INV-1001"], ["log", "INV-1005", "--promise", "2026-12-24"], ["usage"]):
        main(["--db", db, *args])
    capsys.readouterr()


def test_cli_share_stats_dry_run(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("LATEPAYDESK_TODAY", "2026-12-18")
    db = str(tmp_path / "y.sqlite3")
    main(["--db", db, "import", str(SAMPLE / "invoices.csv")])
    capsys.readouterr()
    assert main(["--db", db, "share-stats", "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert '"days_since_first_import": 0' in out and "Dry run" in out


def test_legacy_note(tmp_path, monkeypatch):
    monkeypatch.delenv("LATEPAYDESK_HOME", raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setattr(core.sys, "platform", "linux")
    assert core.legacy_data_note() is None
    old = tmp_path / "dunning-desk"
    old.mkdir()
    (old / "dunning-desk.sqlite3").write_text("")
    note = core.legacy_data_note()
    assert note and "latepaydesk.sqlite3" in note
    (tmp_path / "latepaydesk").mkdir()
    assert core.legacy_data_note() is None
