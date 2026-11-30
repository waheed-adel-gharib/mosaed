"""الملاحظات والتذكيرات: بتتخزن في ملف JSON على جهاز المستخدم."""
import json
from datetime import datetime
from pathlib import Path

from .config import CONFIG_DIR


class NotesStore:
    def __init__(self, data_dir=None):
        self.data_dir = Path(data_dir) if data_dir else CONFIG_DIR
        self.path = self.data_dir / "notes.json"

    def _load(self):
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            return []

    def _save(self, notes):
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(notes, ensure_ascii=False, indent=2), encoding="utf-8")

    def add(self, text, kind="note"):
        notes = self._load()
        notes.append({
            "text": text,
            "kind": kind,
            "at": datetime.now().isoformat(timespec="seconds"),
        })
        self._save(notes)
        return notes[-1]

    def list(self, kind=None):
        notes = self._load()
        if kind:
            notes = [n for n in notes if n.get("kind") == kind]
        return notes

    def clear(self, kind=None):
        notes = self._load()
        kept = [n for n in notes if kind and n.get("kind") != kind]
        removed = len(notes) - len(kept)
        self._save(kept)
        return removed
