"""The assistant's brain: routes parsed commands to actions and replies."""
from pathlib import Path

from . import apps, fileops, sysinfo, voice
from .ai import AIClient, AIError
from .commands import parse
from .notes import NotesStore

HELP_TEXT = """Here's what I understand:
- open calculator / notepad / browser / files / terminal / paint / word / excel
- open google.com / youtube / gmail / github (or paste a URL)
- find file report (or: find photos in downloads)
- organize downloads folder (or: organize downloads folder preview - no moving)
- what time is it / what's today / system info
- add note ... / show notes / clear notes
- remind me ... / show reminders
- transcribe <audio file> (voice notes to text, needs MOSAED_API_KEY)
- anything else gets answered by AI (if a key is configured)
- exit"""

AI_FALLBACK = (
    "I'm not sure what you mean. Type 'help' to see what I can do.\n"
    "To answer open questions with AI, set MOSAED_API_KEY (see .env.example)."
)


class Assistant:
    def __init__(self, ai=None, home=None, notes_dir=None):
        self.ai = ai or AIClient()
        self.home = Path(home) if home else Path.home()
        self.notes = NotesStore(notes_dir)
        self.history = []

    def handle(self, text):
        """Reply to one user sentence. Returns the reply text."""
        cmd = parse(text)
        intent = cmd.intent

        if intent == "empty":
            return "Type a command, for example 'help'."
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
            if "site" in cmd.arg.lower() or "." in cmd.arg or "http" in cmd.arg.lower() \
                    or cmd.arg.strip().lower() in apps.SITES:
                return apps.open_url(cmd.arg)[1]
            return apps.open_app(cmd.arg)[1]
        if intent == "search":
            return self._search(cmd.arg)
        if intent == "organize":
            return self._organize(cmd.arg, cmd.dry_run)
        if intent == "transcribe":
            return self._transcribe(cmd.arg)
        if intent == "note_add":
            if not cmd.arg:
                return "Note what? For example: 'add note call Ahmed tomorrow'."
            self.notes.add(cmd.arg)
            return f"Noted: {cmd.arg}"
        if intent == "note_list":
            return self._list_notes("note", "Notes")
        if intent == "note_clear":
            n = self.notes.clear("note")
            return f"Cleared {n} note(s)." if n else "No notes to clear."
        if intent == "remind":
            if not cmd.arg:
                return "Remind you of what? For example: 'remind me about the doctor appointment'."
            self.notes.add(cmd.arg, kind="reminder")
            return (f"Reminder saved: {cmd.arg}\n"
                    "(Honest note: there's no background alarm; reminders show "
                    "when you type 'show reminders'.)")
        if intent == "reminders":
            return self._list_notes("reminder", "Reminders")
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
            for w in ("for ", "file ", "files ", "a ", "the "):
                if pattern.lower().startswith(w):
                    pattern = pattern[len(w):]
                    changed = True
        if " in " in pattern.lower():
            pattern, folder_arg = pattern.rsplit(" in ", 1)
            resolved = fileops.resolve_folder(folder_arg, self.home)
            if resolved is None:
                return f"I can't find a folder called '{folder_arg}'."
            folder = resolved
        if not pattern:
            return "Find what? For example: 'find file report'."
        found = fileops.search_files(folder, pattern)
        if not found:
            return f"No files matching '{pattern}' under {folder}."
        lines = [f"Found {len(found)} file(s):"]
        lines += [f"- {p}" for p in found[:10]]
        if len(found) > 10:
            lines.append(f"... and {len(found) - 10} more.")
        return "\n".join(lines)

    def _organize(self, arg, dry_run):
        folder = fileops.resolve_folder(arg, self.home)
        if folder is None or not folder.is_dir():
            return ("Which folder? For example: 'organize downloads folder'."
                    if not arg else f"I can't find a folder called '{arg}'.")
        moves, skipped = fileops.organize_folder(folder, dry_run=dry_run)
        if not moves:
            return f"{folder} has no files to organize."
        header = ("Preview - nothing will be moved:" if dry_run
                  else "Folder organized:")
        lines = [header]
        for name, cat in moves[:10]:
            lines.append(f"- {name} -> {cat}")
        if len(moves) > 10:
            lines.append(f"... and {len(moves) - 10} more files.")
        return "\n".join(lines)

    def _transcribe(self, arg):
        if not arg:
            return ("Transcribe what? For example: 'transcribe voice-note.ogg'. "
                    "Needs MOSAED_API_KEY (see .env.example).")
        try:
            return f"Transcript: {voice.transcribe_file(arg)}"
        except voice.VoiceError as e:
            return str(e)

    def _list_notes(self, kind, title):
        notes = self.notes.list(kind)
        if not notes:
            return f"No {title.lower()} saved."
        lines = [f"{title}:"]
        for i, n in enumerate(notes, 1):
            lines.append(f"{i}. {n['text']} ({n['at'][:16].replace('T', ' ')})")
        return "\n".join(lines)
