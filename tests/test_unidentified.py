import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from discovery_queue import select
from scheduling import plan

class UnidentifiedTests(unittest.TestCase):
    def test_unknown(self):
        row={"url":"https://example.org/live.m3u8"}
        result=select([(row,{"priority":"P3"})],[],[],automatic=True)
        self.assertEqual(len(result),1)
        self.assertIsNone(result[0]["channel_id"])
        self.assertEqual(result[0]["identity_status"],"unidentified")
        self.assertEqual(result[0]["status"],"test_only")
    def test_resolved_preferred(self):
        row={"url":"https://example.org/live.m3u8"}
        result=select([(row,{}),(row,{"channel_id":"Example.us"})],[],[],automatic=True)
        self.assertEqual(result[0]["channel_id"],"Example.us")
    def test_secret_rejected(self):
        self.assertEqual(select([({"url":"https://example.org/live.m3u8?token=x"}, {})],[],[],automatic=True),[])
    def test_reserve(self):
        rows=[dict(id=str(i),priority="P0",url=f"https://host{i}.example.org/live.m3u8") for i in range(100)]
        rows += [dict(id=f"unknown{i}",priority="P3",identity_status="unidentified",url=f"https://unknown{i}.example.org/live.m3u8") for i in range(20)]
        selected,_=plan(rows,{},100)
        self.assertGreaterEqual(sum(r.get("identity_status")=="unidentified" for r in selected),10)
