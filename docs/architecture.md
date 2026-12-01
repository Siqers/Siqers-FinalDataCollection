# Player statistics architecture

```mermaid
flowchart LR
  A["QJ League player table"] --> B["Playwright and Chromium"]
  B --> C["Pseudonymized raw JSON"] --> D["Pandas cleaning"]
  D --> E["Validated CSV"] --> F["SQLite UPSERT and checks"]
  G["Daily Airflow DAG"] -.-> B
  G -.-> D
  G -.-> F
```

The desktop scraper waits for headings and for each page transition. The cleaner validates the types and the 200-record minimum. The loader parameterizes writes and verifies against the CSV before committing. Airflow starts the three CLIs in sequence. PostgreSQL stores Airflow metadata. The shared project volume carries the player outputs and task logs. [Stage details and data dictionary](player_pipeline.md)
