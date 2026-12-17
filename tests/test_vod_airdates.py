from pathlib import Path
import sys, unittest
from datetime import datetime, timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from vod_scope import AIR_DATES, effective_year, discussion
from vod_review_queue import choose
from promote_vod import select
from vod_metadata import refresh


class ReleaseTests(unittest.TestCase):
    now=datetime(2026,12,17,tzinfo=timezone.utc)

    def test_exact_identity_and_no_automatic_approval(self):
        for key,entry in AIR_DATES.items():
            row=dict(id=key,archive_id=entry["archive_id"],title=entry["title"],year=2026)
            self.assertEqual(effective_year(row),int(entry["airdate"][:4]))
            self.assertEqual(effective_year(dict(row,title="Other")),2026)
            self.assertEqual(effective_year(dict(row,id="other")),2026)
            self.assertFalse(select({key:{"candidate":row}},{},self.now)[0])

    def test_formats_and_unused_capacity(self):
        c={}
        items={}
        for i in range(15):
            k="ia:sample"+str(i)
            c[k]=dict(kind="movie_candidate" if i<2 else "series_candidate",year=2026,
                      source_license="https://creativecommons.org/licenses/by/4.0/")
            items[k]=dict(status="metadata_ok",year=2025 if i<2 else 2026,title="Example",
                          license_claim=c[k]["source_license"],files=[dict(name="film.mp4",length=3200,size=10000000)])
        picked=refresh(c,{},lambda _:{"files":[]},limit=6)["items"]
        self.assertTrue({"ia:sample0","ia:sample1"}<=set(picked))
        for k in c:
            c[k]["year"]=items[k]["year"]
        out=choose(c,items,{},self.now)
        self.assertEqual([r["year"] for r in out],[2026]*8+[2025]*2)
        self.assertEqual(choose(c,items,{},self.now,limit=0),[])

    def test_talk_shows(self):
        self.assertTrue(discussion({"description":"Shane and Chris talk about ice."}))
        self.assertFalse(discussion({"title":"A winter story"}))

    def test_gameplay_is_not_an_episode(self):
        from vod_scope import non_fiction_program
        self.assertTrue(non_fiction_program({"title":"APF 2K8 - Sharks vs. Rollers"}))
        self.assertTrue(non_fiction_program({"archive_id":"ia:unknown-madden-broncos"}))
        self.assertFalse(non_fiction_program({"title":"A football story"}))
