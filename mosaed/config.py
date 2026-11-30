"""إعدادات مساعد: متغيرات البيئة أولاً، وبعدها ملف ~/.mosaed/config.json.

ممنوع نحط أي مفاتيح سرية في الكود أو في المستودع. المفاتيح تتقرأ من
متغيرات البيئة أو من ملف الإعدادات على جهاز المستخدم فقط.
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
    """متغير البيئة يكسب على ملف الإعدادات."""
    return os.environ.get(key) or load_config().get(key) or default
