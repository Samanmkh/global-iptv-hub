import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from sports_coverage import football_readiness

class FootballReadinessTests(unittest.TestCase):
    def test_dedup_and_intersection(self):
        rows=[dict(channel_id="a",football_candidate=True,languages=["eng"],streams={"x":[], "y":[]}),
              dict(channel_id="a",categories=["football"],languages=["eng"],streams={"x":[]}),
              dict(channel_id="b",categories=["sports"],languages=["eng"],streams={"z":[]})]
        out=football_readiness(rows,{"x","z"},{"x","y"})
        self.assertEqual(out["english_metadata"],dict(identities=1,candidate_hashes=2,latest_short_success=1,latest_short_and_stable_success=1,verified_live_matches=0,verified_commentary=0))
    def test_unknown_language_not_english(self):
        out=football_readiness([dict(channel_id="b",football_candidate=True,streams={"x":[]})],{"x"},{"x"})
        self.assertEqual(out["other_or_unknown"]["latest_short_and_stable_success"],1)
        self.assertEqual(out["english_metadata"]["candidate_hashes"],0)
