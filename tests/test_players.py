"""Fictional participant stats used only to verify the player pipeline."""
import json
import tempfile
import unittest
from pathlib import Path

from src.players.cleaner import clean, clean_record, clean_records
from src.players.config import FIELDS, SCOPE, URL
from src.players.loader import load
from src.players.scraper import HEADERS, parse_desktop_page, parse_page


def html_row():
    header = "".join(f"<div>{name}</div>" for name in HEADERS)
    fields = ["1", '<a class="player-table-mobile-body__link" '
              'href="/ru/players/fictional-id">Fictional Name</a>',
              "Test Team", "НП", "", "5", "123", "3", "2", "4", "1,2", "—", "0", ""]
    cells = "".join(f"<div>{value}</div>" for value in fields)
    return (f'<div class="players-table-mobile-head"><div class="players-table-mobile__row">'
            f'{header}</div></div><div class="players-table-mobile__item">'
            f'<div class="players-table-mobile__row">{cells}</div></div>')


class PlayerTest(unittest.TestCase):
    def setUp(self):
        self.row = parse_page(html_row(), bytes(32), "2026-12-01T00:00:00+00:00")[0]

    def test_identity_is_pseudonymized(self):
        self.assertEqual(self.row["source_url"], URL)
        self.assertEqual(self.row["scope"], SCOPE)
        self.assertEqual(set(self.row), set(FIELDS))
        raw = json.dumps(self.row)
        for value in ("fictional-id", "Fictional Name", "Test Team"):
            self.assertNotIn(value, raw)
        self.assertNotEqual(self.row["player_id"], parse_page(
            html_row(), b"different-key", self.row["collected_at"])[0]["player_id"])

    def test_numeric_and_missing_fields(self):
        row = clean_record(self.row)
        self.assertEqual(row["xg"], 1.2)
        self.assertEqual(row["matches"], 4)
        self.assertIsNone(row["xa"])
        self.assertIsNone(row["detailed_position"])
        for override in ({"minutes": "-1"}, {"position": ""}, {"goals_assists": "7"}):
            with self.subTest(override=override), self.assertRaises(ValueError):
                clean_record(self.row | override)

    def test_duplicates_and_threshold(self):
        _, stats = clean_records([self.row, self.row, self.row | {"goals": "bad"}])
        self.assertEqual((stats["duplicates"], stats["invalid"], stats["final"]), (1, 1, 1))
        with tempfile.TemporaryDirectory() as temp:
            raw, output = Path(temp) / "raw.json", Path(temp) / "clean.csv"
            raw.write_text(json.dumps([self.row]))
            with self.assertRaisesRegex(ValueError, "minimum is 200"):
                clean(raw, output)
            self.assertFalse(output.exists())

    def test_csv_and_sqlite_batch(self):
        batches = [self.row | {"player_id": f"{n:064x}"} for n in range(200)]
        with tempfile.TemporaryDirectory() as temp:
            raw = Path(temp) / "raw.json"
            output = Path(temp) / "clean.csv"
            db = Path(temp) / "test.db"
            raw.write_text(json.dumps(batches))
            self.assertEqual(clean(raw, output)["final"], 200)
            self.assertEqual(load(output, db), load(output, db))
            self.assertEqual(load(output, db), {
                "total": 200, "unique": 200, "invalid": 0, "integrity": "ok",
                "csv_rows_verified": 200,
            })


    def test_desktop_headers_map_values_in_site_order(self):
        headers = ("№", "Имя игрока", "Кмн Команды", "П Позиция",
                   "ДП Детальная позиция", "М Матчи", "Мин Минуты", "Г Голы",
                   "ГП Голевые передачи", "Г + ГП Гол+пас", "xG Ожидаемые голы",
                   "xA Ожидаемые голевые передачи", "УВ Удары по воротам")
        values = ("1", '<a href="/ru/players/fictional-id">Fictional Name</a>',
                  "Test Team", "НП", "ЦН", "4", "123", "3", "2", "5", "1.2", "0.4", "60")
        head = "".join(f"<th>{header}</th>" for header in headers)
        body = "".join(f"<td>{value}</td>" for value in values)
        html = f"<table><thead><tr>{head}</tr></thead><tbody><tr>{body}</tr></tbody></table>"
        result = parse_desktop_page(html, bytes(32), self.row["collected_at"])[0]
        self.assertEqual(result["player_id"], self.row["player_id"])
        self.assertEqual((result["matches"], result["minutes"], result["goals_assists"]),
                         ("4", "123", "5"))
        self.assertIsNone(result["penalties"])
        self.assertNotIn("Fictional Name", json.dumps(result))
        with self.assertRaisesRegex(ValueError, "column for xa"):
            parse_desktop_page(html.replace("xA Ожидаемые голевые передачи", ""),
                               bytes(32), self.row["collected_at"])
