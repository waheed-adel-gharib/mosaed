import tempfile
import unittest
from pathlib import Path

from mosaed import fileops


class TestFileOps(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for name in ["photo1.jpg", "report.pdf", "song.mp3", "video.mp4",
                     "notes.txt", "setup.exe"]:
            (self.root / name).write_text("x", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_search_finds_files(self):
        found = fileops.search_files(self.root, "report")
        self.assertEqual(len(found), 1)
        self.assertTrue(found[0].endswith("report.pdf"))

    def test_search_skips_hidden_dirs(self):
        hidden = self.root / ".secret"
        hidden.mkdir()
        (hidden / "report2.pdf").write_text("x", encoding="utf-8")
        found = fileops.search_files(self.root, "report")
        self.assertEqual(len(found), 1)

    def test_organize_dry_run_moves_nothing(self):
        moves, _ = fileops.organize_folder(self.root, dry_run=True)
        self.assertEqual(len(moves), 6)
        self.assertTrue((self.root / "report.pdf").exists())
        self.assertFalse((self.root / "documents").exists())

    def test_organize_moves_and_handles_collisions(self):
        (self.root / "documents").mkdir()
        (self.root / "documents" / "report.pdf").write_text("old", encoding="utf-8")
        moves, _ = fileops.organize_folder(self.root)
        self.assertEqual(len(moves), 6)
        self.assertTrue((self.root / "images" / "photo1.jpg").exists())
        self.assertTrue((self.root / "documents" / "report (1).pdf").exists())
        self.assertEqual((self.root / "documents" / "report.pdf").read_text(), "old")

    def test_resolve_known_folder(self):
        (self.root / "Downloads").mkdir()
        resolved = fileops.resolve_folder("downloads", home=self.root)
        self.assertEqual(resolved, self.root / "Downloads")


if __name__ == "__main__":
    unittest.main()
