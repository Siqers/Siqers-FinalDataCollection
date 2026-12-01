"""Paths and schema for the player statistics pipeline."""
from src.config import DATA

URL = "https://qjl.kz/ru/players"
RAW = DATA / "raw" / "players_raw.json"
CLEAN = DATA / "processed" / "players_clean.csv"
DB = DATA / "players.db"
SCOPE = "outfield_attack_default"
COUNTS = ("goals_assists", "minutes", "goals", "assists", "matches", "penalties")
DECIMALS = ("xg", "xa")
FIELDS = (
    "player_id", "scope", "position", "detailed_position",
    *COUNTS, *DECIMALS, "source_url", "collected_at",
)
