"""Graphical chat window for Mosaed (stdlib tkinter only, zero dependencies).

Run it with: python -m mosaed gui

The left panel is an original drawing inspired by the owner's reference: a
large luminous cyan head and shoulders built from contour lines, a dense
particle field, and flowing blue and gold wave lines on deep navy. Every line
is a plain tkinter canvas primitive - no images, no extra packages. The chat
sits on the right so the text stays readable.

Honest notes:
- tkinter ships with Python on Windows and macOS. On Linux install the
  python3-tk package if it's missing.
- The art is redrawn when the window is resized; the halo rings pulse slowly.
- Voice: the mic button asks for an audio file to transcribe (needs
  MOSAED_API_KEY). Live mic recording needs an extra recording library.
"""
import math
import random

BG_DEEP = "#03060c"
PANEL = "#060c16"
PANEL_2 = "#081320"
BORDER = "#12324c"
FG = "#dfeaf6"
FG_DIM = "#7f93a8"
CYAN = "#4fd7ff"
CYAN_MID = "#1d6f9e"
GOLD = "#ffb057"
GOLD_DIM = "#8a5a22"
USER_BUBBLE = "#0f3d5c"
BOT_BUBBLE = "#0b1a2b"
WARN = "#ffc46b"
ACCENT = CYAN
ART_W = 430

HELP_HINT = ("Try: open calculator - what time is it - find file report - "
             "organize downloads folder preview - add note ... - transcribe audio.ogg")


