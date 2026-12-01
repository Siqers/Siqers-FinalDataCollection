"""Load a verified CSV batch into SQLite and check the resulting rows."""
import argparse
import csv
import logging
import sqlite3
from contextlib import closing

from src.config import CLEAN, DB, FIELDS, INTEGERS, MIN_RECORDS, ROOT

LOGGER = logging.getLogger(__name__)
COLUMN_LIST = ", ".join(FIELDS)
UPDATE_LIST = ", ".join(f"{field} = excluded.{field}" for field in FIELDS[1:])
PLACEHOLDERS = ", ".join("?" for _ in FIELDS)
UPSERT = f"""INSERT INTO matches ({COLUMN_LIST}) VALUES ({PLACEHOLDERS})
ON CONFLICT(match_id) DO UPDATE SET {UPDATE_LIST}"""


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("Unexpected cleaned CSV header")
        rows = []
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError("Malformed cleaned CSV row")
            row["round"] = row["round"] or None
            for field in INTEGERS:
                row[field] = int(row[field])
            rows.append(tuple(row[field] for field in FIELDS))
    return rows


def verify(connection, batch):
    integrity = connection.execute("PRAGMA integrity_check").fetchall()
    count, unique, missing, invalid = connection.execute("""
        SELECT count(*), count(DISTINCT match_id),
            count(*) FILTER (WHERE trim(match_id) = '' OR trim(season) = ''
                OR trim(tournament) = '' OR trim(match_date) = ''
                OR trim(home_team) = '' OR trim(away_team) = ''
                OR trim(source_url) = '' OR trim(collected_at) = ''),
            count(*) FILTER (WHERE home_score < 0 OR away_score < 0
                OR typeof(home_score) != 'integer' OR typeof(away_score) != 'integer')
        FROM matches
    """).fetchone()
    if integrity != [("ok",)] or count != unique or missing or invalid:
        raise ValueError("Database validation failed")
    for row in batch:
        stored = connection.execute(
            f"SELECT {COLUMN_LIST} FROM matches WHERE match_id = ?", (row[0],)
        ).fetchone()
        if stored != row:
            raise ValueError(f"CSV/database mismatch for {row[0]}")
    return dict(total=count, unique=unique, missing=missing, invalid_scores=invalid,
                integrity="ok", csv_rows_verified=len(batch))


def load_rows(batch, database):
    ids = [row[0] for row in batch]
    if not batch or len(ids) != len(set(ids)):
        raise ValueError("The batch must contain distinct match IDs")
    database.parent.mkdir(parents=True, exist_ok=True)
    schema = (ROOT / "sql" / "create_table.sql").read_text(encoding="utf-8")
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(schema)
        connection.executemany(UPSERT, batch)
        results = verify(connection, batch)
    LOGGER.info("Rows inserted or updated: %d. SQLite validation: %s", len(batch), results)
    return results


def load(cleaned=CLEAN, database=DB):
    batch = read_csv(cleaned)
    if len(batch) < MIN_RECORDS:
        raise ValueError(f"Cleaned CSV has fewer than {MIN_RECORDS} rows")
    return load_rows(batch, database)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    if args.verify_only:
        with closing(sqlite3.connect(f"{DB.resolve().as_uri()}?mode=ro", uri=True)) as connection:
            print(verify(connection, read_csv(CLEAN)))
    else:
        load()
