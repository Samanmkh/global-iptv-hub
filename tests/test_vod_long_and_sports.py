import sys
from pathlib import Path
import unittest
from datetime import datetime, timezone
from hashlib import sha256
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from scheduling import mark_international_targets, plan
from vod_review_queue import choose
from build_vod import render


class Preferences(unittest.TestCase):
    def test_hash_and_identity_must_match(self):
        rows = [dict(id=str(i),channel_id="abc",priority="P1",url=f"https://h{i}.example.org/list.m3u8") for i in range(12)]
        digest=sha256(rows[-1]["url"].encode()).hexdigest()
        mark_international_targets(rows,[dict(channel_id="abc",country="GB",name="Sky Sports Football",streams={digest:[]})],
                                   [dict(priority="P1",names=["Sky Sports Football"])])
        self.assertEqual([r["id"] for r in rows if r.get("international_target")],["11"])
        self.assertEqual(plan(rows,{},8)[0][0]["id"],"11")

    def test_year_and_runtime(self):
        items={}
        candidates={}
        for i,(year,length,series) in enumerate([(2026,2399,False),(2026,1199,True),(2025,2400,False),(2026,1200,True),(2024,4200,False)]):
            key=f"ia:example{i}"
            items[key]=dict(title="Example",year=year,status="metadata_ok",license_claim="https://creativecommons.org/licenses/by/4.0/",
                            files=[dict(name="film.mp4",size=10000000,length=length)])
            candidates[key]=dict(kind="long_series_candidate" if series else "long_movie_candidate")
        out=choose(candidates,items,{},datetime(2026,12,17,tzinfo=timezone.utc))
        self.assertEqual([v["year"] for v in out],[2026,2025,2024])
        self.assertEqual([v["duration_hint"] for v in out],[1200,2400,4200])
        for kind,seconds in (("movie",2399),("serie",1199)):
            row=dict(kind=kind,duration=seconds,year=2026,approved=True,year_reference="fixture")
            self.assertEqual(render([row],kind),"#EXTM3U\n")

    def test_mixed_movie_listings_are_deferred(self):
        from vod_review_queue import compilation_hint
        self.assertTrue(compilation_hint("Another Top 19 Full Movies", "ia:example"))
        self.assertTrue(compilation_hint("A and B", "ia:one-and-two-full-movie_20261201"))
        self.assertFalse(compilation_hint("A and B", "ia:a-and-b"))
        self.assertFalse(compilation_hint("Top Gun", "ia:top-gun"))

    def test_timeout_does_not_hide_title_for_a_week(self):
        from vod_metadata import refresh
        from urllib.error import URLError
        from datetime import timedelta
        def fail(_):
            raise URLError(TimeoutError())
        candidates={"ia:sample":{"year":2026}}
        prior=refresh(candidates,{},fail)
        row=prior["items"]["ia:sample"]
        self.assertTrue(row["transient_timeout"])
        self.assertEqual(refresh(candidates,prior,fail)["last_report"]["attempted"],0)
        row["checked_at"]=(datetime.now(timezone.utc)-timedelta(hours=7)).isoformat()
        self.assertEqual(refresh(candidates,prior,lambda _: {"files":[]})["last_report"]["successful"],1)
