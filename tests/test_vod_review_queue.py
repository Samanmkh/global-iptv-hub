import sys
import unittest
from pathlib import Path
from datetime import datetime, timezone, timedelta
import hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from vod_review_queue import choose, license_hint, approved_due

class ReviewQueueTests(unittest.TestCase):
    def test_license(self):
        self.assertTrue(license_hint("https://creativecommons.org/licenses/by/4.0/"))
        self.assertFalse(license_hint("https://creativecommons.org.evil.org/licenses/by/4.0/"))
        self.assertFalse(license_hint("https://creativecommons.org/licenses/by-nc/4.0/"))
    def test_selection_and_cooldown(self):
        now=datetime.now(timezone.utc)
        c={"ia:film":{"kind":"movie_candidate","source":"https://archive.org/details/film"}}
        m={"ia:film":{"status":"metadata_ok","year":2025,"title":"Film","license_claim":"https://creativecommons.org/licenses/by/4.0/","files":[{"name":"film.mp4","size":"2000000","height":"720"}]}}
        rows=choose(c,m,{},now)
        self.assertEqual(len(rows),1)
        self.assertFalse(rows[0]["approved"])
        self.assertEqual(choose(c,m,{rows[0]["id"]:{"checked_at":now.isoformat(),"success":False}},now),[])
        c["ia:film"]["kind"]="series_candidate"
        self.assertEqual(choose(c,m,{},now)[0]["kind"],"series_review")

    def test_approved_recheck_before_expiry(self):
        now=datetime.now(timezone.utc)
        url="https://archive.org/download/film/film.mp4"
        key=hashlib.sha256(url.encode()).hexdigest()
        row={"id":key,"url":url}
        h={key:{"candidate":row,"checked_at":(now-timedelta(days=6)).isoformat(),"success":True}}
        a={key:{"approved":True,"url":url,"year":2025}}
        self.assertEqual(approved_due(h,a,now),[row])
        h[key]["checked_at"]=(now-timedelta(days=4)).isoformat()
        self.assertEqual(approved_due(h,a,now),[])
        h[key]["success"]=False
        self.assertEqual(approved_due(h,a,now),[row])
        a[key]["approved"]=False
        self.assertEqual(approved_due(h,a,now),[])
