import json
import os
from datetime import datetime
from typing import Any


DATA_DIR = os.path.join(os.path.expanduser("~"), ".pomodoro_timer")
DATA_FILE = os.path.join(DATA_DIR, "data.json")

DEFAULT_SETTINGS = {
    "work_duration": 25 * 60,
    "short_break": 5 * 60,
    "long_break": 15 * 60,
    "long_break_interval": 4,
    "daily_goal": 8,
    "volume": 0.5,
}

DEFAULT_DATA = {
    "settings": DEFAULT_SETTINGS.copy(),
    "tasks": [],
    "stats": {},
}


def _ensure_dir() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)


def load_data() -> dict[str, Any]:
    _ensure_dir()
    if not os.path.exists(DATA_FILE):
        data = DEFAULT_DATA.copy()
        data["settings"] = DEFAULT_SETTINGS.copy()
        return data
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        data = DEFAULT_DATA.copy()
        data["settings"] = DEFAULT_SETTINGS.copy()
    data.setdefault("settings", DEFAULT_SETTINGS.copy())
    data.setdefault("tasks", [])
    data.setdefault("stats", {})
    for k, v in DEFAULT_SETTINGS.items():
        data["settings"].setdefault(k, v)
    return data


def save_data(data: dict[str, Any]) -> None:
    _ensure_dir()
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_today_key() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def add_pomodoro(stats: dict[str, Any]) -> dict[str, Any]:
    today = get_today_key()
    day = stats.get(today, {"pomodoros": 0})
    day["pomodoros"] = day.get("pomodoros", 0) + 1
    stats[today] = day
    return stats
