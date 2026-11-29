# maple-price-agent

AI agent that values MapleStory Classic items from screenshots and tracks Free Market prices.

- **Screenshot reader** – while playing, open an item's tooltip and press Win + PrtScn (Windows' own screenshot). After closing the game, a local vision model (Ollama, `qwen2.5vl`) reads the tooltips into structured stats. Nothing runs next to the game.
- **Price data** – usual Free Market prices, trends and 30-day history from the Cozy Markets Data API, stored in SQLite with ETag caching.
- **Coming next** – stat-aware valuation, a mage/thief watchlist with Telegram alerts, a Streamlit dashboard, and a tool-using agent you can ask questions.

## Setup

```bash
pip install -r requirements.txt
ollama pull qwen2.5vl:7b
copy .env.example .env      # then put your keys in .env
```

## Use

```bash
python -m maple_agent.scan                  # after closing the game: read new screenshots
python -m maple_agent.vision captures/x.png # read one saved screenshot
python -m maple_agent.prices "Fairy Wand"   # fetch prices and look up an item
```

Screenshots are read from Pictures\Screenshots (set SCREENSHOTS_DIR in .env to change it).

## Credits

Prices from [Cozy Markets](https://cozy.markets). This project is not made or endorsed by Cozy Markets or Nexon.
