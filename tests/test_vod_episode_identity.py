import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from episode_identity import episode_hint
from vod_review_queue import SERIES_EXCLUDE

class EpisodeIdentityTests(unittest.TestCase):
    def test_explicit_patterns(self):
        for value in ("Show S02E12","Show 2x12","Show Season 2 Episode 12"):
            self.assertEqual(episode_hint(value),{"season":2,"episode":12})
    def test_no_guess_or_conflict(self):
        self.assertIsNone(episode_hint("Episode 12"))
        self.assertIsNone(episode_hint("S01E02","S01E03"))
        self.assertIsNone(episode_hint("S00E01"))
    def test_ad_filter(self):
        self.assertTrue(SERIES_EXCLUDE.search("1963 TV commercial ad"))
        self.assertTrue(SERIES_EXCLUDE.search("1952 Roller Derby"))
        self.assertFalse(SERIES_EXCLUDE.search("Show S01E02"))
