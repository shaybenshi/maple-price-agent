# maple-price-agent

AI agent that values MapleStory Classic items from screenshots and tracks Free Market prices.

- **Screenshot reader** – hover an item in game, press F8; a local vision model (Ollama, `qwen2.5vl`) reads the tooltip into structured stats. The tool only takes screenshots, it never interacts with the game.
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
python -m maple_agent.capture               # F8 over an item -> read and saved
python -m maple_agent.vision captures/x.png # read one saved screenshot
python -m maple_agent.prices "Fairy Wand"   # fetch prices and look up an item
```

If the hotkey doesn't react while the game window is focused, the game is probably running as administrator: run the terminal as administrator too.

## Credits

Prices from [Cozy Markets](https://cozy.markets). This project is not made or endorsed by Cozy Markets or Nexon.
