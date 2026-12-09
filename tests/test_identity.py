import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from identity import alias_index, resolve, enrich
class IdentityTests(unittest.TestCase):
    def test_unique_alias(self):
        c={"X.uk":{"name":"Example TV","alt_names":["Example"]}}
        f={("X.uk","Main"):{}}
        self.assertEqual(resolve({"title":"Example (HD)"},c,f,alias_index(c,f)),("X.uk","Main","exact_alias"))
    def test_multiple_feeds(self):
        c={"X.uk":{"name":"Example"}}
        f={("X.uk","A"):{},("X.uk","B"):{}}
        self.assertEqual(resolve({"title":"Example"},c,f,alias_index(c,f))[2],"unresolved")
    def test_collision(self):
        c={"X.uk":{"name":"Example"},"X.us":{"name":"Example"}}
        self.assertEqual(resolve({"title":"Example"},c,{},alias_index(c,{}))[2],"unresolved")
    def test_priority(self):
        r=enrich({"title":"FIFA Football","language":"English"},{},{})
        self.assertEqual(r["priority"],"P1")
        self.assertTrue(r["football_candidate"])
        self.assertFalse(r["language_verified"])
    def test_network(self):
        self.assertEqual(enrich({"title":"Persiana Docs"},{},{})["network"],"Persiana")
if __name__=="__main__":
    unittest.main()
