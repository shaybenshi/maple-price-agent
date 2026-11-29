"""Settings, read from the local .env file (never committed to git)."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

# Cozy Markets Data API (https://cozy.markets/developers)
COZY_KEY = os.getenv("COZY_KEY", "").strip()
COZY_WORLD = os.getenv("COZY_WORLD", "windia").strip().lower()  # windia or zenith

# Local vision model served by Ollama
VISION_MODEL = os.getenv("VISION_MODEL", "qwen2.5vl:7b")

# Screen capture: press the hotkey while hovering an item in game.
HOTKEY = os.getenv("HOTKEY", "f8").lower()
# Box around the mouse cursor to capture: left, top, right, bottom offsets in pixels.
# The item tooltip usually opens below and to the right of the cursor.
CAPTURE_BOX = tuple(int(v) for v in os.getenv("CAPTURE_BOX", "-60,-60,480,640").split(","))

# Telegram alerts (used in a later step)
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

DATA_DIR = ROOT / "data"
CAPTURES_DIR = ROOT / "captures"
DB_PATH = DATA_DIR / "maple.db"

DATA_DIR.mkdir(exist_ok=True)
CAPTURES_DIR.mkdir(exist_ok=True)
