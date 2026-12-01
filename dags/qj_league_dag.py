"""Daily orchestration for the Freedom QJ League player statistics dataset."""
from datetime import datetime, timedelta, timezone

from airflow import DAG
from airflow.operators.bash import BashOperator

with DAG(
    dag_id="qj_league_data_pipeline",
    description="Collect, clean and load QJ League player statistics",
    start_date=datetime(2026, 1, 1, tzinfo=timezone.utc),
    schedule="0 0 * * *",
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    tags=["football", "data-collection"],
) as dag:
    scrape_players = BashOperator(
        task_id="scrape_players", bash_command="python -m src.players.scraper",
        cwd="/opt/qjl", do_xcom_push=False,
        doc_md="Collect player statistics across the public tables using Chromium.",
    )
    clean_players = BashOperator(
        task_id="clean_players", bash_command="python -m src.players.cleaner",
        cwd="/opt/qjl", do_xcom_push=False,
        doc_md="Validate, normalize and deduplicate player records, then write the clean CSV.",
    )
    load_players = BashOperator(
        task_id="load_players", bash_command="python -m src.players.loader",
        cwd="/opt/qjl", do_xcom_push=False,
        doc_md="Upsert clean records into SQLite and verify contents before committing.",
    )
    scrape_players >> clean_players >> load_players
