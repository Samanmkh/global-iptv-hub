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

    def test_review_agenda_future_and_conditional(self):
        from football_fixtures import review_agenda
        now=dt.datetime(2026,12,11,19,0,tzinfo=dt.timezone.utc)
        rows=review_agenda(normalize_matches([self.fixture()]),now)
        self.assertEqual([r["phase"] for r in rows],["pre_match","kickoff","mid_match","post_match"])
        self.assertEqual(rows[-1]["state"],"conditional_on_finished")
        self.assertFalse(any(r["completed"] for r in rows))
        self.assertEqual(review_agenda(normalize_matches([self.fixture("CANCELLED")]),now),[])

    def test_competition_coverage_separates_mapping_and_observation(self):
        from football_fixtures import competition_coverage
        rows=competition_coverage(["Premier League","La Liga","MLS"],["Premier League","La Liga"],normalize_matches([self.fixture()]))
        self.assertEqual([r["observed_fixtures"] for r in rows],[1,0,0])
        self.assertTrue(rows[1]["primary_mapping_available"])
        self.assertFalse(rows[2]["primary_mapping_available"])
        self.assertFalse(any(r["broadcast_verified"] for r in rows))

    def test_explicit_multicompetition_reference(self):
        from football_fixtures import broadcaster_review
        matches=normalize_matches([self.fixture()])
        now=dt.datetime(2026,12,11,19,35,tzinfo=dt.timezone.utc)
        sources=[dict(name="Example",url="https://example.org",kind="rights",competitions=["Premier League","La Liga"])]
        result=broadcaster_review(matches,due_windows(matches,now),sources)
        self.assertEqual(len(result[0]["references"]),1)
        self.assertFalse(result[0]["broadcast_verified"])

    def test_supplemental_failed_day_does_not_hide_other_day(self):
        from unittest.mock import patch
        from api_football_fixtures import collect, ProviderResponseError
        status={"requests":{"current":0,"limit_day":100}}
        with patch("api_football_fixtures.request",side_effect=[status,ProviderResponseError("paginated_response",{"pages":2}),[]]) as request:
            matches,report=collect("dummy",dt.datetime.now(dt.timezone.utc))
        self.assertEqual(request.call_count,3)
        self.assertEqual(report["status"],"partial_or_error")
        self.assertEqual([r["status"] for r in report["day_results"]],["error","ok"])
        self.assertEqual(report["day_results"][0]["details"],{"pages":2})

    def test_supplemental_quota_error_stops_requests(self):
        from unittest.mock import patch
        from api_football_fixtures import collect, ProviderResponseError
        status={"requests":{"current":0,"limit_day":100}}
        with patch("api_football_fixtures.request",side_effect=[status,ProviderResponseError("provider_error",{"categories":["requests"]})]) as request:
            matches,report=collect("dummy",dt.datetime.now(dt.timezone.utc))
        self.assertEqual(request.call_count,2)
        self.assertEqual(report["status"],"partial_or_error")

    def test_provider_error_does_not_expose_raw_text(self):
        import json
        from unittest.mock import patch, MagicMock
        from api_football_fixtures import request, ProviderResponseError
        response=MagicMock()
        response.__enter__.return_value.read.return_value=json.dumps({"errors":{"plan":"private text","unknown":"secret"},"response":[]}).encode()
        with patch("api_football_fixtures.urllib.request.urlopen",return_value=response):
            with self.assertRaises(ProviderResponseError) as error:
                request("fixtures","dummy")
        self.assertEqual(error.exception.details,{"categories":["plan"]})
        self.assertEqual(str(error.exception),"provider_error")
