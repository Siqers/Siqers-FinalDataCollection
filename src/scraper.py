"""Inspect the live calendar or collect rows using a verified browser profile."""
import argparse
import json
import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from src.calendar_dom import extract_calendar
from src.config import CALENDAR, MIN_RECORDS, RAW, ROOT, atomic_output

LOGGER = logging.getLogger(__name__)
MATCH_FIELDS = ("match_date", "home_team", "away_team", "home_score", "away_score")
OPTIONAL_FIELDS = ("match_id", "round", "season", "tournament")


def open_calendar(page):
    LOGGER.info("Opening %s", CALENDAR)
    response = page.goto(CALENDAR, wait_until="domcontentloaded")
    if response is None or not response.ok:
        raise RuntimeError(f"Calendar navigation failed: HTTP {response.status if response else '?'}")
    target = urlsplit(page.url)
    if target.hostname not in ("qjl.kz", "www.qjl.kz") or target.path.rstrip("/") != "/ru/calendar":
        raise RuntimeError(f"Unexpected calendar destination: {target.hostname}{target.path}")


def inspect(page, interactive):
    from playwright.sync_api import TimeoutError

    def report(response):
        if response.request.resource_type in {"document", "xhr", "fetch"}:
            url = urlsplit(response.url)
            LOGGER.info("Browser response: %s %s%s", response.status, url.netloc, url.path)

    page.on("response", report)
    page.on("requestfailed", lambda request: LOGGER.warning(
        "Browser request failed: %s %s", request.resource_type, request.failure
    ))
    open_calendar(page)
    if interactive:
        LOGGER.info("Use the browser inspector to test filters, then resume.")
        page.pause()
    else:
        try:
            page.wait_for_load_state("networkidle", timeout=8000)
        except TimeoutError:
            LOGGER.info("Page continued making requests after the inspection window")
    LOGGER.info("Browser controls: %s", page.locator(
        "button:visible, select:visible, [role=combobox]:visible"
    ).all_inner_texts())


def field_value(row, spec):
    field = row.locator(spec["selector"])
    if spec.get("optional") and field.count() == 0:
        return None
    if spec.get("attribute"):
        return field.get_attribute(spec["attribute"])
    return field.inner_text()


def collect_view(page, profile, view, target, records, keys):
    from playwright.sync_api import expect

    open_calendar(page)
    for action in view.get("actions", []):
        control = page.locator(action["selector"])
        if "option" in action:
            control.select_option(label=action["option"])
        else:
            control.click()
        if action.get("ready"):
            page.locator(action["ready"]).wait_for(state="visible")
        time.sleep(1)
    page.locator(view["ready"]).wait_for(state="visible")
    rows = page.locator(profile["row"])
    rows.first.wait_for(state="visible")
    collected_at = datetime.now(timezone.utc).isoformat()
    pagination = profile.get("pagination")
    for _ in range(int(profile.get("max_pages_per_view", 30))):
        previous_count = rows.count()
        for row in rows.all():
            fields = profile["fields"]
            status = field_value(row, fields["match_status"])
            if status is None or status.strip() not in profile["completed_labels"]:
                continue
            record = {name: field_value(row, fields[name]) for name in MATCH_FIELDS}
            for name in OPTIONAL_FIELDS:
                record[name] = field_value(row, fields[name]) if name in fields else view.get(name)
            # Qualify source IDs only when inspection has shown they are scoped to a filter.
            if record["match_id"] and profile.get("ids_scoped_to_view"):
                record["match_id"] = ":".join(
                    (record["season"].strip(), record["tournament"].strip(), record["match_id"].strip())
                )
            record.update(match_status="COMPLETED", source_status=status,
                          source_url=page.url, collected_at=collected_at)
            key = tuple(record[name] for name in (
                "match_id", "season", "tournament", "match_date", "home_team", "away_team"))
            if key not in keys:
                keys.add(key)
                records.append(record)
            if len(records) >= target:
                return
        if not pagination:
            return
        if pagination["mode"] == "scroll":
            end = page.locator(pagination["end_marker"])
            if end.is_visible():
                return
            rows.last.scroll_into_view_if_needed()
            expect(rows.nth(previous_count)).to_be_visible()
            time.sleep(1)
            continue
        button = page.locator(pagination["selector"])
        if button.count() == 0 or not button.is_visible() or not button.is_enabled():
            return
        if pagination["mode"] == "next":
            marker = page.locator(pagination["page_marker"])
            old_marker = marker.inner_text()
            button.click()
            expect(marker).not_to_have_text(old_marker, timeout=20000)
            rows.first.wait_for(state="visible")
        elif pagination["mode"] == "append":
            button.click()
            expect(rows.nth(previous_count)).to_be_visible(timeout=20000)
        else:
            raise ValueError("Pagination mode must be next, append or scroll")
        time.sleep(1)


def scrape(output=RAW, inspection=False, headed=False):
    started = time.monotonic()
    profile_path = Path(os.getenv("QJL_UI_PROFILE", str(ROOT / "qjl_ui.json")))
    profile = None
    target = int(os.getenv("QJL_TARGET_RECORDS", "400"))
    if not inspection:
        if target < MIN_RECORDS:
            raise ValueError(f"QJL_TARGET_RECORDS must be at least {MIN_RECORDS}")
        if profile_path.is_file():
            profile = json.loads(profile_path.read_text(encoding="utf-8"))
            if not profile["views"] or not profile["completed_labels"]:
                raise ValueError("At least one verified calendar view and completed status are required")

    from playwright.sync_api import Error, TimeoutError, sync_playwright

    records = []
    with sync_playwright() as playwright:
        browser = None
        try:
            launch = {"headless": not headed}
            if os.getenv("QJL_BROWSER_CHANNEL"):
                launch["channel"] = os.environ["QJL_BROWSER_CHANNEL"]
            browser = playwright.chromium.launch(**launch)
            page = browser.new_page()
            page.set_default_timeout(20000)
            if inspection:
                try:
                    inspect(page, headed)
                except TimeoutError as error:
                    raise RuntimeError("Timed out inspecting calendar") from error
                return 0
            if profile is None:
                open_calendar(page)
                calendar = page.locator(".table-wrapper").filter(has=page.locator(".game-row"))
                calendar.locator(".game-row--completed").first.wait_for(state="visible")
                records = extract_calendar(calendar.evaluate(
                    "(node) => node.outerHTML"), page.url)[:target]
            else:
                keys = set()
                for view in profile["views"]:
                    LOGGER.info("Collecting calendar view: %s", view.get("name", "unnamed"))
                    collect_view(page, profile, view, target, records, keys)
                    LOGGER.info("Unique raw matches so far: %d", len(records))
                    if len(records) >= target:
                        break
                    time.sleep(1)
        except Error as error:
            raise RuntimeError(f"Playwright calendar navigation or extraction failed: {error}") from error
        finally:
            if browser is not None:
                browser.close()

    if not records:
        raise RuntimeError("No completed match rows were collected")
    with atomic_output(output) as temporary:
        temporary.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    LOGGER.info("Saved %d raw rows to %s in %.1f seconds", len(records), output, time.monotonic() - started)
    return len(records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inspect", action="store_true")
    parser.add_argument("--headed", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    scrape(inspection=args.inspect, headed=args.headed)
