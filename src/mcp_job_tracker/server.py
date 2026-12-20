"""MCP server: exposes the tracker to Claude Desktop (or any MCP client) over stdio.

Claude Desktop config (claude_desktop_config.json):
    "mcpServers": {"job-tracker": {"command": "python", "args": ["-m", "mcp_job_tracker"]}}
"""
from __future__ import annotations

import inspect
import sys

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from . import config as cfg
from . import store

mcp = MCPServer(
    "job-tracker",
    instructions=(
        "Tracks the user's job applications in a local SQLite database. "
        "Statuses: " + ", ".join(cfg.STATUSES) + ". Dates are YYYY-MM-DD. "
        "Before adding, search to avoid duplicates. When the user asks who to follow up with, "
        "call follow_ups. Never invent companies or dates the user didn't give."),
)


def _friendly(fn):
    """Bad input (TrackerError) → a ToolError Claude can read and fix, not a crash."""
    def wrapper(*a, **kw):
        try:
            return fn(*a, **kw)
        except store.TrackerError as e:
            raise ToolError(str(e)) from e
    # copy the public surface (no __wrapped__, so MCP calls this wrapper, not fn)
    wrapper.__name__, wrapper.__doc__ = fn.__name__, fn.__doc__
    wrapper.__signature__ = inspect.signature(fn)
    wrapper.__annotations__ = fn.__annotations__
    return wrapper


def _fmt(app: dict) -> str:
    nxt = f" · next: {app['next_step']} ({app['next_date'] or 'no date'})" if app.get("next_step") else ""
    return (f"#{app['id']} {app['role']} @ {app['company']} — {app['status']}"
            f" (updated {app['updated_on']}){nxt}")


@mcp.tool()
@_friendly
def add_application(company: str, role: str, status: str = "applied", url: str = "",
                    salary: str = "", location: str = "", applied_on: str = "") -> str:
    """Start tracking a job application. status: wishlist|applied|screening|interview|offer|rejected|withdrawn."""
    a = store.add(company, role, status, url or None, salary or None, location or None, applied_on or None)
    return "Added " + _fmt(a)


@mcp.tool()
@_friendly
def update_status(app_id: int, status: str, note: str = "", on: str = "") -> str:
    """Move an application to a new status, optionally with a note and a date (YYYY-MM-DD)."""
    return "Updated " + _fmt(store.update_status(app_id, status, note or None, on or None))


@mcp.tool()
@_friendly
def set_next_step(app_id: int, step: str, on: str = "") -> str:
    """Record the next step for an application (e.g. 'send take-home', 'call with CTO') and its date."""
    return "Next step set: " + _fmt(store.set_next_step(app_id, step, on or None))


@mcp.tool()
@_friendly
def add_note(app_id: int, note: str) -> str:
    """Attach a free-text note to an application (interview impressions, contacts, etc.)."""
    return "Note saved on " + _fmt(store.add_note(app_id, note))


@mcp.tool()
@_friendly
def list_applications(status: str = "", query: str = "") -> str:
    """List applications, optionally filtered by status or a text query (company, role, location)."""
    apps = store.search(status or None, query or None)
    return "\n".join(_fmt(a) for a in apps) if apps else "No matching applications."


@mcp.tool()
@_friendly
def application_history(app_id: int) -> str:
    """Full timeline of one application: created, status changes, notes."""
    return "\n".join(f"{e['at']}  {e['kind']:<7} {e['detail'] or ''}" for e in store.history(app_id))


@mcp.tool()
@_friendly
def follow_ups(days: int = cfg.FOLLOW_UP_DAYS) -> str:
    """Who haven't I heard from? Active applications silent for `days`+ days or with a due next step."""
    rows = store.follow_ups(days)
    if not rows:
        return f"Nothing to follow up — every active application moved in the last {days} days."
    return "\n".join(f"{_fmt(r)} · silent {r['days_silent']} d" for r in rows)


@mcp.tool()
@_friendly
def pipeline_stats() -> str:
    """Counts by status, funnel (applied → screening → interview → offer) and response rate."""
    s = store.stats()
    f = s["funnel"]
    return (f"Total {s['total']} · by status: {s['by_status']}\n"
            f"Funnel: applied {f['applied']} → screening {f['screening']} → interview "
            f"{f['interview']} → offer {f['offer']} · response rate {s['response_rate_pct']}%")


def main() -> None:
    print("mcp-job-tracker · made by KRoT55 · github.com/KRoT55", file=sys.stderr)
    mcp.run("stdio")
