"""Run Mosaed from the command line:

    python -m mosaed                    interactive chat
    python -m mosaed gui                graphical chat window (tkinter)
    python -m mosaed "open calculator"  single command
    python -m mosaed whatsapp           run the WhatsApp bot (webhook)
    python -m mosaed telegram           run the Telegram bot (webhook)
    python -m mosaed config             show config status
"""
import sys

from .ai import AIClient
from .assistant import Assistant
from .config import CONFIG_PATH

BANNER = """Mosaed - your English-speaking desktop assistant
Type 'help' to see what I can do, 'exit' to quit."""


def _config_status():
    ai = AIClient()
    lines = [f"Config file: {CONFIG_PATH}",
             f"AI key: {'configured' if ai.configured else 'not configured'}",
             f"Service: {ai.base_url}",
             f"Model: {ai.model}"]
    return "\n".join(lines)


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == "gui":
        from .gui import run as run_gui
        run_gui()
        return 0
    if args and args[0] == "whatsapp":
        from .whatsapp import run
        run()
        return 0
    if args and args[0] == "telegram":
        from .telegram import run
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
        print(assistant.handle(" ".join(args)))
        return 0

    print(BANNER)
    while True:
        try:
            text = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        reply = assistant.handle(text)
        if reply == "__EXIT__":
            print("Mosaed: Bye!")
            break
        print(f"Mosaed: {reply}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
