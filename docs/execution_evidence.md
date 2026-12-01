# Execution evidence

## Production player statistics

Source is the default desktop Attack table at https://qjl.kz/ru/players. On December 1, 2026, the macOS Terminal run took 22.7 seconds. Chromium scraped 12 pages. Pages 1–11 held 30 rows each and page 12 held two rows. Cleaning accepted all 332 rows with zero duplicates and zero invalid records. The missing counter counts rows with at least one missing field. SQL confirmed 332 null penalties and 28 null detailed positions. xG and xA had no nulls.

| Check | Verified result |
|---|---|
| SQLite rows and distinct player IDs | 332 and 332 |
| SQLite integrity | ok |
| Invalid rows | 0 |
| CSV rows compared against SQLite | 332 |
| Repeat Airflow loading | Both runs upserted 332 rows and reported 332 distinct IDs |
| Unit tests | 16 passed |

Local commands include `python main.py`, `python -m src.players.loader --verify-only`, and `python3 -m unittest discover -s tests -v`. The public browse and load evidence consists of excerpts of actual logs. [Local evidence](../logs/evidence/local-players.txt) · [Airflow evidence](../logs/evidence/airflow-players.txt)

## Airflow runs

Docker image is Apache Airflow 2.11.0. The Airflow UI shows two successful runs, no import errors and a mean duration of 26 seconds. Both runs executed on December 1, 2026 UTC. Logical dates are part of the run IDs. [Airflow Grid screenshot](../figures/airflow-success.png)

| Run ID | Actual start UTC | Approx. duration | scrape_players | clean_players | load_players |
|---|---:|---:|---|---|---|
| `scheduled__2026-11-30T00:00:00+00:00` | 17:56:13 | 27 s | success | success | success |
| `manual__2026-12-01T17:56:55.628159+00:00` | 17:56:56 | 24 s | success | success | success |

All six task logs report attempt 1 of 3. Two retries with a five-minute delay are configured. No retries were needed. The schedule is daily at 00:00 UTC with catchup disabled and one active run at a time.

| Task | Scheduled success UTC | Manual success UTC |
|---|---:|---:|
| scrape_players | 17:56:38.154 | 17:57:19.211 |
| clean_players | 17:56:39.542 | 17:57:19.953 |
| load_players | 17:56:40.410 | 17:57:20.614 |

The scraper logs report 332 rows from 12 pages in each run. Both cleaner and loader logs confirm the production counts above. Full runtime logs remain local under logs/airflow. The historical session log records an earlier attempt from a restricted shell. The successful runs came from the student's Docker Desktop environment.

## Remaining submission items

Instructor approval for the player-statistics scope and two-person team, verified individual contributions, and data redistribution conditions are pending. The original assignment used match-specific fields and task names. The player version meets the demonstrated technical workflow and uses the revised domain fields and task names. Confirm that the revised scope is acceptable before submission and follow the private delivery procedure in the README.

## Acceptance review

| Original requirements | Status |
|---|---|
| 1–5. Dynamic site, Playwright, rendered content, structured data, at least 200 unique cleaned rows | Verified for the players source |
| 6–9. Deduplication, missing-value handling, text normalization and type conversion | Verified in source and tests, with production counts in the logs |
| 10–13. SQLite file, schema, separate creation script and loading | Verified, including all 332 stored rows against CSV |
| 14–20. Airflow orchestration, daily schedule, dependencies, logging, retries, successful run and preserved evidence | Verified. Retry configuration is present and both runs succeeded on their first attempts. |
| 21–25. Executable source, artifacts, README, titled report and 5–8 slides | Verified locally. Private delivery of the data artifacts still requires approval. |
| 26. Public GitHub submission | Target repository identified. Publication and instructor approval remain open. |

[SQLite verification output](../logs/evidence/sqlite-players.txt)
