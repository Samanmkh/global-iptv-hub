import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from experimental_playlist import browsing_group

class BrowsingGroupsTests(unittest.TestCase):
    def test_national(self):
        self.assertEqual(browsing_group({"channel_id":"IRIB3.ir","country":"IR"},"P0"),"Iran - IRIB")
    def test_persiana(self):
        self.assertEqual(browsing_group({"network":"Persiana","country":"FR"},"P0"),"Persian - Persiana")
    def test_foreign_gem(self):
        self.assertEqual(browsing_group({"network":"GEM","country":"AU","categories":["general"]},"P2"),"Australia - General")
    def test_regional(self):
        self.assertEqual(browsing_group({"country":"IR","categories":["local"]},"P0"),"Persian - Unclassified")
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

    def test_irib_roster_and_unaffiliated_channels(self):
        from group_channels import groups

        for name, country in (("Abadan TV", "IR"), ("Press TV French", "FR"),
                              ("Al-Kawthar TV", "IR"), ("Telewebion Sport 2", "IR"),
                              ("Noor TV", "IR"), ("شبکه مستند", "IR")):
            row = {"name": name, "country": country}
            with self.subTest(name=name):
                self.assertEqual(browsing_group(row, "P0"), "Iran - IRIB")
                self.assertEqual(groups(row), ["Iran - IRIB"])

        for name, country in (("Meta Film TV", "IR"), ("Iran International", "UK"),
                              ("Jaam-e Jam", "US"), ("Noor TV", "AF"),
                              ("Unknown IRIB", "IR")):
            row = {"name": name, "country": country, "network": "IRIB"}
            with self.subTest(name=name):
                self.assertNotEqual(browsing_group(row, "P0"), "Iran - IRIB")
                self.assertFalse(any("IRIB" in group for group in groups(row)))

    def test_irib_provincial_and_non_persian(self):
        self.assertEqual(browsing_group({"channel_id":"IRIBBaran.ir","country":"IR"},"P0"),"Iran - IRIB")
        self.assertEqual(browsing_group({"channel_id":"IRIBArabic.ir","country":"IR","languages":["ara"]},"P3"),"Iran - IRIB")
    def test_independent_brands(self):
        for name,group in [("GEM Series","GEM"),("AVA Family","AVA"),("Arax TV","ARAX"),("Persiana Sports 2","Persiana")]:
            self.assertEqual(browsing_group({"name":name,"country":"IR","languages":["fas"],"categories":["sports"]},"P0"),"Persian - "+group)
    def test_independent_news(self):
        self.assertEqual(browsing_group({"channel_id":"IranInternational.uk","country":"UK","languages":["fas"],"categories":["news"]},"P0"),"Persian - News")
    def test_independent_movie(self):
        self.assertEqual(browsing_group({"country":"IR","languages":["fas"],"categories":["series"]},"P0"),"Persian - Movies & Series")
