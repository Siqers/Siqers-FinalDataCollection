"""Collect the complete default player view through Chromium pagination."""
import hashlib
import hmac
import json
import logging
import os
import re
import time
from datetime import datetime, timezone
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from src.config import atomic_output
from src.players.config import RAW, SCOPE, URL

LOGGER = logging.getLogger(__name__)
ROW = ".players-table-mobile__item .players-table-mobile__row"
PLAYER_LINK = "a.player-table-mobile-body__link"
ACTIVE = ".table-pagination__link--active"
NEXT = ".table-pagination__arrow-next"
COLUMN_ORDER = (
    "position", "detailed_position", "goals_assists", "minutes", "goals",
    "assists", "matches", "xg", "xa", "penalties",
)
HEADERS = (
    "№", "Имя игрока", "Кмн Команды", "П Позиция", "ДП Детальная позиция",
    "Г + ГП Гол+пас", "Мин Минуты", "Г Голы", "ГП Голевые передачи", "М Матчи",
    "xG Ожидаемые голы", "xA Ожидаемые голевые передачи", "Пен Пенальти", "",
)


DESKTOP_HEADERS = {
    "position": ("П", "Позиция"),
    "detailed_position": ("ДП", "Детальная позиция"),
    "matches": ("М", "Матчи"),
    "minutes": ("Мин", "Минуты"),
    "goals": ("Г", "Голы"),
    "assists": ("ГП", "Голевые передачи"),
    "goals_assists": ("Г + ГП", "Гол+пас"),
    "xg": ("xG", "Ожидаемые голы"),
    "xa": ("xA", "Ожидаемые голевые передачи"),
    "penalties": ("Пен", "Пенальти"),
}
REQUIRED_HEADERS = ("№", "Имя игрока", *(
    label for field, (label, _) in DESKTOP_HEADERS.items() if field != "penalties"
))
DESKTOP_PLAYER_LINK = 'a[href^="/ru/players/"]'


def pseudonym(href, key):
    route = urlsplit(href).path.rstrip("/")
    if not re.fullmatch(r"/ru/players/[^/]+", route):
        raise ValueError("Unexpected player profile route")
    return hmac.new(key, route.encode(), hashlib.sha256).hexdigest()


