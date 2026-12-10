import sys
import unittest
import hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from stability import evaluate,choose,playback_metrics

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

    def test_realtime_regular(self):
        self.assertTrue(playback_metrics([(i,float(i)) for i in range(1,121)],120)["realtime_ok"])
    def test_realtime_stall(self):
        self.assertFalse(playback_metrics([(1,1),(2,2),(25,3),(120,120)],120)["realtime_ok"])
    def test_realtime_fast_download(self):
        self.assertFalse(playback_metrics([(1,1),(8,120)],8)["realtime_ok"])
    def test_realtime_no_progress(self):
        self.assertFalse(playback_metrics([],120)["realtime_ok"])

    def test_iran_reserved_and_host_cap(self):
        rows=[dict(url=f"https://same.example.org/{i}.m3u8",channel_id=f"IR{i}.ir") for i in range(8)]
        rows+=[dict(url="https://other.example.org/live.m3u8",channel_id="Other.ir")]
        rows+=[dict(url=f"https://host{i}.example.org/live.m3u8",channel_id=f"Other{i}.us") for i in range(12)]
        hashes={hashlib.sha256(r["url"].encode()).hexdigest() for r in rows}
        batch=choose(rows,hashes,{},[])
        self.assertEqual(len(batch),12)
        self.assertEqual(sum(r["channel_id"].endswith(".ir") for r,h in batch),4)
    def test_five_minute_completion(self):
        self.assertFalse(evaluate("out_time_us=120000000\nprogress=end\n",0,300)["success"])
        self.assertTrue(evaluate("out_time_us=300000000\nprogress=end\n",0,300)["success"])
