"""Run the same stages used by Airflow."""
import logging
import time

from src.players.scraper import scrape


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    logger = logging.getLogger(__name__)
    started = time.monotonic()
    logger.info("QJ League pipeline started")
    try:
        scrape()
        from src.players.cleaner import clean
        from src.players.loader import load
        clean()
        load()
    except Exception:
        logger.exception("Pipeline failed after %.1f seconds", time.monotonic() - started)
        return 1
    logger.info("Pipeline finished in %.1f seconds", time.monotonic() - started)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