def parse_desktop_page(html, key, collected_at):
    """Validate semantic headers and map their indexes to each desktop row."""
    document = BeautifulSoup(html, "html.parser")
    header = document.select_one("thead tr")
    if header is None:
        raise ValueError("Desktop statistics header missing")
    labels = [" ".join(cell.get_text(" ", strip=True).split())
              for cell in header.find_all("th", recursive=False)]
    columns = {}
    for field, (label, explanation) in DESKTOP_HEADERS.items():
        indexes = [index for index, value in enumerate(labels)
                   if value in (label, f"{label} {explanation}")]
        if len(indexes) > 1 or (not indexes and field != "penalties"):
            raise ValueError(f"Expected one desktop statistics column for {field}")
        if indexes:
            columns[field] = indexes[0]
    if labels.count("Имя игрока") != 1:
        raise ValueError("Expected one player identity column")
    identity_column = labels.index("Имя игрока")
    records = []
    for row in document.select("tbody tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) != len(labels):
            raise ValueError("Desktop statistics row width differs from the header")
        link = cells[identity_column].select_one(DESKTOP_PLAYER_LINK)
        if link is None:
            raise ValueError("Player profile link missing from desktop identity column")
        values = {field: cells[index].get_text(" ", strip=True)
                  for field, index in columns.items()}
        values.setdefault("penalties", None)
        records.append(dict(values, player_id=pseudonym(link["href"], key), scope=SCOPE,
                            source_url=URL, collected_at=collected_at))
    if not records:
        raise ValueError("No desktop player rows found")
    return records


def parse_page(html, key, collected_at):
    document = BeautifulSoup(html, "html.parser")
    header = document.select_one(".players-table-mobile-head .players-table-mobile__row")
    if header is None or tuple(
        cell.get_text(" ", strip=True) for cell in header.find_all(recursive=False)
    ) != HEADERS:
        raise ValueError("Unexpected player statistics columns")
    records = []
    for row in document.select(ROW):
        cells = row.find_all(recursive=False)
        link = row.select_one(PLAYER_LINK)
        if len(cells) != len(HEADERS) or link is None:
            raise ValueError("Unexpected player statistics row structure")
        player_id = pseudonym(link.get("href", ""), key)
        values = [cell.get_text(" ", strip=True) for cell in cells[3:13]]
        records.append(dict(zip(COLUMN_ORDER, values), player_id=player_id, scope=SCOPE,
                            source_url=URL, collected_at=collected_at))
    if not records:
        raise ValueError("No player rows found")
    return records


DESKTOP_READY = r"""({ number, previous, required, active, link }) => {
    const normalize = text => text.replace(/\s+/g, ' ').trim();
    const visible = element => element.getClientRects().length > 0;
    const pagers = [...document.querySelectorAll('.table-pagination')].filter(visible);
    if (!pagers.some(pager => normalize(pager.querySelector(active)?.textContent || '') === String(number))) {
        return false;
    }
    return [...document.querySelectorAll('table')].filter(visible).some(table => {
        const labels = [...table.querySelectorAll('thead tr:first-child th')].map(
            header => normalize(header.innerText)
        );
        const first = table.querySelector('tbody tr')?.querySelector(link)?.getAttribute('href');
        return required.every(label => labels.includes(label)) && first && first !== previous;
    });
}"""


def scrape(output=RAW):
    from playwright.sync_api import sync_playwright

    secret = os.getenv("QJL_PLAYER_ID_KEY", "")
    if not re.fullmatch(r"[0-9a-fA-F]{64}", secret):
        raise ValueError("Set QJL_PLAYER_ID_KEY to 64 hex digits. Keep it stable and private.")
    key = bytes.fromhex(secret)
    records = []
    page_signatures = set()
    started = time.monotonic()
    LOGGER.info("Opening %s", URL)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.set_default_timeout(20000)
            response = page.goto(URL, wait_until="domcontentloaded")
            if response is None or not response.ok:
                raise RuntimeError(f"Players page HTTP status: {response.status if response else 'unknown'}")
            table = page.locator("table:visible").filter(
                has=page.locator("thead th").filter(has_text=re.compile(r"^\s*Имя игрока\s*$"))
            )
            pager = page.locator(".table-pagination:visible").filter(has=page.locator(ACTIVE))
            next_button = pager.locator(NEXT)
            collected_at = datetime.now(timezone.utc).isoformat()
            previous = None
            highest_page_seen = 1
            for number in range(1, 101):
                page.wait_for_function(DESKTOP_READY, arg={
                    "number": number, "previous": previous,
                    "required": REQUIRED_HEADERS, "active": ACTIVE, "link": DESKTOP_PLAYER_LINK,
                })
                batch = parse_desktop_page(table.evaluate("(node) => node.outerHTML"), key, collected_at)
                signature = frozenset(row["player_id"] for row in batch)
                if signature in page_signatures:
                    raise RuntimeError(f"Page {number} repeated a previously collected set of rows")
                page_signatures.add(signature)
                records.extend(batch)
                LOGGER.info("Page %d: %d rows; penalties column %s", number, len(batch),
                            "unavailable" if batch[0]["penalties"] is None else "present")
                visible_numbers = [
                    int(label.strip()) for label in pager.locator(".table-pagination__link").all_inner_texts()
                    if label.strip().isdigit()
                ]
                highest_page_seen = max(highest_page_seen, *visible_numbers, number)
                if "table-pagination__arrow--disabled" in (next_button.get_attribute("class") or ""):
                    if not visible_numbers or number != highest_page_seen:
                        raise RuntimeError(f"Next arrow disabled before the final page (page {number})")
                    page_count = number
                    break
                previous = table.locator("tbody tr").first.locator(DESKTOP_PLAYER_LINK).get_attribute("href")
                time.sleep(1)
                next_button.click()
            else:
                raise RuntimeError("Player pagination exceeded the 100-page safety limit")
        finally:
            browser.close()
    with atomic_output(output) as temporary:
        temporary.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    LOGGER.info("Saved %d rows from %d pages in %.1f seconds", len(records), page_count,
                time.monotonic() - started)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    scrape()
