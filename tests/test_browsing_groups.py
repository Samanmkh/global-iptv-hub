import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from experimental_playlist import browsing_group

class BrowsingGroupsTests(unittest.TestCase):
    def test_national(self):
        self.assertEqual(browsing_group({"channel_id":"IRIB3.ir","country":"IR"},"P0"),"Iran - National")
    def test_persiana(self):
        self.assertEqual(browsing_group({"network":"Persiana","country":"FR"},"P0"),"Iran - Persiana Group")
    def test_foreign_gem(self):
        self.assertEqual(browsing_group({"network":"GEM","country":"AU","categories":["general"]},"P2"),"Australia - General")
    def test_regional(self):
        self.assertEqual(browsing_group({"country":"IR","categories":["local"]},"P0"),"Iran - Regional")
    def test_missing(self):
        self.assertEqual(browsing_group(None,"P0"),"Test - Persian")

    def test_football_english(self):
        self.assertEqual(browsing_group({"country":"US","football_candidate":True,"languages":["eng"]},"P1"),"Football - English")
    def test_football_international(self):
        self.assertEqual(browsing_group({"country":"BR","categories":["football"]},"P1"),"Football - International")

    def test_full_country_names(self):
        for code,name in [("TT","Trinidad and Tobago"),("TH","Thailand"),("SY","Syria"),("GB","United Kingdom"),("UK","United Kingdom")]:
            self.assertEqual(browsing_group({"country":code,"categories":["sports"]},"P1"),name+" - Sports")
    def test_unknown_country(self):
        self.assertEqual(browsing_group({"country":"ZZ","categories":["general"]},"P3"),"Unknown Country (ZZ) - General")
