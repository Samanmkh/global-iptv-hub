import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from vod_scope import documentary, animation, excluded_vod
from discover_vod import parse_items,QUERIES
from vod_metadata import extract,refresh
from vod_review_queue import choose
from promote_vod import select
from build_vod import render


class ScopeTests(unittest.TestCase):
    def test_old_and_new_sources(self):
        self.assertFalse(any("documentary" in name for name in QUERIES))
        for entry in [{"title":"مستند طبیعت"},{"subject":["Documentary"]},
                      {"collection":"documentary_films"},{"genre":"docu-series"},
                      {"discovered_categories":["long_documentary_candidate"]},
                      {"title":"Doğa Belgesel"},{"name":"a_documentary.mp4"}]:
            self.assertTrue(documentary(entry), entry)
        self.assertFalse(documentary({"title":"The Doctor"}))

    def test_ingest(self):
        row=dict(identifier="film", title="Example",subject=["Documentary"])
        self.assertEqual(parse_items([row]),{})
        self.assertTrue(extract({"metadata":row})["is_documentary"])
        candidate={"ia:film":dict(year=2026,kind="documentary_candidate")}
        self.assertEqual(refresh(candidate,{},lambda _: self.fail())["last_report"]["attempted"],0)

    def test_history_and_publication(self):
        now=datetime(2026,12,17,tzinfo=timezone.utc)
        item=dict(title="Example",year=2026,status="metadata_ok",
                  license_claim="https://creativecommons.org/licenses/by/4.0/",
                  files=[dict(name="film.mp4",size=5000000,length=4100)])
        self.assertEqual(len(choose({},{"ia:film":item},{},now)),1)
        item["description"]="A feature-length documentary."
        self.assertEqual(choose({},{"ia:film":item},{},now),[])
        self.assertEqual(select({"old":{"candidate":item}}, {}, now)[1]["old"],"documentary_excluded")
        item.update(approved=True,year_reference="fixture",kind="movie")
        self.assertEqual(render([item],"movie"),"#EXTM3U\n")

    def test_animation_exclusion(self):
        self.assertFalse(any("animation" in name for name in QUERIES))
        for row in ({"title":"Hilda S03E07"}, {"series_id":"heat-guy-j"},
                    {"genre":["Anime"]}, {"collection":"animationandcartoons"},
                    {"subject":"انیمیشن"}, {"is_animation":True}):
            self.assertTrue(animation(row), row)
            self.assertTrue(excluded_vod(row), row)
            self.assertEqual(render([dict(row, kind="serie", approved=True)], "serie"), "#EXTM3U\\n".replace("\\n","\n"))
        self.assertFalse(animation({"series_title":"Amour Océan"}))
        row=dict(identifier="cartoon",title="Example",subject=["Animation"])
        self.assertEqual(parse_items([row]),{})
        self.assertTrue(extract({"metadata":row})["is_animation"])
        now=datetime(2026,12,17,tzinfo=timezone.utc)
        self.assertEqual(select({"old":{"candidate":{"series_title":"Hilda"}}},{},now)[1]["old"],"animation_excluded")

    def test_known_animated_titles_without_genre(self):
        for title in ("All Out (Episode 15) (VF)", "Meitantei PrettyCure Episode 39", "Gakuen Heaven (Episode 08)", "Arthur Episode 23 Bully For Binky", "Kid Cosmic Episode 2", "Lucky Star (Episode 01)", "Max et Compagnie (Episode 03)", "Elinor Wonders Why Season 2 Episode 3"):
            self.assertTrue(animation({"title":title}), title)
        self.assertFalse(animation({"title":"Arthur the King"}))

    def test_positive_identity_gate(self):
        now=datetime(2026,12,17,tzinfo=timezone.utc)
        item=dict(title="Example",year=2026,status="metadata_ok",license_claim="https://creativecommons.org/licenses/by/4.0/",files=[dict(name="film.mp4",size=5000000,length=4100)])
        self.assertEqual(choose({},{"ia:film":item},{},now,identity_gate=True),[])
        film=dict(status="matched",title="Example",year=2026,checked_at=now.isoformat(),imdb_id="tt1234567",imdb_rating=8,imdb_reference="https://www.imdb.com/title/tt1234567/",production_countries=["US"],country_reference="fixture",genre="Drama",genre_reference="fixture")
        self.assertEqual(len(choose({},{"ia:film":item},{},now,identity_gate=True,film_metadata={"film":film})),1)
        film["genre"]="Animation, Drama"
        self.assertEqual(choose({},{"ia:film":item},{},now,identity_gate=True,film_metadata={"film":film}),[])
