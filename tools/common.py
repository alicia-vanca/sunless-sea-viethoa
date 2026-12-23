"""Đường dẫn và tiện ích dùng chung cho các script."""
import json
import os
from pathlib import Path

GAME_DIR = Path(os.environ.get(
    "SUNLESS_GAME_DIR", r"D:\Personal\Steam\steamapps\common\SunlessSea"))
DATA_DIR = Path(os.environ.get(
    "SUNLESS_DATA_DIR",
    Path(os.environ.get("USERPROFILE", "~")).expanduser()
    / "AppData" / "LocalLow" / "Failbetter Games" / "Sunless Sea"))

UNITY_DATA = GAME_DIR / "Sunless Sea_Data"
MANAGED = UNITY_DATA / "Managed"
UNITY_VERSION = "6000.3.2f1"

# Các file JSON có chữ, theo thư mục con trong DATA_DIR
CONTENT_FILES = {
    "entities": ["areas.json", "events.json", "exchanges.json", "personas.json", "qualities.json"],
    "encyclopaedia": ["Associations.json", "CombatAttacks.json", "CombatItems.json",
                      "Flavours.json", "SpawnedEntities.json", "Tutorials.json"],
    "geography": ["TileRules.json", "TileSets.json", "Tiles.json"],
}

# Repo kiểu S3 dùng Name làm khoá: không dịch Name (trừ Tutorials)
NAME_KEYED = {"Associations.json", "CombatAttacks.json", "CombatItems.json", "Flavours.json",
              "SpawnedEntities.json", "TileRules.json", "TileSets.json", "Tiles.json"}

TEXT_KEYS = {"Name", "Description", "Teaser", "ButtonText", "CompletionMessage",
             "LevelDescriptionText", "ChangeDescriptionText", "EnhancementsDescription",
             "AvailableAt", "HumanName", "MoveMessage", "Tooltip"}


def load_json(path):
    with open(path, encoding="utf-8-sig") as fh:
        return json.load(fh)


def iter_content_files():
    for sub, files in CONTENT_FILES.items():
        for name in files:
            path = DATA_DIR / sub / name
            if path.exists():
                yield sub, name, path


def walk_strings(obj, key=None):
    """Sinh (khoá, chuỗi) cho mọi chuỗi trong cây JSON."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from walk_strings(v, k)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk_strings(v, key)
    elif isinstance(obj, str):
        yield key, obj
