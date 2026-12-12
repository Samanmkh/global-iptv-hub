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

    def test_team_aliases_and_unmatched_diagnostics(self):
        now=dt.datetime(2026,12,12,19,tzinfo=dt.timezone.utc)
        match=dict(id="1",competition="Premier League",home="Manchester City FC",
                   away="Manchester United FC",kickoff_utc="2026-12-12T17:30:00Z",status="TIMED")
        row=dict(competition="Premier League",home="Man City",away="Man Utd",
                 kickoff="2026-12-12T17:30:00Z",status="TIMED",tv={"GB":"Example"})
        cache=dict(checked_at=now.isoformat(),matches=[match])
        data=dict(generated=now.isoformat(),matches=[row])
        self.assertEqual(fixture_comparison(data,cache,now)["matched"],1)
        wrong=dict(row,kickoff="2026-12-12T18:30:00Z")
        result=fixture_comparison(dict(data,matches=[wrong]),cache,now)
        self.assertEqual(result["matched"],0)
        self.assertEqual(result["unmatched_reasons"],{"kickoff_differs":1})
        self.assertEqual(len(result["unmatched_diagnostics"]),1)
        wrong=dict(row,away="Chelsea")
        self.assertEqual(fixture_comparison(dict(data,matches=[wrong]),cache,now)["unmatched_reasons"],
                         {"team_names_or_fixture_differ":1})
        self.assertEqual(fixture_comparison(dict(data,matches=[row,row]),cache,now)["ambiguous_external"],2)

    def test_observed_competition_scoped_aliases(self):
        now=dt.datetime(2026,12,12,22,tzinfo=dt.timezone.utc)
        match=dict(id="1",competition="Ligue 1",home="OGC Nice",away="Racing Club de Lens",
                   kickoff_utc="2026-12-12T19:45:00Z",status="TIMED")
        row=dict(competition="Ligue 1",home="Nice",away="RC Lens",
                 kickoff="2026-12-12T19:45:00Z",status="TIMED",tv={"FR":"Example"})
        cache=dict(checked_at=now.isoformat(),matches=[match])
        data=dict(generated=now.isoformat(),matches=[row])
        self.assertEqual(fixture_comparison(data,cache,now)["matched"],1)
        self.assertEqual(fixture_comparison(dict(data,matches=[dict(row,away="Lille")]),cache,now)["matched"],0)
        other_cache=dict(cache,matches=[dict(match,competition="FA Cup")])
        other_data=dict(data,matches=[dict(row,competition="FA Cup")])
        self.assertEqual(fixture_comparison(other_data,other_cache,now)["matched"],0)

    def test_attributed_viewing_guide_isolated_and_stale_rejected(self):
        from football_event_review import licensed_viewing_guide
        now=dt.datetime(2026,12,12,22,tzinfo=dt.timezone.utc)
        match=dict(id="1",competition="Premier League",home="Manchester City FC",
                   away="Chelsea FC",kickoff_utc="2026-12-12T17:30:00Z",status="TIMED")
        row=dict(competition="Premier League",home="Man City",away="Chelsea",
                 kickoff="2026-12-12T17:30:00Z",status="TIMED",
                 url="/premier-league/match/example/",tv={"GB":"Example","US":"https://example.invalid"})
        cache=dict(checked_at=now.isoformat(),matches=[match])
        data=dict(generated=now.isoformat(),matches=[row])
        comparison=fixture_comparison(data,cache,now,include_listings=True)
        self.assertEqual(comparison["matched"],1)
        self.assertEqual(comparison["matches"][0]["country_listings"],{"GB":"Example"})
        report={"Timezone Football":{"status":"json_received","fixture_comparison":comparison}}
        guide=licensed_viewing_guide([match],report,now)
        self.assertEqual(len(guide["matches"]),1)
        self.assertFalse(guide["matches"][0]["playback_verified"])
        self.assertEqual(guide["matches"][0]["source_url"],"https://timezone.football/premier-league/match/example/")
        self.assertEqual(licensed_viewing_guide([dict(match,away="Other")],report,now)["matches"],[])
        self.assertEqual(licensed_viewing_guide([match],report,now+dt.timedelta(hours=25))["status"],"unavailable_or_stale")
