CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username TEXT UNIQUE,
    password_hash TEXT,
    balance INTEGER DEFAULT 1000,
    peak_balance INTEGER DEFAULT 1000,
    games_played INTEGER DEFAULT 0,
    wins INTEGER DEFAULT 0,
    losses INTEGER DEFAULT 0,
    winstreak INTEGER DEFAULT 0,
    max_winstreak INTEGER DEFAULT 0
);

CREATE TABLE games (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    player_hand TEXT NOT NULL,
    player_score INTEGER,
    dealer_hand TEXT NOT NULL,
    dealer_score INTEGER,
    deck TEXT NOT NULL,
    bet INTEGER,
    outcome TEXT DEFAULT 'N'
);

CREATE INDEX idx_leaderboard ON users(balance DESC);
CREATE INDEX idx_games ON games(outcome ASC);
