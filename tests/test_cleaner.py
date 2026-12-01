"""Small fictional records for unit testing only."""
import tempfile
import unittest
from pathlib import Path

from src.cleaner import clean, clean_record, clean_records


def fixture(**updates):
    row = {
        "match_id": "test:1", "season": "2026", "tournament": " Test  Cup ",
        "round": None, "match_date": "04.05.2026", "home_team": " Team  A ",
        "away_team": "Team B", "home_score": " 2 ", "away_score": "1",
        "match_status": "COMPLETED", "source_url": "https://qjl.kz/ru/calendar",
        "collected_at": "2026-05-05T00:00:00+00:00",
    }
    row.update(updates)
    return row


class CleanerTest(unittest.TestCase):
    def test_duplicate_removal_and_accounting(self):
        row = fixture()
        _, stats = clean_records([row, row.copy(), fixture(home_score="3")])
        self.assertEqual(stats, dict(raw=3, duplicates=2, invalid=0, missing=3, final=1))

    def test_missing_essential_field(self):
        frame, stats = clean_records([fixture(home_team=" ")])
        self.assertTrue(frame.empty)
        self.assertEqual(stats["invalid"], 1)

    def test_invalid_scores(self):
        for bad in ("-2", "1.5", "2.0", "unknown", None, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                clean_record(fixture(home_score=bad))

    def test_field_conversion_and_results(self):
        for away, expected in (("1", "HOME_WIN"), ("2", "DRAW"), ("3", "AWAY_WIN")):
            record = clean_record(fixture(away_score=away))
            self.assertEqual(record["match_result"], expected)
            self.assertIsInstance(record["home_score"], int)
            self.assertEqual(record["total_goals"], 2 + int(away))
            self.assertEqual(record["goal_difference"], 2 - int(away))
            self.assertEqual(record["match_date"], "2026-05-04")
            self.assertEqual(record["tournament"], "Test Cup")
            self.assertEqual(record["home_team"], "Team A")

    def test_stable_identifier(self):
        first = clean_record(fixture(match_id=None))
        second = clean_record(fixture(match_id=None, home_team="Team A",
                                      match_date="2026-05-04", home_score="4"))
        other = clean_record(fixture(match_id=None, season="2025"))
        self.assertEqual(first["match_id"], second["match_id"])
        self.assertNotEqual(first["match_id"], other["match_id"])

    def test_non_completed_matches(self):
        for status in ("UPCOMING", "POSTPONED", "CANCELLED"):
            with self.subTest(status=status), self.assertRaises(ValueError):
                clean_record(fixture(match_status=status))

    def test_batch_minimum_prevents_writing_csv(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.json"
            output = Path(directory) / "clean.csv"
            raw.write_text("[]", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "minimum is 200"):
                clean(raw, output)
            self.assertFalse(output.exists())
