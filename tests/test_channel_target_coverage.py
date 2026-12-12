import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from channel_target_coverage import coverage

class TargetCoverageTests(unittest.TestCase):
    def test_alias_and_recheck(self):
        config={"groups":[{"priority":"P0","names":["IRIB TV1","OXIR"]}]}
        playlist='#EXTM3U\n#EXTINF:-1 group-title="Test - Recheck",IRIB 1 [abcdef12]\nhttps://example.invalid/a\n'
        result=coverage(config,playlist)
        self.assertEqual(result["matched_targets"],1)
        self.assertEqual(result["targets"][0]["recheck_entries"],1)
        self.assertEqual(result["targets"][1]["entries"],0)
        self.assertNotIn("example.invalid",str(result))
    def test_no_substring_match(self):
        config={"groups":[{"priority":"P0","names":["4U"]}]}
        playlist='#EXTINF:-1 group-title="Other, group",OnTV4U [abcdef12]\n'
        self.assertEqual(coverage(config,playlist)["matched_targets"],0)
