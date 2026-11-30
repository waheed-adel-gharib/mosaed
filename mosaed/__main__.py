"""تشغيل مساعد من سطر الأوامر:

    python -m mosaed                 وضع المحادثه
    python -m mosaed "افتح الحاسبة"   أمر واحد وخلاص
    python -m mosaed whatsapp        تشغيل بوت واتساب (Webhook)
    python -m mosaed config          حاله الإعدادات
"""
import sys

from .ai import AIClient
from .assistant import Assistant
from .config import CONFIG_PATH

BANNER = """مساعد - مساعدك الذكي بالعربي للكمبيوتر
اكتب «الاوامر» عشان تشوف اللي أقدر أعمله، و«خروج» عشان تقفل."""


def _config_status():
    ai = AIClient()
    lines = [f"ملف الإعدادات: {CONFIG_PATH}",
             f"مفتاح الذكاء الاصطناعي: {'متظبط' if ai.configured else 'مش متظبط'}",
             f"الخدمه: {ai.base_url}",
             f"الموديل: {ai.model}"]
    return "\n".join(lines)


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == "whatsapp":
        from .whatsapp import run
        run()
        return 0
    if args and args[0] == "config":
        print(_config_status())
        return 0
    if args and args[0] in ("--help", "-h"):
        print(__doc__)
        return 0

    assistant = Assistant()
    if args:
        reply = assistant.handle(" ".join(args))
        print(reply)
        return 0

    print(BANNER)
    while True:
        try:
            text = input("أنت: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        reply = assistant.handle(text)
        if reply == "__EXIT__":
            print("مساعد: مع السلامه!")
            break
        print(f"مساعد: {reply}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
