import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from discover_vod import parse_items
from build_vod import render

class VODTests(unittest.TestCase):
    def test_discovery_dedup(self):
        rows=parse_items([{"identifier":"film1","title":"Movie"},{"identifier":"film1","title":"Movie"},{"identifier":"../bad","title":"bad"}])
        self.assertEqual(len(rows),1)
        self.assertFalse(rows["ia:film1"]["approved"])
    def test_unapproved_excluded(self):
        self.assertEqual(render([{"kind":"movie","approved":False}],"movie"),"#EXTM3U\n")
    def test_movie_tag(self):
        row=dict(kind="movie",approved=True,id="m1",title="Movie",rights_basis="test fixture",source="fixture",url="https://example.org/movie.mp4")
        self.assertIn('tvg-type="movie"',render([row],"movie"))
    def test_episode_tags(self):
        row=dict(kind="serie",approved=True,id="e1",title="Pilot",rights_basis="test fixture",source="fixture",url="https://example.org/ep.mp4",series_id="s1",series_title="Series",season=1,episode=2)
        result=render([row],"serie")
        self.assertIn('tvg-episode="2"',result)
        self.assertIn("Series S01E02",result)
