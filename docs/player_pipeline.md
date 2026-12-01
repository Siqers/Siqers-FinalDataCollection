# Player statistics pipeline

The live diagnostic showed 30 players and 12 pages in the mobile pager. The responsive mobile table showed six columns. The desktop table at 1440×900 showed 23 columns and populated its initially empty headers after rendering. The scraper waits for the desktop headings and maps validated names to row cells. The Attack tab did not show penalties, so this field remains null. The scraper waits for the active page number and first row to change, rejects repeated batches, and checks the last visible page number before saving. Live Chromium successfully read 332 rows across 12 pages on December 1, 2026.

| Field | Meaning |
|---|---|
| player_id | Stable HMAC-SHA256 pseudonym when the secret and profile route are unchanged |
| scope | Default outfield attack view. Tournament and date coverage require live confirmation. |
| position, detailed_position | Published position codes. Detailed position can be NULL. |
| goals_assists, goals, assists, matches, minutes | Non-negative integer counts. Goals plus assists is validated. |
| penalties | Published non-negative integer metric, nullable. Its precise definition needs confirmation. |
| xg, xa | Expected goals and assists, nullable non-negative real values |
| source_url, collected_at | Public statistics table URL and UTC collection time |

The composite key is (player_id, scope). The raw, clean and SQLite outputs exclude names, profile links, photos, teams and ranks. The cleaner enforces the minimum of 200 unique valid rows. SQLite uses a transaction, UPSERT, integrity checks, and a comparison of each incoming CSV row against the stored values.

The saved snapshot yielded 30 valid rows, with zero duplicates, invalid rows and missing fields. An in-memory parse followed by two loads into a temporary database returned 30 unique rows both times and integrity ok. A separate 200-row integration test uses explicitly fictional data. Production collection and both Airflow runs succeeded. [Execution evidence](execution_evidence.md)

For the defense, show the first page and next arrow, then the Playwright condition that waits for a new index and changed rows. Show sanitized column names, the 200-record gate, and the two SQLite verification outputs. If available, use the Airflow Grid to show the three successful tasks and actual page counts. Clearly label the supplied 30-row HTML experiment and fictional integration tests. Explain why stable pseudonyms and reuse permission are separate questions.
