import sys
import unittest
from pathlib import Path
from datetime import datetime, timezone, timedelta
import hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from vod_review_queue import choose, approved_due
from promote_vod import license_hint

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
        a={key:{"approved":True,"url":url,"year":2025,"genre":"Drama","genre_reference":"Synthetic fixture"}}
        self.assertEqual(approved_due(h,a,now),[row])
        a[key]["genre"]="Animation"
        self.assertEqual(approved_due(h,a,now),[])
        a[key]["genre"]="Drama"
        h[key]["checked_at"]=(now-timedelta(days=4)).isoformat()
        self.assertEqual(approved_due(h,a,now),[])
        h[key]["success"]=False
        self.assertEqual(approved_due(h,a,now),[row])
        a[key]["approved"]=False
        self.assertEqual(approved_due(h,a,now),[row])
        a[key]["diagnostic_test_authorized"]=False
        self.assertEqual(approved_due(h,a,now),[])

    def test_only_long_films_and_episodes(self):
        now=datetime(2026,12,16,tzinfo=timezone.utc)
        items={}
        candidates={}
        for i in range(16):
            key=f"ia:movie{i}"
            candidates[key]={"kind":"series_candidate" if i==14 else "movie_candidate"}
            items[key]={"status":"metadata_ok","title":"Example","year":2025 if i<14 else 2022,
                "license_claim":"https://creativecommons.org/licenses/by/4.0/",
                "files":[{"name":"film.mp4","size":9000000,"height":720,"length":3300 if i==15 else 1200 if i==14 else 180}]}
        items["ia:movie15"]["files"].append({"name":"film_trailer.mp4","size":5000000,"height":1080,"length":50})
        selected=choose(candidates,items,{},now,limit=6)
        self.assertEqual(len(selected),2)
        self.assertEqual(sum(x["kind"]=="series_review" for x in selected),1)
        self.assertEqual([x["archive_id"] for x in selected if x["feature_hint"]],["ia:movie15"])
        self.assertTrue(all(x["url"].endswith("film.mp4") and not x["approved"] for x in selected))
        self.assertEqual(choose(candidates,items,{},now,limit=0),[])

    def test_duration_hint_is_only_a_hint(self):
        from vod_review_queue import duration_hint
        self.assertEqual(duration_hint("2401.5"),2401.5)
        for x in ("nan","inf",None,0,-1,"02:59",90000):
            self.assertIsNone(duration_hint(x))

    def test_bounded_retry_keeps_both_checks(self):
        from unittest.mock import patch
        from probe_vod import checked_pilot, retryable
        failure={"success":False,"checks":[{"signatures":["tls","range"]}]}
        self.assertFalse(retryable({"success":False,"diagnostics":{"signatures":["http_429","range"]}}))
        self.assertFalse(retryable({"success":False,"diagnostics":{"signatures":["tls"]}}))
        row={"approved":False,"diagnostic_test_authorized":True,"url":"https://archive.org/download/example/file.mp4"}
        with patch("probe_vod.time.sleep"), patch("probe_vod.probe",side_effect=[failure,{"success":True}]) as probe:
            result=checked_pilot(row,True)
            self.assertTrue(result["success"])
            self.assertEqual(result["first_attempt"],failure)
            self.assertEqual([c.args[0] for c in probe.call_args_list],[row,row])
        with patch("probe_vod.probe",return_value=failure) as probe:
            self.assertEqual(checked_pilot(row,False),failure)
            self.assertEqual(probe.call_count,1)

    def test_missing_license_does_not_block_technical_review(self):
        now=datetime.now(timezone.utc)
        item=dict(status="metadata_ok",year=2025,title="Example",files=[dict(name="film.mp4",size=5000000,length=4000)])
        rows=choose({"ia:example":{"kind":"movie_candidate"}},{"ia:example":item},{},now)
        self.assertEqual(len(rows),1)
        self.assertNotIn("license_claim",rows[0])
        self.assertFalse(rows[0]["approved"])

    def test_identity_registry_has_no_publication_fields(self):
        import json
        path=Path(__file__).resolve().parents[1]/"config/vod_identity_reviews.json"
        entries=json.loads(path.read_text())["entries"]
        self.assertTrue(entries)
        self.assertTrue(all(not {"approved","rights_basis","license_claim","source_license"} & set(row) for row in entries.values()))
