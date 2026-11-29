"""Read items from screenshots AFTER you finish playing.

While playing, hover an item so its tooltip is open and press Win + PrtScn
(Windows' own screenshot). Nothing of ours runs next to the game.
When you're done and the game is closed:

    python -m maple_agent.scan            # read new screenshots
    python -m maple_agent.scan --all      # re-read everything

Already-read screenshots are remembered and skipped.
"""
import os
import sys
from pathlib import Path

from . import db, vision
from .config import ROOT

IMAGE_TYPES = {".png", ".jpg", ".jpeg"}


def screenshots_dir() -> Path:
    custom = os.getenv("SCREENSHOTS_DIR", "").strip()
    home = Path.home()
    candidates = [Path(custom)] if custom else []
    candidates += [
        home / "Pictures" / "Screenshots",
        home / "OneDrive" / "Pictures" / "Screenshots",
        home / "OneDrive" / "תמונות" / "Screenshots",
        ROOT / "captures",
    ]
    for c in candidates:
        if c.is_dir():
            return c
    sys.exit("Screenshots folder not found. Set SCREENSHOTS_DIR=... in .env")


def main() -> None:
    rescan = "--all" in sys.argv
    folder = screenshots_dir()
    conn = db.connect()
    conn.execute("CREATE TABLE IF NOT EXISTS scanned_files (path TEXT PRIMARY KEY, mtime REAL, result TEXT)")

    files = sorted((p for p in folder.iterdir() if p.suffix.lower() in IMAGE_TYPES), key=lambda p: p.stat().st_mtime)
    todo = []
    for p in files:
        row = conn.execute("SELECT mtime FROM scanned_files WHERE path = ?", (str(p),)).fetchone()
        if rescan or row is None or row["mtime"] != p.stat().st_mtime:
            todo.append(p)

    print(f"{folder}: {len(files)} images, {len(todo)} to read")
    for i, p in enumerate(todo, 1):
        print(f"[{i}/{len(todo)}] {p.name} ...", flush=True)
        try:
            item = vision.read_item(str(p))
        except Exception as e:
            print(f"  ! could not read it: {e}")
            continue
        if not item.found or not item.name:
            result = "no item"
            print("  - no item tooltip in this screenshot, skipped")
        else:
            row_id = db.save_inventory_item(conn, item, str(p))
            stats = ", ".join(f"{k} {v:+d}" for k, v in item.stats_dict().items()) or "no stats"
            result = f"item #{row_id}"
            print(f"  saved #{row_id}: {item.name} | {stats} | upgrades left: {item.upgrades_left}")
        conn.execute(
            "INSERT OR REPLACE INTO scanned_files (path, mtime, result) VALUES (?, ?, ?)",
            (str(p), p.stat().st_mtime, result),
        )
        conn.commit()


if __name__ == "__main__":
    main()
