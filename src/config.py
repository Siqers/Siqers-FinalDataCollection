"""Paths and shared match schema."""
import os
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.getenv("QJL_DATA_DIR", str(ROOT / "data")))
RAW = DATA / "raw" / "matches_raw.json"
CLEAN = DATA / "processed" / "matches_clean.csv"
DB = DATA / "output.db"
CALENDAR = "https://qjl.kz/ru/calendar"
MIN_RECORDS = 200
RAW_FIELDS = (
    "match_id", "season", "tournament", "round", "match_date", "home_team",
    "away_team", "home_score", "away_score", "match_status", "source_url",
    "collected_at",
)
FIELDS = RAW_FIELDS + ("total_goals", "goal_difference", "match_result")
INTEGERS = ("home_score", "away_score", "total_goals", "goal_difference")


@contextmanager
def atomic_output(path):
    """Publish the file only after a successful write."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        yield temporary
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
