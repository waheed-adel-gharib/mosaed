import unittest

from mosaed.commands import normalize, parse


class TestNormalize(unittest.TestCase):
    def test_unifies_alef_and_taa(self):
        self.assertEqual(normalize("ألحاسبة"), normalize("الحاسبه"))

    def test_strips_diacritics(self):
        self.assertEqual(normalize("شَغِّل"), "شغل")


class TestParse(unittest.TestCase):
    def test_open(self):
        self.assertEqual(parse("افتح الحاسبة").intent, "open")
        self.assertEqual(parse("شغّل الترمينال").intent, "open")

    def test_search(self):
        p = parse("دور على ملف التقرير")
        self.assertEqual(p.intent, "search")
        self.assertIn("التقرير", p.arg)

    def test_organize_and_dry_run(self):
        self.assertEqual(parse("رتب فولدر التحميلات").intent, "organize")
        self.assertTrue(parse("رتب فولدر التحميلات عرض بس").dry_run)
        self.assertFalse(parse("رتب فولدر التحميلات").dry_run)

    def test_notes_and_reminders(self):
        self.assertEqual(parse("سجل ملاحظة اكلم احمد").intent, "note_add")
        self.assertEqual(parse("اعرض ملاحظاتي").intent, "note_list")
        self.assertEqual(parse("امسح الملاحظات").intent, "note_clear")
        self.assertEqual(parse("فكرني بمعاد الدكتور").intent, "remind")
        self.assertEqual(parse("اعرض التذكيرات").intent, "reminders")

    def test_time_date_sysinfo(self):
        self.assertEqual(parse("الساعة كام").intent, "time")
        self.assertEqual(parse("النهارده ايه").intent, "date")
        self.assertEqual(parse("معلومات الجهاز").intent, "sysinfo")

    def test_help_exit_empty_ai(self):
        self.assertEqual(parse("الاوامر").intent, "help")
        self.assertEqual(parse("خروج").intent, "exit")
        self.assertEqual(parse("").intent, "empty")
        p = parse("ايه عاصمة اليابان؟")
        self.assertEqual(p.intent, "ai")
        self.assertIn("اليابان", p.arg)


if __name__ == "__main__":
    unittest.main()
