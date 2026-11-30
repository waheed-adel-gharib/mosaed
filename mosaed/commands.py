"""تحليل كلام المستخدم بالعربي لأمر (نية + وسيط).

بيتعامل مع الكتابة المصرية العادية: التاء المربوطة والهاء، والألف
بالهمزة أو من غير، والتشكيل، كلها بتتعامل كأنها حاجة واحدة.
"""
import re
from dataclasses import dataclass

_DIACRITICS = re.compile(r"[ً-ْٰـ]")


def normalize(text):
    """توحيد الحروف عشان المقارنة تبقى أسهل."""
    t = _DIACRITICS.sub("", text.strip())
    t = t.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
    t = t.replace("ة", "ه").replace("ى", "ي")
    return t


@dataclass
class Parsed:
    intent: str
    arg: str = ""
    dry_run: bool = False


def parse(text):
    """يرجّع Parsed(intent, arg, dry_run) من جملة المستخدم."""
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

    if first in {"خروج", "اقفل", "باي", "سلام"} and len(words) <= 2:
        return Parsed("exit")
    if first in {"الاوامر", "مساعده", "ساعدني"} or joined == "help":
        return Parsed("help")
    if "الساعه" in joined or "الوقت" in joined:
        return Parsed("time")
    if first == "التاريخ" or "النهارده" in joined or joined.startswith("اليوم"):
        return Parsed("date")
    if "معلومات" in joined or "السيستم" in joined:
        return Parsed("sysinfo")
    if first in {"فكرني", "ذكرني"}:
        return Parsed("remind", arg_after(1))
    if "التذكيرات" in joined:
        return Parsed("reminders")
    if first in {"سجل", "اكتب"} and any(w == "ملاحظه" for w in words[:3]):
        n = words.index("ملاحظه") + 1
        return Parsed("note_add", arg_after(n))
    if first in {"امسح", "احذف"} and "ملاحظات" in joined:
        return Parsed("note_clear")
    if "ملاحظات" in joined:
        return Parsed("note_list")
    if first in {"دور", "ابحث", "فين"}:
        return Parsed("search", arg_after(1))
    if first in {"رتب", "نظم"}:
        dry = any(w in words for w in ("عرض", "بس")) or "بدون نقل" in norm
        return Parsed("organize", arg_after(1), dry)
    if first in {"افتح", "شغل"}:
        return Parsed("open", arg_after(1))
    return Parsed("ai", raw)
