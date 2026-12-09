import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from identity import sports_network,probe_priority
from sports_coverage import coverage

class SportsCoverageTests(unittest.TestCase):
    def test_aliases(self):
        for name,brand in [("Sky Sport Calcio","Sky Sports"),("beIN Sport 1 EN","beIN SPORTS"),("Super Sport 2","SuperSport"),("Astro SuperSport 1","Astro Sports")]:
            self.assertEqual(sports_network(name),brand)
    def test_priorities(self):
        self.assertEqual(probe_priority(dict(name="Sky Sport 1",languages=["eng"])),"P1")
        self.assertEqual(probe_priority(dict(name="Sky Sport 1",languages=["fas"])),"P0")
        self.assertEqual(probe_priority(dict(name="BBC News",languages=["eng"])),"P2")
    def test_region_and_hash_counts(self):
        rows=[dict(name="SuperSport 1",country="AL",streams={"a":[],"b":[]}),dict(name="SuperSport 2",country="ZA",streams={"c":[]})]
        ref={"families":[{"name":"SuperSport Albania"},{"name":"SuperSport"}]}
        result=coverage(rows,ref,{"a","c"})
        self.assertEqual([r["candidate_hashes"] for r in result],[2,1])
        self.assertEqual([r["historical_short_successes"] for r in result],[1,1])
