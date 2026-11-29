"""Read an item tooltip screenshot with a local vision model (Ollama).

Try it on a saved screenshot:
    python -m maple_agent.vision captures/some_item.png
"""
import json
import sys

import ollama
from pydantic import BaseModel, Field

from .config import VISION_MODEL

# Canonical stat keys, so "Weapon Attack" and "ATT" end up as the same thing.
STAT_ALIASES = {
    "STR": "STR", "DEX": "DEX", "INT": "INT", "LUK": "LUK",
    "MAXHP": "HP", "HP": "HP", "MAXMP": "MP", "MP": "MP",
    "WEAPONATTACK": "WATK", "ATTACK": "WATK", "ATT": "WATK", "WATK": "WATK",
    "MAGICATTACK": "MATK", "MAGIC": "MATK", "MATK": "MATK",
    "WEAPONDEFENSE": "WDEF", "WEAPONDEF": "WDEF", "WDEF": "WDEF",
    "MAGICDEFENSE": "MDEF", "MAGICDEF": "MDEF", "MDEF": "MDEF",
    "ACCURACY": "ACC", "ACC": "ACC",
    "AVOIDABILITY": "AVOID", "AVOID": "AVOID",
    "SPEED": "SPEED", "JUMP": "JUMP",
}


class Stat(BaseModel):
    stat: str = Field(description="Stat name exactly as written on the tooltip, e.g. 'INT' or 'Magic Attack'")
    value: int = Field(description="The number shown next to it, e.g. 3 for '+3'")


class ItemReading(BaseModel):
    found: bool = Field(description="True only if an item tooltip is clearly visible")
    name: str = Field(description="Item name as written at the top of the tooltip, without the '(+N)' suffix")
    category: str | None = Field(default=None, description="e.g. Wand, Staff, Claw, Dagger, Hat, Gloves, Shoes")
    job: str | None = Field(default=None, description="Job requirement if shown: Warrior, Magician, Bowman, Thief, Pirate")
    required_level: int | None = None
    upgrades_left: int | None = Field(default=None, description="'Number of upgrades available'")
    stats: list[Stat] = Field(default_factory=list)

    def stats_dict(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for s in self.stats:
            key = STAT_ALIASES.get(s.stat.upper().replace(" ", "").replace(".", ""), s.stat.upper())
            out[key] = s.value
        return out


PROMPT = """This is a screenshot from MapleStory Classic showing an item's tooltip.
Read the tooltip and return JSON that matches the schema.
Rules:
- Copy the item name and numbers exactly as written. Do not guess.
- Include every stat line with a number (STR, DEX, INT, LUK, MaxHP, MaxMP, Weapon Attack,
  Magic Attack, Weapon Defense, Magic Defense, Accuracy, Avoidability, Speed, Jump).
- Do not include level/job/stat requirements as stats.
- If a field is not shown, use null. If there is no tooltip, set found to false."""


def read_item(image_path: str) -> ItemReading:
    response = ollama.chat(
        model=VISION_MODEL,
        messages=[{"role": "user", "content": PROMPT, "images": [str(image_path)]}],
        format=ItemReading.model_json_schema(),
        options={"temperature": 0},
    )
    item = ItemReading.model_validate_json(response.message.content)
    if item.name:
        item.name = item.name.split("(+")[0].strip()
    return item


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python -m maple_agent.vision <screenshot.png>")
    reading = read_item(sys.argv[1])
    print(json.dumps({**reading.model_dump(), "stats": reading.stats_dict()}, indent=2, ensure_ascii=False))
