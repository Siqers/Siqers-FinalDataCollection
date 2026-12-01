CREATE TABLE IF NOT EXISTS matches (
    match_id TEXT PRIMARY KEY NOT NULL CHECK (length(trim(match_id)) > 0),
    season TEXT NOT NULL CHECK (length(trim(season)) > 0),
    tournament TEXT NOT NULL CHECK (length(trim(tournament)) > 0),
    round TEXT,
    match_date TEXT NOT NULL CHECK (length(match_date) = 10 AND date(match_date) IS NOT NULL),
    home_team TEXT NOT NULL CHECK (length(trim(home_team)) > 0),
    away_team TEXT NOT NULL CHECK (length(trim(away_team)) > 0),
    home_score INTEGER NOT NULL CHECK (typeof(home_score) = 'integer' AND home_score >= 0),
    away_score INTEGER NOT NULL CHECK (typeof(away_score) = 'integer' AND away_score >= 0),
    match_status TEXT NOT NULL CHECK (match_status = 'COMPLETED'),
    source_url TEXT NOT NULL CHECK (length(trim(source_url)) > 0),
    collected_at TEXT NOT NULL CHECK (length(trim(collected_at)) > 0),
    total_goals INTEGER NOT NULL CHECK (total_goals = home_score + away_score),
    goal_difference INTEGER NOT NULL CHECK (goal_difference = home_score - away_score),
    match_result TEXT NOT NULL CHECK (match_result = CASE
        WHEN home_score > away_score THEN 'HOME_WIN'
        WHEN home_score < away_score THEN 'AWAY_WIN'
        ELSE 'DRAW' END)
);
