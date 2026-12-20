CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username TEXT UNIQUE,
    password_hash TEXT,
    balance INTEGER DEFAULT 1000 CHECK (balance >= 0),
    peak_balance INTEGER DEFAULT 1000 CHECK (peak_balance >= 0),
    games_played INTEGER DEFAULT 0 CHECK (games_played >= 0),
    wins INTEGER DEFAULT 0 CHECK (wins >= 0),
    losses INTEGER DEFAULT 0 CHECK (losses >= 0),
    winstreak INTEGER DEFAULT 0 CHECK (winstreak >= 0),
    max_winstreak INTEGER DEFAULT 0 CHECK (max_winstreak >= 0)
);

CREATE TABLE games (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    player_hand TEXT NOT NULL,
    player_score INTEGER,
    dealer_hand TEXT NOT NULL,
    dealer_score INTEGER,
    deck TEXT NOT NULL,
    bet INTEGER CHECK (bet > 0),
    outcome TEXT DEFAULT 'N'
);

CREATE INDEX idx_leaderboard ON users(balance DESC);
CREATE INDEX idx_games ON games(outcome ASC);
