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
        source = SCRIPT.read_text().replace("PART_BYTES = 80 * 1024 * 1024", "PART_BYTES = 64")
        self.script.write_text(source)
        self.database = self.root / "data/health.sqlite"
        with sqlite3.connect(self.database) as db:
            db.execute("CREATE TABLE checks(id INTEGER PRIMARY KEY, result TEXT)")
            db.executemany("INSERT INTO checks(result) VALUES(?)", [(f"history-{i}" * 20,) for i in range(100)])

    def run_command(self, command):
        return subprocess.run([sys.executable, str(self.script), command], cwd=self.root,
                              text=True, capture_output=True)

    def test_pack_splits_and_restore_preserves_all_history(self):
        packed = self.run_command("pack")
        self.assertEqual(packed.returncode, 0, packed.stderr)
        self.assertFalse(self.database.exists())
        parts = sorted((self.root / "data").glob("health.sqlite.gz.part[0-9][0-9][0-9]"))
        self.assertGreater(len(parts), 1)
        self.assertTrue(all(part.stat().st_size <= 64 for part in parts))
        with gzip.open(parts[0], "rb") as f:
            self.assertTrue(f.read(2) == b"\x1f\x8b" or parts[0].read_bytes()[:2] == b"\x1f\x8b")
        restored = self.run_command("restore")
        self.assertEqual(restored.returncode, 0, restored.stderr)
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM checks").fetchone()[0], 100)

    def test_restore_rejects_corrupt_archive_without_creating_database(self):
        (self.root / "data/health.sqlite.gz.part000").write_bytes(b"not gzip")
        self.database.unlink()
        result = self.run_command("restore")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.database.exists())

    def test_restore_supports_legacy_single_file_archive(self):
        legacy = self.root / "data/health.sqlite.gz"
        with self.database.open("rb") as source, gzip.open(legacy, "wb") as target:
            target.write(source.read())
        self.database.unlink()
        result = self.run_command("restore")
        self.assertEqual(result.returncode, 0, result.stderr)
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM checks").fetchone()[0], 100)


if __name__ == "__main__":
    unittest.main()
