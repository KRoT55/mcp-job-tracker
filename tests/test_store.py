import pytest

from mcp_job_tracker import store
from mcp_job_tracker.store import TrackerError


def test_add_and_search(db):
    a = store.add("Acme", "Data Analyst", db=db)
    assert a["status"] == "applied" and a["applied_on"]
    assert store.search(query="acme", db=db)[0]["id"] == a["id"]
    assert store.search(status="offer", db=db) == []


def test_duplicate_rejected(db):
    store.add("Acme", "Data Analyst", db=db)
    with pytest.raises(TrackerError, match="Already tracking"):
        store.add("ACME", "data analyst", db=db)


def test_bad_inputs(db):
    with pytest.raises(TrackerError, match="Unknown status"):
        store.add("Acme", "DS", status="ghosted", db=db)
    with pytest.raises(TrackerError, match="YYYY-MM-DD"):
        store.add("Acme", "DS", applied_on="12/01/2026", db=db)
    with pytest.raises(TrackerError, match="No application"):
        store.update_status(999, "offer", db=db)


def test_status_history_and_funnel(db):
    a = store.add("Acme", "DS", applied_on="2026-11-01", db=db)
    store.update_status(a["id"], "screening", on="2026-11-05", db=db)
    store.update_status(a["id"], "interview", on="2026-11-10", db=db)
    store.update_status(a["id"], "rejected", note="went with internal", on="2026-11-20", db=db)
    store.add("Globex", "DE", applied_on="2026-11-02", db=db)
    h = store.history(a["id"], db=db)
    assert [e["kind"] for e in h] == ["created", "status", "status", "status"]
    s = store.stats(db=db)
    assert s["funnel"] == {"applied": 2, "screening": 1, "interview": 1, "offer": 0}
    assert s["response_rate_pct"] == 50.0


def test_follow_ups(db):
    a = store.add("Acme", "DS", applied_on="2026-11-01", db=db)
    b = store.add("Globex", "DE", applied_on="2026-11-28", db=db)
    store.set_next_step(b["id"], "send take-home", on="2026-11-30", db=db)
    rows = store.follow_ups(days=7, today="2026-12-01", db=db)
    ids = {r["id"] for r in rows}
    assert a["id"] in ids                 # silent 30 days
    assert b["id"] in ids                 # next step due
    store.update_status(a["id"], "rejected", on="2026-12-01", db=db)
    assert a["id"] not in {r["id"] for r in store.follow_ups(days=7, today="2026-12-01", db=db)}
