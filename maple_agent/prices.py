"""Cozy Markets Data API client: usual prices, trends, item history.

Prices from Cozy Markets (https://cozy.markets). Data refreshes every 6 hours,
so we cache with ETag and only fetch a few times a day.

Run:
    python -m maple_agent.prices              # fetch and store the latest prices
    python -m maple_agent.prices "Fairy Wand" # look up one item
"""
import difflib
import json
import sys

import httpx

from . import db
from .config import COZY_KEY, COZY_WORLD

BASE_URL = "https://cozy.markets/trade-api/dev/v1"


class CozyClient:
    def __init__(self, conn, key: str = COZY_KEY, world: str = COZY_WORLD):
        if not key:
            raise RuntimeError("COZY_KEY is missing. Put it in the .env file (see .env.example).")
        self.conn = conn
        self.world = world
        self.http = httpx.Client(
            base_url=BASE_URL,
            headers={"Authorization": f"Bearer {key}", "User-Agent": "maple-price-agent (personal project)"},
            timeout=30,
        )

    def _get(self, path: str) -> dict:
        cache_key = f"{path}?world={self.world}"
        cached = self.conn.execute("SELECT etag, body FROM http_cache WHERE url = ?", (cache_key,)).fetchone()
        headers = {"If-None-Match": cached["etag"]} if cached and cached["etag"] else {}

        r = self.http.get(path, params={"world": self.world}, headers=headers)
        if r.status_code == 304 and cached:
            return json.loads(cached["body"])
        if r.status_code == 429:
            raise RuntimeError("Too many requests (limit is 60 a minute). Wait a minute.")
        if r.status_code in (401, 403):
            raise RuntimeError(f"Key problem ({r.status_code}): {r.text}")
        r.raise_for_status()

        self.conn.execute(
            "INSERT OR REPLACE INTO http_cache (url, etag, body, fetched_at) VALUES (?, ?, ?, ?)",
            (cache_key, r.headers.get("ETag"), r.text, db.now_iso()),
        )
        self.conn.commit()
        return r.json()

    def fetch_usual_prices(self) -> dict:
        data = self._get("/usual-prices")
        self.conn.executemany(
            "INSERT OR IGNORE INTO price_snapshots"
            " (world, item_id, game_id, name, usual, basis, listings, sales, url, updated_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (self.world, it["item_id"], it.get("game_id"), it["name"], it["usual"], it.get("basis"),
                 it.get("listings"), it.get("sales"), it.get("url"), data["updated_at"])
                for it in data["items"]
            ],
        )
        self.conn.commit()
        return data

    def trends(self) -> dict:
        return self._get("/trends")

    def item(self, item_id: int) -> dict:
        return self._get(f"/items/{item_id}")


def latest_prices(conn, world: str = COZY_WORLD) -> list:
    return conn.execute(
        "SELECT * FROM price_snapshots WHERE world = ? AND updated_at ="
        " (SELECT MAX(updated_at) FROM price_snapshots WHERE world = ?)",
        (world, world),
    ).fetchall()


def find_item(conn, name: str, world: str = COZY_WORLD, exact: bool = False):
    """Match a name to a priced item. exact=False tolerates small mistakes from reading screenshots."""
    rows = latest_prices(conn, world)
    by_name = {r["name"].lower(): r for r in rows}
    if name.lower() in by_name:
        return by_name[name.lower()]
    if exact:
        return None
    match = difflib.get_close_matches(name.lower(), by_name.keys(), n=1, cutoff=0.8)
    return by_name[match[0]] if match else None


if __name__ == "__main__":
    conn = db.connect()
    client = CozyClient(conn)
    data = client.fetch_usual_prices()
    print(f"{data['count']} items, world={client.world}, made {data['updated_at']}, next {data['next_update_at']}")
    if len(sys.argv) > 1:
        row = find_item(conn, " ".join(sys.argv[1:]))
        if row is None:
            print("not found")
        else:
            print(f"{row['name']}: ~{row['usual']:,} mesos ({row['basis']}, {row['sales']} sales this week) {row['url']}")
    print(data.get("attribution", "Prices from Cozy Markets (https://cozy.markets)"))
