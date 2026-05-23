import json
import os
from pathlib import Path

DEFAULT_CONFIG_PATH = Path("shopping_list.json")

DEFAULT_CONFIG = {
    "shopping_list": [
        "Toned Milk 1L",
        "Greek Yogurt",
        "Organic Bananas 1kg",
        "Dark Chocolate 70%",
    ],
    "preferences": {
        "brand_priority": "premium",
        "prefer_organic": False,
        "budget_conscious": False,
    },
    "settings": {
        "headless": False,
        "hold_open_seconds": 60,
        "search_wait_ms": 3000,
        "login_wait_seconds": 10,
        "max_candidates": 6,
        "model": "gpt-4o-mini",
        "user_data_dir": "./swiggy_user_data",
    },
}


def load_config(path: Path | None = None) -> dict:
    config_path = path or DEFAULT_CONFIG_PATH
    if config_path.exists():
        with open(config_path) as f:
            user_config = json.load(f)
        merged = {**DEFAULT_CONFIG}
        merged["shopping_list"] = user_config.get("shopping_list", merged["shopping_list"])
        merged["preferences"] = {**merged["preferences"], **user_config.get("preferences", {})}
        merged["settings"] = {**merged["settings"], **user_config.get("settings", {})}
        return merged
    return DEFAULT_CONFIG


def create_default_config(path: Path | None = None):
    config_path = path or DEFAULT_CONFIG_PATH
    with open(config_path, "w") as f:
        json.dump(DEFAULT_CONFIG, f, indent=2)
    print(f"Created default config: {config_path}")
