import unittest
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from vod_scope import non_fiction_program
from vod_metadata import refresh
from build_vod import render


class IntakeTests(unittest.TestCase):
    def test_newer_series_does_not_block_all_movies(self):
        items = {"ia:s"+str(i):dict(kind="series_candidate",year=2026) for i in range(15)}
        for year in (2024,2025):
            items["ia:m"+str(year)]=dict(kind="movie_candidate",year=year,
                source_license="https://creativecommons.org/licenses/by/4.0/")
        picked=refresh(items,{},lambda _:{"files":[]},limit=4)["items"]
        self.assertEqual(len(picked),4)
        self.assertIn("ia:m2025",picked)
        self.assertNotIn("ia:m2024",picked)

    def test_disc_and_news(self):
        for title in ("CEHS News Report Season 1 DVD Disc","Arthur Season 16 VCD","Going Buoy! - Season 22"):
            self.assertTrue(non_fiction_program({"title":title}))
        self.assertFalse(non_fiction_program({"title":"News of the World"}))

    def test_episode_order(self):
        rows=[dict(kind="serie",approved=True,year=2026,year_reference="ref",source="ref",
                   title="Title",rights_basis="fixture",url="https://example.org/"+key,
                   id=key,season=1,episode=ep,series_title="Show",series_id="show")
              for key,ep in [("a",10),("z",2)]]
        output=render(rows,"serie")
        self.assertLess(output.index("S01E02"),output.index("S01E10"))
