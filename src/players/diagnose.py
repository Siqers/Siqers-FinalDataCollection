"""Compare player table layouts without collecting or printing player records."""
import json

from playwright.sync_api import Error, sync_playwright

from src.players.config import URL
from src.players.scraper import ACTIVE, NEXT, ROW

PROBE = r"""({row, active, next}) => {
    const visible = element => Boolean(element?.getClientRects().length);
    const headers = element => Array.from(element.children, cell => ({
        label: cell.innerText.replace(/\s+/g, ' ').trim(),
        text: cell.textContent.replace(/\s+/g, ' ').trim(),
        class: cell.className
    }));
    return {
        viewport: [innerWidth, innerHeight],
        mobile: Array.from(document.querySelectorAll('.players-table-mobile'), table => ({
            visible: visible(table),
            headers: Array.from(table.querySelectorAll('.players-table-mobile-head .players-table-mobile__row'), headers),
            rows: table.querySelectorAll(row).length,
            widths: [...new Set(Array.from(table.querySelectorAll(row), element => element.children.length))],
            tooltipCount: table.querySelectorAll('.players-table-mobile-head .popper').length
        })),
        desktop: Array.from(document.querySelectorAll('table'), table => ({
            visible: visible(table),
            headers: Array.from(table.querySelectorAll('thead tr'), headers),
            rows: table.querySelectorAll('tbody tr').length
        })),
        pagers: Array.from(document.querySelectorAll('.table-pagination'), pager => ({
            visible: visible(pager), pages: pager.closest('[pages]')?.getAttribute('pages'),
            active: pager.querySelector(active)?.textContent.trim(),
            nextVisible: visible(pager.querySelector(next))
        }))
    };
}"""


def main():
    configurations = {
        "mobile": dict(viewport={"width": 430, "height": 900}, is_mobile=True, has_touch=True),
        "desktop": dict(viewport={"width": 1440, "height": 900}),
    }
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            for layout, options in configurations.items():
                page = browser.new_page(**options)
                try:
                    response = page.goto(URL, wait_until="domcontentloaded", timeout=20000)
                    print(json.dumps({"layout": layout, "http": response.status if response else None}))
                    previous = None
                    for delay in (0, 250, 500, 1000, 2000, 4000):
                        if delay:
                            page.wait_for_timeout(delay)
                        result = page.evaluate(PROBE, {"row": ROW, "active": ACTIVE, "next": NEXT})
                        if result != previous:
                            print(json.dumps({"layout": layout, "step_delay_ms": delay,
                                              **result}, ensure_ascii=False))
                            previous = result
                except Error as error:
                    # Avoid dumping page dumps, URLs from redirects or browser call details.
                    kinds = ("ERR_NAME_NOT_RESOLVED", "ERR_CONNECTION_REFUSED",
                             "ERR_INTERNET_DISCONNECTED")
                    reason = next((kind for kind in kinds if kind in str(error)), type(error).__name__)
                    print(json.dumps({"layout": layout, "browser_error": reason}))
                finally:
                    page.close()
        finally:
            browser.close()


if __name__ == "__main__":
    main()
