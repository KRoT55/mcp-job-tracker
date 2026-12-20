"""Funnel chart of the tracker in the KRoT55 Terminal style."""
from __future__ import annotations

import os
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

from matplotlib.patches import Rectangle

import pstyle
from pstyle import palette as P

from . import config as cfg
from . import store

SAMPLE = [  # (company, role, final status, days ago applied, path through statuses)
    ("Acme Analytics", "Data Analyst", "rejected", 40, ["screening", "rejected"]),
    ("Northwind", "ML Engineer", "interview", 30, ["screening", "interview"]),
    ("Globex", "Data Engineer", "applied", 25, []),
    ("Initech", "Python Developer", "screening", 21, ["screening"]),
    ("Umbrella AI", "AI Engineer", "offer", 35, ["screening", "interview", "offer"]),
    ("Hooli", "Data Scientist", "applied", 12, []),
    ("Vandelay", "BI Developer", "rejected", 28, ["rejected"]),
    ("Stark Data", "MLOps Engineer", "interview", 18, ["screening", "interview"]),
    ("Wayne Labs", "Analytics Engineer", "applied", 9, []),
    ("Soylent", "Data Analyst", "applied", 15, []),
    ("Cyberdyne", "LLM Engineer", "screening", 10, ["screening"]),
    ("Tyrell", "Research Engineer", "wishlist", 0, []),
]


def seed_demo(db: Path) -> None:
    today = date.today()
    for company, role, final, ago, path in SAMPLE:
        d0 = today - timedelta(days=ago)
        a = store.add(company, role, "wishlist" if final == "wishlist" else "applied",
                      applied_on=None if final == "wishlist" else d0.isoformat(), db=db)
        for i, st in enumerate(path, 1):
            store.update_status(a["id"], st, on=(d0 + timedelta(days=4 * i)).isoformat(), db=db)


def funnel_png(s: dict, path: Path, demo: bool) -> Path:
    f = s["funnel"]
    stages = ["applied", "screening", "interview", "offer"]
    vals = [f[k] for k in stages]
    fig, ax = pstyle.figure("Job search funnel", ("sample data · " if demo else "") +
                            "applications that reached each stage", source="local SQLite tracker",
                            project="mcp-job-tracker", command="claude › \"how is my job search going?\"",
                            kpis=[(f"{s['response_rate_pct']:.1f}%", "response rate"),
                                  (str(f["offer"]), "offers")],
                            rect=pstyle.plot_rect(left=0.06, right=0.04))
    vmax = max(vals) * 1.1 or 1
    for i, (st, v) in enumerate(zip(stages[::-1], vals[::-1])):
        for k in range(v):
            ax.add_patch(Rectangle((k, i - 0.3), 0.78, 0.6, color=P.SERIES[0],
                                   alpha=0.55 + 0.45 * k / max(1, v), zorder=3))
        pct = f" ({v / vals[0] * 100:.0f}%)" if vals[0] and i < 3 else ""
        ax.text(v + 0.15, i, f"{v}{pct}", va="center", fontsize=11, fontweight="bold",
                color=P.INK, family=P.FONT)
    ax.set_yticks(range(4), stages[::-1])
    ax.set_ylim(-0.6, 3.6)
    ax.set_xlim(0, vmax + 1.5)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("applications")
    pstyle.save(fig, path)
    return path


def main(demo: bool = False) -> None:
    print("mcp-job-tracker · made by KRoT55 · github.com/KRoT55", file=sys.stderr)
    db = cfg.DB_PATH
    if demo:
        db = Path(tempfile.mkdtemp()) / "demo.db"
        seed_demo(db)
    s = store.stats(db)
    out = funnel_png(s, cfg.FIGURES / ("cover.png" if demo else "funnel.png"), demo)
    print(s)
    print(f"chart -> {out}")
