import sys
import unittest
import hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from stability import evaluate,choose,playback_metrics,diagnostic_args,diagnostic_class,IRAN_METHOD,receive_diagnostic,paired_class,check,PAIR_HASHES
from unittest.mock import patch
import subprocess
import datetime as dt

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

    def test_unpaced_diagnostic_command(self):
        args=diagnostic_args("https://example.org/live.m3u8")
        self.assertNotIn("-re",args)
        self.assertEqual(args[args.index("-c")+1],"copy")
        self.assertEqual(args[args.index("-t")+1],"60")
    def test_diagnostic_classification(self):
        receive=dict(success=True,media_wall_ratio=1.1)
        self.assertEqual(diagnostic_class(receive,dict(success=False)),"receive_ok_playback_failed")
        self.assertEqual(diagnostic_class(receive,dict(success=False,freeze_events=1)),"freeze_detected")
        self.assertEqual(diagnostic_class(dict(success=False),dict(success=False)),"receive_incomplete")
        self.assertEqual(diagnostic_class(dict(success=True,media_wall_ratio=.8),dict(success=False)),"receive_below_realtime")
        self.assertEqual(diagnostic_class(receive,dict(success=True)),"playback_passed")
    def test_receive_timeout_preserves_partial_progress(self):
        with patch("stability.subprocess.run",side_effect=subprocess.TimeoutExpired("ffmpeg",90,output=b"out_time_us=42000000\n")):
            result=receive_diagnostic("https://example.org/live.m3u8")
        self.assertTrue(result["timeout"])
        self.assertFalse(result["success"])
        self.assertEqual(result["media_seconds"],42)
    def test_old_iran_method_eligible_for_dual_recheck(self):
        row=dict(url="https://example.org/live.m3u8",channel_id="Example.ir")
        h=hashlib.sha256(row["url"].encode()).hexdigest()
        old=dict(method="realtime_v2",duration=300,checked_at=dt.datetime.now(dt.timezone.utc).isoformat())
        self.assertEqual(len(choose([row],{h},{h:old},[])),1)
        old["method"]=IRAN_METHOD
        self.assertEqual(choose([row],{h},{h:old},[]),[])

    def test_paired_classification(self):
        self.assertEqual(paired_class(dict(success=False),dict(success=True,media_wall_ratio=1.0)),"unpaced_only_realtime_rate")
        self.assertEqual(paired_class(dict(success=False),dict(success=True,media_wall_ratio=.8)),"unpaced_only_slow")
        self.assertEqual(paired_class(dict(success=True),dict(success=True)),"both_passed")
        self.assertEqual(paired_class(dict(success=False),dict(success=False)),"both_failed")
    def test_paired_same_url_and_no_automatic_promotion(self):
        url="https://example.org/live.m3u8"
        with patch("stability.receive_diagnostic",return_value=dict(success=True)), patch("stability.decode_check",side_effect=[dict(success=False),dict(success=True,media_wall_ratio=1.0)]) as decode:
            result=check(url,300)
        self.assertEqual([c.args for c in decode.call_args_list],[(url,300,True),(url,300,False)])
        self.assertFalse(result["success"])
        self.assertEqual(result["diagnostic"],"unpaced_only_realtime_rate")
    def test_pair_cohort_priority(self):
        url="https://example.org/live.m3u8"
        row=dict(url=url,channel_id="Example.ir")
        other=dict(url="https://other.example.org/live.m3u8",channel_id="Other.ir")
        h=hashlib.sha256(url.encode()).hexdigest()
        h2=hashlib.sha256(other["url"].encode()).hexdigest()
        with patch("stability.PAIR_HASHES",{h}):
            self.assertEqual(choose([other,row],{h,h2},{h:dict(method="realtime_v3_dual",checked_at=dt.datetime.now(dt.timezone.utc).isoformat())},[],1)[0][1],h)

    def test_qualified_unpaced_recovery(self):
        with patch("stability.receive_diagnostic",return_value=dict(success=True)), patch("stability.decode_check",side_effect=[dict(success=False),dict(success=True,media_wall_ratio=1.0,realtime_ok=True,freeze_review=False)]):
            result=check("https://example.org/live.m3u8",300)
        self.assertTrue(result["success"])
        self.assertTrue(result["accepted_unpaced"])

    def test_slow_paced_rejected(self):
        with patch("stability.receive_diagnostic",return_value=dict(success=True)), patch("stability.decode_check",side_effect=[dict(success=True,media_wall_ratio=.77),dict(success=False)]):
            result=check("https://example.org/live.m3u8",300)
        self.assertFalse(result["success"])
        self.assertTrue(result["paced_success"])

    def test_ordinary_freeze_rejected(self):
        with patch("stability.decode_check",return_value=dict(success=True,media_wall_ratio=1.0,freeze_review=True)):
            self.assertFalse(check("https://example.org/live.m3u8")["success"])

    def test_accepted_unpaced_metrics_match_success(self):
        paced=dict(success=False,media_seconds=230,timeout=True,media_wall_ratio=.59)
        unpaced=dict(success=True,media_seconds=300,timeout=False,media_wall_ratio=1.0,realtime_ok=True)
        with patch("stability.receive_diagnostic",return_value=dict(success=True)), patch("stability.decode_check",side_effect=[paced,unpaced]):
            result=check("https://example.org/live.m3u8",300)
        self.assertTrue(result["success"])
        self.assertFalse(result["timeout"])
        self.assertEqual(result["media_seconds"],300)
        self.assertTrue(result["paced"]["timeout"])
        self.assertEqual(result["paced"]["media_seconds"],230)
