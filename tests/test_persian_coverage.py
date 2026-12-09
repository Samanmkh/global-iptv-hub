import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from web_directory import matches
from compare_reference import compare
from scheduling import plan

class PersianCoverageTests(unittest.TestCase):
    def test_directory(self):
        self.assertEqual(matches('<a href="/x"><img alt="GEM TV HD"></a><a href="/y">Other</a>',["gem tv","gem tv plus"]),["gem tv"])
    def test_alias(self):
        ref={"iran_rows":[{"row":1,"kind":"stream_label","label":"IRIB TV1"}]}
        inv=[{"channel_id":"example.ir","name":"First","alt_names":["IRIB TV 1"],"country":"IR"}]
        self.assertEqual(compare(ref,inv,set())[0]["state"],"matched")
    def test_foreign_name(self):
        ref={"iran_rows":[{"row":1,"kind":"stream_label","label":"GEM TV"}]}
        inv=[{"channel_id":"example.in","name":"GEM TV","country":"IN","languages":["hin"]}]
        self.assertEqual(compare(ref,inv,set())[0]["state"],"missing")
    def test_persian_priority(self):
        rows=[dict(id="a",priority="P1",url="https://a.example.org/live.m3u8"),dict(id="z",priority="P0",url="https://b.example.org/live.m3u8")]
        self.assertEqual(plan(rows,{},1)[0][0]["id"],"z")
