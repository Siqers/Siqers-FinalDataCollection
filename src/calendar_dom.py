"""Extract team-level data from the observed rendered QJ League calendar."""
import re
from datetime import datetime, timezone
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from src.config import CALENDAR

MONTHS = dict(zip(
    "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split(),
    range(1, 13),
))


def extract_calendar(html, url=CALENDAR):
    document = BeautifulSoup(html, "html.parser")
    captured = datetime.now(timezone.utc).isoformat()
    records = []
    for row in document.select(".table-wrapper .game-row--completed"):
        teams = row.select(".game-row__club_name")
        raw_score = row.select_one(".game-row__score").get_text(strip=True)
        home, away = re.fullmatch(r"(\d+)\s*[-–:]\s*(\d+)", raw_score).groups()
        tournament, season = row.select_one(".game-row__info--first").get_text(
            " ", strip=True
        ).rsplit(",", 1)
        raw_date = row.parent.select_one(":scope > .tour-date").get_text(" ", strip=True)
        day, month = raw_date.split(",", 1)[0].lower().split()
        date = f"{int(day):02d}.{MONTHS[month]:02d}.{season.strip()}"
        source = urljoin(url, row.select_one("a.game-row__opponents")["href"])
        match_id = re.fullmatch(r"/ru/matches/(\d+)/?", urlsplit(source).path).group(1)
        records.append(dict(
            match_id=match_id, season=season, tournament=tournament,
            round=row.parent.parent.select_one(":scope > h2").get_text(" ", strip=True),
            match_date=date, home_team=teams[0].get_text(), away_team=teams[1].get_text(),
            home_score=home, away_score=away, match_status="COMPLETED",
            source_url=source, collected_at=captured, source_date=raw_date,
            source_score=raw_score, source_status="game-row--completed",
        ))
    return records
