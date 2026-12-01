"""UPSERT cleaned player statistics and verify the SQLite transaction."""
import argparse
import csv
import logging
import sqlite3
from contextlib import closing

from src.config import MIN_RECORDS, ROOT
from src.players.cleaner import clean_record
from src.players.config import CLEAN, DB, FIELDS

LOGGER = logging.getLogger(__name__)
COLUMNS = ", ".join(FIELDS)
VALUES = ", ".join("?" for _ in FIELDS)
UPDATES = ", ".join(f"{field} = excluded.{field}" for field in FIELDS[2:])


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("Unexpected player CSV columns")
        data = [clean_record(row) for row in reader]
    return [tuple(row[field] for field in FIELDS) for row in data]


def verify(connection, batch):
    integrity = connection.execute("PRAGMA integrity_check").fetchall()
    total, unique, invalid = connection.execute("""
        SELECT count(*), count(DISTINCT player_id || ':' || scope),
               count(*) FILTER (WHERE minutes < 0 OR matches < 0 OR goals < 0
                  OR assists < 0 OR penalties < 0 OR xg < 0 OR xa < 0
                  OR trim(position) = '' OR trim(collected_at) = '')
        FROM player_stats
    """).fetchone()
    if integrity != [("ok",)] or total != unique or invalid:
        raise ValueError("Player SQLite validation failed")
    for row in batch:
        actual = connection.execute(
            f"SELECT {COLUMNS} FROM player_stats WHERE player_id = ? AND scope = ?", row[:2],
        ).fetchone()
        if actual != row:
            raise ValueError("Player SQLite row does not match the CSV")
    return dict(total=total, unique=unique, invalid=invalid, integrity="ok",
                csv_rows_verified=len(batch))


def load_rows(batch, database):
    if not batch or len({row[:2] for row in batch}) != len(batch):
        raise ValueError("The player batch must contain distinct IDs in each view")
    database.parent.mkdir(parents=True, exist_ok=True)
    schema = (ROOT / "sql" / "create_player_stats.sql").read_text(encoding="utf-8")
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(schema)
        connection.executemany(
            f"INSERT INTO player_stats ({COLUMNS}) VALUES ({VALUES}) "
            f"ON CONFLICT(player_id, scope) DO UPDATE SET {UPDATES}", batch,
        )
        result = verify(connection, batch)
    LOGGER.info("Upserted %d player rows. SQLite: %s", len(batch), result)
    return result


def load(cleaned=CLEAN, database=DB):
    batch = read_csv(cleaned)
    if len(batch) < MIN_RECORDS:
        raise ValueError(f"At least {MIN_RECORDS} valid player rows are required")
    return load_rows(batch, database)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    if args.verify_only:
        with closing(sqlite3.connect(f"{DB.resolve().as_uri()}?mode=ro", uri=True)) as db:
            print(verify(db, read_csv(CLEAN)))
    else:
        load()
