"""الوقت والتاريخ بالعربي ومعلومات الجهاز."""
import getpass
import platform
import shutil
from datetime import datetime
from pathlib import Path

AR_DAYS = ["الاثنين", "الثلاثاء", "الاربع", "الخميس", "الجمعه", "السبت", "الاحد"]
AR_MONTHS = ["يناير", "فبراير", "مارس", "ابريل", "مايو", "يونيو",
             "يوليو", "اغسطس", "سبتمبر", "اكتوبر", "نوفمبر", "ديسمبر"]


def now_text(now=None):
    now = now or datetime.now()
    h = now.hour % 12 or 12
    suffix = "صباحًا" if now.hour < 12 else "مساءً"
    return f"الساعه دلوقتي {h}:{now.minute:02d} {suffix}"


def today_text(now=None):
    now = now or datetime.now()
    day = AR_DAYS[now.weekday()]
    month = AR_MONTHS[now.month - 1]
    return f"النهارده {day} {now.day} {month} {now.year}"


def _ram_gb():
    try:
        with open("/proc/meminfo", encoding="ascii") as f:
            for line in f:
                if line.startswith("MemTotal"):
                    return round(int(line.split()[1]) / 1024 / 1024, 1)
    except OSError:
        pass
    return None


def system_info(home=None):
    home = Path(home) if home else Path.home()
    lines = [
        f"نظام التشغيل: {platform.system()} {platform.release()}",
        f"بايثون: {platform.python_version()}",
        f"المعالج: {__import__('os').cpu_count()} نواه",
    ]
    ram = _ram_gb()
    if ram:
        lines.append(f"الرام: {ram} جيجا")
    try:
        usage = shutil.disk_usage(home)
        lines.append(f"المساحه الفاضيه: {round(usage.free / 1024**3, 1)} جيجا")
    except OSError:
        pass
    lines.append(f"المستخدم: {getpass.getuser()}")
    return "\n".join(lines)
