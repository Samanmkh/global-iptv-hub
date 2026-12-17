import sys
import unittest
import hashlib
from pathlib import Path
from datetime import datetime, timezone, timedelta
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from promote_vod import classify, select

class PromotionTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime.now(timezone.utc)
        self.url="https://archive.org/download/film/film.mp4"
        self.key=hashlib.sha256(self.url.encode()).hexdigest()
        self.record=dict(success=True,end_ok=True,duration=3600,codec="h264",audio_codec="aac",checked_at=self.now.isoformat(),candidate=dict(title="Film",url=self.url,source="https://archive.org/details/film",license_claim="https://creativecommons.org/licenses/by/4.0/"))
        self.approval=dict(approved=True,url=self.url,title="Film",work_id="film-1",rights_basis="Reviewed test fixture",identity_reference="Test fixture",year=2025,year_reference="Synthetic fixture",imdb_id="tt1234567",imdb_rating=7.5,imdb_reference="https://www.imdb.com/title/tt1234567/",production_countries=["GB"],country_reference="Synthetic fixture",genre="Drama",genre_reference="Synthetic fixture")
    def test_classification(self):
        self.assertEqual(classify(self.record),"feature_length_candidate")
        self.assertEqual(classify(dict(self.record,duration=81)),"short_or_episode_review")
        self.record["candidate"]["title"]="Film Trailer"
        self.assertEqual(classify(self.record),"clip_or_trailer")
    def test_explicit_gate(self):
        h={self.key:self.record}
        self.assertEqual(select(h,{},self.now)[0],[])
        self.assertEqual(len(select(h,{self.key:self.approval},self.now)[0]),1)
        self.approval["url"]+="x"
        self.assertEqual(select(h,{self.key:self.approval},self.now)[0],[])
    def test_stale_or_failed(self):
        a={self.key:self.approval}
        self.record["checked_at"]=(self.now-timedelta(days=8)).isoformat()
        self.assertEqual(select({self.key:self.record},a,self.now)[0],[])
        self.record["success"]=False
        self.assertEqual(classify(self.record),"technical_failure")

    def test_prefer_higher_resolution(self):
        other_url="https://archive.org/download/film/hd.mp4"
        other_key=hashlib.sha256(other_url.encode()).hexdigest()
        self.record["height"]=480
        other=dict(self.record,height=1080,candidate=dict(self.record["candidate"],url=other_url))
        approvals={self.key:self.approval,other_key:dict(self.approval,url=other_url)}
        rows,report=select({self.key:self.record,other_key:other},approvals,self.now)
        self.assertEqual([r["id"] for r in rows],[other_key])
        self.assertEqual(report[self.key],"duplicate_or_missing_identity")

    def test_unmapped_series_not_movie(self):
        self.record["candidate"]["kind"]="series_review"
        self.assertEqual(classify(self.record),"series_identity_review")
        self.assertEqual(select({self.key:self.record},{self.key:self.approval},self.now)[0],[])

    def test_reviewed_episode_publication(self):
        self.record["candidate"].update(kind="series_review",episode_hint={"season":1,"episode":2})
        self.record["duration"]=1200
        self.approval.update(kind="serie",series_id="show",series_title="Show",season=1,episode=2)
        rows,_=select({self.key:self.record},{self.key:self.approval},self.now)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["kind"],"serie")
        self.assertEqual(rows[0]["episode"],2)
        self.approval["episode"]=3
        self.assertEqual(select({self.key:self.record},{self.key:self.approval},self.now)[0],[])

    def test_release_year_gate(self):
        for year in (1999,None,2099):
            self.approval["year"]=year
            rows,report=select({self.key:self.record},{self.key:self.approval},self.now)
            self.assertEqual(rows,[])
            self.assertEqual(report[self.key],"release_year_review_required")
        self.approval["year"]=2020
        rows,_=select({self.key:self.record},{self.key:self.approval},self.now)
        self.assertEqual(rows[0]["year"],2020)
        self.record["candidate"]["year"]=2021
        rows,report=select({self.key:self.record},{self.key:self.approval},self.now)
        self.assertEqual(rows,[])
        self.assertEqual(report[self.key],"release_year_mismatch")

    def test_movie_country_rating_gate(self):
        for changes in ({"imdb_rating":7.0},{"production_countries":["FR"]},{"imdb_reference":""}):
            rows,report=select({self.key:self.record},{self.key:dict(self.approval,**changes)},self.now)
            self.assertEqual(rows,[])
            self.assertEqual(report[self.key],"film_country_or_imdb_review_required")
        rows,_=select({self.key:self.record},{self.key:self.approval},self.now)
        self.assertEqual(rows[0]["imdb_rating"],7.5)

    def test_end_sample_required(self):
        self.record["end_ok"]=False
        rows,report=select({self.key:self.record},{self.key:self.approval},self.now)
        self.assertEqual(rows,[])
        self.assertEqual(report[self.key],"three_point_probe_required")
