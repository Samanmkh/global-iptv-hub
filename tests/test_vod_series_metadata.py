import sys
import unittest
from datetime import datetime,timezone,timedelta
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from vod_series_metadata import target, refresh
from vod_review_queue import choose
from promote_vod import select

class IndependentSeriesTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,18,tzinfo=timezone.utc)
        self.key="ia:synthetic"
        self.c={self.key:dict(kind="series_candidate",year=2025)}
        self.m={self.key:dict(status="metadata_ok",title="Example Drama S01E02",year=2025,files=[dict(name="Example.Drama.S01E02.mp4",size=9000000,length=1800)])}
        self.series=dict(Response="True",Type="series",Title="Example Drama",imdbID="tt1234567",Genre="Drama")
        self.episode=dict(Response="True",Type="episode",Title="Episode Two",imdbID="tt1234568",seriesID="tt1234567",Season="1",Episode="2",Released="01 Jan 2025")
    def cache(self):
        return refresh(self.c,self.m,{},lambda **kw:self.series if "t" in kw else self.episode,self.now)["items"]
    def test_independent_review_and_final_gate(self):
        metadata=self.cache()
        self.assertEqual(metadata[self.key]["status"],"matched")
        rows=choose(self.c,self.m,{},self.now,identity_gate=True,series_metadata=metadata)
        self.assertEqual(len(rows),1)
        self.assertFalse(rows[0]["approved"])
        self.assertNotIn("license_claim",rows[0])
        record=dict(candidate=rows[0],success=True,end_ok=True,duration=1800,codec="h264",audio_codec="aac",checked_at=self.now.isoformat())
        self.assertEqual(select({rows[0]["id"]:record},{},self.now)[0],[])
    def test_alternate_exact_episode_notation(self):
        from episode_identity import label, compatible_file
        self.assertEqual(label("Example Drama 1x02"),("example drama",1,2))
        self.assertTrue(compatible_file("Example Drama 1x02","Example.Drama.S01E02.mp4",multiple=True))
        self.assertFalse(compatible_file("Example Drama 1x02","Example.Drama.1x03.mp4",multiple=True))
        self.assertIsNone(label("Example Drama 1x02 S01E03"))
        self.m[self.key]["title"]="Example Drama 1x02"
        metadata=self.cache()
        self.assertEqual(metadata[self.key]["status"],"matched")
        self.assertEqual(len(choose(self.c,self.m,{},self.now,identity_gate=True,series_metadata=metadata)),1)

    def test_wrong_episode_or_genre_rejected(self):
        for field,value in (("Episode","3"),("seriesID","tt7654321"),("Released","01 Jan 2024"),("Genre","Animation")):
            with self.subTest(field=field):
                old=self.episode.copy()
                self.episode[field]=value
                self.assertEqual(self.cache()[self.key]["status"],"unconfirmed")
                self.episode=old
    def test_stale_cache_and_filename_conflict(self):
        metadata=self.cache()
        self.assertEqual(choose(self.c,self.m,{},self.now+timedelta(days=15),identity_gate=True,series_metadata=metadata),[])
        self.m[self.key]["files"][0]["name"]="Other.Show.S01E02.mp4"
        self.assertEqual(choose(self.c,self.m,{},self.now,identity_gate=True,series_metadata=metadata),[])
    def test_bounded_refresh(self):
        calls=[]
        def fetch(**kw):
            calls.append(kw)
            return self.series if "t" in kw else self.episode
        prior=refresh(self.c,self.m,{},fetch,self.now)
        refresh(self.c,self.m,prior,fetch,self.now)
        self.assertEqual(len(calls),2)
        self.assertEqual(prior["last_report"]["eligible"],1)
        self.assertEqual(prior["last_report"]["cooldown"],1)
        self.assertEqual(prior["last_report"]["due"],0)
        self.assertEqual(prior["last_report"]["attempted"],0)

    def test_technical_summary_does_not_imply_publication(self):
        from vod_readiness import review_summary
        record=dict(candidate=dict(title="Example Drama",kind="series_review"),success=True,end_ok=True,duration=1800,codec="h264",audio_codec="aac",checked_at=self.now.isoformat())
        counts=review_summary({"test":record},{},self.now)
        self.assertEqual(counts["fresh_technical_pass"],1)
        self.assertEqual(counts["fresh_technical_pass_without_publication_approval"],1)
        self.assertNotIn("selected",counts)
        self.assertEqual(review_summary({"test":record},{},self.now+timedelta(days=8)),{"stale":1})
