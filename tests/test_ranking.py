import sys
import unittest
from pathlib import Path
from datetime import datetime, timedelta, timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from ranking import rank

NOW=datetime(2026,12,9,12,tzinfo=timezone.utc)
def check(hours=0,success=True,height=1080):
    return {"checked_at":(NOW-timedelta(hours=hours)).isoformat(),"success":success,"result":{"height":height,"video":True,"audio":True,"metadata_ms":1000}}

class RankingTests(unittest.TestCase):
    def test_untested(self):
        self.assertIsNone(rank([],NOW)["score"])
    def test_single_success(self):
        self.assertEqual(rank([check()],NOW)["state"],"provisional")
    def test_same_bucket(self):
        self.assertEqual(rank([check(),check(0.1),check(0.2)],NOW)["observations"],2)
    def test_independent_successes(self):
        self.assertEqual(rank([check(h) for h in (0,6,12,18,24)],NOW)["state"],"healthy_candidate")
    def test_failure_requires_retry(self):
        self.assertEqual(rank([check(success=False),check(6)],NOW)["state"],"retry_required")
    def test_stale(self):
        self.assertEqual(rank([check(60)],NOW)["state"],"stale")
    def test_unknown_tv(self):
        self.assertEqual(rank([check()],NOW)["tv_compatibility"],"untested")
    def test_future_observation_ignored(self):
        self.assertEqual(rank([check(-1)],NOW)["state"],"untested")
        self.assertTrue(rank([check(-1,False),check()],NOW)["latest_success"])

    def test_quality_preview_unknown_is_not_measured(self):
        from ranking import quality_preview
        result=quality_preview(rank([check()],NOW))
        self.assertEqual(result["evidence_weight"],40)
        self.assertIn("startup",result["missing"])
        self.assertIn("fps",result["missing"])
        self.assertFalse(result["publication_approved"])

    def test_quality_preview_sustained_beats_resolution(self):
        from ranking import quality_preview
        base=rank([check()],NOW)
        stable=quality_preview(dict(base,height=720),stability=True)
        unstable=quality_preview(dict(base,height=2160),stability=False)
        self.assertGreater(stable["score"],unstable["score"])

    def test_decoded_frame_rate(self):
        from ranking import decoded_frame_rate
        rows=["#tb 0: 1/25","#tb 1: 1/48000"]
        rows += [f"0, {i}, {i}, 1, 100, abc" for i in range(100)]
        rows += ["1, 0, 0, 1024, 100, def",rows[-1]]
        self.assertEqual(decoded_frame_rate("\n".join(rows)),25)
        self.assertIsNone(decoded_frame_rate("\n".join(rows[:10])))
        self.assertIsNone(decoded_frame_rate(""))

    def test_startup_measurement_freshness(self):
        row=check()
        row["result"]["startup_ms"]=1200
        result=rank([row],NOW)
        self.assertEqual(result["startup_ms"],1200)
        self.assertEqual(result["startup_latency"],"runner_first_av")
        row["checked_at"]=(NOW-timedelta(hours=49)).isoformat()
        self.assertIsNone(rank([row],NOW)["startup_ms"])

    def test_runner_first_av_synthetic_process(self):
        from probe_streams import run_framehash
        import sys
        command=[sys.executable,"-c","print('0, 0, 0, 1, 100, abc',flush=True); print('1, 0, 0, 1, 100, def',flush=True)"]
        result,startup=run_framehash(command,5)
        self.assertEqual(result.returncode,0)
        self.assertIsNotNone(startup)
        self.assertGreaterEqual(startup,0)
        result,startup=run_framehash([sys.executable,"-c","print('0, 0, 0, 1, 100, abc')"],5)
        self.assertIsNone(startup)

if __name__=="__main__":
    unittest.main()
