"""JSON configuration persistence for SubForge."""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = PROJECT_ROOT / "config.json"

_LOCK = threading.Lock()


def _default_watch_dir() -> str:
    telegram_dir = Path.home() / "Downloads" / "Telegram Desktop"
    if telegram_dir.exists():
        return str(telegram_dir)
    downloads = Path.home() / "Downloads"
    if downloads.exists():
        return str(downloads)
    return str(Path.home())


def default_config() -> dict[str, Any]:
    return {
        "watch_dir": _default_watch_dir(),
        "cpu_threads": 4,
        "default_en_model": "distil-small.en",
        "default_translate_model": "medium",
        "subdl_api_key": "",
        "opensubtitles_api_key": "",
        "groq_api_key": "",
    }


def load_config() -> dict[str, Any]:
    defaults = default_config()
    with _LOCK:
        if not CONFIG_PATH.exists():
            return defaults
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                defaults.update({k: v for k, v in data.items() if k in defaults})
        except (OSError, json.JSONDecodeError):
            return defaults
    # Clamp cpu_threads to a sane integer range
    try:
        defaults["cpu_threads"] = max(1, min(16, int(defaults.get("cpu_threads", 4))))
    except (TypeError, ValueError):
        defaults["cpu_threads"] = 4
    return defaults


def save_config(updates: dict[str, Any]) -> dict[str, Any]:
    current = load_config()
    allowed_keys = set(default_config().keys())
    for key, value in updates.items():
        if key not in allowed_keys:
            continue
        if key == "cpu_threads":
            try:
                current[key] = max(1, min(16, int(value)))
            except (TypeError, ValueError):
                pass
        elif key in {"subdl_api_key", "opensubtitles_api_key", "groq_api_key"}:
            # Allow explicit clearing or updating; ignore sentinel mask strings
            if isinstance(value, str) and value != "••••••••":
                current[key] = value.strip()
        else:
            if isinstance(value, str):
                current[key] = value.strip()
    with _LOCK:
        CONFIG_PATH.write_text(json.dumps(current, indent=2), encoding="utf-8")
    return current


def public_config(cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return config safe for GET responses without exposing raw API keys."""
    c = cfg if cfg is not None else load_config()
    return {
        "watch_dir": c["watch_dir"],
        "cpu_threads": c["cpu_threads"],
        "default_en_model": c["default_en_model"],
        "default_translate_model": c["default_translate_model"],
        "has_subdl_key": bool(c.get("subdl_api_key")),
        "has_opensubtitles_key": bool(c.get("opensubtitles_api_key")),
        "has_groq_key": bool(c.get("groq_api_key")),
        "subdl_api_key": "••••••••" if c.get("subdl_api_key") else "",
        "opensubtitles_api_key": "••••••••" if c.get("opensubtitles_api_key") else "",
        "groq_api_key": "••••••••" if c.get("groq_api_key") else "",
    }
