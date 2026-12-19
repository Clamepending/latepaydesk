"""Start the real stdio MCP server as a subprocess and call every tool."""

import asyncio
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from conftest import SAMPLE

EXPECTED_TOOLS = {
    "list_overdue", "aging_report", "next_actions", "draft_reminder", "log_touch", "set_promise",
    "weekly_digest", "import_csv", "record_payment", "mark_disputed", "mark_status",
}
READ_ONLY = {"list_overdue", "aging_report", "next_actions", "draft_reminder", "weekly_digest"}
DESTRUCTIVE = {"import_csv", "mark_status"}


def _text(result) -> str:
    assert not result.is_error, result
    return "\n".join(c.text for c in result.content if getattr(c, "type", "") == "text")


async def _session_run(home: str):
    env = dict(os.environ, LATEPAYDESK_HOME=home, LATEPAYDESK_TODAY="2026-12-18")
    params = StdioServerParameters(command=sys.executable, args=["-m", "latepaydesk.mcp_server"], env=env)
    out = {}
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as s:
            await s.initialize()
            tools = (await s.list_tools()).tools
            out["tools"] = {t.name: t for t in tools}
            call = lambda name, **args: s.call_tool(name, args)  # noqa: E731
            out["import_csv"] = _text(await call("import_csv", path=str(SAMPLE / "invoices.csv")))
            out["import_inline"] = _text(await call(
                "import_csv",
                csv_text="client,invoice_no,amount,issued,due\nInline Fictional,Z-1,50,2026-11-01,2026-11-20\n"))
            out["list_overdue"] = _text(await call("list_overdue"))
            out["aging_report"] = _text(await call("aging_report"))
            out["next_actions"] = _text(await call("next_actions", limit=5))
            out["draft_reminder"] = _text(await call("draft_reminder", invoice_no="INV-1010", sender_name="Sam"))
            out["log_touch"] = _text(await call("log_touch", invoice_no="INV-1010", sent_tone="firm",
                                                note="sent from Gmail"))
            out["set_promise"] = _text(await call("set_promise", invoice_no="INV-1005", promise_date="2026-12-24"))
            out["record_payment"] = _text(await call("record_payment", invoice_no="INV-1002", amount="1000"))
            out["mark_disputed"] = _text(await call("mark_disputed", invoice_no="INV-1004", note="scope question"))
            out["mark_status"] = _text(await call("mark_status", invoice_no="Z-1", status="paid"))
            out["weekly_digest"] = _text(await call("weekly_digest"))
            out["error"] = _text(await call("draft_reminder", invoice_no="INV-1004"))
    return out


def test_mcp_server_smoke(tmp_path):
    out = asyncio.run(_session_run(str(tmp_path / "mcp-home")))
    tools = out["tools"]
    assert set(tools) == EXPECTED_TOOLS
    for name, t in tools.items():
        assert t.description and len(t.description) > 80, name
        assert t.annotations is not None and t.annotations.title, name
        assert t.annotations.read_only_hint is (name in READ_ONLY), name
        assert t.annotations.destructive_hint is (name in DESTRUCTIVE), name
    assert "Imported: 10 new" in out["import_csv"]
    assert "Imported: 1 new" in out["import_inline"]
    assert "INV-1001" in out["list_overdue"]
    assert "TOTAL USD" in out["aging_report"]
    assert "Chase today" in out["next_actions"]
    assert "Tone: firm" in out["draft_reminder"] and "never sends email" in out["draft_reminder"]
    assert "Logged firm reminder" in out["log_touch"]
    assert "snoozed" in out["set_promise"]
    assert "$2,000.00 of $3,000.00 still owed" in out["record_payment"]
    assert "disputed" in out["mark_disputed"]
    assert "marked paid" in out["mark_status"]
    assert "MONEY OWED" in out["weekly_digest"] and "scope question" in out["weekly_digest"]
    assert out["error"].startswith("Error:") and "disputed" in out["error"]
    assert (tmp_path / "mcp-home" / "latepaydesk.sqlite3").exists()
