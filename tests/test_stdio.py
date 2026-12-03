"""End-to-end over stdio: start the server as a subprocess, like Claude Desktop does."""
import asyncio
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SRC = str(Path(__file__).resolve().parents[1] / "src")


def test_stdio_roundtrip(tmp_path):
    async def run():
        params = StdioServerParameters(
            command=sys.executable, args=["-m", "mcp_job_tracker"],
            env={**os.environ, "PYTHONPATH": SRC, "JOB_TRACKER_DB": str(tmp_path / "j.db")})
        async with stdio_client(params) as (r, w):
            async with ClientSession(r, w) as s:
                await s.initialize()
                tools = await s.list_tools()
                res = await s.call_tool("add_application", {"company": "Hooli", "role": "Data Scientist"})
                bad = await s.call_tool("update_status", {"app_id": 7, "status": "offer"})
                return {t.name for t in tools.tools}, res.content[0].text, bad
    names, text, bad = asyncio.run(run())
    assert "follow_ups" in names
    assert "Hooli" in text
    assert bad.is_error and "No application with id 7" in bad.content[0].text
