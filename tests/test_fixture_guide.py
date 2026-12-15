import sys
import unittest
from pathlib import Path
from datetime import timedelta
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from fixture_guide import same_game, build, resolve, playlist, timestamp


class GuideTest(unittest.TestCase):
    m = dict(id="x", home="Liverpool", away="AFC Bournemouth", competition="Carabao Cup",
             kickoff_utc="2026-12-16T20:00:00Z", status="TIMED")

    def test_time_and_identity(self):
        other = dict(self.m, away="Bournemouth", competition="EFL Cup", kickoff_utc="2026-12-16T21:00:00+01:00")
        self.assertTrue(same_game(self.m, other))
        for change in [dict(home="Liverpool U21"), dict(competition="Premier League"),
                       dict(kickoff_utc="2026-12-16T20:30:00Z"), dict(away="Liverpool")]:
            self.assertFalse(same_game(self.m, dict(other, **change)))

    def test_exact_feed(self):
        items = playlist('#EXTINF:-1 tvg-type="live" group-title="Football" x-iptv-recheck="true",TRT Spor [12345678]')
        items.append(("Football","TRT Spor Yildiz","1234",False))
        self.assertEqual(resolve("TR","TRT Spor",items), ["Football / TRT Spor [12345678] (recheck)"])
        self.assertFalse(resolve("GB","TRT Spor",items))
        self.assertFalse(resolve("TR","beIN SPORTS", [("Football","beIN SPORTS XTRA","1",False)]))

    def test_stale_and_postponed(self):
        now=timestamp(self.m["kickoff_utc"])
        fixtures=dict(checked_at=now.isoformat(), matches=[dict(self.m,status="POSTPONED")])
        self.assertIsNone(build(fixtures,[],[],{},[],now+timedelta(hours=3)))
        row=dict(self.m, broadcaster="ITV1", territory="GB", coverage_type="scheduled_live_match",
                 evidence_url="https://example.org/")
        self.assertEqual(build(fixtures,[row],[],{},[],now)[0]["with_listings"],0)
        fixtures["matches"]=[self.m]
        summary, guide = build(fixtures,[row,row],[],{},[],now)
        self.assertEqual(summary["with_listings"],1)
        self.assertEqual(guide.count("ITV1"),1)
        self.assertIn("23:00",guide)
