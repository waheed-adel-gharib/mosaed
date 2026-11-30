import tempfile
import unittest
from pathlib import Path

from mosaed import fileops


class TestFileOps(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for name in ["صورة1.jpg", "تقرير.pdf", "اغنية.mp3", "فيديو.mp4",
                     "ملف.txt", "برنامج.exe"]:
            (self.root / name).write_text("x", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_search_finds_arabic_names(self):
        found = fileops.search_files(self.root, "تقرير")
        self.assertEqual(len(found), 1)
        self.assertTrue(found[0].endswith("تقرير.pdf"))

    def test_search_skips_hidden_dirs(self):
        hidden = self.root / ".secret"
        hidden.mkdir()
        (hidden / "تقرير2.pdf").write_text("x", encoding="utf-8")
        found = fileops.search_files(self.root, "تقرير")
        self.assertEqual(len(found), 1)

    def test_organize_dry_run_moves_nothing(self):
        moves, _ = fileops.organize_folder(self.root, dry_run=True)
        self.assertEqual(len(moves), 6)
        self.assertTrue((self.root / "تقرير.pdf").exists())
        self.assertFalse((self.root / "مستندات").exists())

    def test_organize_moves_and_handles_collisions(self):
        (self.root / "مستندات").mkdir()
        (self.root / "مستندات" / "تقرير.pdf").write_text("قديم", encoding="utf-8")
        moves, _ = fileops.organize_folder(self.root)
        self.assertEqual(len(moves), 6)
        self.assertTrue((self.root / "صور" / "صورة1.jpg").exists())
        self.assertTrue((self.root / "مستندات" / "تقرير (1).pdf").exists())
        self.assertEqual((self.root / "مستندات" / "تقرير.pdf").read_text(), "قديم")

    def test_resolve_known_folder(self):
        (self.root / "Downloads").mkdir()
        resolved = fileops.resolve_folder("التحميلات", home=self.root)
        self.assertEqual(resolved, self.root / "Downloads")


if __name__ == "__main__":
    unittest.main()
