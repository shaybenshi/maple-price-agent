"""Watchlist: price changes, buy/sell targets, Telegram alerts.

    python -m maple_agent.watch          # check once, print a table, send alerts
    python -m maple_agent.watch --loop   # keep running; checks right after every price update (every 6 hours)

Edit watchlist.json to choose items and target prices.
"""
import json
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from . import db, telegram
from .config import COZY_WORLD, ROOT
from .prices import CozyClient, find_item

WATCHLIST = ROOT / "watchlist.json"


@dataclass
class Alert:
    item_id: int
    kind: str  # "up", "down", "buy", "sell"
    text: str


def load_watchlist() -> dict:
    return json.loads(WATCHLIST.read_text(encoding="utf-8"))


def previous_price(conn, item_id: int, before: str, world: str = COZY_WORLD) -> int | None:
    row = conn.execute(
        "SELECT usual FROM price_snapshots WHERE world = ? AND item_id = ? AND updated_at < ?"
        " ORDER BY updated_at DESC LIMIT 1",
        (world, item_id, before),
    ).fetchone()
    return row["usual"] if row else None


def fmt(n: int | None) -> str:
    return "—" if n is None else f"{n:,}"


def pct(x: float | None) -> str:
    return "—" if x is None else f"{x * 100:+.1f}%"


def mine_lines(rule: dict) -> list[str]:
    """Describe the copies you own, e.g. 'MATK 114, WATK 57 | +7 | upgrades left 0'."""
    out = []
    for m in rule.get("mine", []):
        stats = ", ".join(f"{k} {v}" for k, v in m.get("stats", {}).items())
        extra = [x for x in (m.get("scrolled"), f"upgrades left {m['upgrades_left']}" if "upgrades_left" in m else "") if x]
        out.append(" | ".join([stats] + extra))
    return out


def compute_alerts(name: str, item_id: int, url: str, now: int, prev: int | None,
                   week_change: float | None, rule: dict, move_pct: float) -> list[Alert]:
    """Pure decision logic (no I/O), so it is easy to test."""
    alerts = []
    mine = mine_lines(rule)
    line_mine = ("\nשלך: " + " ; ".join(mine) + "\n(המחיר הוא לפריט רגיל - עם הסטאטים שלך הוא שווה יותר)") if mine else ""
    line_week = f"\nשינוי שבועי: {pct(week_change)}" if week_change is not None else ""
    if prev:
        change = now / prev - 1
        if abs(change) * 100 >= move_pct:
            arrow, word, kind = ("📈", "עלייה", "up") if change > 0 else ("📉", "ירידה", "down")
            alerts.append(Alert(item_id, kind,
                f"{arrow} {word} של {abs(change) * 100:.1f}% במחיר של {name}\n"
                f"עכשיו: {fmt(now)} (לפני: {fmt(prev)}){line_week}{line_mine}\n{url}"))
    buy, sell = rule.get("buy_below"), rule.get("sell_above")
    # Targets alert once when the price crosses them, not every 6 hours while it stays there.
    if buy and now <= buy and (prev is None or prev > buy):
        alerts.append(Alert(item_id, "buy",
            f"🟢 הזדמנות קנייה: {name}\nמחיר: {fmt(now)}, מתחת ליעד שלך ({fmt(buy)}){line_week}\n{url}"))
    if sell and now >= sell and (prev is None or prev < sell):
        alerts.append(Alert(item_id, "sell",
            f"💰 זמן למכור: {name}\nמחיר: {fmt(now)}, מעל היעד שלך ({fmt(sell)}){line_week}{line_mine}\n{url}"))
    return alerts


def check_once(conn, client: CozyClient) -> list[Alert]:
    conn.execute(
        "CREATE TABLE IF NOT EXISTS alerts_sent (item_id INTEGER, kind TEXT, updated_at TEXT,"
        " sent_at TEXT, PRIMARY KEY (item_id, kind, updated_at))"
    )
    cfg = load_watchlist()
    move_pct = float(cfg.get("move_alert_percent", 8))
    data = client.fetch_usual_prices()
    updated_at = data["updated_at"]

    print(f"\nPrices made {updated_at} (world={client.world})")
    print(f"{'item':38} {'price':>14} {'since last':>11} {'7 days':>8}  target")
    new_alerts = []
    for rule in cfg["items"]:
        row = find_item(conn, rule["name"], exact=True)
        if row is None:
            print(f"{rule['name'][:38]:38} no price right now (too few recent sales, or check the spelling)")
            continue
        prev = previous_price(conn, row["item_id"], updated_at)
        week = None
        try:
            week = client.item(row["item_id"])["item"].get("change_7d")
        except Exception:
            pass  # e.g. 404 when there's no price right now
        since = (row["usual"] / prev - 1) if prev else None
        target = " ".join(x for x in (
            f"buy<{fmt(rule.get('buy_below'))}" if rule.get("buy_below") else "",
            f"sell>{fmt(rule.get('sell_above'))}" if rule.get("sell_above") else "") if x)
        print(f"{row['name'][:38]:38} {fmt(row['usual']):>14} {pct(since):>11} {pct(week):>8}  {target}")
        for line in mine_lines(rule):
            print(f"   yours: {line}   (price above is for a regular copy)")

        for a in compute_alerts(row["name"], row["item_id"], row["url"], row["usual"], prev, week, rule, move_pct):
            seen = conn.execute("SELECT 1 FROM alerts_sent WHERE item_id=? AND kind=? AND updated_at=?",
                                (a.item_id, a.kind, updated_at)).fetchone()
            if not seen:
                new_alerts.append(a)
                conn.execute("INSERT INTO alerts_sent VALUES (?, ?, ?, ?)", (a.item_id, a.kind, updated_at, db.now_iso()))
    conn.commit()

    for a in new_alerts:
        print("\n" + a.text)
        if telegram.is_configured():
            try:
                telegram.send(a.text + "\nמחירים: Cozy Markets")
            except Exception as e:
                print(f"! Telegram failed: {e}")
    if new_alerts and not telegram.is_configured():
        print("\n(Telegram is not set up yet, so alerts are only printed here.)")
    if not new_alerts:
        print("\nNo new alerts.")
    return new_alerts


def seconds_until_next(conn) -> float:
    row = conn.execute("SELECT body FROM http_cache WHERE url LIKE '/usual-prices%'").fetchone()
    nxt = json.loads(row["body"]).get("next_update_at") if row else None
    if not nxt:
        return 6 * 3600
    when = datetime.fromisoformat(nxt.replace("Z", "+00:00")) + timedelta(minutes=10)
    return max(60.0, (when - datetime.now(timezone.utc)).total_seconds())


def main() -> None:
    conn = db.connect()
    client = CozyClient(conn)
    check_once(conn, client)
    if "--loop" in sys.argv:
        while True:
            wait = seconds_until_next(conn)
            print(f"\nNext check in {wait / 3600:.1f} hours. Ctrl+C to stop.")
            time.sleep(wait)
            try:
                check_once(conn, client)
            except Exception as e:
                print(f"! check failed, will retry next cycle: {e}")


if __name__ == "__main__":
    main()
