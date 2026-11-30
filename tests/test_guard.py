"""Guard tests: allow-list + confirmation for risky channel commands."""
import unittest

from mosaed.guard import Guard


class FakeAssistant:
    def __init__(self):
        self.ran = []

    def handle(self, text):
        self.ran.append(text)
        return f"reply: {text}"


class TestGuard(unittest.TestCase):
    def test_no_owner_configured_disables_remote_commands(self):
        g = Guard([])
        reply = g.handle("15550000000", "what time is it", FakeAssistant())
        self.assertIn("disabled", reply)

    def test_stranger_is_refused(self):
        g = Guard(["15550000000"])
        reply = g.handle("19999999999", "what time is it", FakeAssistant())
        self.assertIn("only take commands from my owner", reply)

    def test_safe_command_runs_directly(self):
        g = Guard(["15550000000"])
        a = FakeAssistant()
        reply = g.handle("15550000000", "what time is it", a)
        self.assertEqual(reply, "reply: what time is it")
        self.assertEqual(a.ran, ["what time is it"])

    def test_risky_command_needs_confirmation(self):
        g = Guard(["15550000000"])
        a = FakeAssistant()
        reply = g.handle("15550000000", "open calculator", a)
        self.assertIn("YES", reply)
        self.assertEqual(a.ran, [])  # nothing ran yet

    def test_yes_runs_the_pending_command(self):
        g = Guard(["15550000000"])
        a = FakeAssistant()
        g.handle("15550000000", "organize downloads folder", a)
        reply = g.handle("15550000000", "yes", a)
        self.assertIn("reply: organize downloads folder", reply)

    def test_no_cancels_the_pending_command(self):
        g = Guard(["15550000000"])
        a = FakeAssistant()
        g.handle("15550000000", "clear notes", a)
        reply = g.handle("15550000000", "no", a)
        self.assertIn("Cancelled", reply)
        self.assertEqual(a.ran, [])

    def test_organize_preview_runs_without_confirmation(self):
        g = Guard(["15550000000"])
        a = FakeAssistant()
        reply = g.handle("15550000000", "organize downloads folder preview", a)
        self.assertEqual(reply, "reply: organize downloads folder preview")
        self.assertEqual(g.pending, {})


if __name__ == "__main__":
    unittest.main()
