import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from group_channels import groups
class GroupTests(unittest.TestCase):
    def test_multigroup(self):
        g=groups({"country":"IR","languages":["fas"],"network":"Persiana","categories":["movies"]})
        self.assertIn("IR - Movies",g)
        self.assertIn("IR - Persiana Group",g)
        self.assertIn("FA - Movies",g)
    def test_football(self):
        g=groups({"country":"AU","languages":["eng"],"categories":["sports"],"football_candidate":True})
        self.assertIn("EN - Football",g)
        self.assertIn("WORLD - Football",g)
        self.assertEqual(len(g),len(set(g)))
    def test_unknown(self):
        self.assertEqual(groups({}),["UNKNOWN - Unclassified"])
if __name__=="__main__":
    unittest.main()
