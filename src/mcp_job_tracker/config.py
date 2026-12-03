import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIGURES = ROOT / "reports" / "figures"
# DB location: env var wins, so Claude Desktop can point the server at any file
DB_PATH = Path(os.environ.get("JOB_TRACKER_DB", Path.home() / ".job-tracker" / "jobs.db"))

STATUSES = ["wishlist", "applied", "screening", "interview", "offer", "rejected", "withdrawn"]
ACTIVE = ["applied", "screening", "interview"]
FOLLOW_UP_DAYS = 7          # default: nudge if nothing happened for a week

FIGURES.mkdir(parents=True, exist_ok=True)
