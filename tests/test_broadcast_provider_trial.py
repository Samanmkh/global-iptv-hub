import datetime as dt
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from broadcast_provider_trial import fixture_comparison

class ComparisonTests(unittest.TestCase):
    def test_exact_match_and_rejections(self):
        now=dt.datetime(2026,12,12,19,tzinfo=dt.timezone.utc)
        m=dict(id="1",competition="Premier League",home="Manchester City FC",away="Chelsea FC",kickoff_utc="2026-12-12T17:30:00Z",status="TIMED")
        row=dict(competition="Premier League",home="Manchester City",away="Chelsea",kickoff="2026-12-12T17:30:00Z",status="TIMED",tv={"GB":"Example","US":""})
        cache=dict(checked_at=now.isoformat(),matches=[m])
        data=dict(generated=now.isoformat(),matches=[row])
        result=fixture_comparison(data,cache,now)
        self.assertEqual(result["matched"],1)
        self.assertEqual(result["matched_with_tv"],1)
        self.assertEqual(result["matches"][0]["country_listing_count"],1)
        self.assertFalse(result["matches"][0]["playback_verified"])
        self.assertEqual(fixture_comparison(dict(data,matches=[row,row]),cache,now)["ambiguous_external"],2)
        self.assertEqual(fixture_comparison(dict(data,matches=[dict(row,kickoff="2026-12-12T18:30:00Z")]),cache,now)["matched"],0)
        self.assertEqual(fixture_comparison(dict(data,generated="2026-12-10T19:00:00Z"),cache,now)["status"],"provider_timestamp_missing_or_stale")
        self.assertEqual(fixture_comparison(data,{},now)["status"],"fixture_cache_missing_or_stale")
        self.assertEqual(fixture_comparison(dict(data,matches=[dict(row,status="POSTPONED")]),cache,now)["invalid_external"],1)
