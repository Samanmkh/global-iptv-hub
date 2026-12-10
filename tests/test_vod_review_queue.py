import sys
import unittest
from pathlib import Path
from datetime import datetime, timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from vod_review_queue import choose, license_hint

class ReviewQueueTests(unittest.TestCase):
    def test_license(self):
        self.assertTrue(license_hint("https://creativecommons.org/licenses/by/4.0/"))
        self.assertFalse(license_hint("https://creativecommons.org.evil.org/licenses/by/4.0/"))
        self.assertFalse(license_hint("https://creativecommons.org/licenses/by-nc/4.0/"))
    def test_selection_and_cooldown(self):
        now=datetime.now(timezone.utc)
        c={"ia:film":{"kind":"movie_candidate","source":"https://archive.org/details/film"}}
        m={"ia:film":{"status":"metadata_ok","title":"Film","license_claim":"https://creativecommons.org/licenses/by/4.0/","files":[{"name":"film.mp4","size":"2000000","height":"720"}]}}
        rows=choose(c,m,{},now)
        self.assertEqual(len(rows),1)
        self.assertFalse(rows[0]["approved"])
        self.assertEqual(choose(c,m,{rows[0]["id"]:{"checked_at":now.isoformat(),"success":False}},now),[])
        c["ia:film"]["kind"]="series_candidate"
        self.assertEqual(choose(c,m,{},now),[])
