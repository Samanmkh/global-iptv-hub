import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from experimental_playlist import browsing_group

class BrowsingGroupsTests(unittest.TestCase):
    def test_national(self):
        self.assertEqual(browsing_group({"channel_id":"IRIB3.ir","country":"IR"},"P0"),"IR - National")
    def test_persiana(self):
        self.assertEqual(browsing_group({"network":"Persiana","country":"FR"},"P0"),"IR - Persiana Group")
    def test_foreign_gem(self):
        self.assertEqual(browsing_group({"network":"GEM","country":"AU","categories":["general"]},"P2"),"AU - General")
    def test_regional(self):
        self.assertEqual(browsing_group({"country":"IR","categories":["local"]},"P0"),"IR - Regional")
    def test_missing(self):
        self.assertEqual(browsing_group(None,"P0"),"Test - Persian")

    def test_football_english(self):
        self.assertEqual(browsing_group({"country":"US","football_candidate":True,"languages":["eng"]},"P1"),"Football - English")
    def test_football_international(self):
        self.assertEqual(browsing_group({"country":"BR","categories":["football"]},"P1"),"Football - International")
