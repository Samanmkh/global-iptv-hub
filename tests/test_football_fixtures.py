import sys
import unittest
import datetime as dt
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from football_fixtures import normalize_matches,due_windows

class FixtureTests(unittest.TestCase):
    def test_tv_leads_without_curated_data(self):
        from public_fixtures import tv_listings
        from monitor_football import supplement
        now = dt.datetime.now(dt.timezone.utc)
        row = dict(type={"shortName":"TV"}, media={"shortName":"ABC"}, region="us")
        listings = tv_listings({"geoBroadcasts":[row,row,{},None,dict(row,region=None),
                                                   dict(row,type={"shortName":"Radio"})]})
        self.assertEqual(listings,[{"territory":"US","channel":"ABC"}])
        self.assertEqual(tv_listings({"broadcasts":[{"names":["Example","Example"]}]}),
                         [{"territory":"Unspecified","channel":"Example"}])
        game = dict(provider="ESPN",id="ESPN:12",competition="Cup",home="A",away="B",
                    kickoff_utc=now.isoformat(),status="TIMED",tv_listings=listings)
        for age, expected in [(0,1),(3,0)]:
            snapshot = dict(checked_at=(now-dt.timedelta(hours=age)).isoformat(),matches=[game])
            result = supplement(dict(status="empty",findings=[]),now,snapshot,[],payload={})
            self.assertEqual(len(result["findings"]),expected)
            if expected:
                self.assertFalse(result["findings"][0]["playback_verified"])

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

    def test_reviewed_schedule_never_proves_playback(self):
        from football_evidence import schedule_evidence
        matches=normalize_matches([self.fixture()])
        now=dt.datetime(2026,12,11,19,35,tzinfo=dt.timezone.utc)
        record=dict(match_id="42",kickoff_utc=matches[0]["kickoff_utc"],
            competition="Premier League",home="Home",away="Away",checked_at=now.isoformat(),
            kind="official_fixture_schedule",programme_type="live",reviewed=True,
            source_url="https://example.org/schedule",channel_id="Example.uk",territory="GB",
            commentary_language="eng")
        inventory=[dict(channel_id="Example.uk",streams={"hash1":[]})]
        result=schedule_evidence(matches,[record],inventory,now)
        self.assertEqual(len(result),1)
        self.assertTrue(result[0]["channel_catalogued"])
        self.assertEqual(result[0]["candidate_hashes"],1)
        for key in ("broadcast_verified","playback_verified","access_verified","commentary_verified"):
            self.assertFalse(result[0][key])
        for changes in ({"programme_type":"replay"},{"reviewed":False},{"away":"Other"},
                        {"kickoff_utc":"2026-12-11T21:00:00Z"},{"checked_at":"2026-12-08T00:00:00Z"},
                        {"source_url":"http://example.org"},{"territory":""}):
            self.assertEqual(schedule_evidence(matches,[dict(record,**changes)],inventory,now),[])

    def test_coverage_marks_incomplete_and_missing_mapping(self):
        from football_fixtures import competition_coverage
        rows=competition_coverage(["MLS","World Cup qualifying"],[],[],{"status":"partial_or_error"})
        self.assertEqual([r["observation_state"] for r in rows],["supplemental_incomplete","mapping_missing"])

    def test_inventory_snapshot_deduplicates_and_excludes_stream_details(self):
        import json
        from football_evidence import inventory_snapshot
        now=dt.datetime(2026,12,11,19,35,tzinfo=dt.timezone.utc)
        inventory=[dict(channel_id="Example.uk",streams={"secret-hash-a":["secret-source"]}),
                   dict(channel_id="Example.uk",streams={"secret-hash-a":[],"secret-hash-b":[]})]
        snapshot=inventory_snapshot(inventory,{"secret-hash-a"},{"secret-hash-a"},{"secret-hash-a"},now)
        self.assertEqual(snapshot["channels"],[dict(channel_id="Example.uk",candidate_count=2,
            eligible_count=1,latest_short_success=1,latest_stable_success=1)])
        self.assertNotIn("secret-",json.dumps(snapshot))

    def test_inventory_snapshot_freshness(self):
        from football_evidence import inventory_snapshot, fresh_inventory
        now=dt.datetime(2026,12,11,19,35,tzinfo=dt.timezone.utc)
        snapshot=inventory_snapshot([dict(channel_id="Example.uk",streams={})],set(),set(),set(),now)
        self.assertEqual(len(fresh_inventory(snapshot,now)),1)
        self.assertEqual(fresh_inventory(snapshot,now+dt.timedelta(hours=7)),[])
        self.assertEqual(fresh_inventory(snapshot,now-dt.timedelta(minutes=1)),[])
        self.assertEqual(fresh_inventory(dict(snapshot,version=2),now),[])

    def test_review_queue_ranks_and_limits_candidates(self):
        from football_evidence import review_candidates
        matches=normalize_matches([self.fixture()])
        now=dt.datetime(2026,12,11,19,35,tzinfo=dt.timezone.utc)
        windows=due_windows(matches,now)
        rows=[dict(match_id="42",kickoff_utc=matches[0]["kickoff_utc"],
                   channel_id=cid,territory="TR",commentary_metadata=lang,
                   eligible_candidates=eligible,latest_short_success=short,
                   latest_stable_success=stable)
              for cid,lang,eligible,short,stable in [
                  ("A","eng",1,1,0),("B","eng",1,1,1),("C","tur",1,1,1),
                  ("D","eng",0,0,0),("E","tur",1,0,0)]]
        result=review_candidates(matches,windows,rows,True)
        self.assertEqual([x["channel_id"] for x in result["tasks"][0]["candidates"]],["B","A","C"])
        self.assertFalse(result["tasks"][0]["playback_verified"])
        self.assertEqual(review_candidates(matches,windows,rows,False)["tasks"][0]["state"],"inventory_unavailable")
        self.assertEqual(review_candidates(matches,windows,[],True)["tasks"][0]["state"],"schedule_missing")
        self.assertEqual(review_candidates(matches,windows,rows,True,limit=0)["deferred"],1)

    def test_epg_proposal_requires_exact_teams_time_and_fresh_mapping(self):
        from football_epg import proposals
        matches=normalize_matches([self.fixture()])
        now=dt.datetime(2026,12,11,19,35,tzinfo=dt.timezone.utc)
        p=dict(channel_id="Example.uk",source_id="guide",mapping_method="exact_id",
               title="Home v Away",start="2026-12-11T20:00:00+00:00",
               stop="2026-12-11T22:00:00+00:00",checked_at=now.isoformat())
        rows=proposals(matches,[p,p],now)["proposals"]
        self.assertEqual(len(rows),1)
        self.assertFalse(rows[0]["broadcast_verified"])
        self.assertFalse(rows[0]["schedule_evidence_reviewed"])
        for changes in ({"title":"Home v Away replay"},{"title":"Home v Away highlights"},
                        {"title":"Homestead v Away"},{"mapping_method":"name_only"},
                        {"checked_at":"2026-12-10T19:35:00+00:00"},
                        {"start":"2026-12-11T21:00:00+00:00"}):
            self.assertEqual(proposals(matches,[dict(p,**changes)],now)["total"],0)
        self.assertEqual(proposals(matches+[dict(matches[0],id="43")],[p],now)["total"],0)

    def test_cached_event_review_recomputes_due_windows_without_api(self):
        from football_event_review import build_review
        from unittest.mock import patch
        now=dt.datetime(2026,12,11,20,10,tzinfo=dt.timezone.utc)
        cache=dict(checked_at="2026-12-11T19:30:00+00:00",
                   matches=normalize_matches([self.fixture()]),due_windows=[])
        with patch("urllib.request.urlopen",side_effect=AssertionError("unexpected network")):
            report=build_review(cache,{},[],{},now)
        self.assertEqual(report["api_requests"],0)
        self.assertEqual(report["status"],"ok")
        self.assertEqual(report["due_windows"][0]["phase"],"kickoff")
        self.assertEqual(report["review_queue"]["tasks"][0]["state"],"schedule_missing")
        self.assertFalse(report["review_queue"]["tasks"][0]["completed"])

    def test_cached_event_review_rejects_stale_missing_future(self):
        from football_event_review import build_review
        now=dt.datetime(2026,12,11,20,10,tzinfo=dt.timezone.utc)
        for checked in (None,"2026-12-11T17:59:00+00:00","2026-12-11T20:11:00+00:00"):
            report=build_review({"checked_at":checked}, {},[],{},now)
            self.assertEqual(report["status"],"fixture_cache_stale_or_missing")
            self.assertEqual(report["review_queue"]["total"],0)
            self.assertEqual(report["api_requests"],0)

    def test_supplemental_today_only(self):
        from unittest.mock import patch
        from api_football_fixtures import collect
        now=dt.datetime(2026,12,11,23,30,tzinfo=dt.timezone.utc)
        with patch("api_football_fixtures.request",side_effect=[{"requests":{"current":0,"limit_day":100}},[]]) as request:
            matches,report=collect("dummy",now,include_tomorrow=False)
            self.assertEqual(request.call_count,2)
            self.assertEqual(report["requested_day_offsets"],[0])
            self.assertEqual(report["day_results"][0]["date"],"2026-12-12")
            self.assertEqual(report["status"],"ok")

    def test_owner_observation_audit(self):
        from football_event_review import observation_audit
        reference=dict(date="2026-12-12",fixture=dict(home="Manchester City",away="Chelsea",competition="Premier League"),
                       observations=[{"label":"Example English"}])
        match=dict(id="1",home="Manchester City FC",away="Chelsea FC",competition="Premier League",
                   kickoff_istanbul="2026-12-12T20:30:00+03:00")
        result=observation_audit(reference,[match],{"proposals":[{"match_id":"1"},{"match_id":"2"}]},[])
        self.assertEqual(result["fixture_state"],"matched")
        self.assertEqual(result["epg_proposal_count"],1)
        self.assertEqual(result["observed_options"],1)
        self.assertFalse(result["project_playback_verified"])
        self.assertFalse(result["commentary_verified"])
        self.assertEqual(observation_audit(reference,[dict(match,kickoff_istanbul="2026-12-13T20:30:00+03:00")],{},[])["fixture_state"],"not_found_in_cache")
        self.assertEqual(observation_audit(reference,[match,dict(match,id="2")],{},[])["fixture_state"],"ambiguous")

    def test_cached_review_exposes_reviewed_schedule_evidence(self):
        from football_event_review import build_review
        matches=normalize_matches([self.fixture()])
        now=dt.datetime(2026,12,11,19,35,tzinfo=dt.timezone.utc)
        m=matches[0]
        record=dict(match_id=m["id"],competition=m["competition"],home=m["home"],away=m["away"],
                    kickoff_utc=m["kickoff_utc"],checked_at=now.isoformat(),kind="official_fixture_schedule",
                    programme_type="live",reviewed=True,source_url="https://example.invalid/schedule",
                    channel_id="Example.uk",territory="UK")
        inventory=dict(version=1,checked_at=now.isoformat(),channels=[dict(channel_id="Example.uk",
                    candidate_count=1,eligible_count=1,latest_short_success=1,latest_stable_success=0)])
        report=build_review(dict(checked_at=now.isoformat(),matches=matches),inventory,[record],{},now)
        self.assertEqual(len(report["reviewed_schedule_evidence"]),1)
        row=report["reviewed_schedule_evidence"][0]
        self.assertTrue(row["channel_catalogued"])
        self.assertFalse(row["playback_verified"])
        self.assertFalse(row["access_verified"])

    def test_cached_review_distinguishes_epg_proposal_from_missing_schedule(self):
        from football_event_review import build_review
        matches=normalize_matches([self.fixture()])
        now=dt.datetime(2026,12,11,20,10,tzinfo=dt.timezone.utc)
        programme=dict(channel_id="Example.uk",source_id="guide",mapping_method="exact_id",
                       title="Home v Away",start="2026-12-11T20:00:00+00:00",
                       stop="2026-12-11T22:00:00+00:00",checked_at=now.isoformat())
        report=build_review(dict(checked_at=now.isoformat(),matches=matches),{},[],
                            dict(version=1,programmes=[programme]),now)
        task=report["review_queue"]["tasks"][0]
        self.assertEqual(task["state"],"epg_schedule_review_required")
        self.assertFalse(task["playback_verified"])
        self.assertEqual(task["candidates"],[])
        self.assertFalse(task["epg_review_proposals"][0]["access_verified"])

    def test_unmapped_schedule_leads_are_bounded_and_not_verified(self):
        from football_event_review import unmapped_schedule_leads
        matches=normalize_matches([self.fixture()])
        now=dt.datetime(2026,12,11,20,10,tzinfo=dt.timezone.utc)
        m=matches[0]
        lead=dict(match_id=m["id"],home=m["home"],away=m["away"],competition=m["competition"],
                  kickoff_utc=m["kickoff_utc"],checked_at=now.isoformat(),label="Example",territory="UK")
        rows=unmapped_schedule_leads(matches,[lead,lead],now)
        self.assertEqual(len(rows),1)
        self.assertFalse(rows[0]["access_verified"])
        self.assertFalse(rows[0]["schedule_evidence_reviewed"])
        self.assertEqual(unmapped_schedule_leads(matches,[dict(lead,away="Other")],now),[])
        self.assertEqual(unmapped_schedule_leads(matches,[dict(lead,checked_at="2026-12-08T00:00:00Z")],now),[])
