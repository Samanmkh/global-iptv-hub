import gzip
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/health_history_archive.py"


class HealthHistoryArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "scripts").mkdir()
        (self.root / "data").mkdir()
        self.script = self.root / "scripts/health_history_archive.py"
        self.script.write_text(SCRIPT.read_text())
        self.database = self.root / "data/health.sqlite"
        self.archive = self.root / "data/health.sqlite.gz"
        with sqlite3.connect(self.database) as db:
            db.execute("CREATE TABLE checks(id INTEGER PRIMARY KEY, result TEXT)")
            db.executemany("INSERT INTO checks(result) VALUES(?)", [(f"history-{i}" * 20,) for i in range(100)])

    def run_command(self, command):
        return subprocess.run([sys.executable, str(self.script), command], cwd=self.root,
                              text=True, capture_output=True)

    def test_pack_and_restore_preserve_all_history(self):
        packed = self.run_command("pack")
        self.assertEqual(packed.returncode, 0, packed.stderr)
        self.assertFalse(self.database.exists())
        self.assertTrue(self.archive.exists())
        with gzip.open(self.archive, "rb") as f:
            self.assertTrue(f.read(16).startswith(b"SQLite format 3"))
        restored = self.run_command("restore")
        self.assertEqual(restored.returncode, 0, restored.stderr)
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM checks").fetchone()[0], 100)

    def test_restore_rejects_corrupt_archive_without_creating_database(self):
        self.database.unlink()
        self.archive.write_bytes(b"not gzip")
        result = self.run_command("restore")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.database.exists())

    def test_pack_refuses_to_drop_database_when_archive_exceeds_limit(self):
        source = self.script.read_text().replace("MAX_ARCHIVE_BYTES = 90 * 1024 * 1024", "MAX_ARCHIVE_BYTES = 1")
        self.script.write_text(source)
        result = self.run_command("pack")
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(self.database.exists())


if __name__ == "__main__":
    unittest.main()
