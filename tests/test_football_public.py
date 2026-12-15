import datetime as dt
import sys
import unittest
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from public_fixtures import collect_public, parse


class PublicFixtures(unittest.TestCase):
    now = dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc)
    iran = dict(idLeague="4742", strSport="Soccer", dateEvent="2026-12-17",
                strTime="11:30:00", strStatus="NS", idEvent="52", strHomeTeam="A", strAwayTeam="B")
    event = dict(id="123", date="2026-12-16T10:00Z", competitions=[dict(
        status={"type":{"name":"STATUS_SCHEDULED"}}, competitors=[
            dict(homeAway="away", team={"displayName":"B"}),
            dict(homeAway="home", team={"displayName":"A"})])])

    def test_iran_time(self):
        item = parse("4742", self.iran)
        self.assertEqual(item["kickoff_istanbul"], "2026-12-17T14:30:00+03:00")
        self.assertFalse(item["broadcast_verified"])
        self.assertIsNone(parse("4742", dict(self.iran, idLeague="1")))

    def test_no_postponed_or_unknown_time(self):
        with self.assertRaises(ValueError):
            parse("4742", dict(self.iran, strStatus="PST"))
        with self.assertRaises(ValueError):
            parse("tur.1", dict(self.event, date="2026-12-16T00:00"))

    def test_primary_duplicate_and_schema(self):
        def get(url):
            return dict(leagues=[{"slug":"tur.1"}], events=[self.event, self.event, {}])
        matches, _ = collect_public(self.now, [], get, lambda _: None)
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["home"], "A")
        self.assertFalse(collect_public(self.now, ["Super Lig"], get, lambda _: None)[0])

    def test_rate_limit_isolated(self):
        def get(url):
            if "espn.com" in url:
                raise urllib.error.HTTPError(url,429,"rate",{},None)
            return {"events":[self.iran]}
        matches, report = collect_public(self.now, [], get, lambda _: None)
        self.assertEqual(len(matches), 1)
        self.assertEqual(sum(x["source"]=="ESPN" and x["status"]!="skipped" for x in report["checks"]),1)
        self.assertEqual(report["status"],"partial_or_error")

    def test_primary_down(self):
        from unittest.mock import patch
        from football_fixtures import primary_fixtures
        with patch("football_fixtures.fetch", side_effect=TimeoutError):
            self.assertEqual(primary_fixtures("test", "a", "b"), ([], [], "TimeoutError"))
        self.assertEqual(primary_fixtures(None, "a", "b"), ([], [], "missing_secret"))

    def test_extra_time_needs_confirmation(self):
        match = dict(self.event["competitions"][0], status={"type":{"name":"STATUS_FULL_AET","completed":True}})
        event = dict(self.event, competitions=[match])
        self.assertEqual(parse("esp.copa_del_rey", event)["status"], "FINISHED")
        match["status"]["type"]["completed"] = False
        with self.assertRaises(ValueError):
            parse("esp.copa_del_rey", event)
