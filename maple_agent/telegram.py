"""Send Telegram messages through the Bot API.

One-time setup:
  1. In Telegram, talk to @BotFather, send /newbot, and put the token in .env as TELEGRAM_BOT_TOKEN.
  2. Send any message (e.g. "hi") to your new bot.
  3. Run:  python -m maple_agent.telegram
     It finds your chat id and sends a test message. Put the id in .env as TELEGRAM_CHAT_ID.
"""
import sys

import httpx

from .config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

API = "https://api.telegram.org/bot{token}/{method}"


def is_configured() -> bool:
    return bool(TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID)


def _call(method: str, **params) -> dict:
    r = httpx.post(API.format(token=TELEGRAM_BOT_TOKEN, method=method), json=params, timeout=20)
    data = r.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram error: {data.get('description')}")
    return data["result"]


def send(text: str, chat_id: str = TELEGRAM_CHAT_ID) -> None:
    _call("sendMessage", chat_id=chat_id, text=text, disable_web_page_preview=True)


def find_chat_id() -> str | None:
    updates = _call("getUpdates")
    for u in reversed(updates):
        msg = u.get("message") or u.get("edited_message")
        if msg:
            return str(msg["chat"]["id"])
    return None


if __name__ == "__main__":
    if not TELEGRAM_BOT_TOKEN:
        sys.exit("TELEGRAM_BOT_TOKEN is missing in .env (get it from @BotFather).")
    chat_id = TELEGRAM_CHAT_ID or find_chat_id()
    if not chat_id:
        sys.exit("No messages found. Send 'hi' to your bot in Telegram, then run this again.")
    send("הבוט מחובר! ✅ מכאן יגיעו התראות המחירים.", chat_id)
    print(f"Test message sent. Your chat id is: {chat_id}")
    if not TELEGRAM_CHAT_ID:
        print(f"Add this line to .env:  TELEGRAM_CHAT_ID={chat_id}")
