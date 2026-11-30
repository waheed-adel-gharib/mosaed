"""GUI tests: the logic that does not need a display (tkinter is optional)."""
import unittest

from mosaed import gui


class TestGuiLogic(unittest.TestCase):
    def test_import_does_not_require_tkinter(self):
        self.assertTrue(hasattr(gui, "run"))
        self.assertTrue(hasattr(gui, "MosaedApp"))

    def test_bubble_styles(self):
        user = gui.build_bubble("user", "user")
        bot = gui.build_bubble("bot", "bot")
        system = gui.build_bubble("system", "system")
        self.assertEqual(user["anchor"], "e")
        self.assertEqual(bot["anchor"], "w")
        self.assertNotEqual(user["bg"], bot["bg"])
        self.assertNotEqual(system["bg"], bot["bg"])

    def test_run_fails_gracefully_without_tkinter(self):
        try:
            import tkinter  # noqa: F401
            self.skipTest("tkinter available here; graceful-failure path is for bare systems")
        except ImportError:
            with self.assertRaises(SystemExit) as cm:
                gui.run()
            self.assertIn("tkinter", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
