# QJ League — Automated Kazakhstan Football Data Pipeline

Kazakh-British Technical University (KBTU) · Data Collection · December 1, 2026  
**Toktagul Yerdaulet and Amankulov Nuraly.** Individual contributions will be supplied by the students. Instructor approval is pending.

The primary source is the public [QJ League player statistics page](https://qjl.kz/ru/players). Playwright opens Chromium and advances through the JavaScript pager. Each page must show a changed active index and rows before extraction. The pipeline writes pseudonymized JSON, validates at least 200 distinct records with Pandas, writes CSV, then loads and verifies the separate SQLite table player_stats in data/players.db. Match modules and artifacts are retained as earlier project work.

The production run collected **332 real records across 12 pages** in 22.7 seconds. Cleaning kept all 332 with zero duplicates and zero invalid records. SQLite reported 332 distinct IDs, integrity ok and 332 CSV rows verified. Both the scheduled and manually triggered runs succeeded in Airflow 2.11.0. Mean DAG duration shown in the UI was 26 seconds. Sixteen tests passed. [Execution evidence](docs/execution_evidence.md) · [Airflow Grid](figures/airflow-success.png) · [Data dictionary](docs/player_pipeline.md)

## Run on macOS

In ordinary Terminal with network access, run:

```sh
cd "$HOME/Desktop/Final DC"
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
if [ ! -f .env ]; then
  (umask 077
   printf 'AIRFLOW_WEBSERVER_SECRET_KEY=%s\nPOSTGRES_PASSWORD=%s\nQJL_PLAYER_ID_KEY=%s\n' \
     "$(openssl rand -hex 32)" "$(openssl rand -hex 24)" "$(openssl rand -hex 32)" > .env)
fi
set -a
source .env
set +a
set -o pipefail
python -m unittest discover -s tests -v
python main.py 2>&1 | tee logs/players-local.txt
```

If .env already exists, ensure it contains every entry from .env.example. If QJL_PLAYER_ID_KEY is missing, add it once using the command below. Retain the same secret for repeat runs.

```sh
(umask 077; printf '\nQJL_PLAYER_ID_KEY=%s\n' "$(openssl rand -hex 32)" >> .env)
```

After a successful local run, verify and repeat the load:

```sh
python -m src.players.loader --verify-only
python -m src.players.loader
python -m src.players.loader --verify-only
sqlite3 -readonly data/players.db 'PRAGMA integrity_check; SELECT count(*), count(DISTINCT player_id) FROM player_stats;'
```

To run a single stage use python -m src.players.scraper, python -m src.players.cleaner, or python -m src.players.loader. The raw and clean files are data/raw/players_raw.json and data/processed/players_clean.csv. Run the host and Airflow workflows sequentially when they share this directory.

## Docker and Airflow

Open Docker Desktop. After the commands above create .env, run:

```sh
docker ps
mkdir -p logs/airflow data/raw data/processed
docker compose config --quiet
docker compose build airflow-scheduler
docker compose run --rm airflow-init
docker compose run --rm airflow-init users create --username qjl-admin \
  --firstname QJ --lastname League --role Admin --email admin@example.invalid
docker compose up -d airflow-scheduler airflow-webserver
```

Set a local UI password when prompted. After the UI starts, run:

```sh
curl --fail http://localhost:8080/health
docker compose exec airflow-scheduler airflow dags list-import-errors
docker compose exec airflow-scheduler airflow jobs check --job-type SchedulerJob --local
docker compose exec airflow-scheduler airflow dags unpause qj_league_data_pipeline
docker compose exec airflow-scheduler airflow dags trigger qj_league_data_pipeline --run-id players_validation_01
```

In the [Airflow UI](http://localhost:8080), open the DAG Grid and then each task log. The scheduler runs scrape_players, clean_players, load_players once a day at 00:00 UTC, with one active run, two retries and a five-minute retry delay. Airflow metadata is stored in PostgreSQL and football data is written to SQLite through the bind mount.

```sh
docker compose exec airflow-scheduler airflow dags list-runs -d qj_league_data_pipeline
docker compose exec airflow-scheduler airflow tasks states-for-dag-run qj_league_data_pipeline players_validation_01
find logs/airflow -type f -path '*players_validation_01*'
python -m src.players.loader --verify-only
```

Use a new run ID for a second manual trigger. Successful evidence includes every page log, final counts and all three task states.

## GitHub and data privacy

Target repository is [Siqers/Siqers-FinalDataCollection](https://github.com/Siqers/Siqers-FinalDataCollection). Git excludes player HTML snapshots, .env, generated datasets, SQLite files and live logs. Review staged files before publication. HMAC IDs are pseudonyms. Distinctive statistics can still identify a youth player, so keep row-level output local while reuse terms are unresolved. See the [technical review PDF](report/project_report.pdf) and the [presentation](presentation/project_presentation.pptx). The original match notes remain historical.

### Private dataset delivery

Confirm with the instructor that the player source and separate restricted submission are accepted. If access and reuse terms allow, use a course LMS submission visible only to authorized staff. Submit the cleaned pseudonymized CSV and SQLite file there, and include raw pseudonymized JSON only if the rubric requires it. Include the data dictionary, source attribution and count evidence. Confirm who can access the submission. If row-level sharing is unclear, ask whether aggregate results and a local demonstration can satisfy the dataset requirement. Keep source HTML, the HMAC key, .env, and unrestricted live logs out of all submissions.

The target repository is prepared for the final source, documentation and reviewed evidence. Before any push, verify the repository and its settings and review the staged paths using git diff --cached --name-only. Add only reviewed files.
