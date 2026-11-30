"""Safety guard for commands arriving over chat channels (WhatsApp, Telegram).

Two layers, always on for channel messages:
1. Allow-list: only owner IDs in MOSAED_OWNER_IDS (comma-separated; WhatsApp
   phone numbers like 2010..., Telegram numeric user IDs) can trigger
   anything. Everyone else gets a polite refusal. If the variable is not
   set, remote commands are disabled entirely (fail closed).
2. Confirmation: risky commands (opening apps/websites, organizing or
   modifying files, clearing notes) must be confirmed: the bot asks,
   and only 'yes' (or 'confirm') runs them. Anything else cancels.
Read-only commands (time, notes list, search, AI answers) run directly.
"""
import os

from .commands import RISKY_INTENTS, parse

NO_OWNER_REPLY = ("Remote commands are disabled: the owner has not set "
                  "MOSAED_OWNER_IDS yet.")
STRANGER_REPLY = "Sorry, I only take commands from my owner."
CONFIRM_WORDS = {"yes", "yeah", "yep", "confirm", "ok", "اه", "ايوه", "اوكي"}
CANCEL_WORDS = {"no", "nope", "cancel", "لا", "الغي"}


class Guard:
    def __init__(self, owner_ids=None):
        if owner_ids is None:
            env = os.environ.get("MOSAED_OWNER_IDS", "")
            owner_ids = [x.strip() for x in env.split(",") if x.strip()]
        self.owner_ids = set(owner_ids)
        self.pending = {}  # sender_id -> command text awaiting confirmation

    def handle(self, sender_id, text, assistant):
        """Return the reply to send back for one incoming channel message."""
        if not self.owner_ids:
            return NO_OWNER_REPLY
        if sender_id not in self.owner_ids:
            return STRANGER_REPLY

        lowered = (text or "").strip().lower()
        if sender_id in self.pending:
            stored = self.pending.pop(sender_id)
            if lowered in CONFIRM_WORDS:
                return f"Running it now.\n{self._run(stored, assistant)}"
            if lowered in CANCEL_WORDS:
                return "Cancelled, nothing was changed."
            return ("Cancelled that. For the new message: "
                    f"{self.handle(sender_id, text, assistant)}")

        cmd = parse(text)
        if cmd.intent in RISKY_INTENTS and not cmd.dry_run:
            self.pending[sender_id] = text
            return (f"That changes things on the computer: '{text}'.\n"
                    "Reply YES to run it, or NO to cancel.")
        return self._run(text, assistant)

    @staticmethod
    def _run(text, assistant):
        reply = assistant.handle(text)
        return "Bye!" if reply == "__EXIT__" else reply
