"""فتح البرامج والمواقع بأسمائها العربية.

خريطة البرامج معروفة ومحدودة عن قصد: مفيش تشغيل لأوامر عشوائية من
النص، والتنفيذ بيتم من غير shell.
"""
import shutil
import subprocess
import sys
import webbrowser
from urllib.parse import urlparse

from .commands import normalize

# كل برنامج: أسماء عربية محتملة + أوامر لكل نظام تشغيل.
APPS = {
    "calculator": {
        "names": ["الحاسبه", "حاسبه", "الاله الحاسبه", "الحاسبة"],
        "win32": ["calc"],
        "linux": ["gnome-calculator", "kcalc", "xcalc"],
        "darwin": ["open", "-a", "Calculator"],
    },
    "notepad": {
        "names": ["المفكره", "مفكره", "نوت باد", "نوتباد"],
        "win32": ["notepad"],
        "linux": ["gedit", "xed", "mousepad", "kate"],
        "darwin": ["open", "-a", "TextEdit"],
    },
    "files": {
        "names": ["الملفات", "مستكشف الملفات", "مدير الملفات"],
        "win32": ["explorer"],
        "linux": ["nautilus", "dolphin", "thunar", "pcmanfm"],
        "darwin": ["open", "~"],
    },
    "terminal": {
        "names": ["الطرفيه", "الترمينال", "الكونسول"],
        "win32": ["cmd"],
        "linux": ["gnome-terminal", "konsole", "xterm", "x-terminal-emulator"],
        "darwin": ["open", "-a", "Terminal"],
    },
    "paint": {
        "names": ["الرسام", "رسام"],
        "win32": ["mspaint"],
        "linux": ["pinta", "gimp", "kolourpaint"],
        "darwin": ["open", "-a", "Paintbrush"],
    },
    "browser": {
        "names": ["المتصفح", "البراوزر", "كروم", "فايرفوكس"],
        "win32": ["chrome", "firefox", "msedge"],
        "linux": ["firefox", "chromium", "chromium-browser", "google-chrome"],
        "darwin": ["open", "-a", "Safari"],
    },
    "word": {
        "names": ["وورد", "الوورد"],
        "win32": ["winword"],
        "linux": ["libreoffice", "--writer"],
        "darwin": ["open", "-a", "Pages"],
    },
    "excel": {
        "names": ["اكسيل", "الاكسيل"],
        "win32": ["excel"],
        "linux": ["libreoffice", "--calc"],
        "darwin": ["open", "-a", "Numbers"],
    },
}

SITES = {
    "جوجل": "https://www.google.com",
    "يوتيوب": "https://www.youtube.com",
    "فيسبوك": "https://www.facebook.com",
    "جيميل": "https://mail.google.com",
    "جيت هاب": "https://github.com",
    "تويتر": "https://x.com",
    "واتساب": "https://web.whatsapp.com",
}


def _platform_key():
    if sys.platform.startswith("win"):
        return "win32"
    if sys.platform == "darwin":
        return "darwin"
    return "linux"


def _find_app(arg):
    """يرجّع مفتاح البرنامج لو الاسم موجود في الخريطة."""
    n = normalize(arg)
    for key, app in APPS.items():
        for name in app["names"]:
            if normalize(name) in n:
                return key
    return None


def open_app(arg):
    """يفتح برنامج بالاسم. يرجّع (نجاح؟, رسالة للمستخدم)."""
    if not arg:
        return False, "قولي افتح إيه، مثلاً: «افتح الحاسبة» أو «افتح موقع جوجل»."
    key = _find_app(arg)
    if key is None:
        return False, (
            f"مش عارف برنامج اسمه «{arg}». البرامج اللي أعرفها: "
            + "، ".join(a["names"][0] for a in APPS.values())
            + ". وللي فيه دوت كوم استخدم «افتح موقع ...»."
        )
    plat = _platform_key()
    cmds = APPS[key].get(plat) or APPS[key]["linux"]
    if plat in ("win32", "darwin"):
        exe = cmds[0]
        if sys.platform.startswith("win") or shutil.which(exe):
            try:
                subprocess.Popen([exe] + cmds[1:])
                return True, f"فتحت {APPS[key]['names'][0]}."
            except OSError:
                pass
        return False, f"مش قادر ألاقي {APPS[key]['names'][0]} على الجهاز ده."
    for exe in cmds:
        if shutil.which(exe):
            try:
                subprocess.Popen([exe], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return True, f"فتحت {APPS[key]['names'][0]} ({exe})."
            except OSError:
                continue
    return False, (
        f"مش لاقي {APPS[key]['names'][0]} متسطب على الجهاز ده "
        f"(دوّرت على: {'، '.join(cmds)})."
    )


def open_url(arg):
    """يفتح موقع في المتصفح الافتراضي."""
    n = normalize(arg)
    for name, url in SITES.items():
        if normalize(name) in n:
            if webbrowser.open(url):
                return True, f"فتحت {url}"
            return False, "مش قادر أفتح متصفح على الجهاز ده (مفيش واجهة رسومية ظاهرة)."
    url = arg.strip()
    if "." in url and " " not in url:
        if not urlparse(url).scheme:
            url = "https://" + url
        if webbrowser.open(url):
            return True, f"فتحت {url}"
        return False, "مش قادر أفتح متصفح على الجهاز ده (مفيش واجهة رسومية ظاهرة)."
    return False, f"مش فاهم الموقع «{arg}». جرّب: «افتح موقع جوجل» أو اكتب الرابط."
