CREATE TABLE users (
    id INTEGER AUTO_INCREMENT PRIMARY KEY,
    username TEXT UNIQUE,
    password_hash TEXT,
    balance REAL DEFAULT 1000.0,
    last_claim TEXT DEFAULT CURRENT_TIMESTAMP,
    peak_balance REAL DEFAULT 1000.0,
    games_played INTEGER DEFAULT 0,
    wins INTEGER DEFAULT 0,
    losses INTEGER DEFAULT 0,
    winstreak INTEGER DEFAULT 0,
    max_winstreak INTEGER DEFAULT 0
);

CREATE TABLE games (
    id INTEGER PRIMARY KEY,
    user_id INTEGER REFERENCES user(id)
    bet REAL,
    outcome TEXT,
    player_hand TEXT,
    bot_hand TEXT
);

CREATE INDEX idx_leaderboard ON users(balance DESC);
CREATE INDEX idx_search ON users(username);
