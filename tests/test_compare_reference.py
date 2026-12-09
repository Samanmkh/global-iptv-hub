import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from compare_reference import compare,label_key

class ReferenceTests(unittest.TestCase):
    def test_quality_suffix(self):
        self.assertEqual(label_key("IRAN INTERNATIONAL HD*"),label_key("Iran International"))
        self.assertNotEqual(label_key("GEM TV PLUS HD"),label_key("GEM TV"))
    def test_coverage(self):
        ref={"iran_rows":[{"row":1,"label":"Example HD","kind":"stream_label"},{"row":2,"label":"# GROUP","kind":"separator"},{"row":3,"label":"Missing","kind":"stream_label"},{"row":4,"label":"Example","kind":"stream_label","uncertain":True}]}
        inv=[{"channel_id":"Example.ir","name":"Example","streams":{"hash":[]}}]
        rows=compare(ref,inv,{"hash"})
        self.assertEqual([r["state"] for r in rows],["matched","missing","uncertain"])
        self.assertEqual(rows[0]["ever_successful_streams"],1)
        self.assertFalse(rows[0]["quality_verified"])
    def test_ambiguity(self):
        ref={"iran_rows":[{"row":1,"label":"Example","kind":"stream_label"}]}
        inv=[{"channel_id":c,"name":"Example","streams":{}} for c in ("Example.ir","Example.us")]
        self.assertEqual(compare(ref,inv,set())[0]["state"],"ambiguous")
