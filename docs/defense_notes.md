# Oral defense guide

Kazakh-British Technical University (KBTU), Data Collection  
Toktagul Yerdaulet and Amankulov Nuraly · December 1, 2026

## Plain English explanation

A data pipeline is a series of steps that moves data from a source to a place where we can use it. Web scraping means reading information from a website with a program. A dynamic website uses JavaScript to load or change what people see. The DOM is the browser's tree of page elements. A browser can receive more data after the first page opens, then add rows to that tree.

Playwright controls Chromium and can find elements in the DOM. It can click filters and wait for results. Pagination means that results are split into pages. A site can also add rows with a button or while the user scrolls. The player table updates after each Next click. Playwright waits for the new page number and changed rows.

Preprocessing means checking and preparing data. We remove duplicate player IDs within a statistics view. Missing optional values stay empty. Minutes and goal counts become integers. Expected goals and expected assists can have decimals.

SQLite is a database in a file. A primary key identifies one row. UPSERT inserts or updates a row using the player ID and statistics view. Idempotency here means that loading the same batch again leaves the same data and row count.

Apache Airflow makes the steps run in order. A DAG is a map of tasks and their dependencies. A task is one step in that map. A schedule sets when a run starts. A retry lets a failed task try again after a delay. Logs show what happened and help explain failures. Docker packages the software and browser in containers. The project directory shares data with the containers.

The flow is player table, Chromium, raw JSON, cleaning, CSV and SQLite. Airflow runs these stages in order. The live pipeline collected 332 valid unique rows across 12 pages. The scheduled and manual DAG runs both succeeded.

## Ten-minute speaking structure

| Time | Suggested speaker | Topic |
|---|---|---|
| 0:00–1:00 | Toktagul Yerdaulet | Team, purpose and selected site |
| 1:00–3:00 | Toktagul Yerdaulet | Player table analysis and pipeline diagram |
| 3:00–5:00 | Toktagul Yerdaulet | Browser waits, fields and cleaning |
| 5:00–7:00 | Amankulov Nuraly | SQL schema, primary key and load demonstration |
| 7:00–9:00 | Amankulov Nuraly | Airflow, Docker and run evidence |
| 9:00–10:00 | Both | Results, limitations and conclusion |

These are speaking roles only. Both students should practice all sections. Individual contributions will be supplied by the students.

## Live demonstration

1. **What problem does the project solve?** It prepares player statistics for repeatable use in a database.
2. **What is the source?** The official QJ League players page.
3. Show Chromium and the page waits in `src/players/scraper.py`.
4. Show the count and field names of the local raw JSON without displaying individual rows.
5. Open `src/players/cleaner.py`. Show numeric conversion, nulls, deduplication and the 200-row minimum.
6. Show the CSV header and the final count in the cleaning log.
7. Open `sql/create_player_stats.sql` and run the SQLite integrity and count command from the README.
8. Show the DAG dependencies, daily schedule, retry count and retry delay.
9. Open the manual run in Airflow Grid and show all three green tasks. Compare it with the scheduled run.
10. **Why use the desktop viewport?** It showed 23 columns and all required statistics.

## Practice questions

1. **What problem does the project solve?** It prepares player statistics for repeatable use in a database.
2. **What is the source?** The official QJ League players page.
3. **What is a dynamic page?** A page that can change after JavaScript runs.
4. **What is the DOM?** The browser's tree of page elements.
5. **Why Playwright?** It runs a browser and can wait for real page elements.
6. **What is Chromium?** The browser engine and browser used to load the page.
7. **What does headless mean?** The browser runs with no window.
8. **Why use locator waits?** The time needed to load rows may change each run.
9. **Why inspect network activity?** It helps show when the page requests more content.
10. **Why use the desktop viewport?** It showed 23 columns and all required statistics.
11. **What is pagination?** It divides the player list into pages.
12. **What is the raw file?** It contains pseudonymized values before cleaning.
13. **Why use Pandas?** It helps make and write a table for the clean rows.
14. **What is a duplicate?** An extra row for the same player in the same view.
15. **How is the player ID created?** A keyed hash turns a profile route into a pseudonym.
16. **Why keep the key stable?** A changed key creates different IDs for the same players.
17. **Can a pseudonym guarantee privacy?** No. A rare combination of stats can identify a player.
18. **Why is penalties empty?** The chosen Attack view did not display that column.
19. **What if a required value is missing?** The cleaner rejects the row.
20. **What if there are fewer than 200 valid rows?** Cleaning stops with an error.
21. **Can a goal count be zero?** Yes, zero is a valid integer.
22. **What time format is used?** The collection time is in UTC and recorded in ISO format.
23. **What is xG?** Expected goals, a number that measures chance quality.
24. **What is xA?** Expected assists, a number that measures the chance quality of passes.
25. **What is SQLite?** A database stored in a file.
26. **What is a primary key?** A unique identifier for a table row.
27. **What is UPSERT?** Insert a new row or update one with a matching ID.
28. **What is a transaction?** A group of changes that commit or roll back together.
29. **How is reloading checked?** Load the same data twice and compare row counts and values.
30. **What is a DAG?** A directed graph of tasks without a loop.
31. **What order do tasks run in?** Scrape, clean, load.
32. **How often is it scheduled?** Daily at midnight UTC.
33. **What does catchup=False do?** It prevents a backlog of old scheduled runs on startup.
34. **What is a retry?** A later attempt after a task fails.
35. **Where do datasets move between tasks?** Through files in the shared project folder.
36. **Why does Airflow use PostgreSQL?** It stores workflow metadata for the scheduler and web server.
37. **What is Docker used for?** To package Airflow, Python libraries and Chromium together.
38. **What did the tests verify?** Cleaning rules and SQLite behavior using fictional rows.
39. **What evidence would prove a live run?** Real files, SQL checks and a successful run ID with task logs.
40. **What is still pending?** Instructor approval, sharing conditions and the delivery method.
