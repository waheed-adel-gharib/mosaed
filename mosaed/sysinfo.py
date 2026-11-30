"""Time, date and system information."""
import getpass
import platform
import shutil
from datetime import datetime
from pathlib import Path


def now_text(now=None):
    now = now or datetime.now()
    h = now.hour % 12 or 12
    suffix = "AM" if now.hour < 12 else "PM"
    return f"It's {h}:{now.minute:02d} {suffix}"


def today_text(now=None):
    now = now or datetime.now()
    return f"Today is {now.strftime('%A, %B')} {now.day}, {now.year}"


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
        f"System: {platform.system()} {platform.release()}",
        f"Python: {platform.python_version()}",
        f"CPU cores: {__import__('os').cpu_count()}",
    ]
    ram = _ram_gb()
    if ram:
        lines.append(f"RAM: {ram} GB")
    try:
        usage = shutil.disk_usage(home)
        lines.append(f"Free disk space: {round(usage.free / 1024**3, 1)} GB")
    except OSError:
        pass
    lines.append(f"User: {getpass.getuser()}")
    return "\n".join(lines)
