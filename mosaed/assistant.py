"""عقل المساعد: بيربط تحليل الأوامر بالتنفيذ ويرجّع رد نصي."""
from pathlib import Path

from . import apps, fileops, sysinfo
from .ai import AIClient, AIError
from .commands import parse
from .notes import NotesStore

HELP_TEXT = """الأوامر اللي بفهمها:
• افتح الحاسبة / المفكرة / المتصفح / الملفات / الترمينال / الرسام / وورد / اكسيل
• افتح موقع جوجل / يوتيوب / جيميل / جيت هاب (أو اكتب الرابط)
• دور على ملف تقرير (أو: دور على صور في التحميلات)
• رتب فولدر التحميلات (أو: رتب فولدر التحميلات عرض بس - من غير نقل)
• الساعه كام / النهارده ايه / معلومات الجهاز
• سجل ملاحظة ... / اعرض ملاحظاتي / امسح الملاحظات
• فكرني بـ ... / اعرض التذكيرات
• أي سؤال تاني بجاوب عليه بالذكاء الاصطناعي (لو المفتاح متظبط)
• خروج"""

AI_FALLBACK = (
    "مش فاهم قصدك بالظبط. اكتب «الاوامر» عشان تشوف اللي أقدر أعمله.\n"
    "ولو عايزني أجاوب على أي سؤال بالذكاء الاصطناعي، ظبط مفتاح MOSAED_API_KEY "
    "(شوف ملف .env.example)."
)


class Assistant:
    def __init__(self, ai=None, home=None, notes_dir=None):
        self.ai = ai or AIClient()
        self.home = Path(home) if home else Path.home()
        self.notes = NotesStore(notes_dir)
        self.history = []

    def handle(self, text):
        """يرد على جملة المستخدم. يرجّع نص الرد."""
        cmd = parse(text)
        intent = cmd.intent

        if intent == "empty":
            return "اكتب أي أمر، مثلاً «الاوامر»."
        if intent == "exit":
            return "__EXIT__"
        if intent == "help":
            return HELP_TEXT
        if intent == "time":
            return sysinfo.now_text()
        if intent == "date":
            return sysinfo.today_text()
        if intent == "sysinfo":
            return sysinfo.system_info(self.home)
        if intent == "open":
            if "موقع" in cmd.arg or "." in cmd.arg or "http" in cmd.arg:
                return apps.open_url(cmd.arg)[1]
            return apps.open_app(cmd.arg)[1]
        if intent == "search":
            return self._search(cmd.arg)
        if intent == "organize":
            return self._organize(cmd.arg, cmd.dry_run)
        if intent == "note_add":
            if not cmd.arg:
                return "قولي الملاحظه إيه، مثلاً: «سجل ملاحظة اكلم احمد بكره»."
            self.notes.add(cmd.arg)
            return f"سجلت الملاحظه: {cmd.arg}"
        if intent == "note_list":
            return self._list_notes("note", "ملاحظات")
        if intent == "note_clear":
            n = self.notes.clear("note")
            return f"مسحت {n} ملاحظه." if n else "مفيش ملاحظات أصلاً."
        if intent == "remind":
            if not cmd.arg:
                return "فكرك بإيه؟ مثلاً: «فكرني بمعاد الدكتور»."
            note = cmd.arg.lstrip("بـ").strip()
            self.notes.add(note, kind="reminder")
            return (
                f"سجلت التذكير: {note}\n"
                "(ملحوظه بصراحه: مفيش منبه في الخلفية، التذكيرات بتظهر لما "
                "تكتب «اعرض التذكيرات».)"
            )
        if intent == "reminders":
            return self._list_notes("reminder", "التذكيرات")
        # ai
        if self.ai.configured:
            try:
                self.history.append({"role": "user", "content": cmd.arg})
                reply = self.ai.chat(self.history[-10:])
                self.history.append({"role": "assistant", "content": reply})
                return reply
            except AIError as e:
                return str(e)
        return AI_FALLBACK

    def _search(self, arg):
        folder = self.home
        pattern = arg.strip()
        changed = True
        while changed:
            changed = False
            for w in ("على ", "ملف ", "عن "):
                if pattern.startswith(w):
                    pattern = pattern[len(w):]
                    changed = True
        if " في " in pattern:
            pattern, folder_arg = pattern.rsplit(" في ", 1)
            resolved = fileops.resolve_folder(folder_arg, self.home)
            if resolved is None:
                return f"مش لاقي فولدر «{folder_arg}»."
            folder = resolved
        if not pattern:
            return "دور على إيه؟ مثلاً: «دور على ملف تقرير»."
        found = fileops.search_files(folder, pattern)
        if not found:
            return f"مفيش ملفات فيها «{pattern}» تحت {folder}."
        lines = [f"لقيت {len(found)} ملف:"]
        lines += [f"• {p}" for p in found[:10]]
        if len(found) > 10:
            lines.append(f"... و {len(found) - 10} كمان.")
        return "\n".join(lines)

    def _organize(self, arg, dry_run):
        folder = fileops.resolve_folder(arg, self.home)
        if folder is None:
            return ("قولي أنهي فولدر، مثلاً: «رتب فولدر التحميلات».") if not arg \
                else f"مش لاقي فولدر «{arg}»."
        moves, skipped = fileops.organize_folder(folder, dry_run=dry_run)
        if not moves:
            return f"الفولدر {folder} مفيهوش ملفات تترتب."
        header = ("ده اللي هيحصل (عرض بس، مفيش نقل):" if dry_run
                  else "رتبت الفولدر:")
        lines = [header]
        for name, cat in moves[:10]:
            lines.append(f"• {name} ← {cat}")
        if len(moves) > 10:
            lines.append(f"... و {len(moves) - 10} ملف كمان.")
        return "\n".join(lines)

    def _list_notes(self, kind, title):
        notes = self.notes.list(kind)
        if not notes:
            return f"مفيش {title} مسجله."
        lines = [f"{title}:"]
        for i, n in enumerate(notes, 1):
            lines.append(f"{i}. {n['text']} ({n['at'][:16].replace('T', ' ')})")
        return "\n".join(lines)