def _lerp(c1, c2, t):
    """Blend two #rrggbb colours."""
    t = max(0.0, min(1.0, t))
    a = tuple(int(c1[i:i + 2], 16) for i in (1, 3, 5))
    b = tuple(int(c2[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))


def build_bubble(tag, sender):
    """Bubble styling per sender. Pure data so tests can check it."""
    if sender == "user":
        return {"bg": USER_BUBBLE, "fg": "#eaf8ff", "anchor": "e"}
    if sender == "system":
        return {"bg": "#241a0c", "fg": WARN, "anchor": "w"}
    return {"bg": BOT_BUBBLE, "fg": FG, "anchor": "w"}


def draw_art(canvas, w, h, seed=11):
    """Paint the luminous spirit panel. Returns the halo item ids."""
    canvas.delete("all")
    rnd = random.Random(seed)
    top_h = 92.0
    bot_y = h - 198.0

    for y in range(0, h, 2):
        base = _lerp("#081a2e", "#02040a", y / max(1, h))
        d = rnd.randint(-2, 2)
        r, g, b = (int(base[i:i + 2], 16) for i in (1, 3, 5))
        canvas.create_line(0, y, w, y, fill="#%02x%02x%02x" % (
            max(0, min(255, r + d)), max(0, min(255, g + d)), max(0, min(255, b + d))))

    cx = w * 0.5
    hw = w * 0.155
    hh = hw * 1.38
    head_cy = top_h + (bot_y - top_h) * 0.30
    neck_y = head_cy + hh * 0.88
    body_bottom = bot_y - 4.0
    fade_from = neck_y + (body_bottom - neck_y) * 0.34
    shoulder = w * 0.30

    for i in range(18, 0, -1):
        r = hw + i * 16
        canvas.create_oval(cx - r * 1.05, head_cy - r, cx + r * 1.05, head_cy + r,
                           fill=_lerp("#0c3355", "#04101d", i / 18.0), outline="")

    for _ in range(700):
        x = rnd.uniform(0, w)
        y = rnd.uniform(top_h, bot_y)
        near = max(0.0, 1.0 - math.hypot((x - cx) / 1.9, y - head_cy) / (h * 0.5))
        if rnd.random() > 0.3 + 0.65 * near:
            continue
        size = 1 if rnd.random() < 0.8 else 2
        canvas.create_oval(x, y, x + size, y + size, outline="",
                           fill=_lerp("#0c3554", "#84e2ff", 0.16 + 0.84 * near * rnd.random()))

    for i in range(13):
        gold = i >= 9
        amp, freq = rnd.uniform(10, 30), rnd.uniform(1.0, 2.8)
        base_y, phase = rnd.uniform(top_h + 10, bot_y - 10), rnd.uniform(0, 6.28)
        col = _lerp(GOLD_DIM, "#4a2c08", rnd.random() * 0.6) if gold else \
            _lerp("#1f7fb4", "#061c2b", rnd.random() * 0.5)
        pts = []
        for s in range(-10, w + 14, 10):
            pts += [s, base_y + amp * math.sin(freq * s / w * 6.28 + phase)]
        canvas.create_line(*pts, fill=col, smooth=True, width=1)

    def half_at(y):
        if y <= neck_y:
            k = (y - head_cy) / hh
            return hw * math.sqrt(max(0.0, 1.0 - k * k))
        t = min(1.0, (y - neck_y) / (body_bottom - neck_y))
        rise = min(1.0, t / 0.3)
        flare = hw * 0.5 + (shoulder - hw * 0.5) * (1 - (1 - rise) ** 2)
        return flare * (1 - 0.16 * max(0.0, t - 0.3))

    y = head_cy - hh
    while y < body_bottom:
        half = half_at(y)
        if half > 0.8:
            fade = 1.0 if y < fade_from else max(0.0, 1.0 - (y - fade_from) / (body_bottom - fade_from))
            segs = 10
            for s in range(segs):
                x0 = -half + 2 * half * s / segs
                x1 = -half + 2 * half * (s + 1) / segs
                mid = (x0 + x1) / 2
                bright = fade * (0.1 + 0.6 * (1 - abs(mid) / max(1.0, half)))
                canvas.create_line(cx + x0, y, cx + x1, y, fill=_lerp("#06182a", CYAN, bright))
        y += 4.2

    for j in range(-15, 16):
        gold = j in (-10, -9, 9, 10)
        pts, fade = [], 1.0
        for s in range(0, 25):
            t = s / 24.0
            yy = neck_y - 12 + t * (body_bottom - neck_y + 12)
            spread = 1 + 0.7 * t
            fade = 1.0 if yy < fade_from else max(0.0, 1.0 - (yy - fade_from) / (body_bottom - fade_from))
            pts += [cx + j * (hw * 0.13) * spread + 7 * math.sin(t * 2.6 + j * 0.6), yy]
        col = _lerp("#1a1206", GOLD, 0.42 * fade) if gold else \
            _lerp("#06182a", "#57c8ee", 0.72 * fade)
        canvas.create_line(*pts, fill=col, smooth=True, width=1)

    for i in range(14, 0, -1):
        k = i / 14.0
        canvas.create_oval(cx - hw * 0.30 * k, head_cy - hh * 0.34 * k,
                           cx + hw * 0.30 * k, head_cy + hh * 0.34 * k,
                           fill=_lerp("#fff7e2", "#8f4a12", 1 - k * 0.8), outline="")
    canvas.create_oval(cx - hw, head_cy - hh, cx + hw, head_cy + hh,
                       outline=_lerp(CYAN, "#0b3149", 0.18), width=2)

    halo = []
    for i in range(5):
        r = hw * 1.45 + i * 24
        halo.append(canvas.create_oval(cx - r, head_cy - r * 0.95, cx + r, head_cy + r * 0.95,
                                       outline=_lerp("#14577f", "#05101c", i / 5.0), width=1))

    # header and footer plates keep the labels readable
    canvas.create_rectangle(0, 0, w, top_h, fill="#03070d", outline="")
    canvas.create_rectangle(0, bot_y, w, h, fill="#03070d", outline="")
    canvas.create_line(0, top_h, w, top_h, fill=BORDER)
    canvas.create_line(0, bot_y, w, bot_y, fill=BORDER)
    canvas.create_text(26, 30, text="MOSAED", anchor="w", fill="#f2f9ff",
                       font=("Segoe UI", 24, "bold"))
    canvas.create_text(27, 62, text="your personal desktop assistant", anchor="w",
                       fill=CYAN_MID, font=("Segoe UI", 10))
    canvas.create_line(27, 80, 210, 80, fill=_lerp(GOLD_DIM, "#2a1a06", 0.3))
    return halo


class MosaedApp:
    def __init__(self, root, assistant=None):
        import tkinter as tk
        from .assistant import Assistant

        self.tk = tk
        self.assistant = assistant or Assistant()
        root.title("Mosaed - Desktop assistant")
        root.configure(bg=BG_DEEP)
        root.geometry("1120x720")
        root.minsize(900, 600)

        self.art = tk.Canvas(root, bg=BG_DEEP, highlightthickness=0, width=ART_W)
        self.art.pack(side="left", fill="y")
        self._halo = draw_art(self.art, ART_W, 720)
        self._art_h = 720
        self._pulse = 0
        root.bind("<Configure>", self._on_resize)
        root.after(90, self._animate)

        self._menu = {}
        for i, (label, cmd) in enumerate((("Chat", None), ("Notes", "show notes"),
                                          ("Reminders", "show reminders"),
                                          ("Help", "help"))):
            item = self.art.create_text(28, 720 - 176 + i * 28, text=label, anchor="w",
                                        fill="#9db2c6", font=("Segoe UI", 11))
            if cmd:
                self.art.tag_bind(item, "<Button-1>", lambda e, c=cmd: self.send_text(c))
            self._menu[label] = item
        self.art.create_line(24, 720 - 190, ART_W - 24, 720 - 190, fill=BORDER)
        self.status = self.art.create_text(28, 720 - 40, text="", anchor="w", fill=FG_DIM,
                                           font=("Segoe UI", 9), width=ART_W - 56)
        self._refresh_status()

        main = tk.Frame(root, bg=PANEL)
        main.pack(side="right", fill="both", expand=True, padx=(0, 12), pady=12)

        head = tk.Frame(main, bg=PANEL)
        head.pack(side="top", fill="x", padx=16, pady=(12, 8))
        tk.Label(head, text="Chat with Mosaed", bg=PANEL, fg="#eef7ff",
                 font=("Segoe UI", 11, "bold"), anchor="w").pack(side="left")
        self.mode = tk.Label(head, text="", bg=PANEL, fg=CYAN_MID,
                             font=("Segoe UI", 9), anchor="e")
        self.mode.pack(side="right")
        tk.Frame(main, bg=BORDER, height=1).pack(side="top", fill="x", padx=16)

        bar = tk.Frame(main, bg=PANEL)
        bar.pack(side="bottom", fill="x", padx=12, pady=12)
        field = tk.Frame(bar, bg=PANEL_2, highlightbackground="#16405c", highlightthickness=1)
        field.pack(side="left", fill="both", expand=True)
        self.entry = tk.Entry(field, bg=PANEL_2, fg=FG, insertbackground=CYAN,
                              font=("Segoe UI", 11), relief="flat")
        self.entry.pack(side="left", fill="both", expand=True, ipady=10, ipadx=12)
        self.entry.bind("<Return>", lambda e: self.send_text(self.entry.get()))
        self.entry.insert(0, "Type a command or pick a voice note...")
        self.entry.bind("<FocusIn>", self._clear_placeholder)
        self.mic = tk.Label(bar, text="voice file", bg=PANEL, fg=CYAN,
                            font=("Segoe UI", 10, "bold"), padx=10)
        self.mic.pack(side="left")
        self.mic.bind("<Button-1>", lambda e: self.pick_voice())
        self.send_btn = tk.Label(bar, text="\u27A4", bg="#12557d", fg="#eaf8ff",
                                 font=("Segoe UI", 13), padx=16, pady=7)
        self.send_btn.pack(side="left", padx=(8, 0))
        self.send_btn.bind("<Button-1>", lambda e: self.send_text(self.entry.get()))

        self.chat = tk.Text(main, bg=PANEL, fg=FG, font=("Segoe UI", 11),
                            relief="flat", wrap="word", state="disabled",
                            padx=14, pady=10, spacing3=10, insertbackground=CYAN,
                            selectbackground="#123a55", borderwidth=0, highlightthickness=0)
        self.chat.pack(side="top", fill="both", expand=True, padx=6, pady=(8, 0))
        for name, style in (("user", build_bubble("user", "user")),
                            ("bot", build_bubble("bot", "bot")),
                            ("system", build_bubble("system", "system"))):
            left = style["anchor"] == "w"
            self.chat.tag_config(
                name, foreground=style["fg"], background=style["bg"],
                lmargin1=6 if left else 130, lmargin2=6 if left else 130,
                rmargin=130 if left else 6, justify="left" if left else "right",
                spacing1=6, spacing3=6, borderwidth=6, relief="flat")

        self.add("bot", "Hi, I'm Mosaed. " + HELP_HINT)

    def _on_resize(self, event):
        if event.widget is not getattr(self, "art", None):
            return
        h = self.art.winfo_height()
        if abs(h - self._art_h) < 8:
            return
        self._art_h = h
        self._halo = draw_art(self.art, ART_W, h)
        for i, label in enumerate(("Chat", "Notes", "Reminders", "Help")):
            self.art.coords(self._menu[label], 28, h - 176 + i * 28)
        self.art.coords(self.status, 28, h - 40)

    def _animate(self):
        self._pulse = (self._pulse + 1) % 70
        t = abs(math.sin(self._pulse / 70.0 * math.pi))
        for i, item in enumerate(self._halo):
            try:
                self.art.itemconfig(item, outline=_lerp("#0e3c5c", "#2b8fc0", t * (0.55 - i * 0.09)))
            except Exception:
                return
        self.art.after(90, self._animate)

    def _clear_placeholder(self, _event):
        if self.entry.get().startswith("Type a command"):
            self.entry.delete(0, "end")

    def _refresh_status(self):
        """Say exactly what is live: local commands work, AI and channels need keys."""
        if self.assistant.ai.configured:
            ai = "AI key: configured"
            mode = "local + AI"
            colour = CYAN
        else:
            ai = "AI key: not set (local commands only)"
            mode = "local only"
            colour = CYAN_MID
        self.art.itemconfig(self.status, text="\u25CF local commands: ready\n\u25CF " + ai)
        if hasattr(self, "mode"):
            self.mode.config(text=mode, fg=colour)

    def add(self, sender, text):
        self.chat.config(state="normal")
        self.chat.insert("end", ("You: " if sender == "user" else "Mosaed: ") + text + "\n", sender)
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
