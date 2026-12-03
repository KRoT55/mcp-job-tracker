"""Drive the real MCP server the way Claude would: list tools, call them."""
import asyncio
import importlib

import pytest


@pytest.fixture
def server(db, monkeypatch):
    monkeypatch.setenv("JOB_TRACKER_DB", str(db))
    from mcp_job_tracker import config, server
    importlib.reload(config)
    monkeypatch.setattr(server.store.cfg, "DB_PATH", db)
    return server.mcp


def call(srv, name, **args):
    r = asyncio.run(srv.call_tool(name, args))
    return r.content[0].text, r.is_error


def test_tools_listed(server):
    names = {t.name for t in asyncio.run(server.list_tools())}
    assert names == {"add_application", "update_status", "set_next_step", "add_note",
                     "list_applications", "application_history", "follow_ups", "pipeline_stats"}


def test_conversation_flow(server):
    text, err = call(server, "add_application", company="Northwind", role="ML Engineer",
                     applied_on="2026-11-01")
    assert not err and "#1 ML Engineer @ Northwind" in text
    text, _ = call(server, "update_status", app_id=1, status="interview", note="call with CTO")
    assert "interview" in text
    text, _ = call(server, "pipeline_stats")
    assert "applied 1" in text and "interview 1" in text


def test_tool_error_is_readable(server):
    """Bad input surfaces as a ToolError with a clear message (sent to Claude as an
    error result), not as an unexpected crash."""
    from mcp.server.mcpserver.exceptions import ToolError, UnexpectedToolError
    with pytest.raises(ToolError) as e:
        call(server, "update_status", app_id=42, status="offer")
    assert not isinstance(e.value, UnexpectedToolError)
    assert "No application with id 42" in str(e.value)
