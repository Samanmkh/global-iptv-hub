import sys
import unittest
from pathlib import Path
from datetime import datetime, timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from vod_film_metadata import evidence, refresh

class FilmMetadataTests(unittest.TestCase):
    def setUp(self):
        self.row=dict(Response="True",Type="movie",Title="Example",Year="2025",Genre="Drama",Country="United States, France",imdbID="tt1234567",imdbRating="7.5")
    def test_identity_and_preference(self):
        self.assertEqual(evidence("Example (2025)",2025,self.row)["imdb_rating"],7.5)
        for change in (dict(Title="Other"),dict(Year="2024"),dict(imdbRating="7.0"),dict(Country="France"),dict(Genre="Animation")):
            self.assertIsNone(evidence("Example",2025,dict(self.row,**change)))
    def test_refresh_and_cooldown(self):
        now=datetime(2026,12,17,tzinfo=timezone.utc)
        c={"ia:film":dict(title="Example",year=2025,kind="movie_candidate")}
        state=refresh(c,{},lambda t,y:self.row,now)
        self.assertEqual(state["last_report"]["matched"],1)
        self.assertEqual(refresh(c,state,lambda t,y:self.fail("Unexpected request"),now)["last_report"]["attempted"],0)

    def test_english_language_alternative(self):
        row=dict(self.row,Country="Canada",Language="English")
        self.assertIsNotNone(evidence("Example",2025,row))
        self.assertIsNone(evidence("Example",2025,dict(row,Language="French")))
        self.assertIsNone(evidence("Example",2025,dict(row,imdbRating="7.0")))
