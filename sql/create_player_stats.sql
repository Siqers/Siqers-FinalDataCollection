CREATE TABLE IF NOT EXISTS player_stats (
    player_id TEXT NOT NULL CHECK (length(player_id) = 64),
    scope TEXT NOT NULL,
    position TEXT NOT NULL CHECK (length(trim(position)) > 0),
    detailed_position TEXT,
    goals_assists INTEGER NOT NULL CHECK (goals_assists = goals + assists),
    minutes INTEGER NOT NULL CHECK (typeof(minutes) = 'integer' AND minutes >= 0),
    goals INTEGER NOT NULL CHECK (typeof(goals) = 'integer' AND goals >= 0),
    assists INTEGER NOT NULL CHECK (typeof(assists) = 'integer' AND assists >= 0),
    matches INTEGER NOT NULL CHECK (typeof(matches) = 'integer' AND matches >= 0),
    penalties INTEGER CHECK (penalties IS NULL OR (typeof(penalties) = 'integer' AND penalties >= 0)),
    xg REAL CHECK (xg IS NULL OR (typeof(xg) IN ('real', 'integer') AND xg >= 0)),
    xa REAL CHECK (xa IS NULL OR (typeof(xa) IN ('real', 'integer') AND xa >= 0)),
    source_url TEXT NOT NULL CHECK (source_url = 'https://qjl.kz/ru/players'),
    collected_at TEXT NOT NULL,
    PRIMARY KEY (player_id, scope)
);
