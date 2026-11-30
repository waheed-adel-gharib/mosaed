"""File search and folder organizing."""
import fnmatch
import os
import shutil
from pathlib import Path

from .commands import normalize

CATEGORIES = {
    "images": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".heic"},
    "documents": {".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt",
                  ".xls", ".xlsx", ".ppt", ".pptx", ".csv"},
    "videos": {".mp4", ".mkv", ".avi", ".mov", ".webm"},
    "audio": {".mp3", ".wav", ".ogg", ".m4a", ".flac"},
    "archives": {".zip", ".rar", ".7z", ".tar", ".gz"},
    "programs": {".exe", ".msi", ".dmg", ".deb", ".apk"},
    "code": {".py", ".js", ".html", ".css", ".java", ".c", ".cpp", ".json"},
    "صور": {".jpg", ".jpeg", ".png", ".gif"},
    "مستندات": {".pdf", ".doc", ".docx"},
}
OTHER = "other"
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".cache", ".config", ".local", "snap"}
KNOWN_FOLDERS = {
    "downloads": "Downloads", "التحميلات": "Downloads", "التنزيلات": "Downloads",
    "documents": "Documents", "docs": "Documents", "المستندات": "Documents",
    "desktop": "Desktop", "سطح": "Desktop",
    "pictures": "Pictures", "photos": "Pictures", "الصور": "Pictures",
    "music": "Music", "الموسيقي": "Music",
    "videos": "Videos", "الفيديو": "Videos",
}


def resolve_folder(arg, home=None):
    """Turn a folder name or path into an existing Path, or None."""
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
    """Find files whose name contains pattern (case-insensitive)."""
    root = Path(root).expanduser()
    pat = f"*{pattern.strip().lower()}*"
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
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
    """Sort a folder's files into subfolders by type.

    Returns (moves [(name, category)], skipped_count). In dry_run mode
    nothing is moved.
    """
    path = Path(path)
    moves = []
    skipped = 0
    for item in sorted(path.iterdir()):
        if not item.is_file():
            skipped += 1
            continue
        moves.append((item.name, _category_for(item)))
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
