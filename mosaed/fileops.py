"""البحث عن الملفات وترتيب الفولدرات."""
import fnmatch
import shutil
from pathlib import Path

from .commands import normalize

CATEGORIES = {
    "صور": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".heic"},
    "مستندات": {".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt",
                ".xls", ".xlsx", ".ppt", ".pptx", ".csv"},
    "فيديو": {".mp4", ".mkv", ".avi", ".mov", ".webm"},
    "صوت": {".mp3", ".wav", ".ogg", ".m4a", ".flac"},
    "ارشيف": {".zip", ".rar", ".7z", ".tar", ".gz"},
    "برامج": {".exe", ".msi", ".dmg", ".deb", ".apk"},
    "كود": {".py", ".js", ".html", ".css", ".java", ".c", ".cpp", ".json"},
}
OTHER = "حاجات تانيه"

SKIP_DIRS = {".git", ".svn", "node_modules", "__pycache__", ".cache",
             ".config", ".local", "snap", ".venv", "venv"}

KNOWN_FOLDERS = {
    "التحميلات": "Downloads",
    "التنزيلات": "Downloads",
    "الدونلود": "Downloads",
    "المستندات": "Documents",
    "الدوكيومنت": "Documents",
    "سطح المكتب": "Desktop",
    "الديسكتوب": "Desktop",
    "الصور": "Pictures",
    "الموسيقي": "Music",
    "الفيديو": "Videos",
}


def resolve_folder(arg, home=None):
    """يحوّل اسم فولدر عربي أو مسار لـ Path موجود، أو None."""
    home = Path(home) if home else Path.home()
    arg = (arg or "").strip()
    if not arg:
        return None
    for word in arg.split():
        for name, folder in KNOWN_FOLDERS.items():
            if normalize(name) == normalize(word):
                return home / folder
    p = Path(arg).expanduser()
    if not p.is_absolute():
        p = home / p
    return p if p.is_dir() else None


def search_files(root, pattern, limit=25):
    """يدور على ملفات فيها الاسم (من غير حساسية لحالة الحروف)."""
    root = Path(root).expanduser()
    pat = f"*{pattern.strip().lower()}*"
    found = []
    for dirpath, dirnames, filenames in __import__("os").walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS
                       and not d.startswith(".")]
        for name in filenames:
            if fnmatch.fnmatch(name.lower(), pat):
                found.append(str(Path(dirpath) / name))
                if len(found) >= limit:
                    return found
    return sorted(found)


def _category_for(path):
    ext = path.suffix.lower()
    for cat, exts in CATEGORIES.items():
        if ext in exts:
            return cat
    return OTHER


def organize_folder(path, dry_run=False):
    """يرتب ملفات الفولدر في فولدرات حسب النوع.

    يرجّع (قايمة نقلات [(اسم, تصنيف)], عدد اللي اتخطّى). في وضع العرض
    (dry_run) مفيش أي ملف بيتحرك.
    """
    path = Path(path)
    moves = []
    skipped = 0
    for item in sorted(path.iterdir()):
        if not item.is_file():
            skipped += 1
            continue
        cat = _category_for(item)
        moves.append((item.name, cat))
    if dry_run:
        return moves, skipped
    for name, cat in moves:
        src = path / name
        dst_dir = path / cat
        dst_dir.mkdir(exist_ok=True)
        dst = dst_dir / name
        i = 1
        while dst.exists():
            dst = dst_dir / f"{src.stem} ({i}){src.suffix}"
            i += 1
        shutil.move(str(src), str(dst))
    return moves, skipped
