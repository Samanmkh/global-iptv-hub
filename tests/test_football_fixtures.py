import sys
import unittest
import datetime as dt
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from football_fixtures import normalize_matches,due_windows

class FixtureTests(unittest.TestCase):
    def fixture(self,status="TIMED"):
        return dict(id=42,competition={"code":"PL"},utcDate="2026-12-11T20:00:00Z",
                    homeTeam={"name":"Home"},awayTeam={"name":"Away"},status=status)
    def test_normalize_and_dedup(self):
        matches=normalize_matches([self.fixture(),self.fixture()])
        self.assertEqual(len(matches),1)
        self.assertEqual(matches[0]["kickoff_istanbul"],"2026-12-11T23:00:00+03:00")
        self.assertFalse(matches[0]["broadcast_verified"])
    def test_pre_match_window(self):
        now=dt.datetime(2026,12,11,19,35,tzinfo=dt.timezone.utc)
        self.assertEqual(due_windows(normalize_matches([self.fixture()]),now)[0]["phase"],"pre_match")
    def test_cancelled_never_due(self):
        now=dt.datetime(2026,12,11,20,10,tzinfo=dt.timezone.utc)
        self.assertEqual(due_windows(normalize_matches([self.fixture("CANCELLED")]),now),[])
    def test_finished_only_post_match(self):
        matches=normalize_matches([self.fixture("FINISHED")])
        self.assertEqual(due_windows(matches,dt.datetime(2026,12,11,20,10,tzinfo=dt.timezone.utc)),[])
        self.assertEqual(due_windows(matches,dt.datetime(2026,12,11,22,20,tzinfo=dt.timezone.utc))[0]["phase"],"post_match")

    def test_broadcaster_reference_is_not_verification(self):
        from football_fixtures import broadcaster_review
        matches=normalize_matches([self.fixture()])
        now=dt.datetime(2026,12,11,19,35,tzinfo=dt.timezone.utc)
        sources=[dict(name="Example",url="https://example.org",kind="rights",competition="Premier League"),
                 dict(name="Other",url="https://example.com",kind="rights",competition="La Liga")]
        result=broadcaster_review(matches,due_windows(matches,now),sources)
        self.assertEqual(len(result[0]["references"]),1)
        self.assertFalse(result[0]["broadcast_verified"])
        self.assertFalse(result[0]["playback_verified"])

    def test_supplemental_argentina(self):
        from api_football_fixtures import normalize
        row=dict(league={"id":128},fixture={"id":42,"date":"2026-12-11T20:00:00Z","status":{"short":"NS"}},
                 teams={"home":{"name":"A"},"away":{"name":"B"}})
        matches=normalize([row,row])
        self.assertEqual(len(matches),1)
        self.assertEqual(matches[0]["id"],"af:42")
        self.assertEqual(matches[0]["competition"],"Argentina Primera Division")
        self.assertFalse(matches[0]["playback_verified"])

    def test_supplemental_quota_reserve(self):
        from unittest.mock import patch
        from api_football_fixtures import collect
        with patch("api_football_fixtures.request",return_value={"requests":{"current":80,"limit_day":100}}) as request:
            matches,report=collect("dummy",dt.datetime.now(dt.timezone.utc))
            self.assertEqual(matches,[])
            self.assertEqual(report["status"],"quota_reserve")
            self.assertEqual(request.call_count,1)

    def test_supplemental_daily_request_bound(self):
        from unittest.mock import patch
        from api_football_fixtures import collect
        with patch("api_football_fixtures.request",side_effect=[{"requests":{"current":0,"limit_day":100}},[],[]]) as request:
            matches,report=collect("dummy",dt.datetime.now(dt.timezone.utc))
            self.assertEqual(request.call_count,3)
            self.assertEqual(report["status"],"ok")
