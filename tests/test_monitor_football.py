import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from monitor_football import provider_leads, supplement


class FootballMonitoring(unittest.TestCase):
    now = datetime(2026, 12, 16, tzinfo=timezone.utc)

    def setUp(self):
        self.match = dict(home="A", away="B", kickoff=self.now.isoformat(),
                          tv={"gb": "Example"}, url="/match/1")
        self.data = dict(generated=self.now.isoformat(), matches=[self.match])

    def test_lead_is_not_verified(self):
        self.data["matches"].append(self.match)
        rows, status = provider_leads(self.data, self.now)
        self.assertEqual(len(rows), 1)
        self.assertFalse(rows[0]["schedule_verified"])
        self.assertFalse(rows[0]["playback_verified"])

    def test_stale_and_outside_window(self):
        old = "2026-12-12T00:00:00Z"
        self.assertFalse(provider_leads(dict(self.data, generated=old), self.now)[0])
        self.match["kickoff"] = old
        self.assertFalse(provider_leads(self.data, self.now)[0])

    def test_reject_unrelated_or_cancelled(self):
        for change in (dict(url="https://example.org/match/1"), dict(status="CANCELLED"),
                       dict(tv={"GB": "https://example.org/"})):
            self.data["matches"] = [dict(self.match, **change)]
            self.assertFalse(provider_leads(self.data, self.now)[0])

    @patch("monitor_football.urllib.request.urlopen", side_effect=TimeoutError)
    def test_cached_evidence_keeps_own_label(self, request):
        row = dict(key="existing", schedule_verified=True, coverage_type="scheduled_live_match",
                   kickoff_utc=self.now.isoformat(), evidence_url="https://example.org/")
        report = supplement(dict(status="available", findings=[]), self.now, {}, [row, row])
        self.assertEqual(report["by_source"], {"curated_schedule": 1})
        self.assertEqual(report["fallback_status"], "TimeoutError")
        self.assertFalse(report["findings"][0]["playback_verified"])
