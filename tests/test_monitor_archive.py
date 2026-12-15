import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from archive_monitoring import archive


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / "history.json"
        (self.root / "football-status.json").write_text("{}")
        self.save("iptv-execution", [{"key": "probe:1"}])
        self.save("football", [{"key": "fixture:1", "channel": "A"}])
        archive(self.path, self.root, 1, 1)

    def save(self, name, rows):
        report = dict(version=1, monitor=name, as_of="2026-12-15T20:00:00Z", findings=rows)
        if name == "iptv-execution":
            report["alerts"] = [{"key": "late"}]
        (self.root / (name + ".json")).write_text(json.dumps(report))

    def test_replay(self):
        before = self.path.read_bytes()
        archive(self.path, self.root, 1, 1)
        self.assertEqual(before, self.path.read_bytes())

    def test_empty_preserves_prior_and_deduplicates(self):
        self.save("football", [])
        archive(self.path, self.root, 2, 1)
        history = json.loads(self.path.read_text())
        self.assertEqual(len(history["runs"]), 2)
        self.assertTrue(history["records"]["football.findings"]["fixture:1"])
        self.assertEqual(len(history["records"]["iptv-execution.alerts"]["late"]), 1)

    def test_revision(self):
        self.save("football", [{"key": "fixture:1", "channel": "B"}])
        archive(self.path, self.root, 1, 2)
        history = json.loads(self.path.read_text())
        self.assertEqual(len(history["records"]["football.findings"]["fixture:1"]), 2)
        self.assertEqual(history["runs"]["1:1"]["football"]["findings"]["fixture:1"], 0)
        self.assertEqual(history["runs"]["1:2"]["football"]["findings"]["fixture:1"], 1)

    def test_bad_input_preserves_file(self):
        before = self.path.read_bytes()
        self.save("football", [{"key": ""}])
        with self.assertRaises(ValueError):
            archive(self.path, self.root, 2, 1)
        self.assertEqual(before, self.path.read_bytes())
