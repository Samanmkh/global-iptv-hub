import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from identity import sports_network,probe_priority
from sports_coverage import coverage,quality_summary
from identity import enrich
from scheduling import plan

class SportsCoverageTests(unittest.TestCase):
    def test_aliases(self):
        for name,brand in [("Sky Sport Calcio","Sky Sports"),("beIN Sport 1 EN","beIN SPORTS"),("Super Sport 2","SuperSport"),("Astro SuperSport 1","Astro Sports")]:
            self.assertEqual(sports_network(name),brand)
    def test_priorities(self):
        self.assertEqual(probe_priority(dict(name="Sky Sport 1",languages=["eng"])),"P1")
        self.assertEqual(probe_priority(dict(name="Sky Sport 1",languages=["fas"])),"P0")
        self.assertEqual(probe_priority(dict(name="BBC News",languages=["eng"])),"P2")
    def test_region_and_hash_counts(self):
        rows=[dict(name="SuperSport 1",country="AL",streams={"a":[],"b":[]}),dict(name="SuperSport 2",country="ZA",streams={"c":[]})]
        ref={"families":[{"name":"SuperSport Albania"},{"name":"SuperSport"}]}
        result=coverage(rows,ref,{"a","c"})
        self.assertEqual([r["candidate_hashes"] for r in result],[2,1])
        self.assertEqual([r["historical_short_successes"] for r in result],[1,1])

    def test_news_false_positive(self):
        for name in ("France24.fr","TRT World","DWEnglish.de","VOAPersian.us"):
            row=enrich({"title":name,"group":"Sports Football","language":"en"},{},{})
            self.assertNotIn("sports",row["categories"])
            self.assertFalse(row["football_candidate"])
            self.assertEqual(row["priority"],"P2")
    def test_quality(self):
        result=quality_summary([{"height":1080,"fps":"50/1"},{"height":2160,"fps":"25/1"},{"height":720,"fps":"60000/1001"},{"fps":"0/0"}])
        self.assertEqual(result["declared_fps_49_plus"],2)
        self.assertEqual(result["height_bands"],{"1080+":1,"2160+":1,"720+":1,"unknown":1})
    def test_reserved_capacity(self):
        rows=[dict(id=f"{p}-{i}",priority=p,url=f"https://{p.lower()}{i}.example.org/live.m3u8") for p in ("P0","P1","P2") for i in range(40)]
        batch,_=plan(rows,{},100)
        for p in ("P0","P1"):
            self.assertGreaterEqual(sum(r["priority"]==p for r in batch),25)
