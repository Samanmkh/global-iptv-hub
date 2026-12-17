import unittest
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from vod_review_queue import choose
from vod_metadata import refresh
from fixture_guide import build


class SeriesContinuityTests(unittest.TestCase):
    def test_same_year_priority_and_no_auto_approval(self):
        c={}
        items={}
        for i,kind in enumerate(["series_candidate","continuing_series_candidate","movie_candidate"]):
            k=f"ia:test{i}"
            c[k]=dict(kind=kind,year=2026,discovered_categories=[kind],source_license="https://creativecommons.org/licenses/by/4.0/")
            items[k]=dict(status="metadata_ok",year=2026,title="Episode",license_claim=c[k]["source_license"],
                          files=[dict(name="film.mp4",length=3500,size=9000000)])
        batch=choose(c,items,{},datetime(2026,12,17,tzinfo=timezone.utc),2)
        self.assertEqual({x["archive_id"] for x in batch},{"ia:test1","ia:test2"})
        self.assertTrue(all(not x["approved"] for x in batch))
        self.assertEqual(refresh(c,{},lambda _:{"files":[]},limit=2)["items"].keys(),{"ia:test1","ia:test2"})
        items["ia:test1"]["year"]=c["ia:test1"]["year"]=2025
        self.assertEqual({x["archive_id"] for x in choose(c,items,{},datetime(2026,12,17,tzinfo=timezone.utc),2)},{"ia:test0","ia:test2"})

    def test_ht_player_only_for_active_listing(self):
        now=datetime(2026,12,17,tzinfo=timezone.utc)
        m=dict(id="abc",home="A",away="B",competition="Cup",kickoff_utc=now.isoformat())
        extra={"abc":dict(m,listings=[dict(broadcasters=["HT Spor"],territory="TR",kind="schedule",evidence_url="https://www.htspor.com/")])}
        def output():
            return build(dict(checked_at=now.isoformat(),matches=[m]),[],[],extra,[],now)[1]
        self.assertIn("htspor.com/canli-yayin",output())
        m["status"]="POSTPONED"
        self.assertNotIn("htspor.com/canli-yayin",output())

    def test_renewal_capacity_leaves_discovery_seats(self):
        from vod_review_queue import approved_due, LIMIT
        import hashlib
        now=datetime(2026,12,17,tzinfo=timezone.utc)
        history,approvals={},{}
        for n in range(8):
            url=f"https://archive.org/download/example/{n}.mp4"
            key=hashlib.sha256(url.encode()).hexdigest()
            history[key]=dict(candidate=dict(id=key,url=url),checked_at=f"2026-12-10T0{n}:00:00+00:00",success=True)
            approvals[key]=dict(approved=True,year=2026,url=url,genre="Drama",genre_reference="Synthetic fixture")
        renewal=approved_due(history,approvals,now)
        self.assertEqual(len(renewal),5)
        self.assertLessEqual(len(renewal),LIMIT//2)
        self.assertTrue(renewal[0]["url"].endswith("/0.mp4"))

    def test_file_name_precedes_resolution_and_size(self):
        from episode_identity import compatible_file
        title="Example Drama Season 3 Episode 7 Strange Frequencies"
        self.assertFalse(compatible_file(title,"Word%20World%20Episode%2017.mp4"))
        self.assertFalse(compatible_file(title,"Other Season 3 Episode 7.mp4"))
        self.assertFalse(compatible_file(title,"Example Drama.S01E07.mp4"))
        self.assertFalse(compatible_file(title,"clip.mp4",multiple=True))
        self.assertTrue(compatible_file("Heat Guy J (Episode 18)","Heat.Guy.J.S01E18.mp4"))
        item=dict(status="metadata_ok",year=2026,title=title,
                  license_claim="https://creativecommons.org/licenses/by/4.0/",
                  files=[dict(name="Word World Episode 17.mp4",length=1627,height=1080,size=178000000),
                         dict(name=title+".mp4",length=1505,height=480,size=86000000)])
        batch=choose({"ia:show":{"kind":"series_candidate"}},{"ia:show":item},{},datetime(2026,12,17,tzinfo=timezone.utc))
        self.assertEqual(len(batch),1)
        self.assertIn("Example%20Drama%20Season",batch[0]["url"])
        self.assertEqual(batch[0]["episode_hint"],{"season":3,"episode":7})

    def test_renew_large_cohort_before_expiry_window(self):
        import hashlib
        from vod_review_queue import approved_due
        now=datetime(2026,12,17,tzinfo=timezone.utc)
        h,a={},{}
        for n in range(50):
            url=f"https://archive.org/download/sample/{n}.mp4"
            key=hashlib.sha256(url.encode()).hexdigest()
            h[key]=dict(candidate={"url":url},checked_at="2026-12-14T00:00:00+00:00",success=True)
            a[key]=dict(approved=True,year=2026,url=url,genre="Drama",genre_reference="Synthetic fixture")
        self.assertEqual(len(approved_due(h,a,now)),5)
        self.assertEqual(approved_due(h,a,now,limit=0),[])
