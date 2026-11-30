"""Parse the user's sentence into an intent + argument.

English is the primary interface; a few Arabic aliases are accepted too
since they cost nothing (same normalizer).
"""
import re
from dataclasses import dataclass

# Channel commands that can change the computer and need a YES confirmation
# (organize in preview/dry mode is safe and runs directly).
RISKY_INTENTS = {"open", "organize", "note_clear"}

_DIACRITICS = re.compile(r"[ً-ْٰـ]")


def normalize(text):
    t = _DIACRITICS.sub("", (text or "").strip())
    t = t.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
    t = t.replace("ة", "ه").replace("ى", "ي")
    return t.lower()


@dataclass
class Parsed:
    intent: str
    arg: str = ""
    dry_run: bool = False


def parse(text):
    raw = (text or "").strip()
    if not raw:
        return Parsed("empty")
    norm = normalize(raw)
    words = norm.split()
    joined = " ".join(words)
    first = words[0]

    def arg_after(n):
        parts = raw.split()
        return " ".join(parts[n:]) if len(parts) > n else ""

    if first in {"exit", "quit", "bye", "goodbye", "خروج", "اقفل", "باي"} and len(words) <= 2:
        return Parsed("exit")
    if first in {"help", "commands", "الاوامر", "مساعده"} or joined == "what can you do":
        return Parsed("help")
    if "time" in words or "الساعه" in joined:
        return Parsed("time")
    if first in {"date", "التاريخ"} or "today" in words or "النهارده" in joined \
            or joined.startswith("what day"):
        return Parsed("date")
    if ("system" in words or "device" in words or "machine" in words) and "info" in joined \
            or "specs" in words or "معلومات" in joined:
        return Parsed("sysinfo")
    if first in {"remind", "فكرني", "ذكرني"}:
        arg = arg_after(1)
        if arg.lower().startswith("me "):
            arg = arg[3:]
        return Parsed("remind", arg.lstrip("بـ ").strip())
    if "reminders" in joined or "التذكيرات" in joined:
        return Parsed("reminders")
    if first in {"add", "write", "save", "take", "note", "سجل", "اكتب"} and "note" in words[:3]:
        idx = words.index("note") + 1
        if idx < len(words) and words[idx] == "a":
            idx += 1
        return Parsed("note_add", arg_after(idx))
    if first in {"سجل", "اكتب"} and any(w == "ملاحظه" for w in words[:3]):
        n = words.index("ملاحظه") + 1
        return Parsed("note_add", arg_after(n))
    if first in {"clear", "delete", "امسح", "احذف"} and ("notes" in joined or "ملاحظات" in joined):
        return Parsed("note_clear")
    if "notes" in joined or "ملاحظات" in joined:
        return Parsed("note_list")
    if first in {"find", "search", "دور", "ابحث", "فين"} or joined.startswith("where is"):
        return Parsed("search", arg_after(1))
    if first in {"organize", "organise", "sort", "tidy", "رتب", "نظم"}:
        dry = any(w in words for w in ("preview", "dry", "عرض", "بس")) or "without moving" in joined
        arg = arg_after(1)
        if dry:
            arg = re.sub(r"\s+(preview only|preview|dry run|dry|without moving|عرض|بس)\s*$",
                         "", arg, flags=re.IGNORECASE).strip()
        return Parsed("organize", arg, dry)
    if first in {"transcribe", "تفريغ"} or joined.startswith("transcribe "):
        return Parsed("transcribe", arg_after(1))
    if first in {"open", "launch", "start", "run", "افتح", "شغل"}:
        return Parsed("open", arg_after(1))
    return Parsed("ai", raw)
