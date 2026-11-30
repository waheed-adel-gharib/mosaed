"""Settings: environment variables first, then ~/.mosaed/config.json.

Secrets never live in the code or the repo - they are read from
environment variables or the user's local config file only.
"""
import json
import os
from pathlib import Path

CONFIG_DIR = Path.home() / ".mosaed"
CONFIG_PATH = CONFIG_DIR / "config.json"


def load_config():
    try:
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def get(key, default=""):
    """Environment variable wins over the config file."""
    return os.environ.get(key) or load_config().get(key) or default
