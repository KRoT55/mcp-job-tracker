"""SQLite storage. Plain functions with validation — the MCP layer is a thin wrapper,
so everything here is testable without an MCP client."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path

from . import config as cfg

SCHEMA = """
CREATE TABLE IF NOT EXISTS applications (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    company     TEXT NOT NULL,
    role        TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'applied',
    url         TEXT,
    salary      TEXT,
    location    TEXT,
    applied_on  TEXT,
    updated_on  TEXT NOT NULL,
    next_step   TEXT,
    next_date   TEXT
);
CREATE TABLE IF NOT EXISTS events (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    app_id  INTEGER NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
    at      TEXT NOT NULL,
    kind    TEXT NOT NULL,          -- created | status | note
    detail  TEXT
);
"""


class TrackerError(ValueError):
    """Raised for bad input; the MCP layer turns it into a readable tool error."""


@contextmanager
def connect(path: Path | None = None):
    path = Path(path or cfg.DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA)
    try:
        yield con
        con.commit()
    finally:
        con.close()


def _today() -> str:
    return date.today().isoformat()


def _check_status(status: str) -> str:
    s = status.strip().lower()
    if s not in cfg.STATUSES:
        raise TrackerError(f"Unknown status '{status}'. Use one of: {', '.join(cfg.STATUSES)}.")
    return s


def _check_date(d: str | None) -> str | None:
    if not d:
        return None
    try:
        return date.fromisoformat(d).isoformat()
    except ValueError as e:
        raise TrackerError(f"Date '{d}' is not YYYY-MM-DD.") from e


def _row(con, app_id: int) -> dict:
    r = con.execute("SELECT * FROM applications WHERE id = ?", (app_id,)).fetchone()
    if r is None:
        raise TrackerError(f"No application with id {app_id}.")
    return dict(r)


def add(company: str, role: str, status: str = "applied", url: str | None = None,
        salary: str | None = None, location: str | None = None, applied_on: str | None = None,
        db: Path | None = None) -> dict:
    if not company.strip() or not role.strip():
        raise TrackerError("Company and role are required.")
    status = _check_status(status)
    applied_on = _check_date(applied_on) or (_today() if status != "wishlist" else None)
    with connect(db) as con:
        dup = con.execute("SELECT id FROM applications WHERE lower(company)=lower(?) AND "
                          "lower(role)=lower(?) AND status NOT IN ('rejected','withdrawn')",
                          (company, role)).fetchone()
        if dup:
            raise TrackerError(f"Already tracking {role} at {company} (id {dup['id']}).")
        cur = con.execute("INSERT INTO applications (company, role, status, url, salary, location,"
                          " applied_on, updated_on) VALUES (?,?,?,?,?,?,?,?)",
                          (company.strip(), role.strip(), status, url, salary, location,
                           applied_on, applied_on or _today()))
        con.execute("INSERT INTO events (app_id, at, kind, detail) VALUES (?,?,?,?)",
                    (cur.lastrowid, applied_on or _today(), "created", status))
        return _row(con, cur.lastrowid)


def update_status(app_id: int, status: str, note: str | None = None, on: str | None = None,
                  db: Path | None = None) -> dict:
    status = _check_status(status)
    on = _check_date(on) or _today()
    with connect(db) as con:
        old = _row(con, app_id)["status"]
        con.execute("UPDATE applications SET status=?, updated_on=? WHERE id=?", (status, on, app_id))
        con.execute("INSERT INTO events (app_id, at, kind, detail) VALUES (?,?,?,?)",
                    (app_id, on, "status", f"{old} → {status}" + (f": {note}" if note else "")))
        return _row(con, app_id)


def set_next_step(app_id: int, step: str, on: str | None = None, db: Path | None = None) -> dict:
    on = _check_date(on)
    with connect(db) as con:
        _row(con, app_id)
        con.execute("UPDATE applications SET next_step=?, next_date=?, updated_on=? WHERE id=?",
                    (step, on, _today(), app_id))
        return _row(con, app_id)


def add_note(app_id: int, note: str, db: Path | None = None) -> dict:
    with connect(db) as con:
        _row(con, app_id)
        con.execute("INSERT INTO events (app_id, at, kind, detail) VALUES (?,?,?,?)",
                    (app_id, _today(), "note", note))
        con.execute("UPDATE applications SET updated_on=? WHERE id=?", (_today(), app_id))
        return _row(con, app_id)


def search(status: str | None = None, query: str | None = None, db: Path | None = None) -> list[dict]:
    sql, args = "SELECT * FROM applications WHERE 1=1", []
    if status:
        sql += " AND status = ?"
        args.append(_check_status(status))
    if query:
        sql += " AND (company LIKE ? OR role LIKE ? OR location LIKE ?)"
        args += [f"%{query}%"] * 3
    with connect(db) as con:
        return [dict(r) for r in con.execute(sql + " ORDER BY updated_on DESC", args)]


def history(app_id: int, db: Path | None = None) -> list[dict]:
    with connect(db) as con:
        _row(con, app_id)
        return [dict(r) for r in con.execute(
            "SELECT at, kind, detail FROM events WHERE app_id=? ORDER BY at, id", (app_id,))]


def follow_ups(days: int = cfg.FOLLOW_UP_DAYS, today: str | None = None,
               db: Path | None = None) -> list[dict]:
    """Active applications with no update for `days`, plus any next step due by today."""
    today_d = date.fromisoformat(today) if today else date.today()
    cutoff = (today_d - timedelta(days=days)).isoformat()
    ph = ",".join("?" * len(cfg.ACTIVE))
    with connect(db) as con:
        rows = con.execute(
            f"SELECT * FROM applications WHERE status IN ({ph}) AND "
            f"(updated_on <= ? OR (next_date IS NOT NULL AND next_date <= ?)) ORDER BY updated_on",
            (*cfg.ACTIVE, cutoff, today_d.isoformat())).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["days_silent"] = (today_d - date.fromisoformat(d["updated_on"])).days
        out.append(d)
    return out


def stats(db: Path | None = None) -> dict:
    with connect(db) as con:
        counts = {r["status"]: r["n"] for r in con.execute(
            "SELECT status, COUNT(*) n FROM applications GROUP BY status")}
        applied = sum(counts.get(s, 0) for s in cfg.STATUSES if s != "wishlist")
        reached = lambda *ss: sum(counts.get(s, 0) for s in ss)
        # funnel: how many ever reached each stage (from status history)
        ever = {r["s"]: r["n"] for r in con.execute(
            "SELECT substr(detail, instr(detail,'→')+2) s, COUNT(DISTINCT app_id) n FROM events "
            "WHERE kind='status' GROUP BY s")}
    funnel = {
        "applied": applied,
        "screening": max(reached("screening", "interview", "offer"), ever.get("screening", 0)),
        "interview": max(reached("interview", "offer"), ever.get("interview", 0)),
        "offer": counts.get("offer", 0),
    }
    return {"by_status": counts, "total": sum(counts.values()), "funnel": funnel,
            "response_rate_pct": round(funnel["screening"] / applied * 100, 1) if applied else 0.0}
