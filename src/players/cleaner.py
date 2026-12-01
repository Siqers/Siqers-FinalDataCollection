"""Normalize and validate player statistics before writing the player CSV."""
import json
import logging
import re
from datetime import datetime

import pandas as pd

from src.config import MIN_RECORDS, atomic_output
from src.cleaner import normalize
from src.players.config import CLEAN, COUNTS, DECIMALS, FIELDS, RAW, SCOPE, URL

LOGGER = logging.getLogger(__name__)


def clean_record(raw):
    row = {name: normalize(raw.get(name)) for name in FIELDS}
    if not re.fullmatch(r"[0-9a-f]{64}", row["player_id"] or ""):
        raise ValueError("Invalid player ID")
    if row["source_url"] != URL or row["scope"] != SCOPE or not row["position"]:
        raise ValueError("Missing position or unexpected source scope")
    timestamp = datetime.fromisoformat(row["collected_at"] or "")
    if timestamp.utcoffset() is None:
        raise ValueError("Timestamp needs an offset")
    for name in COUNTS + DECIMALS:
        value = row[name]
        if value in (None, "-", "—") and name in ("xg", "xa", "penalties"):
            row[name] = None
            continue
        pattern = r"\d{1,9}" if name in COUNTS else r"\d{1,9}(?:[.,]\d{1,9})?"
        if not re.fullmatch(pattern, value or ""):
            raise ValueError(f"Invalid {name}")
        row[name] = int(value) if name in COUNTS else float(value.replace(",", "."))
    if row["goals_assists"] != row["goals"] + row["assists"]:
        raise ValueError("Inconsistent goals and assists")
    return row


def clean_records(raw):
    if not isinstance(raw, list) or any(not isinstance(row, dict) for row in raw):
        raise ValueError("Expected a JSON array of player row objects")
    stats = dict(raw=len(raw), duplicates=0, invalid=0, missing=0, final=0)
    records = {}
    for item in raw:
        if any(normalize(item.get(name)) in (None, "-", "—") for name in FIELDS):
            stats["missing"] += 1
        try:
            record = clean_record(item)
        except ValueError:
            stats["invalid"] += 1
            continue
        key = (record["player_id"], record["scope"])
        if key in records:
            stats["duplicates"] += 1
        records[key] = record
    stats["final"] = len(records)
    return records.values(), stats


def clean(raw=RAW, output=CLEAN):
    records, stats = clean_records(json.loads(raw.read_text(encoding="utf-8")))
    LOGGER.info("Player cleaning: %s", stats)
    if stats["final"] < MIN_RECORDS:
        raise ValueError(f"Only {stats['final']} valid player records, minimum is {MIN_RECORDS}")
    frame = pd.DataFrame(records, columns=FIELDS)
    for name in COUNTS:
        frame[name] = frame[name].astype("Int64")
    with atomic_output(output) as temporary:
        frame.to_csv(temporary, index=False)
    return stats


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    clean()
