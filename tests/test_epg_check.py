import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from epg_check import inspect_guide,timestamp

NOW=datetime(2026,12,9,12,tzinfo=timezone.utc)
class EpgTests(unittest.TestCase):
    def test_fresh_and_expired(self):
        xml='<tv><channel id="A"/><channel id="B"/><programme channel="A" start="20261209110000 +0000" stop="20261209130000 +0000"/><programme channel="B" start="20261208110000 +0000" stop="20261208130000 +0000"/></tv>'
        r=inspect_guide(xml,NOW)
        self.assertEqual(r["fresh_ids"],["A"])
        self.assertEqual(r["valid_programmes"],2)
    def test_duplicate_and_invalid(self):
        xml='<tv><channel id="A"/><channel id="A"/><programme channel="X" start="bad" stop="bad"/></tv>'
        r=inspect_guide(xml,NOW)
        self.assertEqual(r["duplicate_ids"],1)
        self.assertEqual(r["channel_ids"],[])
        self.assertEqual(r["invalid_programmes"],1)
    def test_unsafe_xml(self):
        with self.assertRaises(ValueError):
            inspect_guide('<!DOCTYPE tv><tv/>',NOW)
    def test_timezone_required(self):
        self.assertIsNone(timestamp("20261209120000"))
        self.assertIsNotNone(timestamp("20261209120000 +0300"))
