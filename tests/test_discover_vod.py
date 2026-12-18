import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from discover_vod import parse_items,refresh,next_page,QUERIES
from build_vod import render

class VODTests(unittest.TestCase):
    def test_discovery_dedup(self):
        rows=parse_items([{"identifier":"film1","title":"Movie","year":2025},{"identifier":"film1","title":"Movie","year":2025},{"identifier":"../bad","title":"bad"}])
        self.assertEqual(len(rows),1)
        self.assertFalse(rows["ia:film1"]["approved"])
    def test_unapproved_excluded(self):
        self.assertEqual(render([{"kind":"movie","approved":False}],"movie"),"#EXTM3U\n")
    def test_movie_tag(self):
        row=dict(imdb_id="tt1234567",imdb_rating=7.5,imdb_reference="https://www.imdb.com/title/tt1234567/",production_countries=["GB"],country_reference="fixture",kind="movie",approved=True,id="m1",title="Movie",rights_basis="test fixture",year=2025,year_reference="fixture",source="fixture",url="https://example.org/movie.mp4")
        self.assertIn('tvg-type="movie"',render([row],"movie"))
    def test_episode_tags(self):
        row=dict(kind="serie",approved=True,id="e1",title="Pilot",rights_basis="test fixture",year=2025,year_reference="fixture",source="fixture",url="https://example.org/ep.mp4",series_id="s1",series_title="Series",season=1,episode=2)
        result=render([row],"serie")
        self.assertIn('tvg-episode="2"',result)
        self.assertIn("Series S01E02",result)

    def test_page_rotation(self):
        self.assertEqual(next_page(1,250),2)
        self.assertEqual(next_page(3,250),1)
    def test_refresh_preserves_old_and_categories(self):
        prior={"candidates":{"old":{"title":"Old"}}}
        result=refresh(prior,lambda q,p,s:([{"identifier":"new","title":"New","year":2025}],250))
        self.assertIn("old",result["candidates"])
        self.assertEqual(result["last_new"],1)
        self.assertEqual(len(result["candidates"]["ia:new"]["discovered_categories"]),len(QUERIES))
        self.assertTrue(all(p==2 for p in result["pages"].values()))
    def test_partial_failure(self):
        calls=[]
        def fetch(q,p,s):
            calls.append((q,p,s))
            if len(calls)%2==0:
                raise OSError("fixture")
            return [{"identifier":"new","title":"New","year":2025}],1
        result=refresh({},fetch)
        self.assertTrue(result["partial"])
        self.assertEqual(result["pages"],{})
    def test_total_failure(self):
        def fetch(q,p,s):
            raise OSError("fixture")
        with self.assertRaises(RuntimeError):
            refresh({},fetch)

    def test_release_year_policy(self):
        from vod_year_policy import release_year
        for value in (None,1999,2027,"2021-02-03",True):
            self.assertIsNone(release_year(value,2026))
        self.assertEqual(release_year("2020",2026),2020)
        self.assertEqual(release_year(2026,2026),2026)
        self.assertEqual(release_year(2027,2027),2027)
        self.assertIsNone(release_year(2019,2027))

    def test_render_rejects_unknown_old_and_clips(self):
        row=dict(imdb_id="tt1234567",imdb_rating=7.5,imdb_reference="https://www.imdb.com/title/tt1234567/",production_countries=["GB"],country_reference="fixture",kind="movie",approved=True,id="m1",title="Movie",rights_basis="fixture",source="fixture",url="https://example.org/movie.mp4",year=2025,year_reference="fixture")
        for changes in ({"year":1999},{"year":None},{"year_reference":None},{"test_clip":True}):
            self.assertEqual(render([dict(row,**changes)],"movie"),"#EXTM3U\n")
        self.assertIn('tvg-year="2025"',render([row],"movie"))

    def test_discovery_has_no_license_lanes_or_fields(self):
        self.assertTrue(all("licenseurl" not in query for query in QUERIES.values()))
        row=parse_items([dict(identifier="example",title="Example",year=2025,licenseurl="fixture")])["ia:example"]
        self.assertNotIn("source_license",row)
