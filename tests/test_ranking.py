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
if __name__=="__main__":
    unittest.main()
