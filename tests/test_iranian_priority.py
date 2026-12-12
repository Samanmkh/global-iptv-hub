import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from identity import probe_priority,enrich

class IranianPriorityTests(unittest.TestCase):
    def test_iranian_missing_language(self):
        self.assertEqual(probe_priority({"country":"IR","languages":[]}),"P0")
        self.assertEqual(enrich({},{"country":"IR","name":"Example"}, {})["priority"],"P0")
    def test_other_country_without_language(self):
        self.assertEqual(probe_priority({"country":"TR","languages":[]}),"P3")
    def test_persian_abroad(self):
        self.assertEqual(probe_priority({"country":"TR","languages":["fas"]}),"P0")
