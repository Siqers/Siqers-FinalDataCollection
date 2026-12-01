# Match data dictionary

One cleaned row represents one completed fixture. Names retain their original script. The scraper writes text as read from the source or reads an explicit, verified DOM attribute. The raw JSON also keeps `source_status`, the original label that was mapped to `COMPLETED`.

| Column | SQLite type | Meaning |
|---|---|---|
| match_id | TEXT PK | Source ID, optionally qualified by the observed season and tournament, or SHA-256 of normalized season, tournament, date and teams |
| season | TEXT | Observed season label |
| tournament | TEXT | Observed competition label |
| round | TEXT, nullable | Published round if available |
| match_date | TEXT | ISO date YYYY-MM-DD |
| home_team | TEXT | Home team name |
| away_team | TEXT | Away team name |
| home_score | INTEGER | Non-negative home goals |
| away_score | INTEGER | Non-negative away goals |
| match_status | TEXT | Canonical COMPLETED |
| source_url | TEXT | Public calendar view URL |
| collected_at | TEXT | UTC ISO timestamp for the browser view |
| total_goals | INTEGER | Home goals plus away goals |
| goal_difference | INTEGER | Home goals minus away goals |
| match_result | TEXT | HOME_WIN, AWAY_WIN or DRAW |

Every column except round is required in the cleaned dataset. A missing source ID is allowed in the raw data. An empty round field in CSV maps to SQL NULL. A fixture rescheduled to a different date may receive a different derived ID when the source has no stable identifier.
