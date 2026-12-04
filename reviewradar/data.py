import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

from reviewradar.schema import DATASET_COLUMNS, RAW_COLUMNS

REVIEW_COLUMNS = [*RAW_COLUMNS, "votes_up", "playtime_at_review"]
GAME_COLUMNS = [
    "app_id",
    "name",
    "genre",
    "release_date",
    "is_free",
    "price_usd",
    "metacritic",
    "reviews_total",
    "positive_share",
    "multiplayer",
    "in_app_purchases",
    "steam_genres",
    "current_players",
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS reviews (
    recommendation_id TEXT PRIMARY KEY,
    app_id INTEGER NOT NULL,
    game TEXT NOT NULL,
    genre TEXT,
    text TEXT NOT NULL,
    voted_up INTEGER NOT NULL,
    created_at INTEGER NOT NULL,
    votes_up INTEGER,
    playtime_at_review INTEGER
);

CREATE TABLE IF NOT EXISTS games (
    app_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    genre TEXT,
    release_date TEXT,
    is_free INTEGER,
    price_usd REAL,
    metacritic INTEGER,
    reviews_total INTEGER,
    positive_share REAL,
    multiplayer INTEGER,
    in_app_purchases INTEGER,
    steam_genres TEXT,
    current_players INTEGER
);
"""


def connect(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    return conn


def count(conn, table):
    return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def save_rows(path, table, columns, rows):
    placeholders = ", ".join("?" * len(columns))
    sql = f"INSERT OR REPLACE INTO {table} ({', '.join(columns)}) VALUES ({placeholders})"
    with closing(connect(path)) as conn, conn:
        before = count(conn, table)
        conn.executemany(sql, [[row[column] for column in columns] for row in rows])
        return count(conn, table) - before


def save_reviews(path, reviews):
    return save_rows(path, "reviews", REVIEW_COLUMNS, reviews)


def save_game_stats(path, stats):
    return save_rows(path, "games", GAME_COLUMNS, [stats])


def load_table(path, table, columns, order):
    with closing(connect(path)) as conn:
        query = f"SELECT {', '.join(columns)} FROM {table} ORDER BY {order}"
        return pd.read_sql_query(query, conn)


def load_reviews(path):
    return load_table(path, "reviews", REVIEW_COLUMNS, "created_at")


def load_game_stats(path):
    return load_table(path, "games", GAME_COLUMNS, "name")


def read_dataset(path):
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)

    if path.suffix == ".parquet":
        df = pd.read_parquet(path)
        required = DATASET_COLUMNS
    elif path.suffix == ".db":
        df = load_reviews(path)
        required = RAW_COLUMNS
    else:
        raise ValueError(f"unsupported file type: {path.suffix}")

    missing = [column for column in required if column not in df.columns]
    if missing:
        raise ValueError(f"missing columns: {', '.join(missing)}")
    return df
