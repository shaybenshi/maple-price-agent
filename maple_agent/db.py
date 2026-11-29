"""SQLite storage: price history, my scanned items, and an HTTP cache."""
import json
import sqlite3
from datetime import datetime, timezone

from .config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS price_snapshots (
    world       TEXT    NOT NULL,
    item_id     INTEGER NOT NULL,
    game_id     INTEGER,
    name        TEXT    NOT NULL,
    usual       INTEGER NOT NULL,
    basis       TEXT,
    listings    INTEGER,
    sales       INTEGER,
    url         TEXT,
    updated_at  TEXT    NOT NULL,          -- when Cozy Markets made this file
    PRIMARY KEY (world, item_id, updated_at)
);
CREATE INDEX IF NOT EXISTS idx_price_name ON price_snapshots (world, name);

CREATE TABLE IF NOT EXISTS inventory (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    category        TEXT,
    job             TEXT,
    required_level  INTEGER,
    upgrades_left   INTEGER,
    stats_json      TEXT NOT NULL,
    image_path      TEXT,
    captured_at     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS http_cache (
    url         TEXT PRIMARY KEY,
    etag        TEXT,
    body        TEXT,
    fetched_at  TEXT
);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def save_inventory_item(conn, item, image_path: str | None = None) -> int:
    cur = conn.execute(
        "INSERT INTO inventory (name, category, job, required_level, upgrades_left,"
        " stats_json, image_path, captured_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            item.name,
            item.category,
            item.job,
            item.required_level,
            item.upgrades_left,
            json.dumps(item.stats_dict()),
            image_path,
            now_iso(),
        ),
    )
    conn.commit()
    return cur.lastrowid
