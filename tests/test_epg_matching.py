import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from epg_matching import propose

class EpgMatchingTests(unittest.TestCase):
    def setUp(self):
        self.inv=[dict(channel_id="Example.es",feed_id="Main",name="Example TV")]
        self.key=("Example.es","Main")
    def test_exact(self):
        m=propose({"Example.es":["Example TV"]},{"Example.es"},self.inv,{})
        self.assertEqual(m[0]["method"],"exact_id")
        self.assertTrue(m[0]["fresh"])
        self.assertFalse(m[0]["approved"])
    def test_corroborated(self):
        m=propose({"guide1":["Example TV"]},{"guide1"},self.inv,{"guide1":{self.key}})
        self.assertEqual(m[0]["method"],"source_id_and_exact_name")
    def test_name_only_rejected(self):
        self.assertEqual(propose({"guide1":["Example TV"]},{"guide1"},self.inv,{}),[])
    def test_ambiguous_feed_rejected(self):
        inv=self.inv+[dict(channel_id="Example.es",feed_id="West",name="Example TV")]
        self.assertEqual(propose({"Example.es":["Example TV"]},{"Example.es"},inv,{}),[])
    def test_conflicting_evidence_rejected(self):
        self.assertEqual(propose({"guide1":["Other TV"]},{"guide1"},self.inv,{"guide1":{self.key}}),[])
