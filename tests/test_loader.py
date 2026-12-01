"""SQLite tests use a temporary database and fictional rows."""
import csv
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from test_cleaner import fixture

from src.cleaner import clean_record
from src.config import FIELDS
from src.loader import load_rows, read_csv


class LoaderTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.database = Path(directory.name) / "unit.db"

    def batch(self, **updates):
        record = clean_record(fixture(**updates))
        return [tuple(record[key] for key in FIELDS)]

    def test_create_insert_and_repeat(self):
        batch = self.batch()
        first = load_rows(batch, self.database)
        second = load_rows(batch, self.database)
        self.assertEqual(first, second)
        self.assertEqual(first, dict(total=1, unique=1, missing=0, invalid_scores=0,
                                     integrity="ok", csv_rows_verified=1))
        with closing(sqlite3.connect(self.database)) as connection:
            column_info = connection.execute("PRAGMA table_info(matches)").fetchall()
            self.assertEqual(column_info[0][1], "match_id")
            self.assertEqual(column_info[0][5], 1)
            self.assertEqual(connection.execute("SELECT home_score FROM matches").fetchone(), (2,))

    def test_updates_existing_match(self):
        load_rows(self.batch(), self.database)
        result = load_rows(self.batch(home_score="4"), self.database)
        self.assertEqual(result["total"], 1)
        with closing(sqlite3.connect(self.database)) as connection:
            self.assertEqual(connection.execute("SELECT home_score FROM matches").fetchone(), (4,))

    def test_transaction_rolls_back_on_invalid_score(self):
        load_rows(self.batch(), self.database)
        row = list(self.batch(match_id="test:2")[0])
        row[FIELDS.index("away_score")] = -1
        with self.assertRaises(sqlite3.IntegrityError):
            load_rows(self.batch(home_score="7") + [tuple(row)], self.database)
        with closing(sqlite3.connect(self.database)) as connection:
            self.assertEqual(connection.execute("SELECT home_score FROM matches").fetchall(), [(2,)])

    def test_csv_round_trip(self):
        path = self.database.with_suffix(".csv")
        batch = self.batch()
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(FIELDS)
            writer.writerows(batch)
        self.assertEqual(read_csv(path), batch)
