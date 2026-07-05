CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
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
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id),
    bet REAL,
    outcome TEXT,
    player_hand TEXT,
    bot_hand TEXT
);

CREATE TABLE save (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id),
    player_hand TEXT NOT NULL,
    dealer_hand TEXT NOT NULL,
    deck TEXT NOT NULL,
    game_over NUMERIC DEFAULT 0 CHECK (game_over IN (0, 1))
);

CREATE INDEX idx_leaderboard ON users(balance DESC);
