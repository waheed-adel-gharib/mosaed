"""Graphical chat window for Mosaed (stdlib tkinter only, zero dependencies).

Run it with: python -m mosaed gui

Honest notes:
- tkinter ships with Python on Windows and macOS. On Linux install the
  python3-tk package if it's missing.
- The window mirrors the design mockup: dark theme, sidebar, chat bubbles.
- Voice: the mic button asks for an audio file to transcribe (needs
  MOSAED_API_KEY). Live mic recording needs an extra recording library.
"""
from pathlib import Path

BG = "#20222b"
BG_SIDE = "#191b22"
BG_INPUT = "#191b22"
BOT_BUBBLE = "#2b2f3d"
USER_BUBBLE = "#6c5ce7"
FG = "#e8eaf0"
FG_DIM = "#8a8f9e"
ACCENT = "#00b894"
WARN = "#ffb74d"

HELP_HINT = ("Try: open calculator - what time is it - find file report - "
             "organize downloads folder preview - add note ... - transcribe audio.ogg")


def build_bubble(tag, sender):
    """Bubble styling per sender. Pure data so tests can check it."""
    if sender == "user":
        return {"bg": USER_BUBBLE, "fg": "#ffffff", "anchor": "e"}
    if sender == "system":
        return {"bg": "#332a1f", "fg": WARN, "anchor": "w"}
    return {"bg": BOT_BUBBLE, "fg": FG, "anchor": "w"}


class MosaedApp:
    def __init__(self, root, assistant=None):
        import tkinter as tk
        from .assistant import Assistant

        self.tk = tk
        self.assistant = assistant or Assistant()
        root.title("Mosaed - Desktop assistant")
        root.configure(bg=BG)
        root.geometry("980x640")
        root.minsize(720, 480)

        sidebar = tk.Frame(root, bg=BG_SIDE, width=220)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        tk.Label(sidebar, text="M  Mosaed", bg=BG_SIDE, fg=FG,
                 font=("Segoe UI", 16, "bold"), anchor="w").pack(fill="x", padx=16, pady=(18, 2))
        tk.Label(sidebar, text="Desktop assistant", bg=BG_SIDE, fg=FG_DIM,
                 font=("Segoe UI", 10), anchor="w").pack(fill="x", padx=16, pady=(0, 18))
        for label, cmd in (("Chat", None), ("Notes", "show notes"),
                           ("Reminders", "show reminders"),
                           ("Help", "help"), ("Settings", None)):
            b = tk.Label(sidebar, text=("  " + label), bg=BG_SIDE, fg="#aab0bf",
                         font=("Segoe UI", 11), anchor="w", padx=10, pady=8)
            b.pack(fill="x", padx=8, pady=1)
            if cmd:
                b.bind("<Button-1>", lambda e, c=cmd: self.send_text(c))
        self.status = tk.Label(sidebar, text="", bg=BG_SIDE, fg=FG_DIM,
                               font=("Segoe UI", 9), justify="left", anchor="sw")
        self.status.pack(side="bottom", fill="x", padx=16, pady=14)
        self._refresh_status()

        main = tk.Frame(root, bg=BG)
        main.pack(side="right", fill="both", expand=True)
        tk.Label(main, text="Chat with Mosaed", bg=BG, fg=FG,
                 font=("Segoe UI", 12, "bold"), anchor="w").pack(fill="x", padx=18, pady=(14, 6))

        self.chat = tk.Text(main, bg=BG, fg=FG, font=("Segoe UI", 11),
                            relief="flat", wrap="word", state="disabled",
                            padx=18, pady=10, spacing3=8)
        self.chat.pack(fill="both", expand=True, padx=8)
        for name, style in (("user", build_bubble("user", "user")),
                            ("bot", build_bubble("bot", "bot")),
                            ("system", build_bubble("system", "system"))):
            self.chat.tag_config(name, foreground=style["fg"],
                                 lmargin1=10 if style["anchor"] == "w" else 120,
                                 lmargin2=10 if style["anchor"] == "w" else 120,
                                 rmargin=120 if style["anchor"] == "w" else 10,
                                 justify="left" if style["anchor"] == "w" else "right")

        bar = tk.Frame(main, bg=BG)
        bar.pack(fill="x", padx=12, pady=12)
        self.entry = tk.Entry(bar, bg=BG_INPUT, fg=FG, insertbackground=FG,
                              font=("Segoe UI", 11), relief="flat")
        self.entry.pack(side="left", fill="both", expand=True, ipady=9, ipadx=12)
        self.entry.bind("<Return>", lambda e: self.send_text(self.entry.get()))
        self.entry.insert(0, "Type a command or pick a voice note...")
        self.entry.bind("<FocusIn>", self._clear_placeholder)
        mic = tk.Label(bar, text="\U0001F3A4", bg=BG, fg=FG, font=("Segoe UI", 14), padx=8)
        mic.pack(side="left")
        mic.bind("<Button-1>", lambda e: self.pick_voice())
        send = tk.Label(bar, text="\u27A4", bg=USER_BUBBLE, fg="#fff",
                        font=("Segoe UI", 13), padx=12, pady=4)
        send.pack(side="left", padx=(4, 0))
        send.bind("<Button-1>", lambda e: self.send_text(self.entry.get()))

        self.add("bot", "Hi, I'm Mosaed. " + HELP_HINT)

    def _clear_placeholder(self, _event):
        if self.entry.get().startswith("Type a command"):
            self.entry.delete(0, "end")

    def _refresh_status(self):
        ai = "AI key: configured" if self.assistant.ai.configured else "AI key: not set"
        self.status.config(text="\u25CF local assistant: ready\n\u25CF " + ai)

    def add(self, sender, text):
        self.chat.config(state="normal")
        self.chat.insert("end", ("You: " if sender == "user" else "Mosaed: ")
                         + text + "\n", sender)
        self.chat.config(state="disabled")
        self.chat.see("end")

    def send_text(self, text):
        text = (text or "").strip()
        if not text or text.startswith("Type a command"):
            return
        self.entry.delete(0, "end")
        self.add("user", text)
        reply = self.assistant.handle(text)
        if reply == "__EXIT__":
            reply = "Bye! You can close the window."
        self.add("bot" if not reply.startswith("Voice") else "system", reply)
        self._refresh_status()

    def pick_voice(self):
        from tkinter import filedialog
        path = filedialog.askopenfilename(
            title="Pick a voice note to transcribe",
            filetypes=[("Audio", "*.wav *.mp3 *.ogg *.oga *.m4a *.flac"), ("All", "*.*")])
        if path:
            self.send_text(f"transcribe {path}")


def run():
    try:
        import tkinter as tk
    except ImportError as e:
        raise SystemExit(
            "tkinter is not available in this Python. On Windows/macOS it ships "
            "with the standard installer; on Linux install python3-tk. "
            "Chat mode still works: python -m mosaed") from e
    root = tk.Tk()
    MosaedApp(root)
    root.mainloop()
