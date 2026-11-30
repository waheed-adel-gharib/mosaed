"""Open apps and websites by name.

The app map is a fixed whitelist on purpose: no arbitrary shell commands
are ever built from the text, and nothing runs through a shell.
"""
import shutil
import subprocess
import sys
import webbrowser
from urllib.parse import urlparse

from .commands import normalize

APPS = {
    "calculator": {
        "names": ["calculator", "calc", "الحاسبه", "حاسبه"],
        "win32": ["calc"],
        "linux": ["gnome-calculator", "kcalc", "xcalc"],
        "darwin": ["open", "-a", "Calculator"],
    },
    "notepad": {
        "names": ["notepad", "text editor", "editor", "المفكره", "مفكره", "نوت باد"],
        "win32": ["notepad"],
        "linux": ["gedit", "xed", "mousepad", "kate"],
        "darwin": ["open", "-a", "TextEdit"],
    },
    "files": {
        "names": ["files", "file manager", "explorer", "الملفات", "مستكشف"],
        "win32": ["explorer"],
        "linux": ["nautilus", "dolphin", "thunar", "nemo"],
        "darwin": ["open", "~"],
    },
    "terminal": {
        "names": ["terminal", "console", "الطرفيه", "الترمينال"],
        "win32": ["cmd"],
        "linux": ["gnome-terminal", "konsole", "xterm", "x-terminal-emulator"],
        "darwin": ["open", "-a", "Terminal"],
    },
    "paint": {
        "names": ["paint", "الرسام", "رسام"],
        "win32": ["mspaint"],
        "linux": ["pinta", "gimp", "kolourpaint"],
        "darwin": ["open", "-a", "Paintbrush"],
    },
    "browser": {
        "names": ["browser", "chrome", "firefox", "المتصفح", "البراوزر", "كروم"],
        "win32": ["chrome", "firefox", "msedge"],
        "linux": ["firefox", "chromium", "chromium-browser", "google-chrome"],
        "darwin": ["open", "-a", "Safari"],
    },
    "word": {
        "names": ["word", "writer", "وورد"],
        "win32": ["winword"],
        "linux": ["libreoffice", "--writer"],
        "darwin": ["open", "-a", "Pages"],
    },
    "excel": {
        "names": ["excel", "spreadsheet", "اكسيل"],
        "win32": ["excel"],
        "linux": ["libreoffice", "--calc"],
        "darwin": ["open", "-a", "Numbers"],
    },
}

SITES = {
    "google": "https://www.google.com",
    "youtube": "https://www.youtube.com",
    "facebook": "https://www.facebook.com",
    "gmail": "https://mail.google.com",
    "github": "https://github.com",
    "twitter": "https://x.com",
    "whatsapp": "https://web.whatsapp.com",
    "جوجل": "https://www.google.com",
    "يوتيوب": "https://www.youtube.com",
    "جيميل": "https://mail.google.com",
    "جيت هاب": "https://github.com",
}


def _platform_key():
    if sys.platform.startswith("win"):
        return "win32"
    if sys.platform == "darwin":
        return "darwin"
    return "linux"


def _find_app(arg):
    n = normalize(arg)
    for key, app in APPS.items():
        for name in app["names"]:
            if normalize(name) in n:
                return key
    return None


def open_app(arg):
    """Open an app by name. Returns (ok, message)."""
    if not arg:
        return False, "Open what? For example: 'open calculator' or 'open google.com'."
    key = _find_app(arg)
    if key is None:
        known = ", ".join(sorted({a["names"][0] for a in APPS.values()}))
        return False, (f"I don't know an app called '{arg}'. I know: {known}. "
                       "For websites use 'open google.com'.")
    app = APPS[key]
    plat = _platform_key()
    cmds = app.get(plat) or app["linux"]
    if plat in ("win32", "darwin"):
        exe = cmds[0]
        if sys.platform.startswith("win") or shutil.which(exe):
            try:
                subprocess.Popen([exe] + cmds[1:])
                return True, f"Opening {app['names'][0]}."
            except OSError:
                pass
        return False, f"Can't find {app['names'][0]} on this machine."
    for exe in cmds:
        if shutil.which(exe):
            try:
                subprocess.Popen([exe], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return True, f"Opening {app['names'][0]} ({exe})."
            except OSError:
                continue
    return False, (f"Can't find {app['names'][0]} installed on this machine "
                   f"(looked for: {', '.join(cmds)}).")


def open_url(arg):
    """Open a website in the default browser."""
    n = normalize(arg)
    for name, url in SITES.items():
        if normalize(name) in n:
            if webbrowser.open(url):
                return True, f"Opening {url}"
            return False, "I couldn't open a browser on this machine (no display found)."
    url = arg.strip()
    if url.lower().startswith("site "):
        url = url[5:].strip()
    if "." in url and " " not in url:
        if not urlparse(url).scheme:
            url = "https://" + url
        if webbrowser.open(url):
            return True, f"Opening {url}"
        return False, "I couldn't open a browser on this machine (no display found)."
    return False, f"I don't understand the site '{arg}'. Try 'open google.com' or paste a URL."
