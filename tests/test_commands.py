import unittest

from mosaed.commands import normalize, parse


class TestNormalize(unittest.TestCase):
    def test_lowercases(self):
        self.assertEqual(normalize("Open Calculator"), "open calculator")

    def test_unifies_arabic_letters(self):
        self.assertEqual(normalize("ألحاسبة"), normalize("الحاسبه"))


class TestParse(unittest.TestCase):
    def test_open(self):
        self.assertEqual(parse("open calculator").intent, "open")
        self.assertEqual(parse("launch the browser").intent, "open")

    def test_search(self):
        p = parse("find report file")
        self.assertEqual(p.intent, "search")
        self.assertIn("report", p.arg)

    def test_organize_and_preview(self):
        self.assertEqual(parse("organize downloads folder").intent, "organize")
        self.assertTrue(parse("organize downloads folder preview").dry_run)
        self.assertFalse(parse("organize downloads folder").dry_run)

    def test_organize_preview_strips_keyword_from_path(self):
        cmd = parse("organize /tmp/mosaed_demo preview")
        self.assertTrue(cmd.dry_run)
        self.assertEqual(cmd.arg, "/tmp/mosaed_demo")

    def test_transcribe(self):
        cmd = parse("transcribe voice-note.ogg")
        self.assertEqual(cmd.intent, "transcribe")
        self.assertEqual(cmd.arg, "voice-note.ogg")

    def test_notes_and_reminders(self):
        self.assertEqual(parse("add note call Ahmed").intent, "note_add")
        self.assertEqual(parse("show notes").intent, "note_list")
        self.assertEqual(parse("clear notes").intent, "note_clear")
        self.assertEqual(parse("remind me about the doctor").intent, "remind")
        self.assertEqual(parse("show reminders").intent, "reminders")

    def test_remind_strips_me(self):
        p = parse("remind me about the doctor")
        self.assertEqual(p.arg, "about the doctor")

    def test_time_date_sysinfo(self):
        self.assertEqual(parse("what time is it").intent, "time")
        self.assertEqual(parse("what's today").intent, "date")
        self.assertEqual(parse("system info").intent, "sysinfo")

    def test_help_exit_empty_ai(self):
        self.assertEqual(parse("help").intent, "help")
        self.assertEqual(parse("exit").intent, "exit")
        self.assertEqual(parse("").intent, "empty")
        p = parse("what is the capital of Japan?")
        self.assertEqual(p.intent, "ai")

    def test_arabic_aliases_still_work(self):
        self.assertEqual(parse("افتح الحاسبة").intent, "open")
        self.assertEqual(parse("الساعة كام").intent, "time")


if __name__ == "__main__":
    unittest.main()
