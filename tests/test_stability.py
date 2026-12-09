import sys
import unittest
import hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from stability import evaluate,choose

class StabilityTests(unittest.TestCase):
    def test_complete(self):
        self.assertTrue(evaluate("out_time_us=120000000\nprogress=end\n",0)["success"])
    def test_short(self):
        self.assertFalse(evaluate("out_time_us=8000000\nprogress=end\n",0)["success"])
    def test_exit_failure(self):
        self.assertFalse(evaluate("out_time_us=120000000\nprogress=end\n",1)["success"])
    def test_incomplete(self):
        self.assertFalse(evaluate("out_time_us=120000000\nprogress=continue\n",0)["success"])
    def test_tv_priority(self):
        rows=[dict(url=f"https://host{i}.example.org/live.m3u8",priority="P0") for i in range(5)]
        hashes=[hashlib.sha256(r["url"].encode()).hexdigest() for r in rows]
        obs=[dict(status="stalled",identity_exact=True,stream_hashes=[hashes[4]])]
        self.assertEqual(choose(rows,set(hashes),{},obs,1)[0][1],hashes[4])
    def test_host_limit(self):
        rows=[dict(url=f"https://example.org/{i}.m3u8") for i in range(10)]
        hashes={hashlib.sha256(r["url"].encode()).hexdigest() for r in rows}
        self.assertEqual(len(choose(rows,hashes,{},[])),3)
