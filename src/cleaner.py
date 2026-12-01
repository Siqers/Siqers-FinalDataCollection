"""Validate calendar rows and publish the completed-match CSV."""
import hashlib
import json
import logging
import re
import unicodedata
from datetime import date, datetime, timezone
from urllib.parse import urlsplit

import pandas as pd

from src.config import CLEAN, FIELDS, MIN_RECORDS, RAW, RAW_FIELDS, atomic_output

LOGGER = logging.getLogger(__name__)


def normalize(value):
    if value is None or isinstance(value, (list, dict, bool)):
        return None
    return " ".join(unicodedata.normalize("NFC", str(value)).split()) or None


def score(value):
    if value is None or not re.fullmatch(r"[0-9]{1,9}", value):
        raise ValueError("Expected a non-negative integer score")
    return int(value)


def match_date(value):
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return date.fromisoformat(value).isoformat()
    return datetime.strptime(value, "%d.%m.%Y").date().isoformat()


def clean_record(row):
    record = {field: normalize(row.get(field)) for field in RAW_FIELDS}
    for field in ("season", "tournament", "match_date", "home_team", "away_team",
                  "match_status", "source_url", "collected_at"):
        if record[field] is None:
            raise ValueError(f"Missing {field}")
    if record["match_status"].upper() != "COMPLETED":
        raise ValueError("Match is not marked completed")
    record["match_status"] = "COMPLETED"
    if record["home_team"].casefold() == record["away_team"].casefold():
        raise ValueError("Home and away teams are identical")
    source = urlsplit(record["source_url"])
    if source.scheme != "https" or source.netloc not in ("qjl.kz", "www.qjl.kz"):
        raise ValueError("Unexpected source")
    record["match_date"] = match_date(record["match_date"])
    collected = datetime.fromisoformat(record["collected_at"])
    if collected.tzinfo is None:
        raise ValueError("Collection timestamp must have a timezone")
    record["collected_at"] = collected.astimezone(timezone.utc).isoformat()
    home = record["home_score"] = score(record["home_score"])
    away = record["away_score"] = score(record["away_score"])
    if record["match_id"] is None:
        identity = [record[key].casefold() for key in (
            "season", "tournament", "match_date", "home_team", "away_team")]
        digest = hashlib.sha256(json.dumps(identity, ensure_ascii=False).encode()).hexdigest()
        record["match_id"] = f"derived:{digest}"
    record["total_goals"] = home + away
    record["goal_difference"] = home - away
    record["match_result"] = "HOME_WIN" if home > away else "AWAY_WIN" if away > home else "DRAW"
    return record


def clean_records(rows):
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("Raw JSON must be an array of objects")
    stats = dict(raw=len(rows), duplicates=0, invalid=0, missing=0, final=0)
    exact_rows = set()
    matches = {}
    for row in rows:
        if any(normalize(row.get(field)) is None for field in RAW_FIELDS):
            stats["missing"] += 1
        exact_key = json.dumps(row, ensure_ascii=False, sort_keys=True)
        if exact_key in exact_rows:
            stats["duplicates"] += 1
            continue
        exact_rows.add(exact_key)
        try:
            record = clean_record(row)
        except ValueError as error:
            LOGGER.debug("Excluded raw row: %s", error)
            stats["invalid"] += 1
            continue
        match_id = record["match_id"]
        previous = matches.get(match_id)
        if previous is not None:
            stats["duplicates"] += 1
            if record["collected_at"] < previous["collected_at"]:
                continue
        matches[match_id] = record
    stats["final"] = len(matches)
    frame = pd.DataFrame(matches.values(), columns=FIELDS)
    return frame.sort_values(["match_date", "match_id"]), stats


def clean(raw=RAW, output=CLEAN):
    frame, stats = clean_records(json.loads(raw.read_text(encoding="utf-8")))
    LOGGER.info("Cleaning counts: %s", stats)
    if len(frame) < MIN_RECORDS:
        raise ValueError(f"Only {len(frame)} valid records, minimum is {MIN_RECORDS}")
    with atomic_output(output) as temporary:
        frame.to_csv(temporary, index=False)
    return stats


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    clean()
